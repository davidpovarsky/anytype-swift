#!/usr/bin/env python3
"""One strict-SSH Media hosted baseline launch; SOURCE ONLY until allocated."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import shlex
import signal
import socket
import stat
import subprocess
import sys
import time
import traceback

BASE=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
WORK="/Users/m1/builds/pinkha-next-media-cache-heating-255b921a"
AGENT="agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION="conv-255b921ab603498188a57fe1ea49dfdb"
RUN="chat-f5a7a372d31b4181a25a185af4a8ccc8"
ROOT_AGENT="agent-47d24eb4e77347f6a89ad79ed46edd17"
HOST="b9c3396a-d75c-4700-870e-9cb7387c97ae"
CONTROLLER_SHA="80c599261a4110e8f11c637e0207ce647b8ff2707833b934a436a974b434b92d"
NATIVE_PLAN_SHA="444c3c017bcf1be5d31273e8f8a22c3255bfc7f677e1025a68e562749df39b60"
SUPERVISOR_SHA="0fdc9f5d0bd8600d8007697e1dd998290b545799adc3374a6f18cf428323726c"
REMOTE_DOC=WORK+"/source/docs/validation/20261206-next-media-cache-heating"
REMOTE_SUPERVISOR=REMOTE_DOC+"/runtime-supervisor-source-r1/remote_supervisor.py"
REMOTE_CONTROLLER=REMOTE_DOC+"/runtime-controller-source-r1/run_original_hosted_baseline.py"
REMOTE_NATIVE_PLAN=REMOTE_DOC+"/runtime-controller-source-r1/hosted-native-source-plan.json"
MIB=1024**2
HANDLED={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
START=time.monotonic()
HARD=START+3550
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
assert specpath.is_relative_to(BASE/"media-cache-heating-runtime-supervisor-source-r1")
raw=plain(specpath,MIB)
assert digest(raw)==args.launch_spec_sha256
spec=json.loads(raw)
assert spec["schema"]=="pinkha.original-media-hosted-launch-spec/1"
assert spec["status"]=="ROOT_ALLOCATED_SOURCE_STAGED"
assert spec["root_agent_id"]==ROOT_AGENT and spec["agent_id"]==AGENT
assert spec["conversation_id"]==CONVERSATION and spec["run"]==RUN
assert spec["host"]==HOST and spec["workspace"]==WORK
assert spec["controllerSHA256"]==CONTROLLER_SHA and spec["nativePlanSHA256"]==NATIVE_PLAN_SHA
assert spec["supervisorSHA256"]==SUPERVISOR_SHA
assert spec["launcherSHA256"]==args.expected_launcher_sha256 and spec["rootAuthorizationReference"]
assert re.fullmatch("[a-f0-9]{40}",spec["source"]) and re.fullmatch("[a-z0-9][a-z0-9-]{1,55}",spec["attempt"])
assert spec["phase"] in ("build","test")
assert spec["controllerPath"]==REMOTE_CONTROLLER and spec["supervisorPath"]==REMOTE_SUPERVISOR
assert spec["nativePlanPath"]==REMOTE_NATIVE_PLAN
assert spec["allocationPath"].startswith(WORK+"/inputs/") and "/../" not in spec["allocationPath"]
assert re.fullmatch("[a-f0-9]{64}",spec["allocationSHA256"])
assert bool(spec["deviceAuthorizationPath"])==bool(spec["deviceAuthorizationSHA256"])==(spec["phase"]=="test")
if spec["phase"]=="test":
    assert spec["deviceAuthorizationPath"].startswith(WORK+"/inputs/") and "/../" not in spec["deviceAuthorizationPath"]
    assert re.fullmatch("[a-f0-9]{64}",spec["deviceAuthorizationSHA256"])
# A future real source stage must produce this owned, exact, native-free closure.
# The unbound template cannot invent a completed source stage or allocation.
stagepath=Path(spec["sourceStageProofPath"])
assert stagepath.is_relative_to(BASE)
stage_raw=plain(stagepath,8*MIB)
assert digest(stage_raw)==spec["sourceStageProofSHA256"]
stage=json.loads(stage_raw)
assert stage["schema"]=="pinkha.original-media-source-stage/1"
assert stage["status"]=="SOURCE_FROZEN_NO_NATIVE_ALL_OWNED_CLOSED"
assert stage["agent_id"]==AGENT and stage["conversation_id"]==CONVERSATION and stage["run"]==RUN
assert stage["sourceSHA"]==spec["source"] and stage["nativeTests"]==0
assert stage["allActualChildrenClosed"] is True and stage["sourceStable"] is True
assert stage["controllerSHA256"]==CONTROLLER_SHA and stage["supervisorSHA256"]==SUPERVISOR_SHA
attempt_root=BASE/"media-cache-heating-hosted-execution"/spec["attempt"]
assert attempt_root.parent.is_dir() and attempt_root.parent.resolve()==attempt_root.parent
assert not os.path.lexists(attempt_root)
attempt_root.mkdir(mode=0o700)
r={"schema":"pinkha.original-media-hosted-gcp-launch/1","agent_id":AGENT,"conversation_id":CONVERSATION,
   "run":RUN,"specSHA256":args.launch_spec_sha256,"launcherSHA256":args.expected_launcher_sha256,
   "source":spec["source"],"attempt":spec["attempt"],"phase":spec["phase"],"started":now(),
   "status":"PREPARING_ONE_EXACT_LAUNCH","sourceStageProofSHA256":spec["sourceStageProofSHA256"],
   "commands":[],"automaticRetry":False,"nativeReplay":False,
   "GCPBudget":{"diskBytes":64*MIB,"memoryBytes":256*MIB},"remoteSignalsFromReceiptIDs":False}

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
    return ["sudo","-n","-u","d_povarsky","-H","ssh","-T","-o","BatchMode=yes",
            "-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=6","scaleway-mac-2",
            shlex.join(["/usr/bin/python3","-c",code_string])]

def start(label,argv):
    global launch
    assert re.fullmatch("[a-z0-9-]+",label) and time.monotonic()<HARD
    row={"label":label,"argv":argv,"started":now(),"launchStarted":False}
    r["commands"].append(row);save()
    out=err=None;p=None
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,HANDLED)
    try:
        out=(attempt_root/(label+".stdout")).open("xb")
        err=(attempt_root/(label+".stderr")).open("xb")
        inherited=sorted(int(x) for x in previous)
        envelope=("import os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,"
                  +repr(inherited)+");os.execvpe(sys.argv[1],sys.argv[1:],os.environ)")
        row["launchStarted"]=True
        p=subprocess.Popen([sys.executable,"-c",envelope,*argv],stdin=subprocess.DEVNULL,
            stdout=out,stderr=err,start_new_session=True)
        children.append((label,p));handles[id(p)]=(out,err,row)
        if label=="one-native-launch":launch=p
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

CFG={**spec,"agent":AGENT,"conversation":CONVERSATION,"run":RUN}
# Exact source-only control readers are embedded below at publication.
CANCEL_CODE = "import hashlib,json,os,socket,stat\nfrom pathlib import Path\nassert socket.gethostname()==CFG[\"host\"] and os.getuid()==os.geteuid()==501\nwork=Path(CFG[\"workspace\"]);p=work/\"evidence\"/(CFG[\"attempt\"]+\"-supervisor.cancel.json\")\nassert p.parent.resolve()==p.parent and p.parent.stat().st_uid==501\nap=Path(CFG[\"allocationPath\"]);st=ap.lstat()\nassert stat.S_ISREG(st.st_mode) and not ap.is_symlink() and ap.resolve()==ap and st.st_uid==501 and st.st_size<=1048576\nraw=ap.read_bytes();assert hashlib.sha256(raw).hexdigest()==CFG[\"allocationSHA256\"]\na=json.loads(raw)\nassert a[\"status\"]==\"EXPLICIT_ROOT_ALLOCATION\" and a[\"source_sha\"]==CFG[\"source\"]\nassert a[\"attempt\"]==CFG[\"attempt\"] and a[\"agent_id\"]==CFG[\"agent\"] and a[\"conversation_id\"]==CFG[\"conversation\"]\nvalue={\"schema\":\"pinkha.original-media-hosted-cancel/1\",\"agent_id\":CFG[\"agent\"],\"conversation_id\":CFG[\"conversation\"],\n       \"run\":CFG[\"run\"],\"attempt\":CFG[\"attempt\"],\"source_sha\":CFG[\"source\"],\n       \"supervisor_sha256\":CFG[\"supervisorSHA256\"],\"allocation_plan_sha256\":CFG[\"allocationSHA256\"],\n       \"request\":\"COOPERATIVE_CANCEL_THIS_EXACT_PHASE\"}\ndata=(json.dumps(value,sort_keys=True)+\"\\n\").encode()\nif os.path.lexists(p):\n st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==501 and not p.is_symlink()\n assert p.read_bytes()==data\nelse:\n with p.open(\"xb\") as f:f.write(data);f.flush();os.fsync(f.fileno())\nprint(json.dumps({\"status\":\"EXACT_OWNED_COOPERATIVE_REQUEST_RETAINED\",\"path\":str(p),\"bytes\":len(data),\"sha256\":hashlib.sha256(data).hexdigest(),\"signalsSent\":False}))\n"
SNAPSHOT_CODE = "import hashlib,json,os,socket,stat\nfrom pathlib import Path\nassert socket.gethostname()==CFG[\"host\"] and os.getuid()==os.geteuid()==501\nwork=Path(CFG[\"workspace\"]);phase=work/\"evidence\"/CFG[\"attempt\"]\nstate=Path(\"/Users/m1/.local/state/mac-storage/leases\")\nprefix=\"pinkha-next-media-cache-heating-hosted-255b921a-\"+CFG[\"attempt\"]\nr={\"schema\":\"pinkha.original-media-hosted-remote-closure-snapshot/1\",\"signalsSent\":False,\"files\":{},\"processes\":[]}\ndef take(label,path,maximum=32*1024**2):\n path=Path(path);s=path.lstat()\n assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not path.is_symlink()\n assert path.resolve()==path and s.st_size<=maximum\n raw=path.read_bytes();v=json.loads(raw);a=path.lstat()\n assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)\n r[\"files\"][label]={\"path\":str(path),\"bytes\":len(raw),\"sha256\":hashlib.sha256(raw).hexdigest()}\n return v\ndef identity(v):\n assert v[\"agent_id\"]==CFG[\"agent\"] and v[\"conversation_id\"]==CFG[\"conversation\"] and v[\"run\"]==CFG[\"run\"]\ndef absent(pid,group=False):\n assert isinstance(pid,int) and not isinstance(pid,bool) and pid>1\n try:(os.killpg if group else os.kill)(pid,0);return False\n except ProcessLookupError:return True\n except PermissionError:return False\ndef probe(label,pid,pgid):\n assert pgid==pid\n row={\"label\":label,\"pid\":pid,\"pgid\":pgid,\"pidAbsent\":absent(pid),\"groupAbsent\":absent(pgid,True),\"signalsSent\":False}\n r[\"processes\"].append(row);return row[\"pidAbsent\"] and row[\"groupAbsent\"]\nsup=take(\"supervisorReceipt\",work/\"evidence\"/(CFG[\"attempt\"]+\"-supervisor.json\"));identity(sup)\nassert sup[\"schema\"]==\"pinkha.original-media-hosted-supervisor/1\"\nassert sup[\"source_sha\"]==CFG[\"source\"] and sup[\"attempt\"]==CFG[\"attempt\"] and sup[\"phase\"]==CFG[\"phase\"] and sup[\"cohort\"]==\"baseline\"\nassert sup[\"controller_sha256\"]==CFG[\"controllerSHA256\"] and sup[\"supervisor_sha256\"]==CFG[\"supervisorSHA256\"]\nassert sup[\"native_plan_sha256\"]==CFG[\"nativePlanSHA256\"] and sup[\"allocation_plan_sha256\"]==CFG[\"allocationSHA256\"]\nsl=take(\"supervisorLease\",state/(prefix+\"-supervisor.json\"));identity(sl)\nassert sl[\"schema\"]==\"pinkha.original-media-hosted-supervisor-lease/1\" and sl[\"workspace\"]==str(work/\"evidence\")\nassert sl[\"source_head\"]==CFG[\"source\"] and sl[\"attempt\"]==CFG[\"attempt\"]\nassert sl[\"controller_sha256\"]==CFG[\"controllerSHA256\"] and sl[\"supervisor_sha256\"]==CFG[\"supervisorSHA256\"]\nassert sl[\"allocation_plan_sha256\"]==CFG[\"allocationSHA256\"]\nassert sl[\"pid\"]==sup[\"wrapperPID\"] and sl[\"pgid\"]==sup[\"wrapperPGID\"]\nassert sl[\"exit_code\"]==sup[\"exitCode\"]\nclosed=probe(\"supervisor\",sup[\"wrapperPID\"],sup[\"wrapperPGID\"])\nclosed=closed and sup[\"allOriginalProcessesClosed\"] is True and sl[\"state\"]==\"finished\"\nclosed=closed and sl[\"closure_state\"]==\"verified\" and sl[\"closure_pending\"] is False\nif sl[\"state\"]==\"finished\":\n assert not sl.get(\"child_pid\") and not sl.get(\"child_pgid\")\nif sup.get(\"noControllerDispatched\") is True:\n assert not os.path.lexists(phase) and not os.path.lexists(state/(prefix+\".json\"))\n assert sup.get(\"launchIdentityUnknown\") is False and sup.get(\"controllerPID\") is None\n r[\"nativeResult\"]={\"tests_run\":0,\"native_dispatched\":False}\nelse:\n native=take(\"nativeReceipt\",phase/\"receipt.json\");identity(native)\n assert native[\"schema\"]==\"pinkha.original-media-cache-heating-hosted-native/1\"\n assert native[\"source_sha\"]==CFG[\"source\"] and native[\"attempt\"]==CFG[\"attempt\"]\n assert native[\"phase\"]==CFG[\"phase\"] and native[\"cohort\"]==\"baseline\"\n assert native[\"controller_sha256\"]==CFG[\"controllerSHA256\"]\n assert native[\"allocation_plan\"][\"sha256\"]==CFG[\"allocationSHA256\"]\n assert native[\"controller_pid\"]==sup[\"controllerPID\"] and native[\"controller_pgid\"]==sup[\"controllerPGID\"]\n assert native[\"controller_exit_code\"]==sup[\"controllerClosure\"][\"exit\"]\n assert sup[\"nativeReceipt\"]==r[\"files\"][\"nativeReceipt\"]\n closed=probe(\"controller\",native[\"controller_pid\"],native[\"controller_pgid\"]) and closed\n closed=closed and native[\"all_owned_processes_and_device_closed\"] is True\n assert isinstance(native[\"owned_process_closure\"],list)\n for i,row in enumerate(native[\"owned_process_closure\"]):\n  assert row[\"parentReaped\"] is True and row[\"signalAuthorityRetired\"] is True\n  assert row[\"pidAbsent\"] is True and row[\"groupAbsent\"] is True\n  closed=probe(\"native-child-\"+str(i),row[\"pid\"],row[\"pgid\"]) and closed\n nested=native[\"generator_read_closure_final\"]\n assert nested[\"allClosed\"] is True\n nested=nested.get(\"historicalClosure\",nested)\n for i,row in enumerate(nested.get(\"currentReadChildren\",[])):\n  assert row[\"native\"][\"parentReaped\"] is True and row[\"native\"][\"signalAuthorityRetired\"] is True\n  closed=probe(\"generator-read-\"+str(i),row[\"pid\"],row[\"pgid\"]) and closed\n il=state/(prefix+\".json\")\n if os.path.lexists(il):\n  lv=take(\"nativeLease\",il);identity(lv)\n  assert lv[\"workspace\"]==str(work) and lv[\"source_head\"]==CFG[\"source\"]\n  assert lv[\"pid\"]==native[\"controller_pid\"] and lv[\"pgid\"]==native[\"controller_pgid\"]\n  assert lv[\"exit_code\"]==native[\"controller_exit_code\"]\n  assert native[\"lease_path\"]==str(il) and native[\"lease_finished\"] is True\n  assert sup[\"nativeLease\"][\"sha256\"]==r[\"files\"][\"nativeLease\"][\"sha256\"]\n  closed=closed and lv[\"state\"]==\"finished\" and lv[\"closure_state\"]==\"verified\" and not lv.get(\"closure_pending\",False)\n  if lv[\"state\"]==\"finished\":assert not lv.get(\"child_pid\")\n else:\n  assert native[\"own_native_lease_never_created\"] is True and not native.get(\"lease_path\")\n  assert native[\"tests_run\"]==0 and not native.get(\"native_dispatched_at\")\n  assert sup[\"nativeLease\"][\"absent\"] is True\n if native.get(\"device_handoff\"):\n  assert native[\"owned_simulator_returned_shutdown\"] is True\n r[\"nativeResult\"]={k:native.get(k) for k in [\"status\",\"native_exit_code\",\"actual_case_counts\",\"tests_run\",\n   \"actual_xctest_nodes_observed\",\"source_sdk_stable\",\"native_binary_custody_complete\",\n   \"runtime_result_qualified\",\"cache_reuse_safe\",\"controller_exit_code\",\"error\",\"postflight_custody_error\"]}\nfor label,path,expected in [(\"controllerSource\",CFG[\"controllerPath\"],CFG[\"controllerSHA256\"]),\n                            (\"supervisorSource\",CFG[\"supervisorPath\"],CFG[\"supervisorSHA256\"]),\n                            (\"nativePlan\",CFG[\"nativePlanPath\"],CFG[\"nativePlanSHA256\"]),\n                            (\"allocation\",CFG[\"allocationPath\"],CFG[\"allocationSHA256\"])]:\n path=Path(path);s=path.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not path.is_symlink() and path.resolve()==path\n assert s.st_size<1024**2\n raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest();assert digest==expected\n r[\"files\"][label]={\"path\":str(path),\"bytes\":len(raw),\"sha256\":digest}\nr.update(allOriginalProcessesClosed=bool(closed),supervisorExit=sup[\"exitCode\"],status=\"ACTUAL_REMOTE_CLOSURE_VERIFIED\" if closed else \"CLOSURE_PENDING\")\nprint(json.dumps(r,sort_keys=True))\n"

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
    assert v["schema"]=="pinkha.original-media-hosted-remote-closure-snapshot/1" and v["signalsSent"] is False
    r["remoteSnapshot"]=v;save()
    return v

for number in HANDLED:signal.signal(number,on_signal)
signal.setitimer(signal.ITIMER_REAL,max(0.01,HARD-time.monotonic()))
save()
try:
    argv=["/usr/bin/python3",REMOTE_SUPERVISOR,"--source",spec["source"],
          "--attempt",spec["attempt"],"--phase",spec["phase"],
          "--allocation-plan",spec["allocationPath"],"--allocation-plan-sha256",spec["allocationSHA256"],
          "--expected-supervisor-sha256",SUPERVISOR_SHA]
    if spec["phase"]=="test":
        argv.extend(["--device-authorization",spec["deviceAuthorizationPath"],
                     "--device-authorization-sha256",spec["deviceAuthorizationSHA256"]])
    # A fresh source-staged script is executed. There is no stdin payload or retry.
    bootstrap=("import os\n"
               "if os.getpgrp()!=os.getpid():os.setsid()\n"
               "os.execv('/usr/bin/python3',"+repr(argv)+")\n")
    if cancelled is not None:raise InterruptedError("Cancelled before native SSH launch")
    launch=start("one-native-launch",ssh_argv(bootstrap))
    r["status"]="ONE_ACTUAL_SSH_LAUNCH_IN_PROGRESS";save()
    if not wait_until(launch,START+3090,True):
        r["cooperativeReason"]="signal/output bound/deadline"
        request_cancel()
        wait_until(launch,min(HARD-60,time.monotonic()+360))
except BaseException as error:
    r["error"]={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()}
finally:
    signal.setitimer(signal.ITIMER_REAL,0)
    if launch is not None and id(launch) not in retired:
        try:
            request_cancel()
            wait_until(launch,min(HARD-60,time.monotonic()+360))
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
        r["status"]="ACTUAL_REMOTE_RESULT_AND_BOTH_HOST_CLOSURES_RETAINED"
    else:
        code=125;r["status"]="CLOSURE_PENDING_NO_RETRY"
    r.update(exitCode=code,finished=now(),kernelSelfMaxRSSBytes=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)*1024,
             kernelLargestReapedChildMaxRSSBytes=int(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)*1024,
             rssBoundary="Linux kernel high-water observations; not simultaneous descendant physical peak")
    save()
    print(json.dumps({"status":r["status"],"exitCode":code,"receipt":str(attempt_root/"receipt.json"),
          "allLocalProcessesClosed":all_local,"allRemoteProcessesClosed":all_remote,
          "nativeResult":remote_snapshot.get("nativeResult") if remote_snapshot else None,
          "error":r.get("error"),"remoteClosureReadError":r.get("remoteClosureReadError")}),flush=True)
sys.exit(code)
