import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback
ROOT_READ_GRANT_SHA256="e1be58a35d383fdcdaa223580d3eac814e3d48602ab54c3f2837de135ea8d1d2"
assert len(ROOT_READ_GRANT_SHA256)==64 and all(c in "0123456789abcdef" for c in ROOT_READ_GRANT_SHA256),"Source-only read transport requires exact Root authority"
BASE=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-original-callout-native10-preparation-r1/candidate/terminal-read-r1")
SCRIPT=BASE/"read-callout10-candidate-terminal-r1.py"
assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()=='7871fc4ff9fdc66a79c3dd1dc3910b79d36b1c7e2261969797466e9b6be4d4f5'
RECEIPT=BASE/"callout10-candidate-terminal-transport-r1.json"
OUT=BASE/"callout10-candidate-terminal-stdout-r1.bin"
ERR=BASE/"callout10-candidate-terminal-stderr-r1.bin"
assert not any(p.exists() for p in [RECEIPT,OUT,ERR])
import stat,resource
assert sys.platform=="linux"
assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<=48*1024**2,"GCP startup RSS exceeds the modeled 48MiB base; no SSH launch"
PRIOR_BASE=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-original-callout-native10-preparation-r1/candidate/native-transport-bound-r1")
PRIOR_BINDINGS=[['callout10-candidate-native-transport-r1.json', 12939, 'f3d4ed1da7d5f46667b605a00596f7944493bb31f0b0570c3a11624e1240e0e9'], ['callout10-candidate-native-stdout-r1.bin', 16674, '41051f0ec495096e53b841e617e9b5eb43cd318ce54eb36db4dba10db51d283d'], ['callout10-candidate-native-stderr-r1.bin', 0, 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'], ['native-invocation-started-r1.json', 535, '45ae6b223217cff0c6a151f3e2e6111f6f684b37ad69964b84f84d30add57862'], ['original-native-terminal-callout10-candidate-r1.json', 4500, '613e069d9120e65404f8fd60eab49f1e0a53991b4e659abd48f2cd949eafb96d'], ['complete-original-native-gcp-intake-callout10-candidate-r1.json', 4324, 'db95e404151244c921fd4db26ef011f60b81e887ac77097b6f77a3894376ecd8'], ['gcp-native-terminal-closure-callout10-candidate-r1.json', 1380, 'c08e5bcd986259917cc6689268c8f1145b637e63387cf9f1f481a5248e01d27e']]
for priorName,priorSize,priorSHA in PRIOR_BINDINGS:
 priorPath=PRIOR_BASE/priorName;priorStat=priorPath.lstat()
 assert stat.S_ISREG(priorStat.st_mode) and not priorPath.is_symlink()
 priorBytes=priorPath.read_bytes();assert len(priorBytes)==priorSize and hashlib.sha256(priorBytes).hexdigest()==priorSHA
priorReadClosureObservations=[]
for priorIdentity in [3073682, 3073675, 3073683]:
 priorObservation={"identity":priorIdentity,"notSignalAuthority":True}
 for priorLabel,priorFn in [("pidState",os.kill),("groupState",os.killpg)]:
  try:priorFn(priorIdentity,0);priorObservation[priorLabel]="PRESENT"
  except ProcessLookupError:priorObservation[priorLabel]="ESRCH"
  except PermissionError:priorObservation[priorLabel]="EPERM"
 assert priorObservation["pidState"]==priorObservation["groupState"]=="ESRCH",priorObservation
 priorReadClosureObservations.append(priorObservation)
r={"schema":"pinkha-callout10-candidate-cold-native-terminal-read-ssh/1","source":"b77cf4eecfd4e21b0fe6d501a974def950fea6bc","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"remoteSourceSHA256":hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),"readScope":"Selected complete actual Callout10 candidate exit0/raw10started10passed0failed terminal metadata/logs and original source/owned-process checks; original nativeAcceptance true is required without raw normalization; no full cache/binary/archive custody","nativeDispatched":False,"fileBackedStdin":True,"remoteReadDeadlineSeconds":90,"outerWaitSeconds":120,"state":"preparing"}
r["priorNativeTerminal"]={"job":"job_055686755f7d","proofSHA256":"db95e404151244c921fd4db26ef011f60b81e887ac77097b6f77a3894376ecd8","freshGCPNumericObservations":priorReadClosureObservations,"actualRemoteControllerPID":87098,"noNativeReplay":True}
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
 assert value["schema"]=="pinkha-callout10-candidate-cold-native-terminal-read-transport/1"
 compressed=base64.b64decode(value["gzipBase64"],validate=True)
 assert len(compressed)==value["gzipBytes"]<=49*1024**2 and hashlib.sha256(compressed).hexdigest()==value["gzipSHA256"]
 import gzip,stat
 raw=gzip.decompress(compressed)
 assert len(raw)==value["rawBytes"]<=48*1024**2 and hashlib.sha256(raw).hexdigest()==value["rawSHA256"]
 document=json.loads(raw)
 assert document["schema"]=="pinkha-callout10-candidate-cold-native-terminal-read/1"
 assert document["allCurrentNumericObservationsAbsent"] and len(document["locks"])==3 and all(x["free"] for x in document["locks"])
 assert document["nativeDispatched"] is True and document["grammarDispatched"] is True and document["managedLeaseFinished"]
 assert document["sourceInputsRehashed"]==302 and document["originalContractsRehashed"]==6 and document["originalDependencyFilesRehashed"]==417
 assert document["originalColdCopyRowsRehashed"]==299 and len(document["pointerBindings"])==16
 assert document["selectedFileCount"]==25 and document["selectedNodeCount"]==26 and document["selectedLogicalBytes"]<=32*1024**2
 assert document["fullPhaseInventoryComplete"] is False and document["fullPrivateCacheCustodyComplete"] is False and document["nativeAcceptance"] is True and document["actualTestCounts"]=={"observedStarted":10,"observedPassed":10,"observedFailed":0,"completionQualified":True} and document["nativeWaitedCode"]==0
 archive=BASE/"complete-selected-callout10-candidate-terminal-r1.json.gz"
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
 with (BASE/"controller-callout10-candidate-cold-r1-dispatch.json").open("xb") as f:f.write(dispatchRaw)
 managedRaw=base64.b64decode(document["managedLeaseRawBase64"],validate=True)
 assert len(managedRaw)==document["managedLeaseBinding"]["bytes"] and hashlib.sha256(managedRaw).hexdigest()==document["managedLeaseBinding"]["sha256"]
 with (BASE/"original-managed-lease.json").open("xb") as f:f.write(managedRaw)
 metadata={key:value for key,value in document.items() if key not in {"phaseNodes","dispatchRawBase64","managedLeaseRawBase64"}}
 metadata["phaseNodes"]=[{key:value for key,value in node.items() if key!="contentBase64"} for node in nodes]
 metadata["compressedSelectedOriginals"]={"path":str(archive),"bytes":len(compressed),"sha256":hashlib.sha256(compressed).hexdigest()}
 metadata["notFullArchiveCustody"]=True
 assert len(json.dumps(metadata,sort_keys=True).encode())<=4*1024**2
 proof=BASE/"actual-callout10-candidate-terminal-r1.json"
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
