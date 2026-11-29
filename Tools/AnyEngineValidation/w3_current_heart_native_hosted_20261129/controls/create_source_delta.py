#!/usr/bin/env python3
"""Create one exact current-source delta archive from already retained source bodies."""
from __future__ import annotations
import sys
sys.dont_write_bytecode=True
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import stat
import tarfile
import time

MIB=1024**2
P=Path("/var/lib/pinkha-current-native-cold-data-20261129-prepared1")
O=Path("/var/lib/pinkha-current-native-cold-source-carrier-20261129-1")
ADMISSION=688*MIB
FLOOR=640*MIB
CAP=40*MIB
ARCHIVE_CAP=32*MIB
CONCURRENT=8*MIB
DEADLINE=None
ROWS=None
RECEIPT=None
SOURCE_ROOTS=(
    Path("/var/lib/pinkha-heart-current-storage17-source-20261129-1/heart"),
    Path("/var/lib/pinkha-w1-native-preserving-source-composition-20261129-prepared1/after/any"),
    Path("/var/lib/pinkha-any-structural-bridge-57bad-source-20261129-prepared1/after/native/any"),
)

def require(ok,reason):
    if not ok:
        raise ValueError(reason)

def metadata(info):
    return {name:str(getattr(info,name)) for name in (
        "st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink",
        "st_size","st_mtime_ns","st_ctime_ns")}

def physical(path):
    path=Path(path)
    require(path.is_absolute() and str(path)==os.path.normpath(str(path)),"canonical_path")
    fd=os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        for name in path.parts[1:]:
            child=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
            os.close(fd)
            fd=child
        return fd
    except BaseException:
        os.close(fd)
        raise

def pulse():
    require(time.monotonic()<DEADLINE,"finite_source_carrier_deadline")
    free=shutil.disk_usage(O.parent).free
    require(free>=FLOOR+CONCURRENT,"source_carrier_live_reserve")
    if O.exists():
        allocated=0
        for item in O.iterdir():
            info=item.lstat()
            require(stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid()
                    and info.st_nlink==1,"fixed_regular_source_carrier_output")
            allocated+=info.st_blocks*512
        require(allocated<=CAP-MIB,"source_carrier_owned_and_terminal_cap")
        RECEIPT["peakOwnedAllocatedBytes"]=max(RECEIPT["peakOwnedAllocatedBytes"],allocated)
    RECEIPT["minimumFreeBytes"]=min(RECEIPT["minimumFreeBytes"],free)

def exact_read(path,bytes_,pin,maximum):
    require(bytes_<=maximum,"bounded_named_original")
    parent=physical(path.parent)
    try:
        before=os.stat(path.name,dir_fd=parent,follow_symlinks=False)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size==bytes_,
                "exact_named_source_kind_length")
        descriptor=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|getattr(os,"O_NOATIME",0),dir_fd=parent)
        with os.fdopen(descriptor,"rb") as stream:
            require(metadata(os.fstat(stream.fileno()))==metadata(before),"opened_original_identity")
            raw=stream.read(maximum+1)
            require(metadata(os.fstat(stream.fileno()))==metadata(before),"open_original_changed")
        after=os.stat(path.name,dir_fd=parent,follow_symlinks=False)
        require(metadata(after)==metadata(before) and len(raw)==bytes_
                and hashlib.sha256(raw).hexdigest()==pin,"whole_named_original_changed")
        return raw,metadata(before)
    finally:
        os.close(parent)

def put(path,raw):
    require(path.parent==O and path.name in ("receipt.json",),"fixed_carrier_receipt")
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as output:
        output.write(raw)
        output.flush()
        os.fsync(output.fileno())

class BoundedOutput:
    def __init__(self,stream):
        self.stream,self.count=stream,0
    def write(self,raw):
        pulse()
        require(self.count+len(raw)<=ARCHIVE_CAP,"compressed_source_delta_cap")
        result=self.stream.write(raw)
        self.count+=result
        return result
    def tell(self):
        return self.count
    def flush(self):
        self.stream.flush()

def main():
    global DEADLINE,ROWS,RECEIPT
    parser=argparse.ArgumentParser()
    parser.add_argument("--plan",type=Path,required=True)
    parser.add_argument("--sha",required=True)
    args=parser.parse_args()
    require(args.plan==P/"carrier-plan.bound.json","exact_bound_source_carrier_plan")
    raw,plan_meta=exact_read(args.plan,args.plan.stat().st_size,args.sha,65536)
    plan=json.loads(raw)
    require(plan["schema"]=="pinkha-current-native-delta-carrier-plan-v1"
            and plan["readyToExecute"] is True and plan["maximumInvocations"]==1
            and plan["rootWindow"] and plan["outputRoot"]==str(O)
            and plan["sourceFiles"]==458 and plan["sourceBytes"]==18537600
            and plan["minimumFreeBytes"]==ADMISSION and plan["liveFloorBytes"]==FLOOR
            and plan["ownedCapBytes"]==CAP and plan["concurrentReserveBytes"]==CONCURRENT
            and plan["activeSeconds"]==120 and plan["children"]==0,"exact_one_source_only_window")
    require(not O.exists() and not O.is_symlink(),"fresh_source_carrier_root")
    free=shutil.disk_usage(O.parent).free
    require(free>=ADMISSION,"fresh_source_carrier_688MiB_admission")
    DEADLINE=time.monotonic()+120
    bodyref=plan["bodyIndex"]
    require(bodyref["path"]==str(P/"delta-body-index.json"),"fixed_458_body_index")
    body_raw,_=exact_read(Path(bodyref["path"]),bodyref["bytes"],bodyref["sha256"],512*1024)
    ROWS=json.loads(body_raw)["files"]
    require(len(ROWS)==458 and sum(r["bytes"] for r in ROWS)==18537600
            and len({r["name"] for r in ROWS})==458,"exact_complete_current_delta")
    delta_ref=plan["deltaIndex"]
    require(delta_ref["path"]==str(P/"source-delta-index.json"),"fixed_current_source_delta")
    delta_raw,_=exact_read(Path(delta_ref["path"]),delta_ref["bytes"],delta_ref["sha256"],2*MIB)
    delta=json.loads(delta_raw)
    require(delta["schema"]=="pinkha-native-e305-to-current-delta-v1" and delta["deleted"]==[]
            and delta["afterManifestSHA256"]==plan["sourceManifestSHA256"]
            and set(delta["files"])=={r["name"] for r in ROWS},"whole_current_delta_authority")
    O.mkdir(mode=0o700)
    RECEIPT={"schema":"pinkha-current-native-delta-source-carrier-v1","status":"FAIL",
             "sourceManifestSHA256":plan["sourceManifestSHA256"],"planSHA256":args.sha,
             "rootWindow":plan["rootWindow"],"inputRows":458,"sourceBytes":18537600,
             "childrenStarted":0,"sourcesModified":False,"nativeBuilds":0,"runtimeAcceptance":False,
             "firstFailure":None,"sourceCustody":[],"minimumFreeBytes":free,
             "peakOwnedAllocatedBytes":0,"startedAt":time.time()}
    try:
        archive=O/"source-delta.tar.gz"
        descriptor=os.open(archive,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(descriptor,"wb") as dst:
            bounded=BoundedOutput(dst)
            with gzip.GzipFile(fileobj=bounded,mode="wb",filename="",mtime=0,compresslevel=5) as zipped:
                with tarfile.open(fileobj=zipped,mode="w|",format=tarfile.PAX_FORMAT) as tar:
                    for row in sorted(ROWS,key=lambda r:r["name"]):
                        pulse()
                        path=Path(row["path"])
                        require(any(path.is_relative_to(root) for root in SOURCE_ROOTS),"finite_original_source_roots")
                        require(not row["name"].startswith("/") and "\\" not in row["name"]
                                and all(p not in ("",".","..") for p in row["name"].split("/")),
                                "exact_relative_archive_member")
                        wanted=delta["files"][row["name"]]
                        require(wanted["after"]=={"bytes":row["bytes"],"sha256":row["sha256"]}
                                and wanted["mode"]==row["archiveMode"],"selected_whole_source_payload")
                        raw,before=exact_read(path,row["bytes"],row["sha256"],16*MIB)
                        require(stat.S_IMODE(int(before["st_mode"]))==row["custodyMode"],
                                "actual_retained_source_mode")
                        info=tarfile.TarInfo(row["name"])
                        info.size=len(raw);info.mode=row["archiveMode"];info.uid=0;info.gid=0;info.mtime=0
                        tar.addfile(info,io.BytesIO(raw))
                        RECEIPT["sourceCustody"].append({"name":row["name"],"path":str(path),
                            "bytes":len(raw),"sha256":row["sha256"],"metadata":before,
                            "custodyMode":row["custodyMode"],"archiveMode":row["archiveMode"]})
            dst.flush()
            os.fsync(dst.fileno())
        seen=set()
        with tarfile.open(archive,"r:gz") as tar:
            for member in tar:
                pulse()
                require(member.isfile() and member.name in delta["files"] and member.name not in seen,
                        "readback_exact_archive_inventory")
                row=delta["files"][member.name]
                require(member.size==row["after"]["bytes"] and member.mode==row["mode"],
                        "readback_whole_source_mode_length")
                raw=tar.extractfile(member).read(member.size+1)
                require(len(raw)==member.size and hashlib.sha256(raw).hexdigest()==row["after"]["sha256"],
                        "readback_whole_source_payload")
                seen.add(member.name)
        require(seen==set(delta["files"]),"complete_source_delta_readback")
        for row in RECEIPT["sourceCustody"]:
            pulse()
            _,after=exact_read(Path(row["path"]),row["bytes"],row["sha256"],16*MIB)
            require(after==row["metadata"],"complete_source_custody_unchanged")
        pulse()
        arc_raw=archive.read_bytes()
        require(len(arc_raw)<=ARCHIVE_CAP,"finite_original_archive")
        RECEIPT.update(status="PASS_CURRENT_DELTA_CARRIER_NOT_ACTIVATED",
                       archive={"path":str(archive),"bytes":len(arc_raw),"sha256":hashlib.sha256(arc_raw).hexdigest(),"mode":0o600},
                       completeWholeReadback=True,allSourceMetadataUnchanged=True)
    except BaseException as exc:
        RECEIPT["firstFailure"]={"type":type(exc).__name__,"message":str(exc)}
        raise
    finally:
        RECEIPT["finishedAt"]=time.time()
        RECEIPT["freeBytesAfter"]=shutil.disk_usage(O).free
        encoded=(json.dumps(RECEIPT,sort_keys=True,indent=2)+"\n").encode()
        require(len(encoded)<=MIB,"bounded_complete_custody_receipt")
        put(O/"receipt.json",encoded)
        print(json.dumps({k:RECEIPT.get(k) for k in
            ("status","sourceManifestSHA256","archive","inputRows","sourceBytes","firstFailure")}),flush=True)

if __name__=="__main__":
    main()
