import os,stat,json,hashlib,zlib,base64
from pathlib import Path
p=Path('/mnt/development/projects/evidence/pinkha-w1-original-history-signatures-20261128-attempt2/result.json')
expected_size=147853;expected_sha='5f47878a605e705fcb282d99b6e97a8f57e28f57467f14efbef75834d4cace03'
def ident(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
for a in p.parents:
 if not stat.S_ISDIR(a.lstat().st_mode):raise RuntimeError('physical source')
s=p.lstat()
if not stat.S_ISREG(s.st_mode) or s.st_size!=expected_size or s.st_nlink!=1:raise RuntimeError('receipt shape')
fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME);parts=[];n=0
try:
 if ident(os.fstat(fd))!=ident(s):raise RuntimeError('receipt race')
 while n<=expected_size:
  b=os.read(fd,min(65536,expected_size+1-n))
  if not b:break
  n+=len(b);parts.append(b)
 raw=b''.join(parts)
 if len(raw)!=expected_size or hashlib.sha256(raw).hexdigest()!=expected_sha:raise RuntimeError('whole receipt hash')
 if ident(os.fstat(fd))!=ident(s):raise RuntimeError('descriptor metadata')
finally:os.close(fd)
if ident(p.lstat())!=ident(s):raise RuntimeError('path metadata')
if not raw.isascii():raise RuntimeError('exact ASCII transport')
compressed=zlib.compress(raw,9);encoded=base64.b64encode(compressed).decode()
if len(encoded)>100000:raise RuntimeError('bounded transport output')
print(json.dumps({'status':'PASS_EXACT_PUBLIC_SIGNATURE_RECEIPT_READBACK','path':str(p),'bytes':len(raw),'sha256':expected_sha,'identity':ident(s),'directoryOwner':ident(p.parent.lstat())[:5],'zlibBytes':len(compressed),'zlibSHA256':hashlib.sha256(compressed).hexdigest(),'zlibBase64':encoded,'mutations':0},sort_keys=True))
