# Root-only invocation draft; fill only from the separately authorized actual source/stage/qualification.
ROOT_PREPARATION_AUTHORIZED = None
STAGE_BYTES = None
STAGE_SHA256 = None
PREPARATION_INVENTORY_BYTES = None
PREPARATION_INVENTORY_SHA256 = None
COORDINATION_REFERENCE = None
assert ROOT_PREPARATION_AUTHORIZED is True, 'source-template-has-no-preparation-authority'
assert type(COORDINATION_REFERENCE) is str and 0 < len(COORDINATION_REFERENCE) <= 4096
import os,pathlib,stat,hashlib,json,datetime,fcntl,time,signal,subprocess,sys
assert os.getuid()==os.geteuid()==501 and sys.platform=='darwin' and not sys.flags.optimize
os.umask(0o077)
B=pathlib.Path('/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor');I=B/'managed-complete-884-producer-input-r5';C=I/'root-controls';H=B/'managed-complete-884-producer-input-r4'
R=pathlib.Path('/Users/m1/builds/notebook-managed-complete-v1-9b78060c-20261202-r3');G=pathlib.Path('/Users/m1/caches/anytapy-go1.27.4-build');M=pathlib.Path('/Users/m1/caches/anytapy-go-mod')
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,n,h):
 s=p.lstat();assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_uid==501 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o600
 b=p.read_bytes();t=p.lstat();assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns)
 assert (len(b),sha(b))==(n,h),str(p)
 return json.loads(b) if p.suffix=='.json' else b
def pin(p,n,h):read(p,n,h);return {'path':str(p),'bytes':n,'sha256':h}
def write(p,v):
 assert p.parent.resolve()==p.parent and p.parent.stat().st_uid==501 and not p.parent.stat().st_mode&0o077
 b=(json.dumps(v,sort_keys=True,indent=2)+'\n').encode();assert len(b)<=32768
 with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 return pin(p,len(b),sha(b))
def identity(p):
 s=p.lstat();assert p.resolve()==p and stat.S_ISDIR(s.st_mode) and s.st_uid==501 and not s.st_mode&0o022
 return {'path':str(p),'device':s.st_dev,'inode':s.st_ino,'uid':s.st_uid,'gid':s.st_gid,'mode':stat.S_IMODE(s.st_mode)}
def timed(signum,frame):raise TimeoutError('root preparation precheck deadline before original preparer')
signal.signal(signal.SIGALRM,timed);signal.alarm(80)
read(C/'prepare_r5_admission_inventory_r4.py',33644,'e4b8767e517d4f8ba2837736ea4b307b46f5bb57c0c96d3852cab9b4e0efcffe')
read(C/'dispatch_r5_inventory_r4.py',21900,'29e239b59ccd3d10d125eb2863b254c94146e0b59cf922f2781073a648b68295')
assert type(STAGE_BYTES) is int and 0 < STAGE_BYTES <= 32768
stage=read(C/'static-root-controls-stage-inventory-r4.json',STAGE_BYTES,STAGE_SHA256)
assert stage['schema']=='pro02-r5-root-static-controls-stage-v1' and stage['state']=='EXACT_TWELVE_ROOT_CONTROLS_STAGED_NO_CACHE_OR_PRODUCER_EXECUTION'
assert len(stage['files'])==12 and stage['original64Restaged'] is False and stage['nativeSourceFilesCopied']==0
assert all(stage[k] is False for k in ('cacheCreated','mapInvoked','producerInvoked','rootAdmissionWritten'))
staged={q['path']:q for q in stage['files']};assert len(staged)==12
wrapper_review=staged[str(I/'source-proofs/r5-inventory-revision-root-source-review-r4.json')]
preparer_review=staged[str(I/'source-proofs/r5-inventory-revision-preparer-root-source-review-r4.json')]
for q in (wrapper_review,preparer_review):assert set(q)=={'path','bytes','sha256'} and type(q['bytes']) is int and 0<q['bytes']<=131072
specs={
 'pairTerminalRootReview':(H/'source-proofs/paired-r2-terminal-root-review.json',8937,'6001405021a2f9ffa4d866959d493e582d9199ac87882faaf0e9a802e86d973d'),
 'nativeTerminalCopy':(H/'source-proofs/paired-r2-native-result.json',5631,'73bd562954cef0aee134fc10b385551d52e767f189bbf589edc26fe86c5064c7'),
 'relayTerminalCopy':(H/'source-proofs/paired-r2-relay-result.json',83255,'4980041e773ed3b64b91058f0ce3d6297f5e273baafdae59eb72d9285c90e164'),
 'wrapperSourceReview':(I/'source-proofs/r5-inventory-revision-root-source-review-r4.json',wrapper_review['bytes'],wrapper_review['sha256']),
 'preparerSourceReview':(I/'source-proofs/r5-inventory-revision-preparer-root-source-review-r4.json',preparer_review['bytes'],preparer_review['sha256']),
 'buildCacheCreation':(I/'source-proofs/fresh-build-cache-root-proof.json',3461,'abb73d9d4e46253bc78ddbcf1c39d2b3240bb30760e564c7d914fb83b4779dcd'),
 'retentionMapping':(I/'reuse-proofs/root-r4-retention-mapping.json',2967,'237881785e8cd1fb26b06b967a390d77f3a84937a935e6e640e86140055e6fa8'),
 'preparationInventory':(I/'reuse-proofs/r4-preparation-current-inventory-r4.json',PREPARATION_INVENTORY_BYTES,PREPARATION_INVENTORY_SHA256)}
proofs={k:pin(*v) for k,v in specs.items()};pair=read(*specs['pairTerminalRootReview']);creation=read(*specs['buildCacheCreation']);prepared=read(*specs['preparationInventory'])
assert pair['resourceHandbackEligible'] and pair['nativeOwnedGroupDrained'] and pair['macOwnedGroupsAndObservedDescendantsGone']
assert creation['state']=='ROOT_CREATED_FRESH_EMPTY_PROJECT_BUILD_CACHE' and creation['empty'] and creation['allocatedBytes']==0 and creation['warmCacheReused'] is False
assert prepared['state']=='ROOT_QUALIFIED_R4_PREPARATION_CURRENT_INVENTORY' and prepared['retentionMappingSHA256']==proofs['retentionMapping']['sha256']
assert prepared['observationKind']=='READ_ONLY_RETAINED_SLICE_REOBSERVATION' and prepared['actualExitCode']==0 and prepared['r5Admitted'] is False
for p in [C/'preparation-request-inventory-r4.json',I/'source-proofs/current-peer-reconciliation-inventory-r4.json',I/'root-request-inventory-r4.json',I/'current-inventory-inventory-r4.json',I/'cache-ownership-inventory-r4.json',I/'capacity-admission-inventory-r4.json',I/'root-producer-admission-inventory-r4.json',I/'root-producer-input-preparation-inventory-r4.json',I/'root-dispatch.json',B/'managed-complete-884-producer-r5',R/'slices/simulator']:
 assert not os.path.lexists(p),str(p)
locks=[];fdlist=[]
try:
 for p,mode,inode in [(G.parent/'.scaleway-cache-maintenance.lock',fcntl.LOCK_SH,36187052),(B/'managed-complete-go-cache.lock',fcntl.LOCK_EX,106925434)]:
  s=p.lstat();assert p.resolve()==p and stat.S_ISREG(s.st_mode) and (s.st_dev,s.st_ino,s.st_uid,s.st_nlink)==(16777232,inode,501,1)
  fd=os.open(p,(os.O_RDONLY if mode==fcntl.LOCK_SH else os.O_RDWR)|os.O_NOFOLLOW);fdlist.append(fd)
  if mode==fcntl.LOCK_SH:
   until=time.monotonic()+55
   while True:
    try:fcntl.flock(fd,mode|fcntl.LOCK_NB);break
    except BlockingIOError:
     assert time.monotonic()<until,'maintenance-busy-before-preparation-request'
     time.sleep(min(.2,max(0,until-time.monotonic())))
  else:fcntl.flock(fd,mode|fcntl.LOCK_NB)
  assert (os.fstat(fd).st_dev,os.fstat(fd).st_ino)==(s.st_dev,s.st_ino)
  locks.append({'path':str(p),'device':s.st_dev,'inode':s.st_ino,'uid':s.st_uid})
 identities={str(p):identity(p) for p in (R,I,M,G)}
 for p,inode,mode in [(R,107491139,0o700),(I,108379024,0o700),(M,99727585,0o755),(G,108590259,0o700)]:
  assert (identities[str(p)]['device'],identities[str(p)]['inode'],identities[str(p)]['mode'])==(16777232,inode,mode)
 assert (creation['device'],creation['inode'])==(16777232,108590259) and not any(G.iterdir())
 ps=subprocess.check_output(['/bin/ps','-axo','pid=,ppid=,pgid=,uid=,lstart=,command='],text=True,timeout=5);compilers=[]
 for line in ps.splitlines():
  f=line.strip().split(None,9);assert len(f)==10
  if int(f[0])==os.getpid():continue
  argv=f[9];exe=argv.split()[0];name=pathlib.Path(exe).name
  assert not any(str(p) in argv for p in (R,G,M,B/'complete-direct-mac-r2-evidence',B/'complete-status-drain-runtime-r2'))
  assert name not in ('go','gomobile','gobind') and '/go/pkg/tool/' not in exe and '/anytapy-go1.27.4/' not in exe
  if any(s in name for s in ('xcodebuild','swift-frontend','swift-build','swift-test','clang')):
   compilers.append({'pid':int(f[0]),'uid':int(f[3]),'start':' '.join(f[4:9]),'executable':exe,'argvSHA256':sha(argv.encode()),'scope':'independent Apple process outside root/cache scope; uncertainty retained'})
 allocated={str(p):int(subprocess.check_output(['/usr/bin/du','-sk',str(p)],text=True,timeout=10).split()[0])*1024 for p in (R,I,G,M)}
 assert allocated[str(G)]==0 and allocated[str(M)]==1522262016
 initial=allocated[str(R)]+allocated[str(I)];free=int(subprocess.check_output(['/bin/df','-k','/System/Volumes/Data'],text=True,timeout=5).splitlines()[-1].split()[3])*1024
 required=6*(1<<30)+max(16*(1<<20),4*(1<<30)-initial)
 print(json.dumps({'state':'R5_ROOT_CURRENT_PREPARATION_PRECHECK','freeDiskBytes':free,'initialChargedBytes':initial,'requiredFreeBytes':required,'requestsWritten':False}),flush=True)
 assert initial+16*(1<<20)<=4*(1<<30) and free>=required,'current-capacity-refusal-before-preparation-request'
 now=datetime.datetime.now(datetime.timezone.utc)
 assert 0<=(now-datetime.datetime.fromisoformat(prepared['observedUTC'])).total_seconds()<=900
 ref=COORDINATION_REFERENCE
 peers={'schema':'pro02-managed-complete-r5-current-peer-reconciliation-v1','state':'ROOT_RECONCILED_CURRENT_PEER_ALLOCATION','observedUTC':now.isoformat(),'remainingPeerGrowthBytes':2*(1<<30),'memoryForecastBytes':2*(1<<30),'maximumOwnedRSSBytes':4*(1<<30),'cacheExclusiveUseReconciled':True,'pairAllocationClosed':True,'coordinationReference':ref,'uncertaintyAllowanceNotGlobalIdleness':True,'actualRootOwnerEvidence':{'locksHeldDuringObservation':locks,'directories':identities,'allocationBytes':allocated,'freeDiskBytes':free,'requiredFreeBytes':required,'activeRootOrCacheReferences':[],'nativeCompilerReferences':[],'independentAppleProcesses':compilers,'processCensusSHA256':sha(ps.encode()),'pairTerminalRootReview':proofs['pairTerminalRootReview'],'buildCacheCreation':proofs['buildCacheCreation'],'retentionMapping':proofs['retentionMapping'],'preparationInventory':proofs['preparationInventory']}}
 peer_pin=write(I/'source-proofs/current-peer-reconciliation-inventory-r4.json',peers)
 request={'schema':'pro02-managed-complete-r5-root-preparation-request-v1','state':'ROOT_AUTHORIZED_ONE_R5_INPUT_PREPARATION','controlSourceCommit':'d3210a504518813c6980b8f45bc9323bf21e0343','deadlineUTC':(now+datetime.timedelta(seconds=3500)).isoformat(),'remainingPeerGrowthBytes':2*(1<<30),'maximumOwnedRSSBytes':4*(1<<30),'coordinationReference':ref,'peerReconciliation':peer_pin,**proofs}
 assert len(request)==16
 request_pin=write(C/'preparation-request-inventory-r4.json',request)
 print(json.dumps({'state':'ROOT_AUTHORIZED_ONE_R5_INPUT_PREPARATION','request':request_pin,'peerReconciliation':peer_pin,'deadlineUTC':request['deadlineUTC'],'producerAdmitted':False}),flush=True)
finally:
 for fd in reversed(fdlist):os.close(fd)
 signal.alarm(0)
python=pathlib.Path(sys.executable).resolve();assert str(python)=='/opt/homebrew/Cellar/python@3.12/3.12.16/Frameworks/Python.framework/Versions/3.12/bin/python3.12'
os.execv(str(python),[str(python),'-I','-B',str(C/'prepare_r5_admission_inventory_r4.py'),'--request-sha256',request_pin['sha256']])
