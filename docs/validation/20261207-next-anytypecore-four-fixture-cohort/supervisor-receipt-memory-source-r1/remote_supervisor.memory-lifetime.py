#!/usr/bin/env python3
"""One finite cooperative original AnytypeCore Core40 candidate supervisor; separate Root native grant required."""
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
WORK = Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-candidate-r5-255b921a")
CONTROL_ROOT = Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a")
SOURCE = "0af837576d9632f208adab56ce87892be64113cc"
CONTROLLER_SHA = "bf0eedac2c50d5d75503c46a0ad8836dd8d1df27fd1a1222f9d9d5166cd55db8"
SOURCE_SPEC_SHA = None
AGENT = "agent-e5f3e53795564c35a8d9e0db3f7368b4"
CONVERSATION = "conv-255b921ab603498188a57fe1ea49dfdb"
RUN = "chat-3c33b21eeb3f4aae90058dc1f3074308"
ROOT_AGENT = "agent-47d24eb4e77347f6a89ad79ed46edd17"
HOST = "109bcd84-6a7a-475f-9c53-0cf427912d04"
HANDLED = {signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
START = time.monotonic()
WORK_DEADLINE = START+2130
HARD = START+2340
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
a.add_argument("--spec-sha256",required=True)
args = a.parse_args()
SOURCE_SPEC_SHA=args.spec_sha256
bootstrap_mask = json.loads(os.environ.pop("ANYTYPECORE_COHORT40_PARENT_SIGNAL_MASK"))
assert isinstance(bootstrap_mask,list) and all(type(n) is int for n in bootstrap_mask)
assert args.source==SOURCE
assert re.fullmatch("core40-candidate-r5-20261208",args.attempt)
for digest in (args.allocation_plan_sha256,args.expected_supervisor_sha256,SOURCE_SPEC_SHA):
    assert re.fullmatch("[a-f0-9]{64}",digest)
assert socket.gethostname()==HOST and os.getuid()==os.geteuid()==501
assert os.getpgrp()==os.getpid(), "Supervisor requires a dedicated actual session"
CONTROL = CONTROL_ROOT/"candidate-r5"
CONTROLLER = CONTROL/"run_original_anytypecore_cohort.py"
SOURCE_SPEC = CONTROL/"native-spec.json"
PHASE = CONTROL/"evidence"/args.attempt
PREFIX = CONTROL/(args.attempt+"-supervisor")
RECEIPT = Path(str(PREFIX)+".json")
CANCEL = CONTROL_ROOT/(args.attempt+".cancel.json")
LEASE_DIR = Path("/Users/m1/.local/state/mac-storage/leases")
LEASE_PATH = LEASE_DIR/("pinkha-next-anytypecore-cohort40-255b921a-"+args.attempt+"-supervisor.json")
INNER_LEASE = LEASE_DIR/("pinkha-next-anytypecore-cohort40-255b921a-"+args.attempt+".json")
r = {"schema":"pinkha.anytypecore-cohort40-native-supervisor/1","agent_id":AGENT,
     "conversation_id":CONVERSATION,"run":RUN,"source_sha":args.source,
     "phase":"original-candidate40","attempt":args.attempt,"status":"PREFLIGHT",
     "supervisor_sha256":args.expected_supervisor_sha256,
     "controller_sha256":CONTROLLER_SHA,"source_spec_sha256":SOURCE_SPEC_SHA,
     "allocation_plan_sha256":args.allocation_plan_sha256,
     "wrapperPID":os.getpid(),"wrapperPGID":os.getpgrp(),
     "resourceBudget":{"diskBytes":4*MIB,"memoryBytes":24*MIB},
     "withinExistingSourceBudget":{"diskBytes":64*MIB,"memoryBytes":256*MIB},
     "signals":[],"nonzeroGroupSignals":False,"controllerForceKilled":False,
     "nativeTestsBySupervisor":0,"generatorInvocations":0,"compilerCommands":0,"deviceActions":0}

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
    assert v=={"schema":"pinkha.anytypecore-cohort40-native-cancel/1","agent_id":AGENT,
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
    # handler closes the native/resolve/read groups it actually owns.
    try:
        os.kill(p.pid,signal.SIGTERM)
        r["controllerCancellationForwardedAt"]=now()
    except ProcessLookupError:
        r["controllerAbsentBeforeForward"]=True
    forwarded=True
    save()

def reconcile():
    raw=regular(PHASE/"receipt.json",16*MIB)
    receipt_input={"path":str(PHASE/"receipt.json"),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
    # json.loads(bytes) decodes the same text while its caller still owns raw.
    # Retire that full binary copy before allocating the complete JSON object.
    text=raw.decode(json.detect_encoding(raw),"surrogatepass")
    del raw
    v=json.loads(text)
    del text
    assert v["schema"]=="pinkha.original-anytypecore-cohort40-native-controller/1"
    assert v["agent_id"]==AGENT and v["conversation_id"]==CONVERSATION and v["run"]==RUN
    assert v["source"]==args.source and v["attempt"]==args.attempt and v["cohort"]=="candidate"
    assert v["controllerSHA256"]==CONTROLLER_SHA and v["specSHA256"]==SOURCE_SPEC_SHA
    assert v["allocationSHA256"]==args.allocation_plan_sha256
    assert v["controller_pid"]==p.pid and v["controller_pgid"]==p.pid
    assert v["workspace"]==str(WORK) and v["phase"]==str(PHASE)
    assert all(v[k]==0 for k in ("generatorInvocations","simulatorActions","deviceActions"))
    assert v["innerChildrenClosed"] is True and v["allActualChildrenClosed"] is True
    assert v["closure_pending"] is False and not v.get("terminalWriteError")
    assert isinstance(v["commands"],list)
    for item in v["commands"]:
        assert not item.get("launchIdentityUnknown")
        if not item.get("launchStarted"):continue
        assert item["parentReaped"] is True and item["signalAuthorityRetired"] is True
        assert item["closureVerified"] is True and not item.get("outputCloseErrors")
    r["innerReceipt"]=receipt_input
    if os.path.lexists(INNER_LEASE):
        lr=regular(INNER_LEASE,16*MIB);lv=json.loads(lr)
        assert lv["schema"]=="pinkha.anytypecore-cohort40-native-lease/1"
        assert lv["agent_id"]==AGENT and lv["conversation_id"]==CONVERSATION and lv["run"]==RUN
        assert lv["workspace"]==str(WORK) and lv["source"]==args.source
        # The original producer updates phase to each actual owned child label.
        # Commands from admission precede lease creation; leased children are its suffix.
        lease_children=lv["owned_children"]; assert isinstance(lease_children,list)
        launched=[{"phase":item["label"],"pid":item["pid"],"pgid":item["pgid"]}
                  for item in v["commands"] if item.get("launchStarted") is True]
        assert lease_children==(launched[-len(lease_children):] if lease_children else [])
        assert lv["phase"]==(lease_children[-1]["phase"] if lease_children else args.attempt)
        assert lv["controllerSHA256"]==CONTROLLER_SHA and lv["specSHA256"]==SOURCE_SPEC_SHA
        assert lv["pid"]==p.pid and lv["pgid"]==p.pid
        assert lv["state"]=="finished" and lv["closure_pending"] is False
        assert lv["closure_state"]=="verified" and not lv.get("child_pid") and lv["exit"]==v["exit"]
        assert all(x.get("historicallyClosed") is True for x in lv["actual_children"])
        r["innerLease"]={"path":str(INNER_LEASE),"bytes":len(lr),"sha256":hashlib.sha256(lr).hexdigest(),"state":"finished"}
    else:
        assert v["exit"]!=0 and v["nativeDispatched"] is False and v["cacheReuseSafe"] is False
        r["innerLease"]={"path":str(INNER_LEASE),"absent":True,"nativeQualified":False}
    assert v["exit"]==p.returncode
    assert sha(CONTROLLER)==CONTROLLER_SHA and sha(SOURCE_SPEC)==SOURCE_SPEC_SHA
    assert sha(args.allocation_plan)==args.allocation_plan_sha256
    if v["exit"]==0:
        assert v["status"]=="ACTUAL_CORE40_CANDIDATE_PASS_ALL_CUSTODY_CLOSED"
        assert all(v[k] is True for k in ("sourceStable","dependenciesStable","resolverOutputsStable","originalPinStable",
            "sourceAndDependencyProofComplete","custodyComplete","cacheReuseSafe","nativeAcceptance"))
        assert v["sourceInputCount"]==72 and v["sourceInputBytes"]==189552 and v["tests_run"]==40
        assert v["actualCases"]["counts"]=={"totalTestCount":40,"passedTests":40,"failedTests":0,"skippedTests":0}
        assert v["actualCases"]["complete40"] is True and v["actualCases"]["nativeAcceptance"] is True
        assert v["completeCustody"]["allMembersReadBack"] is True and v["completeCustody"]["liveTreesStable"] is True
        assert r["innerLease"]["state"]=="finished"
    r["nativeResult"]={k:v.get(k) for k in ("status","exit","sourceStable","dependenciesStable",
        "tests_run","nativeDispatched","resolveDispatched","resolveExit","nativeExit","nativeAcceptance",
        "resolverOutputsStable","originalPinStable","sourceAndDependencyProofComplete",
        "custodyComplete","cacheReuseSafe","actualCases","error")}
    r["originalChildClosureCount"]=sum(x.get("launchStarted") is True for x in v["commands"])
    return v

assert hashlib.sha256(regular(Path(__file__),256*1024)).hexdigest()==args.expected_supervisor_sha256
assert sha(CONTROLLER)==CONTROLLER_SHA and sha(SOURCE_SPEC)==SOURCE_SPEC_SHA
assert sha("/Users/m1/AGENTS.md")=="5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc"
allocation_path=Path(args.allocation_plan)
assert allocation_path==CONTROL/"root-allocation.json"
allocation_raw=regular(allocation_path,MIB)
assert hashlib.sha256(allocation_raw).hexdigest()==args.allocation_plan_sha256
allocation=json.loads(allocation_raw)
assert allocation["schema"]=="pinkha.anytypecore-cohort40-root-native-allocation/1"
assert allocation["authorized"] is True and allocation["attempts"]==1
assert allocation["root_agent_id"]==ROOT_AGENT
assert allocation["agent_id"]==AGENT and allocation["conversation_id"]==CONVERSATION and allocation["run"]==RUN
assert allocation["host"]==HOST and allocation["attempt"]==args.attempt and allocation["source"]==args.source
assert allocation["controllerSHA256"]==CONTROLLER_SHA and allocation["specSHA256"]==SOURCE_SPEC_SHA
assert allocation["supervisorSHA256"]==args.expected_supervisor_sha256
assert re.fullmatch("[a-f0-9]{64}",allocation["rootAuthorizationReference"])
assert re.fullmatch("[a-f0-9]{64}",allocation["rootSourceReviewSHA256"])
assert allocation["nativeDiskBytes"]==5*1024**3//2 and allocation["nativeMemoryBytes"]==2*1024**3
assert allocation["candidateAuthorized"] is True and allocation["cohort"]=="candidate" and allocation["methods"]==40
for path in (CONTROL_ROOT,CONTROL,LEASE_DIR):
    st=path.lstat()
    assert stat.S_ISDIR(st.st_mode) and st.st_uid==501 and path.resolve()==path
for path in (PHASE,RECEIPT,LEASE_PATH,INNER_LEASE,Path(str(PREFIX)+".stdout"),Path(str(PREFIX)+".stderr")):
    assert not os.path.lexists(path), "No repeated or ambiguous native phase"

for number in HANDLED:signal.signal(number,on_signal)
signal.pthread_sigmask(signal.SIG_SETMASK,set(bootstrap_mask))
signal.setitimer(signal.ITIMER_REAL,max(0.01,WORK_DEADLINE-time.monotonic()))
stdout=stderr=None
try:
    lease={"schema":"pinkha.anytypecore-cohort40-native-supervisor-lease/1","project":"Anytype / Pinkha",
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
          "--allocation",str(allocation_path),"--allocation-sha256",args.allocation_plan_sha256]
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
            env={**os.environ,"DEVELOPER_DIR":"/Applications/Xcode.app/Contents/Developer"})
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
            grace_end=min(HARD,time.monotonic()+200)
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
          "nativeResult":r.get("nativeResult"),"error":r.get("error"),"closureError":r.get("closureError")}),flush=True)
sys.exit(code)
