import pathlib,json,hashlib,ctypes,os,signal,socket,sys,stat,fcntl,datetime,resource,time,zlib,base64
P=pathlib.Path
assert sys.platform=="darwin" and socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
started=time.monotonic()
def timeout(sig,frame):raise TimeoutError("Root finite read-only observation60s")
signal.signal(signal.SIGALRM,timeout);signal.alarm(60)
lib=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True)
lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int]
lib.proc_listpids.restype=ctypes.c_int
def group(pgid):
 ctypes.set_errno(0);n=lib.proc_listpids(2,pgid,None,0)
 assert n>=0,(pgid,n,ctypes.get_errno())
 if n==0:return []
 size=max(n+4096,65536);assert size<=4*1024**2
 a=(ctypes.c_int*((size+3)//4))();ctypes.set_errno(0)
 got=lib.proc_listpids(2,pgid,a,ctypes.sizeof(a))
 assert 0<=got<ctypes.sizeof(a) and got%4==0,(pgid,got)
 return sorted({int(a[i]) for i in range(got//4) if a[i]>0})
def numeric_observation(pid,pgid):
 assert isinstance(pid,int) and pid>0 and isinstance(pgid,int) and pgid>0
 row={'numericPID':pid,'numericPGID':pgid,'observationOnly':True,'signalAuthority':False}
 for key,n,fn in [('pidProbe',pid,os.kill),('groupProbe',pgid,os.killpg)]:
  try:fn(n,0);row[key]='PRESENT_OR_REUSED'
  except ProcessLookupError:row[key]='ESRCH'
  except PermissionError:row[key]='EPERM'
 row['numericGroup']=group(pgid)
 return row
ROOT_PROOF=P("/Users/m1/builds/pinkha-next-255b921a/excerpt-find-native/root-complete-verification-r1.json")
expected="UNBOUND_ROOT_PROOF_SHA256"
before=ROOT_PROOF.lstat()
assert stat.S_ISREG(before.st_mode) and before.st_uid==501 and ROOT_PROOF.resolve()==ROOT_PROOF and before.st_size==int("UNBOUND_ROOT_PROOF_BYTES")
raw=ROOT_PROOF.read_bytes();assert hashlib.sha256(raw).hexdigest()==expected
v=json.loads(raw)
assert v["schema"]=="pinkha-root-excerpt-find-complete-verification/1" and v["status"]=="PASS_READ_ONLY_COMPONENT_CUSTODY"
assert v["source"]=="307b962d3c1e3dcd0543b8fdbd61b6147735f366" and v["publicLeaf"]=="58cc6aadcce0e2d7e10d0a923844b0520564a006"
assert v["allEntriesIncludingNested"]==5878 and v["allRegularEntriesIncludingNested"]==5866 and v["literalSymlinkEntries"]==12 and v["sourceGitBindings"]==298 and v["originalKitGitBindings"]==417 and v["originalContractGitBindings"]==6
assert v["actualNativePassed"]==10 and v["actualNativeFailed"]==0 and len(v["actualNativeMethods"])==10 and v["binaryFiles"]==38
assert [x["path"] for x in v["actualAppGrammarOnly"]]==["Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchExcerptFindView.swift","Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift"]
assert all(x["exitCode"]==0 and x["closureVerified"] is True for x in v["actualAppGrammarOnly"]) and v["fullAppTypecheckRuntimeDevice"]=="NOT_RUN"
assert not v["nativeReplay"] and not v["cacheMutation"] and not v["fetchCheckoutMerge"] and not v["ownGitActive"]
assert v["rootBefore"]==v["rootAfter"] and v["sourceBefore"]==v["sourceAfter"] and v["cacheBefore"]==v["cacheAfter"]
children=list(v["ownGitRetired"].values());assert len(children)==23
current=[]
for row in [{"pid":int("UNBOUND_ROOT_CONTROLLER_PID"),"pgid":int("UNBOUND_ROOT_CONTROLLER_PID")}]+children:
 if "retired" in row:assert row["retired"] and row["wait4ReapedExactOwnPID"] and row["exit"]==0 and not row["groupObservationAfterRetirement"]
 q=numeric_observation(row["pid"],row["pgid"])
 assert q["pidProbe"]==q["groupProbe"]=="ESRCH" and q["numericGroup"]==[]
 current.append(q)
locks=[]
assert len(v["locks"])==3
for row in v["locks"]:
 p=P(row["path"]);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and p.resolve()==p
 with p.open("rb") as handle:fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
 locks.append({"path":str(p),"exclusiveProbe":"FREE"})
after=ROOT_PROOF.lstat()
assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
assert hashlib.sha256(ROOT_PROOF.read_bytes()).hexdigest()==expected
assert time.monotonic()-started<60 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<=256*1024**2
out=ROOT_PROOF.with_name("root-complete-verification-r1-independent-closure.json")
proof={"schema":"pinkha-root-excerpt-find-complete-independent-closure/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"ACTUAL_ROOT_VERIFIER_CLOSED_AND_PROOF_EXACT","rootProof":{"path":str(ROOT_PROOF),"bytes":len(raw),"sha256":expected},"executedSourceSHA256":"d577c7fc2d4b3d68aae3d279a7f1533e83d89e89b1e9c4706173c65cf875b551","rootTransportSHA256":"UNBOUND_ROOT_TRANSPORT_SHA256","currentNumericObservations":current,"allCurrentNumericIdentitiesAbsent":True,"controller":int("UNBOUND_ROOT_CONTROLLER_PID"),"closedGitChildren":23,"locks":locks,"rootProofUnchanged":True,"observerPID":os.getpid(),"observerPGID":os.getpgrp(),"observerChildProcesses":0,"nonzeroSignals":False,"nativeReplay":False,"cacheMutation":False,"sourceMutation":False,"kernelSelfMaxRSSBytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"bounds":{"seconds":60,"memoryBytes":256*1024**2}}
data=(json.dumps(proof,indent=2,sort_keys=True)+"\n").encode()
with out.open("xb") as file:file.write(data)
signal.alarm(0)
packed=zlib.compress(raw);assert len(packed)<1024**2
print(json.dumps({"status":proof["status"],"rootProof":proof["rootProof"],"rootProofZlibBase64":base64.b64encode(packed).decode(),"closure":proof,"closureFile":{"path":str(out),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}}),flush=True)
