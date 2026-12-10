import pathlib,json,hashlib,os,ctypes,fcntl,datetime,stat,base64,signal,gzip
SOURCE_READ_BINDINGS={'sourceReceiptSHA256': 'UNBOUND_sourceReceiptSHA256', 'sourceReceiptBytes': 'UNBOUND_sourceReceiptBytes', 'sourceFreezeSHA256': 'UNBOUND_sourceFreezeSHA256', 'sourceControllerPID': 'UNBOUND_sourceControllerPID', 'sourceControllerPGID': 'UNBOUND_sourceControllerPGID', 'children': 'UNBOUND_children', 'numericObservations': 'UNBOUND_numericObservations', 'sourceStageGrantSHA256': 'UNBOUND_sourceStageGrantSHA256'}
assert 'UNBOUND' not in json.dumps(SOURCE_READ_BINDINGS,sort_keys=True), 'Source-only preparation: actual original stage receipt and one-use terminal-read authority must be bound'
signal.alarm(150)
root=pathlib.Path("/Users/m1/builds/pinkha-next-255b921a");pre=root/'current-core752-r37-source238-preclaim-r1';work=root/'current-core752-r37-source238'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def bind(p):return {"path":str(p),"bytes":p.stat().st_size,"sha256":h(p)}
rp=pre/'source-full-package-freeze-core752-r37-source238-r1.json';assert h(rp)==SOURCE_READ_BINDINGS["sourceReceiptSHA256"]
r=json.loads(rp.read_bytes())
assert r["status"]=="SOURCE_PREPARED" and r["sourcePrepared"] and r["allOwnedChildrenClosed"] and r["sourceOnly"]
assert r["nativeDispatched"] is False and r["cacheReadOrMutation"] is False
assert r["source"]=='417c17a4c6636ce48648e7d4785171060133a116' and r["controllerPID"]==SOURCE_READ_BINDINGS["sourceControllerPID"] and r["controllerPGID"]==SOURCE_READ_BINDINGS["sourceControllerPGID"]
assert len(r["steps"])==SOURCE_READ_BINDINGS["children"]
assert all(x["closure"]["verified"] and x["closure"]["reaped"] and x["closure"]["pidState"]==x["closure"]["groupState"]=="ESRCH" for x in r["steps"])
assert r["parentBefore"]==r["parentAfter"]=={"head":"307b962d3c1e3dcd0543b8fdbd61b6147735f366","status":"?? .storage-pin\n"}
fp=pre/"native-source-freeze-r1.json";assert h(fp)==SOURCE_READ_BINDINGS["sourceFreezeSHA256"]
f=json.loads(fp.read_bytes());assert f["native"]==0 and f["sourceOnly"] and f["source"]==r["source"] and f["sourceCount"]==509 and f["sourceBytes"]==7987309 and f["originalContractsCount"]==26
assert f["sourceManifest"]==r["sourceManifest"] and len(f["sourceGitBindings"])==509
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
out={"schema":"pinkha-research-study-core112-full-package-independent-closure/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source":r["source"],"receipt":bind(rp),"sourceFreeze":bind(fp),"sourceInputs":509,"sourceBytes":7987309,"originalContracts":26,"priorExcerptFindPointerCount":4,"allSourceAndContractBytesReverified":True,"oldPointersUnchanged":True,"parentBeforeAndAfter":r["parentAfter"],"parentGitObservation":"HISTORICAL_SOURCE_PHASE_RECEIPT_NOT_FRESH_GIT","parentStoragePin":bind(parentPin),"storagePin":bind(pin),"sourcePhaseStarted":r["at"],"sourcePhaseEnded":r["ended"],"historicalAllSelectedChildrenClosed":True,"historicalChildren":[{"pid":x["pid"],"pgid":x["pgid"],"closure":x["closure"]} for x in r["steps"]],"currentNumericObservations":observations,"allCurrentNumericObservationsAbsent":all(x["pidState"]==x["groupState"]=="ESRCH" and not x["groupMembers"] for x in observations),"currentNumericObservationsAuthorizeNoSignal":True,"locks":locks,"nativeDispatched":False,"grammarDispatched":False,"cacheReadOrMutation":False,"managedSourceLease":"NOT_CREATED_BY_THIS_REVIEWED_SOURCE_ONLY_CONTROLLER","sourceBudget":{"diskBytes":67108864,"memoryBytes":268435456},"acceptedExcerptFindLive38Protected":True}
p=pre/'source-full-package-freeze-core752-r37-source238-r1-independent-closure.json';raw=(json.dumps(out,sort_keys=True,indent=2)+"\n").encode()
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
