"""Authenticate the actual current MVS selection without historical module-count credit."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import re
import hosted_native_inputs as inputs

MAIN = {
    "github.com/anyproto/any-sync":"sync",
    "github.com/anyproto/anytype-heart":"heart",
    "github.com/anyproto/any":"any",
    "github.com/anyproto/any-sync-sdk":"any/.runtime-artifacts/sdk-source",
}
MODULE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._~!/+@-]*")
VERSION = re.compile(r"v[0-9][A-Za-z0-9._+~-]*")
H1 = re.compile(r"h1:[A-Za-z0-9+/]{43}=")

def require(value, why):
    if not value:
        raise ValueError(why)

def stream(raw):
    decoder=json.JSONDecoder(object_pairs_hook=inputs.unique)
    rows=[]
    progress=[]
    offset=0
    require(len(raw)<=64*inputs.MIB,"bounded_original_go_json_log")
    while offset<len(raw):
        while offset<len(raw) and raw[offset].isspace():
            offset+=1
        if offset==len(raw):
            break
        if raw[offset]=="{":
            row,end=decoder.raw_decode(raw,offset)
            require(isinstance(row,dict),"go_json_object_required")
            rows.append(row)
            require(len(rows)<=4096,"bounded_current_module_count")
            offset=end
        else:
            end=raw.find("\n",offset)
            require(end>=0,"complete_go_progress_line")
            line=raw[offset:end]
            parts=line.split(" ")
            require(len(parts)==4 and parts[:2]==["go:","downloading"]
                    and MODULE.fullmatch(parts[2]) and VERSION.fullmatch(parts[3]),
                    "unrecognized_non_json_go_output")
            progress.append(line)
            offset=end+1
    require(rows,"complete_nonempty_go_json_stream")
    return rows,progress

def graph_rows(path):
    rows,progress=stream(Path(path).read_text())
    by_name={}
    for row in rows:
        require(isinstance(row.get("Path"),str) and MODULE.fullmatch(row["Path"])
                and row["Path"] not in by_name and not row.get("Error"),
                "unique_successful_current_module_row")
        by_name[row["Path"]]=row
    return by_name,progress

def selection(rows,source):
    require(0<len(rows)<=4096,"finite_current_mvs")
    mains={k:v for k,v in rows.items() if v.get("Main")}
    require(set(mains)==set(MAIN),"exact_four_current_workspace_main_modules")
    selected={}
    for name,row in sorted(rows.items()):
        if name in MAIN:
            require(row.get("Main") is True and row.get("Dir")==str(source/MAIN[name])
                    and row.get("GoMod")==str(source/MAIN[name]/"go.mod")
                    and not row.get("Replace") and not row.get("Version"),
                    "exact_current_main_module:"+name)
            selected[name]={"Path":name,"Main":True,"Dir":row["Dir"],"GoMod":row["GoMod"]}
            continue
        effective=row.get("Replace",row)
        require(not effective.get("Main") and MODULE.fullmatch(effective["Path"])
                and VERSION.fullmatch(effective.get("Version",""))
                and VERSION.fullmatch(row.get("Version","")),"versioned_remote_dependency")
        require("Dir" not in effective or Path(effective["Dir"]).is_absolute(),"module_directory_shape")
        selected[name]={"Path":name,"Version":row["Version"],
                        "effectivePath":effective["Path"],"effectiveVersion":effective["Version"]}
        if "Replace" in row:
            selected[name]["Replace"]={"Path":effective["Path"],"Version":effective["Version"]}
    return selected

def cache_file(value,cache,pulse):
    path=Path(value)
    require(path.resolve()==path and path.is_relative_to(cache),"actual_private_module_cache_path")
    return inputs.file_ref(path,pulse=pulse)

def authenticate(root,source,workspace,go,environment,run,pulse):
    evidence=root/"evidence"
    before_log=run([go,"list","-m","-json","all"],"module-graph-before-authentication",
                   source,environment,600)
    before,progress=graph_rows(before_log)
    selected=selection(before,source)
    targets=sorted({(v["effectivePath"],v["effectiveVersion"])
                    for v in selected.values() if not v.get("Main")})
    require(targets and len(targets)<=2048,"finite_exact_current_remote_module_set")
    args=[path+"@"+version for path,version in targets]
    require(sum(len(x.encode())+1 for x in args)<=128*1024,"bounded_current_download_argv")
    auth=root/"module-authentication"
    auth.mkdir(mode=0o700)
    inputs.write_bytes(auth/"go.mod",b"module pinkha.invalid/current-native-authentication\n\ngo 1.27.4\n",0o644)
    auth_env=dict(environment,GOWORK="off")
    download_log=run([go,"mod","download","-json",*args],"authenticate-current-modules",
                     auth,auth_env,900)
    downloads,download_progress=stream(download_log.read_text())
    found={}
    cache=Path(environment["GOMODCACHE"])
    for row in downloads:
        key=(row.get("Path"),row.get("Version"))
        require(key in targets and key not in found and not row.get("Error")
                and H1.fullmatch(row.get("Sum","")) and H1.fullmatch(row.get("GoModSum","")),
                "actual_current_authenticated_module_result")
        directory=Path(row["Dir"])
        require(directory.resolve()==directory and directory.is_relative_to(cache)
                and directory.is_dir(),"authenticated_private_module_directory")
        refs={field:cache_file(row[field],cache,pulse) for field in ("Info","GoMod","Zip")}
        ziphash=Path(row["Zip"]+"hash")
        hash_ref=cache_file(ziphash,cache,pulse)
        require(ziphash.read_text().strip()==row["Sum"],"actual_go_module_ziphash")
        info=inputs.decode(Path(row["Info"]).read_bytes())
        require(info["Version"]==row["Version"],"downloaded_module_version")
        found[key]={"path":row["Path"],"version":row["Version"],"sum":row["Sum"],
                    "goModSum":row["GoModSum"],"dir":row["Dir"],"files":refs,
                    "zipHashFile":hash_ref,"origin":row.get("Origin")}
    require(set(found)==set(targets),"complete_actual_current_download_set")
    # The original source sums never change. Add authenticated sums only to the
    # private derived workspace, rejecting any conflicting original entry.
    target=workspace/"go.work.sum"
    before_sum=target.read_bytes()
    lines=before_sum.decode().splitlines()
    sums={}
    for line in lines:
        parts=line.split()
        require(len(parts)==3 and H1.fullmatch(parts[2]),"original_workspace_checksum_grammar")
        key=tuple(parts[:2])
        require(key not in sums or sums[key]==parts[2],"duplicate_conflicting_workspace_checksum")
        sums[key]=parts[2]
    additions=[]
    for row in found.values():
        for version,value in ((row["version"],row["sum"]),
                              (row["version"]+"/go.mod",row["goModSum"])):
            key=(row["path"],version)
            require(key not in sums or sums[key]==value,"original_checksum_conflicts_with_actual_authentication")
            if key not in sums:
                additions.append(row["path"]+" "+version+" "+value)
                sums[key]=value
    inputs.write_bytes(evidence/"workspace-before-authentication.sum",before_sum)
    if additions:
        updated=before_sum+(b"\n" if before_sum and not before_sum.endswith(b"\n") else b"")
        updated+=("\n".join(sorted(additions))+"\n").encode()
        inputs.write_bytes(workspace/"go.work.sum.authenticated",updated,0o644)
        (workspace/"go.work.sum.authenticated").replace(target)
    inputs.write_bytes(evidence/"workspace-after-authentication.sum",target.read_bytes())
    after_log=run([go,"list","-m","-json","all"],"module-graph",source,environment,600)
    after,after_progress=graph_rows(after_log)
    require(selection(after,source)==selected,"actual_current_mvs_selection_changed")
    canonical={}
    for name,row in after.items():
        if name in MAIN:
            canonical[name]=selected[name]
            continue
        effective=row.get("Replace",row)
        value=found[(effective["Path"],effective["Version"])]
        require(effective.get("Dir")==value["dir"]
                and effective.get("GoMod")==value["files"]["GoMod"]["path"],
                "actual_graph_cache_paths_differ_from_authenticated_download")
        for field,expected in (("Sum",value["sum"]),("GoModSum",value["goModSum"])):
            require(effective.get(field) in (None,expected),"actual_graph_checksum_conflict")
        canonical[name]=dict(selected[name],Dir=value["dir"],GoMod=value["files"]["GoMod"]["path"],
                             Sum=value["sum"],GoModSum=value["goModSum"])
    inputs.write_bytes(evidence/"module-graph.jsonstream",
        ("\n".join(json.dumps(after[name],sort_keys=True) for name in sorted(after))+"\n").encode())
    verification=run([go,"mod","verify"],"verify-current-module-cache",source,environment,300)
    require(verification.read_text().strip()=="all modules verified","whole_current_module_cache_verification")
    proof={"schema":"pinkha-current-native-module-authentication-v1",
           "status":"PASS_ACTUAL_CURRENT_MVS_AND_AUTHENTICATED_DOWNLOADS",
           "sourceManifestSHA256":environment["PINKHA_DUAL_MANIFEST"],
           "mainModules":{k:str(source/v) for k,v in MAIN.items()},
           "moduleCount":len(after),"remoteModuleCount":len(found),
           "selection":selected,"canonical":canonical,
           "downloads":[found[k] for k in sorted(found)],
           "originalGraphBefore":inputs.file_ref(before_log,pulse=pulse),
           "originalGraphAfter":inputs.file_ref(after_log,pulse=pulse),
           "moduleGraph":inputs.file_ref(evidence/"module-graph.jsonstream",pulse=pulse),
           "originalDownloadLog":inputs.file_ref(download_log,pulse=pulse),
           "originalVerifyLog":inputs.file_ref(verification,pulse=pulse),
           "privateWorkspaceSum":inputs.file_ref(target,pulse=pulse),
           "originalSourceSumsModified":False,"historicalModuleCountOrOmissionsUsed":False,
           "progressLines":{"before":progress,"download":download_progress,"after":after_progress},
           "authenticationEnvironment":{k:environment[k] for k in
              ("GOSUMDB","GOPROXY","GONOSUMDB","GONOPROXY","GOPRIVATE","GOINSECURE","GOTOOLCHAIN")}}
    inputs.write_json(evidence/"module-authentication.json",proof)
    return proof

def verify_preparation_authentication(path,expected_sha,source,cache,pulse=lambda:None):
    reference=inputs.file_ref(path,maximum=8*inputs.MIB,pulse=pulse)
    require(reference["sha256"]==expected_sha,"same_run_module_authentication_changed")
    proof=inputs.decode(Path(path).read_bytes())
    require(proof["status"]=="PASS_ACTUAL_CURRENT_MVS_AND_AUTHENTICATED_DOWNLOADS"
            and proof["mainModules"]=={k:str(source/v) for k,v in MAIN.items()}
            and proof["originalSourceSumsModified"] is False
            and proof["historicalModuleCountOrOmissionsUsed"] is False,"actual_same_run_authentication")
    for row in proof["downloads"]:
        require(Path(row["dir"]).resolve()==Path(row["dir"])
                and Path(row["dir"]).is_relative_to(cache),"same_owned_module_cache")
        for ref in (*row["files"].values(),row["zipHashFile"]):
            require(inputs.file_ref(ref["path"],pulse=pulse)==ref,"authenticated_cache_evidence_changed")
    return proof
