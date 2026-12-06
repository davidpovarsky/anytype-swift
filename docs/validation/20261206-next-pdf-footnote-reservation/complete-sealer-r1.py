#!/usr/bin/env python3
"""Package existing terminal PDF evidence; no export, build, or test invocation."""
import pathlib,json,hashlib,subprocess,datetime,os,fcntl,tarfile,io,stat,re,ctypes,errno,shutil,collections
B=pathlib.Path('/Users/m1/builds/pinkha-next-pdf-footnote-reservation-255b921a')
C=B/'coordination'; R=B/'candidate'; SOURCE='2970b83ad9b8359d13eeb7a0c44b9fecfca8af95'
LABEL='pinkha-pdf-note-reservation-complete-20261206'
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def rawsha(x):return hashlib.sha256(x).hexdigest()
def read(p):return json.loads(pathlib.Path(p).read_text())
def save(name,obj):
 p=C/name;d=(json.dumps(obj,indent=2,sort_keys=True)+'\n').encode()
 if p.exists():assert p.read_bytes()==d,str(p)
 else:p.write_bytes(d)
 return p
def git(*args):
 r=subprocess.run(['git','-C',str(R),*args],capture_output=True,timeout=30)
 assert r.returncode==0,(args,r.stderr);return r.stdout
def checked(n):
 p=pathlib.PurePosixPath(n);assert not p.is_absolute() and '..' not in p.parts;return p
assert git('rev-parse','HEAD').decode().strip()==SOURCE and not git('status','--porcelain').strip()
phaseNames=['baseline-r1','candidate-r1','candidate-r2-no-dispatch','candidate-r3']
expectedHashes=['78106714675255606ac10252f5f47854a2bc1c7a4a0bb67d6f91d998d51df93e','bfe84782a182c60003da3bc91409322e04b6fc76cce15c864a8c2d7cde6b4153','9fd66e322bbfbd164454700789b047644c97cdd49db1341fbf9f3b9ad903d9b7','62184a70b909c264edc5928155904ea88a9872f5e58027037669efd482e35db7']
files={}; maps={}; totalNested=0
for phase,expected in zip(phaseNames,expectedHashes):
 sealPath=C/(phase+'-seal.json');s=read(sealPath);p=pathlib.Path(s['packet'])
 assert s['sha256']==expected==sha(p) and p.stat().st_size==s['bytes']
 with tarfile.open(p,'r:gz') as t:
  members=t.getmembers()
  assert all(m.isfile() for m in members),phase
  names=[m.name for m in members];assert len(names)==len(set(names))==s['regularMembers']
  manifestBytes=t.extractfile(s['manifestMember']).read()
  assert rawsha(manifestBytes)==s['manifestSHA256']
  manifest=json.loads(manifestBytes);ix=manifest['files'];assert len(ix)==s['indexedMembers']
  prefix=s['manifestMember'][:-len('manifest.json')]
  assert set(names)=={prefix+n for n in ix}|{s['manifestMember']}
  for m in members:
   checked(m.name)
   if m.name==s['manifestMember']:continue
   rel=m.name[len(prefix):];w=ix[rel];h=hashlib.sha256();size=0
   with t.extractfile(m) as f:
    for block in iter(lambda:f.read(1024*1024),b''):h.update(block);size+=len(block)
   assert h.hexdigest()==w['sha256'] and size==w['bytes'],(phase,rel)
  md=C/(phase+'-packet-manifest.json')
  if md.exists():assert md.read_bytes()==manifestBytes
  else:md.write_bytes(manifestBytes)
  files['manifests/'+md.name]=md
  special=[n for n in ix if n.startswith('metadata/') or (n.count('/')<=1 and not n.startswith('current-dependency-inputs/'))]
  maps[phase]={'seal':s,'packetOuterMember':'packets/'+p.name,'manifestSchema':manifest['schema'],'indexField':'files','prefix':prefix,
   'importantMembers':{n:ix[n] for n in special},'prefixCounts':dict(collections.Counter(n.split('/')[0] for n in ix))}
  if phase=='candidate-r2-no-dispatch':
   assert len([n for n in ix if n.startswith('current-source-inputs/')])==284
   assert len([n for n in ix if n.startswith('current-dependency-inputs/')])==417
   maps[phase]['sourceInputs']={'prefix':prefix+'current-source-inputs/','count':284,'mapMember':prefix+'reconciliation.json','field':'sourceInputs','meaning':'Current read-only bytes, not executed inputs'}
   maps[phase]['kitInputs']={'prefix':prefix+'current-dependency-inputs/','count':417,'mapMember':prefix+'reconciliation.json','field':'dependencyInputs'}
   maps[phase]['receiptMember']=prefix+'controller.stdout'
   maps[phase]['reconciliationMember']=prefix+'reconciliation.json'
   maps[phase]['nativeMethods']=0;maps[phase]['outcome']='NO_DISPATCH'
  else:
   assert len([n for n in ix if n.startswith('native/source-inputs/')])==284
   assert len([n for n in ix if n.startswith('native/dependency-inputs/TorahInspectorKit/')])==417
   maps[phase]['sourceInputs']={'prefix':prefix+'native/source-inputs/','count':284,'mapMember':prefix+'native/inputs-before.json','afterMember':prefix+'native/inputs-after.json'}
   maps[phase]['kitInputs']={'prefix':prefix+'native/dependency-inputs/TorahInspectorKit/','count':417,'mapMember':prefix+'native/dependency-before.json','afterMember':prefix+'native/dependency-after.json'}
   maps[phase]['receiptMember']=prefix+'native/result-controller.json';maps[phase]['logMember']=prefix+'native/native-test.log'
   maps[phase]['reconciliationMember']=prefix+'metadata/'+phase+'-native-reconciliation.json'
   if phase in ['candidate-r1','candidate-r3']:
    assert len([n for n in ix if n.startswith('native/additional-source-inputs/')])==34
    maps[phase]['originalReferenceInputs']={'prefix':prefix+'native/additional-source-inputs/','count':34,'mapMember':prefix+'native/additional-inputs-before.json','afterMember':prefix+'native/additional-inputs-after.json'}
   if phase in ['baseline-r1','candidate-r3']:
    assert len([n for n in ix if n.startswith('native/sealed-native-products/PinkhaKitTests.xctest/')])==38
    maps[phase]['executedBinary']={'prefix':prefix+'native/sealed-native-products/PinkhaKitTests.xctest/','count':38,'mapMember':prefix+'native/binary-manifest.json'}
   else:
    maps[phase]['compileOnlyProducts']={'archiveMember':prefix+'native/compile-only-products.tar.gz','manifestMember':prefix+'native/compile-only-products-manifest.json','nodes':121,'regularFiles':88,'executedMethods':0}
  files['packets/'+p.name]=p;files['seals/'+sealPath.name]=sealPath
  rp=pathlib.Path(s['reconciliation']);assert sha(rp)==s['reconciliationSHA256'];files['reconciliations/'+rp.name]=rp
  totalNested+=s['regularMembers']
# Match actual raw XCTest summaries without conflating failures with a total assertion denominator.
outcomes={}
for phase,wantMethods,wantFailures,wantExit in [('baseline-r1',2,72,1),('candidate-r1',0,None,1),('candidate-r3',9,0,0)]:
 x=read(B/phase/'result-controller.json');log=(B/phase/'native-test.log').read_text()
 found=re.findall(r"Test Case '-\[[^\]]+ (test[^ \]]+)\]' (started|passed|failed)",log)
 states={state:[name for name,s in found if s==state] for state in ['started','passed','failed']}
 assert states['started']==x['startedMethods'] and states['passed']==x['passedMethods'] and states['failed']==x['failedMethods']
 assert len(states['started'])==wantMethods and x['testExit']==wantExit
 sums=[[int(v) for v in row] for row in re.findall(r'Executed (\d+) tests?, with (\d+) failures? \((\d+) unexpected\)',log)]
 if wantFailures is not None:assert [wantMethods,wantFailures,0] in sums
 else:assert not sums and 'extraneous argument label' in log
 outcomes[phase]={'source':x['source'],'methods':states,'assertionFailures':wantFailures,'nativeExit':x['testExit'],'rawCaseSummaries':sums,
  'receiptSHA256':sha(B/phase/'result-controller.json'),'logSHA256':sha(B/phase/'native-test.log'),'inputsStable':x['inputsStable'],'dependencyStable':x['dependencyStable'],'additionalInputsStable':x.get('additionalInputsStable'),'closureVerifiedAtNativeEnd':x['ownedClosureVerified'],
  'phases':x['phases'],'binary':x.get('binary'),'sourceCount':x['inputCount'],'kitCount':x['dependencyCount']}
blocked=read(C/'candidate-r2-no-dispatch-reconciliation.json')
assert blocked['outcome']=='NO_DISPATCH' and blocked['methodsExecuted']==0 and blocked['nativeLeaseNeverCreated']
outcomes['candidate-r2-no-dispatch']={'source':SOURCE,'outcome':'NO_DISPATCH','methodsExecuted':0,'nativeLeaseNeverCreated':True,'originalStdoutSHA256':blocked['originalStdoutSHA256'],'cause':blocked['cause'],'receiptMeaning':'Raw stdout/admission only; no native receipt manufactured'}
# Current checks of captured own child identities, lease, locks and exact live bundle.
r=read(B/'candidate-r3/result-controller.json');lib=ctypes.CDLL('/usr/lib/libproc.dylib',use_errno=True)
lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int];lib.proc_listpids.restype=ctypes.c_int
closure=[]
for x in r['phases']:
 pid=x['pid'];v={}
 for k,fn in [('pid',os.kill),('group',os.killpg)]:
  try:fn(pid,0);v[k]='PRESENT_DO_NOT_SIGNAL'
  except ProcessLookupError:v[k]='ESRCH'
 assert v=={'pid':'ESRCH','group':'ESRCH'},v
 a=(ctypes.c_int*262144)();ctypes.set_errno(0);n=lib.proc_listpids(2,pid,a,ctypes.sizeof(a))
 assert n==0 and ctypes.get_errno() in [0,errno.ESRCH]
 closure.append({'phase':x['phase'],'pid':pid,'pgid':pid,'checks':v,'numericGroupBytes':n})
rec=read(C/'candidate-r3-native-reconciliation.json');lp=pathlib.Path(rec['leasePath']);lease=read(lp)
assert lease['agent_id']=='agent-ebb7b5e133444fe2b05edab1e3730b6d' and lease['state']=='finished' and lease['closure_state']=='verified' and not lease.get('closure_pending')
locks=[]
for name in rec['locksAvailable']:
 p=pathlib.Path(name);assert p.is_file()
 with p.open('r') as f:
  fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(name);fcntl.flock(f,fcntl.LOCK_UN)
assert len(locks)==4
expected=read(B/'candidate-r3/binary-manifest.json')
def binary(root):
 out={}
 for p in sorted(pathlib.Path(root).rglob('*')):
  if p.is_symlink():out[str(p.relative_to(root))]={'symlink':os.readlink(p)}
  elif p.is_file():out[str(p.relative_to(root))]={'bytes':p.stat().st_size,'sha256':sha(p),'mode':stat.S_IMODE(p.stat().st_mode)}
 return out
assert len(expected)==38 and binary(r['binary']['original'])==expected==binary(r['binary']['sealed'])
snap=C/'complete-finished-candidate-lease.json';d=lp.read_bytes()
if snap.exists():assert snap.read_bytes()==d
else:snap.write_bytes(d)
cl=save('complete-current-custody.json',{'schema':'pinkha-note-reservation-complete-current-custody/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'source':SOURCE,'ownProcesses':closure,'locksAvailable':locks,'leasePath':str(lp),'leaseSHA256':sha(lp),'leaseSnapshot':snap.name,
 'binaryManifestSHA256':sha(B/'candidate-r3/binary-manifest.json'),'binaryMembers':38,'liveAndSealedEqual':True,'liveBinaryHeldForIndependentRootVerification':True,'nativeRerun':False})
q=read(C/'candidate-r3-actual-quantitative-comparison.json')
assert len(q['baseline']['modes'])==8 and len(q['candidate']['modes'])==8 and len(q['candidate']['keepGroupModes'])==4
assert len(q['candidate']['originalBitmapPairs'])==23 and q['candidate']['exactOriginalNativeLineRecords']==979 and q['candidate']['maxOriginalAbsoluteOriginDelta']==0
spec=read(B/'candidate-r3-final-spec.json');refs=read(B/'candidate-r3/additional-inputs-before.json')
assert len(refs)==34 and sum(x['bytes'] for x in refs.values())==107626084
unchanged=read(C/'candidate-r3-original-source-inverse.json')
qualification=save('complete-worker-qualification.json',{'schema':'pinkha-note-reservation-complete-worker-qualification/1','source':SOURCE,
 'phaseOutcomes':outcomes,'quantitativeProof':{'file':'candidate-r3-actual-quantitative-comparison.json','sha256':sha(C/'candidate-r3-actual-quantitative-comparison.json')},
 'sourceInverseProof':{'file':'candidate-r3-original-source-inverse.json','sha256':sha(C/'candidate-r3-original-source-inverse.json')},
 'candidateMethods':9,'candidateAssertionFailures':0,'baselineMethods':2,'baselineAssertionFailures':72,
 'originalReferenceCount':34,'originalReferenceBytes':107626084,'originalReferences':refs,'candidateOriginalBitmapPairs':23,'nativeLineRecords':979,
 'originalCopy804':'OPEN','originalColor69':'OPEN','fullApp':'NOT_RUN','rootIndependentVerification':'PENDING',
 'nativeRerun':False,'resourceMetricNote':'Sampled aggregate RSS and separate Darwin wait4 maximum RSS are retained as separate observations.'})
mapfile=save('complete-packet-map.json',{'schema':'pinkha-note-reservation-complete-packet-map/1','source':SOURCE,'nested':maps,
 'nestedRegularMembers':totalNested,'nestedIndexedMembers':sum(v['seal']['indexedMembers'] for v in maps.values()),
 'originalOracleRetainedCustody':{'packet':'/Users/m1/builds/pinkha-next-pdf-styled-footnote-255b921a/delivery/pinkha-pdf-long-styled-footnote-complete-20261206.tar.gz','sha256':'bb0d44546eba4b5fa10c904102f8d1a798fe343806dbde868257ad78d0894570','rootProofSHA256':'d94ac84e942143a8427c57889646535f1c6d5b18bb980d71a3a952df48dcca35','regenerated':False},
 'currentClosureMember':'metadata/'+cl.name,'quantitativeMember':'metadata/candidate-r3-actual-quantitative-comparison.json','qualificationMember':'metadata/'+qualification.name})
for name in ['complete-packet-map.json','complete-worker-qualification.json','complete-current-custody.json','complete-finished-candidate-lease.json',
 'candidate-r3-original-source-inverse.json','candidate-r3-actual-quantitative-comparison.json','postflight-reader-r1.py','postflight-reader-r2.py','postflight-reader-r3.py','postflight-reader-r3-inputs.json','postflight-reader-corrections.json',
 'candidate-r3-frozen-delta.json','candidate-r3-wrapper-newline-ast-proof.json','candidate-r2-evidence-publication.json']:
 files['metadata/'+name]=C/name
for name in ['baseline-r1-final-spec.json','candidate-r1-final-spec.json','candidate-r2-final-spec.json','candidate-r3-final-spec.json']:
 p=B/name
 if p.exists():files['specs/'+name]=p
for name in ['run-baseline-r1.py','run-candidate-r1-final.py','run-candidate-r2-final.py','run-candidate-r3-final.py']:
 files['wrappers/'+name]=C/name
files['metadata/complete-sealer-r1.py']=pathlib.Path(__file__)
files['metadata/source-compile-correction.json']=R/'docs/validation/20261206-next-pdf-footnote-reservation/heading-control-compile-correction.json'
expectedGrowth=sum(p.stat().st_size for p in files.values())+16*1024*1024
assert expectedGrowth<300*1024*1024
disk=shutil.disk_usage(B);assert disk.free>expectedGrowth+4*1024**3
index={n:{'bytes':p.stat().st_size,'sha256':sha(p),'mode':stat.S_IMODE(p.stat().st_mode)} for n,p in files.items()}
record={'schema':'pinkha-note-reservation-complete-packet/1','source':SOURCE,'files':index,'nestedPhases':phaseNames,'nestedRegularMembers':totalNested,
 'candidateMethods':9,'candidateAssertionFailures':0,'baselineMethods':2,'baselineAssertionFailures':72,
 'rootIndependentVerification':'PENDING','originalCopy804':'OPEN','originalColor69':'OPEN','nativeRerun':False}
manifestBytes=(json.dumps(record,indent=2,sort_keys=True)+'\n').encode();mp=C/'complete-packet-manifest.json';assert not mp.exists();mp.write_bytes(manifestBytes)
packet=B/'delivery'/(LABEL+'.tar.gz');assert not packet.exists()
with tarfile.open(packet,'w:gz',compresslevel=3) as t:
 for name,p in sorted(files.items()):t.add(p,arcname=LABEL+'/'+name,recursive=False)
 info=tarfile.TarInfo(LABEL+'/manifest.json');info.size=len(manifestBytes);info.mode=0o644;t.addfile(info,io.BytesIO(manifestBytes))
with tarfile.open(packet,'r:gz') as t:
 ms=t.getmembers();assert all(m.isfile() for m in ms) and len(ms)==len(index)+1
 names=[m.name for m in ms];assert len(names)==len(set(names))
 for m in ms:
  h=hashlib.sha256();size=0
  with t.extractfile(m) as f:
   for block in iter(lambda:f.read(1024*1024),b''):h.update(block);size+=len(block)
  n=m.name[len(LABEL)+1:]
  w={'bytes':len(manifestBytes),'sha256':rawsha(manifestBytes)} if n=='manifest.json' else index[n]
  assert size==w['bytes'] and h.hexdigest()==w['sha256'],n
assert all(sha(p)==index[n]['sha256'] and p.stat().st_size==index[n]['bytes'] for n,p in files.items())
assert git('rev-parse','HEAD').decode().strip()==SOURCE and not git('status','--porcelain').strip()
seal={'schema':'pinkha-note-reservation-complete-seal/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':SOURCE,'packet':str(packet),
 'bytes':packet.stat().st_size,'sha256':sha(packet),'manifestMember':LABEL+'/manifest.json','manifestSHA256':rawsha(manifestBytes),
 'regularMembers':len(index)+1,'indexedMembers':len(index),'nestedRegularMembers':totalNested,'nestedIndexedMembers':sum(v['seal']['indexedMembers'] for v in maps.values()),
 'phaseCount':4,'candidateMethods':9,'candidateAssertionFailures':0,'sourceInputsPerPhase':284,'kitInputsPerPhase':417,'originalReferences':34,'originalBitmapPairs':23,'executedBinaryMembers':38,
 'allOuterAndNestedMembersReadBack':True,'rootIndependentVerification':'PENDING','completeMapSHA256':sha(mapfile),'qualificationSHA256':sha(qualification),'currentCustodySHA256':sha(cl),'nativeRerun':False,
 'artifactAdmission':{'diskFreeObserved':disk.free,'estimatedAdditionalBytes':expectedGrowth,'declaredOwnArtifactDiskCap':300*1024*1024,'noNewNativeAllocation':True}}
sp=save('complete-seal.json',seal)
print(json.dumps({'seal':seal,'sealPath':str(sp),'sealSHA256':sha(sp),'phaseCounts':{k:v['seal']['regularMembers'] for k,v in maps.items()}}))
