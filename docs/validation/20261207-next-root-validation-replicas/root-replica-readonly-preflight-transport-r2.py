import pathlib,json,hashlib,base64,subprocess,os,signal,time,datetime,traceback
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
files={"root-owned-replica-readonly-preflight-r2.py":("root-owned-replica-readonly-preflight-r2.py","6865a386bba8e4a6a396eb2de41352433f3ee4a29eee32f3d5868e23befdef3a"),"primary-archive-proof.json":("root-replica-retirement-primary-archive-proof-r1.json","8b272c04ef29442e628415ae0454bcbf34e03f9993f3f61a044c675ae42f5f9b")}
payload={}
for name,(local,expected) in files.items():
 data=(B/local).read_bytes();assert hashlib.sha256(data).hexdigest()==expected
 payload[name]={"base64":base64.b64encode(data).decode(),"sha256":expected,"bytes":len(data)}
bootstrap=r'''import base64,hashlib,json,pathlib,os,socket,sys,signal
signal.alarm(20)
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
base=pathlib.Path("/Users/m1/builds/pinkha-next-root-cache-restore-255b921a")
assert base.is_dir() and base.resolve()==base and base.stat().st_uid==501
root=base/"replica-retirement-preflight-r2-20261207";assert not root.exists()
root.parent.mkdir(exist_ok=True)
assert root.parent.resolve()==root.parent and root.parent.stat().st_uid==501
root.mkdir(mode=0o700);data=json.loads(PAYLOAD)
for name,row in data.items():
 assert "/" not in name
 b=base64.b64decode(row["base64"],validate=True)
 assert len(b)==row["bytes"] and hashlib.sha256(b).hexdigest()==row["sha256"]
 with (root/name).open("xb") as f:f.write(b)
 assert hashlib.sha256((root/name).read_bytes()).hexdigest()==row["sha256"]
source=root/"root-owned-replica-readonly-preflight-r2.py"
print(json.dumps({"readerPID":os.getpid(),"sourceSHA256":data[source.name]["sha256"],"inputs":{k:{"bytes":v["bytes"],"sha256":v["sha256"]} for k,v in data.items()}}),flush=True)
signal.alarm(0);os.execv(sys.executable,[sys.executable,str(source)])
'''
bootstrap=bootstrap.replace("PAYLOAD",repr(json.dumps(payload,ensure_ascii=True,separators=(",",":"))))
assert bootstrap.isascii()
carrier=B/"root-replica-readonly-preflight-ssh-carrier-r2.py"
with carrier.open("x") as f:f.write(bootstrap)
out=B/"root-replica-readonly-preflight-execution-r2.json";startup=B/"root-replica-readonly-preflight-started-r2.json"
assert not out.exists() and not startup.exists()
p=None;o=e=b"";start=time.monotonic();cancelled=None;signals=[];error=None
def on_cancel(n,f):
 global cancelled
 cancelled=n
mask={signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM}
for n in mask:signal.signal(n,on_cancel)
signal.alarm(500)
argv=["sudo","-n","-u","ubuntu","-H","ssh","-T","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=5","scaleway-mac","/usr/bin/python3 -"]
try:
 with carrier.open("rb") as incoming:
  prior=signal.pthread_sigmask(signal.SIG_BLOCK,mask)
  try:
   def restore():signal.pthread_sigmask(signal.SIG_SETMASK,prior)
   p=subprocess.Popen(argv,stdin=incoming,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True,preexec_fn=restore)
   started={"schema":"pinkha-root-replica-readonly-started/2","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"gcpPID":os.getpid(),"sshPID":p.pid,"sshPGID":p.pid,"argv":argv,"carrierSHA256":hashlib.sha256(bootstrap.encode()).hexdigest(),"fileBackedStdin":True,"sourceSHA256":files["root-owned-replica-readonly-preflight-r2.py"][1],"nativeReplay":False}
   with startup.open("x") as f:json.dump(started,f,sort_keys=True,indent=2);f.write("\n")
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,prior)
  while True:
   assert time.monotonic()-start<480 and cancelled is None,("owned transport deadline/cancel",cancelled)
   try:o,e=p.communicate(timeout=1);break
   except subprocess.TimeoutExpired:pass
except BaseException as ex:error={"type":type(ex).__name__,"message":str(ex),"traceback":traceback.format_exc()}
finally:
 if p is not None and p.returncode is None:
  try:os.killpg(p.pid,signal.SIGTERM);signals.append("TERM")
  except ProcessLookupError:pass
  try:o,e=p.communicate(timeout=3)
  except subprocess.TimeoutExpired:
   if p.returncode is None:
    try:os.killpg(p.pid,signal.SIGKILL);signals.append("KILL")
    except ProcessLookupError:pass
   try:o,e=p.communicate(timeout=8)
   except BaseException as ex:error={"cleanup":repr(ex),"previous":error}
 signal.alarm(0)
def absent(pid,group=False):
 try:(os.killpg if group else os.kill)(pid,0);return False
 except ProcessLookupError:return True
 except PermissionError:return False
assert p is not None
r={"schema":"pinkha-root-replica-readonly-execution/2","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "sourceSHA256":files["root-owned-replica-readonly-preflight-r2.py"][1],"carrierSHA256":hashlib.sha256(bootstrap.encode()).hexdigest(),"carrierBytes":len(bootstrap.encode()),"fileBackedStdin":True,
 "sshPID":p.pid,"sshExit":p.returncode,"sshPIDAbsent":absent(p.pid),"sshGroupAbsent":absent(p.pid,True),"signals":signals,"error":error,
 "seconds":time.monotonic()-start,"stdout":o.decode("utf-8","replace"),"stderr":e.decode("utf-8","replace"),"nativeReplay":False,
 "primaryFreshArchiveProofSHA256":"8b272c04ef29442e628415ae0454bcbf34e03f9993f3f61a044c675ae42f5f9b"}
assert len(o)+len(e)<8*1024**2
data=(json.dumps(r,sort_keys=True,indent=2)+"\n").encode()
with out.open("xb") as f:f.write(data)
print(json.dumps({"path":str(out),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"result":r}))
