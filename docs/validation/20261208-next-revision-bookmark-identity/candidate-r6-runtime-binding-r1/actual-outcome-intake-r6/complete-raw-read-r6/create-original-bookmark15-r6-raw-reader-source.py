from pathlib import Path
import json,hashlib,ast,base64,os,stat,datetime,sys
def sha(b):return hashlib.sha256(b).hexdigest()

def read(p):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();z=p.lstat();assert(a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mode,z.st_uid,z.st_gid,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 return b

def row(p,b=None):
 p=Path(p);b=read(p) if b is None else b;return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlobSHA':hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()}

def write(p,b):
 p=Path(p)
 with p.open('xb') as f:f.write(b)
 assert read(p)==b
 return row(p,b)

def funcs(t):
 l=t.splitlines(keepends=True)
 return {n.name:''.join(l[n.lineno-1:n.end_lineno]) for n in ast.parse(t).body if isinstance(n,ast.FunctionDef)}

def deriv(src,dst,ops):
 old=read(src).decode();new=old;steps=[]
 for a,b,count in ops:
  assert new.count(a)==count,(str(src),a[:100],new.count(a),count)
  before=sha(new.encode());positions=[];cursor=0
  while True:
   at=new.find(a,cursor)
   if at<0:break
   positions.append(at);cursor=at+len(a)
  edits=[{'beforeOffset':at,'afterOffset':at+i*(len(b)-len(a)),'old':a,'new':b} for i,at in enumerate(positions)]
  new=new.replace(a,b)
  steps.append({'old':a,'new':b,'count':count,'edits':edits,'beforeSHA256':before,'afterSHA256':sha(new.encode())})
 back=new
 for op in reversed(steps):
  assert sha(back.encode())==op['afterSHA256']
  for e in reversed(op['edits']):
   at=e['afterOffset'];assert back[at:at+len(e['new'])]==e['new']
   back=back[:at]+e['old']+back[at+len(e['new']):]
  assert sha(back.encode())==op['beforeSHA256']
 assert back==old
 plans[Path(dst)]=new.encode();chains.append({'original':row(src),'output':row(dst,new.encode()),'operations':steps,'wholeInverseExact':True})
 return new

B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
R=B/'engine-bookmark-candidate-r6-runtime-binding-r1'
D=R/'execution-bound-r1'
P=D/'actual-outcome-intake-r6/complete-raw-read-r6'
OLD=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing/candidate/actual-outcome-intake-r5/complete-raw-read-r5'
G=B/'root-bookmark-candidate-r6-live-allocation-integration-r1/root-one-original-bookmark15-r6-native-grant-r1.json'
gb=read(G);assert sha(gb)=='3cb9bbbf8d41a29b3f14af9ba27ed6289d4660648251d7c489c4ac0b0073035a'
grant=json.loads(gb);assert grant['operator']['agent']=='agent-e5f3e53795564c35a8d9e0db3f7368b4' and grant['authorizedNative']['attempt']=='bookmark-candidate-r6-20261208'
assert 'necessary original terminal/custody reader' in ' '.join(grant['terminalObligations'])
assert not os.path.lexists(P)
native=B/'revision-bookmark-native-execution/bookmark-candidate-r6-20261208'
receipt=read(native/'receipt.json');assert sha(receipt)=='1d5690f39e5006465076adbaf4120d1396e909fc187fd59404e3b930fa66d5a1'
r=json.loads(receipt);assert r['allLocalProcessesClosed'] and r['allRemoteProcessesClosed'] and not r['closure_pending']
assert r['nativeResult']['actualCases']['complete15'] and r['nativeResult']['tests_run']==15 and r['nativeResult']['nativeExit']==0
assert r['nativeResult']['actualCases']['passed']==15 and r['nativeResult']['actualCases']['failed']==0 and r['nativeResult']['error'] is None
protected=[row(p) for p in sorted(OLD.iterdir()) if p.is_file()]
protected += [row(p) for p in sorted(native.iterdir()) if p.is_file()] + [row(G)]
for fn,h in [('actual-failure-mac1-r2.py','b8ed6d0a116a22519133785daf1d2de8c1f29d07d99ccbbbfc6301ea4663f18e'),('launch-actual-failure-read-r1.py','dd37a39ba23a0c39eaf063162a4bd240dfe9ea687de6df87d6c3ad52b8d75bdb'),('authorized-one-raw-read-invocation-bookmark15-r5.template.py','f1f8a7c82cc5237500770c493316fb13c33469a4fdc1afdfd11226f87f6c500d')]:
 assert sha(read(OLD/fn))==h
P.mkdir(parents=True)
plans={};chains=[]
reader=deriv(OLD/'actual-failure-mac1-r2.py',P/'actual-failure-mac1-r2.py',[
('/Users/m1/builds/pinkha-next-revision-bookmark-identity-candidate-r5-255b921a','/Users/m1/builds/pinkha-next-revision-bookmark-identity-candidate-r6-255b921a',1),
('/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/candidate-r5','/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/candidate-r6',1),
('bookmark-candidate-r5-20261208','bookmark-candidate-r6-20261208',6)])
launcher=deriv(OLD/'launch-actual-failure-read-r1.py',P/'launch-actual-failure-read-r1.py',[(str(OLD),str(P),1)])
assert funcs(reader)==funcs(read(OLD/'actual-failure-mac1-r2.py').decode())
assert funcs(launcher)==funcs(read(OLD/'launch-actual-failure-read-r1.py').decode())
assert len(funcs(reader))==2 and len(funcs(launcher))==4
for p,b in plans.items():write(p,b)
readerRow=row(P/'actual-failure-mac1-r2.py');launcherRow=row(P/'launch-actual-failure-read-r1.py')
grantRow=write(P/G.name,gb)
proof={'schema':'pinkha.bookmark15.original-r6-raw-reader-whole-inverse/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'agent':'agent-e5f3e53795564c35a8d9e0db3f7368b4','run':'chat-3c33b21eeb3f4aae90058dc1f3074308','originalNativeJob':'job_ae6744ec8810','originalGrant':row(G),'grantReaderAuthorization':grant['terminalObligations'][1],'wholeForwardReverseExact':True,'chains':chains[:],'allTwoReaderAndFourLauncherHelpersExact':True,'fileLimitBytes':12*1024**2,'rawLimitBytes':16*1024**2,'remoteRSSLimitBytes':192*1024**2,'deadlinesSeconds':[30,50,60,90],'readOnly':True,'nativeInvocationsAuthorized':0,'automaticRetry':False,'physicalCleanup':False,'resourceRelease':False,'remoteArchiveTraversal':False,'originalNativeOuter':row(native/'receipt.json'),'remoteExpectedBindings':r['remoteSnapshot']['files'],'protectedOriginals':protected,'rawCanonicalPayloadPublicationPermitted':False,'historicalReaderNamesAndLabelsRetained':True}
pr=write(P/'whole-original-reader-inverse-r1.json',(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode())
plans={};chains=[]
inv=deriv(OLD/'authorized-one-raw-read-invocation-bookmark15-r5.template.py',P/'authorized-one-raw-read-invocation-bookmark15-r6.template.py',[
(str(OLD),str(P),1),
('b8ed6d0a116a22519133785daf1d2de8c1f29d07d99ccbbbfc6301ea4663f18e',readerRow['sha256'],1),
('dd37a39ba23a0c39eaf063162a4bd240dfe9ea687de6df87d6c3ad52b8d75bdb',launcherRow['sha256'],1),
('8f04e0cbda9a6dc58e61613e42be2a05a3a81aa39a00b886c6f744adf1b2e44b',pr['sha256'],1),
('root-one-original-bookmark15-candidate-r5-native-grant-r1.json',G.name,1),
('e56eb235d3646db4eb41fbcfa4a6105ddc028e42f681ad6847a4761290649248',sha(gb),3),
('job_d5d8f598d0ce','job_ae6744ec8810',1)])
ast.parse(inv)
assert funcs(inv)==funcs(read(OLD/'authorized-one-raw-read-invocation-bookmark15-r5.template.py').decode())
ir=write(P/'authorized-one-raw-read-invocation-bookmark15-r6.template.py',inv.encode())
ipr=write(P/'whole-one-use-invoker-literal-inverse-r6.json',(json.dumps({'schema':'pinkha.bookmark15.original-r6-one-use-invoker-inverse/1','chains':chains,'originalMechanismUnchanged':True,'grant':grantRow,'reader':readerRow,'launcher':launcherRow,'nativeInvocationsAuthorized':0,'automaticRetry':False},sort_keys=True,indent=2)+'\n').encode())
author=write(P/'create-original-bookmark15-r6-raw-reader-source.py',Path(__file__).read_bytes())
for x in protected:assert row(x['path'])==x
safe={'schema':'pinkha.bookmark15-r6-original-terminal-intake-preparation/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'job':'job_ae6744ec8810','nativeResult':r['nativeResult'],'originalOuter':row(native/'receipt.json'),'rawSSHExit':r['rawSSHExit'],'supervisorExit':r['supervisorExit'],'allLocalProcessesClosed':r['allLocalProcessesClosed'],'allRemoteProcessesClosed':r['allRemoteProcessesClosed'],'supervisorMemoryOutcome':'UNQUALIFIED_PENDING_FULL_RAW_RECEIPT','resourceHoldMiB':[2624,2304],'reader':readerRow,'launcher':launcherRow,'invoker':ir,'nativeReplayAuthorized':False,'privateOriginalsRemainPrivate':True,'canonicalRawPayloadsOmitted':True,'publicationBoundary':'Only own exact reader sources, controls and hashes; all native raw/canonical receipts remain private.'}
sr=write(P/'SAFE_ORIGINAL_OUTCOME_AND_READ_SCOPE.json',(json.dumps(safe,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
rows=[readerRow,launcherRow,grantRow,pr,ir,ipr,author,sr]
prefix='docs/validation/20261208-next-revision-bookmark-identity/candidate-r6-runtime-binding-r1/actual-outcome-intake-r6/complete-raw-read-r6/'
packet={'base':'bf9855a78583ae45e9e1ded8300e79dc0051be88','entries':[dict(x,localPath=x['path'],path=prefix+Path(x['path']).name) for x in rows]}
pkt=write(P/'safe-source-publication-inputs-r6.json',(json.dumps(packet,ensure_ascii=False,sort_keys=True)+'\n').encode())
print(json.dumps({'reader':readerRow,'launcher':launcherRow,'inverse':pr,'invoker':ir,'invokerInverse':ipr,'author':author,'safeOutcome':sr,'packet':pkt,'protectedFiles':len(protected),'fullSafePublicationBytes':sum(x['bytes'] for x in rows),'macReadInvocations':0,'entries':packet['entries']}))
