#!/usr/bin/env python3
"""One finite original Video candidate launch. Source-only until the single candidate phase is allocated."""
import datetime,hashlib,json,os,pathlib,resource,signal,socket,stat,subprocess,sys,time,traceback
P=pathlib.Path; MIB=1024**2
WORK=P("/Users/m1/builds/pinkha-next-video-preview-255b921a")
SOURCE="abac1221258435fa0fb4656cf1e4130a691b306a"; COHORT="candidate10"; ATTEMPT="candidate-r1"
AGENT="agent-3f0aa566e5f5467cb3a39b8f30884658"; CONV="conv-255b921ab603498188a57fe1ea49dfdb"; RUN="chat-f5a7a372d31b4181a25a185af4a8ccc8"
CONTROLLER_SHA="52ed0a9b032d4cb0c719ebe7c2b07ba5be6370542b1686e5ca1de707de69fb74"
SPEC_SHA="7ee1a4e4100a8eadfb2f2d1524dba6796617ce1908b0e5ddbc02b7f69f94600f"
DOC=WORK/"source/docs/validation/20261206-next-video-preview-lifetime"
CONTROLLER=DOC/"run_original_catalyst.py"; SPEC=DOC/"native-plan.json"
PHASE=WORK/"evidence"/ATTEMPT; PREFIX=WORK/"evidence"/(ATTEMPT+"-launch")
WRAPPER_RECEIPT=P(str(PREFIX)+".json")
STATE=P("/Users/m1/.local/state/mac-storage/leases")
WRAPPER_LEASE=STATE/("pinkha-next-video-preview-255b921a-"+ATTEMPT+"-launch.json")
INNER_LEASE=STATE/("pinkha-next-video-preview-255b921a-"+ATTEMPT+".json")
START=time.monotonic(); HARD=START+2520
child=None; retired=None; lease=None; code=125
r={"schema":"pinkha-original-video-native-launch/1","source":SOURCE,"cohort":COHORT,"attempt":ATTEMPT,
 "controllerSHA256":CONTROLLER_SHA,"specSHA256":SPEC_SHA,"agent_id":AGENT,"conversation_id":CONV,"run":RUN,
 "status":"PREFLIGHT","execution":"ONE_ORIGINAL_CONTROLLER","wrapperBudget":{"diskBytes":16*MIB,"memoryBytes":64*MIB},
 "wrapperBudgetWithinExistingSource64MiB128MiB":True}
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):
 h=hashlib.sha256()
 with P(p).open("rb") as f:
  for c in iter(lambda:f.read(MIB),b""):
   assert time.monotonic()<HARD;h.update(c)
 return h.hexdigest()
def regular(p,limit):
 p=P(p);s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and p.resolve()==p and not p.is_symlink() and s.st_size<=limit
 return p.read_bytes()
def put(p,value,initial=False):
 p=P(p);q=p if initial else p.with_name(p.name+".next-"+str(os.getpid()))
 with q.open("x") as f:json.dump(value,f,sort_keys=True,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
 if not initial:os.replace(q,p)
def save():
 if lease is not None:put(WRAPPER_LEASE,lease)
 put(WRAPPER_RECEIPT,r)
def observe():
 global retired
 value={"pid":child.pid,"pgid":child.pid,"exit":child.poll(),"parentReaped":child.poll() is not None}
 for key,fn in [("pidAbsent",os.kill),("groupAbsent",os.killpg)]:
  try:fn(child.pid,0);value[key]=False
  except ProcessLookupError:value[key]=True
  except PermissionError:value[key]=False
 if retired is None and value["parentReaped"] and value["pidAbsent"] and value["groupAbsent"]:
  retired={**value,"retiredAt":now(),"futureSignalAuthority":False}
 return {**retired,"currentNumericObservation":value} if retired is not None else value
def stop():
 if child is None or retired is not None:return
 for sig,grace in [(signal.SIGTERM,180),(signal.SIGKILL,20)]:
  if child.poll() is not None:break
  try:os.killpg(child.pid,sig)
  except ProcessLookupError:break
  try:child.wait(timeout=max(0.1,min(grace,HARD-time.monotonic())))
  except subprocess.TimeoutExpired:pass
 observe()
def interrupted(signum,frame):raise InterruptedError("Owned launch signal "+str(signum))
def reconcile():
 receipt=PHASE/"receipt.json"
 raw=regular(receipt,8*MIB);v=json.loads(raw)
 assert v["source_sha"]==SOURCE and v["cohort"]==COHORT and v["attempt"]==ATTEMPT
 assert v["agent_id"]==AGENT and v["conversation_id"]==CONV and v["run"]==RUN
 assert v["controller_sha256"]==CONTROLLER_SHA
 r["nativeReceipt"]={"path":str(receipt),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
 r["nativeResult"]={k:v.get(k) for k in ["status","tests_run","actual_counts","native_exit_code","controller_exit_code","cache_reuse_safe","custody_sealed","source_stable","component_stable","dependencies_stable","finished_at","error","custody_error"]}
 entries=v.get("owned_process_closure")
 assert isinstance(entries,list) and v.get("all_owned_processes_closed") is True
 assert all(x.get("parentReaped") is True and x.get("pidAbsent") is True and x.get("groupAbsent") is True for x in entries)
 r["originalChildClosureCount"]=len(entries)
 if INNER_LEASE.exists():
  lb=regular(INNER_LEASE,8*MIB);lv=json.loads(lb)
  assert lv["agent_id"]==AGENT and lv["conversation_id"]==CONV and lv["run"]==RUN
  assert lv["workspace"]==str(WORK/"source") and lv["source_head"]==SOURCE and lv["cohort"]==COHORT
  assert lv["pid"]==child.pid and lv["state"]=="finished" and lv["closure_state"]=="verified" and lv["closure_pending"] is False
  assert not lv.get("child_pid") and lv["exit_code"]==v["controller_exit_code"]
  r["nativeLease"]={"path":str(INNER_LEASE),"bytes":len(lb),"sha256":hashlib.sha256(lb).hexdigest(),"state":lv["state"]}
 else:
  assert not v.get("lease_path") and v.get("tests_run")==0
  r["nativeLease"]={"path":str(INNER_LEASE),"absent":True,"nativeDispatched":False}
 assert sha(CONTROLLER)==CONTROLLER_SHA and sha(SPEC)==SPEC_SHA
 assert v["controller_exit_code"]==child.returncode
 return v
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
for p in [WORK,WORK/"evidence",WORK/"source",DOC,STATE]:
 s=p.lstat();assert stat.S_ISDIR(s.st_mode) and s.st_uid==501 and p.resolve()==p
for p in [WRAPPER_RECEIPT,WRAPPER_LEASE,INNER_LEASE,PHASE,P(str(PREFIX)+".stdout"),P(str(PREFIX)+".stderr")]:
 assert not os.path.lexists(p),"Refuse repeated/ambiguous attempt: "+str(p)
assert sha(CONTROLLER)==CONTROLLER_SHA and sha(SPEC)==SPEC_SHA
assert sha(WORK/"evidence/source-stage-r7.json")=="94dad43d796303e646a1a143dc894bf9e2b5582d36e27fa9b18a89baf5fc85fc"
# Complete immutable R1 and actual R2 remain preserved before candidate reuse.
assert sha(WORK/"evidence/video-preview-baseline-r1-complete.tar.gz")=="869c04d14e664e972c541c1fc25db964055699b1a6a3793fbcc978130bbc52fd"
assert sha(WORK/"evidence/baseline-r1/receipt.json")=="710116e1551c560e4383276100e2e89ac00cd407a20c44f5df8db06bc2ce503d"
assert sha(WORK/"evidence/video-preview-baseline-r2-complete.tar.gz")=="7ea0f13a3647bf8b138374162d4e1a02dad2b0c212a6cd61c15f835f3eb6cf49"
assert sha(WORK/"evidence/baseline-r2/receipt.json")=="885186e5723c77555c6a1df8261d9e8f5f40645ceadd4f12a277416446009c95"
assert sha(WORK/"evidence/baseline-r2-complete-r2/receipt.json")=="34412ce35a9bde994ff895b54fa87869488104676ddee10dc9d00d77170fc798"
prior=json.loads(regular(WORK/"evidence/baseline-r2/receipt.json",8*MIB))
assert prior["source_sha"]=="3138037bc37331f5bae3962482778884150ef269" and prior["tests_run"]==10 and prior["native_exit_code"]==prior["controller_exit_code"]==65
assert prior["actual_counts"]=={"failedTests":5,"passedTests":5,"skippedTests":0,"totalTestCount":10}
assert all(prior[x] is True for x in ["all_owned_processes_closed","custody_sealed","cache_reuse_safe","source_stable","component_stable","dependencies_stable"])
sealed=json.loads(regular(WORK/"evidence/baseline-r2-complete-r2/receipt.json",8*MIB))
assert sealed["sourceUnchanged"] and sealed["noCacheMutation"] and sealed["rawMovieExports"]==12
assert sealed["fixtureRetentionLimitation"]["retainedDirectoryWitnesses"]=="NOT_PROVEN"
for name,expected in [("baseline-r2","cfd01eab728a72303a3211fa11318cfc3583512636fdb60d6e9448275309ec78"),("baseline-r2-launch","8649cee40c59ae05c46e8d42bdd2b52efd1d3b69cf2e5001c05344ac8f06003a"),("source-r7","24eaea3d5ba7116671cc4f6bc2e3bbb024069563f8dceb3fe4cc3ef8233ea45a")]:
 p=STATE/("pinkha-next-video-preview-255b921a-"+name+".json")
 assert sha(p)==expected
 owned=json.loads(regular(p,8*MIB))
 assert owned["agent_id"]==AGENT and owned["conversation_id"]==CONV and owned["run"]==RUN
 assert owned["state"]=="finished" and owned["closure_state"]=="verified" and owned["closure_pending"] is False
r["priorR2"]={"source":prior["source_sha"],"nativeExit":65,"testsRun":10,"actualCounts":prior["actual_counts"],"completeArchiveSHA256":"7ea0f13a3647bf8b138374162d4e1a02dad2b0c212a6cd61c15f835f3eb6cf49","sealReceiptSHA256":"34412ce35a9bde994ff895b54fa87869488104676ddee10dc9d00d77170fc798","retainedDirectoryWitnesses":"NOT_PROVEN","leaseClosure":"EXACT_FINISHED_ORIGINAL_RECORDS_VERIFIED"}
for sig in [signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM]:signal.signal(sig,interrupted)
signal.alarm(2310)
try:
 lease={"project":"Anytype / Pinkha","workspace":str(WORK/"evidence"),"state":"running","pid":os.getpid(),
  "agent_id":AGENT,"conversation_id":CONV,"run":RUN,"estimate_incremental_bytes":16*MIB,"estimate_memory_bytes":64*MIB,
  "purpose":"Finite source-budget launch wrapper for original Video candidate; native controller separately admits2GiB/1.5GiB",
  "started":now(),"source_head":SOURCE,"attempt":ATTEMPT,"closure_pending":True}
 put(WRAPPER_LEASE,lease,True)
 r.update(started=now(),status="STARTING",wrapperPID=os.getpid(),wrapperPGID=os.getpgrp());put(WRAPPER_RECEIPT,r,True)
 argv=["/usr/bin/python3",str(CONTROLLER),"--source",SOURCE,"--cohort",COHORT,"--attempt",ATTEMPT,
  "--spec",str(SPEC),"--spec-sha256",SPEC_SHA,"--controller-sha256",CONTROLLER_SHA]
 r["exactControllerArgv"]=argv
 with P(str(PREFIX)+".stdout").open("xb") as out,P(str(PREFIX)+".stderr").open("xb") as err:
  mask=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM})
  try:
   envelope="import json,os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1])));a=json.loads(sys.argv[2]);os.execvpe(a[0],a,os.environ)"
   command=[sys.executable,"-c",envelope,json.dumps(sorted(int(x) for x in mask)),json.dumps(argv)]
   child=subprocess.Popen(command,stdout=out,stderr=err,cwd=WORK/"source",env=dict(os.environ,DEVELOPER_DIR="/Applications/Xcode.app/Contents/Developer",LC_ALL="C"),start_new_session=True)
   r.update(status="CONTROLLER_RUNNING",controllerPID=child.pid,controllerPGID=child.pid)
   lease.update(child_pid=child.pid,child_pgid=child.pid);save()
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
  child.wait(timeout=max(0.1,2310-(time.monotonic()-START)))
  r["controllerImmediateClosure"]=observe()
except BaseException as error:
 r.update(error=repr(error),traceback=traceback.format_exc(),status="WRAPPER_ERROR")
finally:
 signal.alarm(0)
 for sig in [signal.SIGHUP,signal.SIGINT,signal.SIGTERM]:signal.signal(sig,signal.SIG_IGN)
 try:
  stop()
  if child is not None:r["controllerClosure"]=observe()
  v=reconcile() if child is not None else None
  complete=retired is not None and v is not None
  r["allOriginalProcessesClosed"]=complete
  if complete:
   code=child.returncode if not r.get("error") else 125
   r["status"]="CONTROLLER_RESULT_RETAINED_ALL_OWNED_CLOSED"
  else:code=125;r["status"]="CLOSURE_PENDING"
 except BaseException as error:
  complete=False;code=125;r.update(status="CLOSURE_PENDING",closureError=repr(error),closureTraceback=traceback.format_exc())
 r.update(finished=now(),exitCode=code,wrapperKernelMaxRSSBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
 if lease is not None:
  lease.update(state="finished" if complete else "running",closure_state="verified" if complete else "pending",
   closure_pending=not complete,finished=now() if complete else None,exit_code=code)
  if complete:lease.pop("child_pid",None);lease.pop("child_pgid",None)
  save()
 print(json.dumps({"status":r["status"],"exitCode":code,"receipt":str(WRAPPER_RECEIPT),"receiptSHA256":sha(WRAPPER_RECEIPT),
  "lease":str(WRAPPER_LEASE),"leaseSHA256":sha(WRAPPER_LEASE),"result":r.get("nativeResult"),"error":r.get("error"),
  "closureError":r.get("closureError"),"allOriginalProcessesClosed":r.get("allOriginalProcessesClosed",False)}),flush=True)
sys.exit(code)
