import os,stat,hashlib,json,time
from pathlib import Path
start=time.monotonic()
root=Path("/var/lib/pinkha-w1-structural-component-20261128-attempt1")
def read(name,expected_size,sha):
 p=root/name
 if p.resolve()!=p:raise RuntimeError("physical path")
 f=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
 try:
  s=os.fstat(f)
  def identity(v):return [str(getattr(v,k)) for k in ("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_atime_ns","st_mtime_ns","st_ctime_ns")]
  if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_size>32768 or (expected_size is not None and s.st_size!=expected_size):raise RuntimeError("bounded source")
  raw=os.read(f,s.st_size+1)
  if len(raw)!=s.st_size or hashlib.sha256(raw).hexdigest()!=sha or identity(s)!=identity(os.fstat(f)) or identity(s)!=identity(p.lstat()):raise RuntimeError("whole unchanged source")
  return {"path":str(p),"bytes":len(raw),"sha256":sha,"identityExact":identity(s),"raw":raw.decode("utf-8")}
 finally:os.close(f)
rows=[read("result.json",16150,"9c4af15a9d2343340d140851ebc880df802934860274b0ca14750b6f1bf95502"),read("terminal-candidate.json",1444,"2e74300784c5b2b0e3c1513615cd120918c735fa5ff5c802f8869cb8feaa558a"),read("commands/original-negative-control/original.log",None,"99db87cd76833cbb9417b62224e70defd762e8547305f307b7c1d79ab06d4639"),read("commands/candidate-fifteen-controls/original.log",None,"4bebb6f93111744d96ba067ca77486a4662cd0f0e0f27d205cc59018ab5682db")]
print(json.dumps({"status":"PASS_EXACT_ORIGINAL_COMPONENT_RECEIPT_AND_TEST_LOG_READ","children":0,"writes":0,"seconds":time.monotonic()-start,"files":rows},sort_keys=True))
