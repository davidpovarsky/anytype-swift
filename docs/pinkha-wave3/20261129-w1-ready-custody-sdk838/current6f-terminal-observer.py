import os,sys,io,json,time,hashlib,stat,selectors,subprocess,signal,zipfile,base64,re
sys.dont_write_bytecode=True
MIB=1024*1024
START=time.monotonic()
END=START+135
MAX_ZIP=24*MIB
R={"schema":"pinkha-current-native-and-swift9-observation-v1","status":"RUNNING","requests":[],"artifactFilesWritten":0,"sourceMutation":False,"failure":None}
minimumMemory=None
def require(value,message):
 if not value:raise ValueError(message)
def memory():
 global minimumMemory
 values={}
 with open("/proc/meminfo","rt") as stream:
  for line in stream:
   fields=line.split()
   if fields and fields[0]=="MemAvailable:":values["available"]=int(fields[1])*1024
 require("available" in values,"MemAvailable_missing")
 n=values["available"];minimumMemory=n if minimumMemory is None else min(minimumMemory,n)
 return n
def check():
 require(time.monotonic()<END,"135s_work_deadline_with_15s_cleanup_headroom")
 require(memory()>=256*MIB,"256MiB_live_memory_floor")
def absent(pid):
 try:os.killpg(pid,0)
 except ProcessLookupError:return True
 except PermissionError:return False
 return False
def cleanup(p,row):
 if p is None or row.get("closureObserved"):return
 for sig,seconds in ((signal.SIGTERM,2),(signal.SIGKILL,3)):
  if absent(p.pid):row["allKnownGroupsClosed"]=True;row["closureObserved"]=True;break
  try:os.killpg(p.pid,sig);row["signals"].append({"pgid":p.pid,"signal":int(sig)})
  except ProcessLookupError:pass
  try:p.wait(timeout=seconds)
  except subprocess.TimeoutExpired:pass
  stop=time.monotonic()+seconds
  while time.monotonic()<stop:
   if absent(p.pid):row["allKnownGroupsClosed"]=True;row["closureObserved"]=True;break
   time.sleep(.05)
  if row.get("closureObserved"):break
 try:p.wait(timeout=1)
 except subprocess.TimeoutExpired:pass
 if not row.get("closureObserved"):row["allKnownGroupsClosed"]=absent(p.pid);row["closureObserved"]=row["allKnownGroupsClosed"]

def gh(role,args,cap,payload=None):
 check()
 require(len(R["requests"])<3,"one_ref_read_one_dispatch_one_run_list_only")
 argv=["/usr/sbin/runuser","-u","ubuntu","--","/usr/local/bin/gh","api"]+args
 row={"role":role,"argv":argv,"signals":[],"startedUnix":time.time(),"allKnownGroupsClosed":True}
 R["requests"].append(row)
 p=None; selector=None; failure=None;out=io.BytesIO();err=bytearray();sent=0;phase=time.monotonic()
 try:
  p=subprocess.Popen(argv,cwd="/",stdin=subprocess.PIPE if payload is not None else subprocess.DEVNULL,
      stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
  row["process"]={"pid":p.pid,"pgid":p.pid};row["allKnownGroupsClosed"]=False
  selector=selectors.DefaultSelector()
  for stream,tag in ((p.stdout,"stdout"),(p.stderr,"stderr")):
   os.set_blocking(stream.fileno(),False);selector.register(stream,selectors.EVENT_READ,tag)
  if payload is not None:
   os.set_blocking(p.stdin.fileno(),False);selector.register(p.stdin,selectors.EVENT_WRITE,"stdin")
  while selector.get_map():
   check()
   for key,mask in selector.select(.1):
    if key.data=="stdin":
     try:n=os.write(key.fileobj.fileno(),memoryview(payload)[sent:sent+65536])
     except BrokenPipeError:selector.unregister(key.fileobj);key.fileobj.close();raise ValueError("gh_stdin_broken")
     sent+=n
     if sent==len(payload):selector.unregister(key.fileobj);key.fileobj.close()
     continue
    block=os.read(key.fileobj.fileno(),65536)
    if not block:selector.unregister(key.fileobj);continue
    if key.data=="stdout":
     require(out.tell()+len(block)<=cap,"bounded_stdout_cap");out.write(block)
    else:
     require(len(err)+len(block)<=65536,"bounded_stderr_cap");err.extend(block)
  p.wait(timeout=max(.01,min(1,END-time.monotonic())))
  row["returncode"]=p.returncode
  require(p.returncode==0,"original_gh_command_nonzero")
  require(payload is None or sent==len(payload),"complete_blob_input")
 except BaseException as caught:
  failure=caught;row["failure"]={"type":type(caught).__name__,"message":str(caught)}
 finally:
  if selector is not None:selector.close()
  cleanup(p,row)
  if p is not None:
   row["directChildReturnCode"]=p.poll()
   if p.poll() is None:row["allKnownGroupsClosed"]=False
   for stream in (p.stdin,p.stdout,p.stderr):
    if stream is not None and not stream.closed:stream.close()
  row["stdoutBytes"]=out.tell();row["stdoutSHA256"]=hashlib.sha256(out.getbuffer()).hexdigest()
  row["stderrBytes"]=len(err);row["stderrSHA256"]=hashlib.sha256(err).hexdigest()
  row["stdoutText"]=out.getvalue().decode("utf-8","replace") if out.tell()<=65536 else None
  row["stderrText"]=bytes(err).decode("utf-8","replace")
  row["elapsedSeconds"]=time.monotonic()-phase
 if failure is not None:raise failure
 require(row.get("closureObserved") is True and row["allKnownGroupsClosed"],"positive_owned_group_absence")
 out.seek(0);return out

def alarm(signum,frame):raise TimeoutError("150s_total_dispatch_deadline")
signal.signal(signal.SIGALRM,alarm);signal.alarm(150)
try:
 require(memory()>=512*MIB,"initial_memory")
 raw=gh("exact_three_current6f_runs",["repos/davidpovarsky/anytype-swift/actions/runs?per_page=20&branch=codex/chatgpt-wave15-final-20261125","--jq","{total_count:.total_count,runs:[.workflow_runs[]|{id,name,path,head_sha,status,conclusion,event,run_attempt,created_at,updated_at,html_url,workflow_id}]}"],65536).getvalue()
 R["selected"]=json.loads(raw)
 exact=[x for x in R["selected"]["runs"] if x["head_sha"]=="6f857df53f1c3541a813ddce0b2d615740d8c62a" and x["workflow_id"] in (434974622,434998794,389936648)]
 require(len(exact)<=3 and len({x["workflow_id"] for x in exact})==len(exact),"one6f_run_per_intended_workflow")
 R["exactRuns"]=exact;R["jobs"]=[]
 for run in exact:
  if run["workflow_id"]==434998794:continue
  raw=gh("original_job_"+str(run["id"]),["repos/davidpovarsky/anytype-swift/actions/runs/"+str(run["id"])+"/jobs?filter=all&per_page=100","--jq","{jobs:[.jobs[]|select(.conclusion != \"skipped\")|{id,name,status,conclusion,head_sha,runner_id,runner_name,started_at,completed_at,steps}]}"],65536).getvalue()
  value=json.loads(raw);require(all(x["head_sha"]=="6f857df53f1c3541a813ddce0b2d615740d8c62a" for x in value["jobs"]),"exact6fsource")
  R["jobs"].append({"runID":run["id"],"workflow":run["workflow_id"],"selected":value})
 R["status"]="OBSERVED"
except BaseException as e:R["status"]="FAIL";R["failure"]={"type":type(e).__name__,"message":str(e)}
finally:
 R["elapsedSeconds"]=time.monotonic()-START;R["minimumMemAvailable"]=minimumMemory;R["finishedUnix"]=time.time()
 R["allKnownGroupsClosed"]=all(x.get("closureObserved") and x.get("allKnownGroupsClosed") for x in R["requests"]);signal.alarm(0)
 print(json.dumps(R,sort_keys=True,separators=(",",":")))
sys.exit(0 if R["failure"] is None and R["allKnownGroupsClosed"] else 1)
