import pathlib,subprocess,os,signal,sys,json,hashlib,datetime,base64,traceback
ROOT_READ_GRANT_SHA256="2e0c806d3d241c56d7fe1a09ed45088f728506990eeeafaa3c086026cec6d0d2"
assert len(ROOT_READ_GRANT_SHA256)==64 and all(c in "0123456789abcdef" for c in ROOT_READ_GRANT_SHA256),"Source-only read transport requires exact Root authority"
BASE=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r5-admission-refusal-r1/actor77946-closure-r1")
SCRIPT=BASE/"read-heading-r5-controller77946-closure-r1.py"
assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest()=='4b242d0cc6d737a0d7777ec409ea1412120052251e2ef36d4782626f296d916f'
RECEIPT=BASE/"controller77946-closure-transport-r1.json"
OUT=BASE/"controller77946-closure-stdout-r1.bin"
ERR=BASE/"controller77946-closure-stderr-r1.bin"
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
METADATA_READER_BINDINGS += json.loads('[{"bytes":439025,"gitBlob":"00f785266c059a5ed494e6f8dafd05fdac0dc865","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/independent-closure-r1/metadata-explanation-r1/execution/stderr.txt","sha256":"e2534f2ebbf703ac20148c5c912cea74d0906636c4fb9abac583061b33ab9e4c"},{"bytes":83739,"gitBlob":"580c2e6af6462ee074fc8cb19ee21b63c6041e64","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/independent-closure-r1/metadata-explanation-r1/execution/receipt.json","sha256":"c43d2e876db59f266b3ca00e49d7c6d6296a5eb8314652251ab3472d30481392"},{"bytes":0,"gitBlob":"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/independent-closure-r1/metadata-explanation-r1/execution/stdout.txt","sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"},{"bytes":542,"gitBlob":"1ed3f75e5a3356fdcbd42e23c84e121baab5df20","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/independent-closure-r1/metadata-explanation-r1/current-state-metadata-explanation-invocation-intent-r1.json","sha256":"d7f869260e3e0ea18652e541c43c0394dbdfcd34dcfad23f33340e5b8c713bb0"},{"bytes":58665,"gitBlob":"3b948e55516e67e62229119966bf25dd125d7c8f","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/independent-closure-r1/metadata-explanation-r1/read-current-originals-metadata-explanation-r2.py","sha256":"eb587513cce335f30cfcc59c19a909b548a28a5efcc978f3f7ce1c470bbf224d"},{"bytes":13720,"gitBlob":"f38d1842445b8d47668ad9bf8ea9fca28af40aed","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/independent-closure-r1/metadata-explanation-r1/launch-current-originals-metadata-explanation-r2.py","sha256":"521eae27b41b5795c5ef1f1faccbf673f2b770b24991b6077a52ff25f1ab0bc0"},{"bytes":3589,"gitBlob":"cb5e55c9e0134647f64d88fbf20788dfbfb9fe61","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/independent-closure-r1/metadata-explanation-r1/invoke-one-heading-current-state-metadata-explanation-r2.py","sha256":"cd549a01a2ba63338add7d40b2f0292a90285d27c88510d778415ab32f202bf7"},{"bytes":6574,"gitBlob":"14380828eacff1a29421c017c9742b0abdf90123","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/independent-closure-r1/metadata-explanation-r1/root-one-metadata-explanation-read-grant-r1.json","sha256":"4c656a166b652e473e3ba1d5606e845a196160307c2a390047630dae69879f8a"},{"bytes":4097,"gitBlob":"7caac622010743cd277a180d5e2de74618dbdb01","path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r2-current-metadata-custody-r2/independent-closure-r1/metadata-explanation-r1/actor261-closure-r1/actual-reader261-origin-binding-r1.json","sha256":"df490409798ad656211c71104e7b667bc60e2cd5eaabf8f33eb7badd09cd808a"},{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r5-current-peers-transport-final/native-cold-r5-current-peers-transport.json","bytes":6344,"sha256":"ebd61b517e7a8c1d8efd7878a884b58f82417710e38223d660277df95e9cb7fe","gitBlob":"603b2b1af55be5688096d97ea4997d3432db8e27"},{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r5-current-peers-transport-final/native-cold-r5-current-peers-stdout.bin","bytes":3845,"sha256":"253b24d60faa0d3dda39699bd2f83d153d0c69fa2ad6eefa9b8e0c8b758e6d9a","gitBlob":"42e1a2935fbf4d47ee7f1e33cb11aaad1d165708"},{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r5-current-peers-transport-final/native-cold-r5-current-peers-stderr.bin","bytes":0,"sha256":"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","gitBlob":"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"},{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r5-current-peers-transport-final/native-invocation-started-r5-current-peers.json","bytes":519,"sha256":"73f6cdde237c2634df5f98d02b2df702ca645c01c2698ce4ed7e11d1b5aa9ab1","gitBlob":"fdec88a55da5ed9ca0335a6b74d7cba5c56f5bc9"},{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r5-current-peers-transport-final/actual-native-terminal-r5.json","bytes":1218,"sha256":"401563abd7688a879e78080b00edb946c4aa1e34887853744c29d30988cb75d6","gitBlob":"78da2bc4cbb9ac5f773fb70168f5e8c5d2688df9"},{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r5-current-peers-transport-final/actual-native-r5-admission-refusal-gcp-intake-r1.json","bytes":15053,"sha256":"fc51c50e086b5088971c2e101d40c1decf59e512c6507f0dbaf758819fd405cd","gitBlob":"7d60b792641ce9f032564c6231cd830c3a0511fd"},{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r5-current-peers-transport-final/complete-native-activation-public-readback-r5.json","bytes":8648,"sha256":"a987e7e5f7b5526590a392fa532cf48d0bb989aac1b50ae8d0387b97721058bc","gitBlob":"73f3d5b8a59f2d98b28051f00ba71af67c4a4ef1"},{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r5-current-peers-bound-r1/run-heading-destination10-mac1-cold-r5-current-peers.py","bytes":131342,"sha256":"cc7c4e6397c33fd6b288c2c1c63f785f94380c9e2b7f53cd9e1801c3e3411ebf","gitBlob":"bfbb7a3909d3086ea9c9ca4936662c6adabb0a45"},{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r5-current-peers-bound-r1/native-spec-cold-r5-current-peers.json","bytes":88029,"sha256":"dd1eb9777184fd90ab7301aab1e279f833e378b8d053d609def484108a6ad380","gitBlob":"b843c2dbb4718734593a552f598d3c6f43845971"},{"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-native-r5-root-activation-r1/root-one-cold-native-activation-r5.json","bytes":8433,"sha256":"5825329f8024aeb7cfe5f87e8a1eba07ca0595278fa1a1e6c673f82cd780bdf2","gitBlob":"8b7ac5c96a5f1a6aa17bdbeb9fcb03aa4a5c82f0"}]')
for metadataItem in METADATA_READER_BINDINGS:
 metadataPath=pathlib.Path(metadataItem["path"]);metadataStat=metadataPath.lstat()
 assert stat.S_ISREG(metadataStat.st_mode) and not metadataPath.is_symlink()
 metadataBytes=metadataPath.read_bytes()
 assert len(metadataBytes)==metadataItem["bytes"] and hashlib.sha256(metadataBytes).hexdigest()==metadataItem["sha256"]
 if metadataPath.name=="actual-reader261-origin-binding-r1.json":
  metadataValue=json.loads(metadataBytes);assert metadataValue["readerPID"]==metadataValue["readerPGID"]==261
priorReadClosureObservations=[]
for priorIdentity in [2695498,2695491,2695499]:
 priorObservation={"identity":priorIdentity,"notSignalAuthority":True}
 for priorLabel,priorFn in [("pidState",os.kill),("groupState",os.killpg)]:
  try:priorFn(priorIdentity,0);priorObservation[priorLabel]="PRESENT"
  except ProcessLookupError:priorObservation[priorLabel]="ESRCH"
  except PermissionError:priorObservation[priorLabel]="EPERM"
 assert priorObservation["pidState"]==priorObservation["groupState"]=="ESRCH",priorObservation
 priorReadClosureObservations.append(priorObservation)
r={"schema":"pinkha-heading-r5-controller77946-closure-ssh/1","source":"d4712b7042d0928f902e1b06a5cf114c685291bd","started":datetime.datetime.now(datetime.timezone.utc).isoformat(),"remoteSourceSHA256":hashlib.sha256(SCRIPT.read_bytes()).hexdigest(),"readScope":"Only exact emitted admission-refused R5 controller77946 current numeric absence and three recorded locks; no payload/archive read","nativeDispatched":False,"fileBackedStdin":True,"remoteReadDeadlineSeconds":90,"outerWaitSeconds":120,"state":"preparing"}
r["priorNativeFailure"]={"job":"job_2ebe3b58abb9","proofSHA256":"fc51c50e086b5088971c2e101d40c1decf59e512c6507f0dbaf758819fd405cd","freshGCPNumericObservations":priorReadClosureObservations,"actualRemoteControllerPID":77946,"noNativeReplay":True}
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
 assert value["schema"]=="pinkha-heading-r5-controller77946-current-closure/1"
 assert value["boundPriorMetadataProof"]=={"bytes":3845,"sha256":"253b24d60faa0d3dda39699bd2f83d153d0c69fa2ad6eefa9b8e0c8b758e6d9a"}
 assert value["boundPriorMetadataTransportSHA256"]=="ebd61b517e7a8c1d8efd7878a884b58f82417710e38223d660277df95e9cb7fe"
 assert value["priorControllerPID"]==value["priorControllerPGID"]==77946
 assert len(value["currentNumericObservations"])==1 and value["allCurrentNumericObservationsAbsent"] is True
 row=value["currentNumericObservations"][0]
 assert row["pid"]==row["pgid"]==77946 and row["pidState"]==row["groupState"]=="ESRCH" and not row["groupMembers"] and row["notSignalAuthority"] is True
 assert value["allThreeLocksFree"] is True and len(value["locks"])==3 and all(x["free"] for x in value["locks"])
 assert value["originalCustodyPID"] is None and value["originalCustodyCurrentNumericClosureClaimed"] is False
 assert value["historicalPhysicalIdentityContinuity"]=="FAILED" and value["metadataChangeCause"]=="UNATTRIBUTED"
 assert value["nativeInvocations"]==0 and value["MacSourceOrMetadataWrites"] is False and value["nonzeroSignalsSent"] is False
 assert value["fullPrivateCacheCustodyComplete"] is False and value["resourceRelease"] is False and value["thisReaderFreshAbsenceClaimed"] is False
 proof=BASE/"actual-controller77946-closure-r1.json"
 with proof.open("x") as f:json.dump(value,f,sort_keys=True,indent=2);f.write("\n")
 r["remoteSummary"]={"proofPath":str(proof),"proofBytes":proof.stat().st_size,"proofSHA256":hashlib.sha256(proof.read_bytes()).hexdigest(),
  "priorControllerPID":77946,"priorControllerPGID":77946,"allCurrentNumericObservationsAbsent":True,"allThreeLocksFree":True,
  "thisReaderPID":value["thisReaderPID"],"thisReaderPGID":value["thisReaderPGID"],"thisReaderFreshAbsenceClaimed":False,
  "originalCustodyPID":None,"originalCustodyCurrentNumericClosureClaimed":False,"resourceRelease":False}
 r["remotePhaseClosure"]="EXACT_R5_CONTROLLER77946_ABSENT_AND_THREE_RECORDED_LOCKS_FREE"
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
