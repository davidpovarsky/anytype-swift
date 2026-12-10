import pathlib,json,hashlib,os,ctypes,fcntl,datetime,stat,base64,signal,socket,re
MAC2_SOURCE_BINDINGS={'schema': 'explicit-original-mac2-source-host-parent-custody-bindings/1', 'qualificationSHA256': 'UNBOUND_ROOT_FRESH_MAC2_HOST_PARENT_CUSTODY_ADDENDUM_SHA256', 'hostname': 'b9c3396a-d75c-4700-870e-9cb7387c97ae', 'uid': 501, 'projectRoot': 'UNBOUND_ROOT_QUALIFIED_MAC2_PROJECT_ROOT', 'rootRetentionPin': {'path': 'UNBOUND_ROOT_REAL_RETENTION_PIN_PATH', 'bytes': 'UNBOUND_ROOT_REAL_RETENTION_PIN_BYTES', 'sha256': 'UNBOUND_ROOT_REAL_RETENTION_PIN_SHA256', 'mode': 420}, 'parentPath': 'UNBOUND_ROOT_QUALIFIED_EXISTING_MAC2_PARENT_PATH', 'parentHead': 'UNBOUND_ROOT_QUALIFIED_EXISTING_MAC2_PARENT_HEAD', 'parentStatus': 'UNBOUND_ROOT_QUALIFIED_EXISTING_MAC2_PARENT_EXACT_STATUS', 'parentPin': {'bytes': 'UNBOUND_ROOT_REAL_PARENT_PIN_BYTES', 'sha256': 'UNBOUND_ROOT_REAL_PARENT_PIN_SHA256', 'mode': 420}, 'policies': {'/Users/m1/AGENTS.md': 'UNBOUND_ROOT_ACTUAL_MAC2_AGENTS_SHA256', '/Users/m1/builds/AGENTS.md': None}, 'helper': {'originalPath': '/Users/m1/builds/pinkha-next-255b921a/document-comparison-native/canonical-phase-accounting-r2.py', 'replicaPath': 'UNBOUND_ROOT_EXACT_MAC2_ACCOUNTING_HELPER_REPLICA_PATH', 'bytes': 6408, 'sha256': '77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6'}, 'canonicalProofs': {'originalDirectory': '/Users/m1/builds/pinkha-next-255b921a/document-comparison-native/canonical-phase-proof-inputs', 'replicaDirectory': 'UNBOUND_ROOT_EXACT_MAC2_CANONICAL_PROOF_REPLICA_DIRECTORY'}, 'excerptRootProof': {'originalPath': '/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/root-complete-verification-r1.json', 'replicaPath': 'UNBOUND_ROOT_EXACT_MAC2_EXCERPT_PROOF_REPLICA_PATH', 'bytes': 2182927, 'sha256': 'd164b9f5a305f6c085d20c67d2ca43ac9a29622f1365e22ef6dbf346fda0d9fe'}, 'excerptRootClosure': {'originalPath': '/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/root-complete-verification-r1-independent-closure.json', 'replicaPath': 'UNBOUND_ROOT_EXACT_MAC2_EXCERPT_CLOSURE_REPLICA_PATH', 'bytes': 6771, 'sha256': '317d10f0f1f4637030e3faba4b1d343949aa3e7fb31d45df237d2a52ad14e54a'}}
assert 'UNBOUND' not in json.dumps(MAC2_SOURCE_BINDINGS,sort_keys=True), 'Original Mac2 host, real parent, retention and exact separate historical custody must be qualified before any action'
assert re.fullmatch(r'[0-9a-f]{64}',MAC2_SOURCE_BINDINGS['qualificationSHA256'])
assert socket.gethostname()==MAC2_SOURCE_BINDINGS['hostname'] and os.getuid()==MAC2_SOURCE_BINDINGS['uid']==501
assert re.fullmatch(r'[0-9a-f]{40}',MAC2_SOURCE_BINDINGS['parentHead'])
assert type(MAC2_SOURCE_BINDINGS['parentPin']['bytes'])is int and MAC2_SOURCE_BINDINGS['parentPin']['bytes']>0
assert re.fullmatch(r'[0-9a-f]{64}',MAC2_SOURCE_BINDINGS['parentPin']['sha256']) and MAC2_SOURCE_BINDINGS['parentPin']['mode']==0o644
EXPECTED_STAGE_SHA256='UNBOUND_ACTUAL_R37_SOURCE238_MAC2_MATERIALIZER_RECEIPT_SHA256'
EXPECTED_CONTROLLER_PID='UNBOUND_ACTUAL_R37_SOURCE238_MAC2_MATERIALIZER_CONTROLLER_PID'
assert "UNBOUND" not in EXPECTED_STAGE_SHA256 and type(EXPECTED_CONTROLLER_PID) is int and EXPECTED_CONTROLLER_PID>0
signal.alarm(150)
root=pathlib.Path(MAC2_SOURCE_BINDINGS["projectRoot"]);pre=root/'current-core752-r37-source238-mac2-preclaim-r1';work=root/'current-core752-r37-source238-mac2'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {"path":str(p),"bytes":p.stat().st_size,"sha256":h(p)}
rp=pre/"native-cold-control-materialization-r1.json";rpStat=rp.lstat();assert stat.S_ISREG(rpStat.st_mode) and not rp.is_symlink() and h(rp)==EXPECTED_STAGE_SHA256
r=json.loads(rp.read_bytes())
assert r["status"]=="SOURCE_PREPARED" and r["sourcePrepared"] and r["allOwnedChildrenClosed"] and r["sourceOnly"]
assert r["nativeDispatched"] is False and r["cacheReadOrMutation"] is False
assert r["source"]=='417c17a4c6636ce48648e7d4785171060133a116' and r["controllerPID"]==r["controllerPGID"]==EXPECTED_CONTROLLER_PID
assert len(r["steps"])=='UNBOUND_ACTUAL_R37_SOURCE238_MAC2_MATERIALIZER_CHILDREN'
assert all(x["closure"]["verified"] and x["closure"]["reaped"] and x["closure"]["pidState"]==x["closure"]["groupState"]=="ESRCH" for x in r["steps"])
assert r["gitBefore"]==r["gitAfter"]=={"parent":{"head":MAC2_SOURCE_BINDINGS["parentHead"],"status":MAC2_SOURCE_BINDINGS["parentStatus"]},"workspace":{"head":r["source"],"status":"?? .storage-pin\n"}}
assert r["pinsBefore"]==r["pinsAfter"] and r["contractModesBefore"]==r["contractModesAfter"]
fp=pre/"native-source-freeze-r1.json";assert h(fp)=='UNBOUND_ACTUAL_SOURCE509_FREEZE_SHA256'
f=json.loads(fp.read_bytes());assert f["native"]==0 and f["sourceOnly"] and f["source"]==r["source"] and f["sourceCount"]==509 and f["sourceBytes"]==7987309 and f["originalContractsCount"]==26
assert len(f["sourceManifest"])==len(f["sourceGitBindings"])==509 and r["sourceCount"]==509 and r["originalContractsCount"]==26
assert r["sourceChecksBefore"]==r["sourceChecksAfter"]=={"sourceCount":509,"originalContractsCount":26,"sourceParentPointers":4,"allBytesTypesModesAndGitBlobsExact":True}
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
assert f["sourceParentBinding"]==r["sourceParentBinding"]=={"path":MAC2_SOURCE_BINDINGS["parentPath"],"role":"EXISTING_QUALIFIED_MAC2_ROOT_PARENT","qualificationSHA256":MAC2_SOURCE_BINDINGS["qualificationSHA256"]}
assert f["sourceParentPointersBefore"]==f["sourceParentPointersAfter"] and len(f["sourceParentPointersAfter"])==4
for name,value in f["sourceParentPointersAfter"].items():
 p=pathlib.Path(name)
 try:st=p.lstat()
 except FileNotFoundError:
  assert value is None
 else:
  assert value is not None and stat.S_ISREG(st.st_mode) and not p.is_symlink()
  assert st.st_size==value["bytes"] and h(p)==value["sha256"]
parentPin=pathlib.Path(MAC2_SOURCE_BINDINGS["parentPath"])/".storage-pin";parentPinStat=parentPin.lstat()
assert stat.S_ISREG(parentPinStat.st_mode) and not parentPin.is_symlink() and stat.S_IMODE(parentPinStat.st_mode)==0o644 and parentPinStat.st_size==MAC2_SOURCE_BINDINGS["parentPin"]["bytes"]
assert h(parentPin)==MAC2_SOURCE_BINDINGS["parentPin"]["sha256"]
pin=work/".storage-pin";pinStat=pin.lstat();pinValue=json.loads(pin.read_bytes())
assert stat.S_ISREG(pinStat.st_mode) and not pin.is_symlink() and pinStat.st_size=='UNBOUND_ACTUAL_SOURCE509_WORKSPACE_PIN_BYTES' and h(pin)=='UNBOUND_ACTUAL_SOURCE509_WORKSPACE_PIN_SHA256'
assert bind(pin)=={k:v for k,v in r["pinsAfter"]["workspace"].items() if k!="mode"} and stat.S_IMODE(pinStat.st_mode)==r["pinsAfter"]["workspace"]["mode"]
assert bind(parentPin)=={k:v for k,v in r["pinsAfter"]["parent"].items() if k!="mode"} and stat.S_IMODE(parentPinStat.st_mode)==r["pinsAfter"]["parent"]["mode"]
assert pinValue["source"]==r["source"] and pinValue["agent_id"]==r["agent_id"] and pinValue["claimTask"]=="1221310996515406"
destination=root/'current-core752-r37-source238-mac2-native'
assert r["nativeControlDirectory"]==str(destination) and r["stagedFileCount"]==25 and r["stagedNodeCount"]==28 and len(r["stagedControls"])==25 and r["controllerExecuted"] is False
expectedNames={"canonical-phase-accounting-r2.py","canonical-phase-proof-inputs/legacy-native03-current-closure.json","canonical-phase-proof-inputs/legacy-primary.json","canonical-phase-proof-inputs/root-cold-r4-receipt.json",'native-spec-current-core752-r37-source238-mac2-cold-r1.json','run-current-core752-r37-source238-mac2-cold-r1.py',"research-study-core112-cold-r1-control-inputs/input-00-run-heading-destination10-mac1-r1.py","research-study-core112-cold-r1-control-inputs/input-01-native-spec-r1.json","research-study-core112-cold-r1-control-inputs/input-02-native-r1-transport.json","research-study-core112-cold-r1-control-inputs/input-03-native-r1-stdout.bin","research-study-core112-cold-r1-control-inputs/input-04-native-r1-stderr.bin","research-study-core112-cold-r1-control-inputs/input-05-actual-early-refusal-r1.json","research-study-core112-cold-r1-control-inputs/input-06-native-r1-independent-closure.json","research-study-core112-cold-r1-control-inputs/input-07-native-r1-independent-read-transport.json","research-study-core112-cold-r1-control-inputs/input-08-heading-destination-native-r1-refusal.tar.gz","research-study-core112-cold-r1-control-inputs/input-09-manifest.json","research-study-core112-cold-r1-control-inputs/input-10-complete-readback-r1.json","research-study-core112-cold-r1-control-inputs/input-11-root-actual-refusal-and-custody-review-r1.json","research-study-core112-cold-r1-control-inputs/input-12-root-ended-native-resource-disposition-r1.json","research-study-core112-cold-r1-control-inputs/input-13-root-actual-source-and-closure-review-r1.json","research-study-core112-cold-r1-control-inputs/input-14-root-ended-source-stage-disposition-r1.json","research-study-core112-cold-r1-control-inputs/input-15-root-actual-source-stage-review-r1.json","research-study-core112-cold-r1-control-inputs/input-16-current-pdf-core12-native-grant.json","research-study-core112-cold-r1-control-inputs/original-fc4-git-inputs.json","research-study-core112-cold-r1-control-inputs/root-one-research-study-core112-native-allocation-r1.json"}
assert set(r["stagedControls"])==expectedNames
assert {str(p.relative_to(destination)) for p in destination.rglob("*")}==expectedNames|{"canonical-phase-proof-inputs","research-study-core112-cold-r1-control-inputs"}
for directory in [destination,destination/"canonical-phase-proof-inputs",destination/"research-study-core112-cold-r1-control-inputs"]:assert stat.S_ISDIR(directory.lstat().st_mode) and not directory.is_symlink()
for name,item in r["stagedControls"].items():
 p=destination/name;st=p.lstat()
 assert item["path"]==str(p) and stat.S_ISREG(st.st_mode) and not p.is_symlink() and stat.S_IMODE(st.st_mode)==item["mode"]
 assert st.st_size==item["bytes"] and h(p)==item["sha256"]
assert r["stagedControls"]['run-current-core752-r37-source238-mac2-cold-r1.py']["sha256"]=='302a6ec1fcf5f0ef0a221ba87ac8c3f0954443a8221412eb0ce43232d8374359'
assert r["stagedControls"]['native-spec-current-core752-r37-source238-mac2-cold-r1.json']["sha256"]=='5f1d5a158221653558ab87641d40d4f2c93fc0d389b93ddb3d8dc4788a8b38df'
assert r["stagedControlBytes"]==sum(x["bytes"] for x in r["stagedControls"].values())
for item in r["priorSourceBindings"].values():
 p=pathlib.Path(item["path"]);st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and bind(p)==item
assert r["priorSourceBindings"]["sourcePhase"]["sha256"]=='UNBOUND_ACTUAL_SOURCE509_RECEIPT_SHA256'
assert r["priorSourceBindings"]["sourceClosure"]["sha256"]=='UNBOUND_ACTUAL_SOURCE509_CLOSURE_SHA256'
assert r["priorSourceBindings"]["sourceFreeze"]==bind(fp)
assert r["sourceParentPointersBefore"]==r["sourceParentPointersAfter"]==f["sourceParentPointersAfter"]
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
out={"schema":'pinkha-current-core752-r37-source238-mac2-control-stage-independent-closure/1',"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source":r["source"],"receipt":bind(rp),"sourceFreeze":bind(fp),"sourceInputs":509,"sourceBytes":7987309,"originalContracts":26,"sourceParentPointerCount":4,"sourceParentBinding":r["sourceParentBinding"],"allSourceAndContractBytesReverified":True,"oldPointersUnchanged":True,"parentBeforeAndAfter":r["gitAfter"]["parent"],"workspaceBeforeAndAfter":r["gitAfter"]["workspace"],"parentGitObservation":"HISTORICAL_SOURCE_PHASE_RECEIPT_NOT_FRESH_GIT","parentStoragePin":bind(parentPin),"storagePin":bind(pin),"sourcePhaseStarted":r["at"],"sourcePhaseEnded":r["ended"],"historicalAllSelectedChildrenClosed":True,"historicalChildren":[{"pid":x["pid"],"pgid":x["pgid"],"closure":x["closure"]} for x in r["steps"]],"currentNumericObservations":observations,"allCurrentNumericObservationsAbsent":all(x["pidState"]==x["groupState"]=="ESRCH" and not x["groupMembers"] for x in observations),"currentNumericObservationsAuthorizeNoSignal":True,"locks":locks,"nativeDispatched":False,"grammarDispatched":False,"cacheReadOrMutation":False,"managedSourceLease":"NOT_CREATED_BY_THIS_REVIEWED_SOURCE_ONLY_CONTROLLER","sourceBudget":{"diskBytes":67108864,"memoryBytes":268435456},"acceptedExcerptFindLive38Protected":True,"priorSourceBindings":r["priorSourceBindings"],"stagedControls":r["stagedControls"],"stagedControlBytes":r["stagedControlBytes"],"stagedFileCount":25,"stagedNodeCount":28,"controlCopyOnly":True}
p=pre/"native-cold-control-materialization-r1-independent-closure.json";raw=(json.dumps(out,sort_keys=True,indent=2)+"\n").encode()
with p.open("xb") as file:file.write(raw)
signal.alarm(0)
print(json.dumps({"proof":out,"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"sourceReceiptBase64":base64.b64encode(rp.read_bytes()).decode()}))
