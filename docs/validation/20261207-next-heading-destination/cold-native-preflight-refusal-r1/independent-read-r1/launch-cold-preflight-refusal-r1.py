import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback
ROOT_READ_GRANT_SHA256="e91bf1432d18b04258662551c385e2d882fba4d8bf84b0741e0596c06e2e0e3e"
assert len(ROOT_READ_GRANT_SHA256)==64 and all(c in "0123456789abcdef" for c in ROOT_READ_GRANT_SHA256),"Source-only read transport requires exact Root authority"
BASE=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-preflight-refusal-r1/independent-read-r1")
SCRIPT=BASE/"read-cold-preflight-refusal-r1.py"
assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()=='192fefeb4458ff7535405c7966c0798a50811ee779bcb9e654b25dd4216dcce9'
RECEIPT=BASE/"cold-preflight-refusal-read-r1-transport.json"
OUT=BASE/"cold-preflight-refusal-read-r1-stdout.bin"
ERR=BASE/"cold-preflight-refusal-read-r1-stderr.bin"
assert not any(p.exists() for p in [RECEIPT,OUT,ERR])
r={"schema":"pinkha-heading-cold-preflight-independent-read-transport/1","source":"d4712b7042d0928f902e1b06a5cf114c685291bd","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"remoteSourceSHA256":hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),"readScope":"Complete actual cold preflight refusal phase","nativeDispatched":False,"fileBackedStdin":True,"remoteReadDeadlineSeconds":90,"outerWaitSeconds":120,"state":"preparing"}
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
 assert OUT.stat().st_size<=8*1024**2 and ERR.stat().st_size<=1024**2
 value=json.loads(OUT.read_bytes())
 assert value["schema"]=="pinkha-heading-cold-preflight-full-phase-read-transport/1"
 compressed=base64.b64decode(value["gzipBase64"],validate=True)
 assert len(compressed)==value["gzipBytes"]<=4*1024**2 and hashlib.sha256(compressed).hexdigest()==value["gzipSHA256"]
 import gzip,stat
 raw=gzip.decompress(compressed)
 assert len(raw)==value["rawBytes"]<=48*1024**2 and hashlib.sha256(raw).hexdigest()==value["rawSHA256"]
 document=json.loads(raw)
 assert document["schema"]=="pinkha-heading-cold-preflight-full-phase-read/1"
 assert document["allCurrentControllerGroupAbsent"] and len(document["locks"])==3 and all(x["free"] for x in document["locks"])
 assert document["nativeDispatched"] is False and document["grammarDispatched"] is False and document["actualTestCounts"] is None and document["managedLeaseAbsent"]
 assert document["sourceInputsRehashed"]==301 and document["phaseLogicalBytes"]<=32*1024**2
 archive=BASE/"complete-phase-read-r1.json.gz"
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
 proof=BASE/"actual-preflight-refusal-independent-read-r1.json"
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
