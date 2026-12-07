import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback
BASE=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r2-final/independent-r1")
SCRIPT=BASE/"cold-control-independent-read-r2.py"
EXPECTED_STAGE_RECEIPT_SHA256="a39c545bac9e6795586d92b2ce1551dbff928b45280b841951259b73a92a979b"
EXPECTED_STAGE_RECEIPT_BYTES=1495720
assert "UNBOUND" not in EXPECTED_STAGE_RECEIPT_SHA256 and type(EXPECTED_STAGE_RECEIPT_BYTES) is int and EXPECTED_STAGE_RECEIPT_BYTES>0
assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()=='f21f33a6e938a0a625c2ede79460606f1ad39adde3bff5090fd84681c3f7c26d'
RECEIPT=BASE/"cold-control-independent-read-r2-transport.json"
OUT=BASE/"cold-control-independent-read-r2-stdout.bin"
ERR=BASE/"cold-control-independent-read-r2-stderr.bin"
assert not any(p.exists() for p in [RECEIPT,OUT,ERR])
r={"schema":"pinkha-heading-destination-cold-control-stage-independent-transport/1","source":"d4712b7042d0928f902e1b06a5cf114c685291bd","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"remoteSourceSHA256":hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),"nativeDispatched":False,"fileBackedStdin":True,"remoteDeadlineSeconds":150,"outerWaitSeconds":180,"state":"preparing"}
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
 value=json.loads(OUT.read_bytes());proof=value["proof"]
 raw=(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode()
 assert len(raw)==value["bytes"] and hashlib.sha256(raw).hexdigest()==value["sha256"]
 assert proof["schema"]=="pinkha-heading-destination-cold-control-stage-independent-closure/1" and proof["source"]==r["source"]
 assert proof["sourceInputs"]==301 and proof["sourceBytes"]==3628921 and proof["originalContracts"]==13 and proof["priorExcerptFindPointerCount"]==4
 assert proof["allSourceAndContractBytesReverified"] and proof["oldPointersUnchanged"] and proof["historicalAll10ChildrenClosed"]
 assert proof["allCurrentNumericObservationsAbsent"] and len(proof["currentNumericObservations"])==11 and all(x["free"] for x in proof["locks"]) and len(proof["locks"])==2
 assert proof["nativeDispatched"] is False and proof["grammarDispatched"] is False and proof["cacheReadOrMutation"] is False
 assert proof["stagedFileCount"]==21 and proof["stagedNodeCount"]==22 and len(proof["stagedControls"])==21 and proof["controlCopyOnly"] is True
 assert proof["stagedControlBytes"]==927190 and proof["allExistingNativeControlNodesUnchanged"] and proof["oldWarmRefusalPhaseUnchanged"]
 assert proof["coldRuntimePhaseCreated"] is False and proof["rootStageGrantSHA256"]=="a7de5f960ec9d04602e649e7ab573c0019cd111b36cbfa7a0e71bf7c8728447d" and proof["coldNativeGrantSHA256"]=="3b74a295f9d23bd31b17bcd9ada00979bb963d605fea466cc7dc225091a7e371"
 target=BASE/"cold-control-independent-closure-r2.json"
 with target.open("xb") as f:f.write(raw)
 receiptRaw=base64.b64decode(value["sourceReceiptBase64"],validate=True);receiptBinding=proof["receipt"]
 assert len(receiptRaw)==receiptBinding["bytes"]==EXPECTED_STAGE_RECEIPT_BYTES and hashlib.sha256(receiptRaw).hexdigest()==receiptBinding["sha256"]==EXPECTED_STAGE_RECEIPT_SHA256
 receiptTarget=BASE/"cold-controller-stage-r2.json"
 with receiptTarget.open("xb") as f:f.write(receiptRaw)
 r["remoteSummary"]={"proofPath":value["path"],"proofBytes":value["bytes"],"proofSHA256":value["sha256"],"gcpProofCopy":str(target),"gcpSourceReceiptCopy":str(receiptTarget),"sourceInputs":proof["sourceInputs"],"sourceBytes":proof["sourceBytes"],"originalContracts":proof["originalContracts"],"allCurrentNumericObservationsAbsent":proof["allCurrentNumericObservationsAbsent"],"allOwnedChildrenClosed":proof["historicalAll10ChildrenClosed"],"locks":proof["locks"],"nativeDispatched":False,"cacheReadOrMutation":False}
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
