import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback
ROOT_READ_GRANT_SHA256="2547b5059581411440d58d038f1937b8d11e6742872b5310b38b10b05093491c"
assert len(ROOT_READ_GRANT_SHA256)==64 and all(c in "0123456789abcdef" for c in ROOT_READ_GRANT_SHA256),"Source-only read transport requires exact Root authority"
BASE=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1")
SCRIPT=BASE/"read-heading-custody-initial-refusal-r1.py"
assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()=='90ab6928f2120778cdf5101d0c237bd8713e4e7d05587206160b7d09bd6f8196'
RECEIPT=BASE/"heading-custody-initial-refusal-transport-r1.json"
OUT=BASE/"heading-custody-initial-refusal-stdout-r1.bin"
ERR=BASE/"heading-custody-initial-refusal-stderr-r1.bin"
assert not any(p.exists() for p in [RECEIPT,OUT,ERR])
import stat,resource
assert sys.platform=="linux"
assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<=48*1024**2,"GCP startup RSS exceeds the modeled 48MiB base; no SSH launch"
PRIOR_BASE=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-bound-transport-r1")
PRIOR_BINDINGS=[["native-cold-r2-transport.json",2229,"78ee7faea7bb2005e1bc32a3bf1248d4078e3e958d101255234aead90c5cd637"],["native-cold-r2-stdout.bin",550,"da59935aabf43534587588e2156cdd336c968e4d33ad99712391ef3ea55034db"],["native-cold-r2-stderr.bin",773,"0e331aab692cb454355015ee50ece9e8d0c576e771aee2a11fd81d23f1ef145f"],["native-invocation-started-r2.json",519,"f59abd6ecb37e58f4b7a9712613ddcaa67e4604c6f3d013ae42bb5e24e04a319"],["actual-first-terminal-read-r2.json",6047,"e0d83661a4c26c7c67e993e5a642c9a952a84655b8b1d4e15f237f30796c7ef8"]]
for priorName,priorSize,priorSHA in PRIOR_BINDINGS:
 priorPath=PRIOR_BASE/priorName;priorStat=priorPath.lstat()
 assert stat.S_ISREG(priorStat.st_mode) and not priorPath.is_symlink()
 priorBytes=priorPath.read_bytes();assert len(priorBytes)==priorSize and hashlib.sha256(priorBytes).hexdigest()==priorSHA
CUSTODY_BINDINGS=[['/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/execution/receipt.json', 92168, '822fc4b2b83214e84e72d7fe9a7906c183247fe104be3fb7c2a909c40778699b'], ['/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/execution/stdout.txt', 0, 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'], ['/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/execution/stderr.txt', 310, 'cb6f3ecd24f7e6c9a4c4fc86b648e26efc5025b29ffd1a60230d9aae54c9ccdc'], ['/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/custody-invocation-intent-r1.json', 514, 'b0c7896911022aceacb15fb19749841d813bd94a7840fc84a3a0fb46c0dee195'], ['/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/actual-custody-job-terminal-r1.json', 1936, 'd0741e28831cd3d7e850b0aa3aa8b669826b46eb0649e8f39dbf053d7ec7d452'], ['/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/actual-prewrite-failure-source-and-gcp-closure-r1.json', 5933, '19720bd968d482102f74ff479b78a482e97f683ccc78a0e7423729d36bccf420'], ['/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/root-one-heading-cold-r2-custody-grant-r1.json', 7815, '0ab6855638faca9ce1aeeba7cf27dae78c8e1e90db40e50f4a2f14a20ed91c80'], ['/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/root-one-idempotent-transport-recovery-r1.json', 4071, 'b0d8d77c29fb446fd50698b9870eb93e09890e0c4c1b66908b36eb5f09cae73d']]
for custodyName,custodySize,custodySHA in CUSTODY_BINDINGS:
 custodyPath=pathlib.Path(custodyName);custodyStat=custodyPath.lstat()
 assert stat.S_ISREG(custodyStat.st_mode) and not custodyPath.is_symlink()
 custodyBytes=custodyPath.read_bytes();assert len(custodyBytes)==custodySize and hashlib.sha256(custodyBytes).hexdigest()==custodySHA

priorReadClosureObservations=[]
for priorIdentity in [2343113,2343106,2343114,2392331,2392324,2392334]:
 priorObservation={"identity":priorIdentity,"notSignalAuthority":True}
 for priorLabel,priorFn in [("pidState",os.kill),("groupState",os.killpg)]:
  try:priorFn(priorIdentity,0);priorObservation[priorLabel]="PRESENT"
  except ProcessLookupError:priorObservation[priorLabel]="ESRCH"
  except PermissionError:priorObservation[priorLabel]="EPERM"
 assert priorObservation["pidState"]==priorObservation["groupState"]=="ESRCH",priorObservation
 priorReadClosureObservations.append(priorObservation)
r={"schema":"pinkha-heading-custody-initial-refusal-ssh/1","source":"d4712b7042d0928f902e1b06a5cf114c685291bd","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"remoteSourceSHA256":hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),"readScope":"Selected complete actual R2 failure metadata/logs and original source/owned-process checks; private-cache custody pending","nativeDispatched":False,"fileBackedStdin":True,"remoteReadDeadlineSeconds":90,"outerWaitSeconds":120,"state":"preparing"}
r["priorNativeFailure"]={"job":"job_3d05db7758c2","proofSHA256":"e0d83661a4c26c7c67e993e5a642c9a952a84655b8b1d4e15f237f30796c7ef8","freshGCPNumericObservations":priorReadClosureObservations,"actualRemoteControllerPID":60101,"noNativeReplay":True}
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
 assert value["schema"]=="pinkha-heading-custody-initial-refusal-metadata-transport/1"
 compressed=base64.b64decode(value["gzipBase64"],validate=True)
 assert len(compressed)==value["gzipBytes"]<=49*1024**2 and hashlib.sha256(compressed).hexdigest()==value["gzipSHA256"]
 import gzip,stat
 raw=gzip.decompress(compressed)
 assert len(raw)==value["rawBytes"]<=48*1024**2 and hashlib.sha256(raw).hexdigest()==value["rawSHA256"]
 document=json.loads(raw)
 assert document["schema"]=="pinkha-heading-custody-initial-refusal-metadata/1"
 assert document["historicalControlComparison"]["nodes"]==112 and len(document["historicalControlComparison"]["rows"])==112
 assert len(document["historicalControlComparison"]["stagedControlFiles"])==21 and all(x["lstatAbsent"] for x in document["historicalControlComparison"]["custodyOutputAndLeaseAbsent"])
 assert document["historicalControlComparison"]["originalCustodyCurrentNumericClosureClaimed"] is False and document["historicalControlComparison"]["sourceOrMetadataWritten"] is False
 assert document["readerPID"]>1 and document["readerPGID"]>1
 assert document["allCurrentNumericObservationsAbsent"] and len(document["locks"])==3 and all(x["free"] for x in document["locks"])
 assert document["nativeDispatched"] is True and document["grammarDispatched"] is True and document["managedLeaseFinished"]
 assert document["sourceInputsRehashed"]==301 and document["originalContractsRehashed"]==13 and document["originalDependencyFilesRehashed"]==417
 assert document["originalColdCopyRowsRehashed"]==298 and len(document["pointerBindings"])==16
 assert document["selectedFileCount"]==21 and document["selectedNodeCount"]==22 and document["selectedLogicalBytes"]<=32*1024**2
 assert document["fullPhaseInventoryComplete"] is False and document["fullPrivateCacheCustodyComplete"] is False and document["nativeAcceptance"] is False
 archive=BASE/"complete-selected-diagnostic-r1.json.gz"
 with archive.open("xb") as f:f.write(compressed)
 copyRoot=BASE/"actual-selected-originals";copyRoot.mkdir(exist_ok=False)
 nodes=document["phaseNodes"];assert len(nodes)==document["selectedNodeCount"]==22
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
 with (BASE/"controller-cold-r2-dispatch.json").open("xb") as f:f.write(dispatchRaw)
 managedRaw=base64.b64decode(document["managedLeaseRawBase64"],validate=True)
 assert len(managedRaw)==document["managedLeaseBinding"]["bytes"] and hashlib.sha256(managedRaw).hexdigest()==document["managedLeaseBinding"]["sha256"]
 with (BASE/"original-managed-lease.json").open("xb") as f:f.write(managedRaw)
 metadata={key:value for key,value in document.items() if key not in {"phaseNodes","dispatchRawBase64","managedLeaseRawBase64"}}
 metadata["phaseNodes"]=[{key:value for key,value in node.items() if key!="contentBase64"} for node in nodes]
 metadata["compressedSelectedOriginals"]={"path":str(archive),"bytes":len(compressed),"sha256":hashlib.sha256(compressed).hexdigest()}
 metadata["notFullArchiveCustody"]=True
 assert len(json.dumps(metadata,sort_keys=True).encode())<=4*1024**2
 proof=BASE/"actual-heading-custody-initial-refusal-r1.json"
 with proof.open("x") as f:json.dump(metadata,f,sort_keys=True,indent=2);f.write("\n")
 r["remoteSummary"]={"proofPath":str(proof),"proofBytes":proof.stat().st_size,"proofSHA256":hashlib.sha256(proof.read_bytes()).hexdigest(),
  "completeSelectedGzipSHA256":value["gzipSHA256"],"selectedNodeCount":document["selectedNodeCount"],"selectedFileCount":document["selectedFileCount"],
  "selectedLogicalBytes":document["selectedLogicalBytes"],"allCurrentNumericObservationsAbsent":True,"allThreeLocksFree":True,
  "originalNativeDispatched":True,"nativeWaitedCode":document["nativeWaitedCode"],"actualTestCounts":document["actualTestCounts"],
  "whichCeilingsExceeded":document["whichCeilingsExceeded"],"sourceInputsRehashed":301,"originalContractsRehashed":13,"originalDependencyFilesRehashed":417,
  "fullPrivateCacheCustodyComplete":False,"readerPID":document["readerPID"],"readerPGID":document["readerPGID"],
  "historicalControlDifferences":document["historicalControlComparison"]["changed"],"historicalControlNodes":112,
  "custodyOutputAndLeaseAbsent":True,"originalCustodyCurrentNumericClosureClaimed":False}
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
