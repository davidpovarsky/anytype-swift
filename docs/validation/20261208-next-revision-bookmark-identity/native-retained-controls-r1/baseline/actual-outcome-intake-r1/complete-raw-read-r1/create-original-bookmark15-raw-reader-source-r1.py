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

B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');A=B/'anytypecore-four-fixture-cohort-preclaim'
OLD=A/'candidate-r5-actual-outcome-intake-r1'
N=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r1';P=N/'baseline/actual-outcome-intake-r1/complete-raw-read-r1'
I=json.loads(sys.argv[1]);assert not os.path.lexists(P)
HB=Path('/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-3c33b21eeb3f4aae90058dc1f3074308.json')
h=json.loads(read(HB));assert h['agent_id']=='agent-e5f3e53795564c35a8d9e0db3f7368b4' and h['run']=='chat-3c33b21eeb3f4aae90058dc1f3074308'
originals=[('actual-failure-mac1-r2.py','5459baf61e4b1544cf08f46c23656586fde92f6a58bb7b219df11a23adf0d0d2'),('launch-actual-failure-read-r1.py','8dccfe10817bbe372fe588622d33218b69679da85407e05559e14144c3cde2ee')]
for name,d in originals:assert sha(read(OLD/name))==d
X=B/'revision-bookmark-native-execution/bookmark-baseline-r1-20261208/receipt.json';rb=read(X);assert sha(rb)=='46cf5432f8028d7ac4cc1ca4b97d73a3b88d10257b8816e976d95f20f92d9d50';r=json.loads(rb)
assert r['state']=='finished' and r['allRemoteProcessesClosed'] and r['allLocalProcessesClosed']
assert r['nativeResult']['actualCases']['complete15'] and (r['nativeResult']['actualCases']['passed'],r['nativeResult']['actualCases']['failed'])==(13,2)
plans={};chains=[]
reader=deriv(OLD/'actual-failure-mac1-r2.py',P/'actual-failure-mac1-r2.py',[
('/Users/m1/builds/pinkha-next-anytypecore-cohort40-candidate-r5-255b921a','/Users/m1/builds/pinkha-next-revision-bookmark-identity-baseline-r1-255b921a',1),
('/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r5','/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/baseline-r1',1),
('core40-candidate-r5-20261208','bookmark-baseline-r1-20261208',6),
('.anytypecore-cohort40-owner.json','.revision-bookmark-owner.json',1),
('pinkha-next-anytypecore-cohort40-255b921a','pinkha-next-revision-bookmark-255b921a',2),
('pinkha.anytypecore-cohort40-actual-failure-raw-read/1','pinkha.revision-bookmark15-actual-baseline-raw-read/1',1)])
launcher=deriv(OLD/'launch-actual-failure-read-r1.py',P/'launch-actual-failure-read-r1.py',[
(str(OLD),str(P),1),
('pinkha-anytypecore-cohort40-actual-failure-readonly-transport/1','pinkha-revision-bookmark15-actual-baseline-readonly-transport/1',1)])
assert funcs(reader)==funcs(read(OLD/'actual-failure-mac1-r2.py').decode()) and len(funcs(reader))==2
assert funcs(launcher)==funcs(read(OLD/'launch-actual-failure-read-r1.py').decode()) and len(funcs(launcher))==4
for body in (reader,launcher):ast.parse(body)
for token in ['s.st_size<=12*1024**2','total<=16*1024**2','len(phase_nodes)<=256','signal.alarm(30)','192*1024**2']:assert token in reader
for token in ['signal.alarm(60)','50-(time.monotonic()-START)','StrictHostKeyChecking=yes','start_new_session=True']:assert token in launcher
P.mkdir();written=[write(p,b) for p,b in plans.items()]
inv={'schema':'pinkha.bookmark15.original-complete-raw-reader-literal-inverse/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'ownerAgent':'agent-e5f3e53795564c35a8d9e0db3f7368b4','run':'chat-3c33b21eeb3f4aae90058dc1f3074308','chains':chains,'wholeForwardAndReverseExact':True,'allTwoReaderAndFourLauncherHelpersUnchanged':True,'freshAsana':I['asana'],'freshGit':I['git'],'freshHB':{'path':str(HB),'sha256':sha(read(HB)),'agent_id':h['agent_id'],'run':h['run'],'stage':h.get('stage')},'nativeInvocations':0,'macInvocations':0,'actualReadGrant':None}
ir=write(P/'whole-original-reader-inverse-r1.json',(json.dumps(inv,sort_keys=True,indent=2)+'\n').encode())
prop={'schema':'pinkha.bookmark15.original-full-raw-reader-source-proposal/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'ownerAgent':inv['ownerAgent'],'run':inv['run'],'conversation':'conv-255b921ab603498188a57fe1ea49dfdb','purpose':'Read all original direct baseline receipts and raw Native stdout/stderr/logs to classify the eight actual suite failures, preserve13PASS2FAIL and bind complete native archive dimensions. No cache traversal or test replay.','actualJob':'job_02b99b6412d8','actualGCPReceipt':row(X,rb),'actualGCPIntake':row(N/'baseline/actual-outcome-intake-r1/complete-original-seven-gcp-body-intake-r1.json'),'sources':written,'wholeInverse':ir,'knownExactMacReceiptAndControlBindings':r['remoteSnapshot']['files'],'original13MacIdentityClosure':r['remoteSnapshot']['processes'],'originalTwoLocalSSHClosure':r['localClosure'],'actualMethodCounts':{'started':15,'terminal':15,'passed':13,'failed':2,'skipped':0,'suiteFailures':8,'suiteUnexpected':2,'nativeExit':1},'unchangedOriginalBounds':{'perFileBytes':12*1024**2,'aggregateRawBytes':16*1024**2,'phaseNodes':256,'readerSeconds':30,'transportWaitSeconds':50,'transportAlarmSeconds':60,'readerRSSBytes':192*1024**2,'sentinelMaximumSeconds':90},'sourceOnly':True,'actualReadGrant':None,'actualAuthority':'UNBOUND_ONE_READ_REQUIRED','newNativeAllocationMiB':0,'candidateAuthorized':False,'retryAuthorized':False,'ownerReleaseInferred':False,'classification':'Original full raw responses, receipts with canonical lease bodies and archives remain private GCP/Mac-only; only source and explicitly sanitized own outcome references may be published.'}
pr=write(P/'SOURCE_PROPOSAL.json',(json.dumps(prop,sort_keys=True,indent=2)+'\n').encode())
ar=write(P/'create-original-bookmark15-raw-reader-source-r1.py',Path(__file__).read_bytes())
for name,d in originals:assert sha(read(OLD/name))==d
rows=written+[ir,pr,ar];prefix='docs/validation/20261208-next-revision-bookmark-identity/native-retained-controls-r1/baseline/actual-outcome-intake-r1/complete-raw-read-r1/'
packet={'base':I['git'],'entries':[dict(x,localPath=x['path'],path=prefix+Path(x['path']).name,content=read(x['path']).decode()) for x in rows]}
pub=write(P/'publication-inputs-r1.json',(json.dumps(packet,sort_keys=True)+'\n').encode())
print(json.dumps({'written':rows,'publicationPacket':pub,'nativeInvocations':0,'macInvocations':0}))
