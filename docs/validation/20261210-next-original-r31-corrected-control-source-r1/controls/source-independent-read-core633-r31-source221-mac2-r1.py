import pathlib,json,hashlib,os,ctypes,fcntl,datetime,stat,base64,signal,gzip,socket,re
MAC2_SOURCE_BINDINGS={'schema': 'explicit-original-mac2-source-host-parent-custody-bindings/1', 'qualificationSHA256': 'UNBOUND_ROOT_FRESH_MAC2_HOST_PARENT_CUSTODY_ADDENDUM_SHA256', 'hostname': 'b9c3396a-d75c-4700-870e-9cb7387c97ae', 'uid': 501, 'projectRoot': 'UNBOUND_ROOT_QUALIFIED_MAC2_PROJECT_ROOT', 'rootRetentionPin': {'path': 'UNBOUND_ROOT_REAL_RETENTION_PIN_PATH', 'bytes': 'UNBOUND_ROOT_REAL_RETENTION_PIN_BYTES', 'sha256': 'UNBOUND_ROOT_REAL_RETENTION_PIN_SHA256', 'mode': 420}, 'parentPath': 'UNBOUND_ROOT_QUALIFIED_EXISTING_MAC2_PARENT_PATH', 'parentHead': 'UNBOUND_ROOT_QUALIFIED_EXISTING_MAC2_PARENT_HEAD', 'parentStatus': 'UNBOUND_ROOT_QUALIFIED_EXISTING_MAC2_PARENT_EXACT_STATUS', 'parentPin': {'bytes': 'UNBOUND_ROOT_REAL_PARENT_PIN_BYTES', 'sha256': 'UNBOUND_ROOT_REAL_PARENT_PIN_SHA256', 'mode': 420}, 'policies': {'/Users/m1/AGENTS.md': 'UNBOUND_ROOT_ACTUAL_MAC2_AGENTS_SHA256', '/Users/m1/builds/AGENTS.md': None}, 'helper': {'originalPath': '/Users/m1/builds/pinkha-next-255b921a/document-comparison-native/canonical-phase-accounting-r2.py', 'replicaPath': 'UNBOUND_ROOT_EXACT_MAC2_ACCOUNTING_HELPER_REPLICA_PATH', 'bytes': 6408, 'sha256': '77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6'}, 'canonicalProofs': {'originalDirectory': '/Users/m1/builds/pinkha-next-255b921a/document-comparison-native/canonical-phase-proof-inputs', 'replicaDirectory': 'UNBOUND_ROOT_EXACT_MAC2_CANONICAL_PROOF_REPLICA_DIRECTORY'}, 'excerptRootProof': {'originalPath': '/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/root-complete-verification-r1.json', 'replicaPath': 'UNBOUND_ROOT_EXACT_MAC2_EXCERPT_PROOF_REPLICA_PATH', 'bytes': 2182927, 'sha256': 'd164b9f5a305f6c085d20c67d2ca43ac9a29622f1365e22ef6dbf346fda0d9fe'}, 'excerptRootClosure': {'originalPath': '/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/root-complete-verification-r1-independent-closure.json', 'replicaPath': 'UNBOUND_ROOT_EXACT_MAC2_EXCERPT_CLOSURE_REPLICA_PATH', 'bytes': 6771, 'sha256': '317d10f0f1f4637030e3faba4b1d343949aa3e7fb31d45df237d2a52ad14e54a'}}
assert 'UNBOUND' not in json.dumps(MAC2_SOURCE_BINDINGS,sort_keys=True), 'Original Mac2 host, real parent, retention and exact separate historical custody must be qualified before any action'
assert re.fullmatch(r'[0-9a-f]{64}',MAC2_SOURCE_BINDINGS['qualificationSHA256'])
assert socket.gethostname()==MAC2_SOURCE_BINDINGS['hostname'] and os.getuid()==MAC2_SOURCE_BINDINGS['uid']==501
assert re.fullmatch(r'[0-9a-f]{40}',MAC2_SOURCE_BINDINGS['parentHead'])
assert type(MAC2_SOURCE_BINDINGS['parentPin']['bytes'])is int and MAC2_SOURCE_BINDINGS['parentPin']['bytes']>0
assert re.fullmatch(r'[0-9a-f]{64}',MAC2_SOURCE_BINDINGS['parentPin']['sha256']) and MAC2_SOURCE_BINDINGS['parentPin']['mode']==0o644
SOURCE_READ_BINDINGS={'sourceReceiptSHA256': 'UNBOUND_sourceReceiptSHA256', 'sourceReceiptBytes': 'UNBOUND_sourceReceiptBytes', 'sourceFreezeSHA256': 'UNBOUND_sourceFreezeSHA256', 'sourceControllerPID': 'UNBOUND_sourceControllerPID', 'sourceControllerPGID': 'UNBOUND_sourceControllerPGID', 'children': 'UNBOUND_children', 'numericObservations': 'UNBOUND_numericObservations', 'sourceStageGrantSHA256': 'UNBOUND_sourceStageGrantSHA256'}
assert 'UNBOUND' not in json.dumps(SOURCE_READ_BINDINGS,sort_keys=True), 'Source-only preparation: actual original stage receipt and one-use terminal-read authority must be bound'
signal.alarm(150)
root=pathlib.Path(MAC2_SOURCE_BINDINGS["projectRoot"]);pre=root/"current-core633-r31-source221-mac2-preclaim-r1";work=root/"current-core633-r31-source221-mac2"
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {"path":str(p),"bytes":p.stat().st_size,"sha256":h(p)}
rp=pre/"source-full-package-freeze-core613-r28-source213-r1.json";assert h(rp)==SOURCE_READ_BINDINGS["sourceReceiptSHA256"]
r=json.loads(rp.read_bytes())
assert r["status"]=="SOURCE_PREPARED" and r["sourcePrepared"] and r["allOwnedChildrenClosed"] and r["sourceOnly"]
assert r["nativeDispatched"] is False and r["cacheReadOrMutation"] is False
assert r["source"]=="da897b349d0caa7dffaf83b5d13ed622edb99caf" and r["controllerPID"]==SOURCE_READ_BINDINGS["sourceControllerPID"] and r["controllerPGID"]==SOURCE_READ_BINDINGS["sourceControllerPGID"]
assert len(r["steps"])==SOURCE_READ_BINDINGS["children"]
assert all(x["closure"]["verified"] and x["closure"]["reaped"] and x["closure"]["pidState"]==x["closure"]["groupState"]=="ESRCH" for x in r["steps"])
assert r["parentBefore"]==r["parentAfter"]=={"head":MAC2_SOURCE_BINDINGS["parentHead"],"status":MAC2_SOURCE_BINDINGS["parentStatus"]}
assert r["sourceParentBinding"]=={"path":MAC2_SOURCE_BINDINGS["parentPath"],"role":"EXISTING_QUALIFIED_MAC2_ROOT_PARENT","qualificationSHA256":MAC2_SOURCE_BINDINGS["qualificationSHA256"]}
retention=MAC2_SOURCE_BINDINGS['rootRetentionPin'];retentionPath=pathlib.Path(retention['path']);retentionStat=retentionPath.lstat();retentionRaw=retentionPath.read_bytes()
assert stat.S_ISREG(retentionStat.st_mode) and not retentionPath.is_symlink() and stat.S_IMODE(retentionStat.st_mode)==retention['mode']==0o644
assert type(retention['bytes'])is int and len(retentionRaw)==retention['bytes'] and hashlib.sha256(retentionRaw).hexdigest()==retention['sha256']
fp=pre/"native-source-freeze-r1.json";assert h(fp)==SOURCE_READ_BINDINGS["sourceFreezeSHA256"]
f=json.loads(fp.read_bytes());assert f["native"]==0 and f["sourceOnly"] and f["source"]==r["source"] and f["sourceCount"]==493 and f["sourceBytes"]==7542211 and f["originalContractsCount"]==26
assert f["sourceParentBinding"]==r["sourceParentBinding"]
assert f["sourceManifest"]==r["sourceManifest"] and len(f["sourceGitBindings"])==493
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
 p=pathlib.Path(value["path"]);raw=p.read_bytes();assert len(raw)==value["bytes"] and hashlib.sha256(raw).hexdigest()==value["sha256"]
 assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==value["gitBlob"]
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
pin=work/".storage-pin";pinValue=json.loads(pin.read_bytes())
assert pinValue["source"]==r["source"] and pinValue["agent_id"]==r["agent_id"] and pinValue["claimTask"]=="1221310996515406"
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
out={"schema":"pinkha-research-study-core112-full-package-independent-closure/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source":r["source"],"receipt":bind(rp),"sourceFreeze":bind(fp),"sourceInputs":493,"sourceBytes":7542211,"originalContracts":26,"sourceParentPointerCount":4,"sourceParentBinding":r["sourceParentBinding"],"allSourceAndContractBytesReverified":True,"oldPointersUnchanged":True,"parentBeforeAndAfter":r["parentAfter"],"parentGitObservation":"HISTORICAL_SOURCE_PHASE_RECEIPT_NOT_FRESH_GIT","parentStoragePin":bind(parentPin),"storagePin":bind(pin),"sourcePhaseStarted":r["at"],"sourcePhaseEnded":r["ended"],"historicalAllSelectedChildrenClosed":True,"historicalChildren":[{"pid":x["pid"],"pgid":x["pgid"],"closure":x["closure"]} for x in r["steps"]],"currentNumericObservations":observations,"allCurrentNumericObservationsAbsent":all(x["pidState"]==x["groupState"]=="ESRCH" and not x["groupMembers"] for x in observations),"currentNumericObservationsAuthorizeNoSignal":True,"locks":locks,"nativeDispatched":False,"grammarDispatched":False,"cacheReadOrMutation":False,"managedSourceLease":"NOT_CREATED_BY_THIS_REVIEWED_SOURCE_ONLY_CONTROLLER","sourceBudget":{"diskBytes":67108864,"memoryBytes":268435456},"acceptedExcerptFindLive38Protected":True}
p=pre/"source-full-package-freeze-core613-r28-source213-r1-independent-closure.json";raw=(json.dumps(out,sort_keys=True,indent=2)+"\n").encode()
with p.open("xb") as file:file.write(raw)
receiptRaw=rp.read_bytes()
assert len(receiptRaw)==SOURCE_READ_BINDINGS["sourceReceiptBytes"] and hashlib.sha256(receiptRaw).hexdigest()==SOURCE_READ_BINDINGS["sourceReceiptSHA256"]
# BEGIN original lossless receipt wire encoding
receiptCompressed=gzip.compress(receiptRaw,mtime=0)
assert len(receiptCompressed)<=3*1024**2
receiptWire={"codec":"gzip","rawBytes":len(receiptRaw),"rawSHA256":hashlib.sha256(receiptRaw).hexdigest(),
 "compressedBytes":len(receiptCompressed),"compressedSHA256":hashlib.sha256(receiptCompressed).hexdigest(),
 "base64":base64.b64encode(receiptCompressed).decode()}
# END original lossless receipt wire encoding
wire=json.dumps({"proof":out,"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"sourceReceiptGzip":receiptWire})
assert len(wire.encode("utf-8"))+1<=3*1024**2
signal.alarm(0)
print(wire)
