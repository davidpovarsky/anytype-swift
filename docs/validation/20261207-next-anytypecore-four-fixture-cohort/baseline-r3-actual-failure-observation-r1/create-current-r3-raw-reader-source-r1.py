from pathlib import Path
import os,json,hashlib,stat,ast,datetime
A=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim')
OLD=A/'baseline-r1-actual-failure-observation-r1'
P=A/'baseline-r3-actual-failure-observation-r1'
D=A/'native-outer-r4-current-pdf-identity/baseline'
E=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-cohort40-native-execution/core40-baseline-r3-20261208')
ROOT=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/core40-current-native-admission-r3-root')
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,h=None):
 a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink()
 b=p.read_bytes();z=p.lstat();assert(a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 if h is not None:assert sha(b)==h,(str(p),sha(b),h)
 return b
def info(p,b):return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlobSHA':hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()}
def fn(b):
 s=b.decode();tree=ast.parse(s);return {n.name:sha(ast.get_source_segment(s,n).encode()) for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def derive(b,ops):
 current=b;proof=[]
 for old,new,count in ops:
  x=old.encode();y=new.encode();assert current.count(x)==count,(old,current.count(x),count)
  before=current;offsets=[];start=0
  while True:
   at=current.find(x,start)
   if at<0:break
   offsets.append(at);start=at+len(x)
  current=current.replace(x,y)
  proof.append({'before':old,'after':new,'count':count,'offsets':offsets,'beforeSHA256':sha(before),'afterSHA256':sha(current)})
 inverse=current
 for op in reversed(proof):
  # Exact indexed positions; source replacement reversal does not rely on global substring guesses.
  old=op['before'].encode();new=op['after'].encode();positions=[v+i*(len(new)-len(old)) for i,v in enumerate(op['offsets'])]
  for at in reversed(positions):
   assert inverse[at:at+len(new)]==new
   inverse=inverse[:at]+old+inverse[at+len(new):]
  assert sha(inverse)==op['beforeSHA256']
 assert inverse==b;ast.parse(current.decode())
 return current,proof
assert not os.path.lexists(P)
grant=read(ROOT/'root-one-original-baseline40-grant-r3.json','0be85a855fe1f075f60dcfb2adb25f2197cabfb03e43d060e5b80cd3748c253d')
g=json.loads(grant);assert g['attempt']=='core40-baseline-r3-20261208' and g['attempts']==1 and not g['candidateAuthorized'] and not g['automaticRetry']
rec=read(E/'receipt.json','24054e768c32babf932f13d96c15b8a5bf4fb57e38b914040fd8917a7141f9b6')
r=json.loads(rec);assert r['state']=='finished' and r['allLocalProcessesClosed'] and r['allRemoteProcessesClosed']
assert r['nativeResult']['nativeDispatched'] is True and r['nativeResult']['resolveExit']==0 and r['nativeResult']['nativeExit']==-15 and r['nativeResult']['tests_run'] is None
assert len(r['remoteSnapshot']['processes'])==51 and all(x['pidAbsent'] and x['groupAbsent'] for x in r['remoteSnapshot']['processes'])
reader=read(OLD/'actual-failure-mac1-r2.py','0e48b53bc0a7c3a364fb3e6c8eb48e64e4321fbca247954d0262240c9769ab3d')
launcher=read(OLD/'launch-actual-failure-read-r1.py','e28fe30532b1975e28df77f5fbe9d5bdf2c9a407e5a35992dfc261972b5c51bf')
child,steps=derive(reader,[
('/Users/m1/builds/pinkha-next-anytypecore-cohort40-baseline-r1-255b921a','/Users/m1/builds/pinkha-next-anytypecore-cohort40-baseline-r3-255b921a',1),
('/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r1','/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/baseline-r3',1),
('core40-baseline-r1-20261207','core40-baseline-r3-20261208',6)])
launch,launch_steps=derive(launcher,[(str(OLD),str(P),1)])
assert fn(reader)==fn(child) and set(fn(child))=={'stable','take'}
assert fn(launcher)==fn(launch) and set(fn(launch))=={'now','probe','interrupt','close'}
frozen=json.loads(read(D/'actual-payload-double-read-r3.json','87c019293b68cc9f1339829cd7a92e59be613fe428779e11cbe80ffa92da8e1e'))['frozenProtectedBeforeAfter']
assert len(frozen)==227
for row in frozen:
 b=read(Path(row['path']),row['sha256']);assert len(b)==row['bytes']
current=[
('original-receipt.json',E/'receipt.json','24054e768c32babf932f13d96c15b8a5bf4fb57e38b914040fd8917a7141f9b6'),
('original-one-native-launch.stdout',E/'one-native-launch.stdout','4998c9a57caf2832f1c3375fa4151983b6efad3c575b0220831d9b029c26a1ea'),
('original-actual-remote-closure.stdout',E/'actual-remote-closure.stdout','bb1fe329bd1fa95b35206f59edde48bf5c8ab11f3e033eb85ff42dc73a946645'),
('actual-original-native-job-r3.json',D/'actual-first-terminal-notification-r3.json','65725800802dc108de4b7bcd563517cb6ce2647a9c8d1952f84b39545c5a903a')]
copies=[(name,path,read(path,h))for name,path,h in current]
heartbeat=Path('/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-3c33b21eeb3f4aae90058dc1f3074308.json')
own=json.loads(read(heartbeat));assert own['agent_id']=='agent-e5f3e53795564c35a8d9e0db3f7368b4'
before={'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'newPath':str(P),'newPathAbsent':not os.path.lexists(P),'ownHeartbeat':own,'branchHeadFreshlyRead':'b749b1f4b5c81163a4b5aa2bddda576f0ad06a31','AsanaTask':'1221258390677659','sourceAgent':own['agent_id'],'sourceRun':own['run'],'NativeInvocations':0,'MacInvocations':0,'authority':info(ROOT/'root-one-original-baseline40-grant-r3.json',grant),'sourcePreparationPurpose':'Existing actual grant postflight: preserve original raw result/diagnosis. Source freeze only; no new SSH authority from this artifact.'}
assert before['newPathAbsent']
P.mkdir()
def write(name,b):
 p=P/name
 with p.open('xb')as f:f.write(b)
 assert read(p)==b
 return info(p,b)
def doc(name,o):return write(name,(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
files=[write('create-current-r3-raw-reader-source-r1.py',Path(__file__).read_bytes()),write('actual-failure-mac1-r2.py',child),write('launch-actual-failure-read-r1.py',launch),doc('fresh-source-ownership-r1.json',before)]
for name,path,b in copies:files.append(write(name,b))
proof={'schema':'pinkha.core40.actual-failure-reader-source-derivation/1','atUTC':before['atUTC'],'sourceOnly':True,'NativeInvocations':0,'MacInvocations':0,'remoteWrites':False,'operator_agent_id':own['agent_id'],'operator_run':own['run'],'originalNativeJob':'job_b33cbbcdaf89','sourcePreparationAuthority':before['authority'],'actualOriginalGCPRecords':[dict(info(path,b),copiedTo=str(P/name))for name,path,b in copies],'bounds':{'perFileBytes':12*1024**2,'rawBytes':16*1024**2,'remoteRSSBytes':192*1024**2,'remoteSeconds':30,'localWaitSeconds':50,'outerSeconds':60,'phaseNodesMaximum':256},'files':[{'parent':str(OLD/'actual-failure-mac1-r2.py'),'parentSHA256':sha(reader),**info(P/'actual-failure-mac1-r2.py',child),'wholeForwardAndReverseEqual':True,'inverse':steps,'allFunctionBodiesUnchanged':True,'functionHashes':fn(child)},{'parent':str(OLD/'launch-actual-failure-read-r1.py'),'parentSHA256':sha(launcher),**info(P/'launch-actual-failure-read-r1.py',launch),'wholeForwardAndReverseEqual':True,'inverse':launch_steps,'allFunctionBodiesUnchanged':True,'functionHashes':fn(launch)}],'frozenControlsProtected':len(frozen),'actualRawReadAuthorizedByThisSource':False,'purpose':'Current direct phase files, original supervisor/owner/leases only. Archive/private-cache/source closure completeness remains a separate actual custody requirement. No Native retry, lease release, archive claim, original mutation or new mechanism.'}
files.append(doc('whole-reader-source-inverse-r1.json',proof))
for row in frozen:
 b=read(Path(row['path']),row['sha256']);assert len(b)==row['bytes']
files.append(doc('protected-controls-full-recheck-r1.json',{'schema':'pinkha.core40.raw-reader-protected-controls/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'all227Unchanged':True,'fullReferences':frozen,'NativeInvocations':0,'MacInvocations':0}))
proposal={'schema':'pinkha.core40.actual-failure-reader-source-proposal/1','atUTC':before['atUTC'],'status':'FROZEN_SOURCE_ONLY_ORIGINAL_BOUNDED_READER','sourceAgent':own['agent_id'],'sourceRun':own['run'],'files':files,'sourceAuthority':before['authority'],'actualReadGrant':'UNBOUND','actualReadInvocationCount':0,'actualNativeInvocationCount':0,'resourceHold':{'diskMiB':2624,'memoryMiB':2304},'resourceRelease':False,'candidateAuthorized':False,'automaticRetry':False,'nativeCases':None,'original51ClosureIdentitiesRetained':True,'expectedNativeReceipt':r['remoteSnapshot']['files']['nativeReceipt'],'completeOriginalRawCustodyAccepted':False}
files.append(doc('source-proposal-r1.json',proposal))
print(json.dumps({'status':proposal['status'],'path':str(P),'files':files,'original227Protected':True,'helpers2Plus4Exact':True,'NativeInvocations':0,'MacInvocations':0},ensure_ascii=False))
