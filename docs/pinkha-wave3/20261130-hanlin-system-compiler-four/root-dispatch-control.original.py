import os,sys,json,time,subprocess,selectors,signal,hashlib
sys.dont_write_bytecode=True
SOURCE="63bc8aa918cae7bf3ec0b6d2e6a868564afe39e5"
BRANCH="codex/chatgpt-wave3-lossless-native-host-reuse-20261129"
REPO="davidpovarsky/hanlin-ai"
START=time.monotonic()
R={"schema":"pinkha-root-hanlin-system-compiler-single-dispatch-v1","source":SOURCE,"branch":BRANCH,"workflowID":419196373,"requests":[],"dispatchAttempted":False,"dispatchSucceeded":False,"failure":None}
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
 args=["run","list","--repo",REPO,"--workflow","419196373","--branch",BRANCH,"--limit","5","--json","databaseId,headSha,status,conclusion,createdAt,url"]
 before=json.loads(run("before_exact_workflow_inventory",args,12));R["before"]=before
 need(not any(x.get("headSha")==SOURCE for x in before),"source already has a workflow; do not dispatch twice")
 inputs={"paired_product_acceptance":"true","paired_test_scope":"sdk_mini_composition_cross_product","prepare_miniapps_registration":"false","signed_release_archives":"false","unsigned_release_archives":"false","signing_preflight_only":"false","audit_release_resources":"false","native_test_scope":"baseline"}
 argv=["workflow","run","419196373","--repo",REPO,"--ref",BRANCH]
 for k,v in inputs.items():argv.extend(["-f",k+"="+v])
 R["inputs"]=inputs;R["dispatchAttempted"]=True
 run("single_workflow_dispatch",argv,20);R["dispatchSucceeded"]=True
 after=json.loads(run("after_exact_workflow_inventory",args,12));R["after"]=after
 matches=[x for x in after if x.get("headSha")==SOURCE];R["sourceRunMatches"]=matches
 need(len(matches)==1,"single new source run is not yet uniquely observed; never redispatch")
except BaseException as e:R["failure"]={"type":type(e).__name__,"message":str(e)}
R["allKnownGroupsClosed"]=all(x.get("allKnownGroupsClosed",False) for x in R["requests"])
R["elapsedSeconds"]=time.monotonic()-START
print(json.dumps(R,sort_keys=True,separators=(",",":")))
sys.exit(0 if R["failure"] is None and R["allKnownGroupsClosed"] else 1)
