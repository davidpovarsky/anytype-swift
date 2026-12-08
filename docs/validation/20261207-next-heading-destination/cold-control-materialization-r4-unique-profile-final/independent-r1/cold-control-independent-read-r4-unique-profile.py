import pathlib,json,hashlib,os,ctypes,fcntl,datetime,stat,base64,signal,time
EXPECTED_STAGE_SHA256="405ebac57b74bb95799a0355679c209d9829e0ac08b663da23f07b98bf3d1a71"
EXPECTED_STAGE_BYTES=2803881
EXPECTED_CONTROLLER_PID=39587
assert "UNBOUND" not in EXPECTED_STAGE_SHA256 and type(EXPECTED_CONTROLLER_PID) is int and EXPECTED_CONTROLLER_PID>0
signal.alarm(150);OBSERVER_DEADLINE=time.monotonic()+150
root=pathlib.Path("/Users/m1/builds/pinkha-next-255b921a");pre=root/"heading-destination-preclaim";work=root/"heading-destination"
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {"path":str(p),"bytes":p.stat().st_size,"sha256":h(p)}
rp=pre/"cold-controller-stage-r4-unique-profile.json";rpStat=rp.lstat();assert stat.S_ISREG(rpStat.st_mode) and not rp.is_symlink() and rpStat.st_size==EXPECTED_STAGE_BYTES and h(rp)==EXPECTED_STAGE_SHA256
r=json.loads(rp.read_bytes())
assert r["status"]=="SOURCE_PREPARED" and r["sourcePrepared"] and r["allOwnedChildrenClosed"] and r["sourceOnly"]
assert r["nativeDispatched"] is False and r["compilerDispatched"] is False and r["historicalCacheReadOnlyHashing"] is True and r["cacheReuse"] is False and r["cacheMutation"] is False and r["cacheCopy"] is False
assert r["source"]=="d4712b7042d0928f902e1b06a5cf114c685291bd" and r["controllerPID"]==r["controllerPGID"]==EXPECTED_CONTROLLER_PID
assert len(r["steps"])==10
assert all(x["closure"]["verified"] and x["closure"]["reaped"] and x["closure"]["pidState"]==x["closure"]["groupState"]=="ESRCH" for x in r["steps"])
assert r["gitBefore"]==r["gitAfter"]=={"parent":{"head":"307b962d3c1e3dcd0543b8fdbd61b6147735f366","status":"?? .storage-pin\n"},"workspace":{"head":r["source"],"status":"?? .storage-pin\n"}}
assert r["pinsBefore"]==r["pinsAfter"] and r["contractModesBefore"]==r["contractModesAfter"]
fp=pre/"native-source-freeze-r2.json";assert h(fp)=="3b017810e1c239ba809f02fbb2ac38052d14d9deecc863618609682282c871eb"
f=json.loads(fp.read_bytes());assert f["native"]==0 and f["sourceOnly"] and f["source"]==r["source"] and f["sourceCount"]==301 and f["sourceBytes"]==3628921 and f["originalContractsCount"]==13
assert len(f["sourceManifest"])==len(f["sourceGitBindings"])==301 and r["sourceCount"]==301 and r["originalContractsCount"]==13
assert r["sourceChecksBefore"]==r["sourceChecksAfter"]=={"sourceCount":301,"originalContractsCount":13,"priorExcerptFindPointers":4,"allBytesTypesModesAndGitBlobsExact":True}
package=work/"Modules/PinkhaKit"
observed={str(p.relative_to(work)) for p in package.rglob("*") if (p.is_file() or p.is_symlink()) and ".build" not in p.parts and ".swiftpm" not in p.parts}
observed.update(f["grammarPaths"]);assert observed==set(f["sourceManifest"])
for name,value in f["sourceManifest"].items():
 p=work/name;g=f["sourceGitBindings"][name];st=p.lstat()
 literal=os.readlink(p).encode() if p.is_symlink() else p.read_bytes()
 assert len(literal)==g["literalBytes"] and hashlib.sha256(literal).hexdigest()==g["literalSHA256"]
 assert hashlib.sha1(b"blob "+str(len(literal)).encode()+b"\0"+literal).hexdigest()==g["gitBlob"]
 assert stat.S_IMODE(st.st_mode)==g["filesystemMode"]
 if g["gitMode"]=="120000":assert p.is_symlink() and os.readlink(p)==g["linkTarget"]
 else:assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and bool(st.st_mode&0o111)==(g["gitMode"]=="100755")
 assert p.stat().st_size==value["size"] and h(p)==value["sha256"]
for name,value in f["originalContracts"].items():
 p=pathlib.Path(value["path"]);st=p.lstat();raw=p.read_bytes()
 assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and stat.S_IMODE(st.st_mode)==r["contractModesAfter"][name]
 assert len(raw)==st.st_size==value["bytes"] and hashlib.sha256(raw).hexdigest()==value["sha256"]
 assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==value["gitBlob"]
assert f["priorExcerptFindPointersBefore"]==f["priorExcerptFindPointersAfter"] and len(f["priorExcerptFindPointersAfter"])==4
for name,value in f["priorExcerptFindPointersAfter"].items():
 p=pathlib.Path(name)
 try:st=p.lstat()
 except FileNotFoundError:
  assert value is None
 else:
  assert value is not None and stat.S_ISREG(st.st_mode) and not p.is_symlink()
  assert st.st_size==value["bytes"] and h(p)==value["sha256"]
parentPin=root/"excerpt-find"/".storage-pin";parentPinStat=parentPin.lstat()
assert stat.S_ISREG(parentPinStat.st_mode) and not parentPin.is_symlink() and stat.S_IMODE(parentPinStat.st_mode)==0o644 and parentPinStat.st_size==433
assert h(parentPin)=="43761d81cbb40922b4534c493581725fd0966f3ec7c15b903eb50cb1f8ced189"
pin=work/".storage-pin";pinStat=pin.lstat();pinValue=json.loads(pin.read_bytes())
assert stat.S_ISREG(pinStat.st_mode) and not pin.is_symlink() and pinStat.st_size==449 and h(pin)=="bd94bd161729cec4b6b8bab3e35ce56e279f12930742bd2bd741d6d7c82ac671"
assert bind(pin)=={k:v for k,v in r["pinsAfter"]["workspace"].items() if k!="mode"} and stat.S_IMODE(pinStat.st_mode)==r["pinsAfter"]["workspace"]["mode"]
assert bind(parentPin)=={k:v for k,v in r["pinsAfter"]["parent"].items() if k!="mode"} and stat.S_IMODE(parentPinStat.st_mode)==r["pinsAfter"]["parent"]["mode"]
assert pinValue["source"]==r["source"] and pinValue["agent_id"]==r["agent_id"] and pinValue["claimTask"]=="1221229866970859"
nativeRoot=root/"heading-destination-native";destination=nativeRoot/"cold-r4-unique-profile-control-inputs"
assert r["nativeControlDirectory"]==str(destination) and r["stagedFileCount"]==21 and r["stagedNodeCount"]==22 and len(r["stagedControls"])==21 and r["controllerExecuted"] is False
assert r["rootStageGrantSHA256"]=="845b20a091e4efe9796e84da51aa53aa23e271ad61892e9f757efe81faa855b1"
assert r["coldNativeGrantSHA256"]=="845b20a091e4efe9796e84da51aa53aa23e271ad61892e9f757efe81faa855b1"
assert r["allExistingNativeControlNodesUnchanged"] is True and r["oldWarmRefusalPhaseUnchanged"] is True and r["coldRuntimePhaseCreated"] is False
assert r["futureNativeRequiresIndependentStageClosure"] is True
expectedControls={"run-heading-destination10-mac1-cold-r4-unique-profile.py":{"bytes":131259,"gitBlob":"cd0cc93ab58216dbd29b07a67a94ef3cfae3846e","mode":420,"sha256":"571d263a6f45eb381d246e93b27eb45b57f2d7114e1033791ca517db84d2286f"},"native-spec-cold-r4-unique-profile.json":{"bytes":88020,"gitBlob":"85ea78e53d6b3ff60f231e4275e7e5d30a717c5c","mode":420,"sha256":"61b2e7e357c6eff529e39b21e7aa8b1f325b562be0de38fccd20781b63dcbe51"},"cold-r4-unique-profile-control-inputs/original-fc4-git-inputs.json":{"bytes":74523,"gitBlob":"d1e4288b836631587aa193965edbd0daa498a762","mode":420,"sha256":"45f25ddb5f09171a5bc17751ad4d6761655a24dab76bdec3e58790c92861403a"},"cold-r4-unique-profile-control-inputs/input-00-run-heading-destination10-mac1-r1.py":{"bytes":102465,"gitBlob":"bda4a384220a069d53db678271a2b2df478ca065","mode":420,"sha256":"18c5070557cee00f77bd30db65bd3e8cda1f487c756095fa666bcf76110a9e52"},"cold-r4-unique-profile-control-inputs/input-01-native-spec-r1.json":{"bytes":69748,"gitBlob":"5c0b3a3c25ef85eb29e2ae954f06956ca6277c9c","mode":420,"sha256":"5bf7963771392dff321b958805c02475d33beb483ed567e386838040bbd9cacb"},"cold-r4-unique-profile-control-inputs/input-02-native-r1-transport.json":{"bytes":2191,"gitBlob":"82e2ae38a58614dbdc1703d259a2690b98f35f97","mode":420,"sha256":"3df34dedee96c2d64cce39a50b69ab0bd483f377c37bf1cb477408df115577da"},"cold-r4-unique-profile-control-inputs/input-03-native-r1-stdout.bin":{"bytes":545,"gitBlob":"e64afad41a0e1a07c4987bf393ce9ea9e12a56d0","mode":420,"sha256":"921d3b4c282e582801e793d04a9f16f86675e6d25aeb2401a2ffc4b2936c72bb"},"cold-r4-unique-profile-control-inputs/input-04-native-r1-stderr.bin":{"bytes":317,"gitBlob":"0f8f04f5c0b6e896c08c313544549d8eff24037f","mode":420,"sha256":"8dfa76f221033f1fc7f76554e0e99dddc665256f54284c06dd56fa3de290dec3"},"cold-r4-unique-profile-control-inputs/input-05-actual-early-refusal-r1.json":{"bytes":6658,"gitBlob":"8f8d25973ff4936dfcd2ecc6b8adcd692934a872","mode":420,"sha256":"aaf3241a4dae2f3a6aa937db4f67acd38bff23f683de846a63ced5da7980b0eb"},"cold-r4-unique-profile-control-inputs/input-06-native-r1-independent-closure.json":{"bytes":13197,"gitBlob":"57b47c6bb2001f15403acff2f7c23e8ef4752f8f","mode":420,"sha256":"ddbf7e227dd3e8f1fbd3f3647f367fdd1050fa299ebce42c1f8fc6503ba62cb2"},"cold-r4-unique-profile-control-inputs/input-07-native-r1-independent-read-transport.json":{"bytes":902,"gitBlob":"790c3042718da3c32f3894c239b22e482abb3395","mode":420,"sha256":"01a15d2dbc3fc099068f9098fc92d304c8595c8febb134ad6e9907b4204f5590"},"cold-r4-unique-profile-control-inputs/input-08-heading-destination-native-r1-refusal.tar.gz":{"bytes":317630,"gitBlob":"348a08ae4f13f3f644c554129913b45b4eb2f85d","mode":420,"sha256":"30ab87a65c86a9c6272b66b51a81c0ee8e70df6be374d0f62b6e7ce04a3f3f29"},"cold-r4-unique-profile-control-inputs/input-09-manifest.json":{"bytes":56859,"gitBlob":"5f8ef0b48f4cfce637419324dfe0df7da03d0fdd","mode":420,"sha256":"861c435a0b0d5c33875b7e8835ea7858d50d3d733ce56a6cad060b944623ba76"},"cold-r4-unique-profile-control-inputs/input-10-complete-readback-r1.json":{"bytes":23220,"gitBlob":"526fc89e4bdfb74b76706f624dc340bf7dde1931","mode":420,"sha256":"cf1b60296d35a5e38a7b4896693298bf9f00765470500214e404294651e47569"},"cold-r4-unique-profile-control-inputs/input-11-root-actual-refusal-and-custody-review-r1.json":{"bytes":4770,"gitBlob":"f82c17c17bb8a3129b5f8af7173c79f52d625dec","mode":420,"sha256":"e7da5c53a853797fb558539f412a4249ac8483764ead5266a6edad9eee03bb8f"},"cold-r4-unique-profile-control-inputs/input-12-root-ended-native-resource-disposition-r1.json":{"bytes":1453,"gitBlob":"113bf9a9b23a9c0aabc522c7c2b35da2bd97d97a","mode":420,"sha256":"704bc1b40abde5819d13cd0514fc190427ad8a229bbfca77ea1a9bf759303fcd"},"cold-r4-unique-profile-control-inputs/input-13-root-actual-source-and-closure-review-r1.json":{"bytes":3504,"gitBlob":"4e3a2b2516b3727c095b906a398476917099f748","mode":420,"sha256":"68eb3620734b43e8dadc561edf622de8a6ac469c364d3c72647ec0af1eebab3c"},"cold-r4-unique-profile-control-inputs/input-14-root-ended-source-stage-disposition-r1.json":{"bytes":1270,"gitBlob":"74b04fadfccf9dbc7f0696238d6d91f94eee63f2","mode":420,"sha256":"4b6d501c830ec8c8ff959a341bec806d56671322bddffe74784fd06929805cf7"},"cold-r4-unique-profile-control-inputs/input-15-root-actual-source-stage-review-r1.json":{"bytes":6508,"gitBlob":"4e3f1144295567651121bc5c8563e76143eee739","mode":420,"sha256":"58c128fb9923dbbce246984d6b8370742f56ff354d425f068f7e5e7bb381518b"},"cold-r4-unique-profile-control-inputs/input-16-current-pdf-core12-native-grant.json":{"bytes":10812,"gitBlob":"e0aa6cea4490842974ebb5d465ee694e24d1ed96","mode":420,"sha256":"10ee3038bcb7e3aad091ef6318f74353ac1030cb5bd63fcbd6b89901b68231b9"},"cold-r4-unique-profile-control-inputs/root-one-cold-native-unique-profile-allocation-r4.json":{"bytes":10939,"gitBlob":"4521aaf75dd12a710e3947a0dc7b13d9ba194c75","mode":420,"sha256":"845b20a091e4efe9796e84da51aa53aa23e271ad61892e9f757efe81faa855b1"}}
newSiblingNames={"run-heading-destination10-mac1-cold-r4-unique-profile.py","native-spec-cold-r4-unique-profile.json"};newTopNames=newSiblingNames|{destination.name}
expectedNames=set(expectedControls)
assert set(r["stagedControls"])==expectedNames and len(expectedNames)==21
assert stat.S_ISDIR(nativeRoot.lstat().st_mode) and not nativeRoot.is_symlink() and nativeRoot.resolve()==nativeRoot
assert stat.S_ISDIR(destination.lstat().st_mode) and not destination.is_symlink() and stat.S_IMODE(destination.lstat().st_mode)==0o700
assert {str(p.relative_to(nativeRoot)) for p in destination.iterdir()}|newSiblingNames==expectedNames
for name,item in r["stagedControls"].items():
 p=nativeRoot/name;st=p.lstat();raw=p.read_bytes();expected=expectedControls[name]
 assert item["path"]==str(p) and stat.S_ISREG(st.st_mode) and not p.is_symlink() and stat.S_IMODE(st.st_mode)==item["mode"]==expected["mode"]==0o644
 assert (st.st_dev,st.st_ino,st.st_mtime_ns)==(item["device"],item["inode"],item["mtimeNs"])
 assert st.st_size==len(raw)==item["bytes"]==expected["bytes"] and hashlib.sha256(raw).hexdigest()==item["sha256"]==expected["sha256"]
 assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==item["gitBlob"]==expected["gitBlob"]
assert r["stagedControlBytes"]==sum(x["bytes"] for x in r["stagedControls"].values())==926790
assert r["existingNativeControlNodesBefore"]==r["existingNativeControlNodesAfter"]
assert r["existingNativeControlBytesBefore"]==r["existingNativeControlBytesAfter"]
oldNodes={};oldLogical=0;stack=[nativeRoot]
while stack:
 target=stack.pop();relative=str(target.relative_to(nativeRoot))
 if relative!="." and pathlib.PurePosixPath(relative).parts[0] in newTopNames:continue
 assert len(oldNodes)<4096 and time.monotonic()<OBSERVER_DEADLINE
 st=target.lstat();item={"device":st.st_dev,"inode":st.st_ino,"mode":stat.S_IMODE(st.st_mode),"uid":st.st_uid,"gid":st.st_gid}
 if relative!=".":item["mtimeNs"]=st.st_mtime_ns
 if stat.S_ISLNK(st.st_mode):
  item.update(type="symlink",linkTarget=os.readlink(target))
 elif stat.S_ISDIR(st.st_mode):
  item["type"]="directory"
  with os.scandir(target) as entries:children=[pathlib.Path(entry.path) for entry in entries]
  stack.extend(sorted(children,reverse=True))
 elif stat.S_ISREG(st.st_mode):
  assert 0<=st.st_size<=64*1024**3 and oldLogical+st.st_size<=64*1024**3,'Preserved historical logical-input cap'
  historicalDigest=hashlib.sha256();historicalReadBytes=0
  with target.open('rb') as historicalFile:
   while True:
    assert time.monotonic()<OBSERVER_DEADLINE,'Bounded preserved historical content stream'
    historicalChunk=historicalFile.read(1024**2)
    if not historicalChunk:break
    historicalReadBytes+=len(historicalChunk)
    assert historicalReadBytes<=st.st_size and oldLogical+historicalReadBytes<=64*1024**3,'Preserved historical content size bound'
    historicalDigest.update(historicalChunk)
  after=target.lstat()
  assert (after.st_dev,after.st_ino,after.st_mode,after.st_uid,after.st_gid,after.st_size,after.st_mtime_ns)==(st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_size,st.st_mtime_ns)
  assert historicalReadBytes==st.st_size
  oldLogical+=historicalReadBytes;assert oldLogical<=64*1024**3,'Preserved historical logical-input cap'
  item.update(type='file',bytes=historicalReadBytes,sha256=historicalDigest.hexdigest())
 else:raise AssertionError("Unsupported old control node: "+relative)
 oldNodes[relative]=item
assert oldNodes==r["existingNativeControlNodesAfter"] and oldLogical==r["existingNativeControlBytesAfter"]
warm=nativeRoot/"mac1-heading-destination-r1-warm";ws=warm.lstat()
assert stat.S_ISDIR(ws.st_mode) and not warm.is_symlink() and list(warm.iterdir())==[]
assert (ws.st_dev,ws.st_ino,stat.S_IMODE(ws.st_mode),ws.st_uid,ws.st_gid)==(16777232,126284849,0o755,501,20)
assert not os.path.lexists(nativeRoot/"mac1-heading-destination-cold-r4-unique-profile")
priorStagePath=pre/"final-controller-stage-r1.json";priorStageStat=priorStagePath.lstat()
assert stat.S_ISREG(priorStageStat.st_mode) and not priorStagePath.is_symlink() and priorStageStat.st_size==1326491
assert h(priorStagePath)=="0f38569ebe1d5d77329f0369105fb1cf5cfe8fbed8d1292abddcc47aa45a8a2b" and bind(priorStagePath)==r["priorControlStage"]
for item in r["priorSourceBindings"].values():
 p=pathlib.Path(item["path"]);st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and bind(p)==item
assert r["priorSourceBindings"]["sourcePhase"]["sha256"]=="cf92ac87943e1aaa169f44d99c0408a30cce4e0f717676cd08953b0991fce11a"
assert r["priorSourceBindings"]["sourceClosure"]["sha256"]=="6683e61d2a64f295ff68d12c5e3f307d6348fa1b479c8f3508b5174a47b38173"
assert r["priorSourceBindings"]["sourceFreeze"]==bind(fp)
assert r["priorExcerptFindPointersBefore"]==r["priorExcerptFindPointersAfter"]==f["priorExcerptFindPointersAfter"]
lib=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True);lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int];lib.proc_listpids.restype=ctypes.c_int
ids=[{"label":"source-controller","pid":r["controllerPID"],"pgid":r["controllerPGID"]}]+[{"label":"source-child-"+str(i),"pid":x["pid"],"pgid":x["pgid"]} for i,x in enumerate(r["steps"])]
observations=[]
for entry in ids:
 x=dict(entry);x["notSignalAuthority"]=True
 for key,fn,n in [("pidState",os.kill,x["pid"]),("groupState",os.killpg,x["pgid"])]:
  try:fn(n,0);x[key]="PRESENT_NUMERIC_OBSERVATION_ONLY"
  except ProcessLookupError:x[key]="ESRCH"
  except PermissionError:x[key]="EPERM"
 buf=(ctypes.c_int*1000000)();n=lib.proc_listpids(2,x["pgid"],buf,ctypes.sizeof(buf));assert 0<=n<ctypes.sizeof(buf) and n%4==0
 x["groupMembers"]=[v for v in list(buf)[:n//4] if v>0];observations.append(x)
locks=[]
for p in [root/".research-native.lock",root/".heading-destination-source-stage.lock"]:
 with p.open("r+") as handle:
  fcntl.flock(handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append({"path":str(p),"free":True});fcntl.flock(handle.fileno(),fcntl.LOCK_UN)
out={"schema":"pinkha-heading-destination-cold-control-stage-independent-closure/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source":r["source"],"receipt":bind(rp),"sourceFreeze":bind(fp),"sourceInputs":301,"sourceBytes":3628921,"originalContracts":13,"priorExcerptFindPointerCount":4,"allSourceAndContractBytesReverified":True,"oldPointersUnchanged":True,"parentBeforeAndAfter":r["gitAfter"]["parent"],"workspaceBeforeAndAfter":r["gitAfter"]["workspace"],"parentGitObservation":"HISTORICAL_SOURCE_PHASE_RECEIPT_NOT_FRESH_GIT","parentStoragePin":bind(parentPin),"storagePin":bind(pin),"sourcePhaseStarted":r["at"],"sourcePhaseEnded":r["ended"],"historicalAll10ChildrenClosed":True,"historicalChildren":[{"pid":x["pid"],"pgid":x["pgid"],"closure":x["closure"]} for x in r["steps"]],"currentNumericObservations":observations,"allCurrentNumericObservationsAbsent":all(x["pidState"]==x["groupState"]=="ESRCH" and not x["groupMembers"] for x in observations),"currentNumericObservationsAuthorizeNoSignal":True,"locks":locks,"nativeDispatched":False,"grammarDispatched":False,"compilerDispatched":False,"historicalCacheReadOnlyHashing":True,"cacheReuse":False,"cacheMutation":False,"cacheCopy":False,"managedSourceLease":"NOT_CREATED_BY_THIS_REVIEWED_SOURCE_ONLY_CONTROLLER","sourceBudget":{"diskBytes":67108864,"memoryBytes":268435456},"acceptedExcerptFindLive38Protected":True,"priorSourceBindings":r["priorSourceBindings"],"stagedControls":r["stagedControls"],"stagedControlBytes":r["stagedControlBytes"],"stagedFileCount":21,"stagedNodeCount":22,"controlCopyOnly":True,"allExistingNativeControlNodesUnchanged":True,"existingNativeControlNodeCount":len(oldNodes),"existingNativeControlLogicalBytes":oldLogical,"existingNativeControlSnapshotSHA256":hashlib.sha256(json.dumps(oldNodes,sort_keys=True,separators=(",",":")).encode()).hexdigest(),"oldWarmRefusalPhaseUnchanged":True,"coldRuntimePhaseCreated":False,"priorControlStage":r["priorControlStage"],"rootStageGrantSHA256":r["rootStageGrantSHA256"],"coldNativeGrantSHA256":r["coldNativeGrantSHA256"],"futureNativeRequiresIndependentStageClosure":True}
p=pre/"cold-controller-stage-r4-unique-profile-independent-closure.json";raw=(json.dumps(out,sort_keys=True,indent=2)+"\n").encode()
assert len(raw)<=65536,"Finite complete proof output bound"
with p.open("xb") as file:file.write(raw)
signal.alarm(0)
print(json.dumps({"proof":out,"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"sourceReceiptBase64":base64.b64encode(rp.read_bytes()).decode()}))
