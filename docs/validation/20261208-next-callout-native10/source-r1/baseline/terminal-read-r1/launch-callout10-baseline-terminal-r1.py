import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback
ROOT_READ_GRANT_SHA256="eefdc09de3fde9fa6021ab80c7eb030816a45f1ea0314c9ea42d6a0bb7c338a6"
assert len(ROOT_READ_GRANT_SHA256)==64 and all(c in "0123456789abcdef" for c in ROOT_READ_GRANT_SHA256),"Source-only read transport requires exact Root authority"
BASE=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-original-callout-native10-preparation-r1/baseline/terminal-read-r1")
SCRIPT=BASE/"read-callout10-baseline-terminal-r1.py"
assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()=='31f92f8c8c2a9409e132a685e06f2ddc3752c6cf5a0c2d84e62a623de7919338'
RECEIPT=BASE/"callout10-baseline-terminal-transport-r1.json"
OUT=BASE/"callout10-baseline-terminal-stdout-r1.bin"
ERR=BASE/"callout10-baseline-terminal-stderr-r1.bin"
assert not any(p.exists() for p in [RECEIPT,OUT,ERR])
import stat,resource
assert sys.platform=="linux"
assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<=48*1024**2,"GCP startup RSS exceeds the modeled 48MiB base; no SSH launch"
PRIOR_BASE=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-original-callout-native10-preparation-r1/baseline/native-transport-bound-r1")
PRIOR_BINDINGS=[['callout10-baseline-native-transport-r1.json', 11888, '553d797e82cf8eae375b5901f8ae46982094b531e92d74a17acf92800f6e2cb9'], ['callout10-baseline-native-stdout-r1.bin', 15684, '1bd64d2e2e7d9bc9c988bfac1848e9e9cf961a5a72db5e0cac794e461f2d0f96'], ['callout10-baseline-native-stderr-r1.bin', 0, 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'], ['native-invocation-started-r1.json', 534, 'c0abbdb51e14900d29ae093b507c3bb440d031084900eb926b1f841220e1cd6d'], ['original-native-terminal-callout10-baseline-r1.json', 3636, 'b7081306e435afe527211af982ba8997f4cac995c4171533e055033107fb9723'], ['complete-original-native-gcp-intake-callout10-baseline-r1.json', 3409, 'a72a4682065db1547a1aa93db4ccaf4d502c5e30c37f9d617308a4ae9b568d3c'], ['gcp-native-terminal-closure-callout10-baseline-r1.json', 1376, 'e7c4572040e0d39fc58d8153666128a3624c0eb24862a600eaae11941cb4edb3']]
for priorName,priorSize,priorSHA in PRIOR_BINDINGS:
 priorPath=PRIOR_BASE/priorName;priorStat=priorPath.lstat()
 assert stat.S_ISREG(priorStat.st_mode) and not priorPath.is_symlink()
 priorBytes=priorPath.read_bytes();assert len(priorBytes)==priorSize and hashlib.sha256(priorBytes).hexdigest()==priorSHA
priorReadClosureObservations=[]
for priorIdentity in [3026849, 3026842, 3026850]:
 priorObservation={"identity":priorIdentity,"notSignalAuthority":True}
 for priorLabel,priorFn in [("pidState",os.kill),("groupState",os.killpg)]:
  try:priorFn(priorIdentity,0);priorObservation[priorLabel]="PRESENT"
  except ProcessLookupError:priorObservation[priorLabel]="ESRCH"
  except PermissionError:priorObservation[priorLabel]="EPERM"
 assert priorObservation["pidState"]==priorObservation["groupState"]=="ESRCH",priorObservation
 priorReadClosureObservations.append(priorObservation)
r={"schema":"pinkha-callout10-baseline-cold-native-terminal-read-ssh/1","source":"5a0dab7db1830ae961924e913ed2722567fbfe87","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"remoteSourceSHA256":hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),"readScope":"Selected complete actual Callout10 baseline exit1/raw10start3pass6failed terminal metadata/logs and original source/owned-process checks; suite7failures and original nativeAcceptancefalse retained, no reconciliation or full cache/binary/archive custody","nativeDispatched":False,"fileBackedStdin":True,"remoteReadDeadlineSeconds":90,"outerWaitSeconds":120,"state":"preparing"}
r["priorNativeTerminal"]={"job":"job_15ad38fd86f9","proofSHA256":"a72a4682065db1547a1aa93db4ccaf4d502c5e30c37f9d617308a4ae9b568d3c","freshGCPNumericObservations":priorReadClosureObservations,"actualRemoteControllerPID":69056,"noNativeReplay":True}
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
save();signal.alarm(150)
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
  try:r["exitCode"]=p.wait(timeout=120)
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,waitmask)
 r["transportClosure"]=observe()
 r["stdout"]={"path":str(OUT),"bytes":OUT.stat().st_size,"sha256":hashlib.sha256(OUT.read_bytes()).hexdigest()}
 r["stderr"]={"path":str(ERR),"bytes":ERR.stat().st_size,"sha256":hashlib.sha256(ERR.read_bytes()).hexdigest()}
 assert OUT.stat().st_size<=66*1024**2 and ERR.stat().st_size<=1024**2
 value=json.loads(OUT.read_bytes())
 assert value["schema"]=="pinkha-callout10-baseline-cold-native-terminal-read-transport/1"
 compressed=base64.b64decode(value["gzipBase64"],validate=True)
 assert len(compressed)==value["gzipBytes"]<=49*1024**2 and hashlib.sha256(compressed).hexdigest()==value["gzipSHA256"]
 import gzip,stat
 raw=gzip.decompress(compressed)
 assert len(raw)==value["rawBytes"]<=48*1024**2 and hashlib.sha256(raw).hexdigest()==value["rawSHA256"]
 document=json.loads(raw)
 assert document["schema"]=="pinkha-callout10-baseline-cold-native-terminal-read/1"
 assert document["allCurrentNumericObservationsAbsent"] and len(document["locks"])==3 and all(x["free"] for x in document["locks"])
 assert document["nativeDispatched"] is True and document["grammarDispatched"] is True and document["managedLeaseFinished"]
 assert document["sourceInputsRehashed"]==302 and document["originalContractsRehashed"]==6 and document["originalDependencyFilesRehashed"]==417
 assert document["originalColdCopyRowsRehashed"]==299 and len(document["pointerBindings"])==16
 assert document["selectedFileCount"]==25 and document["selectedNodeCount"]==26 and document["selectedLogicalBytes"]<=32*1024**2
 assert document["fullPhaseInventoryComplete"] is False and document["fullPrivateCacheCustodyComplete"] is False and document["nativeAcceptance"] is False and document["actualTestCounts"]=={"observedStarted":10,"observedPassed":3,"observedFailed":6,"completionQualified":False} and document["nativeWaitedCode"]==1
 archive=BASE/"complete-selected-callout10-baseline-terminal-r1.json.gz"
 with archive.open("xb") as f:f.write(compressed)
 copyRoot=BASE/"actual-selected-originals";copyRoot.mkdir(exist_ok=False)
 nodes=document["phaseNodes"];assert len(nodes)==document["selectedNodeCount"]==26
 for node in nodes:
  rel=pathlib.PurePosixPath(node["relative"]);assert not rel.is_absolute() and ".." not in rel.parts
  target=copyRoot/rel
  if node["type"]=="directory":
   if str(rel)!=".":target.mkdir(exist_ok=False)
  else:
   assert node["type"]=="file"
   data=base64.b64decode(node["contentBase64"],validate=True);assert len(data)==node["bytes"] and hashlib.sha256(data).hexdigest()==node["sha256"]
   with target.open("xb") as f:f.write(data)
   os.chmod(target,node["mode"])
  if node["type"]=="directory":os.chmod(target,node["mode"])
 dispatchRaw=base64.b64decode(document["dispatchRawBase64"],validate=True)
 assert len(dispatchRaw)==document["dispatchBinding"]["bytes"] and hashlib.sha256(dispatchRaw).hexdigest()==document["dispatchBinding"]["sha256"]
 with (BASE/"controller-callout10-baseline-cold-r1-dispatch.json").open("xb") as f:f.write(dispatchRaw)
 managedRaw=base64.b64decode(document["managedLeaseRawBase64"],validate=True)
 assert len(managedRaw)==document["managedLeaseBinding"]["bytes"] and hashlib.sha256(managedRaw).hexdigest()==document["managedLeaseBinding"]["sha256"]
 with (BASE/"original-managed-lease.json").open("xb") as f:f.write(managedRaw)
 metadata={key:value for key,value in document.items() if key not in {"phaseNodes","dispatchRawBase64","managedLeaseRawBase64"}}
 metadata["phaseNodes"]=[{key:value for key,value in node.items() if key!="contentBase64"} for node in nodes]
 metadata["compressedSelectedOriginals"]={"path":str(archive),"bytes":len(compressed),"sha256":hashlib.sha256(compressed).hexdigest()}
 metadata["notFullArchiveCustody"]=True
 assert len(json.dumps(metadata,sort_keys=True).encode())<=4*1024**2
 proof=BASE/"actual-callout10-baseline-terminal-r1.json"
 with proof.open("x") as f:json.dump(metadata,f,sort_keys=True,indent=2);f.write("\n")
 r["remoteSummary"]={"proofPath":str(proof),"proofBytes":proof.stat().st_size,"proofSHA256":hashlib.sha256(proof.read_bytes()).hexdigest(),
  "completeSelectedGzipSHA256":value["gzipSHA256"],"selectedNodeCount":document["selectedNodeCount"],"selectedFileCount":document["selectedFileCount"],
  "selectedLogicalBytes":document["selectedLogicalBytes"],"allCurrentNumericObservationsAbsent":True,"allThreeLocksFree":True,
  "originalNativeDispatched":True,"nativeWaitedCode":document["nativeWaitedCode"],"actualTestCounts":document["actualTestCounts"],
  "whichCeilingsExceeded":document["whichCeilingsExceeded"],"sourceInputsRehashed":302,"originalContractsRehashed":6,"originalDependencyFilesRehashed":417,
  "fullPrivateCacheCustodyComplete":False}
 r["remotePhaseClosure"]="ACTUAL_ORIGINAL_REGISTERED_CHILDREN_AND_CONTROLLER_ABSENT_THREE_LOCKS_FREE_CUSTODY_PENDING"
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
