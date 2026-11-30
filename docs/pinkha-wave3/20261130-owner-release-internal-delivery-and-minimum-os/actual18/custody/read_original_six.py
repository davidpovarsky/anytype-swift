import os, pathlib, stat, hashlib, json, time, signal
ROOT=pathlib.Path("/Users/m1/builds/pinkha-owner-release-post-upload-minimum-os-fixtures-20261130-1")
ITEMS=[
 ("receipt.json","ec7033f5fa1c666bf97e54bbc8b431223d6a5859a1b8472340ff1e4d514c5701",15354),
 ("commands/release-post-upload-minimum-new18/original.log","9ee086c213bd9a7123a2f8a9ef2600006335ed6106aff2aca45f300de564b359",3542),
 ("commands/release-post-upload-minimum-new18/result.json",None,None),
 ("commands/release-post-upload-minimum-new18/process-exit.json","79776bf417a6ad558eed9e95bd6915480b5ad84857ab556008bc460a6a094394",2891),
 ("source-before.json","9dba1aeecbfe26225b5633873c12eb6573695d6e891385be6bbcffbe9bb1ee23",4491),
 ("source-after.json","9dba1aeecbfe26225b5633873c12eb6573695d6e891385be6bbcffbe9bb1ee23",4491)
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
print(json.dumps({"schema":"pinkha-owner-release-combined18-original-six-read-v1",
 "status":"PASS_WHOLE_ORIGINALS_READ_ONLY","files":rows,"totalBytes":total,
 "elapsedSeconds":time.monotonic()-START,"children":0,"fileWrites":0},sort_keys=True),flush=True)
