#!/usr/bin/env python3
"""One finite cooperative Media hosted-baseline supervisor; SOURCE ONLY."""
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
DOC = WORK/"source/docs/validation/20261206-next-media-cache-heating/runtime-controller-source-r1"
CONTROLLER = DOC/"run_original_hosted_baseline.py"
CONTROLLER_SHA = "80c599261a4110e8f11c637e0207ce647b8ff2707833b934a436a974b434b92d"
NATIVE_PLAN = DOC/"hosted-native-source-plan.json"
NATIVE_PLAN_SHA = "444c3c017bcf1be5d31273e8f8a22c3255bfc7f677e1025a68e562749df39b60"
AGENT = "agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION = "conv-255b921ab603498188a57fe1ea49dfdb"
RUN = "chat-f5a7a372d31b4181a25a185af4a8ccc8"
ROOT_AGENT = "agent-47d24eb4e77347f6a89ad79ed46edd17"
HOST = "b9c3396a-d75c-4700-870e-9cb7387c97ae"
HANDLED = {signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
START = time.monotonic()
WORK_DEADLINE = START+2710
HARD = START+3060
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
a.add_argument("--phase",choices=["build","test"],required=True)
a.add_argument("--allocation-plan",required=True)
a.add_argument("--allocation-plan-sha256",required=True)
a.add_argument("--expected-supervisor-sha256",required=True)
a.add_argument("--device-authorization")
a.add_argument("--device-authorization-sha256")
args = a.parse_args()
assert re.fullmatch("[a-f0-9]{40}",args.source)
assert re.fullmatch("[a-z0-9][a-z0-9-]{1,55}",args.attempt)
for digest in (args.allocation_plan_sha256,args.expected_supervisor_sha256):
    assert re.fullmatch("[a-f0-9]{64}",digest)
assert socket.gethostname()==HOST and os.getuid()==os.geteuid()==501
assert os.getpgrp()==os.getpid(), "Supervisor requires a dedicated actual session"
PHASE = WORK/"evidence"/args.attempt
PREFIX = WORK/"evidence"/(args.attempt+"-supervisor")
RECEIPT = Path(str(PREFIX)+".json")
CANCEL = Path(str(PREFIX)+".cancel.json")
LEASE_DIR = Path("/Users/m1/.local/state/mac-storage/leases")
LEASE_PATH = LEASE_DIR/("pinkha-next-media-cache-heating-hosted-255b921a-"+args.attempt+"-supervisor.json")
INNER_LEASE = LEASE_DIR/("pinkha-next-media-cache-heating-hosted-255b921a-"+args.attempt+".json")
r = {"schema":"pinkha.original-media-hosted-supervisor/1","agent_id":AGENT,
     "conversation_id":CONVERSATION,"run":RUN,"source_sha":args.source,
     "cohort":"baseline","phase":args.phase,"attempt":args.attempt,"status":"PREFLIGHT",
     "supervisor_sha256":args.expected_supervisor_sha256,
     "controller_sha256":CONTROLLER_SHA,"native_plan_sha256":NATIVE_PLAN_SHA,
     "allocation_plan_sha256":args.allocation_plan_sha256,
     "wrapperPID":os.getpid(),"wrapperPGID":os.getpgrp(),
     "resourceBudget":{"diskBytes":16*MIB,"memoryBytes":64*MIB},
     "withinExistingSourceBudget":{"diskBytes":64*MIB,"memoryBytes":256*MIB},
     "signals":[],"nonzeroGroupSignals":False,"controllerForceKilled":False}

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
    assert v=={"schema":"pinkha.original-media-hosted-cancel/1","agent_id":AGENT,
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
    # handler closes the generator/native groups it actually owns.
    try:
        os.kill(p.pid,signal.SIGTERM)
        r["controllerCancellationForwardedAt"]=now()
    except ProcessLookupError:
        r["controllerAbsentBeforeForward"]=True
    forwarded=True
    save()

def reconcile():
    raw=regular(PHASE/"receipt.json",32*MIB);v=json.loads(raw)
    assert v["schema"]=="pinkha.original-media-cache-heating-hosted-native/1"
    assert v["agent_id"]==AGENT and v["conversation_id"]==CONVERSATION and v["run"]==RUN
    assert v["source_sha"]==args.source and v["attempt"]==args.attempt
    assert v["cohort"]=="baseline" and v["phase"]==args.phase
    assert v["controller_sha256"]==CONTROLLER_SHA
    assert v["controller_pid"]==p.pid and v["controller_pgid"]==p.pid
    assert v["allocation_plan"]["sha256"]==args.allocation_plan_sha256
    assert v["all_owned_processes_and_device_closed"] is True
    assert isinstance(v["owned_process_closure"],list)
    for item in v["owned_process_closure"]:
        assert item["parentReaped"] is True and item["signalAuthorityRetired"] is True
        assert item["pidAbsent"] is True and item["groupAbsent"] is True
    assert v["generator_read_closure_final"]["allClosed"] is True
    if args.phase=="test" and v.get("device_handoff"):
        assert v["owned_simulator_returned_shutdown"] is True
    r["nativeReceipt"]={"path":str(PHASE/"receipt.json"),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
    if os.path.lexists(INNER_LEASE):
        lr=regular(INNER_LEASE,32*MIB);lv=json.loads(lr)
        assert lv["agent_id"]==AGENT and lv["conversation_id"]==CONVERSATION and lv["run"]==RUN
        assert lv["workspace"]==str(WORK) and lv["source_head"]==args.source
        assert lv["pid"]==p.pid and lv["pgid"]==p.pid
        assert lv["state"]=="finished" and lv["closure_state"]=="verified" and not lv.get("closure_pending",False)
        assert not lv.get("child_pid") and lv["exit_code"]==v["controller_exit_code"]
        assert v["lease_path"]==str(INNER_LEASE) and v["lease_finished"] is True
        r["nativeLease"]={"path":str(INNER_LEASE),"bytes":len(lr),"sha256":hashlib.sha256(lr).hexdigest(),"state":"finished"}
    else:
        assert v.get("own_native_lease_never_created") is True and not v.get("lease_path")
        assert not v.get("native_dispatched_at") and v["tests_run"]==0
        r["nativeLease"]={"path":str(INNER_LEASE),"absent":True,"nativeDispatched":False}
    assert v["controller_exit_code"]==p.returncode
    assert sha(CONTROLLER)==CONTROLLER_SHA and sha(NATIVE_PLAN)==NATIVE_PLAN_SHA
    assert sha(args.allocation_plan)==args.allocation_plan_sha256
    r["nativeResult"]={k:v.get(k) for k in ["status","native_exit_code","actual_case_counts","tests_run",
        "actual_xctest_nodes_observed","source_sdk_stable","native_binary_custody_complete",
        "runtime_result_qualified","cache_reuse_safe","controller_exit_code","error","postflight_custody_error"]}
    r["originalChildClosureCount"]=len(v["owned_process_closure"])
    return v

assert hashlib.sha256(regular(Path(__file__),256*1024)).hexdigest()==args.expected_supervisor_sha256
assert sha(CONTROLLER)==CONTROLLER_SHA and sha(NATIVE_PLAN)==NATIVE_PLAN_SHA
assert sha("/Users/m1/AGENTS.md")=="0638a5b2a5d5d52aa3c8f7ebe53e87af1fc16eea2e02d9c485c032f36814ef7b"
allocation_path=Path(args.allocation_plan)
assert allocation_path.is_relative_to(WORK/"inputs")
allocation_raw=regular(allocation_path,MIB)
assert hashlib.sha256(allocation_raw).hexdigest()==args.allocation_plan_sha256
allocation=json.loads(allocation_raw)
assert allocation["schema"]=="pinkha.original-media-cache-heating-hosted-allocation/1"
assert allocation["status"]=="EXPLICIT_ROOT_ALLOCATION" and allocation["root_agent_id"]==ROOT_AGENT
assert allocation["agent_id"]==AGENT and allocation["conversation_id"]==CONVERSATION and allocation["run"]==RUN
assert allocation["host"]==HOST and allocation["attempt"]==args.attempt and allocation["source_sha"]==args.source
assert allocation["cohort"]=="baseline" and allocation["phase"]==args.phase
assert allocation["controller_sha256"]==CONTROLLER_SHA and allocation["native_source_plan_sha256"]==NATIVE_PLAN_SHA
assert allocation["supervisor_sha256"]==args.expected_supervisor_sha256
assert allocation["root_authorization_reference"]
assert bool(args.device_authorization)==bool(args.device_authorization_sha256)==(args.phase=="test")
assert allocation["device_authorization_sha256"]==args.device_authorization_sha256
for path in (WORK,WORK/"source",WORK/"evidence",DOC,LEASE_DIR):
    st=path.lstat()
    assert stat.S_ISDIR(st.st_mode) and st.st_uid==501 and path.resolve()==path
for path in (PHASE,RECEIPT,CANCEL,LEASE_PATH,INNER_LEASE,Path(str(PREFIX)+".stdout"),Path(str(PREFIX)+".stderr")):
    assert not os.path.lexists(path), "No repeated or ambiguous phase"
for number in HANDLED:signal.signal(number,on_signal)
signal.setitimer(signal.ITIMER_REAL,max(0.01,WORK_DEADLINE-time.monotonic()))
stdout=stderr=None
try:
    lease={"schema":"pinkha.original-media-hosted-supervisor-lease/1","project":"Anytype / Pinkha",
           "workspace":str(WORK/"evidence"),"agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
           "pid":os.getpid(),"pgid":os.getpgrp(),"source_head":args.source,"attempt":args.attempt,
           "state":"running","closure_state":"pending","closure_pending":True,
           "estimate_incremental_bytes":16*MIB,"estimate_memory_bytes":64*MIB,
           "budgetWithinExistingSource":True,"sourceBudgetDiskBytes":64*MIB,"sourceBudgetMemoryBytes":256*MIB,
           "controller_sha256":CONTROLLER_SHA,"supervisor_sha256":args.expected_supervisor_sha256,
           "allocation_plan_sha256":args.allocation_plan_sha256,"started":now()}
    r.update(started=now(),status="SOURCE_SUPERVISOR_STARTING")
    save()
    argv=[sys.executable,str(CONTROLLER),"--source",args.source,"--attempt",args.attempt,
          "--cohort","baseline","--phase",args.phase,"--expected-controller-sha256",CONTROLLER_SHA,
          "--allocation-plan",str(allocation_path),"--allocation-plan-sha256",args.allocation_plan_sha256]
    if args.phase=="test":
        argv.extend(["--device-authorization",args.device_authorization,
                     "--device-authorization-sha256",args.device_authorization_sha256])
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
        p=subprocess.Popen([sys.executable,"-c",bootstrap,*argv],cwd=WORK/"source",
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
            grace_end=min(HARD,time.monotonic()+330)
            while time.monotonic()<grace_end and not reap():
                time.sleep(0.1)
        r["controllerClosure"]=observe()
        r["launchIdentityUnknown"]=bool(launch_started and p is None)
        # No forced kill follows this grace. The original controller may still
        # own separately grouped native/read children and must retain authority.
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
    if lease is not None:
        lease.update(state="finished" if complete else "running",
                     closure_state="verified" if complete else "pending",closure_pending=not complete,
                     status=r["status"],exit_code=code,finished=now() if complete else None)
        if complete:
            lease.pop("child_pid",None);lease.pop("child_pgid",None)
        save()
    print(json.dumps({"status":r["status"],"exitCode":code,"receipt":str(RECEIPT),
          "lease":str(LEASE_PATH),"allOriginalProcessesClosed":complete,
          "nativeResult":r.get("nativeResult"),"error":r.get("error"),"closureError":r.get("closureError")}),flush=True)
sys.exit(code)
