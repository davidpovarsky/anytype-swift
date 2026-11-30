import os, pathlib, stat, hashlib, json, time, signal
ROOT=pathlib.Path("/Users/m1/builds/pinkha-owner-release-native-environment-fixtures-20261130-1")
ITEMS=[
 ("receipt.json","4cc769439b995e714a1690d77ef49b36862433ad3b5409a333dadafefc0b63ae",6896),
 ("commands/release-native-environment-new5/original.log","88e79507912d33b83f2701d613d051073f909bfda9b05926ac2d9abd7b3410bb",1118),
 ("commands/release-native-environment-new5/result.json",None,None),
 ("commands/release-native-environment-new5/process-exit.json","b7976a780c0902e129c37016c6dad768a68be760b4a32e3bd9c55c3d5ac79b29",1313),
 ("source-before.json","2ebb99f9a432ff0258a786070cd61b6a1317e4c7dcdd7660cd01823fd0ddfce0",2977),
 ("source-after.json","2ebb99f9a432ff0258a786070cd61b6a1317e4c7dcdd7660cd01823fd0ddfce0",2977)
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
print(json.dumps({"schema":"pinkha-owner-release-environment5-original-six-read-v1",
 "status":"PASS_WHOLE_ORIGINALS_READ_ONLY","files":rows,"totalBytes":total,
 "elapsedSeconds":time.monotonic()-START,"children":0,"fileWrites":0},sort_keys=True),flush=True)
