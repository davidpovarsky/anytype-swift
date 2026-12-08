import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback
ROOT_STAGE_GRANT_SHA256="UNBOUND_ROOT_HEADING_COLD_R4_UNIQUE_PROFILE_STAGE"
assert len(ROOT_STAGE_GRANT_SHA256)==64 and all(c in "0123456789abcdef" for c in ROOT_STAGE_GRANT_SHA256),"Source-only cold stage launcher requires a separately bound Root grant"
BASE=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r4-unique-profile-template-r1/current-held-peers-r2")
SCRIPT=BASE/"cold-controller-stage-r4-unique-profile.template.py"
assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()=='68db235f16053197af09774dd3b440f14a9cb8d9d16cc405359ff712d11d3f64'
RECEIPT=BASE/"cold-controller-stage-r4-unique-profile-transport.json"
OUT=BASE/"cold-controller-stage-r4-unique-profile-stdout.bin"
ERR=BASE/"cold-controller-stage-r4-unique-profile-stderr.bin"
assert not any(p.exists() for p in [RECEIPT,OUT,ERR])
r={"schema":"pinkha-heading-destination-cold-control-stage-transport/1","source":"d4712b7042d0928f902e1b06a5cf114c685291bd","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"remoteSourceSHA256":hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),"nativeDispatched":False,"fileBackedStdin":True,"remoteDeadlineSeconds":150,"outerWaitSeconds":180,"state":"preparing"}
p=None;retired=False
def save():
 RECEIPT.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
def observe():
 global retired
 if p is None:return {"launched":False,"verified":True}
 result={"pid":p.pid,"pgid":p.pid,"reaped":p.poll() is not None,"exitCode":p.returncode}
 for label,fn in [("pidState",os.kill),("groupState",os.killpg)]:
  try:fn(p.pid,0);result[label]="PRESENT"
  except ProcessLookupError:result[label]="ESRCH"
  except PermissionError:result[label]="EPERM"
 result["verified"]=result["reaped"] and result["pidState"]==result["groupState"]=="ESRCH"
 if result["verified"]:retired=True
 return result
def stop():
 if p is None or retired:return
 if p.poll() is None:
  try:os.killpg(p.pid,signal.SIGTERM)
  except ProcessLookupError:pass
  try:p.wait(timeout=5)
  except subprocess.TimeoutExpired:
   if p.poll() is None:
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
   p.wait(timeout=5)
def interrupted(sig,frame):
 raise InterruptedError("source-freeze transport signal "+str(sig))
signals={signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM}
for sig in signals:signal.signal(sig,interrupted)
save();signal.alarm(210)
try:
 command=["sudo","-n","-u","ubuntu","-H","ssh","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=5","scaleway-mac","python3 -"]
 with SCRIPT.open("rb") as inputFile,OUT.open("xb") as outFile,ERR.open("xb") as errFile:
  mask=signal.pthread_sigmask(signal.SIG_BLOCK,signals)
  try:
   envelope="import os,signal,sys,json; signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1]))); os.execvpe(sys.argv[2],sys.argv[2:],os.environ)"
   p=subprocess.Popen([sys.executable,"-c",envelope,json.dumps([int(x) for x in mask]),*command],stdin=inputFile,stdout=outFile,stderr=errFile,start_new_session=True)
   r.update(state="running",pid=p.pid,pgid=p.pid,command=command,registeredBeforeUnmask=True);save()
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
  waitmask=signal.pthread_sigmask(signal.SIG_BLOCK,signals)
  try:r["exitCode"]=p.wait(timeout=180)
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,waitmask)
 r["transportClosure"]=observe()
 r["stdout"]={"path":str(OUT),"bytes":OUT.stat().st_size,"sha256":hashlib.sha256(OUT.read_bytes()).hexdigest()}
 r["stderr"]={"path":str(ERR),"bytes":ERR.stat().st_size,"sha256":hashlib.sha256(ERR.read_bytes()).hexdigest()}
 assert OUT.stat().st_size<=2*1024**2 and ERR.stat().st_size<=1024**2
 rows=[]
 for line in OUT.read_text().splitlines():
  try:value=json.loads(line)
  except json.JSONDecodeError:continue
  if isinstance(value,dict):rows.append(value)
 summaries=[x for x in rows if "receiptPath" in x]
 assert len(summaries)==1,{"summaryCount":len(summaries),"exitCode":r["exitCode"],"stderrTail":ERR.read_text()[-2000:]}
 summary=summaries[0]
 assert summary["nativeDispatched"] is False and summary["compilerDispatched"] is False and summary["cacheReuse"] is False and summary["cacheMutation"] is False and summary["cacheCopy"] is False
 assert type(summary["historicalCacheReadOnlyHashing"]) is bool
 r["remoteSummary"]=summary
 frozen=[x for x in rows if "frozenSourceBase64" in x]
 assert not frozen,"Control-only stage must not emit or replace the accepted source freeze"
 if summary["sourcePrepared"]:
  assert summary["historicalCacheReadOnlyHashing"] is True
  assert summary["sourceCount"]==301 and summary["sourceBytes"]==3628921 and summary["stagedControlFiles"]==21
  assert summary["nativeControlDirectory"]=="/Users/m1/builds/pinkha-next-255b921a/heading-destination-native/cold-r4-unique-profile-control-inputs"
  r["stagedControlFiles"]=summary["stagedControlFiles"];r["stagedControlBytes"]=summary["stagedControlBytes"]
 r["state"]="closed" if r["transportClosure"]["verified"] and summary["allOwnedChildrenClosed"] else "closure_pending"
except BaseException as error:
 r["error"]={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()}
finally:
 signal.alarm(0)
 mask=signal.pthread_sigmask(signal.SIG_BLOCK,signals)
 try:
  if p is not None and not retired:
   try:stop()
   except BaseException as error:r["cleanupError"]=repr(error)
  r["transportClosure"]=observe();r["ended"]=datetime.datetime.now(datetime.timezone.utc).isoformat();save()
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
 print(json.dumps({"receiptPath":str(RECEIPT),"receiptSHA256":hashlib.sha256(RECEIPT.read_bytes()).hexdigest(),"receiptBytes":RECEIPT.stat().st_size,"state":r.get("state"),"exitCode":r.get("exitCode"),"remoteSummary":r.get("remoteSummary"),"frozenSource":r.get("frozenSource"),"transportClosure":r.get("transportClosure"),"error":r.get("error")}),flush=True)
sys.exit(0 if not r.get("error") and r.get("exitCode")==0 and r["transportClosure"]["verified"] and r.get("remoteSummary",{}).get("allOwnedChildrenClosed") else 1)
