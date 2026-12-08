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
N=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r3-anonymous-compact'
P=N/'baseline/actual-outcome-intake-r3/complete-raw-read-r3'
OLD=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r1/baseline/actual-outcome-intake-r1/complete-raw-read-r1'
G=N/'root-one-original-bookmark15-r3-native-grant-r1.json'
gb=read(G);assert sha(gb)=='9eafb41ad11b6dbe14b699d7b4fa4ff37a61ccd21230acadb47ccc11eb1a27c9'
grant=json.loads(gb);assert grant['operator']=='agent-e5f3e53795564c35a8d9e0db3f7368b4' and grant['attempt']=='bookmark-baseline-r3-20261208'
assert 'necessary original full closure/custody reader' in ' '.join(grant['bindingAuthority'])
assert not os.path.lexists(P)
native=B/'revision-bookmark-native-execution/bookmark-baseline-r3-20261208'
receipt=read(native/'receipt.json');assert sha(receipt)=='a5b5ac2dde31328b43fa32141c7ba12778a5334b71087eb7a28a0d872956e435'
r=json.loads(receipt);assert r['allLocalProcessesClosed'] and r['allRemoteProcessesClosed'] and not r['closure_pending']
assert r['nativeResult']['actualCases']['complete15'] and r['nativeResult']['tests_run']==15
protected=[row(p) for p in sorted(OLD.iterdir()) if p.is_file()]
protected += [row(p) for p in sorted(native.iterdir()) if p.is_file()] + [row(G)]
for fn,h in [('actual-failure-mac1-r2.py','634169173d4c9f9c888f1aabee9133123a37c8d91326f5e0ecb076651fe2e471'),('launch-actual-failure-read-r1.py','8f76878b9059b747703377f5c3aa5324eea8d05d6b8818c3e98faf936bec7d9d'),('authorized-one-raw-read-invocation-bookmark15-r1.template.py','697eee2a6a00c4b939ec425d71af72541a153c76bdb58f142b7d977b16774230')]:
 assert sha(read(OLD/fn))==h
P.mkdir(parents=True)
plans={};chains=[]
reader=deriv(OLD/'actual-failure-mac1-r2.py',P/'actual-failure-mac1-r2.py',[
('/Users/m1/builds/pinkha-next-revision-bookmark-identity-baseline-r1-255b921a','/Users/m1/builds/pinkha-next-revision-bookmark-identity-baseline-r3-255b921a',1),
('/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/baseline-r1','/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/baseline-r3',1),
('bookmark-baseline-r1-20261208','bookmark-baseline-r3-20261208',6)])
launcher=deriv(OLD/'launch-actual-failure-read-r1.py',P/'launch-actual-failure-read-r1.py',[(str(OLD),str(P),1)])
assert funcs(reader)==funcs(read(OLD/'actual-failure-mac1-r2.py').decode())
assert funcs(launcher)==funcs(read(OLD/'launch-actual-failure-read-r1.py').decode())
assert len(funcs(reader))==2 and len(funcs(launcher))==4
for p,b in plans.items():write(p,b)
readerRow=row(P/'actual-failure-mac1-r2.py');launcherRow=row(P/'launch-actual-failure-read-r1.py')
grantRow=write(P/G.name,gb)
proof={'schema':'pinkha.bookmark15.original-r3-raw-reader-whole-inverse/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'agent':'agent-e5f3e53795564c35a8d9e0db3f7368b4','run':'chat-3c33b21eeb3f4aae90058dc1f3074308','originalNativeJob':'job_de5e19bcb604','originalGrant':row(G),'grantReaderAuthorization':grant['bindingAuthority'][2],'wholeForwardReverseExact':True,'chains':chains[:],'allTwoReaderAndFourLauncherHelpersExact':True,'fileLimitBytes':12*1024**2,'rawLimitBytes':16*1024**2,'remoteRSSLimitBytes':192*1024**2,'deadlinesSeconds':[30,50,60,90],'readOnly':True,'nativeInvocationsAuthorized':0,'automaticRetry':False,'physicalCleanup':False,'resourceRelease':False,'remoteArchiveTraversal':False,'originalNativeOuter':row(native/'receipt.json'),'remoteExpectedBindings':r['remoteSnapshot']['files'],'protectedOriginals':protected,'rawCanonicalPayloadPublicationPermitted':False}
pr=write(P/'whole-original-reader-inverse-r1.json',(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode())
plans={};chains=[]
inv=deriv(OLD/'authorized-one-raw-read-invocation-bookmark15-r1.template.py',P/'authorized-one-raw-read-invocation-bookmark15-r3.template.py',[
(str(OLD),str(P),1),
('634169173d4c9f9c888f1aabee9133123a37c8d91326f5e0ecb076651fe2e471',readerRow['sha256'],1),
('8f76878b9059b747703377f5c3aa5324eea8d05d6b8818c3e98faf936bec7d9d',launcherRow['sha256'],1),
('29abf5e40114dfab783db696242a31349a9c42e4b296a61c4e79353d5ef2ae07',pr['sha256'],1),
('root-one-original-complete-raw-read-grant-r1.json',G.name,1),
('33d4ad545e985b79c336d5068f5f37cf9e281fad356a0116eec88527dfbb9073',sha(gb),3),
('job_02b99b6412d8','job_de5e19bcb604',1)])
ast.parse(inv)
assert funcs(inv)==funcs(read(OLD/'authorized-one-raw-read-invocation-bookmark15-r1.template.py').decode())
ir=write(P/'authorized-one-raw-read-invocation-bookmark15-r3.template.py',inv.encode())
ipr=write(P/'whole-one-use-invoker-literal-inverse-r3.json',(json.dumps({'schema':'pinkha.bookmark15.original-r3-one-use-invoker-inverse/1','chains':chains,'originalMechanismUnchanged':True,'grant':grantRow,'reader':readerRow,'launcher':launcherRow,'nativeInvocationsAuthorized':0,'automaticRetry':False},sort_keys=True,indent=2)+'\n').encode())
author=write(P/'create-original-bookmark15-r3-raw-reader-source.py',Path(__file__).read_bytes())
for x in protected:assert row(x['path'])==x
safe={'schema':'pinkha.bookmark15-r3-original-terminal-intake-preparation/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'job':'job_de5e19bcb604','nativeResult':r['nativeResult'],'originalOuter':row(native/'receipt.json'),'rawSSHExit':r['rawSSHExit'],'supervisorExit':r['supervisorExit'],'allLocalProcessesClosed':r['allLocalProcessesClosed'],'allRemoteProcessesClosed':r['allRemoteProcessesClosed'],'supervisorMemoryOutcome':'UNQUALIFIED_PENDING_FULL_RAW_RECEIPT','resourceHoldMiB':[2624,2304],'reader':readerRow,'launcher':launcherRow,'invoker':ir,'nativeReplayAuthorized':False,'privateOriginalsRemainPrivate':True,'canonicalRawPayloadsOmitted':True}
sr=write(P/'SAFE_ORIGINAL_OUTCOME_AND_READ_SCOPE.json',(json.dumps(safe,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
rows=[readerRow,launcherRow,grantRow,pr,ir,ipr,author,sr]
prefix='docs/validation/20261208-next-revision-bookmark-identity/native-retained-controls-r3-anonymous-compact/baseline/actual-outcome-intake-r3/complete-raw-read-r3/'
packet={'base':'e6e9b9bb1583c01b52cf2869e0d5fc11c85ae40d','entries':[dict(x,localPath=x['path'],path=prefix+Path(x['path']).name,content=read(x['path']).decode()) for x in rows]}
pkt=write(P/'safe-source-publication-inputs-r3.json',(json.dumps(packet,ensure_ascii=False,sort_keys=True)+'\n').encode())
print(json.dumps({'reader':readerRow,'launcher':launcherRow,'inverse':pr,'invoker':ir,'invokerInverse':ipr,'author':author,'safeOutcome':sr,'packet':pkt,'protectedFiles':len(protected),'fullSafePublicationBytes':sum(x['bytes'] for x in rows),'macReadInvocations':0}))
