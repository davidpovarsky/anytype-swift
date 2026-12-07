import pathlib,json,hashlib,stat,os,datetime,signal,time,socket,ctypes,fcntl,base64,gzip
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04"
START=time.monotonic()
def interrupted(sig,frame):raise TimeoutError("Bounded cold preflight refusal read")
signal.signal(signal.SIGALRM,interrupted);signal.alarm(90)
ROOT=pathlib.Path("/Users/m1/builds/pinkha-next-255b921a")
N=ROOT/"heading-destination-native";P=N/"mac1-heading-destination-cold-r1"
def regular(p,limit=32*1024**2):
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_size<=limit,str(p)
 b=p.read_bytes();a=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns)==(a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_size,a.st_mtime_ns)
 assert len(b)==s.st_size
 return b,s
def bind(p):
 b,s=regular(p);return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"mode":stat.S_IMODE(s.st_mode),"uid":s.st_uid,"gid":s.st_gid,"device":s.st_dev,"inode":s.st_ino,"mtimeNs":s.st_mtime_ns}
for name,sha in [("run-heading-destination10-mac1-cold-r1.py","9f8c1e7c1e1e02fe1d1f1f4f98b722f2b49ce8bb7cdde3029eb12c20b30f8ba7"),("native-spec-cold-r1.json","a2413a72c5f3326a095a1f0b8b6845e7ff071dc3451b80d9f6719297ed20f87c")]:
 assert bind(N/name)["sha256"]==sha
dispatchBytes,_=regular(N/"controller-cold-r1-dispatch.json",16384);dispatch=json.loads(dispatchBytes)
assert dispatch["pid"]==dispatch["pgid"]==14387 and dispatch["source"]=="d4712b7042d0928f902e1b06a5cf114c685291bd"
assert dispatch["runnerSHA256"]=="9f8c1e7c1e1e02fe1d1f1f4f98b722f2b49ce8bb7cdde3029eb12c20b30f8ba7" and dispatch["specSHA256"]=="a2413a72c5f3326a095a1f0b8b6845e7ff071dc3451b80d9f6719297ed20f87c"
lib=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True);lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int];lib.proc_listpids.restype=ctypes.c_int
observation={"pid":14387,"pgid":14387,"notSignalAuthority":True}
for label,fn in (("pidState",os.kill),("groupState",os.killpg)):
 try:fn(14387,0);observation[label]="PRESENT"
 except ProcessLookupError:observation[label]="ESRCH"
 except PermissionError:observation[label]="EPERM"
buf=(ctypes.c_int*1000000)();n=lib.proc_listpids(2,14387,buf,ctypes.sizeof(buf));assert 0<=n<ctypes.sizeof(buf) and n%4==0
observation["groupMembers"]=[x for x in list(buf)[:n//4] if x>0]
assert observation["pidState"]==observation["groupState"]=="ESRCH" and not observation["groupMembers"]
ps=P.lstat();assert stat.S_ISDIR(ps.st_mode) and not P.is_symlink() and ps.st_uid==os.geteuid()
nodes=[];total=0;stack=[P]
while stack:
 assert time.monotonic()-START<85 and len(nodes)<256
 p=stack.pop();s=p.lstat();rel=str(p.relative_to(P))
 row={"relative":rel,"mode":stat.S_IMODE(s.st_mode),"uid":s.st_uid,"gid":s.st_gid,"device":s.st_dev,"inode":s.st_ino,"mtimeNs":s.st_mtime_ns}
 if stat.S_ISDIR(s.st_mode) and not p.is_symlink():
  row["type"]="directory";children=sorted(p.iterdir());row["children"]=[x.name for x in children];stack.extend(reversed(children))
 elif stat.S_ISREG(s.st_mode) and not p.is_symlink():
  b,s=regular(p);total+=len(b);assert total<=32*1024**2
  row.update(type="file",bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),contentBase64=base64.b64encode(b).decode())
 else:raise AssertionError("Unexpected pre-admission node type: "+str(p))
 nodes.append(row)
byName={x["relative"]:x for x in nodes};assert len(byName)==len(nodes)
error=json.loads(base64.b64decode(byName["controller-error.json"]["contentBase64"],validate=True))
assert error["source"]==dispatch["source"] and error["attempt"]=="mac1-heading-destination-cold-r1"
assert error["nativeDispatched"] is False and error["controllerError"]["type"]=="AssertionError"
assert "unquantifiedManagedBuildReservation" in error["controllerError"]["message"] and "vreader-native-resource-ownership/1" in error["controllerError"]["message"]
assert 'line 922' in error["controllerError"]["traceback"] and 'line 909' in error["controllerError"]["traceback"]
assert "admissionPassed" not in error and error["dependencyCount"]==0
absent=["private-cache","original-package",".heading-cold-owner.json","receipt-started.json","receipt.json","swift-test.log"]
assert all(not os.path.lexists(P/name) for name in absent)
plan=error["storagePlan"];key=plan["job_key"];wk=plan["workspace_lock_key"]
assert pathlib.PurePosixPath(key).name==key and pathlib.PurePosixPath(wk).name==wk and plan["workspace"]==str(ROOT/"heading-destination")
managed=pathlib.Path("/Users/m1/.local/state/mac-storage/leases")/(key+".direct-swiftpm.json")
assert not os.path.lexists(managed)
prior=ROOT/"excerpt-find-native/mac1-excerpt-find-r1-warm/receipt.json";priorRaw,_=regular(prior)
assert hashlib.sha256(priorRaw).hexdigest()=="e51c685e8537e96ceafa71de6189e42aeee296c44aa9bc3fb4f7632d6a1561a2"
priorKey=json.loads(priorRaw)["storagePlan"]["workspace_lock_key"];assert pathlib.PurePosixPath(priorKey).name==priorKey
locks=[]
for p in [ROOT/".research-native.lock",pathlib.Path("/Users/m1/.local/state/mac-storage/locks")/wk,pathlib.Path("/Users/m1/.local/state/mac-storage/locks")/priorKey]:
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink()
 with p.open("rb") as f:fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(f.fileno(),fcntl.LOCK_UN)
 locks.append({"path":str(p),"free":True})
source=json.loads(base64.b64decode(byName["source-before.json"]["contentBase64"],validate=True))
assert len(source)==301
for rel,row in source.items():
 parts=pathlib.PurePosixPath(rel);assert not parts.is_absolute() and ".." not in parts.parts
 b,_=regular(ROOT/"heading-destination"/parts,8*1024**2);assert len(b)==row["size"] and hashlib.sha256(b).hexdigest()==row["sha256"]
assert not os.path.lexists(pathlib.Path("/Users/m1/caches/DerivedData/pinkha-next-255b921a-source-drop-review"))
# Closed-tree recheck includes every direct entry, original file identity and metadata.
for row in nodes:
 p=P/pathlib.PurePosixPath(row["relative"]);s=p.lstat()
 assert (s.st_dev,s.st_ino,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid,s.st_mtime_ns)==(row["device"],row["inode"],row["mode"],row["uid"],row["gid"],row["mtimeNs"])
 if row["type"]=="directory":assert sorted(x.name for x in p.iterdir())==row["children"]
 else:
  b,_=regular(p);assert len(b)==row["bytes"] and hashlib.sha256(b).hexdigest()==row["sha256"]
document={"schema":"pinkha-heading-cold-preflight-full-phase-read/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"phase":str(P),"source":dispatch["source"],"dispatch":dispatch,"dispatchBinding":bind(N/"controller-cold-r1-dispatch.json"),"dispatchRawBase64":base64.b64encode(dispatchBytes).decode(),"currentControllerNumericObservation":observation,"allCurrentControllerGroupAbsent":True,"locks":locks,"managedLeasePath":str(managed),"managedLeaseAbsent":True,"phaseNodes":nodes,"phaseNodeCount":len(nodes),"phaseFileCount":sum(x["type"]=="file" for x in nodes),"phaseLogicalBytes":total,"sourceInputsRehashed":301,"nativeDispatched":False,"grammarDispatched":False,"actualTestCounts":None,"reason":"Original unchanged resource admission refused an unquantified foreign managed reservation before managed lease/private source/resolve/test dispatch.","foreignOwnersAndReservationsUnchanged":True,"phaseAndOriginalsReadOnly":True,"absentPhaseMembers":absent,"processObservationNotSignalAuthority":True,"preflightQueryBoundary":"Original synchronous query progress is preserved completely; no invented individual PID identities. The exact original controller process group is freshly empty."}
raw=(json.dumps(document,sort_keys=True,separators=(",",":"))+"\n").encode();assert len(raw)<=48*1024**2
compressed=gzip.compress(raw,mtime=0);assert len(compressed)<=49*1024**2
signal.alarm(0)
print(json.dumps({"schema":"pinkha-heading-cold-preflight-full-phase-read-transport/1","rawBytes":len(raw),"rawSHA256":hashlib.sha256(raw).hexdigest(),"gzipBytes":len(compressed),"gzipSHA256":hashlib.sha256(compressed).hexdigest(),"gzipBase64":base64.b64encode(compressed).decode(),"phaseNodes":len(nodes),"phaseFiles":document["phaseFileCount"],"phaseLogicalBytes":total,"controllerPID":14387,"allCurrentControllerGroupAbsent":True,"allThreeLocksFree":True,"nativeDispatched":False},sort_keys=True))
