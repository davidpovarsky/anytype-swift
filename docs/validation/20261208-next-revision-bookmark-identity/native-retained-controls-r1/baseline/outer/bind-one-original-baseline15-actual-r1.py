from pathlib import Path
import json,hashlib,ast,base64,os,stat,datetime,sys
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
N=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r1'
S=N/'baseline';D=S/'outer'
GH='23a2e78f90141f4fb206b7c7d72dbee4c7ddd26e89bcaba5ecf9853def54860c'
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


grantPath=N/'root-one-original-bookmark-baseline15-native-grant-r1.json'
gr=read(grantPath);assert sha(gr)==GH;grant=json.loads(gr)
assert grant['authorized'] is True and grant['attempts']==1 and grant['candidateAuthorized'] is False
assert grant['agent']=='agent-e5f3e53795564c35a8d9e0db3f7368b4' and grant['run']=='chat-3c33b21eeb3f4aae90058dc1f3074308'
assert grant['methods']==15 and grant['originalJobs']==2 and grant['originalNativeSeconds']==180
assert grant['cohort']=='baseline' and grant['source']=='83eac610282470663ef9ae493070ee4576f07d49'
assert [grant['nativeDiskMiB'],grant['nativeMemoryMiB'],grant['sourceDiskMiB'],grant['sourceMemoryMiB']]==[2560,2048,64,256]
for x in list(grant['exactRuntime'].values())+[grant['currentRoles'],grant['sourceReviewed'],grant['preallocationObservation']]:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256']
rolePath=Path(grant['currentRoles']['path']);assert sha(read(rolePath))=='3abfada6352c85633378410d435f7edd0f2fbb40795450e2463c35a7e8d060f1'
frPath=N/'complete-exact-original-review-binding-r1.json';assert sha(read(frPath))=='35e73c9b9f5b0cfcb1f2bee5cac2c5639812b1986c938bc11b33c108f2a699f2'
fr=json.loads(read(frPath))
protected={x['path']:x for x in fr['allProtectedBodies']}
for profile in fr['profiles']:
 for x in profile['outputs']+[profile['nativeSpec'],profile['controller'],profile['supervisor']]:protected[x['path']]=x
for x in protected.values():
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256']
native=read(S/'native-spec.json').decode();NH=sha(native.encode());launcher=read(D/'gcp_launcher.review-bound.py').decode();LH=sha(launcher.encode())
assert NH==grant['exactRuntime']['nativeSpec']['sha256'] and LH==grant['exactRuntime']['reviewBoundLauncher']['sha256']
assert len(funcs(launcher))==18
plans={};chains=[]
allocation=deriv(D/'root-allocation.review-bound.template.json',D/'root-allocation.json',[
 ('"authorized": false','"authorized": true',1),('UNBOUND_ROOT_NATIVE_GRANT_SHA256',GH,1)])
AH=sha(allocation.encode())
launch=deriv(D/'launch-spec.review-bound.template.json',D/'launch-spec.json',[
 ('UNBOUND_ROOT_ALLOCATION_SHA256',AH,1),('SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT','ROOT_ALLOCATED_ONE_ORIGINAL_BASELINE',1),
 ('UNBOUND_ROOT_NATIVE_GRANT_SHA256',GH,1)])
LSH=sha(launch.encode());ns=json.loads(native);ls=json.loads(launch);al=json.loads(allocation)
assert ns['methods']==15 and ns['wholeComponentFiles']==5 and len(ns['inputs'])==23
assert ns['sourceOnlyNativeAuthorized'] is False and al['authorized'] is True
assert ns['source']==ls['source']==al['source']==grant['source']
assert ls['attempt']==ns['attempt']==al['attempt']==grant['attempt']=='bookmark-baseline-r1-20261208'
assert ls['candidateAuthorized'] is al['candidateAuthorized'] is False and al['baselineDisposition'] is None
assert ls['nativeDiskBytes']==2560*1024**2 and ls['nativeMemoryBytes']==2048*1024**2
reviews=[]
for name,x in ls['reviewInputs'].items():
 b=read(x['path']);assert sha(b)==x['sha256'];reviews.append({'label':name,**row(x['path'],b)})
assert len(reviews)==5
for p in plans:assert not os.path.lexists(p)
execdir=B/'revision-bookmark-native-execution'/ls['attempt']
assert not os.path.lexists(execdir)
for name in ['one-use-invocation-intent-baseline15-r1.json','actual-control-payload-baseline15-r1.json',
 'actual-root-binding-inverse-baseline15-r1.json','actual-payload-double-read-baseline15-r1.json',
 'one-use-dispatch-start-baseline15-r1.json','actual-sentinel-one-use-invoker-baseline15-r1.py']:
 assert not os.path.lexists(D/name)
origin=B/'anytypecore-four-fixture-cohort-preclaim/native-outer-r8-supervisor-memory-lifetime/candidate/bind-actual-root-candidate-r6-author-r1.py'
assert funcs(read(origin).decode())==funcs(read(__file__).decode()) and len(funcs(read(__file__).decode()))==6
written=[write(p,b) for p,b in plans.items()]
fixed={'run_original_revision_bookmarks.py':(S/'run_original_revision_bookmarks.py',ns['controllerSHA256']),
       'native-spec.json':(D/'native-spec.json',NH),'remote_supervisor.py':(D/'remote_supervisor.py',ls['supervisorSHA256']),
       'root-allocation.json':(D/'root-allocation.json',AH)}
for x in ns['inputs']:fixed['inputs/'+x['path']]=(S/'inputs'/x['path'],x['sha256'])
files={};inputs=[]
for name,(p,h) in fixed.items():
 b=read(p);assert sha(b)==h;files[name]={'bytes':len(b),'sha256':h,'base64':base64.b64encode(b).decode()}
 inputs.append({'payloadPath':name,**row(p,b)})
assert len(files)==27
decoded=sum(x['bytes'] for x in files.values());assert decoded<=1024**2
payload={'schema':'pinkha.revision-bookmark-native-control-payload/1','agent_id':ls['agent_id'],'conversation_id':ls['conversation_id'],'run':ls['run'],'source':ls['source'],'attempt':ls['attempt'],'files':files}
pb=(json.dumps(payload,sort_keys=True)+'\n').encode();assert len(pb)<=2*1024**2
payloadRow=write(D/'actual-control-payload-baseline15-r1.json',pb)
for name,(p,h) in fixed.items():
 b=read(p);assert sha(b)==h and base64.b64decode(files[name]['base64'],validate=True)==b
argv=['/usr/bin/python3',str(D/'gcp_launcher.review-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256',LSH,'--expected-launcher-sha256',LH]
intent={'schema':'pinkha.bookmark15-one-authorized-native-invocation-intent/1','agent_id':ls['agent_id'],'run':ls['run'],'conversation_id':ls['conversation_id'],
 'attempt':ls['attempt'],'source':ls['source'],'grantSHA256':GH,'maximumInvocations':1,'automaticRetry':False,'candidateAuthorized':False,'argv':argv,
 'gcpExecutionDirectory':str(execdir),'status':'PREPARED_NO_NATIVE_SUBMISSION','liveAdmissionRequired':True,'historicalFailuresAndPhysicalEvidenceProtected':True,
 'baselineDispositionSHA256':None,'comparativeBaselineQualified':False,'heldNativeDiskMiB':2560,'heldNativeMemoryMiB':2048,'sourceDiskMiB':64,'sourceMemoryMiB':256,
 'currentPeerMiB':{'root':[256,256],'research':[64,256],'pdf':[160,256]},'currentRoleAuthority':row(rolePath),
 'currentForeignNotice':'Root3abf commits Engine2624/2304 inclusive of source64/256. Original live canonical admission remains mandatory; all foreign/unknown commitments remain held. Fresh11:15 capacity observation is diagnostic only, not an idle-host assumption.',
 'actualBaselineAcceptance':'All15 genuine XCTest method events and original assertions; exact source and full custody/closure. Real baseline failures retained without expected-red success substitution. Original jobs2/native180/supervisor24MiB unchanged.'}
ib=(json.dumps(intent,sort_keys=True,indent=2)+'\n').encode();intentRow=write(D/'one-use-invocation-intent-baseline15-r1.json',ib)
proof={'schema':'pinkha.bookmark15-baseline-exact-authorized-root-binding/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'grant':row(grantPath),'currentRoleAuthority':row(rolePath),'finalRootSourceReview':row(grant['sourceReviewed']['path']),
 'sourceFreeze':row(N/'complete-original-retained-bookmark15-source-freeze-r1.json'),'derivatives':written,'chains':chains,
 'all18LauncherFunctionsAndFullLauncherUnchanged':True,'originalControllerUnchanged':row(S/'run_original_revision_bookmarks.py'),
 'original15MethodsAnd5InputsUnchanged':True,'original24MiBUnchanged':True,'candidateAuthorized':False,'newProbes':0,'nativeInvokedYet':False,
 'protectedCount':len(protected),'protectedBodies':list(protected.values()),'full5ReviewInputs':reviews,'actual27PayloadInputs':inputs,
 'payload':payloadRow,'intent':intentRow,'originalAuthor':row(origin),'author':row(__file__),'sixOriginalAuthorHelpersExact':True,
 'comparativeBaselineQualified':False,'originalHistoricalEvidencePreserved':True}
for x in protected.values():
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256']
binding=write(D/'actual-root-binding-inverse-baseline15-r1.json',(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode())
payloadProof=write(D/'actual-payload-double-read-baseline15-r1.json',(json.dumps({'schema':'pinkha.bookmark15-actual27-payload-double-read/1','all27FullBodiesReadTwiceExact':True,'decodedBytes':decoded,'inputs':inputs,'payload':payloadRow,'MacStageOrNativeYet':False},sort_keys=True,indent=2)+'\n').encode())
print(json.dumps({'derivatives':written,'binding':binding,'payload':payloadRow,'payloadProof':payloadProof,'intent':intentRow,'author':row(__file__),'decodedPayloadBytes':decoded,'protected':len(protected)}))
