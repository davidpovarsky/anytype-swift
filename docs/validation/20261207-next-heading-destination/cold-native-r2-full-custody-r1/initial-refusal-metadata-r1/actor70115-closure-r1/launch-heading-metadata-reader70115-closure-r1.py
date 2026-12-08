import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback
ROOT_READ_GRANT_SHA256="563caaf948360afd672294d57bdbc2b0211e4c9cedfd048dffc7c35c9ed19700"
assert len(ROOT_READ_GRANT_SHA256)==64 and all(c in "0123456789abcdef" for c in ROOT_READ_GRANT_SHA256),"Source-only read transport requires exact Root authority"
BASE=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/actor70115-closure-r1")
SCRIPT=BASE/"read-heading-metadata-reader70115-closure-r1.py"
assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()=='5ed2026d6bc70eb0f43b66caeab1677ce5d72ec2d429f541b66566ed742b522a'
RECEIPT=BASE/"reader70115-closure-transport-r1.json"
OUT=BASE/"reader70115-closure-stdout-r1.bin"
ERR=BASE/"reader70115-closure-stderr-r1.bin"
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

METADATA_READER_BINDINGS=json.loads('[{"bytes":236682,"gitBlob":"dbaf896760b94ec490b6eab2da225014ecf5f469","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/actual-heading-custody-initial-refusal-r1.json","sha256":"b33a42938b96a406bee8b43640b4b2001cb84d6b50cc5f92d19a50be01dd24cf"},{"bytes":23390,"gitBlob":"508e529c5a434ad02a5b81e337558df961102219","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/root-complete-actual-refusal-metadata-review-r1.json","sha256":"1b2fe32b7345c26350dcd7b829086673cc8b818d98a7d65d2c64c7ae2a7a7f27"},{"bytes":24469,"gitBlob":"e85522748b664775be3bb40a91fcca2571779bd2","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/complete-actual-metadata-read-validation-r1.json","sha256":"01dc5f0b92bf54cf9e8140699271bccc1aea6df1469d9ce6739711d0f1ddf62e"},{"bytes":4953,"gitBlob":"847a215fdc397432daba42dc190d858742693355","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/heading-custody-initial-refusal-transport-r1.json","sha256":"03efe0ba5154cbcb40cccb0f177cb57d59bd393905611567d14ca6e8b62d337b"},{"bytes":526,"gitBlob":"1ca30c22a9fb0753b58b0f59a61901226f923bcd","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/metadata-read-invocation-intent-r1.json","sha256":"b952e8995d3aa4febc50ba57f3171f89309268a5ebf256a8a1e3bbe1feb8e8f4"},{"bytes":3083,"gitBlob":"dfac61534970b142110f198660557501cc63c1a2","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/actual-metadata-read-terminal-r1.json","sha256":"b4bf0d2d2f2bb68be3ecf6ac164480cc24563706e328699a7038b94e98d27162"},{"bytes":21792,"gitBlob":"b2505fc07bbc89c5b7dc25a36a0c37326807479d","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/read-heading-custody-initial-refusal-r1.py","sha256":"90ab6928f2120778cdf5101d0c237bd8713e4e7d05587206160b7d09bd6f8196"},{"bytes":14251,"gitBlob":"d81138619fba7021480980a26ce35dbdb1321882","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-full-custody-r1/initial-refusal-metadata-r1/launch-heading-custody-initial-refusal-r1.py","sha256":"cbe95ced2f982e03518c9228d5558f1b0678eca02705ed56b41eb6c805aa98f0"}]')
for metadataItem in METADATA_READER_BINDINGS:
 metadataPath=pathlib.Path(metadataItem["path"]);metadataStat=metadataPath.lstat()
 assert stat.S_ISREG(metadataStat.st_mode) and not metadataPath.is_symlink()
 metadataBytes=metadataPath.read_bytes()
 assert len(metadataBytes)==metadataItem["bytes"] and hashlib.sha256(metadataBytes).hexdigest()==metadataItem["sha256"]
 if metadataPath.name=="actual-heading-custody-initial-refusal-r1.json":
  metadataValue=json.loads(metadataBytes);assert metadataValue["readerPID"]==metadataValue["readerPGID"]==70115
priorReadClosureObservations=[]
for priorIdentity in [2343113,2343106,2343114,2392331,2392324,2392334,2403966,2403959,2403967]:
 priorObservation={"identity":priorIdentity,"notSignalAuthority":True}
 for priorLabel,priorFn in [("pidState",os.kill),("groupState",os.killpg)]:
  try:priorFn(priorIdentity,0);priorObservation[priorLabel]="PRESENT"
  except ProcessLookupError:priorObservation[priorLabel]="ESRCH"
  except PermissionError:priorObservation[priorLabel]="EPERM"
 assert priorObservation["pidState"]==priorObservation["groupState"]=="ESRCH",priorObservation
 priorReadClosureObservations.append(priorObservation)
r={"schema":"pinkha-heading-metadata-reader70115-closure-ssh/1","source":"d4712b7042d0928f902e1b06a5cf114c685291bd","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"remoteSourceSHA256":hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),"readScope":"Only exact emitted metadata reader70115 current numeric absence and three recorded locks; no payload/archive read","nativeDispatched":False,"fileBackedStdin":True,"remoteReadDeadlineSeconds":90,"outerWaitSeconds":120,"state":"preparing"}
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
 assert OUT.stat().st_size<=64*1024 and ERR.stat().st_size<=1024**2
 value=json.loads(OUT.read_bytes())
 assert value["schema"]=="pinkha-heading-metadata-reader70115-current-closure/1"
 assert value["boundPriorMetadataProof"]=={"bytes":236682,"sha256":"b33a42938b96a406bee8b43640b4b2001cb84d6b50cc5f92d19a50be01dd24cf"}
 assert value["boundPriorMetadataTransportSHA256"]=="03efe0ba5154cbcb40cccb0f177cb57d59bd393905611567d14ca6e8b62d337b"
 assert value["priorReaderPID"]==value["priorReaderPGID"]==70115
 assert len(value["currentNumericObservations"])==1 and value["allCurrentNumericObservationsAbsent"] is True
 row=value["currentNumericObservations"][0]
 assert row["pid"]==row["pgid"]==70115 and row["pidState"]==row["groupState"]=="ESRCH" and not row["groupMembers"] and row["notSignalAuthority"] is True
 assert value["allThreeLocksFree"] is True and len(value["locks"])==3 and all(x["free"] for x in value["locks"])
 assert value["originalCustodyPID"] is None and value["originalCustodyCurrentNumericClosureClaimed"] is False
 assert value["historicalPhysicalIdentityContinuity"]=="FAILED" and value["metadataChangeCause"]=="UNATTRIBUTED"
 assert value["nativeInvocations"]==0 and value["MacSourceOrMetadataWrites"] is False and value["nonzeroSignalsSent"] is False
 assert value["fullPrivateCacheCustodyComplete"] is False and value["resourceRelease"] is False and value["thisReaderFreshAbsenceClaimed"] is False
 proof=BASE/"actual-reader70115-closure-r1.json"
 with proof.open("x") as f:json.dump(value,f,sort_keys=True,indent=2);f.write("\n")
 r["remoteSummary"]={"proofPath":str(proof),"proofBytes":proof.stat().st_size,"proofSHA256":hashlib.sha256(proof.read_bytes()).hexdigest(),
  "priorReaderPID":70115,"priorReaderPGID":70115,"allCurrentNumericObservationsAbsent":True,"allThreeLocksFree":True,
  "thisReaderPID":value["thisReaderPID"],"thisReaderPGID":value["thisReaderPGID"],"thisReaderFreshAbsenceClaimed":False,
  "originalCustodyPID":None,"originalCustodyCurrentNumericClosureClaimed":False,"resourceRelease":False}
 r["remotePhaseClosure"]="EXACT_METADATA_READER70115_ABSENT_AND_THREE_RECORDED_LOCKS_FREE"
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
