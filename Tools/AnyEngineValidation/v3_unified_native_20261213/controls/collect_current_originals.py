"""Collect the complete same-run phase originals without starting a child."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import stat
import tarfile
import time
import hosted_native_inputs as I
import assemble_current_native as A

MAX_ORIGINAL_BYTES=288*I.MIB
MAX_ARCHIVE_BYTES=320*I.MIB
MAX_FILES=10000

def simple(ref):
    return {k:ref[k] for k in ("path","bytes","sha256")}

def require(ok,why):
    if not ok:
        raise ValueError(why)

def command_joins(root,receipt):
    groups=[]
    for row in receipt["commands"]:
        name=row["name"]
        require(row["status"]=="PASS_EXIT_0" and row["exitCode"]==0
                and row["ownedGroupObservationStatus"]=="ABSENT_ESRCH"
                and row["ownedGroupPresentAfterExit"] is False,
                "actual_closed_original_command")
        require(I.decode((root/"evidence"/(name+".command.json")).read_bytes())==row,
                "original_command_row_join")
        result=I.decode((root/"evidence/owned-commands"/name/"result.json").read_bytes())
        require(result==row["originalOwnerResult"] and result["status"]=="PASS_COMMAND"
                and result["ownedGroupObservationStatus"]=="ABSENT_ESRCH"
                and result["exitCode"]==0,"whole_original_owner_result")
        require(I.file_ref(root/"evidence"/(name+".log"))["sha256"]==row["logSHA256"]
                and I.file_ref(root/"evidence/owned-commands"/name/"original.log")["sha256"]==row["logSHA256"],
                "whole_original_log_join")
        groups.append(result["pgid"])
    require(groups==receipt["ownedGroups"] and set(groups)<=set(receipt["positivelyAbsentGroups"])
            and receipt["allKnownGroupsClosed"] is True and receipt["firstFailure"] is None,
            "all_actual_owned_groups_already_closed")
    return groups

class BoundedArchiveOutput:
    def __init__(self,stream,pulse):
        self.stream,self.pulse,self.count=stream,pulse,0
    def write(self,data):
        self.pulse()
        require(self.count+len(data)<=MAX_ARCHIVE_BYTES,"original_archive_output_cap")
        count=self.stream.write(data)
        self.count+=count
        return count
    def tell(self):
        return self.count
    def flush(self):
        self.stream.flush()

def collect(context,binding,root,receipt,budget):
    pulse=budget.check_live
    groups=command_joins(root,receipt)
    target=root/"original-collection"
    target.mkdir(mode=0o700)
    sources={}
    def add(path,member):
        require(path not in sources and member not in {r["member"] for r in sources.values()},
                "unique_original_collection")
        ref=I.file_ref(path,maximum=64*I.MIB,pulse=pulse)
        sources[path]={"member":member,"ref":ref}
        require(len(sources)<=MAX_FILES,"original_collection_count")
    for directory,dirs,files in os.walk(root/"evidence",followlinks=False):
        pulse()
        for leaf in dirs:
            path=Path(directory)/leaf
            require(path.resolve()==path and path.is_dir() and not path.is_symlink(),
                    "physical_original_directory")
        for leaf in files:
            path=Path(directory)/leaf
            add(path,"phase/"+path.relative_to(root).as_posix())
    for name in ("preparation-products.json","mobile-gateway-receipt.json",
                 "generated-entry.swift","generated-current-entry.swift","framework-files.json",
                 "generated-runtime-policy.json","assembly-products.json"):
        path=root/name
        if path.exists() or path.is_symlink():
            add(path,"phase/"+name)
    control=Path(context["runRoot"])/"controls"
    for name in sorted(binding["controls"]):
        add(control/name,"controls/"+name)
    for label,path in (("binding.json",Path(binding["_bindingPath"])),
                       ("context.json",Path(context["_contextPath"])),
                       ("owner.json",Path(context["runRoot"])/I.relative(binding["ownerRef"]["relativePath"])),
                       ("job.original.py",Path(context["runRoot"])/"job.original.py"),
                       ("request.original.json",Path(context["runRoot"])/"request.original.json"),
                       ("native-source-map.original.json",Path(context["runRoot"])/"native-source-map.original.json")):
        add(path,"runtime/"+label)
    for key in ("manifest","modes","baseManifest","e305Manifest","e305Overlay","deltaIndex","abiContract"):
        path=Path(context["inputsRoot"])/I.relative(binding["source"][key]["relativePath"])
        add(path,"inputs/"+key+".original")
    total=sum(x["ref"]["bytes"] for x in sources.values())
    require(total<=MAX_ORIGINAL_BYTES,"bounded_whole_original_collection")
    archive=target/"originals.tar.gz"
    fd=os.open(archive,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as dst:
        bounded=BoundedArchiveOutput(dst,pulse)
        with tarfile.open(fileobj=bounded,mode="w|gz",format=tarfile.PAX_FORMAT,compresslevel=5) as tar:
            for path,item in sorted(sources.items(),key=lambda x:x[1]["member"]):
                pulse()
                ref=item["ref"]
                info=tarfile.TarInfo(item["member"])
                info.size=ref["bytes"]
                info.mode=ref["mode"]
                info.uid=ref["metadata"]["st_uid"]
                info.gid=ref["metadata"]["st_gid"]
                info.mtime=ref["metadata"]["st_mtime_ns"]//1000000000
                opened=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
                with os.fdopen(opened,"rb") as stream:
                    require(I.identity(os.fstat(stream.fileno()))==ref["metadata"],
                            "original_archive_source_open")
                    tar.addfile(info,stream)
                    require(I.identity(os.fstat(stream.fileno()))==ref["metadata"],
                            "original_archive_source_after")
        dst.flush()
        os.fsync(dst.fileno())
    archived=I.file_ref(archive,maximum=MAX_ARCHIVE_BYTES,pulse=pulse)
    expected={item["member"]:item["ref"] for item in sources.values()}
    seen=set()
    with tarfile.open(archive,"r:gz") as tar:
        for member in tar:
            pulse()
            require(member.isfile() and member.name in expected and member.name not in seen,
                    "whole_original_archive_inventory")
            seen.add(member.name)
            ref=expected[member.name]
            require(member.size==ref["bytes"] and member.mode==ref["mode"],
                    "original_archive_mode_or_size")
            h=hashlib.sha256()
            count=0
            with tar.extractfile(member) as stream:
                while True:
                    pulse()
                    part=stream.read(I.MIB)
                    if not part:
                        break
                    count+=len(part)
                    require(count<=member.size,"original_archive_member_bound")
                    h.update(part)
            require(count==ref["bytes"] and h.hexdigest()==ref["sha256"],"whole_original_archive_readback")
    require(seen==set(expected),"complete_original_archive_readback")
    rows=[]
    for path,item in sorted(sources.items(),key=lambda x:str(x[0])):
        require(I.file_ref(path,maximum=64*I.MIB,pulse=pulse)==item["ref"],
                "original_collection_source_changed")
        rows.append(dict(simple(item["ref"]),**A.metadata(path),archiveMember=item["member"]))
    products=[]
    if receipt["phase"] in ("native-simulator","native-device"):
        kind=receipt["slicePhase"]
        identifier="ios-arm64-simulator" if kind=="simulator" else "ios-arm64"
        for path in (root/"Lib.xcframework"/identifier/"Lib.framework/Lib",root/"Lib.xcframework.zip"):
            ref=I.file_ref(path,pulse=pulse)
            products.append(dict(simple(ref),**A.metadata(path)))
    elif receipt["phase"]=="native-prepare":
        prepared=I.decode((root/"preparation-products.json").read_bytes())
        for ref in (prepared["goToolchain"]["executable"],prepared["gatewayBinary"],*prepared["tools"].values()):
            require(I.file_ref(ref["path"],pulse=pulse)==ref,"accepted_preparation_product_changed")
            products.append(dict(simple(ref),**A.metadata(Path(ref["path"]))))
    elif receipt["phase"]=="native-assemble":
        for path in (root/"Lib.xcframework.zip",root/"framework-files.json"):
            ref=I.file_ref(path,pulse=pulse)
            products.append(dict(simple(ref),**A.metadata(path)))
    index={
        "schema":"pinkha-current-hosted-native-original-collection-v1",
        "status":"PASS_ORIGINAL_COLLECTION","childrenStarted":0,"sourceAndProductsModified":False,
        "sameRun":{"runId":context["runId"],"attempt":context["runAttempt"],"job":context["job"]},
        "phase":receipt["phase"],"sourceManifestSHA256":context["sourceManifestSHA256"],
        "sourceReceipt":simple(I.file_ref(root/"evidence/receipt.json")),
        "fileCount":len(rows),"wholeOriginalBytes":total,"sourceFiles":rows,
        "productsRehashed":products,"archive":simple(archived),
        "externalOriginalPaths":sorted(str(p) for p in sources if not p.is_relative_to(root)),
        "originalOwnedGroups":groups,"allKnownGroupsClosed":True,
        "commandJoinsVerified":len(groups),"archiveWholeReadback":True,
    }
    index_ref=I.write_json(target/"source-index.json",index)
    return {"index":simple(index_ref),"archive":simple(archived),"schema":index["schema"],
            "fileCount":len(rows),"wholeOriginalBytes":total,
            "externalOriginalPaths":index["externalOriginalPaths"]}

def verify(bound,root,context,budget):
    pulse=budget.check_live
    ref=I.file_ref(bound["index"]["path"],maximum=16*I.MIB,pulse=pulse)
    require(simple(ref)==bound["index"],"whole_same_run_collection_index")
    index=I.decode(Path(ref["path"]).read_bytes())
    require(index["status"]=="PASS_ORIGINAL_COLLECTION" and index["childrenStarted"]==0
            and index["sourceAndProductsModified"] is False and index["archiveWholeReadback"] is True
            and index["sameRun"]=={"runId":context["runId"],"attempt":context["runAttempt"],"job":context["job"]}
            and index["sourceManifestSHA256"]==context["sourceManifestSHA256"]
            and index["fileCount"]==len(index["sourceFiles"])==bound["fileCount"]
            and index["archive"]==bound["archive"],"actual_current_collection_scope")
    total=0
    for row in index["sourceFiles"]:
        path=Path(row["path"])
        require(path.is_relative_to(root) or str(path) in bound["externalOriginalPaths"],
                "same_run_original_bound_path")
        require(simple(I.file_ref(path,maximum=64*I.MIB,pulse=pulse))==simple(row)
                and A.metadata(path)=={k:row[k] for k in A.metadata(path)},
                "same_run_original_whole_custody")
        total+=row["bytes"]
    require(total==index["wholeOriginalBytes"]==bound["wholeOriginalBytes"],
            "same_run_whole_original_total")
    require(simple(I.file_ref(index["archive"]["path"],maximum=MAX_ARCHIVE_BYTES,pulse=pulse))==index["archive"],
            "same_run_archive_whole_pin")
    for row in index["productsRehashed"]:
        require(simple(I.file_ref(row["path"],pulse=pulse))==simple(row)
                and A.metadata(Path(row["path"]))=={k:row[k] for k in A.metadata(Path(row["path"]))},
                "same_run_product_custody")
    return {"indexSHA256":ref["sha256"],"verifiedFiles":len(index["sourceFiles"]),
            "verifiedProducts":len(index["productsRehashed"])}
