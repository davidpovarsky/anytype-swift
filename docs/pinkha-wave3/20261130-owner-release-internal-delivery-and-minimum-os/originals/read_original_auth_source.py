import os,stat,hashlib,json,time,signal,re
ITEMS=[
("/Users/m1/builds/_preflight/miniapps-owner-signing-20261125T222254Z/verified-source/audit_release_resources.py",18219,"7e32c559616e9525ab630ce2fde5924037323a679ec3e2c893f0274b3e2480da"),
("/Users/m1/builds/pinkha-apple-release-readonly-controls-20261130-1/main/apple-readonly-controller79770.py",13863,"79770ca8f986ac8be3961f36c8a2c2612fd7811cf28c727e7c6713db562d053b")]
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
start=time.monotonic();signal.alarm(15);rows=[];total=0
for path,size,sha in ITEMS:
 assert os.path.realpath(path)==path and size<=20000
 fd=os.open(path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0))
 try:
  a=os.fstat(fd)
  assert stat.S_ISREG(a.st_mode) and a.st_uid==501 and a.st_gid==20 and a.st_nlink==1 and a.st_size==size
  raw=b""
  while len(raw)<size:
   assert time.monotonic()-start<15
   chunk=os.read(fd,min(8192,size-len(raw)));assert chunk;raw+=chunk
  assert not os.read(fd,1)
  b=os.fstat(fd);c=os.lstat(path)
  assert all(getattr(a,k)==getattr(b,k)==getattr(c,k) for k in FIELDS)
 finally: os.close(fd)
 assert hashlib.sha256(raw).hexdigest()==sha
 assert not re.search(rb"-----BEGIN (?:EC |RSA |ENCRYPTED )?PRIVATE KEY-----\r?\n[A-Za-z0-9+/]{20,}",raw)
 total+=len(raw);assert total<=40000
 rows.append({"path":path,"bytes":len(raw),"sha256":sha,"gitBlob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),"metadata":{k:str(getattr(a,k)) for k in FIELDS},"source":raw.decode()})
signal.alarm(0)
print(json.dumps({"status":"PASS_EXACT_NONSECRET_SOURCE_ONLY","rows":rows,"totalBytes":total,"children":0,"AppleCalls":0,"credentialReads":0,"fileWrites":0,"seconds":time.monotonic()-start}),flush=True)
