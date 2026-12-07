import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback
ROOT_READ_GRANT_SHA256="a9db245815afbed75f363f95c06889179ef65f1ef60ee607629a4c99c4d7fe50"
assert len(ROOT_READ_GRANT_SHA256)==64 and all(c in "0123456789abcdef" for c in ROOT_READ_GRANT_SHA256),"Source-only read transport requires exact Root authority"
BASE=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-preflight-refusal-r1/independent-read-r2-envelope")
SCRIPT=BASE/"read-cold-preflight-refusal-r2.py"
assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()=='5ee3fc720b00b933a1a3e76d90c7d81d482fe1a3610382a11c306775fd98753d'
RECEIPT=BASE/"cold-preflight-refusal-read-r2-transport.json"
OUT=BASE/"cold-preflight-refusal-read-r2-stdout.bin"
ERR=BASE/"cold-preflight-refusal-read-r2-stderr.bin"
assert not any(p.exists() for p in [RECEIPT,OUT,ERR])
import stat,resource
assert sys.platform=="linux"
assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<=48*1024**2,"GCP startup RSS exceeds the modeled 48MiB base; no SSH launch"
PRIOR_BASE=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-preflight-refusal-r1/independent-read-r1')
PRIOR_BINDINGS=[('read-cold-preflight-refusal-r1.py', 8244, '192fefeb4458ff7535405c7966c0798a50811ee779bcb9e654b25dd4216dcce9'), ('launch-cold-preflight-refusal-r1.py', 8192, 'fd4fa265d1ee256499274f1a7f693bc7d03307161f5397450afeacf51e923f43'), ('cold-preflight-refusal-read-r1-transport.json', 2645, 'dc2258e293fc2a01c205a3e8b1d3a14c277591d7ee3fc7010b7889ec2213ec13'), ('cold-preflight-refusal-read-r1-stdout.bin', 0, 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'), ('cold-preflight-refusal-read-r1-stderr.bin', 89, 'bb1baff8d04e3f237081b05e7d66f8345e56784211fed513f2c5371f28565f34'), ('refusal-read-invocation-intent-r1.json', 336, 'a9ad63e33601148f408a6b88eb6564a1aa0d5004a3a2c985c7985f51b399b1b8'), ('actual-envelope-failure-r1.json', 17431, '7edab6d3346d7a54b058e80715bb6771ec5e223ace2c003695b0bf47c53a632e'), ('actual-refusal-read-submission-r1.json', 2243, '85ddd965a2a56d88d1a717b2e55044192058a08ea3bfe1546526e451ce41f399'), ('full-bound-public-readback-r1.json', 4565, 'd36e1990d270af3b49c052f364e110d514279b4cf5826b6944f090c44107759e')]
for priorName,priorSize,priorSHA in PRIOR_BINDINGS:
 priorPath=PRIOR_BASE/priorName;priorStat=priorPath.lstat()
 assert stat.S_ISREG(priorStat.st_mode) and not priorPath.is_symlink()
 priorBytes=priorPath.read_bytes();assert len(priorBytes)==priorSize and hashlib.sha256(priorBytes).hexdigest()==priorSHA
priorReadClosureObservations=[]
for priorIdentity in [2236874,2236875,2236876]:
 priorObservation={"identity":priorIdentity,"notSignalAuthority":True}
 for priorLabel,priorFn in [("pidState",os.kill),("groupState",os.killpg)]:
  try:priorFn(priorIdentity,0);priorObservation[priorLabel]="PRESENT"
  except ProcessLookupError:priorObservation[priorLabel]="ESRCH"
  except PermissionError:priorObservation[priorLabel]="EPERM"
 assert priorObservation["pidState"]==priorObservation["groupState"]=="ESRCH",priorObservation
 priorReadClosureObservations.append(priorObservation)
r={"schema":"pinkha-heading-cold-preflight-independent-read-transport/1","source":"d4712b7042d0928f902e1b06a5cf114c685291bd","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"remoteSourceSHA256":hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),"readScope":"Complete actual cold preflight refusal phase","nativeDispatched":False,"fileBackedStdin":True,"remoteReadDeadlineSeconds":90,"outerWaitSeconds":120,"state":"preparing"}
r["priorReadFailure"]={"job":"job_b62240074f84","proofSHA256":"7edab6d3346d7a54b058e80715bb6771ec5e223ace2c003695b0bf47c53a632e","freshGCPNumericObservations":priorReadClosureObservations,"remoteReaderPID":"UNKNOWN_NOT_EMITTED","noPriorRemoteNumericClosureClaim":True}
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
 assert value["schema"]=="pinkha-heading-cold-preflight-full-phase-read-transport/1"
 compressed=base64.b64decode(value["gzipBase64"],validate=True)
 assert len(compressed)==value["gzipBytes"]<=49*1024**2 and hashlib.sha256(compressed).hexdigest()==value["gzipSHA256"]
 import gzip,stat
 raw=gzip.decompress(compressed)
 assert len(raw)==value["rawBytes"]<=48*1024**2 and hashlib.sha256(raw).hexdigest()==value["rawSHA256"]
 document=json.loads(raw)
 assert document["schema"]=="pinkha-heading-cold-preflight-full-phase-read/1"
 assert document["allCurrentControllerGroupAbsent"] and len(document["locks"])==3 and all(x["free"] for x in document["locks"])
 assert document["nativeDispatched"] is False and document["grammarDispatched"] is False and document["actualTestCounts"] is None and document["managedLeaseAbsent"]
 assert document["sourceInputsRehashed"]==301 and document["phaseLogicalBytes"]<=32*1024**2
 archive=BASE/"complete-phase-read-r2.json.gz"
 with archive.open("xb") as f:f.write(compressed)
 copyRoot=BASE/"actual-phase-originals";copyRoot.mkdir(exist_ok=False)
 nodes=document["phaseNodes"];assert len(nodes)==document["phaseNodeCount"]<=256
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
 with (BASE/"controller-cold-r1-dispatch.json").open("xb") as f:f.write(dispatchRaw)
 metadata={key:value for key,value in document.items() if key not in {"phaseNodes","dispatchRawBase64"}}
 metadata["phaseNodes"]=[{key:value for key,value in node.items() if key!="contentBase64"} for node in nodes]
 metadata["compressedCompleteOriginals"]={"path":str(archive),"bytes":len(compressed),"sha256":hashlib.sha256(compressed).hexdigest()}
 metadata["notFullArchiveCustody"]=True
 metadata["qualificationBoundary"]="Complete actual phase regular bytes and recorded POSIX metadata, controller group/three locks and301 original source hashes; no full xattr/archive or native acceptance claim."
 proof=BASE/"actual-preflight-refusal-independent-read-r2.json"
 with proof.open("x") as f:json.dump(metadata,f,sort_keys=True,indent=2);f.write("\n")
 r["remoteSummary"]={"proofPath":str(proof),"proofBytes":proof.stat().st_size,"proofSHA256":hashlib.sha256(proof.read_bytes()).hexdigest(),"completePhaseGzipSHA256":value["gzipSHA256"],"phaseNodeCount":document["phaseNodeCount"],"phaseFileCount":document["phaseFileCount"],"phaseLogicalBytes":document["phaseLogicalBytes"],"allCurrentControllerGroupAbsent":True,"allThreeLocksFree":True,"nativeDispatched":False,"actualTestCounts":None,"sourceInputsRehashed":301}
 r["remotePhaseClosure"]="ACTUAL_PREFLIGHT_REFUSAL_CONTROLLER_GROUP_AND_THREE_LOCKS_OBSERVED"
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
