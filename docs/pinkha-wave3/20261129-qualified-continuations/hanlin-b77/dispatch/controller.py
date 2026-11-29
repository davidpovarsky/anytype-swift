import os,sys,io,json,time,hashlib,stat,selectors,subprocess,signal,zipfile,base64,re
sys.dont_write_bytecode=True
MIB=1024*1024
START=time.monotonic()
END=START+135
MAX_ZIP=24*MIB
R={"schema":"pinkha-Hanlin-pending-lifetime-paired-single-dispatch-v1","status":"RUNNING","requests":[],"artifactFilesWritten":0,"sourceMutation":False,"failure":None}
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
REPO="davidpovarsky/hanlin-ai"
BRANCH="codex/chatgpt-wave3-lossless-native-host-reuse-20261129"
SHA="b77a1aad9e32be4449095cd1cdda1be586db2792"
WORKFLOW=419196373
R["originalFailure"]={"runID":46312010544,"sourceSHA":"5fa883b7437fb05fbea843b26322c1a37872fa89","aggregate":"FAIL","preparation":"PASSED_ORIGINAL_COMMANDS","host191":"ORIGINAL2AE_REUSE_ONLY","foreground53":"ORIGINAL5FA_EXECUTION","lifetime":"NOT_RUN","pending":{"lineageRegression":1,"lifetime":5,"paired":3},"sourceHandoffGit":"9f7ef37560f442b5347b060087950c35dc9ecc98","peerGit":"8aaa99e37d29faf6f45fc453d3427a6e039fc903"}
R["dispatchPostAttempted"]=False
R["dispatchAccepted"]=False
try:
 require(os.geteuid()==0,"existing_root_controller_identity")
 initial=memory()
 R["memoryAdmission"]={"MemAvailable":initial,"required":512*MIB,"liveFloor":256*MIB}
 require(initial>=512*MIB,"512MiB_fresh_memory_admission")
 current=gh("primary_final_ref",["repos/"+REPO+"/git/ref/heads/"+BRANCH],65536).getvalue()
 R["primaryRef"]=json.loads(current)
 require(R["primaryRef"]["object"]["sha"]==SHA,"exact_published_final_ref")
 payload=json.dumps({"ref":BRANCH,"inputs":{"paired_product_acceptance":True,"paired_test_scope":"sdk_mini_composition_cross_product","prepare_miniapps_registration":False,"audit_release_resources":False,"signing_preflight_only":False,"signed_release_archives":False,"unsigned_release_archives":False,"native_test_scope":"baseline","host_proof_run_id":"","foreground_proof_run_id":"","runtime_bundle_artifact_run_id":""}},separators=(",",":")).encode()
 R["exactRequest"]={"workflowID":WORKFLOW,"sourceSHA":SHA,"body":json.loads(payload)}
 R["dispatchPostAttempted"]=True
 returned=gh("single_authorized_workflow_dispatch",["--method","POST","repos/"+REPO+"/actions/workflows/"+str(WORKFLOW)+"/dispatches","--input","-"],65536,payload).getvalue()
 require(returned in (b"",b"\n"),"expected_204_empty_response")
 R["dispatchAccepted"]=True
 jq="{total_count:.total_count,runs:[.workflow_runs[] | {id,head_sha,status,conclusion,event,run_attempt,head_branch,created_at,updated_at,html_url,name,display_title,workflow_id,run_started_at}]}"
 listed=gh("one_bounded_run_observation",["repos/"+REPO+"/actions/workflows/"+str(WORKFLOW)+"/runs?event=workflow_dispatch&per_page=10&branch="+BRANCH,"--jq",jq],262144).getvalue()
 R["originalSelectedRunResponse"]=json.loads(listed)
 exact=[x for x in R["originalSelectedRunResponse"]["runs"] if x["head_sha"]==SHA and x["event"]=="workflow_dispatch"]
 require(len(exact)<=1,"at_most_one_exact_run")
 R["exactRuns"]=exact
 R["status"]="DISPATCH_ACCEPTED_RUN_OBSERVED" if exact else "DISPATCH_ACCEPTED_RUN_NOT_YET_OBSERVED"
except BaseException as caught:
 R["status"]="FAIL_NO_AUTOMATIC_RETRY";R["failure"]={"type":type(caught).__name__,"message":str(caught)}
finally:
 R["elapsedSeconds"]=time.monotonic()-START;R["minimumMemAvailable"]=minimumMemory
 R["allKnownGroupsClosed"]=all(x.get("closureObserved") and x.get("allKnownGroupsClosed") for x in R["requests"])
 R["finishedUnix"]=time.time()
 signal.alarm(0)
 print(json.dumps(R,sort_keys=True,separators=(",",":")),flush=True)
sys.exit(0 if R["dispatchAccepted"] and R["allKnownGroupsClosed"] and R["failure"] is None else 1)
