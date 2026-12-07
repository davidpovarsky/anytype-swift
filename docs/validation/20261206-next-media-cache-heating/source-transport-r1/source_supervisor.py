#!/usr/bin/env python3
"""One finite cooperative Media source-freeze supervisor; SOURCE ONLY."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import signal
import socket
import stat
import subprocess
import sys
import time
import traceback

MIB = 1024**2
WORK = Path("/Users/m1/builds/pinkha-next-media-cache-heating-255b921a")
CONTROL_ROOT = Path("/Users/m1/builds/pinkha-next-media-source-controls-255b921a")
SOURCE = "d2d747e40f3bf58d5a28ca019a1c1991831b10a1"
CONTROLLER_SHA = "c8ed5176a29fab51dae47d06d97b7da811010d37603f8de56d7efdd3679c0c63"
SOURCE_SPEC_SHA = "040bfb4c7785bac675abbbcd13545415edd59b2f4f4324b3e08f0224a3c097f2"
AGENT = "agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION = "conv-255b921ab603498188a57fe1ea49dfdb"
RUN = "chat-f5a7a372d31b4181a25a185af4a8ccc8"
ROOT_AGENT = "agent-47d24eb4e77347f6a89ad79ed46edd17"
HOST = "b9c3396a-d75c-4700-870e-9cb7387c97ae"
HANDLED = {signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
START = time.monotonic()
WORK_DEADLINE = START+665
HARD = START+755
p = None
retired = None
cancelled = None
forwarded = False
launch_started = False
lease = None
code = 125
a = argparse.ArgumentParser()
a.add_argument("--source",required=True)
a.add_argument("--attempt",required=True)
a.add_argument("--allocation-plan",required=True)
a.add_argument("--allocation-plan-sha256",required=True)
a.add_argument("--expected-supervisor-sha256",required=True)
args = a.parse_args()
bootstrap_mask = json.loads(os.environ.pop("MEDIA_SOURCE_PARENT_SIGNAL_MASK"))
assert isinstance(bootstrap_mask,list) and all(type(n) is int for n in bootstrap_mask)
assert args.source==SOURCE
assert re.fullmatch("[a-z0-9][a-z0-9-]{1,55}",args.attempt)
for digest in (args.allocation_plan_sha256,args.expected_supervisor_sha256):
    assert re.fullmatch("[a-f0-9]{64}",digest)
assert socket.gethostname()==HOST and os.getuid()==os.geteuid()==501
assert os.getpgrp()==os.getpid(), "Supervisor requires a dedicated actual session"
CONTROL = CONTROL_ROOT/args.attempt
CONTROLLER = CONTROL/"freeze_original_media_source.py"
SOURCE_SPEC = CONTROL/"source-stage-spec.json"
PHASE = CONTROL/"evidence"
PREFIX = CONTROL/"source-supervisor"
RECEIPT = Path(str(PREFIX)+".json")
CANCEL = CONTROL_ROOT/(args.attempt+".cancel.json")
LEASE_DIR = Path("/Users/m1/.local/state/mac-storage/leases")
LEASE_PATH = LEASE_DIR/("pinkha-next-media-source-255b921a-"+args.attempt+"-supervisor.json")
INNER_LEASE = LEASE_DIR/("pinkha-next-media-source-255b921a-"+args.attempt+".json")
r = {"schema":"pinkha.original-media-source-supervisor/1","agent_id":AGENT,
     "conversation_id":CONVERSATION,"run":RUN,"source_sha":args.source,
     "phase":"source","attempt":args.attempt,"status":"PREFLIGHT",
     "supervisor_sha256":args.expected_supervisor_sha256,
     "controller_sha256":CONTROLLER_SHA,"source_spec_sha256":SOURCE_SPEC_SHA,
     "allocation_plan_sha256":args.allocation_plan_sha256,
     "wrapperPID":os.getpid(),"wrapperPGID":os.getpgrp(),
     "resourceBudget":{"diskBytes":4*MIB,"memoryBytes":24*MIB},
     "withinExistingSourceBudget":{"diskBytes":64*MIB,"memoryBytes":256*MIB},
     "signals":[],"nonzeroGroupSignals":False,"controllerForceKilled":False,
     "nativeTests":0,"generatorInvocations":0,"compilerCommands":0,"deviceActions":0}

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for data in iter(lambda:f.read(MIB),b""):
            assert time.monotonic()<HARD
            h.update(data)
    return h.hexdigest()

def regular(path,maximum):
    path=Path(path)
    before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink()
    assert before.st_uid==501 and path.resolve()==path and before.st_size<=maximum
    raw=path.read_bytes()
    after=path.lstat()
    assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(
        after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    return raw

def put(path,value):
    path=Path(path)
    temp=path.with_name(path.name+".next-"+str(os.getpid()))
    with temp.open("x") as f:
        json.dump(value,f,indent=2,sort_keys=True)
        f.write("\n");f.flush();os.fsync(f.fileno())
    os.replace(temp,path)

def save():
    if lease is not None:put(LEASE_PATH,lease)
    put(RECEIPT,r)

def absent(pid,group=False):
    try:
        (os.killpg if group else os.kill)(pid,0)
        return False
    except ProcessLookupError:
        return True
    except PermissionError:
        return False

def on_signal(number,frame):
    global cancelled
    if cancelled is None:cancelled=int(number)
    r["signals"].append({"signal":int(number),"at":now()})

def reap():
    global retired
    if p is None or retired is not None:return retired is not None
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,HANDLED)
    try:
        pid,status,usage=os.wait4(p.pid,os.WNOHANG)
        assert pid in (0,p.pid)
        if not pid:return False
        p.returncode=os.waitstatus_to_exitcode(status)
        retired={"pid":p.pid,"pgid":p.pid,"exit":p.returncode,"waitStatus":status,
                 "parentReaped":True,"signalAuthorityRetired":True,
                 "childMaxRSSBytes":int(usage.ru_maxrss),"retiredAt":now(),
                 "pidAbsent":absent(p.pid),"groupAbsent":absent(p.pid,True)}
        retired["closureVerified"]=retired["pidAbsent"] and retired["groupAbsent"]
        return True
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)

def observe():
    if p is None:return {"notSpawned":not launch_started,"launchIdentityUnknown":launch_started}
    value={"pidAbsent":absent(p.pid),"groupAbsent":absent(p.pid,True),"reacquiresOwnership":False}
    if retired is None:
        return {"pid":p.pid,"pgid":p.pid,"parentReaped":False,"signalAuthorityRetired":False,**value}
    if not retired["closureVerified"] and value["pidAbsent"] and value["groupAbsent"]:
        retired.update(pidAbsent=True,groupAbsent=True,closureVerified=True,closureVerifiedAt=now())
    return {**retired,"currentNumericObservation":value}

def observe_cancel():
    global cancelled
    if not os.path.lexists(CANCEL):return
    raw=regular(CANCEL,16*1024);v=json.loads(raw)
    assert v=={"schema":"pinkha.original-media-source-cancel/1","agent_id":AGENT,
               "conversation_id":CONVERSATION,"run":RUN,"attempt":args.attempt,
               "source_sha":args.source,"supervisor_sha256":args.expected_supervisor_sha256,
               "allocation_plan_sha256":args.allocation_plan_sha256,
               "request":"COOPERATIVE_CANCEL_THIS_EXACT_PHASE"}
    r["cancelFile"]={"path":str(CANCEL),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
    if cancelled is None:cancelled="owned-exact-cancel-file"

def forward_cancel():
    global forwarded
    if p is None or retired is not None or forwarded:return
    assert p.returncode is None
    # Send to the actual retained controller PID only. Its own cooperative
    # handler closes the source Git/read groups it actually owns.
    try:
        os.kill(p.pid,signal.SIGTERM)
        r["controllerCancellationForwardedAt"]=now()
    except ProcessLookupError:
        r["controllerAbsentBeforeForward"]=True
    forwarded=True
    save()

def reconcile():
    raw=regular(PHASE/"receipt.json",16*MIB);v=json.loads(raw)
    assert v["schema"]=="pinkha.original-media-source-stage-controller/1"
    assert v["agent_id"]==AGENT and v["conversation_id"]==CONVERSATION and v["run"]==RUN
    assert v["sourceSHA"]==args.source and v["attempt"]==args.attempt
    assert v["sourceStageControllerSHA256"]==CONTROLLER_SHA
    assert v["sourceStageSpecSHA256"]==SOURCE_SPEC_SHA
    assert v["allocationSHA256"]==args.allocation_plan_sha256
    assert v["controller_pid"]==p.pid and v["controller_pgid"]==p.pid
    assert v["workspace"]==str(WORK) and v["control"]==str(CONTROL)
    assert all(v[k]==0 for k in ("nativeTests","compilerCommands","generatorInvocations","deviceActions"))
    assert v["innerChildrenClosed"] is True and v["allActualChildrenClosed"] is False
    assert not v.get("lockReleaseErrors") and not v.get("closureErrors")
    assert isinstance(v["commands"],list)
    for item in v["commands"]:
        assert not item.get("launchIdentityUnknown")
        if not item.get("launchStarted"):continue
        assert item["parentReaped"] is True and item["signalAuthorityRetired"] is True
        assert item["closureVerified"] is True and not item.get("outputCloseErrors")
    r["sourceReceipt"]={"path":str(PHASE/"receipt.json"),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
    if os.path.lexists(INNER_LEASE):
        lr=regular(INNER_LEASE,16*MIB);lv=json.loads(lr)
        assert lv["schema"]=="pinkha.original-media-source-stage-lease/1"
        assert lv["agent_id"]==AGENT and lv["conversation_id"]==CONVERSATION and lv["run"]==RUN
        assert lv["workspace"]==str(WORK) and lv["source_head"]==args.source
        assert lv["sourceStageControllerSHA256"]==CONTROLLER_SHA
        assert lv["pid"]==p.pid and lv["pgid"]==p.pid
        assert lv["state"]=="finished" and lv["children_closed"] is True and lv["closure_pending"] is False
        assert lv.get("closure_state") not in ("pending","unverified")
        assert not lv.get("child_pid") and lv["exit"]==v["exit"]
        assert v["lease_path"]==str(INNER_LEASE)
        r["sourceLease"]={"path":str(INNER_LEASE),"bytes":len(lr),"sha256":hashlib.sha256(lr).hexdigest(),"state":"finished"}
    else:
        assert not v.get("lease_path") and v["exit"]!=0 and v["sourceStable"] is False
        r["sourceLease"]={"path":str(INNER_LEASE),"absent":True,"sourceQualified":False}
    assert v["exit"]==p.returncode
    assert sha(CONTROLLER)==CONTROLLER_SHA and sha(SOURCE_SPEC)==SOURCE_SPEC_SHA
    assert sha(args.allocation_plan)==args.allocation_plan_sha256
    if v["exit"]==0:
        assert v["status"]=="SOURCE_FROZEN_NO_NATIVE_INNER_CHILDREN_CLOSED"
        assert all(v[k] is True for k in ("sourceStable","originalSDKStable","originalProducerStateStable"))
        assert v["sourceFileCount"]==61 and v["sourceRegularBytes"]==715826
        assert len(v["fixtureMethods"])==len(set(v["fixtureMethods"]))==14
        assert r["sourceLease"]["state"]=="finished"
    r["sourceResult"]={k:v.get(k) for k in ("status","exit","sourceStable","originalSDKStable",
        "originalProducerStateStable","sourceFileCount","sourceRegularBytes","fixtureMethods","error")}
    r["originalChildClosureCount"]=sum(x.get("launchStarted") is True for x in v["commands"])
    return v

assert hashlib.sha256(regular(Path(__file__),256*1024)).hexdigest()==args.expected_supervisor_sha256
assert sha(CONTROLLER)==CONTROLLER_SHA and sha(SOURCE_SPEC)==SOURCE_SPEC_SHA
assert sha("/Users/m1/AGENTS.md")=="0638a5b2a5d5d52aa3c8f7ebe53e87af1fc16eea2e02d9c485c032f36814ef7b"
allocation_path=Path(args.allocation_plan)
assert allocation_path==CONTROL/"source-stage-allocation.json"
allocation_raw=regular(allocation_path,MIB)
assert hashlib.sha256(allocation_raw).hexdigest()==args.allocation_plan_sha256
allocation=json.loads(allocation_raw)
assert allocation["schema"]=="pinkha.original-media-source-stage-allocation/1"
assert allocation["status"]=="EXPLICIT_ROOT_SOURCE_STAGE_ALLOCATION" and allocation["root_agent_id"]==ROOT_AGENT
assert allocation["agent_id"]==AGENT and allocation["conversation_id"]==CONVERSATION and allocation["run"]==RUN
assert allocation["host"]==HOST and allocation["attempt"]==args.attempt and allocation["sourceSHA"]==args.source
assert allocation["sourceStageControllerSHA256"]==CONTROLLER_SHA and allocation["sourceStageSpecSHA256"]==SOURCE_SPEC_SHA
assert allocation["sourceStageSupervisorSHA256"]==args.expected_supervisor_sha256
assert allocation["rootAuthorizationReference"]
assert allocation["ownDiskBytes"]==64*MIB and allocation["ownMemoryBytes"]==256*MIB
assert allocation["nativeTests"]==0 and allocation["noGeneratorCompilerOrDevice"] is True
for path in (CONTROL_ROOT,CONTROL,LEASE_DIR):
    st=path.lstat()
    assert stat.S_ISDIR(st.st_mode) and st.st_uid==501 and path.resolve()==path
for path in (PHASE,RECEIPT,LEASE_PATH,INNER_LEASE,Path(str(PREFIX)+".stdout"),Path(str(PREFIX)+".stderr")):
    assert not os.path.lexists(path), "No repeated or ambiguous source phase"
for number in HANDLED:signal.signal(number,on_signal)
signal.pthread_sigmask(signal.SIG_SETMASK,set(bootstrap_mask))
signal.setitimer(signal.ITIMER_REAL,max(0.01,WORK_DEADLINE-time.monotonic()))
stdout=stderr=None
try:
    lease={"schema":"pinkha.original-media-source-supervisor-lease/1","project":"Anytype / Pinkha",
           "workspace":str(CONTROL),"agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
           "pid":os.getpid(),"pgid":os.getpgrp(),"source_head":args.source,"attempt":args.attempt,
           "state":"running","closure_state":"pending","closure_pending":True,
           "estimate_incremental_bytes":4*MIB,"estimate_memory_bytes":24*MIB,
           "budgetWithinExistingSource":True,"sourceBudgetDiskBytes":64*MIB,"sourceBudgetMemoryBytes":256*MIB,
           "controller_sha256":CONTROLLER_SHA,"supervisor_sha256":args.expected_supervisor_sha256,
           "allocation_plan_sha256":args.allocation_plan_sha256,"source_spec_sha256":SOURCE_SPEC_SHA,"started":now()}
    r.update(started=now(),status="SOURCE_SUPERVISOR_STARTING")
    save()
    argv=[sys.executable,str(CONTROLLER),"--spec",str(SOURCE_SPEC),"--spec-sha256",SOURCE_SPEC_SHA,
          "--allocation",str(allocation_path),"--allocation-sha256",args.allocation_plan_sha256,
          "--controller-sha256",CONTROLLER_SHA]
    r["exactControllerArgv"]=argv
    stdout=Path(str(PREFIX)+".stdout").open("xb")
    stderr=Path(str(PREFIX)+".stderr").open("xb")
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,HANDLED)
    try:
        observe_cancel()
        if cancelled is not None:raise InterruptedError("Cancellation observed before controller spawn")
        inherited=sorted(int(x) for x in previous)
        bootstrap=("import os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,"
                   +repr(inherited)+");os.execvpe(sys.argv[1],sys.argv[1:],os.environ)")
        launch_started=True
        p=subprocess.Popen([sys.executable,"-c",bootstrap,*argv],cwd=CONTROL,
            stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,start_new_session=True,
            env={**os.environ,"DEVELOPER_DIR":"/Applications/Xcode_27.2.app/Contents/Developer"})
        r.update(status="CONTROLLER_RUNNING",controllerPID=p.pid,controllerPGID=p.pid)
        lease.update(child_pid=p.pid,child_pgid=p.pid)
        save()
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)
    while not reap():
        observe_cancel()
        if cancelled is not None or time.monotonic()>=WORK_DEADLINE:
            if cancelled is None:cancelled="finite-controller-deadline"
            forward_cancel()
            break
        if Path(str(PREFIX)+".stdout").stat().st_size+Path(str(PREFIX)+".stderr").stat().st_size>8*MIB:
            cancelled="bounded-supervisor-log-limit"
            forward_cancel()
            break
        time.sleep(0.1)
except BaseException as error:
    r.update(error={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()},
             status="SUPERVISOR_FAILURE_RETAINED")
    if cancelled is None:cancelled="supervisor-exception"
finally:
    signal.setitimer(signal.ITIMER_REAL,0)
    try:
        if p is not None and retired is None:
            forward_cancel()
            grace_end=min(HARD,time.monotonic()+80)
            while time.monotonic()<grace_end and not reap():
                time.sleep(0.1)
        r["controllerClosure"]=observe()
        r["launchIdentityUnknown"]=bool(launch_started and p is None)
        # No forced kill follows this grace. The original controller may still
        # own separately grouped source/read children and must retain authority.
        if p is not None and retired is not None and r["controllerClosure"]["closureVerified"]:
            reconcile()
            complete=True
        elif p is None and not launch_started:
            assert not os.path.lexists(PHASE) and not os.path.lexists(INNER_LEASE)
            r["noControllerDispatched"]=True
            complete=True
        else:
            complete=False
    except BaseException as error:
        complete=False
        r["closureError"]={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()}
    finally:
        errors=[]
        for handle in (stdout,stderr):
            if handle is not None:
                try:handle.close()
                except BaseException as error:errors.append(repr(error))
        r["outputCloseErrors"]=errors
        if errors:complete=False
    r["allOriginalProcessesClosed"]=complete
    if complete:
        if p is None:code=2
        else:code=p.returncode if 0<=p.returncode<125 else (125 if p.returncode==125 else 1)
        if r.get("error") and code==0:code=1
        r["status"]="ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED"
    else:
        code=125
        r["status"]="CLOSURE_PENDING"
    r.update(finished=now(),exitCode=code,cancellationRequested=cancelled,
             wrapperKernelMaxRSSBytes=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),
             rssBoundary="Kernel high-water observation; not simultaneous descendant physical peak")
    if r["wrapperKernelMaxRSSBytes"]>24*MIB:
        r["wrapperMemoryBudgetExceeded"]=True
        if code==0:code=1;r["exitCode"]=1
    if lease is not None:
        lease.update(state="finished" if complete else "running",
                     closure_state="verified" if complete else "pending",closure_pending=not complete,
                     status=r["status"],exit_code=code,finished=now() if complete else None)
        if complete:
            lease.pop("child_pid",None);lease.pop("child_pgid",None)
        save()
    print(json.dumps({"status":r["status"],"exitCode":code,"receipt":str(RECEIPT),
          "lease":str(LEASE_PATH),"allOriginalProcessesClosed":complete,
          "sourceResult":r.get("sourceResult"),"error":r.get("error"),"closureError":r.get("closureError")}),flush=True)
sys.exit(code)
