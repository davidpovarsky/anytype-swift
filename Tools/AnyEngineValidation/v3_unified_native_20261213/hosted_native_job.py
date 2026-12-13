#!/usr/bin/env python3
"""Stage and execute the single Root-bound current native sequence on xcode-27.

The request is inert until Root binds exact release/input hashes and a window.
This job never publishes, dispatches another workflow, signs, or selects accounts.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import runpy
import shutil
import signal
import stat
import sys
import time
import urllib.parse
import urllib.request

sys.dont_write_bytecode=True
GIB,MIB=1024**3,1024**2
FLOOR,RESERVE=2*GIB,512*MIB
OVERALL_SECONDS=20400
STAGE_SECONDS=1800
SOURCE_PREFIX="Tools/AnyEngineValidation/v3_unified_native_20261213"
ROOT=EVIDENCE=None
DEADLINE=None
STAGE_DEADLINE=None
STAGE_ACTIVE=True
STAGE_OVERHEAD=64*MIB
INPUT_BYTES=0
INITIAL_FREE=None
TOKEN=None
ACTIVE_URL=None
FIXED_CONTROLS={
    "run_current_native.py","hosted_native_inputs.py","current_native_graph.py",
    "runtime18_commands.py","native_resource_budget.py","runtime_go.py",
    "runtime_identity.py","native_dependencies.py","native_gateway.py","owned73bb.py",
    "collect_current_originals.py","assemble_current_native.py","native_abi.py",
}

def require(ok,why):
    if not ok:
        raise RuntimeError(why)

def remaining(stage,*,limit=None):
    deadline=min(DEADLINE,STAGE_DEADLINE) if STAGE_ACTIVE and STAGE_DEADLINE is not None else DEADLINE
    if limit is not None:
        deadline=min(deadline,limit)
    value=deadline-time.monotonic()
    require(value>0,"hosted_owner_deadline:"+stage)
    return value

def digest(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as stream:
        for part in iter(lambda:stream.read(MIB),b""):
            remaining("whole-input-hash")
            h.update(part)
    return h.hexdigest()

def write(path,value):
    path=Path(path)
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    require(path.parent.resolve()==path.parent,"physical_staging_parent")
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return {"path":str(path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"mode":0o600}

def relative(name):
    require(isinstance(name,str) and name and not name.startswith("/") and "\\" not in name
            and "\0" not in name and all(p not in ("",".","..") for p in name.split("/")),
            "relative_exact_staged_name")
    return Path(*name.split("/"))

def safe_file(path,maximum):
    path=Path(path)
    require(path.resolve()==path and path.is_file() and not path.is_symlink(),
            "physical_regular_published_input")
    s=path.lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1
            and s.st_size<=maximum,"owned_bounded_published_file")
    return s

def original_copy(source,destination,row,mode=None):
    before=safe_file(source,16*MIB)
    require(before.st_size==row["bytes"] and digest(source)==row["sha256"]
            and stat.S_IMODE(before.st_mode)==row["mode"],
            "whole_published_source_pin")
    destination.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    selected=stat.S_IMODE(before.st_mode) if mode is None else mode
    fd=os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,selected)
    with Path(source).open("rb") as src,os.fdopen(fd,"wb") as dst:
        os.fchmod(dst.fileno(),selected)
        while True:
            remaining("copy-published-source")
            part=src.read(MIB)
            if not part:
                break
            dst.write(part)
        dst.flush()
        os.fsync(dst.fileno())
    after=Path(source).lstat()
    keys=("st_dev","st_ino","st_size","st_mode","st_uid","st_gid","st_nlink","st_mtime_ns","st_ctime_ns")
    require(all(getattr(before,k)==getattr(after,k) for k in keys)
            and digest(destination)==row["sha256"],"whole_original_copy_unchanged")
    return {"relativePath":destination.relative_to(ROOT/"inputs").as_posix()
                if destination.is_relative_to(ROOT/"inputs") else destination.name,
            "bytes":row["bytes"],"sha256":row["sha256"],"mode":selected}

def allowed_url(url,role,initial=False):
    parsed=urllib.parse.urlparse(url)
    require(parsed.scheme=="https" and not parsed.username and not parsed.password and not parsed.fragment,
            "HTTPS_artifact_source_only")
    if initial:
        if role=="goArchive":
            require(url=="https://go.dev/dl/go1.27.4.darwin-arm64.tar.gz","exact_official_go_archive_url")
        else:
            require(parsed.netloc=="api.github.com" and not parsed.query
                    and re.fullmatch(r"/repos/davidpovarsky/anytype-swift/releases/assets/[0-9]+",parsed.path),
                    "exact_owner_repository_release_asset")
    elif role=="goArchive":
        require(parsed.netloc in ("go.dev","dl.google.com"),"official_go_redirect_only")
    else:
        require(parsed.netloc in ("api.github.com","github.com","release-assets.githubusercontent.com",
                                  "objects.githubusercontent.com")
                or parsed.netloc.endswith(".githubusercontent.com"),"GitHub_asset_redirect_only")
    return parsed

class ExactAssetRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,request,fp,code,message,headers,newurl):
        allowed_url(newurl,ACTIVE_URL["role"])
        answer=super().redirect_request(request,fp,code,message,headers,newurl)
        if answer is not None and urllib.parse.urlparse(newurl).netloc!="api.github.com":
            for group in (answer.headers,answer.unredirected_hdrs):
                for key in list(group):
                    if key.lower()=="authorization":
                        del group[key]
        return answer

def download_artifact(role,row,target):
    global ACTIVE_URL
    require(set(row)=={"url","bytes","sha256"} and type(row["bytes"]) is int
            and 0<row["bytes"]<=512*MIB and re.fullmatch(r"[0-9a-f]{64}",row["sha256"]),
            "closed_exact_bounded_asset")
    allowed_url(row["url"],role,initial=True)
    deadline=min(time.monotonic()+900,DEADLINE,STAGE_DEADLINE)
    remaining("artifact-download:"+role,limit=deadline)
    target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    headers={"User-Agent":"Pinkha-Current-Native-CI"}
    if role!="goArchive":
        require(TOKEN and isinstance(TOKEN,str),"existing_GitHub_actions_read_token")
        headers.update({"Accept":"application/octet-stream","Authorization":"Bearer "+TOKEN,
                        "X-GitHub-Api-Version":"2022-11-28"})
    ACTIVE_URL={"role":role}
    request=urllib.request.Request(row["url"],headers=headers)
    opener=urllib.request.build_opener(ExactAssetRedirect())
    count=0
    h=hashlib.sha256()
    fd=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as output:
        with opener.open(request,timeout=min(30,remaining("artifact-open:"+role,limit=deadline))) as response:
            final=allowed_url(response.geturl(),role)
            require(response.status==200,"complete_artifact_HTTP200_required")
            while True:
                remaining("artifact-block:"+role,limit=deadline)
                require(shutil.disk_usage(ROOT).free>=FLOOR+RESERVE,"artifact_live_and_concurrent_floor")
                block=response.read(MIB)
                if not block:
                    break
                count+=len(block)
                require(count<=row["bytes"],"artifact_exceeds_bound_length")
                h.update(block)
                output.write(block)
        output.flush()
        os.fsync(output.fileno())
    require(count==row["bytes"] and h.hexdigest()==row["sha256"],"downloaded_whole_asset_identity")
    require(digest(target)==row["sha256"],"whole_download_readback")
    receipt=dict(row,localPath=str(target),wholeBytesVerified=True,
                 finalHost=final.netloc,credentialMaterialRetained=False)
    write(EVIDENCE/(role+"-download.json"),receipt)
    return {"relativePath":target.relative_to(ROOT/"inputs").as_posix(),
            "bytes":count,"sha256":h.hexdigest(),"mode":0o600}

def interruption(signum,frame):
    raise InterruptedError("original_hosted_job_signal:"+str(signum))

class StagePoll:
    def __init__(self,original,owner,deadline):
        self.original,self.owner,self.deadline=original,owner,deadline
    def disk_usage(self,path):
        require(time.monotonic()<self.deadline,"bounded_native_stage_deadline")
        total=0
        for group in self.owner.root.iterdir():
            log=group/"original.log"
            if log.exists():
                require(log.is_file() and not log.is_symlink() and log.stat().st_size<=8*MIB,
                        "finite_staging_original_log")
                total+=log.stat().st_size
        require(total<=32*MIB,"finite_staging_logs_total")
        actual=self.original.disk_usage(path)
        require(actual.free>=FLOOR+RESERVE,"original_staging_floor_and_reserve")
        return actual
    def __getattr__(self,name):
        return getattr(self.original,name)


def qualified_inputs(request,template):
    fixed={"goArchive","nativeDependenciesArchive",
           "source.manifest","source.modes","source.baseManifest","source.e305Manifest",
           "source.e305Overlay","source.deltaIndex","source.deltaArchive","source.baseArchive","source.abiContract"}
    require(isinstance(request["assets"],dict) and isinstance(request["repositoryInputs"],dict)
            and len(request["assets"])<=8 and len(request["repositoryInputs"])<=20,
            "finite_source_input_roles")
    roles=set(request["assets"])|set(request["repositoryInputs"])
    require(not(set(request["assets"])&set(request["repositoryInputs"]))
            and set(request["inputBindings"])==roles
            and len(roles)==len(fixed) and set(request["inputBindings"].values())==fixed,
            "exact_complete_unique_input_bindings")
    targets=set()
    total=0
    for role in sorted(roles):
        require(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9-]{0,63}",role),"fixed_safe_input_role")
        row=(request["assets"] if role in request["assets"] else request["repositoryInputs"])[role]
        target=relative(row["relativePath"]).as_posix()
        require(target not in targets,"unique_input_destination")
        targets.add(target)
        selector=request["inputBindings"][role]
        frozen=template["source"][selector.split(".",1)[1]] if selector.startswith("source.") else template[selector]
        require(set(frozen)=={"relativePath","bytes","sha256","mode"}
                and frozen["relativePath"]==target and frozen["mode"]==0o600,
                "frozen_input_relative_custody")
        if role in request["assets"]:
            require(set(row)=={"relativePath","artifact"},"closed_asset_role")
            payload=row["artifact"]
            require(set(payload)=={"url","bytes","sha256"} and type(payload["bytes"]) is int
                    and 0<payload["bytes"]<=512*MIB,"bounded_asset_role")
            allowed_url(payload["url"],role,initial=True)
            require((selector=="goArchive")==(role=="goArchive"),"official_go_role_binding")
        else:
            require(set(row)=={"relativePath","path","bytes","sha256","mode"}
                    and row["path"].startswith(SOURCE_PREFIX+"/inputs/")
                    and relative(row["path"]).as_posix()==row["path"]
                    and row["mode"] in (0o644,0o755)
                    and type(row["bytes"]) is int and 0<row["bytes"]<=16*MIB,
                    "closed_published_input_role")
            payload=row
        require(re.fullmatch(r"[0-9a-f]{64}",payload["sha256"])
                and all(frozen[k]==payload[k] for k in ("bytes","sha256")),
                "whole_input_binding_before_any_stage")
        total+=payload["bytes"]
    require(0<total<=1024*MIB,"finite_current_native_inputs_cap")
    return total

def main():
    global ROOT,EVIDENCE,DEADLINE,STAGE_DEADLINE,STAGE_ACTIVE,INITIAL_FREE,INPUT_BYTES,TOKEN
    parser=argparse.ArgumentParser()
    parser.add_argument("--request",type=Path,required=True)
    parser.add_argument("--request-sha",required=True)
    args=parser.parse_args()
    require(sys.flags.isolated==1 and sys.version_info[:2]==(3,12)
            and platform.system()=="Darwin" and platform.machine()=="arm64","actual_isolated_hosted_apple_python312")
    started=time.time()
    DEADLINE=time.monotonic()+OVERALL_SECONDS
    workspace=Path(os.environ["GITHUB_WORKSPACE"]).resolve()
    require(os.environ.get("GITHUB_ACTIONS")=="true" and re.fullmatch(r"[0-9]+",os.environ["GITHUB_RUN_ID"])
            and re.fullmatch(r"[1-9][0-9]*",os.environ["GITHUB_RUN_ATTEMPT"])
            and re.fullmatch(r"[0-9a-f]{40}",os.environ["GITHUB_SHA"]),"actual_GitHub_Actions_identity")
    require(args.request==workspace/SOURCE_PREFIX/"request.json","fixed_root_published_request")
    safe_file(args.request,8*MIB)
    require(digest(args.request)==args.request_sha,"whole_root_request_pin")
    request=json.loads(args.request.read_text())
    require(request["schema"]=="pinkha-current-native-hosted-request-v1"
            and request["readyToExecute"] is True and request["maximumInvocations"]==1
            and request["runtimeAcceptance"] is False and request["applicationBuilds"]==0
            and request["signingActions"]==0 and isinstance(request["rootWindow"],str)
            and request["rootWindow"],"actual_root_one_operation_window")
    require(set(request["controls"])==FIXED_CONTROLS
            and request["jobCaller"]["sha256"]==digest(Path(__file__))
            and request["jobCaller"]["path"]==SOURCE_PREFIX+"/hosted_native_job.py",
            "published_current_job_and_exact_controls")
    require(Path(__file__).resolve()==workspace/relative(request["jobCaller"]["path"]),
            "actual_published_job_source")
    template=request["bindingTemplate"]
    require(template["readyToExecute"] is False and template["maximumInvocations"]==1
            and template["minimumFreeBytesBeforeNative"]==24*GIB
            and template["concurrentGrowthReserveBytes"]==RESERVE
            and template["anytypeConsumerCommit"]==request["anytypeConsumerCommit"]
            and re.fullmatch(r"[0-9a-f]{40}",request["anytypeConsumerCommit"])
            and re.fullmatch(r"[0-9a-f]{40}",request["producerPublicationCommit"]),
            "inactive_frozen_native_template")
    manifest_sha=template["source"]["manifest"]["sha256"]
    require(re.fullmatch(r"[0-9a-f]{64}",manifest_sha),"complete_final_native_source_pin")
    temp=Path(os.environ["RUNNER_TEMP"]).resolve()
    require(temp.is_dir() and temp.stat().st_uid==os.getuid() and workspace.stat().st_uid==os.getuid(),
            "actual_physical_runner_roots")
    ROOT=temp/("pinkha-current-native-"+manifest_sha[:12]+"-"+os.environ["GITHUB_RUN_ID"]
               +"-"+os.environ["GITHUB_RUN_ATTEMPT"])
    require(not ROOT.exists() and not ROOT.is_symlink(),"single_fresh_hosted_native_namespace")
    INPUT_BYTES=qualified_inputs(request,template)
    for name,row in request["controls"].items():
        require(set(row)=={"path","bytes","sha256","mode"}
                and row["path"]==SOURCE_PREFIX+"/controls/"+name
                and type(row["bytes"]) is int and 0<row["bytes"]<=2*MIB
                and re.fullmatch(r"[0-9a-f]{64}",row["sha256"])
                and row["mode"] in (0o644,0o755),"whole_published_control_schema")
    INITIAL_FREE=shutil.disk_usage(temp).free
    require(INITIAL_FREE>=24*GIB+INPUT_BYTES+STAGE_OVERHEAD+RESERVE,"fresh_original_native_plus_exact_staging_admission")
    ROOT.mkdir(mode=0o700)
    for leaf in ("controls","inputs","phases","owner","stage"):
        (ROOT/leaf).mkdir(mode=0o700)
    EVIDENCE=ROOT/"stage"
    STAGE_DEADLINE=min(DEADLINE,time.monotonic()+STAGE_SECONDS)
    stage_deadline=STAGE_DEADLINE
    result={"status":"FAIL","requestSHA256":args.request_sha,"jobCallerSHA256":digest(Path(__file__)),
            "runId":os.environ["GITHUB_RUN_ID"],"runAttempt":os.environ["GITHUB_RUN_ATTEMPT"],
            "job":os.environ["GITHUB_JOB"],"workflowSourceCommit":os.environ["GITHUB_SHA"],
            "anytypeConsumerCommit":request["anytypeConsumerCommit"],"rootWindow":request["rootWindow"],
            "initialFreeBytes":INITIAL_FREE,"declaredInputBytes":INPUT_BYTES,
            "commands":[],"allKnownGroupsClosed":True,"currentNativeProduct":False}
    owner=None
    module=None
    previous_handlers={}
    completed_phases=[]
    current_phase=None
    try:
        controls={}
        for name,row in request["controls"].items():
            require(row["path"]==SOURCE_PREFIX+"/controls/"+name,"fixed_published_control_path")
            controls[name]=original_copy(workspace/relative(row["path"]),ROOT/"controls"/name,row)
        require(controls["owned73bb.py"]["sha256"]=="73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a",
                "original_command_owner")
        original_copy(Path(__file__),ROOT/"job.original.py",request["jobCaller"],0o600)
        original_copy(args.request,ROOT/"request.original.json",
                      {"bytes":args.request.stat().st_size,"sha256":args.request_sha,
                       "mode":stat.S_IMODE(args.request.stat().st_mode)},0o600)
        spec=importlib.util.spec_from_file_location("current_native_stage_original73bb",ROOT/"controls/owned73bb.py")
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        owner=module.Commands(EVIDENCE/"owned-commands",workspace)
        original_shutil=module.shutil
        module.shutil=StagePoll(original_shutil,owner,stage_deadline)
        for number in (signal.SIGTERM,signal.SIGINT):
            previous_handlers[number]=signal.signal(number,interruption)
        owner.environment=dict(os.environ,DEVELOPER_DIR="/Applications/Xcode_27.app/Contents/Developer")
        owner.environment["PATH"]="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
        def command(label,argv,timeout=30):
            require(time.monotonic()<stage_deadline,"original_stage_phase_deadline")
            log,outcome=owner.run(list(map(str,argv)),label,timeout=timeout)
            result["commands"].append(outcome)
            return log.read_text()
        require(command("actual-workflow-head",["git","rev-parse","HEAD"]).strip()==os.environ["GITHUB_SHA"],
                "actual_checked_out_workflow_source")
        command("actual-producer-publication-ancestor",
                ["git","merge-base","--is-ancestor",request["producerPublicationCommit"],os.environ["GITHUB_SHA"]])
        selection=request["nativeSourceAuthority"]
        require(selection=={
            "publicationCommit":"68d9c96c5799e698b6a196c42632b317978972fe",
            "path":"Tools/AnyEngineValidation/v3_unified_native_20261213/inputs/native-source-map.json",
            "gitBlob":"e352da1ab78b70f3b9e13136ed2a9975779c5af0",
            "bytes":1186360,"sha256":"8c84c1067a647be68a4aa2e40e79baab54b22a73257debc213c1ec26fd6f90b0",
        },"current_published_real_native5199_authority")
        command("actual-native-source-publication-ancestor",
                ["git","merge-base","--is-ancestor",selection["publicationCommit"],os.environ["GITHUB_SHA"]])
        authority=workspace/relative(selection["path"])
        authority_stat=safe_file(authority,2*MIB)
        require(authority_stat.st_size==selection["bytes"] and digest(authority)==selection["sha256"],
                "exact_native_git_source_map_at_actual_workflow_HEAD")
        authority_raw=authority.read_bytes()
        require(hashlib.sha256(authority_raw).hexdigest()==selection["sha256"]
                and hashlib.sha1(b"blob "+str(len(authority_raw)).encode()+bytes([0])+authority_raw).hexdigest()
                    ==selection["gitBlob"],"whole_published_map_Git_blob")
        original_copy(authority,ROOT/"native-source-map.original.json",
                      dict(selection,mode=stat.S_IMODE(authority_stat.st_mode)),0o600)
        result["nativeSourceAuthority"]=selection
        xcode=command("actual-selected-xcode",["xcodebuild","-version"]).strip()
        require(xcode=="Xcode 27.0\nBuild version 27A266a","actual_original_hosted_Xcode27")
        sdks={}
        for sdk in ("iphoneos","iphonesimulator"):
            version=command(sdk+"-identity",["xcrun","--sdk",sdk,"--show-sdk-version"]).strip()
            build=command(sdk+"-build",["xcrun","--sdk",sdk,"--show-sdk-build-version"]).strip()
            require(version=="27.0" and build,"actual_original_iOS27_SDK")
            sdks[sdk]={"version":version,"buildVersion":build}
        inputs={}
        for role,row in request["repositoryInputs"].items():
            require(row["path"].startswith(SOURCE_PREFIX+"/inputs/"),"published_source_input_prefix")
            target=ROOT/"inputs"/relative(row["relativePath"])
            inputs[role]=original_copy(workspace/relative(row["path"]),target,row,0o600)
        TOKEN=os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        for role,row in request["assets"].items():
            remaining("one-exact-asset")
            require(time.monotonic()<stage_deadline,"original_stage_download_bound")
            inputs[role]=download_artifact(role,row["artifact"],ROOT/"inputs"/relative(row["relativePath"]))
        TOKEN=None
        for name in ("GH_TOKEN","GITHUB_TOKEN"):
            os.environ.pop(name,None)
        require(all(group in owner.absent_groups for group in owner.groups),"all_staging_groups_closed")
        module.shutil=original_shutil
        owner_record={
            "schema":"pinkha-one-current-native-hosted-owner-v1","runId":result["runId"],
            "runAttempt":result["runAttempt"],"job":result["job"],
            "workflowSourceCommit":result["workflowSourceCommit"],"rootWindow":request["rootWindow"],
            "sourceManifestSHA256":manifest_sha,"startedAt":started,"deadlineAt":started+OVERALL_SECONDS,
            "nativePhaseOrder":["native-materialize","native-prepare","native-simulator","native-device","native-assemble"],
            "maximumNativeSequences":1,"cancelInProgress":False,"controllerPID":os.getpid(),
            "jobCallerSHA256":result["jobCallerSHA256"],"requestSHA256":args.request_sha,
        }
        ownerref=write(ROOT/"owner/owner.json",owner_record)
        ownerref={"relativePath":"owner/owner.json",**{k:ownerref[k] for k in ("bytes","sha256","mode")}}
        context={
            "nativeSourceAuthority":selection,
            "schema":"pinkha-current-native-hosted-context-v1","runId":result["runId"],
            "runAttempt":result["runAttempt"],"job":result["job"],"workflowSourceCommit":result["workflowSourceCommit"],
            "anytypeConsumerCommit":request["anytypeConsumerCommit"],"runnerUID":os.getuid(),"runnerGID":os.getgid(),
            "platform":platform.system(),"architecture":platform.machine(),
            "pythonExecutable":str(Path(sys.executable).resolve()),"pythonVersion":platform.python_version(),
            "developerDir":"/Applications/Xcode_27.app/Contents/Developer","expectedXcodeVersion":xcode,
            "sdkIdentities":sdks,"sourceManifestSHA256":manifest_sha,
            "runnerTempRoot":str(temp),"workspaceRoot":str(workspace),"runRoot":str(ROOT),
            "inputsRoot":str(ROOT/"inputs"),"sourceRoot":str(ROOT/"source"),
            "phasesRoot":str(ROOT/"phases"),"ownerDirectory":str(ROOT/"owner"),
        }
        contextref=write(ROOT/"context.json",context)
        bound=dict(template)
        bound.update(readyToExecute=True,workflowSourceCommit=result["workflowSourceCommit"],
                     rootWindow=request["rootWindow"],ownerRef=ownerref,controls=controls,
                     requiredControlNames=sorted(FIXED_CONTROLS))
        for role,row in inputs.items():
            selector=request["inputBindings"][role]
            require(selector in ("goArchive","nativeDependenciesArchive") or selector.startswith("source."),
                    "fixed_native_input_binding_role")
            if selector.startswith("source."):
                key=selector.removeprefix("source.")
                require(key in ("manifest","modes","baseManifest","e305Manifest","e305Overlay",
                                "deltaIndex","deltaArchive","baseArchive","abiContract"),"fixed_source_input_field")
                require(bound["source"][key]==row,"whole_frozen_source_input_equals_staging")
            else:
                require(bound[selector]==row,"whole_frozen_tool_input_equals_staging")
        require(set(request["inputBindings"])==set(inputs),"complete_source_input_binding_join")
        boundref=write(ROOT/"binding.json",bound)
        require(time.monotonic()<STAGE_DEADLINE,"complete_stage_within_original_bound")
        STAGE_ACTIVE=False
        result.update(status="PASS_CURRENT_NATIVE_STAGE_NOT_A_PRODUCT",
                      context=contextref,binding=boundref,inputs=inputs,controls=controls,
                      allKnownGroupsClosed=True,ownedGroups=owner.groups,
                      positivelyAbsentGroups=sorted(owner.absent_groups),freeBytesAfter=shutil.disk_usage(ROOT).free)
        write(EVIDENCE/"receipt.json",result)
        for phase in owner_record["nativePhaseOrder"]:
            require(time.time()<owner_record["deadlineAt"],"whole_hosted_owner_remaining")
            current_phase=phase
            original_argv=sys.argv
            sys.argv=[str(ROOT/"controls/run_current_native.py"),"--context",str(ROOT/"context.json"),
                      "--context-sha",contextref["sha256"],"--binding",str(ROOT/"binding.json"),
                      "--binding-sha",boundref["sha256"],"--phase",phase]
            try:
                runpy.run_path(str(ROOT/"controls/run_current_native.py"),run_name="__main__")
            finally:
                sys.argv=original_argv
            closure_path=ROOT/"phases"/phase/"phase-closure.json"
            safe_file(closure_path,16*MIB)
            closure=json.loads(closure_path.read_text())
            require(closure["status"]=="PASS_NATIVE_PHASE_AND_ORIGINAL_COLLECTION"
                    and closure["bindingSHA256"]==boundref["sha256"] and closure["ownerRef"]==ownerref
                    and closure["allKnownGroupsClosed"] is True and closure["firstFailure"] is None,
                    "actual_phase_original_collection_closed")
            completed_phases.append({"phase":phase,"path":str(closure_path),
                                     "bytes":closure_path.stat().st_size,"sha256":digest(closure_path)})
            current_phase=None
        result={"status":"PASS_CURRENT_TWO_ARM_NATIVE_SEQUENCE_NOT_APP_ACCEPTANCE",
                "requestSHA256":args.request_sha,"context":contextref,"binding":boundref,
                "sourceManifestSHA256":manifest_sha,"runId":context["runId"],
                "runAttempt":context["runAttempt"],"job":context["job"],
                "completedPhases":completed_phases,"allKnownGroupsClosed":True,
                "assembledPhaseClosure":{"path":str(ROOT/"phases/native-assemble/phase-closure.json"),
                    "sha256":digest(ROOT/"phases/native-assemble/phase-closure.json")},
                "x86_64SimulatorBuilt":False,"generatedInvocationLinked":False,
                "currentNativeHTTPAcceptance":False,"applicationAcceptanceClaimed":False}
        write(ROOT/"job-receipt.json",result)
    except BaseException as exc:
        TOKEN=None
        STAGE_ACTIVE=False
        stage_closed=owner is None or set(owner.groups)<=owner.absent_groups
        native_closed=True if current_phase is None else None
        native_terminal=None
        if current_phase is not None:
            path=ROOT/"phases"/current_phase/"evidence/receipt.json"
            try:
                safe_file(path,8*MIB)
                terminal=json.loads(path.read_text())
                require(terminal["phase"]==current_phase and terminal["bindingSHA256"]==boundref["sha256"]
                        and terminal["ownerRef"]==ownerref,"actual_current_phase_failure_receipt")
                native_closed=terminal["allKnownGroupsClosed"]
                native_terminal={"path":str(path),"bytes":path.stat().st_size,"sha256":digest(path),
                                 "status":terminal["status"],"allKnownGroupsClosed":native_closed}
            except BaseException as diagnostic:
                native_terminal={"status":"ORIGINAL_TERMINAL_NOT_AVAILABLE",
                                 "type":type(diagnostic).__name__,"message":str(diagnostic)}
        result.update(status="FAIL",failure={"type":type(exc).__name__,"message":str(exc)},
                      stagingGroupsClosed=stage_closed,startedNativePhase=current_phase,
                      completedPhases=completed_phases,currentNativeTerminal=native_terminal,
                      allKnownGroupsClosed=(native_closed if stage_closed else False),
                      freeBytesAfter=shutil.disk_usage(ROOT).free)
        write(ROOT/"job-failure.json",result)
        raise
    finally:
        if module is not None and "original_shutil" in locals():
            module.shutil=original_shutil
        for number,handler in previous_handlers.items():
            signal.signal(number,handler)
        print(json.dumps({"status":result["status"],"runRoot":str(ROOT),
                          "sourceManifestSHA256":manifest_sha,
                          "applicationAcceptanceClaimed":False}),flush=True)

if __name__=="__main__":
    main()
