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
ROOT=P("/Users/m1/builds/pinkha-next-255b921a")
receipt=ROOT/"evidence/intake-collected-source-study-controller-20261207/receipt.json"
before=receipt.lstat();assert stat.S_ISREG(before.st_mode) and before.st_uid==501 and receipt.resolve()==receipt and before.st_size<4*1024**2
raw=receipt.read_bytes();digest=hashlib.sha256(raw).hexdigest();assert digest=="93869e7353b623cc6b8c20c8bf67b3fe4c234bada12874ee6ec5d3aa3c8af317"
v=json.loads(raw);assert v["status"]=="QUALIFIED_SOURCE_NORMAL_PUSHED" and v["allActualChildrenClosedAtReturn"] and not v["nativeReplay"]
assert v["publication"]["head"]=="ccd2948038b16edef7224e112a94383348968c9c" and v["publication"]["statusRecords"]==19
assert len(v["steps"])==231
assert v["sourceSHA256"]=="ac01461a5a1e52ac5f41551fa6556da49f3e96a530e624eb0bc16a8b398e7e1d"
assert len(v["publication"]["publications"])==1
publication=v["publication"]["publications"][0]
assert publication["head"]=="ccd2948038b16edef7224e112a94383348968c9c"
assert publication["previousHead"]=="ea0e5a6933b84704b931cc100fdf966cc6fe8d07"
assert publication["merge"]=="0a5efb2e8633c69cf4aa8d452ef6833d9ed663da"
assert publication["source"]=="22302a3bc44717d13f1d65f14658fd886d0a40a8"
assert publication["leaf"]=="d0d6ccbd6e7241f1d77798cea1d9ec956fc37ebc"
assert publication["normalPush"] and publication["preexistingStatusUnchanged"] and not publication["nativeReplay"]
assert publication["proofSHA256"]=="9fda393fadbd882fa44b4f406eb3df0e75088ce2ae0fb8a175340a6896dcd9eb"
assert publication["receiptSHA256"]=="cb831a521f47909eb1ca829857d05a457e86548476da62b70009f4e304668ce9"
refs=v["repositoryRefPreservation"]
authorized={"HEAD","refs/heads/codex/chatgpt-wave15-next-qualified-cohort-20261205","refs/remotes/origin/codex/chatgpt-wave15-next-qualified-cohort-20261205"}
assert refs["allOtherRefsUnchanged"] and set(refs["authorizedChangedRefs"])==authorized and len(refs["authorizedChangedRefs"])==3
assert set(refs["before"])==set(refs["after"]) and authorized<=set(refs["before"])
assert all(refs["before"][k]=="ea0e5a6933b84704b931cc100fdf966cc6fe8d07" and refs["after"][k]=="ccd2948038b16edef7224e112a94383348968c9c" for k in authorized)
assert all(refs["after"][k]==value for k,value in refs["before"].items() if k not in authorized)
# These Git outcomes belong to the hash-bound completed intake; this observer starts no Git process.
historicalGit={"scope":"IMMUTABLE_INTAKE_RECEIPT_NOT_FRESH_GIT_PROBE","head":v["publication"]["head"],"statusRecords":v["publication"]["statusRecords"],"normalPush":publication["normalPush"],"repositoryRefPreservation":refs,"publications":v["publication"]["publications"]}
current=[]
for row in [{"pid":85384,"pgid":85384}]+v["steps"]:
 if "closure" in row:
  c=row["closure"];f=row["finalObservation"]
  assert c["reaped"] and c["exit"]==0 and c["pidState"]==c["groupState"]=="ESRCH"
  assert f["reaped"] and f["exit"]==0 and f["pidState"]==f["groupState"]=="ESRCH"
 q=numeric_observation(row["pid"],row["pgid"]);assert q["pidProbe"]==q["groupProbe"]=="ESRCH" and not q["numericGroup"];current.append(q)
lease=P("/Users/m1/.local/state/mac-storage/leases/pinkha-next-root-collected-source-study-intake-255b921a-r1.json")
lr=lease.read_bytes();lv=json.loads(lr)
assert lv["agent_id"]=="agent-47d24eb4e77347f6a89ad79ed46edd17" and lv["conversation_id"]=="conv-255b921ab603498188a57fe1ea49dfdb"
assert lv["pid"]==85384 and lv["state"]=="finished" and lv["closure_state"]=="verified" and lv["exit_code"]==0 and len(lv["children"])==231
assert [(x["pid"],x["pgid"],x["label"]) for x in lv["children"]]==[(x["pid"],x["pgid"],x["label"]) for x in v["steps"]]
with (ROOT/".root-intake.lock").open("rb") as f:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
repo=ROOT/"color-cohort";pins={}
for name in ["Modules/AnytypeCore/Package.resolved","Tools/OriginalQuickCaptureStorageValidation/Package.resolved","evidence/bounded-context-root-verification-20261206.json"]:
 p=repo/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and p.resolve()==p
 b=p.read_bytes();dh=hashlib.sha256(b).hexdigest()
 assert dh==("630407dd2075290f0aecb272c4c5493f85c65b40e90912feb71428bc8ec03a94" if name.startswith("evidence/") else "2f954cde7171de1a6db214e26feda761e986ac0e07b39f9ec2809a99dc30cbfd")
 pins[name]={"bytes":len(b),"sha256":dh}
currentRootProofs={}
for name,expected in [("source-study-native/root-complete-verification-r1.json","9fda393fadbd882fa44b4f406eb3df0e75088ce2ae0fb8a175340a6896dcd9eb"),("source-study-native/root-complete-verification-r1-independent-closure.json","37dbd29ac9a5ea481683ee560c8b88b536fb0e2b3e521caef580e12f7a289a0e")]:
 p=ROOT/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and p.resolve()==p and not p.is_symlink()
 b=p.read_bytes();dh=hashlib.sha256(b).hexdigest();assert dh==expected
 currentRootProofs[name]={"bytes":len(b),"sha256":dh}
after=receipt.lstat();assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
assert hashlib.sha256(receipt.read_bytes()).hexdigest()==digest
assert time.monotonic()-started<60 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<=256*1024**2
proof={"schema":"pinkha-root-study-intake-independent-closure/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"ACTUAL_INTAKE_FINITE_PHASE_CLOSED","receipt":{"path":str(receipt),"bytes":len(raw),"sha256":digest},"publication":v["publication"],"currentNumericObservations":current,"controller":85384,"ownedChildrenClosed":231,"lease":{"path":str(lease),"bytes":len(lr),"sha256":hashlib.sha256(lr).hexdigest(),"state":lv["state"],"closure_state":lv["closure_state"],"finished":lv["finished"]},"rootIntakeLock":"FREE","pinsAndUntrackedRootProof":pins,"currentRootVerificationProofs":currentRootProofs,"historicalGitOutcomes":historicalGit,"freshGitProbe":False,"allObservedAbsent":True,"nativeReplay":False,"signalsSent":False,"sourceMutation":False,"observerPID":os.getpid(),"observerPGID":os.getpgrp(),"observerChildren":0}
out=ROOT/"evidence/source-study-root-intake-independent-closure-r1.json"
data=(json.dumps(proof,indent=2,sort_keys=True)+"\n").encode()
with out.open("xb") as f:f.write(data)
packed=zlib.compress(raw);assert len(packed)<1024**2;signal.alarm(0)
print(json.dumps({"status":proof["status"],"intakeReceiptZlibBase64":base64.b64encode(packed).decode(),"closure":proof,"closureFile":{"path":str(out),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}}),flush=True)
