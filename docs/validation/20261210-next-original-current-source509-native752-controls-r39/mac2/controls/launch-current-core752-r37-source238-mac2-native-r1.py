import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback
MAC2_NATIVE_TRANSPORT_BINDINGS={'qualificationSHA256': 'UNBOUND_ROOT_FRESH_MAC2_PINNED_TRANSPORT_ADDENDUM_SHA256', 'sshHostAlias': 'UNBOUND_ROOT_EXISTING_AUTHENTICATED_MAC2_SSH_ALIAS', 'remotePythonCommand': 'UNBOUND_ROOT_VERIFIED_MAC2_PYTHON_STDIN_COMMAND'}
assert 'UNBOUND' not in json.dumps(MAC2_NATIVE_TRANSPORT_BINDINGS,sort_keys=True), 'Fresh exact Mac2 pinned Native transport remains unbound'
ROOT_COLD_GRANT_SHA256='UNBOUND_ROOT_NATIVE752_EXECUTION_GRANT_SHA256'
assert len(ROOT_COLD_GRANT_SHA256)==64 and all(c in "0123456789abcdef" for c in ROOT_COLD_GRANT_SHA256),"Source-only cold transport requires a separately bound Root grant"
BASE=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/types-original-current-r37-source509-native752-mac2-controls-r1/controls/native-transport')
SCRIPT=BASE/'current-core752-r37-source238-mac2-native-remote-dispatch-r1.py'
assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()=='a4ea62e69683abae8202a383ebec3abfe89debf3cf48bc99330a0bbf6f17b56b'
RECEIPT=BASE/'current-core752-r37-source238-mac2-native-transport-r1.json'
OUT=BASE/'current-core752-r37-source238-mac2-native-stdout-r1.bin'
ERR=BASE/'current-core752-r37-source238-mac2-native-stderr-r1.bin'
assert not any(p.exists() for p in [RECEIPT,OUT,ERR])
r={"schema":'pinkha-current-core752-r37-source238-mac2-cold-native-transport/1',"source":'417c17a4c6636ce48648e7d4785171060133a116',"started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"remoteSourceSHA256":hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),"nativeAdmission":"PENDING_RUNNER_FRESH_GUARDS","fileBackedStdin":True,"nativeDeadlineSeconds":1200,"outerWaitSeconds":1500,"state":"preparing"}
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
save();signal.alarm(1530)
try:
 command=["sudo","-n","-u","ubuntu","-H","ssh","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ConnectTimeout=5",MAC2_NATIVE_TRANSPORT_BINDINGS['sshHostAlias'],MAC2_NATIVE_TRANSPORT_BINDINGS['remotePythonCommand']]
 with SCRIPT.open("rb") as inputFile,OUT.open("xb") as outFile,ERR.open("xb") as errFile:
  mask=signal.pthread_sigmask(signal.SIG_BLOCK,signals)
  try:
   envelope="import os,signal,sys,json; signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1]))); os.execvpe(sys.argv[2],sys.argv[2:],os.environ)"
   p=subprocess.Popen([sys.executable,"-c",envelope,json.dumps([int(x) for x in mask]),*command],stdin=inputFile,stdout=outFile,stderr=errFile,start_new_session=True)
   r.update(state="running",pid=p.pid,pgid=p.pid,command=command,registeredBeforeUnmask=True);save()
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
  waitmask=signal.pthread_sigmask(signal.SIG_BLOCK,signals)
  try:r["exitCode"]=p.wait(timeout=1500)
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
 r["remoteJSONLines"]=rows
 r["remotePhaseClosure"]="PENDING_INDEPENDENT_READBACK"
 r["state"]="closed" if r["transportClosure"]["verified"] else "closure_pending"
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
sys.exit(0 if not r.get("error") and r.get("exitCode")==0 and r["transportClosure"]["verified"] else 1)
