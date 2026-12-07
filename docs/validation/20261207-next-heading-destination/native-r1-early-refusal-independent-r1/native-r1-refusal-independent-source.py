import pathlib,json,hashlib,os,ctypes,fcntl,datetime,shutil,stat
def load(p):return json.loads(p.read_text())
def binding(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
ROOT=pathlib.Path("/Users/m1/builds/pinkha-next-255b921a")
N=ROOT/"heading-destination-native"
PHASE=N/"mac1-heading-destination-r1-warm"
assert os.uname().nodename=="109bcd84-6a7a-475f-9c53-0cf427912d04"
EXPECTED_DISPATCH=json.loads("{\"at\":\"2026-12-07T16:28:57.408161+00:00\",\"pid\":99410,\"pgid\":99410,\"runner\":\"/Users/m1/builds/pinkha-next-255b921a/heading-destination-native/run-heading-destination10-mac1-r1.py\",\"runnerSHA256\":\"18c5070557cee00f77bd30db65bd3e8cda1f487c756095fa666bcf76110a9e52\",\"specSHA256\":\"5bf7963771392dff321b958805c02475d33beb483ed567e386838040bbd9cacb\",\"source\":\"d4712b7042d0928f902e1b06a5cf114c685291bd\",\"rootReviewSHA256\":\"55a01f023c26cab26867e55d402591919a408f6ac1ded59668ecfde53acf54d9\",\"nativeAdmission\":\"PENDING_RUNNER_FRESH_GUARDS\"}")
CONTROLS=json.loads("{\"canonical-phase-accounting-r2.py\":{\"bytes\":6408,\"mode\":420,\"path\":\"/Users/m1/builds/pinkha-next-255b921a/heading-destination-native/canonical-phase-accounting-r2.py\",\"sha256\":\"77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6\"},\"canonical-phase-proof-inputs/legacy-native03-current-closure.json\":{\"bytes\":7494,\"mode\":420,\"path\":\"/Users/m1/builds/pinkha-next-255b921a/heading-destination-native/canonical-phase-proof-inputs/legacy-native03-current-closure.json\",\"sha256\":\"736b12c745016f95dfab3ec91c0d23b5861fd6a53a745a2a668fbf5db3e7ed02\"},\"canonical-phase-proof-inputs/legacy-primary.json\":{\"bytes\":29808,\"mode\":420,\"path\":\"/Users/m1/builds/pinkha-next-255b921a/heading-destination-native/canonical-phase-proof-inputs/legacy-primary.json\",\"sha256\":\"e7bf5b30044e114eae4efb441f86daa0adecd12a3ee721030c661b9f405e4448\"},\"canonical-phase-proof-inputs/root-cold-r4-receipt.json\":{\"bytes\":11508,\"mode\":420,\"path\":\"/Users/m1/builds/pinkha-next-255b921a/heading-destination-native/canonical-phase-proof-inputs/root-cold-r4-receipt.json\",\"sha256\":\"5e74175d5a92828b1b988b3cc2b7d06807564d0d457ab43d10fc930c434a6415\"},\"native-spec-r1.json\":{\"bytes\":69748,\"mode\":420,\"path\":\"/Users/m1/builds/pinkha-next-255b921a/heading-destination-native/native-spec-r1.json\",\"sha256\":\"5bf7963771392dff321b958805c02475d33beb483ed567e386838040bbd9cacb\"},\"run-heading-destination10-mac1-r1.py\":{\"bytes\":102465,\"mode\":420,\"path\":\"/Users/m1/builds/pinkha-next-255b921a/heading-destination-native/run-heading-destination10-mac1-r1.py\",\"sha256\":\"18c5070557cee00f77bd30db65bd3e8cda1f487c756095fa666bcf76110a9e52\"}}")
CONTROL_STAGE={"path":str(ROOT/"heading-destination-preclaim/final-controller-stage-r1.json"),"bytes":1326491,"sha256":"0f38569ebe1d5d77329f0369105fb1cf5cfe8fbed8d1292abddcc47aa45a8a2b"}
controls=[]
for name,row in CONTROLS.items():
 p=pathlib.Path(row["path"]);st=p.lstat()
 assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and stat.S_IMODE(st.st_mode)==row["mode"],name
 assert binding(p)=={k:row[k] for k in ("path","bytes","sha256")},name
 controls.append({"name":name,**row})
assert binding(pathlib.Path(CONTROL_STAGE["path"]))==CONTROL_STAGE
dispatchPath=N/"controller-r1-dispatch.json"
dispatchBefore=binding(dispatchPath)
assert load(dispatchPath)==EXPECTED_DISPATCH
expectedSerialized=json.dumps(EXPECTED_DISPATCH,indent=2,sort_keys=True).encode()
assert dispatchPath.read_bytes()==expectedSerialized
runner=N/"run-heading-destination10-mac1-r1.py"
prefix=runner.read_text().splitlines()
assert prefix[11]=='evidence.mkdir(parents=True,exist_ok=False)'
assert prefix[15]=='assert cache.is_dir(), "the measured original owned warm scratch must exist"'
assert prefix[17]=='lease=(root.parent/".research-native.lock").open("a+")'
assert prefix[32]=='sys.excepthook=exception_hook'
stage=load(pathlib.Path(CONTROL_STAGE["path"]))
assert stage["sourcePrepared"] is True and stage["source"]=="d4712b7042d0928f902e1b06a5cf114c685291bd"
assert stage["stagedFileCount"]==6 and stage["stagedNodeCount"]==8
assert stage["stagedControls"]==CONTROLS
phaseStateBefore=PHASE.lstat()
assert stat.S_ISDIR(phaseStateBefore.st_mode) and not PHASE.is_symlink()
phaseMembersBefore=sorted(x.name for x in PHASE.iterdir())
assert phaseMembersBefore==[],phaseMembersBefore
absentOutputs=[]
for name in ["receipt.json","progress.jsonl","controller-error.json","managed-lease-closure.json","swift-test.log","cache-reuse.json","binary-manifest.json","source-before.json"]:
 p=PHASE/name
 try:st=p.lstat()
 except FileNotFoundError:st=None
 assert st is None,str(p)
 absentOutputs.append(str(p))
cacheMetadata=[]
for p in [pathlib.Path("/Users/m1/caches"),pathlib.Path("/Users/m1/caches/DerivedData"),pathlib.Path("/Users/m1/caches/DerivedData/pinkha-next-255b921a-source-drop-review"),pathlib.Path("/Users/m1/caches/pinkha-next-255b921a-outline-filter")]:
 row={"path":str(p),"observation":"lstat_only_no_recursion_no_mutation"}
 try:st=p.lstat()
 except FileNotFoundError:row["state"]="ABSENT"
 else:
  row.update(state="PRESENT",mode=stat.S_IMODE(st.st_mode),uid=st.st_uid,gid=st.st_gid,device=st.st_dev,inode=st.st_ino,nlink=st.st_nlink,size=st.st_size,mtime_ns=st.st_mtime_ns,ctime_ns=st.st_ctime_ns,type="symlink" if stat.S_ISLNK(st.st_mode) else "directory" if stat.S_ISDIR(st.st_mode) else "regular" if stat.S_ISREG(st.st_mode) else "other")
  if stat.S_ISLNK(st.st_mode):row["literalSymlink"]=os.readlink(p)
 cacheMetadata.append(row)
lib=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True)
lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int];lib.proc_listpids.restype=ctypes.c_int
pid=EXPECTED_DISPATCH["pid"];pgid=EXPECTED_DISPATCH["pgid"]
assert pid==pgid==99410
observation={"label":"actual-dispatch-exec-controller","numericPID":pid,"declaredPGID":pgid,"notSignalAuthority":True}
for label,fn in (("pidState",lambda:os.kill(pid,0)),("groupState",lambda:os.killpg(pgid,0))):
 try:fn();observation[label]="PRESENT_NUMERIC_OBSERVATION_ONLY"
 except ProcessLookupError:observation[label]="ESRCH"
 except PermissionError:observation[label]="EPERM"
buf=(ctypes.c_int*1000000)();ctypes.set_errno(0);n=lib.proc_listpids(2,pgid,buf,ctypes.sizeof(buf))
assert 0<=n<ctypes.sizeof(buf) and n%ctypes.sizeof(ctypes.c_int)==0
observation["returnedBytes"]=n;observation["groupMembers"]=[x for x in list(buf)[:n//ctypes.sizeof(ctypes.c_int)] if x>0]
observation["errno"]=ctypes.get_errno()
allAbsent=observation["pidState"]==observation["groupState"]=="ESRCH" and not observation["groupMembers"]
assert allAbsent,observation
locks=[]
for p in [ROOT/".research-native.lock",ROOT/".heading-destination-source-stage.lock"]:
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink()
 with p.open("rb") as f:
  fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
  locks.append({"path":str(p),"free":True,"openedReadOnly":True})
  fcntl.flock(f.fileno(),fcntl.LOCK_UN)
pins=[]
for key in ["parent","workspace"]:
 expected=stage["pinsAfter"][key];p=pathlib.Path(expected["path"]);st=p.lstat()
 assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and stat.S_IMODE(st.st_mode)==expected["mode"]
 assert binding(p)=={k:expected[k] for k in ("path","bytes","sha256")}
 pins.append({"label":key,**expected})
assert binding(dispatchPath)==dispatchBefore
phaseStateAfter=PHASE.lstat()
assert (phaseStateBefore.st_dev,phaseStateBefore.st_ino,phaseStateBefore.st_mode,phaseStateBefore.st_mtime_ns)==(phaseStateAfter.st_dev,phaseStateAfter.st_ino,phaseStateAfter.st_mode,phaseStateAfter.st_mtime_ns)
assert sorted(x.name for x in PHASE.iterdir())==phaseMembersBefore==[]
out={"schema":"pinkha-heading-destination-native-early-refusal-independent/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"host":os.uname().nodename,"source":stage["source"],"actualFailure":"Required original warm scratch cache.is_dir() assertion at frozen runner line16","failureTracebackSHA256":"8dfa76f221033f1fc7f76554e0e99dddc665256f54284c06dd56fa3de290dec3","actualTransportSHA256":"3df34dedee96c2d64cce39a50b69ab0bd483f377c37bf1cb477408df115577da","dispatch":dispatchBefore,"dispatchValues":EXPECTED_DISPATCH,"runner":binding(runner),"spec":binding(N/"native-spec-r1.json"),"sourceOrdinal":{"phaseDirectoryCreationLine":12,"failureLine":16,"lockOpenLine":18,"exceptionHookInstallationLine":33,"prefixThroughExceptionHook":prefix[:33]},"phase":{"path":str(PHASE),"type":"directory","mode":stat.S_IMODE(phaseStateAfter.st_mode),"uid":phaseStateAfter.st_uid,"gid":phaseStateAfter.st_gid,"device":phaseStateAfter.st_dev,"inode":phaseStateAfter.st_ino,"members":[],"sameInodeModeMtimeBeforeAfter":True},"absentPhaseOutputs":absentOutputs,"originalCachePathMetadata":cacheMetadata,"originalCacheContentsRead":False,"cacheCreatedOrSubstituted":False,"currentNumericObservations":[observation],"allCurrentNumericObservationsAbsent":allAbsent,"locks":locks,"stagedControls":controls,"allSixStagedControlsByteModeExact":True,"sourceStageReceipt":CONTROL_STAGE,"storagePins":pins,"nativeChildrenExecuted":0,"grammarChildrenExecuted":0,"nativeMethodsExecuted":0,"leaseBoundary":"Exact source stopped before mac-storage plan and native lease creation. This observer does not classify or release unrelated owner leases.","currentSourceAndDependencyFullHashesRecomputed":False,"gitInvoked":False,"childProcessesLaunched":0,"macFilesystemWrites":False,"manualHoldReleased":False,"retryAuthorized":False,"qualification":"Original Core10/App3 NOT_RUN; all App6/full App/mounted/device gates remain open."}
raw=(json.dumps(out,indent=2,sort_keys=True)+"\n").encode()
assert len(raw)<40000
print(json.dumps({"proof":out,"path":None,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}))
