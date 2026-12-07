import hashlib,json,os,socket,stat
from pathlib import Path
assert socket.gethostname()==CFG["host"] and os.getuid()==os.geteuid()==501
work=Path(CFG["workspace"]);phase=work/"evidence"/CFG["attempt"]
state=Path("/Users/m1/.local/state/mac-storage/leases")
prefix="pinkha-next-media-cache-heating-hosted-255b921a-"+CFG["attempt"]
r={"schema":"pinkha.original-media-hosted-remote-closure-snapshot/1","signalsSent":False,"files":{},"processes":[]}
def take(label,path,maximum=32*1024**2):
 path=Path(path);s=path.lstat()
 assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not path.is_symlink()
 assert path.resolve()==path and s.st_size<=maximum
 raw=path.read_bytes();v=json.loads(raw);a=path.lstat()
 assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)
 r["files"][label]={"path":str(path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
 return v
def identity(v):
 assert v["agent_id"]==CFG["agent"] and v["conversation_id"]==CFG["conversation"] and v["run"]==CFG["run"]
def absent(pid,group=False):
 assert isinstance(pid,int) and not isinstance(pid,bool) and pid>1
 try:(os.killpg if group else os.kill)(pid,0);return False
 except ProcessLookupError:return True
 except PermissionError:return False
def probe(label,pid,pgid):
 assert pgid==pid
 row={"label":label,"pid":pid,"pgid":pgid,"pidAbsent":absent(pid),"groupAbsent":absent(pgid,True),"signalsSent":False}
 r["processes"].append(row);return row["pidAbsent"] and row["groupAbsent"]
sup=take("supervisorReceipt",work/"evidence"/(CFG["attempt"]+"-supervisor.json"));identity(sup)
assert sup["schema"]=="pinkha.original-media-hosted-supervisor/1"
assert sup["source_sha"]==CFG["source"] and sup["attempt"]==CFG["attempt"] and sup["phase"]==CFG["phase"] and sup["cohort"]=="baseline"
assert sup["controller_sha256"]==CFG["controllerSHA256"] and sup["supervisor_sha256"]==CFG["supervisorSHA256"]
assert sup["native_plan_sha256"]==CFG["nativePlanSHA256"] and sup["allocation_plan_sha256"]==CFG["allocationSHA256"]
sl=take("supervisorLease",state/(prefix+"-supervisor.json"));identity(sl)
assert sl["schema"]=="pinkha.original-media-hosted-supervisor-lease/1" and sl["workspace"]==str(work/"evidence")
assert sl["source_head"]==CFG["source"] and sl["attempt"]==CFG["attempt"]
assert sl["controller_sha256"]==CFG["controllerSHA256"] and sl["supervisor_sha256"]==CFG["supervisorSHA256"]
assert sl["allocation_plan_sha256"]==CFG["allocationSHA256"]
assert sl["pid"]==sup["wrapperPID"] and sl["pgid"]==sup["wrapperPGID"]
assert sl["exit_code"]==sup["exitCode"]
closed=probe("supervisor",sup["wrapperPID"],sup["wrapperPGID"])
closed=closed and sup["allOriginalProcessesClosed"] is True and sl["state"]=="finished"
closed=closed and sl["closure_state"]=="verified" and sl["closure_pending"] is False
if sl["state"]=="finished":
 assert not sl.get("child_pid") and not sl.get("child_pgid")
if sup.get("noControllerDispatched") is True:
 assert not os.path.lexists(phase) and not os.path.lexists(state/(prefix+".json"))
 assert sup.get("launchIdentityUnknown") is False and sup.get("controllerPID") is None
 r["nativeResult"]={"tests_run":0,"native_dispatched":False}
else:
 native=take("nativeReceipt",phase/"receipt.json");identity(native)
 assert native["schema"]=="pinkha.original-media-cache-heating-hosted-native/1"
 assert native["source_sha"]==CFG["source"] and native["attempt"]==CFG["attempt"]
 assert native["phase"]==CFG["phase"] and native["cohort"]=="baseline"
 assert native["controller_sha256"]==CFG["controllerSHA256"]
 assert native["allocation_plan"]["sha256"]==CFG["allocationSHA256"]
 assert native["controller_pid"]==sup["controllerPID"] and native["controller_pgid"]==sup["controllerPGID"]
 assert native["controller_exit_code"]==sup["controllerClosure"]["exit"]
 assert sup["nativeReceipt"]==r["files"]["nativeReceipt"]
 closed=probe("controller",native["controller_pid"],native["controller_pgid"]) and closed
 closed=closed and native["all_owned_processes_and_device_closed"] is True
 assert isinstance(native["owned_process_closure"],list)
 for i,row in enumerate(native["owned_process_closure"]):
  assert row["parentReaped"] is True and row["signalAuthorityRetired"] is True
  assert row["pidAbsent"] is True and row["groupAbsent"] is True
  closed=probe("native-child-"+str(i),row["pid"],row["pgid"]) and closed
 nested=native["generator_read_closure_final"]
 assert nested["allClosed"] is True
 nested=nested.get("historicalClosure",nested)
 for i,row in enumerate(nested.get("currentReadChildren",[])):
  assert row["native"]["parentReaped"] is True and row["native"]["signalAuthorityRetired"] is True
  closed=probe("generator-read-"+str(i),row["pid"],row["pgid"]) and closed
 il=state/(prefix+".json")
 if os.path.lexists(il):
  lv=take("nativeLease",il);identity(lv)
  assert lv["workspace"]==str(work) and lv["source_head"]==CFG["source"]
  assert lv["pid"]==native["controller_pid"] and lv["pgid"]==native["controller_pgid"]
  assert lv["exit_code"]==native["controller_exit_code"]
  assert native["lease_path"]==str(il) and native["lease_finished"] is True
  assert sup["nativeLease"]["sha256"]==r["files"]["nativeLease"]["sha256"]
  closed=closed and lv["state"]=="finished" and lv["closure_state"]=="verified" and not lv.get("closure_pending",False)
  if lv["state"]=="finished":assert not lv.get("child_pid")
 else:
  assert native["own_native_lease_never_created"] is True and not native.get("lease_path")
  assert native["tests_run"]==0 and not native.get("native_dispatched_at")
  assert sup["nativeLease"]["absent"] is True
 if native.get("device_handoff"):
  assert native["owned_simulator_returned_shutdown"] is True
 r["nativeResult"]={k:native.get(k) for k in ["status","native_exit_code","actual_case_counts","tests_run",
   "actual_xctest_nodes_observed","source_sdk_stable","native_binary_custody_complete",
   "runtime_result_qualified","cache_reuse_safe","controller_exit_code","error","postflight_custody_error"]}
for label,path,expected in [("controllerSource",CFG["controllerPath"],CFG["controllerSHA256"]),
                            ("supervisorSource",CFG["supervisorPath"],CFG["supervisorSHA256"]),
                            ("nativePlan",CFG["nativePlanPath"],CFG["nativePlanSHA256"]),
                            ("allocation",CFG["allocationPath"],CFG["allocationSHA256"])]:
 path=Path(path);s=path.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not path.is_symlink() and path.resolve()==path
 assert s.st_size<1024**2
 raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest();assert digest==expected
 r["files"][label]={"path":str(path),"bytes":len(raw),"sha256":digest}
r.update(allOriginalProcessesClosed=bool(closed),supervisorExit=sup["exitCode"],status="ACTUAL_REMOTE_CLOSURE_VERIFIED" if closed else "CLOSURE_PENDING")
print(json.dumps(r,sort_keys=True))
