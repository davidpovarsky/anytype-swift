from pathlib import Path
import json,hashlib,ast,base64,os,stat,datetime,sys
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');A=B/'anytypecore-four-fixture-cohort-preclaim'
N=A/'native-controller-r7-supervisor-memory-lifetime';O=A/'native-outer-r8-supervisor-memory-lifetime';D=O/'candidate'
GH='e7111237cf34ef863df33a1eb3d03072e2ed42c89c9130a996645a107bad259f';RH='bb45bbe0357dc35cffb663650f178db5ee652737495c06409bd124de0bf1c03b';OH='794ef3f86be5344d1d9bc38d522d96d8e3b95425fcbf3efdbe12359dde189e4a'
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


grantPath=O/'root-one-original-candidate-r6-native-grant-r1.json'
gr=read(grantPath);assert sha(gr)==GH;grant=json.loads(gr)
assert grant['ownerAgent']=='agent-e5f3e53795564c35a8d9e0db3f7368b4' and grant['ownerRun']=='chat-3c33b21eeb3f4aae90058dc1f3074308'
assert grant['newNativeMiB']==[2560,2048] and grant['ownerTotalMiB']==[2624,2304] and grant['automaticRetry'] is False
assert grant['source']=='0af837576d9632f208adab56ce87892be64113cc' and grant['originalSupervisorLimitBytes']==25165824
assert grant['rootControllerReview']['sha256']==RH and grant['rootOuterReview']['sha256']==OH
assert sha(read(N/'root-controller-source-review-r1.json'))==RH and sha(read(O/'root-whole-outer-source-review-r1.json'))==OH
for key in ['launcherInput','nativeSpecInput','nativeController','rootCurrentBindingAcceptance','memorySourceAcceptance','originalFreshPreallocation']:
 x=grant[key];b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256'],key
rolePath=B/'current-native-role-dispositions-20261208-0724-r1/root-current-held-role-floor-with-core40-candidate-r6-r1.json'
roleRaw=read(rolePath);assert sha(roleRaw)=='090e6756ee9b73ccc659d56ea8007943bb8214a8dc8814598f5f522c6ade86dc'
role=json.loads(roleRaw);assert role['totalDiskMiB']==3104 and role['totalMemoryMiB']==3072
frPath=O/'complete-exact-current-review-binding-r1.json';assert sha(read(frPath))=='0fbdf1dd08cdacd461ea1b53d52dec5e60c42173d2c23505387343b45d4e0f83'
fr=json.loads(read(frPath));protected=fr['outputs']+fr['protectedOriginals']
for x in protected:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256']
native=read(D/'native-spec.execution-bound.json').decode();NH=sha(native.encode())
launcher=read(D/'gcp_launcher.review-bound.py').decode();LH=sha(launcher.encode())
assert NH==grant['nativeSpecInput']['sha256'] and LH==grant['launcherInput']['sha256']
assert len(funcs(launcher))==18
plans={};chains=[]
allocation=deriv(D/'root-allocation.review-bound.template.json',D/'root-allocation.json',[
 ('"authorized": false','"authorized": true',1),
 ('"candidateAuthorized": false','"candidateAuthorized": true',1),
 ('UNBOUND_SEPARATE_ROOT_NATIVE_GRANT',GH,1)])
AH=sha(allocation.encode())
launch=deriv(D/'launch-spec.review-bound.template.json',D/'launch-spec.json',[
 ('97cd08ae3eda5f8269b7f334a89796ab3dd8430e74656ed25b0801895f17eaf3',AH,1),
 ('"nativeAllocation": false','"nativeAllocation": true',1),
 ('"candidateAuthorized": false','"candidateAuthorized": true',1),
 ('SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION','ROOT_ALLOCATED_ONE_ORIGINAL_CORE40_CANDIDATE',1),
 ('UNBOUND_SEPARATE_ROOT_NATIVE_GRANT',GH,1)])
LSH=sha(launch.encode());ns=json.loads(native);ls=json.loads(launch);al=json.loads(allocation)
assert ns['resultPolicy']['candidateAuthorized'] is False
assert ls['candidateAuthorized'] is True and al['candidateAuthorized'] is True and al['otherCohortAuthorized'] is False
assert len(ns['expectedCases'])==40 and ns['attempt']==ls['attempt']==al['attempt']=='core40-candidate-r6-20261208'
assert ns['peers']==ls['peers'] and ls['nativeDiskBytes']==2684354560 and ls['nativeMemoryBytes']==2147483648
assert ns['source']==ls['source']==al['source']==grant['source']
assert ns['baselineOutcomeDispositionSHA256']==ls['baselineOutcomeDispositionSHA256']==al['baselineOutcomeDispositionSHA256']=='ccc44b2a01ba4c4767e367b80946edbfd396b161ac623510a18be387c94c5448'
disposition=read(N/'inputs/qualified-baseline-disposition.json');assert sha(disposition)==ns['baselineOutcomeDispositionSHA256']
assert json.loads(disposition)['baseline']['comparativeBaselineQualified'] is False
reviews=[]
for k,x in ls['reviewInputs'].items():
 b=read(x['path']);assert sha(b)==x['sha256'];reviews.append({'label':k,**row(x['path'],b)})
assert len(reviews)==28 and {x['label']:x['sha256'] for x in reviews if x['label'] in ('controller','whole-new-outer-review')}=={'controller':RH,'whole-new-outer-review':OH}
for p in plans:assert not os.path.lexists(p)
for name in ('one-use-invocation-intent-r6.json','actual-control-payload-r6.json','actual-root-binding-inverse-r6.json','actual-payload-double-read-r6.json','one-use-dispatch-start-r6.json','actual-sentinel-one-use-invoker-r6.py','bind-actual-root-candidate-r6-author-r1.py'):assert not os.path.lexists(D/name)
assert not os.path.lexists(Path(ls['gcpExecutionDirectory']))
originalAuthor=A/'native-outer-r7-protoc-extraction-candidate/candidate/bind-actual-root-candidate-r5-author-r1.py'
original=read(originalAuthor).decode();assert sha(original.encode())=='fccc0b01ec674522f8d872ab959cfcaefd361c8bdb4b0cec83a7772989357fff'
authorBody=Path(__file__).read_bytes();assert funcs(original)==funcs(authorBody.decode()) and len(funcs(original))==6
authorRow=write(D/'bind-actual-root-candidate-r6-author-r1.py',authorBody)
written=[write(p,b) for p,b in plans.items()]
files={};inputs=[]
fixed={'run_original_anytypecore_cohort.py':(N/'candidate/run_original_anytypecore_cohort.py',ns['controllerSHA256']),'native-spec.json':(D/'native-spec.execution-bound.json',NH),'remote_supervisor.py':(D/'remote_supervisor.py',ls['supervisorSHA256']),'root-allocation.json':(D/'root-allocation.json',AH)}
for x in ns['inputs']:fixed['inputs/'+x['path']]=(N/'inputs'/x['path'],x['sha256'])
for name,(p,h) in fixed.items():
 b=read(p);assert sha(b)==h;files[name]={'bytes':len(b),'sha256':h,'base64':base64.b64encode(b).decode()};inputs.append({'payloadPath':name,**row(p,b)})
assert len(ns['inputs'])==16 and len(files)==20
decoded=sum(x['bytes'] for x in files.values());assert decoded<=1024**2
payload={'schema':'pinkha.anytypecore-cohort40-native-control-payload/1','agent_id':ls['agent_id'],'conversation_id':ls['conversation_id'],'run':ls['run'],'source':ls['source'],'attempt':ls['attempt'],'files':files}
pb=(json.dumps(payload,sort_keys=True)+'\n').encode();assert len(pb)<=2*1024**2
payloadRow=write(D/'actual-control-payload-r6.json',pb)
for name,(p,h) in fixed.items():
 b=read(p);assert sha(b)==h and base64.b64decode(files[name]['base64'],validate=True)==b
argv=['/usr/bin/python3',str(D/'gcp_launcher.review-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256',LSH,'--expected-launcher-sha256',LH]
intent={'schema':'pinkha.core40-one-authorized-native-invocation-intent/1','agent_id':ls['agent_id'],'run':ls['run'],'conversation_id':ls['conversation_id'],'attempt':ls['attempt'],'source':ls['source'],'grantSHA256':GH,'maximumInvocations':1,'automaticRetry':False,'candidateAuthorized':True,'argv':argv,'gcpExecutionDirectory':ls['gcpExecutionDirectory'],'status':'PREPARED_NO_NATIVE_SUBMISSION','liveAdmissionRequired':True,'historicalFailuresAndPhysicalEvidenceProtected':True,'baselineDispositionSHA256':ns['baselineOutcomeDispositionSHA256'],'comparativeBaselineQualified':False,'heldNativeDiskMiB':2560,'heldNativeMemoryMiB':2048,'sourceDiskMiB':64,'sourceMemoryMiB':256,'currentPeerMiB':{'root':[256,256],'research':[64,256],'pdf':[160,256]},'currentRoleAuthority':row(rolePath),'currentForeignNotice':'Root current090e6756 commitment: Engine2624/2304,Research64/256,Atomic160/256,Root256/256. Fresh Root original preallocation e9ed594e observed Mac1 at10:09:46, free9945444352B with conservative9701425152B including foreign commitments and UNKNOWN historical2085 locator. Original live canonical ownership/capacity guards must account then-current foreign/unknown leases and remaining forecasts immediately before dispatch. No stale-state release or idle-host assertion.','actualCandidateAcceptance':'Original full40 XCResult membership and assertions; original24MiB supervisor bound; no logs-only success, retry or baseline replay.'}
ib=(json.dumps(intent,sort_keys=True,indent=2)+'\n').encode();intentRow=write(D/'one-use-invocation-intent-r6.json',ib)
proof={'schema':'pinkha.core40.candidate-r6-exact-authorized-root-binding/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'grant':row(grantPath),'currentRoleAuthority':row(rolePath),'currentSourceReviewSHA256':RH,'currentOuterReviewSHA256':OH,'sourceFreeze':row(frPath),'derivatives':written,'chains':chains,'all18LauncherFunctionsAndFullLauncherUnchanged':True,'originalControllerUnchanged':row(N/'candidate/run_original_anytypecore_cohort.py'),'all43NativeFunctionsAndE784Unchanged':True,'all40MethodsAnd72SourceBodiesOriginal':True,'original24MiBUnchanged':True,'candidateAuthorized':True,'newProbes':0,'nativeInvokedYet':False,'protectedCount':len(protected),'protectedBodies':protected,'full28ReviewInputs':reviews,'actual20PayloadInputs':inputs,'payload':payloadRow,'intent':intentRow,'originalAuthor':row(originalAuthor),'author':authorRow,'sixOriginalAuthorHelpersExact':True,'comparativeBaselineQualified':False,'originalFailedBaselineAndR5OuterFailurePreserved':True}
for x in protected:
 b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256']
p=write(D/'actual-root-binding-inverse-r6.json',(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode())
payloadProof=write(D/'actual-payload-double-read-r6.json',(json.dumps({'schema':'pinkha.core40.actual-20-input-payload-double-read/1','all20FullBodiesReadTwiceExact':True,'decodedBytes':decoded,'inputs':inputs,'payload':payloadRow,'MacStageOrNativeYet':False},sort_keys=True,indent=2)+'\n').encode())
print(json.dumps({'derivatives':written,'bindingInverse':p,'payload':payloadRow,'payloadProof':payloadProof,'intent':intentRow,'author':authorRow,'reviewInputs':len(reviews),'decodedPayloadBytes':decoded,'protected':len(protected)}))
