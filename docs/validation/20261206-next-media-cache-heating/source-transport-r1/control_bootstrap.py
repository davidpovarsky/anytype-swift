import base64,datetime,hashlib,json,os,re,resource,shutil,signal,socket,stat,sys,time,traceback
from pathlib import Path
MIB=1024**2
HANDLED={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
ROOT=Path("/Users/m1/builds/pinkha-next-media-source-controls-255b921a")
WORK=Path("/Users/m1/builds/pinkha-next-media-cache-heating-255b921a")
AGENT="agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION="conv-255b921ab603498188a57fe1ea49dfdb"
RUN="chat-f5a7a372d31b4181a25a185af4a8ccc8"
HOST="b9c3396a-d75c-4700-870e-9cb7387c97ae"
SOURCE="d2d747e40f3bf58d5a28ca019a1c1991831b10a1"
CONTROL_SHA="c8ed5176a29fab51dae47d06d97b7da811010d37603f8de56d7efdd3679c0c63"
SPEC_SHA="040bfb4c7785bac675abbbcd13545415edd59b2f4f4324b3e08f0224a3c097f2"
started=time.monotonic()
cancelled=None
control=None
r={"schema":"pinkha.original-media-source-bootstrap/1","agent_id":AGENT,
   "conversation_id":CONVERSATION,"run":RUN,"host":socket.gethostname(),
   "pid":os.getpid(),"pgid":os.getpgrp(),"files":{},"status":"PREFLIGHT",
   "sourceSHA":SOURCE,"nativeTests":0,"generatorInvocations":0,"compilerCommands":0,
   "deviceActions":0,"childrenSpawned":0,"handoffStarted":False,"allOwnedChildrenClosed":True}
def interrupted(number,frame):
 global cancelled
 cancelled=int(number)
 if number==signal.SIGALRM:raise TimeoutError("Finite source-control payload deadline")
def record():
 if control is not None:
  dest=control/"bootstrap-receipt.json"
  temp=control/("bootstrap-receipt.json.next-"+str(os.getpid()))
  with temp.open("x") as f:
   json.dump(r,f,sort_keys=True,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
  os.replace(temp,dest)
def directory(path,create=False):
 if create and not os.path.lexists(path):
  try:path.mkdir(mode=0o700)
  except FileExistsError:pass
 st=path.lstat()
 assert stat.S_ISDIR(st.st_mode) and not path.is_symlink() and path.resolve()==path and st.st_uid==501
def regular(path,maximum):
 st=path.lstat()
 assert stat.S_ISREG(st.st_mode) and not path.is_symlink() and path.resolve()==path and st.st_uid==501 and st.st_size<=maximum
 data=path.read_bytes();after=path.lstat()
 assert (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
 return data
for number in HANDLED:signal.signal(number,interrupted)
signal.setitimer(signal.ITIMER_REAL,30)
code=125
try:
 assert socket.gethostname()==HOST and os.getuid()==os.geteuid()==501
 if os.getpgrp()!=os.getpid():os.setsid()
 r["pgid"]=os.getpgrp()
 assert r["pgid"]==r["pid"]
 for path in (Path("/Users/m1"),Path("/Users/m1/builds")):directory(path)
 policy=regular(Path("/Users/m1/AGENTS.md"),MIB)
 assert hashlib.sha256(policy).hexdigest()=="0638a5b2a5d5d52aa3c8f7ebe53e87af1fc16eea2e02d9c485c032f36814ef7b"
 assert not os.path.lexists(WORK),"Source workspace already exists; no replay"
 payload=sys.stdin.buffer.read(2*MIB+1)
 assert len(payload)<=2*MIB and hashlib.sha256(payload).hexdigest()==CFG["payloadSHA256"]
 obj=json.loads(payload)
 assert obj["schema"]=="pinkha.original-media-source-control-payload/1"
 assert obj["agent_id"]==AGENT and obj["conversation_id"]==CONVERSATION and obj["run"]==RUN
 assert obj["sourceSHA"]==SOURCE and obj["attempt"]==CFG["attempt"]
 assert re.fullmatch("[a-z0-9][a-z0-9-]{1,55}",obj["attempt"])
 assert obj["controllerSHA256"]==CONTROL_SHA and obj["sourceSpecSHA256"]==SPEC_SHA
 assert obj["supervisorSHA256"]==CFG["supervisorSHA256"]
 expected=set(CFG["fileIdentities"])
 assert len(expected)==14 and set(obj["files"])==expected
 files={}
 for name,item in obj["files"].items():
  rel=Path(name)
  assert not rel.is_absolute() and ".." not in rel.parts and all(re.fullmatch("[a-zA-Z0-9._-]+",p) for p in rel.parts)
  assert len(rel.parts)<=2 and (len(rel.parts)==1 or rel.parts[0]=="review-inputs")
  data=base64.b64decode(item["base64"],validate=True)
  identity={"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
  assert identity==CFG["fileIdentities"][name]
  assert item["bytes"]==identity["bytes"] and item["sha256"]==identity["sha256"]
  files[name]=data
 assert sum(map(len,files.values()))<=MIB
 allocation=json.loads(files["source-stage-allocation.json"])
 assert hashlib.sha256(files["source-stage-allocation.json"]).hexdigest()==CFG["allocationSHA256"]
 assert allocation["schema"]=="pinkha.original-media-source-stage-allocation/1"
 assert allocation["status"]=="EXPLICIT_ROOT_SOURCE_STAGE_ALLOCATION"
 assert allocation["root_agent_id"]=="agent-47d24eb4e77347f6a89ad79ed46edd17"
 assert allocation["agent_id"]==AGENT and allocation["conversation_id"]==CONVERSATION and allocation["run"]==RUN
 assert allocation["sourceSHA"]==SOURCE and allocation["host"]==HOST and allocation["attempt"]==obj["attempt"]
 assert allocation["sourceStageControllerSHA256"]==CONTROL_SHA and allocation["sourceStageSpecSHA256"]==SPEC_SHA
 assert allocation["sourceStageSupervisorSHA256"]==CFG["supervisorSHA256"]
 assert allocation["rootAuthorizationReference"]==CFG["rootAuthorizationReference"]
 assert allocation["nativeTests"]==0 and allocation["noGeneratorCompilerOrDevice"] is True
 assert allocation["ownDiskBytes"]==64*MIB and allocation["ownMemoryBytes"]==256*MIB
 assert hashlib.sha256(files["freeze_original_media_source.py"]).hexdigest()==CONTROL_SHA
 assert hashlib.sha256(files["source-stage-spec.json"]).hexdigest()==SPEC_SHA
 assert hashlib.sha256(files["source_supervisor.py"]).hexdigest()==CFG["supervisorSHA256"]
 r.update(attempt=obj["attempt"],payloadSHA256=CFG["payloadSHA256"],controllerSHA256=CONTROL_SHA,
          sourceSpecSHA256=SPEC_SHA,supervisorSHA256=CFG["supervisorSHA256"],
          allocationSHA256=CFG["allocationSHA256"],rootAuthorizationReference=CFG["rootAuthorizationReference"])
 # This creates only the bounded controls payload. The unchanged source controller
 # applies full current canonical owner/RAM/disk guards before creating WORK or Git.
 r["controlPayloadRegularBytes"]=sum(map(len,files.values()))
 r["actualFreeDiskBeforeControls"]=shutil.disk_usage("/System/Volumes/Data").free
 assert r["actualFreeDiskBeforeControls"]>(10+4)*1024**3+320*MIB
 assert int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)<=24*MIB
 directory(ROOT,True)
 target=ROOT/obj["attempt"]
 assert not os.path.lexists(target),"Never repeat or replace a source-control attempt"
 target.mkdir(mode=0o700);control=target;directory(control)
 r["control"]=str(control);r["status"]="OWN_CONTROLS_STAGING"
 record()
 for name,data in files.items():
  path=control/name
  if path.parent!=control:directory(path.parent,True)
  with path.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.chmod(path,0o600)
  observed=regular(path,MIB)
  assert observed==data
  r["files"][name]={"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
 actual={str(p.relative_to(control)) for p in control.rglob("*") if p.is_file()}
 assert actual==expected|{"bootstrap-receipt.json"}
 assert all(not p.is_symlink() for p in control.rglob("*"))
 r.update(status="OWN_CONTROLS_EXACT_READY_FOR_SOURCE_GUARD",metadataOnly=True,
          sourceWorkspaceCreated=False,kernelSelfMaxRSSBytes=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
 assert r["kernelSelfMaxRSSBytes"]<=24*MIB
 record()
 cancel=ROOT/(obj["attempt"]+".cancel.json")
 previous=signal.pthread_sigmask(signal.SIG_BLOCK,HANDLED)
 try:
  if cancelled is not None or os.path.lexists(cancel):
   r.update(status="CANCELLED_BEFORE_SOURCE_CONTROLLER",cancelled=cancelled,exitCode=2)
   record();code=2
  else:
   assert time.monotonic()-started<30
   r["handoffStarted"]=True;r["status"]="SAME_PID_SUPERVISOR_EXEC_INTENT";record()
   signal.setitimer(signal.ITIMER_REAL,0)
   env=dict(os.environ)
   env["MEDIA_SOURCE_PARENT_SIGNAL_MASK"]=json.dumps(sorted(int(x) for x in previous))
   argv=["/usr/bin/python3",str(control/"source_supervisor.py"),"--source",SOURCE,
         "--attempt",obj["attempt"],"--allocation-plan",str(control/"source-stage-allocation.json"),
         "--allocation-plan-sha256",CFG["allocationSHA256"],
         "--expected-supervisor-sha256",CFG["supervisorSHA256"]]
   try:os.execve("/usr/bin/python3",argv,env)
   except BaseException as error:
    r["handoffExecError"]=repr(error)
    raise
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,previous)
except BaseException as error:
 code=2
 r.update(status="CONTROL_STAGING_FAILED_RETAINED",error={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()},exitCode=code)
 record()
finally:
 signal.setitimer(signal.ITIMER_REAL,0)
r.update(exitCode=code,finished=datetime.datetime.now(datetime.timezone.utc).isoformat(),
         kernelSelfMaxRSSBytes=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
record()
print(json.dumps({"bootstrap":r},sort_keys=True),flush=True)
sys.exit(code)
