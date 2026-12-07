import os,sys,stat,socket,signal,time,resource,hashlib,json,datetime,fcntl,traceback
from pathlib import Path
signal.alarm(20)
START=time.monotonic()
LIMIT=256*1024**2
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
P=Path("/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r3/evidence/baseline-r3-20261207-0810")
A=P/"complete-phase.tar.gz";EXPECTED_SHA="d272e3579af6956d736ca4594f043dfa77a7e9a6701c19cac43324f1535e0cc7";EXPECTED_BYTES=57218805
def stable(s):
 return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns,getattr(s,"st_birthtime",None),getattr(s,"st_flags",None))
def bound(p,h):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink() and p.resolve()==p and a.st_uid==501 and a.st_size<=2*1024**2
 b=p.read_bytes();assert stable(a)==stable(p.lstat()) and hashlib.sha256(b).hexdigest()==h
 return b
proof={"schema":"pinkha.task-stream-exact-original-failure-archive-stream/1","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"readerPID":os.getpid(),"readerPGID":os.getpgrp(),"nativeInvocations":0,"sourceMutation":False,"cacheMutation":False,"signalsSent":False}
leases=[
("/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r3-20261207-0810.json","7390a50fce285a583d27cbff75e7e2370ca9c87eccba1578f767ccc5239ccf9d"),
("/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r3-20261207-0810-supervisor.json","cc2aad0ad491367466daf0ac54905e106d4d6580d2a9f3682227a3ab9d347f60"),
("/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r1-20261207-0400-supervisor.json","67fe599b92b09e7259857705b9709aa8dd90983d1f1388c51b41c04c05489002")]
locks=[];code=1
try:
 receipt=json.loads(bound(P/"receipt.json","b751e092e448996fe8a0e9c276a54f80c502c726c9d17e899c18c26b9b0bafa5"))
 manifest=bound(P/"complete-manifest.json","4ca788cc39197b6a0b6bb75f84015b76a0800dc3f23529731ae8ea054f58194e")
 assert receipt["resolveExit"]==0 and receipt["tests_run"]==0 and receipt["nativeDispatched"] is False and receipt["custodyComplete"] is True and receipt["priorFailureStable"] is True
 for p,h in leases:bound(p,h)
 observations=[]
 for pid in (48282,48289,48290,48291,48292,48293,48294,48295,48296,48297,48298,50990):
  row={"pid":pid,"pgid":pid}
  for k,fn in (("pidAbsent",os.kill),("groupAbsent",os.killpg)):
   try:fn(pid,0);row[k]=False
   except ProcessLookupError:row[k]=True
  assert row["pidAbsent"] and row["groupAbsent"];observations.append(row)
 for name in ("pinkha-task-stream-255b921a-workspace.lock","pinkha-task-stream-255b921a-private-cache.lock","pinkha-task-stream-255b921a-native.lock"):
  p=Path("/Users/m1/.local/state/mac-storage/locks")/name;fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW);locks.append(fd)
  s=os.fstat(fd);assert stat.S_ISREG(s.st_mode) and s.st_uid==501;fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
 a=A.lstat();assert stat.S_ISREG(a.st_mode) and not A.is_symlink() and A.resolve()==A and a.st_uid==501 and a.st_size==EXPECTED_BYTES
 fd=os.open(A,os.O_RDONLY|os.O_NOFOLLOW);count=0;digest=hashlib.sha256()
 with os.fdopen(fd,"rb") as f:
  assert stable(os.fstat(f.fileno()))==stable(a)
  for chunk in iter(lambda:f.read(65536),b""):
   assert time.monotonic()-START<20 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<=LIMIT
   sys.stdout.buffer.write(chunk);digest.update(chunk);count+=len(chunk);assert count<=EXPECTED_BYTES
  assert stable(os.fstat(f.fileno()))==stable(a)
 sys.stdout.buffer.flush()
 assert count==EXPECTED_BYTES and digest.hexdigest()==EXPECTED_SHA and stable(A.lstat())==stable(a)
 bound(P/"receipt.json","b751e092e448996fe8a0e9c276a54f80c502c726c9d17e899c18c26b9b0bafa5")
 assert bound(P/"complete-manifest.json","4ca788cc39197b6a0b6bb75f84015b76a0800dc3f23529731ae8ea054f58194e")==manifest
 for p,h in leases:bound(p,h)
 proof.update(status="EXACT_ORIGINAL_FAILURE_ARCHIVE_STREAMED",archive={"path":str(A),"bytes":count,"sha256":digest.hexdigest(),"mode":stat.S_IMODE(a.st_mode),"uid":a.st_uid,"gid":a.st_gid,"mtime_ns":a.st_mtime_ns},processes=observations,locksFree=3,oldRaw67feUnchanged=True,originalStableBeforeAfter=True)
 code=0
except BaseException as error:proof.update(status="ARCHIVE_READ_FAILED",error=repr(error),traceback=traceback.format_exc())
finally:
 for fd in reversed(locks):os.close(fd)
 signal.alarm(0);proof.update(finished=datetime.datetime.now(datetime.timezone.utc).isoformat(),kernelSelfMaxRSSBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,exit=code)
 sys.stderr.write(json.dumps(proof,sort_keys=True)+"\n");sys.stderr.flush()
sys.exit(code)
