import os,stat,hashlib,json,resource,signal,zlib,base64
from pathlib import Path
resource.setrlimit(resource.RLIMIT_AS,(64*1024**2,64*1024**2))
resource.setrlimit(resource.RLIMIT_CPU,(10,10))
signal.alarm(15)
p=Path('/mnt/development/projects/evidence/pinkha-w1-original-acl-frontiers-20261128-attempt1/result.json')
def ident(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
assert os.geteuid()==0 and os.uname().nodename=='torah-social'
for d in [*reversed(p.parents)]:assert stat.S_ISDIR(d.lstat().st_mode)
a=ident(p.lstat());assert stat.S_ISREG(a[2]) and a[5]==1 and a[6]==183408
fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NOATIME)
try:
 assert ident(os.fstat(fd))==a
 parts=[];count=0
 while True:
  part=os.read(fd,65536)
  if not part:break
  parts.append(part);count+=len(part);assert count<=183408
 raw=b''.join(parts)
 assert len(raw)==183408 and hashlib.sha256(raw).hexdigest()=='019309f33abc46d1efa0d0081980d721e0b8ed64ae7768d6a8914d547e501140'
 assert ident(os.fstat(fd))==a==ident(p.lstat())
finally:os.close(fd)
compressed=zlib.compress(raw,9)
packet={'schema':'pinkha-whole-original-acl-frontier-receipt-read-v1','path':str(p),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'metadata':a,'metadataUnchanged':True,'compressedBytes':len(compressed),'compressedSHA256':hashlib.sha256(compressed).hexdigest(),'zlibBase64':base64.b64encode(compressed).decode()}
wire=json.dumps(packet,sort_keys=True)
assert len(wire)<=65536
print(wire)
