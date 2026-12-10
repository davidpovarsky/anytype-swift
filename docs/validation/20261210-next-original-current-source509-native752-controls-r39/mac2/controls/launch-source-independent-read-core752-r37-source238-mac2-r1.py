import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback,zlib,re
MAC2_SOURCE_TRANSPORT_BINDINGS={'qualificationSHA256': 'UNBOUND_ROOT_FRESH_MAC2_PINNED_TRANSPORT_ADDENDUM_SHA256', 'sshHostAlias': 'UNBOUND_ROOT_EXISTING_AUTHENTICATED_MAC2_SSH_ALIAS', 'remotePythonCommand': 'UNBOUND_ROOT_VERIFIED_MAC2_PYTHON_STDIN_COMMAND'}
assert 'UNBOUND' not in json.dumps(MAC2_SOURCE_TRANSPORT_BINDINGS,sort_keys=True), 'Original Mac2 pinned authenticated transport is not yet qualified'
assert re.fullmatch(r'[0-9a-f]{64}',MAC2_SOURCE_TRANSPORT_BINDINGS['qualificationSHA256'])
assert re.fullmatch(r'[A-Za-z0-9_.-]+',MAC2_SOURCE_TRANSPORT_BINDINGS['sshHostAlias'])
SOURCE_READ_BINDINGS={'sourceReceiptSHA256': 'UNBOUND_sourceReceiptSHA256', 'sourceReceiptBytes': 'UNBOUND_sourceReceiptBytes', 'sourceFreezeSHA256': 'UNBOUND_sourceFreezeSHA256', 'sourceControllerPID': 'UNBOUND_sourceControllerPID', 'sourceControllerPGID': 'UNBOUND_sourceControllerPGID', 'children': 'UNBOUND_children', 'numericObservations': 'UNBOUND_numericObservations', 'sourceStageGrantSHA256': 'UNBOUND_sourceStageGrantSHA256'}
assert 'UNBOUND' not in json.dumps(SOURCE_READ_BINDINGS,sort_keys=True), 'Source-only preparation: actual original stage receipt and one-use terminal-read authority must be bound'
BASE=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/types-original-current-r37-source509-native752-mac2-controls-r1/controls/source-terminal')
SCRIPT=BASE/'source-independent-read-core752-r37-source238-mac2-r1.py'
assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()=='b92d200d6f728716241be4b9fb7301cca628d2b0cb3461c827e670862c158307'
RECEIPT=BASE/"source-independent-read-core613-r28-source213-r1-transport.json"
OUT=BASE/"source-independent-read-core613-r28-source213-r1-stdout.bin"
ERR=BASE/"source-independent-read-core613-r28-source213-r1-stderr.bin"
assert not any(p.exists() for p in [RECEIPT,OUT,ERR])
r={"schema":"pinkha-research-study-core112-source-independent-transport/1","source":'417c17a4c6636ce48648e7d4785171060133a116',"started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"remoteSourceSHA256":hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),"nativeDispatched":False,"fileBackedStdin":True,"remoteDeadlineSeconds":150,"outerWaitSeconds":180,"state":"preparing"}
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
 assert OUT.stat().st_size<=3*1024**2 and ERR.stat().st_size<=1024**2
 value=json.loads(OUT.read_bytes());proof=value["proof"]
 raw=(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode()
 assert len(raw)==value["bytes"] and hashlib.sha256(raw).hexdigest()==value["sha256"]
 assert proof["schema"]=="pinkha-research-study-core112-full-package-independent-closure/1" and proof["source"]==r["source"]
 assert proof["sourceInputs"]==493 and proof["sourceBytes"]==7542211 and proof["originalContracts"]==26 and proof["sourceParentPointerCount"]==4
 assert proof["allSourceAndContractBytesReverified"] and proof["oldPointersUnchanged"] and proof["historicalAllSelectedChildrenClosed"]
 assert proof["allCurrentNumericObservationsAbsent"] and len(proof["currentNumericObservations"])==SOURCE_READ_BINDINGS["numericObservations"] and all(x["free"] for x in proof["locks"]) and len(proof["locks"])==2
 assert proof["nativeDispatched"] is False and proof["grammarDispatched"] is False and proof["cacheReadOrMutation"] is False
 target=BASE/"source-independent-closure-core613-r28-source213-r1.json"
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
 receiptTarget=BASE/"source-full-package-freeze-core613-r28-source213-r1.json"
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
