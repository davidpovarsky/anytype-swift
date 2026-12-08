import base64,datetime,hashlib,json,os,re,resource,shutil,signal,socket,stat,sys,time,traceback
from pathlib import Path
MIB=1024**2
HANDLED={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
ROOT=Path("/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8")
WORK=Path("/Users/m1/builds/pinkha-next-atomic-storage-candidate-r6-controller-identity-255b921a-f4487ab8")
AGENT="agent-8af61d3d52e94198b2d2a0e250635bbb"
CONVERSATION="conv-255b921ab603498188a57fe1ea49dfdb"
RUN="chat-f4487ab8e6b34c8dabbdda5d676e76ed"
HOST="109bcd84-6a7a-475f-9c53-0cf427912d04"
SOURCE="e1d56f2a1474cb486e1acd475670470fe6b7be5a"
CONTROL_SHA="c360d78d3b958bda9d36c5257fd76d6606b236959380b3c460ecfabbcb2a029f"
started=time.monotonic()
cancelled=None
control=None
r={"schema":"pinkha.atomic-storage-native-bootstrap/1","agent_id":AGENT,
   "conversation_id":CONVERSATION,"run":RUN,"host":socket.gethostname(),
   "pid":os.getpid(),"pgid":os.getpgrp(),"files":{},"status":"PREFLIGHT",
   "source":SOURCE,"nativeTestsByBootstrap":0,"generatorInvocations":0,"compilerCommands":0,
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

def disk_admission(files,spec):
    canonical=files["inputs/canonical-phase-accounting-r2.py"]
    assert hashlib.sha256(canonical).hexdigest()=="77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6"
    ns={};exec(compile(canonical,"exact-canonical-77ffe","exec"),ns)
    proofdir=Path("/Users/m1/builds/pinkha-next-255b921a/heading-move-native/canonical-phase-proof-inputs")
    directory(proofdir)
    for name,expected in ns["PROOF_FILES"].items():
        actual=regular(proofdir/name,MIB)
        assert hashlib.sha256(actual).hexdigest()==expected
        assert actual==files["inputs/canonical-phase-proof-inputs/"+name]
    r["canonicalProofs"]=ns["validate_proofs"](proofdir)
    live=[];closed=[]
    keys=["estimate_incremental_bytes","diskBudgetBytes","incremental_bytes","estimatedIncrementalBytes","estimated_incremental_bytes"]
    for path in sorted(Path("/Users/m1/.local/state/mac-storage/leases").glob("*.json")):
        st=path.lstat();assert stat.S_ISREG(st.st_mode) and not path.is_symlink() and st.st_size<=16*MIB
        raw=path.read_bytes();value=json.loads(raw);assert isinstance(value,dict)
        digest=hashlib.sha256(raw).hexdigest()
        classification=ns["classify_resource_phase"](value,path,digest)
        row={"path":str(path),"sha256":digest,"classification":classification,"record":value}
        if classification["terminal"]:closed.append(row);continue
        values=[value[k] for k in keys if k in value and value[k] is not None]
        assert all(type(x) is int and x>=0 for x in values)
        disk=max(values) if values else None
        device=(value.get("schema")=="cherri-app109-owned-device-reservation/1" and value.get("exclusiveDeviceScope") is True
            and value.get("uuid")=="FA7778D8-CC73-45AA-9385-C31E2073E312"
            and value.get("runtime")=="com.apple.CoreSimulator.SimRuntime.iOS-27-2"
            and value.get("workspace")=="/Users/m1/builds/cherri-complete202-final-20261202-01/source")
        row.update(disk=disk,deviceOnly=device,ownerAndUIObligationsReleased=False)
        live.append(row)
        assert disk is not None or device, "Unknown original live disk allocation"
    total=sum(x["disk"] or 0 for x in live)
    peer_rows=[]
    for peer in spec["peers"]:
        matched=sum(x["disk"] or 0 for x in live if x["record"].get("agent_id")==peer["agent_id"]
                    and x["record"].get("conversation_id")==peer["conversation_id"])
        additional=max(0,peer["diskBytes"]-matched);total+=additional
        peer_rows.append({**peer,"additionalDisk":additional})
    own_matched=sum(x["disk"] or 0 for x in live if x["record"].get("agent_id")==AGENT
                    and x["record"].get("conversation_id")==CONVERSATION)
    own_source=max(0,160*MIB-own_matched)
    required=(5*1024**3//2)+4*1024**3+own_source+total
    free=shutil.disk_usage("/System/Volumes/Data").free
    r["bootstrapDiskAdmission"]={"free":free,"required":required,"live":live,"terminalFinitePhases":closed,
        "peers":peer_rows,"ownSourceAdditional":own_source,"nativeFutureDisk":5*1024**3//2,
        "OSFloor":4*1024**3,"memoryBoundary":"This bounded controls-only copy uses existing source memory; full current RAM/native/owner gate runs inside controller before package/cache mutation."}
    assert free>required, "NO_DISPATCH: actual original package plus source/disk holds do not fit"

for number in HANDLED:signal.signal(number,interrupted)
signal.setitimer(signal.ITIMER_REAL,30)
code=125
try:
    assert socket.gethostname()==HOST and os.getuid()==os.geteuid()==501
    if os.getpgrp()!=os.getpid():os.setsid()
    r["pgid"]=os.getpgrp();assert r["pgid"]==r["pid"]
    for path in (Path("/Users/m1"),Path("/Users/m1/builds")):directory(path)
    policy=regular(Path("/Users/m1/AGENTS.md"),MIB)
    assert hashlib.sha256(policy).hexdigest()=="5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc"
    assert not os.path.lexists(WORK), "No native workspace replay"
    payload=sys.stdin.buffer.read(2*MIB+1)
    assert len(payload)<=2*MIB and hashlib.sha256(payload).hexdigest()==CFG["payloadSHA256"]
    obj=json.loads(payload)
    assert obj["schema"]=="pinkha.atomic-storage-native-control-payload/1"
    assert obj["agent_id"]==AGENT and obj["conversation_id"]==CONVERSATION and obj["run"]==RUN
    assert obj["source"]==SOURCE and obj["attempt"]==CFG["attempt"]
    assert re.fullmatch("candidate-r6-controller-identity-20261208-f4487ab8",obj["attempt"])
    expected=set(CFG["fileIdentities"])
    assert len(expected)==15 and set(obj["files"])==expected
    files={}
    for name,item in obj["files"].items():
        rel=Path(name)
        assert not rel.is_absolute() and ".." not in rel.parts
        assert all(re.fullmatch("[a-zA-Z0-9._-]+",p) for p in rel.parts) and len(rel.parts)<=3
        data=base64.b64decode(item["base64"],validate=True)
        identity={"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
        assert identity==CFG["fileIdentities"][name]
        assert item["bytes"]==identity["bytes"] and item["sha256"]==identity["sha256"]
        files[name]=data
    assert sum(map(len,files.values()))<=MIB
    allocation=json.loads(files["root-allocation.json"])
    assert hashlib.sha256(files["root-allocation.json"]).hexdigest()==CFG["allocationSHA256"]
    assert allocation["schema"]=="pinkha.atomic-storage-root-native-allocation/1"
    assert allocation["authorized"] is True and allocation["attempts"]==1
    assert allocation["root_agent_id"]=="agent-47d24eb4e77347f6a89ad79ed46edd17"
    for key,expected_value in {"agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,"source":SOURCE,
            "host":HOST,"attempt":obj["attempt"],"controllerSHA256":CONTROL_SHA,"specSHA256":CFG["nativeSpecSHA256"],
            "supervisorSHA256":CFG["supervisorSHA256"],"rootAuthorizationReference":CFG["rootAuthorizationReference"],
            "nativeDiskBytes":5*1024**3//2,"nativeMemoryBytes":2*1024**3,"cohort":"candidate","methods":10,
            "rootSourceReviewSHA256":CFG["rootSourceReviewSHA256"]}.items():
        assert allocation[key]==expected_value
    assert allocation["candidateAuthorized"] is True
    assert re.fullmatch("[a-f0-9]{64}",allocation["rootAuthorizationReference"])
    assert re.fullmatch("[a-f0-9]{64}",allocation["rootSourceReviewSHA256"])
    assert hashlib.sha256(files["run_original_anytypecore_baseline.py"]).hexdigest()==CONTROL_SHA
    assert hashlib.sha256(files["native-spec.json"]).hexdigest()==CFG["nativeSpecSHA256"]
    assert hashlib.sha256(files["remote_supervisor.py"]).hexdigest()==CFG["supervisorSHA256"]
    native_spec=json.loads(files["native-spec.json"])
    assert native_spec["attempt"]==obj["attempt"] and native_spec["controllerSHA256"]==CONTROL_SHA
    assert native_spec["source"]==SOURCE and native_spec["methods"]==10
    assert isinstance(native_spec.get("executionBinding"),dict), "UNBOUND native source proposal"
    assert set(files)=={"run_original_anytypecore_baseline.py","native-spec.json","root-allocation.json","remote_supervisor.py"}|{"inputs/"+x["path"] for x in native_spec["inputs"]}
    for row in native_spec["inputs"]:
        assert hashlib.sha256(files["inputs/"+row["path"]]).hexdigest()==row["sha256"]
        assert len(files["inputs/"+row["path"]])==row["bytes"]
    r.update(attempt=obj["attempt"],payloadSHA256=CFG["payloadSHA256"],controllerSHA256=CONTROL_SHA,
        nativeSpecSHA256=CFG["nativeSpecSHA256"],supervisorSHA256=CFG["supervisorSHA256"],
        allocationSHA256=CFG["allocationSHA256"],rootAuthorizationReference=CFG["rootAuthorizationReference"])
    disk_admission(files,native_spec)
    assert int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)<=24*MIB
    directory(ROOT,True)
    target=ROOT/"native-candidate-r6-controller-identity";assert not os.path.lexists(target),"No repeated or ambiguous controls"
    target.mkdir(mode=0o700);control=target;directory(control)
    r.update(control=str(control),status="OWN_CONTROLS_STAGING");record()
    for name,data in files.items():
        path=control/name
        ancestor=control
        for part in Path(name).parent.parts:
            if part!=".":ancestor=ancestor/part;directory(ancestor,True)
        with path.open("xb") as handle:handle.write(data);handle.flush();os.fsync(handle.fileno())
        path.chmod(0o644)
        assert regular(path,MIB)==data
        r["files"][name]={"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
    assert {str(p.relative_to(control)) for p in control.rglob("*") if p.is_file()}==set(files)|{"bootstrap-receipt.json"}
    assert all(not p.is_symlink() for p in control.rglob("*"))
    r.update(status="EXACT_CONTROLS_READY_FOR_NATIVE_ADMISSION",metadataOnly=True,
        sourceWorkspaceCreated=False,kernelSelfMaxRSSBytes=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    assert r["kernelSelfMaxRSSBytes"]<=24*MIB
    record()
    cancel=ROOT/(obj["attempt"]+".cancel.json")
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,HANDLED)
    try:
        if cancelled is not None or os.path.lexists(cancel):
            r.update(status="CANCELLED_BEFORE_NATIVE_CONTROLLER",cancelled=cancelled,exitCode=2);record();code=2
        else:
            assert time.monotonic()-started<30
            r["handoffStarted"]=True;r["status"]="SAME_PID_SUPERVISOR_EXEC_INTENT";record()
            signal.setitimer(signal.ITIMER_REAL,0)
            env=dict(os.environ);env["SYNCHRONIZED_ARRAY_PARENT_SIGNAL_MASK"]=json.dumps(sorted(int(x) for x in previous))
            argv=["/usr/bin/python3",str(control/"remote_supervisor.py"),"--source",SOURCE,
                  "--attempt",obj["attempt"],"--allocation-plan",str(control/"root-allocation.json"),
                  "--allocation-plan-sha256",CFG["allocationSHA256"],"--spec-sha256",CFG["nativeSpecSHA256"],
                  "--expected-supervisor-sha256",CFG["supervisorSHA256"]]
            try:os.execve("/usr/bin/python3",argv,env)
            except BaseException as error:r["handoffExecError"]=repr(error);raise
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
