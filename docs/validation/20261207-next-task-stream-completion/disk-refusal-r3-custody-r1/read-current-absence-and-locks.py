import os,json,stat,hashlib,signal,socket,datetime,fcntl
from pathlib import Path
signal.alarm(12)
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
def stable(s):
 return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns,getattr(s,"st_birthtime",None),getattr(s,"st_flags",None))
def read(p,expected):
 p=Path(p);a=p.lstat()
 assert stat.S_ISREG(a.st_mode) and a.st_uid==501 and not p.is_symlink() and p.resolve()==p and a.st_size<=2*1024**2
 b=p.read_bytes();assert stable(a)==stable(p.lstat()) and hashlib.sha256(b).hexdigest()==expected
 return {"path":str(p),"bytes":len(b),"sha256":expected,"mode":stat.S_IMODE(a.st_mode)}
def absent(pid,group=False):
 try:(os.killpg if group else os.kill)(pid,0);return False
 except ProcessLookupError:return True
 except PermissionError:return False
row={"pid":16040,"pgid":16040,"pidAbsent":absent(16040),"groupAbsent":absent(16040,True),"signalsSent":False}
assert row["pidAbsent"] and row["groupAbsent"]
paths=[
 "/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r3",
 "/Users/m1/builds/pinkha-next-task-stream-completion-r3-255b921a",
 "/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r3-20261207-0655.json",
 "/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r3-20261207-0655-supervisor.json"
]
observed=[]
for path in paths:
 p=Path(path)
 try:p.lstat()
 except FileNotFoundError:observed.append({"path":path,"lstatAbsent":True})
 else:raise AssertionError("Expected true absence "+path)
expected=[
 ("/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r1-20261207-0400.json","164b43fcdc9eff15afbebc870e8c2d945a57446bf5198607bd6599219c7c4c47"),
 ("/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r1-20261207-0400-supervisor.json","67fe599b92b09e7259857705b9709aa8dd90983d1f1388c51b41c04c05489002"),
 ("/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r2/evidence/baseline-r2-20261207-0540/receipt.json","3fe51ada59f33a7a71814979f0a8b78d42e158571382f1f117cbd5159f16646e"),
 ("/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r2-20261207-0540-supervisor.json","250d5675e7f709546b1ddda6d5074c77f30ba05cab892b2efa7ae44651a1673e")
]
before=[read(p,h) for p,h in expected]
locks=[]
for name in ["pinkha-task-stream-255b921a-workspace.lock","pinkha-task-stream-255b921a-private-cache.lock","pinkha-task-stream-255b921a-native.lock"]:
 p=Path("/Users/m1/.local/state/mac-storage/locks")/name;fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  s=os.fstat(fd);assert stat.S_ISREG(s.st_mode) and s.st_uid==501
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append({"path":str(p),"free":True})
 finally:os.close(fd)
assert [read(p,h) for p,h in expected]==before
print(json.dumps({"schema":"pinkha.task-stream-bootstrap-refusal-independent-closure/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"readerPID":os.getpid(),"readerPGID":os.getpgrp(),"bootstrap":row,"trueAbsentPaths":observed,"oldRawEvidenceStable":before,"locks":locks,"controllerAndSupervisorNotCreated":True,"noMacWrites":True,"noNative":True,"signalsSent":False},sort_keys=True))
