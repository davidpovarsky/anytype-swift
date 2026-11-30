import os,sys,json,time,subprocess,selectors,signal,hashlib
sys.dont_write_bytecode=True
SOURCE="63bc8aa918cae7bf3ec0b6d2e6a868564afe39e5"
BRANCH="codex/chatgpt-wave3-lossless-native-host-reuse-20261129"
REPO="davidpovarsky/hanlin-ai"
START=time.monotonic()
R={"schema":"pinkha-root-hanlin-system-compiler-dispatched-run-readback-v1","source":SOURCE,"branch":BRANCH,"workflowID":419196373,"requests":[],"dispatchAttempted":False,"dispatchSucceeded":False,"failure":None}
def need(x,m):
 if not x:raise ValueError(m)
def absent(pid):
 try:os.killpg(pid,0)
 except ProcessLookupError:return True
 except PermissionError:return False
 return False
def mem():
 with open("/proc/meminfo") as f:
  for line in f:
   if line.startswith("MemAvailable:"):return int(line.split()[1])*1024
 raise ValueError("missing actual memory")
def run(role,args,seconds):
 p=None;row={"role":role,"argv":["/usr/sbin/runuser","-u","ubuntu","--","/usr/local/bin/gh"]+args,"signals":[],"startedUnix":time.time()};R["requests"].append(row)
 out=bytearray();err=bytearray();beg=time.monotonic()
 try:
  need(mem()>=268435456,"256MiB live floor")
  p=subprocess.Popen(row["argv"],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True);row["pid"]=p.pid;row["pgid"]=p.pid
  sel=selectors.DefaultSelector()
  for stream,name in ((p.stdout,"stdout"),(p.stderr,"stderr")):os.set_blocking(stream.fileno(),False);sel.register(stream,selectors.EVENT_READ,name)
  while sel.get_map() or p.poll() is None:
   need(time.monotonic()-beg<seconds and time.monotonic()-START<53,"bounded command and phase deadline")
   for key,_ in sel.select(timeout=.2):
    b=os.read(key.fileobj.fileno(),65536)
    if b:
     (out if key.data=="stdout" else err).extend(b);need(len(out)+len(err)<=262144,"256KiB output cap")
    else:sel.unregister(key.fileobj);key.fileobj.close()
  p.wait(timeout=1);row["returncode"]=p.returncode;need(p.returncode==0,role+" returned nonzero")
  return out.decode("utf-8")
 finally:
  if p is not None:
   for sig in (signal.SIGTERM,signal.SIGKILL):
    if absent(p.pid):break
    try:os.killpg(p.pid,sig);row["signals"].append(int(sig))
    except ProcessLookupError:pass
    until=time.monotonic()+1
    while time.monotonic()<until and not absent(p.pid):p.poll();time.sleep(.05)
   p.poll();row["returncode"]=p.returncode;row["allKnownGroupsClosed"]=absent(p.pid)
  for name,b in (("stdout",bytes(out)),("stderr",bytes(err))):row[name+"Bytes"]=len(b);row[name+"SHA256"]=hashlib.sha256(b).hexdigest();row[name+"Text"]=b.decode("utf-8","replace")
  row["elapsedSeconds"]=time.monotonic()-beg
try:
 R["memoryAvailable"]=mem();need(R["memoryAvailable"]>=536870912,"512MiB memory admission")
 raw=run("observe_already_dispatched_exact_run",["run","view","46334890203","--repo",REPO,"--json","databaseId,headSha,status,conclusion,createdAt,url,event,headBranch"],20)
 observed=json.loads(raw);R["observed"]=observed
 need(observed.get("headSha")==SOURCE and str(observed.get("databaseId"))=="46334890203" and observed.get("headBranch")==BRANCH,"actual run/source/branch mismatch")
except BaseException as e:R["failure"]={"type":type(e).__name__,"message":str(e)}
R["allKnownGroupsClosed"]=all(x.get("allKnownGroupsClosed",False) for x in R["requests"])
R["elapsedSeconds"]=time.monotonic()-START
print(json.dumps(R,sort_keys=True,separators=(",",":")))
sys.exit(0 if R["failure"] is None and R["allKnownGroupsClosed"] else 1)
