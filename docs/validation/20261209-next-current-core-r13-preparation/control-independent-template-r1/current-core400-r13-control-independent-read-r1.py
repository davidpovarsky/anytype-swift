import pathlib,json,hashlib,os,ctypes,fcntl,datetime,stat,base64,signal
EXPECTED_STAGE_SHA256="UNBOUND_CURRENT_CORE400_R13_CONTROL_MATERIALIZATION_RECEIPT_SHA256"
EXPECTED_CONTROLLER_PID="UNBOUND_CURRENT_CORE400_R13_CONTROL_MATERIALIZATION_CONTROLLER_PID"
assert "UNBOUND" not in EXPECTED_STAGE_SHA256 and type(EXPECTED_CONTROLLER_PID) is int and EXPECTED_CONTROLLER_PID>0
signal.alarm(150)
root=pathlib.Path("/Users/m1/builds/pinkha-next-255b921a");pre=root/"current-core400-r13-preclaim-r1";work=root/"current-core400-r13"
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {"path":str(p),"bytes":p.stat().st_size,"sha256":h(p)}
rp=pre/"native-cold-control-materialization-r1.json";rpStat=rp.lstat();assert stat.S_ISREG(rpStat.st_mode) and not rp.is_symlink() and h(rp)==EXPECTED_STAGE_SHA256
r=json.loads(rp.read_bytes())
assert r["status"]=="SOURCE_PREPARED" and r["sourcePrepared"] and r["allOwnedChildrenClosed"] and r["sourceOnly"]
assert r["nativeDispatched"] is False and r["cacheReadOrMutation"] is False
assert r["source"]=="45c5465f0ff3292ab1e3f5aaab100981d2825133" and r["controllerPID"]==r["controllerPGID"]==EXPECTED_CONTROLLER_PID
assert len(r["steps"])=="UNBOUND_CURRENT_CORE400_R13_CONTROL_MATERIALIZATION_CHILDREN"
assert all(x["closure"]["verified"] and x["closure"]["reaped"] and x["closure"]["pidState"]==x["closure"]["groupState"]=="ESRCH" for x in r["steps"])
assert r["gitBefore"]==r["gitAfter"]=={"parent":{"head":"307b962d3c1e3dcd0543b8fdbd61b6147735f366","status":"?? .storage-pin\n"},"workspace":{"head":r["source"],"status":"?? .storage-pin\n"}}
assert r["pinsBefore"]==r["pinsAfter"] and r["contractModesBefore"]==r["contractModesAfter"]
fp=pre/"native-source-freeze-r1.json";assert h(fp)=="61e1d1e14f3f59eb121c78f7e5942f93b1f4d225c36543ce176483dd6bd0cd1c"
f=json.loads(fp.read_bytes());assert f["native"]==0 and f["sourceOnly"] and f["source"]==r["source"] and f["sourceCount"]==405 and f["sourceBytes"]==5616978 and f["originalContractsCount"]==26
assert len(f["sourceManifest"])==len(f["sourceGitBindings"])==405 and r["sourceCount"]==405 and r["originalContractsCount"]==26
assert r["sourceChecksBefore"]==r["sourceChecksAfter"]=={"sourceCount":405,"originalContractsCount":26,"priorExcerptFindPointers":4,"allBytesTypesModesAndGitBlobsExact":True}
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
assert stat.S_ISREG(pinStat.st_mode) and not pin.is_symlink() and pinStat.st_size==460 and h(pin)=="267c0b210578a8d21d256e1f792c7db534c57d3c44d72a40b33b4b27fc196f7e"
assert bind(pin)=={k:v for k,v in r["pinsAfter"]["workspace"].items() if k!="mode"} and stat.S_IMODE(pinStat.st_mode)==r["pinsAfter"]["workspace"]["mode"]
assert bind(parentPin)=={k:v for k,v in r["pinsAfter"]["parent"].items() if k!="mode"} and stat.S_IMODE(parentPinStat.st_mode)==r["pinsAfter"]["parent"]["mode"]
assert pinValue["source"]==r["source"] and pinValue["agent_id"]==r["agent_id"] and pinValue["claimTask"]=="1221310996515406"
destination=root/"current-core400-r13-native"
assert r["nativeControlDirectory"]==str(destination) and r["stagedFileCount"]==25 and r["stagedNodeCount"]==28 and len(r["stagedControls"])==25 and r["controllerExecuted"] is False
expectedNames={"canonical-phase-accounting-r2.py","canonical-phase-proof-inputs/legacy-native03-current-closure.json","canonical-phase-proof-inputs/legacy-primary.json","canonical-phase-proof-inputs/root-cold-r4-receipt.json","native-spec-current-core400-r13-cold-r1.json","run-current-core400-r13-mac1-cold-r1.py","research-study-core112-cold-r1-control-inputs/input-00-run-heading-destination10-mac1-r1.py","research-study-core112-cold-r1-control-inputs/input-01-native-spec-r1.json","research-study-core112-cold-r1-control-inputs/input-02-native-r1-transport.json","research-study-core112-cold-r1-control-inputs/input-03-native-r1-stdout.bin","research-study-core112-cold-r1-control-inputs/input-04-native-r1-stderr.bin","research-study-core112-cold-r1-control-inputs/input-05-actual-early-refusal-r1.json","research-study-core112-cold-r1-control-inputs/input-06-native-r1-independent-closure.json","research-study-core112-cold-r1-control-inputs/input-07-native-r1-independent-read-transport.json","research-study-core112-cold-r1-control-inputs/input-08-heading-destination-native-r1-refusal.tar.gz","research-study-core112-cold-r1-control-inputs/input-09-manifest.json","research-study-core112-cold-r1-control-inputs/input-10-complete-readback-r1.json","research-study-core112-cold-r1-control-inputs/input-11-root-actual-refusal-and-custody-review-r1.json","research-study-core112-cold-r1-control-inputs/input-12-root-ended-native-resource-disposition-r1.json","research-study-core112-cold-r1-control-inputs/input-13-root-actual-source-and-closure-review-r1.json","research-study-core112-cold-r1-control-inputs/input-14-root-ended-source-stage-disposition-r1.json","research-study-core112-cold-r1-control-inputs/input-15-root-actual-source-stage-review-r1.json","research-study-core112-cold-r1-control-inputs/input-16-current-pdf-core12-native-grant.json","research-study-core112-cold-r1-control-inputs/original-fc4-git-inputs.json","research-study-core112-cold-r1-control-inputs/root-one-research-study-core112-native-allocation-r1.json"}
assert set(r["stagedControls"])==expectedNames
assert {str(p.relative_to(destination)) for p in destination.rglob("*")}==expectedNames|{"canonical-phase-proof-inputs","research-study-core112-cold-r1-control-inputs"}
for directory in [destination,destination/"canonical-phase-proof-inputs",destination/"research-study-core112-cold-r1-control-inputs"]:assert stat.S_ISDIR(directory.lstat().st_mode) and not directory.is_symlink()
for name,item in r["stagedControls"].items():
 p=destination/name;st=p.lstat()
 assert item["path"]==str(p) and stat.S_ISREG(st.st_mode) and not p.is_symlink() and stat.S_IMODE(st.st_mode)==item["mode"]
 assert st.st_size==item["bytes"] and h(p)==item["sha256"]
assert r["stagedControls"]["run-current-core400-r13-mac1-cold-r1.py"]["sha256"]=="UNBOUND_CURRENT_CORE400_R13_ROOT_BOUND_NATIVE_RUNNER_SHA256"
assert r["stagedControls"]["native-spec-current-core400-r13-cold-r1.json"]["sha256"]=="UNBOUND_CURRENT_CORE400_R13_ROOT_BOUND_NATIVE_SPEC_SHA256"
assert r["stagedControlBytes"]==sum(x["bytes"] for x in r["stagedControls"].values())
for item in r["priorSourceBindings"].values():
 p=pathlib.Path(item["path"]);st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and bind(p)==item
assert r["priorSourceBindings"]["sourcePhase"]["sha256"]=="cc2582314985927040050393a48397712a12dea8ab239eb2aefa7b46c9861274"
assert r["priorSourceBindings"]["sourceClosure"]["sha256"]=="6673418bd78510c59925f156d361877e1d28787fa364d219a84b37f8377b94c1"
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
for p in [root/".research-native.lock",root/".research-study-core112-source-stage.lock"]:
 with p.open("r+") as handle:
  fcntl.flock(handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append({"path":str(p),"free":True});fcntl.flock(handle.fileno(),fcntl.LOCK_UN)
out={"schema":"pinkha-current-core400-r13-control-stage-independent-closure/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source":r["source"],"receipt":bind(rp),"sourceFreeze":bind(fp),"sourceInputs":405,"sourceBytes":5616978,"originalContracts":26,"priorExcerptFindPointerCount":4,"allSourceAndContractBytesReverified":True,"oldPointersUnchanged":True,"parentBeforeAndAfter":r["gitAfter"]["parent"],"workspaceBeforeAndAfter":r["gitAfter"]["workspace"],"parentGitObservation":"HISTORICAL_SOURCE_PHASE_RECEIPT_NOT_FRESH_GIT","parentStoragePin":bind(parentPin),"storagePin":bind(pin),"sourcePhaseStarted":r["at"],"sourcePhaseEnded":r["ended"],"historicalAllSelectedChildrenClosed":True,"historicalChildren":[{"pid":x["pid"],"pgid":x["pgid"],"closure":x["closure"]} for x in r["steps"]],"currentNumericObservations":observations,"allCurrentNumericObservationsAbsent":all(x["pidState"]==x["groupState"]=="ESRCH" and not x["groupMembers"] for x in observations),"currentNumericObservationsAuthorizeNoSignal":True,"locks":locks,"nativeDispatched":False,"grammarDispatched":False,"cacheReadOrMutation":False,"managedSourceLease":"NOT_CREATED_BY_THIS_REVIEWED_SOURCE_ONLY_CONTROLLER","sourceBudget":{"diskBytes":67108864,"memoryBytes":268435456},"acceptedExcerptFindLive38Protected":True,"priorSourceBindings":r["priorSourceBindings"],"stagedControls":r["stagedControls"],"stagedControlBytes":r["stagedControlBytes"],"stagedFileCount":25,"stagedNodeCount":28,"controlCopyOnly":True}
p=pre/"native-cold-control-materialization-r1-independent-closure.json";raw=(json.dumps(out,sort_keys=True,indent=2)+"\n").encode()
with p.open("xb") as file:file.write(raw)
signal.alarm(0)
print(json.dumps({"proof":out,"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"sourceReceiptBase64":base64.b64encode(rp.read_bytes()).decode()}))
