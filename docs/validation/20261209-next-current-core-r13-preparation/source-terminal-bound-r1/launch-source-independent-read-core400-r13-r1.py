import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback,zlib
SOURCE_READ_BINDINGS={'sourceReceiptSHA256': 'cc2582314985927040050393a48397712a12dea8ab239eb2aefa7b46c9861274', 'sourceReceiptBytes': 3016963, 'sourceFreezeSHA256': '61e1d1e14f3f59eb121c78f7e5942f93b1f4d225c36543ce176483dd6bd0cd1c', 'sourceControllerPID': 70493, 'sourceControllerPGID': 70493, 'children': 43, 'numericObservations': 44, 'sourceStageGrantSHA256': '7e1d885ba4fb4092f4de82483fa80cdc277a75a1e187034a6fbe7b0f3bc1bb61'}
assert 'UNBOUND' not in json.dumps(SOURCE_READ_BINDINGS,sort_keys=True), 'Source-only preparation: actual original stage receipt and one-use terminal-read authority must be bound'
BASE=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/native-capacity-evidence-r3/current-core-original-native-successor-r1/source-terminal-bound-r1')
SCRIPT=BASE/"source-independent-read-core400-r13-r1.py"
assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()=='8019580391b8b4d6a408f99e653b8bd70293b9af3e12a70ce29b33da3a693e29'
RECEIPT=BASE/"source-independent-read-core400-r13-r1-transport.json"
OUT=BASE/"source-independent-read-core400-r13-r1-stdout.bin"
ERR=BASE/"source-independent-read-core400-r13-r1-stderr.bin"
assert not any(p.exists() for p in [RECEIPT,OUT,ERR])
r={"schema":"pinkha-research-study-core112-source-independent-transport/1","source":"45c5465f0ff3292ab1e3f5aaab100981d2825133","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"remoteSourceSHA256":hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),"nativeDispatched":False,"fileBackedStdin":True,"remoteDeadlineSeconds":150,"outerWaitSeconds":180,"state":"preparing"}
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
 assert OUT.stat().st_size<=3*1024**2 and ERR.stat().st_size<=1024**2
 value=json.loads(OUT.read_bytes());proof=value["proof"]
 raw=(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode()
 assert len(raw)==value["bytes"] and hashlib.sha256(raw).hexdigest()==value["sha256"]
 assert proof["schema"]=="pinkha-research-study-core112-full-package-independent-closure/1" and proof["source"]==r["source"]
 assert proof["sourceInputs"]==405 and proof["sourceBytes"]==5616978 and proof["originalContracts"]==26 and proof["priorExcerptFindPointerCount"]==4
 assert proof["allSourceAndContractBytesReverified"] and proof["oldPointersUnchanged"] and proof["historicalAllSelectedChildrenClosed"]
 assert proof["allCurrentNumericObservationsAbsent"] and len(proof["currentNumericObservations"])==SOURCE_READ_BINDINGS["numericObservations"] and all(x["free"] for x in proof["locks"]) and len(proof["locks"])==2
 assert proof["nativeDispatched"] is False and proof["grammarDispatched"] is False and proof["cacheReadOrMutation"] is False
 target=BASE/"source-independent-closure-core400-r13-r1.json"
 with target.open("xb") as f:f.write(raw)
 receiptBinding=proof["receipt"]
 assert type(receiptBinding["bytes"])is int and receiptBinding["bytes"]==SOURCE_READ_BINDINGS["sourceReceiptBytes"] and receiptBinding["sha256"]==SOURCE_READ_BINDINGS["sourceReceiptSHA256"]
 # BEGIN bounded original lossless receipt wire decoding
 receiptWire=value["sourceReceiptGzip"]
 assert type(receiptWire)is dict and set(receiptWire)=={"codec","rawBytes","rawSHA256","compressedBytes","compressedSHA256","base64"}
 assert receiptWire["codec"]=="gzip" and type(receiptWire["rawBytes"])is int
 assert receiptWire["rawBytes"]==receiptBinding["bytes"] and receiptWire["rawSHA256"]==receiptBinding["sha256"]
 assert type(receiptWire["compressedBytes"])is int and 0<receiptWire["compressedBytes"]<=3*1024**2
 assert type(receiptWire["base64"])is str
 receiptCompressed=base64.b64decode(receiptWire["base64"],validate=True)
 assert len(receiptCompressed)==receiptWire["compressedBytes"] and hashlib.sha256(receiptCompressed).hexdigest()==receiptWire["compressedSHA256"]
 receiptDecoder=zlib.decompressobj(wbits=31)
 receiptRaw=receiptDecoder.decompress(receiptCompressed,receiptBinding["bytes"]+1)
 assert len(receiptRaw)==receiptBinding["bytes"] and receiptDecoder.eof
 assert not receiptDecoder.unused_data and not receiptDecoder.unconsumed_tail
 assert hashlib.sha256(receiptRaw).hexdigest()==receiptBinding["sha256"]
 # END bounded original lossless receipt wire decoding
 assert len(receiptRaw)==receiptBinding["bytes"]==SOURCE_READ_BINDINGS["sourceReceiptBytes"] and hashlib.sha256(receiptRaw).hexdigest()==receiptBinding["sha256"]==SOURCE_READ_BINDINGS["sourceReceiptSHA256"]
 receiptTarget=BASE/"source-full-package-freeze-core400-r13-r1.json"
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
