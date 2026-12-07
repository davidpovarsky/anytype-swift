import hashlib,json,os,socket,stat
from pathlib import Path
assert socket.gethostname()==CFG["host"] and os.getuid()==os.geteuid()==501
work=Path(CFG["workspace"]);control=Path(CFG["control"]);phase=control/"evidence"
assert control==Path("/Users/m1/builds/pinkha-next-media-source-controls-255b921a")/CFG["attempt"]
state=Path("/Users/m1/.local/state/mac-storage/leases")
prefix="pinkha-next-media-source-255b921a-"+CFG["attempt"]
r={"schema":"pinkha.original-media-source-remote-closure-snapshot/1","signalsSent":False,"files":{},"processes":[]}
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
supervisor_path=control/"source-supervisor.json"
if not os.path.lexists(supervisor_path):
 if os.path.lexists(control/"bootstrap-receipt.json"):
  boot=take("bootstrapReceipt",control/"bootstrap-receipt.json",2*1024**2)
 else:
  boot=CFG["actualBootstrapOutput"]
 identity(boot)
 assert boot["schema"]=="pinkha.original-media-source-bootstrap/1"
 assert boot["host"]==CFG["host"] and boot["sourceSHA"]==CFG["source"] and boot["attempt"]==CFG["attempt"]
 assert boot["controllerSHA256"]==CFG["controllerSHA256"] and boot["sourceSpecSHA256"]==CFG["sourceSpecSHA256"]
 assert boot["supervisorSHA256"]==CFG["supervisorSHA256"] and boot["allocationSHA256"]==CFG["allocationSHA256"]
 assert boot["payloadSHA256"]==CFG["payloadSHA256"] and boot["rootAuthorizationReference"]==CFG["rootAuthorizationReference"]
 assert boot["childrenSpawned"]==0 and boot["allOwnedChildrenClosed"] is True and boot["exitCode"]==2
 assert not boot["handoffStarted"] or boot.get("handoffExecError")
 assert not os.path.lexists(phase) and not os.path.lexists(work)
 assert not os.path.lexists(state/(prefix+".json")) and not os.path.lexists(state/(prefix+"-supervisor.json"))
 closed=probe("bootstrap",boot["pid"],boot["pgid"])
 r.update(allOriginalProcessesClosed=closed,supervisorExit=2,sourceQualified=False,
          sourceResult={"status":boot["status"],"exit":2,"nativeTests":0,"sourceStable":False},
          status="ACTUAL_CONTROL_ONLY_FAILURE_CLOSED" if closed else "CLOSURE_PENDING",
          sourceControllerDispatched=False)
else:
 sup=take("supervisorReceipt",supervisor_path);identity(sup)
 assert sup["schema"]=="pinkha.original-media-source-supervisor/1"
 assert sup["source_sha"]==CFG["source"] and sup["attempt"]==CFG["attempt"] and sup["phase"]=="source"
 assert sup["controller_sha256"]==CFG["controllerSHA256"] and sup["supervisor_sha256"]==CFG["supervisorSHA256"]
 assert sup["source_spec_sha256"]==CFG["sourceSpecSHA256"] and sup["allocation_plan_sha256"]==CFG["allocationSHA256"]
 sl=take("supervisorLease",state/(prefix+"-supervisor.json"));identity(sl)
 assert sl["schema"]=="pinkha.original-media-source-supervisor-lease/1" and sl["workspace"]==str(control)
 assert sl["source_head"]==CFG["source"] and sl["attempt"]==CFG["attempt"]
 assert sl["controller_sha256"]==CFG["controllerSHA256"] and sl["supervisor_sha256"]==CFG["supervisorSHA256"]
 assert sl["source_spec_sha256"]==CFG["sourceSpecSHA256"] and sl["allocation_plan_sha256"]==CFG["allocationSHA256"]
 assert sl["pid"]==sup["wrapperPID"] and sl["pgid"]==sup["wrapperPGID"]
 assert sl["exit_code"]==sup["exitCode"]
 closed=probe("supervisor",sup["wrapperPID"],sup["wrapperPGID"])
 closed=closed and sup["allOriginalProcessesClosed"] is True and sl["state"]=="finished"
 closed=closed and sl["closure_state"]=="verified" and sl["closure_pending"] is False
 if sl["state"]=="finished":
  assert not sl.get("child_pid") and not sl.get("child_pgid")
 qualified=False
 if sup.get("noControllerDispatched") is True:
  assert not os.path.lexists(phase) and not os.path.lexists(state/(prefix+".json"))
  assert sup.get("launchIdentityUnknown") is False and sup.get("controllerPID") is None
  r["sourceResult"]={"exit":sup["exitCode"],"nativeTests":0,"sourceControllerDispatched":False}
 else:
  source=take("sourceReceipt",phase/"receipt.json");identity(source)
  assert source["schema"]=="pinkha.original-media-source-stage-controller/1"
  assert source["sourceSHA"]==CFG["source"] and source["attempt"]==CFG["attempt"]
  assert source["sourceStageControllerSHA256"]==CFG["controllerSHA256"]
  assert source["sourceStageSpecSHA256"]==CFG["sourceSpecSHA256"] and source["allocationSHA256"]==CFG["allocationSHA256"]
  assert source["workspace"]==str(work) and source["control"]==str(control)
  assert source["controller_pid"]==sup["controllerPID"] and source["controller_pgid"]==sup["controllerPGID"]
  assert source["exit"]==sup["controllerClosure"]["exit"]
  assert sup["sourceReceipt"]==r["files"]["sourceReceipt"]
  assert all(source[k]==0 for k in ["nativeTests","compilerCommands","generatorInvocations","deviceActions"])
  closed=probe("controller",source["controller_pid"],source["controller_pgid"]) and closed
  closed=closed and source["innerChildrenClosed"] is True and not source.get("lockReleaseErrors") and not source.get("closureErrors")
  assert source["allActualChildrenClosed"] is False and isinstance(source["commands"],list)
  for i,row in enumerate(source["commands"]):
   assert not row.get("launchIdentityUnknown")
   if not row.get("launchStarted"):continue
   assert row["parentReaped"] is True and row["signalAuthorityRetired"] is True
   assert row["closureVerified"] is True and not row.get("outputCloseErrors")
   closed=probe("source-child-"+str(i),row["pid"],row["pgid"]) and closed
  il=state/(prefix+".json")
  if os.path.lexists(il):
   lv=take("sourceLease",il);identity(lv)
   assert lv["schema"]=="pinkha.original-media-source-stage-lease/1"
   assert lv["workspace"]==str(work) and lv["source_head"]==CFG["source"]
   assert lv["sourceStageControllerSHA256"]==CFG["controllerSHA256"]
   assert lv["pid"]==source["controller_pid"] and lv["pgid"]==source["controller_pgid"]
   assert lv["exit"]==source["exit"] and source["lease_path"]==str(il)
   assert sup["sourceLease"]["sha256"]==r["files"]["sourceLease"]["sha256"]
   closed=closed and lv["state"]=="finished" and lv["children_closed"] is True and lv["closure_pending"] is False
   closed=closed and lv.get("closure_state") not in ["pending","unverified"]
   if lv["state"]=="finished":assert not lv.get("child_pid")
  else:
   assert not source.get("lease_path") and source["exit"]!=0 and source["sourceStable"] is False
   assert sup["sourceLease"]["absent"] is True
  r["sourceResult"]={k:source.get(k) for k in ["status","exit","sourceStable","originalSDKStable",
      "originalProducerStateStable","sourceFileCount","sourceRegularBytes","fixtureMethods","error"]}
  if source["exit"]==0:
   assert source["status"]=="SOURCE_FROZEN_NO_NATIVE_INNER_CHILDREN_CLOSED"
   assert source["sourceFileCount"]==61 and source["sourceRegularBytes"]==715826
   assert len(source["fixtureMethods"])==len(set(source["fixtureMethods"]))==14
   assert all(source[k] is True for k in ["sourceStable","originalSDKStable","originalProducerStateStable"])
   owner=take("sourceOwner",work/"source-owner.json",1024**2);identity(owner)
   assert owner["schema"]=="pinkha.original-media-source-owner/1" and owner["workspace"]==str(work)
   assert owner["sourceSHA"]==CFG["source"] and owner["sourceStageControllerSHA256"]==CFG["controllerSHA256"]
   assert owner["inputManifestSHA256"]=="1d9ca5a54c3776e3a112e763c52f6eb4998b2ce46a5d778baa45e856f061dc41"
   assert owner["lease"]==str(il) and owner["frozen"] is True and owner["nativeAcceptance"] is False
   assert owner["sourceStageReceipt"]==str(phase/"receipt.json")
   for name in ["source-full-before.json","source-full-after.json","sdk-full-before.json",
                "sdk-full-after.json","protected-producer-before.json","protected-producer-after.json",
                "original-host-graph-read.json"]:
    path=phase/name;before=path.lstat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink() and path.resolve()==path and before.st_uid==501
    assert before.st_size<=32*1024**2
    h=hashlib.sha256()
    with path.open("rb") as f:
     for chunk in iter(lambda:f.read(1024**2),b""):h.update(chunk)
    after=path.lstat()
    assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    r["files"][name]={"path":str(path),"bytes":before.st_size,"sha256":h.hexdigest()}
   for label in ["source","sdk"]:
    for side in ["before","after"]:
     row=source[label+"_"+side]
     got=r["files"][label+"-full-"+side+".json"]
     assert row["path"]==got["path"] and row["sha256"]==got["sha256"]
    assert r["files"][label+"-full-before.json"]["sha256"]==r["files"][label+"-full-after.json"]["sha256"]
   assert r["files"]["protected-producer-before.json"]["sha256"]==r["files"]["protected-producer-after.json"]["sha256"]
   r["sourceInventoryCounts"]={"files":61,"regularBytes":715826}
   r["sdkInventoryCounts"]=source["sdk_after"]["counts"]
   assert r["sdkInventoryCounts"]["trees"]==106
   qualified=True
 for label,path,expected in [("controllerSource",CFG["controllerPath"],CFG["controllerSHA256"]),
                             ("supervisorSource",CFG["supervisorPath"],CFG["supervisorSHA256"]),
                             ("sourceSpec",CFG["sourceSpecPath"],CFG["sourceSpecSHA256"]),
                             ("allocation",CFG["allocationPath"],CFG["allocationSHA256"])]:
  path=Path(path);s=path.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not path.is_symlink() and path.resolve()==path
  assert s.st_size<1024**2
  raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest();assert digest==expected
  r["files"][label]={"path":str(path),"bytes":len(raw),"sha256":digest}
 r.update(allOriginalProcessesClosed=bool(closed),supervisorExit=sup["exitCode"],sourceQualified=qualified and bool(closed),
          status="ACTUAL_REMOTE_CLOSURE_VERIFIED" if closed else "CLOSURE_PENDING",sourceControllerDispatched=not sup.get("noControllerDispatched",False))
print(json.dumps(r,sort_keys=True))
