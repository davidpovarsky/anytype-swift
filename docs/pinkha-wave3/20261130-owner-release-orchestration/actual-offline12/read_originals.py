import os, pathlib, stat, hashlib, json, time, signal
ROOT=pathlib.Path("/Users/m1/builds/pinkha-owner-release-offline-fixtures-20261130-1")
ITEMS=[
 ("receipt.json","dd1bdb1186fce1e9c31f7927548893dde6fb620fa0f29948e8532b3ef8dc0db1",7209),
 ("commands/release-boundary-new12/original.log","b14904d253bfdb0eba98d8097090be64c7d6b6e13b1b1295d036038a114fee54",2311),
 ("commands/release-boundary-new12/result.json",None,None),
 ("commands/release-boundary-new12/process-exit.json","69aca1de0887e17adf2cfd4dbacefe16e522d24b4ab040bb94b7025c3edc3f07",699),
 ("source-before.json","e6fab97db985af8fad960975575fecc2fd1ad2a8c2c725ed57687d8ada69a5f5",2471),
 ("source-after.json","e6fab97db985af8fad960975575fecc2fd1ad2a8c2c725ed57687d8ada69a5f5",2471)
]
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
START=time.monotonic()
signal.alarm(20)
rows=[];total=0
for name,expected,size in ITEMS:
 p=ROOT/name
 assert p.is_absolute() and p.resolve(strict=True)==p
 fd=os.open(p,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
 try:
  a=os.fstat(fd)
  assert stat.S_ISREG(a.st_mode) and a.st_uid==501 and a.st_gid==20 and a.st_nlink==1
  assert 0<=a.st_size<=65536 and total+a.st_size<=65536
  data=b""
  while len(data)<a.st_size:
   assert time.monotonic()-START<20
   chunk=os.read(fd,min(8192,a.st_size-len(data)))
   assert chunk
   data+=chunk
  assert not os.read(fd,1)
  b=os.fstat(fd);c=p.lstat()
  assert all(getattr(a,k)==getattr(b,k)==getattr(c,k) for k in FIELDS)
 finally: os.close(fd)
 digest=hashlib.sha256(data).hexdigest()
 assert expected is None or digest==expected
 assert size is None or len(data)==size
 total+=len(data)
 rows.append({"path":str(p),"relativePath":name,"bytes":len(data),"sha256":digest,
  "gitBlob":hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest(),
  "metadata":{k:getattr(a,k) for k in FIELDS},"body_utf8":data.decode("utf-8")})
assert len(rows)==6
signal.alarm(0)
print(json.dumps({"schema":"pinkha-owner-release-offline12-original-six-read-v1",
 "status":"PASS_WHOLE_ORIGINALS_READ_ONLY","files":rows,"totalBytes":total,
 "elapsedSeconds":time.monotonic()-START,"children":0,"fileWrites":0},sort_keys=True),flush=True)
