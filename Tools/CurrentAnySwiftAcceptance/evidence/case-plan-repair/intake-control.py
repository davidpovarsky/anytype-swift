import os,sys,io,json,time,hashlib,stat,selectors,subprocess,signal,zipfile,base64,re
sys.dont_write_bytecode=True
MIB=1024*1024
START=time.monotonic()
END=START+135
MAX_ZIP=24*MIB
R={"schema":"pinkha-current22-original-failure-artifact-intake-v1","status":"RUNNING","requests":[],"artifactFilesWritten":0,"sourceMutation":False,"failure":None}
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
 require(len(R["requests"])<3,"one_download_one_complete_blob_create_one_readback_only")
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
  row["elapsedSeconds"]=time.monotonic()-phase
 if failure is not None:raise failure
 require(row.get("closureObserved") is True and row["allKnownGroupsClosed"],"positive_owned_group_absence")
 out.seek(0);return out

def alarm(signum,frame):raise TimeoutError("150s_total_original_intake_deadline")
signal.signal(signal.SIGALRM,alarm);signal.alarm(150)
try:
 require(os.geteuid()==0,"existing_root_controller_identity")
 initial=memory();R["memoryAdmission"]={"MemAvailable":initial,"required":512*MIB,"liveFloor":256*MIB}
 require(initial>=512*MIB,"512MiB_fresh_memory_admission")
 archive=gh("original_current22_artifact",["repos/davidpovarsky/anytype-swift/actions/artifacts/15326483341/zip"],121580)
 raw=archive.getvalue()
 require(len(raw)==121580 and hashlib.sha256(raw).hexdigest()=="d813f391c16cc798bf5247c45f18728d43e4d52f5f2e4f2cd54e7090f40726bd","whole_original_zip")
 members=[];names=set()
 with zipfile.ZipFile(archive) as z:
  infos=z.infolist();require(len(infos)==44 and sum(i.file_size for i in infos)<=4*MIB,"exact_finite_original44_members")
  for info in infos:
   check();name=info.filename
   require(name==info.orig_filename and name and not name.startswith("/") and "\\" not in name and "\x00" not in name and all(p not in ("",".","..") for p in name.rstrip("/").split("/")) and name not in names,"canonical_original_member")
   require(not info.is_dir() and not(info.flag_bits&1) and stat.S_IFMT(info.external_attr>>16) in (0,stat.S_IFREG),"original_regular_member")
   names.add(name);data=z.read(info);require(len(data)==info.file_size,"whole_original_member")
   members.append({"path":name,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"CRC":info.CRC,"externalAttr":info.external_attr,"contentBase64":base64.b64encode(data).decode("ascii")})
  found=[i for i in members if i["path"].endswith("receipt.original.json")];require(len(found)==1,"one_original_receipt")
  receipt=json.loads(base64.b64decode(found[0]["contentBase64"]))
 bundle={"schema":"pinkha-current22-whole-original-failure-artifact-v1","runID":46303015347,"runAttempt":1,"jobID":141471988538,"sourceSHA":"69f6a50df6dbe54a6f7902e6fae7d8b3051dff47","artifactID":15326483341,"originalZIP":{"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"contentBase64":base64.b64encode(raw).decode("ascii")},"members":members,"downloadOriginal":R["requests"][:],"qualification":"Original failed receipt and all44 members retained whole. No candidate or tests executed by intake."}
 body=(json.dumps(bundle,sort_keys=True,separators=(",",":"))+"\n").encode();require(len(body)<=8*MIB,"bounded_complete_evidence_bundle")
 expected=hashlib.sha1(b"blob "+str(len(body)).encode()+b"\0"+body).hexdigest()
 payload=json.dumps({"encoding":"base64","content":base64.b64encode(body).decode("ascii")},separators=(",",":")).encode()
 created=gh("preserve_original44_whole",["--method","POST","repos/davidpovarsky/anytype-swift/git/blobs","--input","-"],65536,payload).getvalue()
 require(json.loads(created)["sha"]==expected,"original_bundle_created")
 returned=gh("whole_primary_bundle_readback",["repos/davidpovarsky/anytype-swift/git/blobs/"+expected],16*MIB).getvalue()
 value=json.loads(returned);require(value["sha"]==expected and base64.b64decode(value["content"])==body,"complete_bundle_readback")
 R["originalEvidence"]={"gitBlob":expected,"bytes":len(body),"sha256":hashlib.sha256(body).hexdigest(),"members":len(members),"memberBytes":sum(m["bytes"] for m in members),"receipt":{k:found[0][k] for k in ("path","bytes","sha256")}}
 R["originalReceiptSummary"]={k:receipt.get(k) for k in ("status","actualMethods","failure","allKnownGroupsClosed","phase","sourceSHA")}
 R["status"]="PASS_ORIGINAL_FAILURE_CUSTODY"
except BaseException as caught:
 R["status"]="FAIL_NO_RETRY";R["failure"]={"type":type(caught).__name__,"message":str(caught)}
finally:
 R["elapsedSeconds"]=time.monotonic()-START;R["minimumMemAvailable"]=minimumMemory
 R["allKnownGroupsClosed"]=all(x.get("closureObserved") and x.get("allKnownGroupsClosed") for x in R["requests"])
 R["finishedUnix"]=time.time();signal.alarm(0)
 print(json.dumps(R,sort_keys=True,separators=(",",":")),flush=True)
sys.exit(0 if R["status"]=="PASS_ORIGINAL_FAILURE_CUSTODY" and R["allKnownGroupsClosed"] else 1)
