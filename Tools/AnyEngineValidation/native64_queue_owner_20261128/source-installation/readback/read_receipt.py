import hashlib,json,os,resource,stat
from pathlib import Path
resource.setrlimit(resource.RLIMIT_AS,(128*1024**2,128*1024**2))
resource.setrlimit(resource.RLIMIT_CPU,(3,3))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
p=Path('/mnt/development/projects/evidence/pinkha-n-native64-queue-preparation-20261128-attempt2/SOURCE_INSTALLATION_RESULT.json')
assert p.is_absolute() and p.resolve()==p and not p.is_symlink()
b=p.lstat()
def ident(x): return [getattr(x,k) for k in ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_blocks','st_atime_ns','st_mtime_ns','st_ctime_ns')]
before=ident(b)
assert stat.S_ISREG(b.st_mode) and stat.S_IMODE(b.st_mode)==0o600 and b.st_nlink==1 and b.st_size==16153
fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
try:
 assert ident(os.fstat(fd))==before
 raw=os.read(fd,16154)
 assert ident(os.fstat(fd))==before
finally: os.close(fd)
assert ident(p.lstat())==before and len(raw)==16153 and hashlib.sha256(raw).hexdigest()=='e2ad8ec5f47e06e902925bd73b49850550d27b993874b7bd80c958fef9fcc3ac'
print(json.dumps({'status':'PASS_EXACT_SOURCE_RECEIPT_READ_ONLY','path':str(p),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'identity':before,'raw':raw.decode('utf-8'),'targetOrSourceExecution':False},sort_keys=True))
