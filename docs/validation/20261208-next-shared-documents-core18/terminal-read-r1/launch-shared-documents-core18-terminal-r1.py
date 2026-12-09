import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback
ROOT_READ_GRANT_SHA256="e6ec8a13cf6846aec4fe5a557eb2358d81841d8df8aff8b5f6eea5f3009cc669"
assert len(ROOT_READ_GRANT_SHA256)==64 and all(c in "0123456789abcdef" for c in ROOT_READ_GRANT_SHA256),"Source-only read transport requires exact Root authority"
BASE=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-shared-documents-core18-native-preparation-r1/terminal-read-r1")
SCRIPT=BASE/"read-shared-documents-core18-terminal-r1.py"
assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()=='98913b0d3879b0b05a35918f2df56fdc04cf0b793efd4551b422a3a8a2f795fc'
RECEIPT=BASE/"shared-documents-core18-terminal-transport-r1.json"
OUT=BASE/"shared-documents-core18-terminal-stdout-r1.bin"
ERR=BASE/"shared-documents-core18-terminal-stderr-r1.bin"
assert not any(p.exists() for p in [RECEIPT,OUT,ERR])
import stat,resource
assert sys.platform=="linux"
assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<=48*1024**2,"GCP startup RSS exceeds the modeled 48MiB base; no SSH launch"
PRIOR_BASE=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-shared-documents-core18-native-preparation-r1/native-transport-bound-r3")
PRIOR_BINDINGS=[["shared-documents-core18-native-transport-r1.json",13712,"f3bf16ca7407626648bf36d8c935ca06b3da11d5529d2bc8668937363502676d"],["shared-documents-core18-native-stdout-r1.bin",17389,"f714f6582fd7d463338c46b55ab3832f82c0c7c44d6d9ea5c1f9993027030572"],["shared-documents-core18-native-stderr-r1.bin",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"],["native-invocation-started-r1.json",539,"d2c28761d82d321612b7d5602b9dc1bf12bb154712e402dad164b96b7c0e5476"],["original-native-terminal-shared-documents-core18-r1.json",11245,"4b5dfc1da6903216e33a796c8a2b30e3f1b9862ec69e605e0a784395d3f1f354"],["complete-original-native-gcp-intake-shared-documents-core18-r1.json",3163,"2bccf6e68c6ff161d6fdb06944147e0d5bdaf58fee4c969688342e2b7ecf747c"],["gcp-native-terminal-closure-shared-documents-core18-r1.json",1684,"3b263d1f8c5c83347630f571bfcba91998da700b2e581ff4ba269a40a717aed3"]]
for priorName,priorSize,priorSHA in PRIOR_BINDINGS:
 priorPath=PRIOR_BASE/priorName;priorStat=priorPath.lstat()
 assert stat.S_ISREG(priorStat.st_mode) and not priorPath.is_symlink()
 priorBytes=priorPath.read_bytes();assert len(priorBytes)==priorSize and hashlib.sha256(priorBytes).hexdigest()==priorSHA
priorReadClosureObservations=[]
for priorIdentity in [3212025, 3212032, 3212033]:
 priorObservation={"identity":priorIdentity,"notSignalAuthority":True}
 for priorLabel,priorFn in [("pidState",os.kill),("groupState",os.killpg)]:
  try:priorFn(priorIdentity,0);priorObservation[priorLabel]="PRESENT"
  except ProcessLookupError:priorObservation[priorLabel]="ESRCH"
  except PermissionError:priorObservation[priorLabel]="EPERM"
 assert priorObservation["pidState"]==priorObservation["groupState"]=="ESRCH",priorObservation
 priorReadClosureObservations.append(priorObservation)
r={"schema":"pinkha-shared-documents-core18-cold-native-terminal-read-ssh/1","source":"9585573de71ff804c0f8ac39e442761c23e2340a","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"remoteSourceSHA256":hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),"readScope":"Selected complete actual SharedDocuments18 exit0/raw18start17pass0failed terminal metadata/logs and original source/owned-process checks; suite18zero failures and original nativeAcceptancefalse retained, no reconciliation or full cache/binary/archive custody","nativeDispatched":False,"fileBackedStdin":True,"remoteReadDeadlineSeconds":90,"outerWaitSeconds":120,"state":"preparing"}
r["priorNativeTerminal"]={"job":"job_7a4b223f4a57","proofSHA256":"2bccf6e68c6ff161d6fdb06944147e0d5bdaf58fee4c969688342e2b7ecf747c","freshGCPNumericObservations":priorReadClosureObservations,"actualRemoteControllerPID":64020,"noNativeReplay":True}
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
 assert value["schema"]=="pinkha-shared-documents-core18-cold-native-terminal-read-transport/1"
 compressed=base64.b64decode(value["gzipBase64"],validate=True)
 assert len(compressed)==value["gzipBytes"]<=49*1024**2 and hashlib.sha256(compressed).hexdigest()==value["gzipSHA256"]
 import gzip,stat
 raw=gzip.decompress(compressed)
 assert len(raw)==value["rawBytes"]<=48*1024**2 and hashlib.sha256(raw).hexdigest()==value["rawSHA256"]
 document=json.loads(raw)
 assert document["schema"]=="pinkha-shared-documents-core18-cold-native-terminal-read/1"
 assert document["allCurrentNumericObservationsAbsent"] and len(document["locks"])==3 and all(x["free"] for x in document["locks"])
 assert document["nativeDispatched"] is True and document["grammarDispatched"] is True and document["managedLeaseFinished"]
 assert document["sourceInputsRehashed"]==302 and document["originalContractsRehashed"]==6 and document["originalDependencyFilesRehashed"]==417
 assert document["originalColdCopyRowsRehashed"]==299 and len(document["pointerBindings"])==16
 assert document["selectedFileCount"]==25 and document["selectedNodeCount"]==26 and document["selectedLogicalBytes"]<=32*1024**2
 assert document["fullPhaseInventoryComplete"] is False and document["fullPrivateCacheCustodyComplete"] is False and document["nativeAcceptance"] is False and document["actualTestCounts"]=={"observedStarted":18,"observedPassed":17,"observedFailed":0,"completionQualified":False} and document["nativeWaitedCode"]==0
 archive=BASE/"complete-selected-shared-documents-core18-terminal-r1.json.gz"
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
 with (BASE/"controller-shared-documents-core18-cold-r1-dispatch.json").open("xb") as f:f.write(dispatchRaw)
 managedRaw=base64.b64decode(document["managedLeaseRawBase64"],validate=True)
 assert len(managedRaw)==document["managedLeaseBinding"]["bytes"] and hashlib.sha256(managedRaw).hexdigest()==document["managedLeaseBinding"]["sha256"]
 with (BASE/"original-managed-lease.json").open("xb") as f:f.write(managedRaw)
 metadata={key:value for key,value in document.items() if key not in {"phaseNodes","dispatchRawBase64","managedLeaseRawBase64"}}
 metadata["phaseNodes"]=[{key:value for key,value in node.items() if key!="contentBase64"} for node in nodes]
 metadata["compressedSelectedOriginals"]={"path":str(archive),"bytes":len(compressed),"sha256":hashlib.sha256(compressed).hexdigest()}
 metadata["notFullArchiveCustody"]=True
 assert len(json.dumps(metadata,sort_keys=True).encode())<=4*1024**2
 proof=BASE/"actual-shared-documents-core18-terminal-r1.json"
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
