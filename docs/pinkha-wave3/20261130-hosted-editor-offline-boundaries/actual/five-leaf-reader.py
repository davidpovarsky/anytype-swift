import os,sys,json,time,hashlib,stat,signal
sys.dont_write_bytecode=True
signal.signal(signal.SIGALRM,lambda *_: (_ for _ in ()).throw(TimeoutError("reader deadline")))
signal.alarm(15)
started=time.monotonic()
root="/Users/m1/builds/pinkha-hosted-editor-offline-boundaries-20261130-1"
expected=json.loads("[{\"path\":\"/Users/m1/builds/pinkha-hosted-editor-offline-boundaries-20261130-1/receipt.json\",\"bytes\":12150,\"sha256\":\"39a1b3d6ee8d8e23a33e759b8d51f551b32be6d229ba739e3ca72544bcd0643e\"},{\"path\":\"/Users/m1/builds/pinkha-hosted-editor-offline-boundaries-20261130-1/commands/hosted-editor-new-eleven-boundaries/original.log\",\"bytes\":2135,\"sha256\":\"5ce5a4787b148bc3c63fe1dea36e366fdf475a363aad6f02e8aac9b98297a616\"},{\"path\":\"/Users/m1/builds/pinkha-hosted-editor-offline-boundaries-20261130-1/commands/hosted-editor-new-eleven-boundaries/process-exit.json\",\"sha256\":\"2ee806ad8a0f7624434e32b6f70402d8269368517fc75ae28fc097389993936e\",\"bytes\":800},{\"path\":\"/Users/m1/builds/pinkha-hosted-editor-offline-boundaries-20261130-1/source-before.json\",\"bytes\":9519,\"sha256\":\"7f83da2774597b3fa796a1ef7a3d7650fe03ac059f772d9cfb6e4513ff3b8ba9\"},{\"path\":\"/Users/m1/builds/pinkha-hosted-editor-offline-boundaries-20261130-1/source-after.json\",\"bytes\":9519,\"sha256\":\"7f83da2774597b3fa796a1ef7a3d7650fe03ac059f772d9cfb6e4513ff3b8ba9\"}]")
if os.getuid()!=501: raise RuntimeError("wrong user")
if len(expected)!=5 or sum(x["bytes"] for x in expected)>65536: raise RuntimeError("reader bounds")
rows=[]
for x in expected:
 p=x["path"]
 if not p.startswith(root+"/") or os.path.realpath(p)!=p: raise RuntimeError("path identity")
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  before=os.fstat(fd)
  if not stat.S_ISREG(before.st_mode) or before.st_size!=x["bytes"]: raise RuntimeError("file identity")
  with os.fdopen(fd,"rb",closefd=False) as f: raw=f.read(x["bytes"]+1)
  after=os.fstat(fd)
  if len(raw)!=x["bytes"] or hashlib.sha256(raw).hexdigest()!=x["sha256"]: raise RuntimeError("whole hash")
  fields=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
  if any(getattr(before,k)!=getattr(after,k) for k in fields): raise RuntimeError("read changed source")
  rows.append({"path":p,"bytes":len(raw),"sha256":x["sha256"],"stat":{k:getattr(before,k) for k in fields},"wholeText":raw.decode("utf-8")})
 finally: os.close(fd)
print(json.dumps({"schema":"pinkha-editor11-original-five-leaf-read-v1","status":"PASS_WHOLE_ORIGINAL_READ","childrenStarted":0,"filesWritten":0,"elapsedSeconds":time.monotonic()-started,"rows":rows},ensure_ascii=False))
