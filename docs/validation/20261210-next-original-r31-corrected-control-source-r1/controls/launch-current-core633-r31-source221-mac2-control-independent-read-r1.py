import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback
MAC2_SOURCE_TRANSPORT_BINDINGS={'qualificationSHA256': 'UNBOUND_ROOT_FRESH_MAC2_PINNED_TRANSPORT_ADDENDUM_SHA256', 'sshHostAlias': 'UNBOUND_ROOT_EXISTING_AUTHENTICATED_MAC2_SSH_ALIAS', 'remotePythonCommand': 'UNBOUND_ROOT_VERIFIED_MAC2_PYTHON_STDIN_COMMAND'}
assert 'UNBOUND' not in json.dumps(MAC2_SOURCE_TRANSPORT_BINDINGS,sort_keys=True), 'Fresh exact Mac2 pinned transport remains unbound before any dispatch'
BASE=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/root-original-r31-current-control-dependency-correction-r1/current-cardinality-metadata-successor-r2/controls/control-materialization-terminal')
SCRIPT=BASE/"current-core633-r31-source221-mac2-control-independent-read-r1.py"
EXPECTED_STAGE_RECEIPT_SHA256="UNBOUND_ACTUAL_R31_SOURCE221_MAC2_MATERIALIZER_RECEIPT_SHA256"
EXPECTED_STAGE_RECEIPT_BYTES="UNBOUND_ACTUAL_R31_SOURCE221_MAC2_MATERIALIZER_RECEIPT_BYTES"
assert "UNBOUND" not in EXPECTED_STAGE_RECEIPT_SHA256 and type(EXPECTED_STAGE_RECEIPT_BYTES) is int and EXPECTED_STAGE_RECEIPT_BYTES>0
assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()=='13d8adca749554fac6844743da0cc1e249249c520ee88bcd48f150c222942e7f'
RECEIPT=BASE/"current-core633-r31-source221-mac2-control-independent-read-r1-transport.json"
OUT=BASE/"current-core633-r31-source221-mac2-control-independent-read-r1-stdout.bin"
ERR=BASE/"current-core633-r31-source221-mac2-control-independent-read-r1-stderr.bin"
assert not any(p.exists() for p in [RECEIPT,OUT,ERR])
r={"schema":"pinkha-current-core633-r31-source221-mac2-control-stage-independent-transport/1","source":"da897b349d0caa7dffaf83b5d13ed622edb99caf","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"remoteSourceSHA256":hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),"nativeDispatched":False,"fileBackedStdin":True,"remoteDeadlineSeconds":150,"outerWaitSeconds":180,"state":"preparing"}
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
 assert OUT.stat().st_size<=4*1024**2 and ERR.stat().st_size<=1024**2
 value=json.loads(OUT.read_bytes());proof=value["proof"]
 raw=(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode()
 assert len(raw)==value["bytes"] and hashlib.sha256(raw).hexdigest()==value["sha256"]
 assert proof["schema"]=="pinkha-current-core633-r31-source221-mac2-control-stage-independent-closure/1" and proof["source"]==r["source"]
 assert proof["sourceInputs"]==493 and proof["sourceBytes"]==7542211 and proof["originalContracts"]==26 and proof["sourceParentPointerCount"]==4
 assert proof["allSourceAndContractBytesReverified"] and proof["oldPointersUnchanged"] and proof["historicalAllSelectedChildrenClosed"]
 assert proof["allCurrentNumericObservationsAbsent"] and len(proof["currentNumericObservations"])=="UNBOUND_ACTUAL_R31_SOURCE221_MAC2_MATERIALIZER_NUMERIC_OBSERVATIONS" and all(x["free"] for x in proof["locks"]) and len(proof["locks"])==2
 assert proof["nativeDispatched"] is False and proof["grammarDispatched"] is False and proof["cacheReadOrMutation"] is False
 assert proof["stagedFileCount"]==25 and proof["stagedNodeCount"]==28 and len(proof["stagedControls"])==25 and proof["controlCopyOnly"] is True
 target=BASE/"current-core633-r31-source221-mac2-control-independent-closure-r1.json"
 with target.open("xb") as f:f.write(raw)
 receiptRaw=base64.b64decode(value["sourceReceiptBase64"],validate=True);receiptBinding=proof["receipt"]
 assert len(receiptRaw)==receiptBinding["bytes"]==EXPECTED_STAGE_RECEIPT_BYTES and hashlib.sha256(receiptRaw).hexdigest()==receiptBinding["sha256"]==EXPECTED_STAGE_RECEIPT_SHA256
 receiptTarget=BASE/"native-cold-control-materialization-r1.json"
 with receiptTarget.open("xb") as f:f.write(receiptRaw)
 r["remoteSummary"]={"proofPath":value["path"],"proofBytes":value["bytes"],"proofSHA256":value["sha256"],"gcpProofCopy":str(target),"gcpSourceReceiptCopy":str(receiptTarget),"sourceInputs":proof["sourceInputs"],"sourceBytes":proof["sourceBytes"],"originalContracts":proof["originalContracts"],"allCurrentNumericObservationsAbsent":proof["allCurrentNumericObservationsAbsent"],"allOwnedChildrenClosed":proof["historicalAllSelectedChildrenClosed"],"locks":proof["locks"],"nativeDispatched":False,"cacheReadOrMutation":False}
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
sys.exit(0 if not r.get("error") and r.get("exitCode")==0 and r["transportClosure"]["verified"] and r.get("remoteSummary",{}).get("allOwnedChildrenClosed") else 1)
