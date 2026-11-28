import os,sys,stat,time,json,hashlib,signal,resource,base64
from pathlib import Path
sys.dont_write_bytecode=True
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_CPU,(8,8))
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728))
started=time.monotonic()
def stop(*_):raise RuntimeError("bounded receipt read deadline")
signal.signal(signal.SIGALRM,stop);signal.alarm(10)
path=Path("/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt9/receipt.json")
ceiling=321992
expected="856fb3189a176103577c1ffb341c5e7196b4bb106e2cbbd6b2d718b320695e85"
if len(sys.argv)!=2 or sys.argv[1] not in ("0","1","2","3","4"):raise RuntimeError("exact five receipt slices only")
index=int(sys.argv[1]);start=index*65536;end=min(start+65536,ceiling)
def identity(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
parent=path.parent.lstat()
if not stat.S_ISDIR(parent.st_mode) or stat.S_IMODE(parent.st_mode) not in (0o700,0o2700) or parent.st_uid!=os.geteuid() or path.resolve()!=path:raise RuntimeError("owned physical receipt parent: "+json.dumps({"identity":identity(parent),"euid":os.geteuid(),"resolved":str(path.resolve())},sort_keys=True))
fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
try:
 before=os.fstat(fd)
 if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or before.st_size!=ceiling:raise RuntimeError("bounded regular receipt")
 chunks=[];count=0;digest=hashlib.sha256()
 while True:
  if time.monotonic()-started>=10:raise RuntimeError("receipt deadline")
  part=os.read(fd,min(65536,ceiling+1-count))
  if not part:break
  count+=len(part)
  if count>ceiling:raise RuntimeError("receipt ceiling")
  chunks.append(part);digest.update(part)
 after=os.fstat(fd)
 if count!=before.st_size or identity(before)!=identity(after) or identity(before)!=identity(path.lstat()) or identity(parent)!=identity(path.parent.lstat()):raise RuntimeError("receipt identity changed")
 body=b"".join(chunks)
 if digest.hexdigest()!=expected:raise RuntimeError("exact native9 receipt hash")
 part=body[start:end]
 print(json.dumps({"schema":"pinkha-e-native9-owned-receipt-chunk-v1","status":"PASS_READ_ONLY","path":str(path),"wholeBytes":count,"wholeSHA256":digest.hexdigest(),"identity":identity(before),"parentIdentity":identity(parent),"index":index,"start":start,"end":end,"chunkSHA256":hashlib.sha256(part).hexdigest(),"chunkBase64":base64.b64encode(part).decode("ascii"),"noAtime":True,"children":0,"targetWrites":0,"seconds":time.monotonic()-started},sort_keys=True),flush=True)
finally:os.close(fd)
signal.alarm(0)
