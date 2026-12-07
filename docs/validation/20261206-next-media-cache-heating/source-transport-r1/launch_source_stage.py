#!/usr/bin/env python3
"""One file-backed strict-SSH Media source stage; SOURCE ONLY until allocated."""
import argparse
import base64
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import shlex
import shutil
import signal
import socket
import stat
import subprocess
import sys
import time
import traceback

BASE=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
TRANSPORT_ROOT=BASE/"media-cache-heating-source-transport-r1"
CONTROL_ROOT="/Users/m1/builds/pinkha-next-media-source-controls-255b921a"
WORK="/Users/m1/builds/pinkha-next-media-cache-heating-255b921a"
AGENT="agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION="conv-255b921ab603498188a57fe1ea49dfdb"
RUN="chat-f5a7a372d31b4181a25a185af4a8ccc8"
ROOT_AGENT="agent-47d24eb4e77347f6a89ad79ed46edd17"
HOST="b9c3396a-d75c-4700-870e-9cb7387c97ae"
SOURCE="d2d747e40f3bf58d5a28ca019a1c1991831b10a1"
CONTROLLER_SHA="c8ed5176a29fab51dae47d06d97b7da811010d37603f8de56d7efdd3679c0c63"
SOURCE_SPEC_SHA="040bfb4c7785bac675abbbcd13545415edd59b2f4f4324b3e08f0224a3c097f2"
SUPERVISOR_SHA="a7f05b2f088a84854c4581a162dc27b7b9c84d5fcf946b3ce7f41284c591a57c"
BOOTSTRAP_SHA="4831621f4b3e643b3cf34c111d11163b87362c54e766463f296ff8818041fac2"
CANCEL_SHA="e550ab75654c7c73db368ec7eb0e59f1626c87d51fecdf71a8ffe343842fb6a4"
SNAPSHOT_SHA="005f2d052b30a13f567f394f8631de77f2dd99b8b054a370e12b6275802b04c8"
MIB=1024**2
HANDLED={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
START=time.monotonic()
HARD=START+1000
cancelled=None
children=[]
retired={}
handles={}
launch=None
cancel_attempted=False
remote_snapshot=None
code=125
a=argparse.ArgumentParser()
a.add_argument("--launch-spec",required=True)
a.add_argument("--launch-spec-sha256",required=True)
a.add_argument("--expected-launcher-sha256",required=True)
args=a.parse_args()
assert socket.gethostname()=="development-server" and os.getuid()==os.geteuid()==0
for value in (args.launch_spec_sha256,args.expected_launcher_sha256):
    assert re.fullmatch("[a-f0-9]{64}",value)

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def plain(path,limit):
    path=Path(path);before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink() and path.resolve()==path
    assert before.st_uid==0 and before.st_size<=limit
    raw=path.read_bytes();after=path.lstat()
    assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(
        after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    return raw

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def put(path,value):
    path=Path(path);temp=path.with_name(path.name+".next-"+str(os.getpid()))
    with temp.open("x") as f:
        json.dump(value,f,sort_keys=True,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
    os.replace(temp,path)

assert digest(plain(__file__,256*1024))==args.expected_launcher_sha256
specpath=Path(args.launch_spec)
assert specpath.is_relative_to(TRANSPORT_ROOT)
raw=plain(specpath,MIB)
assert digest(raw)==args.launch_spec_sha256
spec=json.loads(raw)
assert spec["schema"]=="pinkha.original-media-source-launch-spec/1"
assert spec["status"]=="ROOT_ALLOCATED_SOURCE_ONLY"
assert spec["root_agent_id"]==ROOT_AGENT and spec["agent_id"]==AGENT
assert spec["conversation_id"]==CONVERSATION and spec["run"]==RUN
assert spec["host"]==HOST and spec["workspace"]==WORK and spec["source"]==SOURCE
assert spec["controllerSHA256"]==CONTROLLER_SHA and spec["sourceSpecSHA256"]==SOURCE_SPEC_SHA
assert spec["supervisorSHA256"]==SUPERVISOR_SHA and spec["bootstrapSHA256"]==BOOTSTRAP_SHA
assert spec["cancelReaderSHA256"]==CANCEL_SHA and spec["closureReaderSHA256"]==SNAPSHOT_SHA
assert spec["launcherSHA256"]==args.expected_launcher_sha256 and spec["rootAuthorizationReference"]
assert re.fullmatch("[a-z0-9][a-z0-9-]{1,55}",spec["attempt"])
control=CONTROL_ROOT+"/"+spec["attempt"]
assert spec["control"]==control
assert spec["controllerPath"]==control+"/freeze_original_media_source.py"
assert spec["supervisorPath"]==control+"/source_supervisor.py"
assert spec["sourceSpecPath"]==control+"/source-stage-spec.json"
assert spec["allocationPath"]==control+"/source-stage-allocation.json"
assert spec["nativeTests"]==spec["generatorInvocations"]==spec["compilerCommands"]==spec["deviceActions"]==0
assert spec["ownDiskBytes"]==64*MIB and spec["ownMemoryBytes"]==256*MIB
assert spec["sourceWorkSeconds"]==600 and spec["sourceTotalSeconds"]==660 and spec["outerTotalSeconds"]==1000
assert re.fullmatch("[a-f0-9]{64}",spec["allocationSHA256"])
allocation_path=Path(spec["allocationGCPPath"])
assert allocation_path.parent==TRANSPORT_ROOT
allocation_raw=plain(allocation_path,MIB)
assert digest(allocation_raw)==spec["allocationSHA256"]
allocation=json.loads(allocation_raw)
assert allocation["schema"]=="pinkha.original-media-source-stage-allocation/1"
assert allocation["status"]=="EXPLICIT_ROOT_SOURCE_STAGE_ALLOCATION" and allocation["root_agent_id"]==ROOT_AGENT
assert allocation["agent_id"]==AGENT and allocation["conversation_id"]==CONVERSATION and allocation["run"]==RUN
assert allocation["host"]==HOST and allocation["attempt"]==spec["attempt"] and allocation["sourceSHA"]==SOURCE
assert allocation["sourceStageControllerSHA256"]==CONTROLLER_SHA and allocation["sourceStageSpecSHA256"]==SOURCE_SPEC_SHA
assert allocation["sourceStageSupervisorSHA256"]==SUPERVISOR_SHA
assert allocation["rootAuthorizationReference"]==spec["rootAuthorizationReference"]
assert allocation["ownDiskBytes"]==64*MIB and allocation["ownMemoryBytes"]==256*MIB
assert allocation["nativeTests"]==0 and allocation["noGeneratorCompilerOrDevice"] is True
expected_reviews={
 "root-source-stage-review":{"path":str(BASE/"media-cache-heating-baseline-source-stage-r2/root-source-stage-review-r2.json"),"sha256":"dc464a98bec2c6fa472ab51eebd65889fe74f5ab60714c79dac641d06810bcb2"},
 "producer-fence-peer-review":{"path":str(BASE/"pdf-media-original-read-fence-r2-review.json"),"sha256":"25f51cbc4cf8b2a837074d964bf0f31346203d073c4a880136623c8ea62b9dc6"},
 "git-chain-peer-review":{"path":str(BASE/"media-source-stage-research-review-r1.json"),"sha256":"bb4c79508ccfd1edc4994f3928946629fe314381ec961d4f55b2570f4f8bc8d8"}
}
assert spec["reviewInputs"]==expected_reviews
for name,item in expected_reviews.items():
    assert digest(plain(item["path"],MIB))==item["sha256"],name
route_path=BASE/"media-cache-heating-runtime-supervisor-source-r1/existing-ubuntu-mac2-route-binding.json"
assert digest(plain(route_path,MIB))=="4337447b6c456b24b72bf06c8d6387959f9b991cc2ab8c891af104b2b947c515"
assert spec["routeBindingSHA256"]=="4337447b6c456b24b72bf06c8d6387959f9b991cc2ab8c891af104b2b947c515"
bootstrap_code=plain(TRANSPORT_ROOT/"control_bootstrap.py",64*1024).decode()
assert digest(bootstrap_code.encode())==BOOTSTRAP_SHA
CANCEL_CODE=plain(TRANSPORT_ROOT/"cancel_source.py",64*1024).decode()
assert digest(CANCEL_CODE.encode())==CANCEL_SHA
SNAPSHOT_CODE=plain(TRANSPORT_ROOT/"read_source_closure.py",64*1024).decode()
assert digest(SNAPSHOT_CODE.encode())==SNAPSHOT_SHA
fixed_inputs={
 "freeze_original_media_source.py":(BASE/"media-cache-heating-baseline-source-stage-r2/freeze_original_media_source.py",CONTROLLER_SHA),
 "source-stage-spec.json":(BASE/"media-cache-heating-baseline-source-stage-r2/source-stage-spec.json",SOURCE_SPEC_SHA),
 "source_supervisor.py":(TRANSPORT_ROOT/"source_supervisor.py",SUPERVISOR_SHA),
 "public-input-manifest.json":(BASE/"media-cache-heating-baseline-source-stage-r1/public-input-manifest.json","1d9ca5a54c3776e3a112e763c52f6eb4998b2ce46a5d778baa45e856f061dc41"),
 "original-sdk-stage-contract.json":(BASE/"media-cache-heating-baseline-source-stage-r1/original-sdk-stage-contract.json","6accf39b3aa78a9340166d1df043266dde76a5bbde73cf9308bf16d18aaa9f51"),
 "original-runtime-host-recipe.json":(BASE/"media-cache-heating-baseline-source-stage-r1/original-runtime-host-recipe.json","cf21bbdd85e82a2a12744c688a5f7fd47e0a3aab7668a408f6df2cea519a4649"),
 "genuine-sdk-source-binding.json":(BASE/"media-cache-heating-baseline-source-stage-r1/genuine-sdk-source-binding.json","a2fac01466430bfaeb9c5f69de372fb4ed49ec6506e7ad8a0b92a25eaf745677")
}
source_spec=json.loads(plain(fixed_inputs["source-stage-spec.json"][0],MIB))
assert len(source_spec["reviewInputs"])==6
for item in source_spec["reviewInputs"]:
    assert Path(item["name"]).name==item["name"]
    fixed_inputs["review-inputs/"+item["name"]]=(BASE/"media-cache-heating-baseline-source-stage-r1/review-inputs"/item["name"],item["sha256"])
payload_files={}
for name,(path,expected) in fixed_inputs.items():
    data=plain(path,MIB);assert digest(data)==expected,name
    payload_files[name]={"bytes":len(data),"sha256":expected,"base64":base64.b64encode(data).decode()}
payload_files["source-stage-allocation.json"]={"bytes":len(allocation_raw),"sha256":spec["allocationSHA256"],"base64":base64.b64encode(allocation_raw).decode()}
assert len(payload_files)==14 and sum(x["bytes"] for x in payload_files.values())<=MIB
payload={"schema":"pinkha.original-media-source-control-payload/1","agent_id":AGENT,"conversation_id":CONVERSATION,
         "run":RUN,"sourceSHA":SOURCE,"attempt":spec["attempt"],"controllerSHA256":CONTROLLER_SHA,
         "sourceSpecSHA256":SOURCE_SPEC_SHA,"supervisorSHA256":SUPERVISOR_SHA,"files":payload_files}
payload_raw=(json.dumps(payload,sort_keys=True)+"\n").encode()
assert len(payload_raw)<=2*MIB
parent=BASE/"media-cache-heating-source-stage-execution"
assert BASE.is_dir() and BASE.resolve()==BASE and BASE.stat().st_uid==0
if not os.path.lexists(parent):parent.mkdir(mode=0o700)
assert parent.is_dir() and not parent.is_symlink() and parent.resolve()==parent and parent.stat().st_uid==0
attempt_root=parent/spec["attempt"]
assert not os.path.lexists(attempt_root)
assert shutil.disk_usage(BASE).free>64*MIB
attempt_root.mkdir(mode=0o700)
payload_path=attempt_root/"control-payload.json"
with payload_path.open("xb") as f:
    f.write(payload_raw);f.flush();os.fsync(f.fileno())
r={"schema":"pinkha.original-media-source-gcp-launch/1","agent_id":AGENT,"conversation_id":CONVERSATION,
   "run":RUN,"specSHA256":args.launch_spec_sha256,"launcherSHA256":args.expected_launcher_sha256,
   "source":SOURCE,"attempt":spec["attempt"],"phase":"source","started":now(),
   "status":"PREPARING_ONE_EXACT_SOURCE_LAUNCH","commands":[],"automaticRetry":False,
   "nativeTests":0,"generatorInvocations":0,"compilerCommands":0,"deviceActions":0,
   "GCPBudget":{"diskBytes":64*MIB,"memoryBytes":256*MIB},"remoteSignalsFromReceiptIDs":False,
   "payload":{"path":str(payload_path),"bytes":len(payload_raw),"sha256":digest(payload_raw)},
   "inputIdentities":{name:{"bytes":v["bytes"],"sha256":v["sha256"]} for name,v in payload_files.items()},
   "reviewInputs":expected_reviews,"routeBindingSHA256":spec["routeBindingSHA256"]}
def save():
    put(attempt_root/"receipt.json",r)

def absent(pid,group=False):
    try:
        (os.killpg if group else os.kill)(pid,0);return False
    except ProcessLookupError:return True
    except PermissionError:return False

def on_signal(number,frame):
    global cancelled
    if cancelled is None:cancelled=int(number)
    r.setdefault("signals",[]).append({"signal":int(number),"at":now()})

def ssh_argv(code_string):
    return ["sudo","-n","-u","ubuntu","-H","ssh","-T","-o","BatchMode=yes",
            "-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=6","scaleway-mac-2",
            shlex.join(["/usr/bin/python3","-c",code_string])]

def start(label,argv,stdin_path=None):
    global launch
    assert re.fullmatch("[a-z0-9-]+",label) and time.monotonic()<HARD
    row={"label":label,"argv":argv,"started":now(),"launchStarted":False}
    r["commands"].append(row);save()
    out=err=None;p=None;input_stream=None
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,HANDLED)
    try:
        out=(attempt_root/(label+".stdout")).open("xb")
        err=(attempt_root/(label+".stderr")).open("xb")
        if label=="one-source-launch" and cancelled is not None:
            raise InterruptedError("Cancellation recorded before source launch registration")
        if stdin_path is not None:
            assert Path(stdin_path)==payload_path
            fd=os.open(stdin_path,os.O_RDONLY|os.O_NOFOLLOW)
            input_stream=os.fdopen(fd,"rb")
            st=os.fstat(fd)
            assert stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_size==len(payload_raw)
        inherited=sorted(int(x) for x in previous)
        envelope=("import os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,"
                  +repr(inherited)+");os.execvpe(sys.argv[1],sys.argv[1:],os.environ)")
        row["launchStarted"]=True
        p=subprocess.Popen([sys.executable,"-c",envelope,*argv],stdin=input_stream if input_stream is not None else subprocess.DEVNULL,
            stdout=out,stderr=err,start_new_session=True)
        children.append((label,p));handles[id(p)]=(out,err,row)
        if label=="one-source-launch":launch=p
        row.update(pid=p.pid,pgid=p.pid,samePIDExecEnvelope=True,inheritedMask=inherited)
        save()
        return p
    except BaseException as error:
        row["launchError"]=repr(error)
        if p is None:
            row["launchIdentityUnknown"]=row["launchStarted"]
            for f in (out,err):
                if f is not None:f.close()
        save()
        raise
    finally:
        try:
            if input_stream is not None:input_stream.close()
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,previous)

def reap(p):
    if id(p) in retired:return True
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,HANDLED)
    try:
        pid,status,usage=os.wait4(p.pid,os.WNOHANG)
        assert pid in (0,p.pid)
        if not pid:return False
        p.returncode=os.waitstatus_to_exitcode(status)
        v={"pid":p.pid,"pgid":p.pid,"exit":p.returncode,"waitStatus":status,
           "parentReaped":True,"signalAuthorityRetired":True,
           "childMaxRSSBytes":int(usage.ru_maxrss)*1024,"retiredAt":now(),
           "pidAbsent":absent(p.pid),"groupAbsent":absent(p.pid,True)}
        v["closureVerified"]=v["pidAbsent"] and v["groupAbsent"]
        retired[id(p)]=v;handles[id(p)][2].update(v)
        return True
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)

def observe(p):
    v=retired.get(id(p))
    numeric={"pidAbsent":absent(p.pid),"groupAbsent":absent(p.pid,True),"reacquiresOwnership":False}
    if v is None:return {"pid":p.pid,"pgid":p.pid,"parentReaped":False,"signalAuthorityRetired":False,**numeric}
    if not v["closureVerified"] and numeric["pidAbsent"] and numeric["groupAbsent"]:
        v.update(pidAbsent=True,groupAbsent=True,closureVerified=True,closureVerifiedAt=now())
    return {**v,"currentNumericObservation":numeric}

def wait_until(p,end,react_to_cancel=False):
    while time.monotonic()<min(end,HARD):
        if reap(p):return True
        if react_to_cancel and cancelled is not None:return False
        out,err,row=handles[id(p)]
        if sum((attempt_root/(row["label"]+suffix)).stat().st_size for suffix in (".stdout",".stderr"))>16*MIB:
            row["outputBudgetExceeded"]=True
            return False
        time.sleep(0.1)
    return False

def stop_local(p):
    # Only local actual SSH processes are signalled, never remote receipt IDs.
    for number,grace in ((signal.SIGTERM,3),(signal.SIGKILL,6)):
        if id(p) in retired or time.monotonic()>=HARD:break
        try:os.killpg(p.pid,number)
        except ProcessLookupError:pass
        handles[id(p)][2].setdefault("cleanupSignals",[]).append(int(number))
        if wait_until(p,time.monotonic()+grace):break
    return observe(p)

def finish_local(p):
    out,err,row=handles[id(p)]
    if row.get("outputHandlesClosed") is True:
        row.update(observe(p));return row
    errors=[]
    for f in (out,err):
        try:f.close()
        except BaseException as error:errors.append(repr(error))
    row.update(observe(p));row["finished"]=now();row["outputCloseErrors"]=errors
    row["outputHandlesClosed"]=not errors
    for kind in ("stdout","stderr"):
        path=attempt_root/(row["label"]+"."+kind)
        raw=plain(path,16*MIB)
        row[kind+"Bytes"]=len(raw);row[kind+"SHA256"]=digest(raw)
    save()
    return row

def run_small(label,code_string,seconds=45):
    child=start(label,ssh_argv(code_string))
    try:
        if not wait_until(child,time.monotonic()+seconds):
            raise TimeoutError("Finite owned "+label)
    finally:
        if id(child) not in retired:stop_local(child)
        row=finish_local(child)
    assert row["parentReaped"] and row["pidAbsent"] and row["groupAbsent"] and not row["outputCloseErrors"]
    assert row["exit"]==0
    return json.loads((attempt_root/(label+".stdout")).read_bytes())

CFG={**spec,"agent":AGENT,"conversation":CONVERSATION,"run":RUN,
     "allocationRecord":allocation,"allocationRaw":allocation_raw.decode(),
     "payloadSHA256":digest(payload_raw),"fileIdentities":r["inputIdentities"]}

def remote(code_string):
    return "import json\nCFG=json.loads("+repr(json.dumps(CFG,sort_keys=True))+")\n"+code_string

def request_cancel():
    global cancel_attempted
    if cancel_attempted:return
    cancel_attempted=True
    r["cooperativeCancellationRequestStarted"]=now();save()
    r["cooperativeCancellationRequest"]=run_small("cooperative-cancel",remote(CANCEL_CODE))
    save()

def read_snapshot():
    v=run_small("actual-remote-closure",remote(SNAPSHOT_CODE))
    assert v["schema"]=="pinkha.original-media-source-remote-closure-snapshot/1" and v["signalsSent"] is False
    r["remoteSnapshot"]=v;save()
    return v

for number in HANDLED:signal.signal(number,on_signal)
signal.setitimer(signal.ITIMER_REAL,max(0.01,HARD-time.monotonic()))
save()
try:
    if cancelled is not None:raise InterruptedError("Cancelled before source SSH launch")
    launch=start("one-source-launch",ssh_argv(remote(bootstrap_code)),payload_path)
    r["status"]="ONE_ACTUAL_SOURCE_SSH_LAUNCH_IN_PROGRESS";save()
    if not wait_until(launch,START+800,True):
        r["cooperativeReason"]="signal/output bound/deadline"
        request_cancel()
        wait_until(launch,min(HARD-60,time.monotonic()+110))
except BaseException as error:
    r["error"]={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()}
finally:
    signal.setitimer(signal.ITIMER_REAL,0)
    if launch is not None and id(launch) not in retired:
        try:
            request_cancel()
            wait_until(launch,min(HARD-60,time.monotonic()+110))
        except BaseException as error:
            r["cancelRequestError"]=repr(error)
        if id(launch) not in retired:
            r["localSSHClosureAfterCooperativeGrace"]=stop_local(launch)
    if launch is not None:
        try:
            finish_local(launch)
        except BaseException as error:
            r["launchOutputRetentionError"]={"type":type(error).__name__,"message":str(error)}
        try:
            if observe(launch).get("closureVerified") is True:
                boot=[]
                for line in plain(attempt_root/"one-source-launch.stdout",16*MIB).decode().splitlines():
                    try:item=json.loads(line)
                    except json.JSONDecodeError:continue
                    if isinstance(item,dict) and "bootstrap" in item:boot.append(item["bootstrap"])
                assert len(boot)<=1
                if boot:CFG["actualBootstrapOutput"]=boot[0]
                remote_snapshot=read_snapshot()
        except BaseException as error:
            r["remoteClosureReadError"]={"type":type(error).__name__,"message":str(error),
                                        "traceback":traceback.format_exc()}
    for label,p in children:
        try:
            if id(p) not in retired:stop_local(p)
        except BaseException as error:
            r.setdefault("localCleanupErrors",[]).append({"label":label,"cleanup":repr(error)})
        finally:
            try:finish_local(p)
            except BaseException as error:
                r.setdefault("localCleanupErrors",[]).append({"label":label,"retention":repr(error)})
    closed=[observe(p) for label,p in children]
    all_local=not any(x.get("launchIdentityUnknown") for x in r["commands"]) and all(
        x["parentReaped"] and x["signalAuthorityRetired"] and x["pidAbsent"] and x["groupAbsent"] for x in closed)
    all_local=all_local and all(handles[id(p)][2].get("outputHandlesClosed") is True for label,p in children)
    if launch is None:
        all_remote=False
        r["remoteNoLaunchUnproved"]="No remote success or closure inferred from a missing actual launch handle"
    else:
        all_remote=bool(remote_snapshot and remote_snapshot.get("allOriginalProcessesClosed") is True)
    r["localClosure"]=closed;r["allLocalProcessesClosed"]=all_local;r["allRemoteProcessesClosed"]=all_remote
    if all_local and all_remote:
        r["rawSSHExit"]=launch.returncode;r["supervisorExit"]=remote_snapshot["supervisorExit"]
        if (launch.returncode==remote_snapshot["supervisorExit"] and not r.get("error")
            and not r.get("launchOutputRetentionError") and not r.get("localCleanupErrors")):
            code=launch.returncode if 0<=launch.returncode<125 else (125 if launch.returncode==125 else 1)
        else:
            code=1
        if code==0 and remote_snapshot.get("sourceQualified") is not True:code=1
        r["status"]="ACTUAL_SOURCE_RESULT_AND_BOTH_HOST_CLOSURES_RETAINED"
    else:
        code=125;r["status"]="CLOSURE_PENDING_NO_RETRY"
    own_rss=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)*1024
    child_rss=int(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)*1024
    allocated=sum(p.lstat().st_blocks*512 for p in attempt_root.rglob("*"))
    r.update(kernelSelfMaxRSSBytes=own_rss,kernelLargestReapedChildMaxRSSBytes=child_rss,
             actualOwnedAllocatedBytes=allocated,finalReceiptAllowanceBytes=MIB,
             rssBoundary="Linux kernel high-water observations; their conservative sum is not a sampled simultaneous physical peak")
    if own_rss+child_rss>256*MIB or allocated+MIB>64*MIB:
        r["actualSourceBudgetExceeded"]=True
        if code==0:code=1
    r.update(exitCode=code,finished=now(),state="finished" if all_local and all_remote else "running",
             closure_pending=not (all_local and all_remote))
    proof_path=attempt_root/"source-stage-proof.json"
    if code==0:r["qualifiedSourceProofPath"]=str(proof_path)
    save()
    if code==0:
        proof={"schema":"pinkha.original-media-source-stage/1",
               "status":"SOURCE_FROZEN_NO_NATIVE_ALL_OWNED_CLOSED",
               "agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
               "sourceSHA":SOURCE,"workspace":WORK,"attempt":spec["attempt"],
               "controllerSHA256":"80c599261a4110e8f11c637e0207ce647b8ff2707833b934a436a974b434b92d",
               "supervisorSHA256":"0fdc9f5d0bd8600d8007697e1dd998290b545799adc3374a6f18cf428323726c",
               "sourceStageControllerSHA256":CONTROLLER_SHA,"sourceStageSupervisorSHA256":SUPERVISOR_SHA,
               "sourceStageLauncherSHA256":args.expected_launcher_sha256,"sourceStageSpecSHA256":SOURCE_SPEC_SHA,
               "allocationSHA256":spec["allocationSHA256"],"rootAuthorizationReference":spec["rootAuthorizationReference"],
               "sourceStable":True,"originalSDKStable":True,"originalProducerStateStable":True,
               "nativeTests":0,"generatorInvocations":0,"compilerCommands":0,"deviceActions":0,
               "allActualChildrenClosed":True,"allLocalProcessesClosed":True,"allRemoteProcessesClosed":True,
               "sourceInventoryCounts":remote_snapshot["sourceInventoryCounts"],
               "sdkInventoryCounts":remote_snapshot["sdkInventoryCounts"],"actualRemoteFiles":remote_snapshot["files"],
               "actualProcessClosure":remote_snapshot["processes"],"actualLocalClosure":closed,
               "dispatchReceipt":{"path":str(attempt_root/"receipt.json"),"sha256":digest(plain(attempt_root/"receipt.json",16*MIB))},
               "executedControllerFieldDistinction":"sourceStageControllerSHA256 identifies c8ed; controllerSHA256/supervisorSHA256 identify the later native80c/0fdc consumer. No native execution.",
               "originalSDKOwnerReleased":False,"finished":now()}
        assert not os.path.lexists(proof_path)
        put(proof_path,proof)
    print(json.dumps({"status":r["status"],"exitCode":code,"receipt":str(attempt_root/"receipt.json"),
          "allLocalProcessesClosed":all_local,"allRemoteProcessesClosed":all_remote,
          "sourceStageProof":str(proof_path) if code==0 else None,
          "sourceResult":remote_snapshot.get("sourceResult") if remote_snapshot else None,
          "error":r.get("error"),"remoteClosureReadError":r.get("remoteClosureReadError")}),flush=True)
sys.exit(code)
