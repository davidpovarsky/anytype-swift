import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback
MAC2_MATERIALIZER_OUTPUT_BINDINGS={'nativeControlDirectory':'UNBOUND_ROOT_QUALIFIED_MAC2_NATIVE_CONTROL_DIRECTORY'}
assert 'UNBOUND' not in json.dumps(MAC2_MATERIALIZER_OUTPUT_BINDINGS,sort_keys=True), 'Exact actual Mac2 materialized output directory must be bound before transport dispatch'
MAC2_SOURCE_TRANSPORT_BINDINGS={'qualificationSHA256': 'UNBOUND_ROOT_FRESH_MAC2_PINNED_TRANSPORT_ADDENDUM_SHA256', 'sshHostAlias': 'UNBOUND_ROOT_EXISTING_AUTHENTICATED_MAC2_SSH_ALIAS', 'remotePythonCommand': 'UNBOUND_ROOT_VERIFIED_MAC2_PYTHON_STDIN_COMMAND'}
assert 'UNBOUND' not in json.dumps(MAC2_SOURCE_TRANSPORT_BINDINGS,sort_keys=True), 'Fresh exact Mac2 pinned transport remains unbound before any dispatch'
BASE=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/root-original-r31-current-control-dependency-correction-r1/current-cardinality-metadata-successor-r2/controls/control-materialization')
SCRIPT=BASE/'materialize-current-core633-r31-source221-mac2-native-controls-r1.py'
assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()=='07305f7bc13fee0e8aab7b928683a6b9fe4f9f7343a04a9e7619524547fd92c3'
RECEIPT=BASE/"native-control-materialization-r1-transport.json"
OUT=BASE/"native-control-materialization-r1-stdout.bin"
ERR=BASE/"native-control-materialization-r1-stderr.bin"
assert not any(p.exists() for p in [RECEIPT,OUT,ERR])
r={"schema":'pinkha-current-core633-r31-source221-mac2-control-stage-transport/1',"source":'da897b349d0caa7dffaf83b5d13ed622edb99caf',"started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"remoteSourceSHA256":hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),"nativeDispatched":False,"fileBackedStdin":True,"remoteDeadlineSeconds":150,"outerWaitSeconds":180,"state":"preparing"}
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
 command=["sudo","-n","-u","ubuntu","-H","ssh","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=5",MAC2_SOURCE_TRANSPORT_BINDINGS['sshHostAlias'],MAC2_SOURCE_TRANSPORT_BINDINGS['remotePythonCommand']]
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
 assert summary["nativeDispatched"] is False and summary["cacheReadOrMutation"] is False
 r["remoteSummary"]=summary
 frozen=[x for x in rows if "frozenSourceBase64" in x]
 assert not frozen,"Control-only stage must not emit or replace the accepted source freeze"
 if summary["sourcePrepared"]:
  assert summary["sourceCount"]==493 and summary["sourceBytes"]==7542211 and summary["stagedControlFiles"]==25
  assert summary["nativeControlDirectory"]==MAC2_MATERIALIZER_OUTPUT_BINDINGS['nativeControlDirectory']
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
