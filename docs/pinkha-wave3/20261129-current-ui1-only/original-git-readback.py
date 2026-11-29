import os,stat,hashlib,json,ast,pathlib,selectors,subprocess,signal,time,shutil,base64,traceback
ROOT=pathlib.Path("/var/lib/pinkha-any-swift9-6f-failure-intake-20261129-1")
EXPECTED_GIT="dce4d760c0fcfebcaca11678aa190dfbd8449957"
EXPECTED_SHA="39b3086da02b470fe3a3a84a7c112db8c963daa30674f4da1a4533037a361c4e"
FLOOR=640*1024**2
def original(path,limit):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME)
 try:
  a=os.fstat(fd);d=os.read(fd,limit+1);b=os.fstat(fd);assert a==b and len(d)==a.st_size and len(d)<=limit and stat.S_ISREG(a.st_mode)
 finally:os.close(fd)
 return d
def put(name,value):
 d=(json.dumps(value,sort_keys=True,separators=(",",":"))+"\n").encode()
 fd=os.open(ROOT/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,"wb") as f:f.write(d);f.flush();os.fsync(f.fileno())
 assert original(ROOT/name,65536)==d
 return {"path":str(ROOT/name),"bytes":len(d),"sha256":hashlib.sha256(d).hexdigest()}
free=shutil.disk_usage(ROOT).free
print(json.dumps({"phase":"ADMISSION","freeBytes":free,"required":FLOOR+2*1024**2}),flush=True)
assert free>=FLOOR+2*1024**2
source=original(ROOT/"owner.original.py",63344)
assert hashlib.sha256(source).hexdigest()=="73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a"
nodes=[n for n in ast.parse(source).body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in {"require","error","Commands"}]
assert len(nodes)==3
ns={"Path":pathlib.Path,"os":os,"time":time,"signal":signal,"subprocess":subprocess}
exec(compile(ast.Module(body=nodes,type_ignores=[]),"<authenticated-original-owner>","exec"),ns)
cmd=ns["Commands"].__new__(ns["Commands"])
argv=["/usr/sbin/runuser","-u","ubuntu","--","/usr/local/bin/gh","api","repos/davidpovarsky/anytype-swift/git/blobs/"+EXPECTED_GIT]
r={"schema":"pinkha-original-git-binary-readback-v1","status":"FAIL","argv":argv,"cleanupErrors":[],"termination":[],"networkCap":2097152,"seconds":30,"ownerSHA256":hashlib.sha256(source).hexdigest()}
start=time.monotonic();p=None;out=bytearray();err=bytearray()
try:
 r["control"]=put("git-readback-control.original.json",{"source":original(pathlib.Path(__file__),65536).decode()})
 p=subprocess.Popen(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True,cwd="/var/lib",env=dict(os.environ))
 r.update(pid=p.pid,pgid=p.pid)
 r["start"]=put("git-readback-start.original.json",r)
 sel=selectors.DefaultSelector()
 for f,k in [(p.stdout,"stdout"),(p.stderr,"stderr")]:os.set_blocking(f.fileno(),False);sel.register(f,selectors.EVENT_READ,k)
 while sel.get_map():
  assert time.monotonic()-start<30 and shutil.disk_usage(ROOT).free>=FLOOR
  for key,_ in sel.select(.1):
   part=os.read(key.fileobj.fileno(),65536)
   if not part:sel.unregister(key.fileobj);key.fileobj.close();continue
   (out if key.data=="stdout" else err).extend(part)
   assert len(out)+len(err)<=2097152 and len(err)<=65536
 sel.close();r["exitCode"]=p.wait(timeout=1);r["group"]=cmd._observe_exited_group(p.pid)
 assert r["exitCode"]==0 and r["group"]["status"]=="ABSENT_ESRCH"
 value=json.loads(out);assert value["encoding"]=="base64" and value["sha"]==EXPECTED_GIT and value["size"]==761424
 body=base64.b64decode("".join(value["content"].split()),validate=True)
 assert len(body)==761424 and hashlib.sha256(body).hexdigest()==EXPECTED_SHA
 assert hashlib.sha1(b"blob 761424\0"+body).hexdigest()==EXPECTED_GIT
 assert body==original(ROOT/"artifact.original.zip",761424)
 r.update(status="PASS",bytes=len(body),sha256=EXPECTED_SHA,gitBlob=EXPECTED_GIT,wholeOriginalArchiveEqual=True)
except BaseException as e:
 r["error"]={"type":type(e).__name__,"message":str(e),"trace":traceback.format_exc()}
 if p is not None and p.poll() is None:
  try:cmd._terminate_owned_process(p,r)
  except BaseException as x:r["cleanupErrors"].append(str(x))
 if p is not None and "group" not in r:
  try:p.wait(timeout=1);r["group"]=cmd._observe_exited_group(p.pid)
  except BaseException as x:r["cleanupErrors"].append(str(x))
finally:
 r.update(durationSeconds=time.monotonic()-start,stdoutBytes=len(out),stdoutSHA256=hashlib.sha256(out).hexdigest(),stderrBytes=len(err),stderrSHA256=hashlib.sha256(err).hexdigest(),stderrOriginal=err.decode(errors="replace"))
 r["receipt"]=put("git-archive-readback.original.json",r)
 print(json.dumps(r),flush=True)
