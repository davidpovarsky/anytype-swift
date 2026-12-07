import pathlib,json,hashlib,ctypes,os,signal,socket,sys,stat,fcntl,datetime,resource,time,zlib,base64
P=pathlib.Path
EXPECTED=json.loads('{"bound":true,"controllerPID":9994,"intakeReceiptSHA256":"c54c314f4905bd94540bde5a8932a70513fb74270bc83d6676042f1ea99f848c","merge":"edd76648da27a5414245ee45510a666a796de00e","ownedChildCount":379,"publicationReceiptSHA256":"b2ccb4f8f3d224a76c1abb94b71353330cc8e24766b6393832e364dc02958d5d","qualifiedHead":"cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011"}')
assert EXPECTED["bound"] is True, "Inert source-only observer: actual completed intake bindings and Root grant required."
assert all(isinstance(EXPECTED[k],str) and len(EXPECTED[k])==n and set(EXPECTED[k])<=set("0123456789abcdef") for k,n in [("intakeReceiptSHA256",64),("qualifiedHead",40),("merge",40),("publicationReceiptSHA256",64)])
assert type(EXPECTED["controllerPID"]) is int and EXPECTED["controllerPID"]>0 and type(EXPECTED["ownedChildCount"]) is int and EXPECTED["ownedChildCount"]>0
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
receipt=ROOT/"evidence/intake-pdf-long-numbered-root-footnote-controller-20261207/receipt.json"
before=receipt.lstat();assert stat.S_ISREG(before.st_mode) and before.st_uid==501 and receipt.resolve()==receipt and before.st_size<4*1024**2
raw=receipt.read_bytes();digest=hashlib.sha256(raw).hexdigest();assert digest==EXPECTED["intakeReceiptSHA256"]
v=json.loads(raw);assert v["status"]=="QUALIFIED_SOURCE_NORMAL_PUSHED" and v["allActualChildrenClosedAtReturn"] and not v["nativeReplay"]
assert v["publication"]["head"]==EXPECTED["qualifiedHead"] and v["publication"]["statusRecords"]==19
assert len(v["steps"])==EXPECTED["ownedChildCount"]
assert v["sourceSHA256"]=="0e489044da97c5c84f3706e9777cf03e35b6be90a2df948c374fc16d598aaf3f"
assert len(v["publication"]["publications"])==1
publication=v["publication"]["publications"][0]
assert publication["head"]==EXPECTED["qualifiedHead"]
assert publication["previousHead"]=="ccd2948038b16edef7224e112a94383348968c9c"
assert publication["merge"]==EXPECTED["merge"]
assert publication["source"]=="dd3724011258f5a8a748fee179ef511d71ecee02"
assert publication["leaf"]=="f9b6af47f05618b27f53a2c34629f8e6bf3f1eb9"
assert publication["normalPush"] and publication["preexistingStatusUnchanged"] and not publication["nativeReplay"]
assert publication["proofSHA256"]=="e7cb45f62bd50176d39411b27bf5e9954ae513cde964f4114a8e8c6439d13465"
assert publication["receiptSHA256"]==EXPECTED["publicationReceiptSHA256"]
refs=v["repositoryRefPreservation"]
authorized={"HEAD","refs/heads/codex/chatgpt-wave15-next-qualified-cohort-20261205","refs/remotes/origin/codex/chatgpt-wave15-next-qualified-cohort-20261205"}
assert refs["allOtherRefsUnchanged"] and set(refs["authorizedChangedRefs"])==authorized and len(refs["authorizedChangedRefs"])==3
assert set(refs["before"])==set(refs["after"]) and authorized<=set(refs["before"])
assert all(refs["before"][k]=="ccd2948038b16edef7224e112a94383348968c9c" and refs["after"][k]==EXPECTED["qualifiedHead"] for k in authorized)
assert all(refs["after"][k]==value for k,value in refs["before"].items() if k not in authorized)
# These Git outcomes belong to the hash-bound completed intake; this observer starts no Git process.
historicalGit={"scope":"IMMUTABLE_INTAKE_RECEIPT_NOT_FRESH_GIT_PROBE","head":v["publication"]["head"],"statusRecords":v["publication"]["statusRecords"],"normalPush":publication["normalPush"],"repositoryRefPreservation":refs,"publications":v["publication"]["publications"]}
current=[]
for row in [{"pid":EXPECTED["controllerPID"],"pgid":EXPECTED["controllerPID"]}]+v["steps"]:
 if "closure" in row:
  c=row["closure"];f=row["finalObservation"]
  assert c["reaped"] and c["exit"]==0 and c["pidState"]==c["groupState"]=="ESRCH"
  assert f["reaped"] and f["exit"]==0 and f["pidState"]==f["groupState"]=="ESRCH"
 q=numeric_observation(row["pid"],row["pgid"]);assert q["pidProbe"]==q["groupProbe"]=="ESRCH" and not q["numericGroup"];current.append(q)
lease=P("/Users/m1/.local/state/mac-storage/leases/pinkha-next-root-pdf-long-numbered-root-footnote-intake-255b921a-r1.json")
lr=lease.read_bytes();lv=json.loads(lr)
assert lv["agent_id"]=="agent-47d24eb4e77347f6a89ad79ed46edd17" and lv["conversation_id"]=="conv-255b921ab603498188a57fe1ea49dfdb"
assert lv["pid"]==EXPECTED["controllerPID"] and lv["state"]=="finished" and lv["closure_state"]=="verified" and lv["exit_code"]==0 and len(lv["children"])==EXPECTED["ownedChildCount"]
assert [(x["pid"],x["pgid"],x["label"]) for x in lv["children"]]==[(x["pid"],x["pgid"],x["label"]) for x in v["steps"]]
with (ROOT/".root-intake.lock").open("rb") as f:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
repo=ROOT/"color-cohort";pins={}
for name in ["Modules/AnytypeCore/Package.resolved","Tools/OriginalQuickCaptureStorageValidation/Package.resolved","evidence/bounded-context-root-verification-20261206.json"]:
 p=repo/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and p.resolve()==p
 b=p.read_bytes();dh=hashlib.sha256(b).hexdigest()
 assert dh==("630407dd2075290f0aecb272c4c5493f85c65b40e90912feb71428bc8ec03a94" if name.startswith("evidence/") else "2f954cde7171de1a6db214e26feda761e986ac0e07b39f9ec2809a99dc30cbfd")
 pins[name]={"bytes":len(b),"sha256":dh}
currentRootProofs={}
for name,expected in [("evidence/pdf-numbered-root-intake-bootstrap-r1-20261207/root-complete-delivery-and-product-review-r1.json","e7cb45f62bd50176d39411b27bf5e9954ae513cde964f4114a8e8c6439d13465")]:
 p=ROOT/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and p.resolve()==p and not p.is_symlink()
 b=p.read_bytes();dh=hashlib.sha256(b).hexdigest();assert dh==expected
 currentRootProofs[name]={"bytes":len(b),"sha256":dh}
after=receipt.lstat();assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
assert hashlib.sha256(receipt.read_bytes()).hexdigest()==digest
assert time.monotonic()-started<60 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<=256*1024**2
proof={"schema":"pinkha-root-pdf-numbered-intake-independent-closure/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"ACTUAL_INTAKE_FINITE_PHASE_CLOSED","receipt":{"path":str(receipt),"bytes":len(raw),"sha256":digest},"publication":v["publication"],"currentNumericObservations":current,"controller":EXPECTED["controllerPID"],"ownedChildrenClosed":EXPECTED["ownedChildCount"],"lease":{"path":str(lease),"bytes":len(lr),"sha256":hashlib.sha256(lr).hexdigest(),"state":lv["state"],"closure_state":lv["closure_state"],"finished":lv["finished"]},"rootIntakeLock":"FREE","pinsAndUntrackedRootProof":pins,"currentRootVerificationProofs":currentRootProofs,"historicalGitOutcomes":historicalGit,"freshGitProbe":False,"allObservedAbsent":True,"nativeReplay":False,"signalsSent":False,"sourceMutation":False,"observerPID":os.getpid(),"observerPGID":os.getpgrp(),"observerChildren":0}
out=ROOT/"evidence/pdf-numbered-root-intake-independent-closure-r1.json"
data=(json.dumps(proof,indent=2,sort_keys=True)+"\n").encode()
with out.open("xb") as f:f.write(data)
packed=zlib.compress(raw);assert len(packed)<1024**2;signal.alarm(0)
print(json.dumps({"status":proof["status"],"intakeReceiptZlibBase64":base64.b64encode(packed).decode(),"closure":proof,"closureFile":{"path":str(out),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}}),flush=True)
