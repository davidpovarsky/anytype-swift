import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback
ROOT_READ_GRANT_SHA256="09828f55f4d4c59c86428a0974391fb96663c84bb832c7e180edb555ab288ce9"
assert len(ROOT_READ_GRANT_SHA256)==64 and all(c in "0123456789abcdef" for c in ROOT_READ_GRANT_SHA256),"Source-only read transport requires exact Root authority"
BASE=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/source-study-navigation-preclaim/native27-original-route-r1/terminal-read-r1")
SCRIPT=BASE/"read-source-study27-terminal-r1.py"
assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()=='35837dcb725b252a5318c92eb1093b2c57def5c551cee947e4e6894808a05bf5'
RECEIPT=BASE/"source-study27-terminal-transport-r1.json"
OUT=BASE/"source-study27-terminal-stdout-r1.bin"
ERR=BASE/"source-study27-terminal-stderr-r1.bin"
assert not any(p.exists() for p in [RECEIPT,OUT,ERR])
import stat,resource
assert sys.platform=="linux"
assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<=48*1024**2,"GCP startup RSS exceeds the modeled 48MiB base; no SSH launch"
PRIOR_BASE=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/source-study-navigation-preclaim/native27-original-route-r1/native-transport-r1")
PRIOR_BINDINGS=[["source-study27-native-transport-r1.json",15052,"f24efe3a21e39d0dc7f794340641b5b8acbec88f972083a9dceb66a1fb04b65e"],["source-study27-native-stdout-r1.bin",18686,"6a5652558fc7889b8ebe0a13864cab630d4fe6e08534a18442a3e598b94aa7f0"],["source-study27-native-stderr-r1.bin",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"],["native-invocation-started-r1.json",528,"4e5527e1187d82e24c6722f61ac33bcdf401e95f19176dff91954d1cdc776247"],["original-native-terminal-study27-r1.json",1148,"e42aa8e462009cc593483509516abd6016bc920bf64a99cbe2d59b5e295e6905"],["complete-original-native-gcp-intake-study27-r1.json",6927,"074dcba7be9822b9512686ab0aaeb5c1c0b1b2ffa0533b59c61ea5cd80d02420"],["gcp-native-terminal-closure-study27-r1.json",825,"60e8c5cb26638c96176a795adbed97b68baf97d4c5d15f551f68418e5c89f83b"]]
for priorName,priorSize,priorSHA in PRIOR_BINDINGS:
 priorPath=PRIOR_BASE/priorName;priorStat=priorPath.lstat()
 assert stat.S_ISREG(priorStat.st_mode) and not priorPath.is_symlink()
 priorBytes=priorPath.read_bytes();assert len(priorBytes)==priorSize and hashlib.sha256(priorBytes).hexdigest()==priorSHA
priorReadClosureObservations=[]
for priorIdentity in [2944358,2944351,2944359]:
 priorObservation={"identity":priorIdentity,"notSignalAuthority":True}
 for priorLabel,priorFn in [("pidState",os.kill),("groupState",os.killpg)]:
  try:priorFn(priorIdentity,0);priorObservation[priorLabel]="PRESENT"
  except ProcessLookupError:priorObservation[priorLabel]="ESRCH"
  except PermissionError:priorObservation[priorLabel]="EPERM"
 assert priorObservation["pidState"]==priorObservation["groupState"]=="ESRCH",priorObservation
 priorReadClosureObservations.append(priorObservation)
r={"schema":"pinkha-study27-cold-native-terminal-read-ssh/1","source":"993f00c343dd4336cc7f0c693007935e65a7687c","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"remoteSourceSHA256":hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),"readScope":"Selected complete actual Study27 exit0/parser-refusal terminal metadata/logs and original source/owned-process checks; original nativeAcceptancefalse retained, no reconciliation or full cache/binary/archive custody","nativeDispatched":False,"fileBackedStdin":True,"remoteReadDeadlineSeconds":90,"outerWaitSeconds":120,"state":"preparing"}
r["priorNativeTerminal"]={"job":"job_5df574053f01","proofSHA256":"074dcba7be9822b9512686ab0aaeb5c1c0b1b2ffa0533b59c61ea5cd80d02420","freshGCPNumericObservations":priorReadClosureObservations,"actualRemoteControllerPID":49716,"noNativeReplay":True}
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
 assert value["schema"]=="pinkha-study27-cold-native-terminal-read-transport/1"
 compressed=base64.b64decode(value["gzipBase64"],validate=True)
 assert len(compressed)==value["gzipBytes"]<=49*1024**2 and hashlib.sha256(compressed).hexdigest()==value["gzipSHA256"]
 import gzip,stat
 raw=gzip.decompress(compressed)
 assert len(raw)==value["rawBytes"]<=48*1024**2 and hashlib.sha256(raw).hexdigest()==value["rawSHA256"]
 document=json.loads(raw)
 assert document["schema"]=="pinkha-study27-cold-native-terminal-read/1"
 assert document["allCurrentNumericObservationsAbsent"] and len(document["locks"])==3 and all(x["free"] for x in document["locks"])
 assert document["nativeDispatched"] is True and document["grammarDispatched"] is True and document["managedLeaseFinished"]
 assert document["sourceInputsRehashed"]==302 and document["originalContractsRehashed"]==6 and document["originalDependencyFilesRehashed"]==417
 assert document["originalColdCopyRowsRehashed"]==299 and len(document["pointerBindings"])==16
 assert document["selectedFileCount"]==25 and document["selectedNodeCount"]==26 and document["selectedLogicalBytes"]<=32*1024**2
 assert document["fullPhaseInventoryComplete"] is False and document["fullPrivateCacheCustodyComplete"] is False and document["nativeAcceptance"] is False and document["actualTestCounts"]=={"observedStarted":27,"observedPassed":26,"observedFailed":0,"completionQualified":False} and document["nativeWaitedCode"]==0
 archive=BASE/"complete-selected-study27-terminal-r1.json.gz"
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
 with (BASE/"controller-source-study27-cold-r1-dispatch.json").open("xb") as f:f.write(dispatchRaw)
 managedRaw=base64.b64decode(document["managedLeaseRawBase64"],validate=True)
 assert len(managedRaw)==document["managedLeaseBinding"]["bytes"] and hashlib.sha256(managedRaw).hexdigest()==document["managedLeaseBinding"]["sha256"]
 with (BASE/"original-managed-lease.json").open("xb") as f:f.write(managedRaw)
 metadata={key:value for key,value in document.items() if key not in {"phaseNodes","dispatchRawBase64","managedLeaseRawBase64"}}
 metadata["phaseNodes"]=[{key:value for key,value in node.items() if key!="contentBase64"} for node in nodes]
 metadata["compressedSelectedOriginals"]={"path":str(archive),"bytes":len(compressed),"sha256":hashlib.sha256(compressed).hexdigest()}
 metadata["notFullArchiveCustody"]=True
 assert len(json.dumps(metadata,sort_keys=True).encode())<=4*1024**2
 proof=BASE/"actual-source-study27-terminal-r1.json"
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
