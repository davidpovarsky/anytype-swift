from pathlib import Path
import json,hashlib,ast,base64,os,stat,datetime,sys
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');A=B/'anytypecore-four-fixture-cohort-preclaim'
N=A/'native-controller-r5-pcm-tmp-candidate';O=A/'native-outer-r6-pcm-tmp-candidate';D=O/'candidate'
GH='32c3b9fb662725151a4c34411b7a7bc6c5b9d22758bd03fb306e134330a2d99a';RH='10ab3361b92ac1644be8421812faa859d3c6ffc4ad646ef0ee64f7c544d12ad1';OH='0d9e3f8b22cd43c6acdbe1d4feb9317214e968da0f89a1a30c5591213b91b840'
MARK='UNBOUND_ROOT_CORE40_CANDIDATE_R4_SOURCE_REVIEW';OMARK='UNBOUND_ROOT_CORE40_CANDIDATE_R4_OUTER_REVIEW'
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

grantPath=D/'root-one-original-core40-independent-candidate-grant-r4.json';gr=read(grantPath);assert sha(gr)==GH;grant=json.loads(gr)
assert GH!='UNBOUND_EXACT_ROOT_CANDIDATE_GRANT' and RH!='UNBOUND_EXACT_CURRENT_ROOT_SOURCE_ACCEPTANCE'
assert grant['authorized'] is True and grant['candidateAuthorized'] is True and grant['attempts']==1 and grant['automaticRetry'] is False
assert grant['agent']=='agent-e5f3e53795564c35a8d9e0db3f7368b4' and grant['run']=='chat-3c33b21eeb3f4aae90058dc1f3074308'
assert grant['attempt']=='core40-candidate-r4-20261208' and grant['source']=='0af837576d9632f208adab56ce87892be64113cc'
assert grant['nativeSourceReview']['sha256']==RH and grant['wholeOuterSourceReview']['sha256']==OH
assert sha(read(N/'root-controller-source-review-r1.json'))==RH
assert sha(read(O/'root-whole-outer-source-review-r1.json'))==OH
fr=json.loads(read(N/'complete-original-candidate-r4-source-freeze-r1.json'))
assert sha(read(N/'complete-original-candidate-r4-source-freeze-r1.json'))=='ae4bf6ae42c949abad7f6049b3795fa0d3182d9b81d944a592259c3b1b5063f2'
protected=fr['outputs']+fr['protectedOriginals']
for x in protected:b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256']
plans={};chains=[]
native=deriv(D/'native-spec.json',D/'native-spec.execution-bound.json',[(MARK,RH,1)])
NH=sha(native.encode())
launcher=deriv(D/'gcp_launcher.template.py',D/'gcp_launcher.execution-bound.py',[(MARK,RH,1),(OMARK,OH,1),('e05e51cc44f3beef314e555050e3bb1f5e6fb4f43e144749c4ff5e6cefd91824',NH,1),('TRANSPORT_ROOT/"native-spec.json"','TRANSPORT_ROOT/"native-spec.execution-bound.json"',2)])
LH=sha(launcher.encode());assert funcs(launcher)==funcs(read(D/'gcp_launcher.template.py').decode()) and len(funcs(launcher))==18
allocation=deriv(D/'root-allocation.template.json',D/'root-allocation.json',[(MARK,RH,1),('e05e51cc44f3beef314e555050e3bb1f5e6fb4f43e144749c4ff5e6cefd91824',NH,1),('"authorized": false','"authorized": true',1),('"candidateAuthorized": false','"candidateAuthorized": true',1),('UNBOUND_SEPARATE_ROOT_NATIVE_GRANT',GH,1)])
AH=sha(allocation.encode())
launch=deriv(D/'launch-spec.template.json',D/'launch-spec.json',[(MARK,RH,2),(OMARK,OH,1),('e05e51cc44f3beef314e555050e3bb1f5e6fb4f43e144749c4ff5e6cefd91824',NH,1),('1c302cf3fb7fed4bf7f61108c90b1078c85d0d7ecff17a1859d466b65f8ace5f',LH,1),('c5e9342ada5852d964d47c9ae56cd5ec621ee2e30494e8ecff97139a43ce6da4',AH,1),('"nativeAllocation": false','"nativeAllocation": true',1),('"candidateAuthorized": false','"candidateAuthorized": true',1),('SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION','ROOT_ALLOCATED_ONE_ORIGINAL_CORE40_CANDIDATE',1),('UNBOUND_SEPARATE_ROOT_NATIVE_GRANT',GH,1)])
LSH=sha(launch.encode());ns=json.loads(native);ls=json.loads(launch);al=json.loads(allocation)
assert ns['resultPolicy']['candidateAuthorized'] is False
assert ls['candidateAuthorized'] is True and al['candidateAuthorized'] is True and al['otherCohortAuthorized'] is False
assert ns['expectedCases']==json.loads(read(D/'native-spec.json'))['expectedCases'] and len(ns['expectedCases'])==40
assert ns['peers']==ls['peers'] and ls['nativeDiskBytes']==2684354560 and ls['nativeMemoryBytes']==2147483648
assert ns['source']==ls['source']==al['source']=='0af837576d9632f208adab56ce87892be64113cc'
assert ns['baselineOutcomeDispositionSHA256']==ls['baselineOutcomeDispositionSHA256']==al['baselineOutcomeDispositionSHA256']=='ccc44b2a01ba4c4767e367b80946edbfd396b161ac623510a18be387c94c5448'
disposition=read(N/'inputs/qualified-baseline-disposition.json');assert sha(disposition)==ns['baselineOutcomeDispositionSHA256']
assert json.loads(disposition)['baseline']['comparativeBaselineQualified'] is False
reviews=[]
for k,x in ls['reviewInputs'].items():b=read(x['path']);assert sha(b)==x['sha256'];reviews.append({'label':k,**row(x['path'],b)})
assert len(reviews)==28 and {x['label']:x['sha256'] for x in reviews if x['label'] in ('controller','whole-new-outer-review')}=={'controller':RH,'whole-new-outer-review':OH}
for p in plans:assert not os.path.lexists(p)
for name in ('one-use-invocation-intent-r4.json','actual-control-payload-r4.json','actual-root-binding-inverse-r4.json','actual-payload-double-read-r4.json','one-use-dispatch-start-r4.json','actual-sentinel-one-use-invoker-r4.py','bind-actual-root-candidate-r4-author-r1.py'):assert not os.path.lexists(D/name)
assert not os.path.lexists(Path(ls['gcpExecutionDirectory']))
write(D/'bind-actual-root-candidate-r4-author-r1.py',Path(__file__).read_bytes())
expected_bound=json.loads("[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r6-pcm-tmp-candidate/candidate/native-spec.execution-bound.json\",\"bytes\":14176,\"sha256\":\"3d3f82a62bef0b7b18f7889d11c8776d699f930cf34ba757684639027b8927bd\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r6-pcm-tmp-candidate/candidate/gcp_launcher.execution-bound.py\",\"bytes\":32083,\"sha256\":\"846ded0c9b5968eafd5f9bc618cd04c0acd5b479670e83c5080bc218f84d3197\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r6-pcm-tmp-candidate/candidate/root-allocation.json\",\"bytes\":1231,\"sha256\":\"6c2a83d15e74099e5513566df122bed09d7407bbe2ae56440679149f38e8eeb7\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r6-pcm-tmp-candidate/candidate/launch-spec.json\",\"bytes\":12602,\"sha256\":\"958d58fc5be2df19a8dfbfe2c79c7cd8f5f6682187c7e7dc1173843874f419c3\"}]")
for x in expected_bound:
 b=plans[Path(x['path'])];assert len(b)==x['bytes'] and sha(b)==x['sha256']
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
payloadRow=write(D/'actual-control-payload-r4.json',pb)
for name,(p,h) in fixed.items():
 b=read(p);assert sha(b)==h and base64.b64decode(files[name]['base64'],validate=True)==b
argv=['/usr/bin/python3',str(D/'gcp_launcher.execution-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256',LSH,'--expected-launcher-sha256',LH]
intent={'schema':'pinkha.core40-one-authorized-native-invocation-intent/1','agent_id':ls['agent_id'],'run':ls['run'],'conversation_id':ls['conversation_id'],'attempt':ls['attempt'],'source':ls['source'],'grantSHA256':GH,'maximumInvocations':1,'automaticRetry':False,'candidateAuthorized':True,'argv':argv,'gcpExecutionDirectory':ls['gcpExecutionDirectory'],'status':'PREPARED_NO_NATIVE_SUBMISSION','liveAdmissionRequired':True,'historicalFailuresAndPhysicalEvidenceProtected':True,'baselineDispositionSHA256':ns['baselineOutcomeDispositionSHA256'],'comparativeBaselineQualified':False,'heldNativeDiskMiB':2560,'heldNativeMemoryMiB':2048,'sourceDiskMiB':64,'sourceMemoryMiB':256,'currentPeerMiB':{'root':[256,256],'research':[2624,2304],'pdf':[2720,2304]},'currentForeignNotice':'Root observed05:23UTC original inbox msg-de8ba86397ca4fa688fd7d3ecb8e732c: Lorvex Mac1 picker BFT job_897530101a84,6GiB current forecast. Original live canonical ownership/capacity guards must account current foreign/unknown leases; no stale-state release inferred.','actualCandidateAcceptance':'Original full40 XCResult membership and assertions; no logs-only success, retry or baseline replay.'}
ib=(json.dumps(intent,sort_keys=True,indent=2)+'\n').encode();intentRow=write(D/'one-use-invocation-intent-r4.json',ib)
proof={'schema':'pinkha.core40.candidate-r4-exact-authorized-root-binding/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'grant':row(grantPath),'currentSourceReviewSHA256':RH,'currentOuterReviewSHA256':OH,'sourceFreezeSHA256':'ae4bf6ae42c949abad7f6049b3795fa0d3182d9b81d944a592259c3b1b5063f2','derivatives':written,'chains':chains,'all18LauncherFunctionsUnchanged':True,'originalControllerUnchanged':row(N/'candidate/run_original_anytypecore_cohort.py'),'all43NativeFunctionsEqualActualR4Baseline':True,'all40MethodsAnd72SourceBodiesOriginal':True,'candidateAuthorized':True,'newProbes':0,'nativeInvokedYet':False,'protectedCount':len(protected),'protectedBodies':protected,'full28ReviewInputs':reviews,'actual20PayloadInputs':inputs,'payload':payloadRow,'intent':intentRow,'comparativeBaselineQualified':False,'originalBaselineNativeMinus15NullFieldsAndBothXC64Preserved':True}
for x in protected:b=read(x['path']);assert sha(b)==x['sha256']
p=write(D/'actual-root-binding-inverse-r4.json',(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode())
payloadProof=write(D/'actual-payload-double-read-r4.json',(json.dumps({'schema':'pinkha.core40.actual-20-input-payload-double-read/1','all20FullBodiesReadTwiceExact':True,'decodedBytes':decoded,'inputs':inputs,'payload':payloadRow,'MacStageOrNativeYet':False},sort_keys=True,indent=2)+'\n').encode())
print(json.dumps({'derivatives':written,'bindingInverse':p,'payload':payloadRow,'payloadProof':payloadProof,'intent':intentRow,'reviewInputs':len(reviews),'decodedPayloadBytes':decoded,'protected':len(protected)}))
