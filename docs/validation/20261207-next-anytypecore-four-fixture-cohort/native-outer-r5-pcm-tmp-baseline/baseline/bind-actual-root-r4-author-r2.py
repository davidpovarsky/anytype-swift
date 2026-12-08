from pathlib import Path
import json,hashlib,ast,base64,os,stat,datetime,sys
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');A=B/'anytypecore-four-fixture-cohort-preclaim';N=A/'native-controller-r4-pcm-tmp-baseline';O=A/'native-outer-r5-pcm-tmp-baseline';D=O/'baseline'
GH='1cf2e600cd3dcb43c0ce0558b1c56c242c9133a4db530fbcb6015458e66f4918';RH='96ca632f698c6092f312eb635bf1b9970d460353456ace2fe6fb65828a66249d'
MARK='UNBOUND_ROOT_CORE40_R4_SOURCE_REVIEW';OMARK='UNBOUND_ROOT_CORE40_R4_OUTER_REVIEW'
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
grantPath=D/'root-one-original-baseline40-grant-r4-bound-paths-r1.json';gr=read(grantPath);assert len(gr)==8690 and sha(gr)==GH;grant=json.loads(gr)
assert grant['authorized'] and grant['attempts']==1 and not grant['candidateAuthorized'] and grant['operator_agent_id']=='agent-e5f3e53795564c35a8d9e0db3f7368b4'
for p in (N/'root-controller-source-review-r1.json',O/'root-whole-outer-source-review-r1.json'):assert sha(read(p))==RH
fr=json.loads(read(N/'complete-original-r4-source-freeze-r1.json'))
protected=fr['outputs']+fr['protectedOriginals']
for x in protected:b=read(x['path']);assert len(b)==x['bytes'] and sha(b)==x['sha256']
plans={};chains=[]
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
native=deriv(D/'native-spec.json',D/'native-spec.execution-bound.json',[(MARK,RH,1)])
NH=sha(native.encode());assert len(native.encode())==16194 and NH=='75e094278e5ac21a3467dcec6d1e8d09e87c9f003d4a6672b413ba24b5af0558'
launcher=deriv(D/'gcp_launcher.template.py',D/'gcp_launcher.execution-bound.py',[(MARK,RH,1),(OMARK,RH,1),('3141cfa3362a39dc29df9e01c3795f416085d2b1b3d88a2243422795fc8d1e6e',NH,1),('TRANSPORT_ROOT/"native-spec.json"','TRANSPORT_ROOT/"native-spec.execution-bound.json"',2)])
LH=sha(launcher.encode());assert len(launcher.encode())==31897 and LH=='47cc433d59e82892d59d265f6412e130083ad0aa86ed8e5e68a0a6ad21fc9265'
assert funcs(launcher)==funcs(read(D/'gcp_launcher.template.py').decode()) and len(funcs(launcher))==18
allocation=deriv(D/'root-allocation.template.json',D/'root-allocation.json',[(MARK,RH,1),('3141cfa3362a39dc29df9e01c3795f416085d2b1b3d88a2243422795fc8d1e6e',NH,1),('"authorized": false','"authorized": true',1),('UNBOUND_SEPARATE_ROOT_NATIVE_GRANT',GH,1)])
AH=sha(allocation.encode())
launch=deriv(D/'launch-spec.template.json',D/'launch-spec.json',[(MARK,RH,2),(OMARK,RH,1),('3141cfa3362a39dc29df9e01c3795f416085d2b1b3d88a2243422795fc8d1e6e',NH,1),('cee0ccabb87109fc67de771d3aed89b41a109c44b796a0bf0fb682054852d5fb',LH,1),('88f522c83c7bba7b3ec4e45dcba042078c763570f6d4fd481385a3b5f2bc7cdb',AH,1),('"nativeAllocation": false','"nativeAllocation": true',1),('SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION','ROOT_ALLOCATED_ONE_ORIGINAL_CORE40_BASELINE',1),('UNBOUND_SEPARATE_ROOT_NATIVE_GRANT',GH,1)])
LSH=sha(launch.encode());ns=json.loads(native);ls=json.loads(launch);al=json.loads(allocation)
assert ns['executionBinding']['NativeAuthorized'] is False and ns['executionBinding']['MacActionsAuthorized'] is False
assert ns['resultPolicy']['candidateAuthorized'] is False and ls['candidateAuthorized'] is False and al['candidateAuthorized'] is False
assert ns['expectedCases']==json.loads(read(D/'native-spec.json'))['expectedCases'] and len(ns['expectedCases'])==40
assert ns['peers']==ls['peers'] and ls['nativeDiskBytes']==2684354560 and ls['nativeMemoryBytes']==2147483648
reviews=[]
for k,x in ls['reviewInputs'].items():b=read(x['path']);assert sha(b)==x['sha256'];reviews.append({'label':k,**row(x['path'],b)})
assert len(reviews)==28 and {x['sha256'] for x in reviews if x['label'] in ('controller','whole-new-outer-review')}=={RH}
for p in plans:assert not os.path.lexists(p)
for name in ('one-use-invocation-intent-r4.json','actual-control-payload-r4.json','actual-root-binding-inverse-r4.json','actual-payload-double-read-r4.json','one-use-dispatch-start-r4.json','actual-sentinel-one-use-invoker-r4.py'):assert not os.path.lexists(D/name)
assert not os.path.lexists(Path(ls['gcpExecutionDirectory']))
prior=json.loads(sys.argv[1]);diag={'schema':'pinkha.core40-r4-author-only-inverse-diagnostic/1','originalAuthor':prior['source'],'actualFailure':prior['result'],'outputAbsenceReconciliation':prior['reconciliation'],'cause':'Two different marker strings bind to the same accepted Root review digest. Global reverse count is ambiguous; indexed inverse restores the exact original offsets. No runtime/control source change and no Native invocation.','correctedOnlyAuthorInverse':True}
write(D/'binding-author-original-diagnostic-r1.json',(json.dumps(diag,sort_keys=True,indent=2)+'\n').encode())
write(D/'bind-actual-root-r4-author-r2.py',Path(__file__).read_bytes())
written=[write(p,b) for p,b in plans.items()]
files={};inputs=[]
fixed={'run_original_anytypecore_cohort.py':(N/'baseline/run_original_anytypecore_cohort.py',ns['controllerSHA256']),'native-spec.json':(D/'native-spec.execution-bound.json',NH),'remote_supervisor.py':(D/'remote_supervisor.py',ls['supervisorSHA256']),'root-allocation.json':(D/'root-allocation.json',AH)}
for x in ns['inputs']:fixed['inputs/'+x['path']]=(N/'inputs'/x['path'],x['sha256'])
for name,(p,h) in fixed.items():
 b=read(p);assert sha(b)==h;files[name]={'bytes':len(b),'sha256':h,'base64':base64.b64encode(b).decode()};inputs.append({'payloadPath':name,**row(p,b)})
assert len(files)==19 and sum(x['bytes'] for x in files.values())==842706
payload={'schema':'pinkha.anytypecore-cohort40-native-control-payload/1','agent_id':ls['agent_id'],'conversation_id':ls['conversation_id'],'run':ls['run'],'source':ls['source'],'attempt':ls['attempt'],'files':files}
pb=(json.dumps(payload,sort_keys=True)+'\n').encode();assert len(pb)<=2*1024**2
payloadRow=write(D/'actual-control-payload-r4.json',pb)
for name,(p,h) in fixed.items():
 b=read(p);assert sha(b)==h and base64.b64decode(files[name]['base64'],validate=True)==b
argv=['/usr/bin/python3',str(D/'gcp_launcher.execution-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256',LSH,'--expected-launcher-sha256',LH]
intent={'schema':'pinkha.core40-one-authorized-native-invocation-intent/1','agent_id':ls['agent_id'],'run':ls['run'],'conversation_id':ls['conversation_id'],'attempt':ls['attempt'],'source':ls['source'],'grantSHA256':GH,'maximumInvocations':1,'automaticRetry':False,'candidateAuthorized':False,'argv':argv,'gcpExecutionDirectory':ls['gcpExecutionDirectory'],'status':'PREPARED_NO_NATIVE_SUBMISSION','liveAdmissionRequired':True,'historicalFailuresAndPhysicalEvidenceProtected':True,'rootEndedR3DispositionReference':GH,'heldNativeDiskMiB':2560,'heldNativeMemoryMiB':2048,'sourceDiskMiB':64,'sourceMemoryMiB':256,'foreignPlannedScopeNotice':'Lorvex Today msg-2211b11d7ece4159913dcfdcab9f84f3 planned8GiB+resolve3GiB is not proof of activity. Original current canonical/disk/memory admission must account current foreign scope before Native; no old idle/free inference.'}
ib=(json.dumps(intent,sort_keys=True,indent=2)+'\n').encode();intentRow=write(D/'one-use-invocation-intent-r4.json',ib)
proof={'schema':'pinkha.core40.r4-exact-authorized-root-binding/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'grant':row(grantPath),'currentSourceReviewSHA256':RH,'sourceFreezeSHA256':'fed2afc2455287502d4828d1d3cf9dabe9baf53fd170949c7c623f99bd38f224','derivatives':written,'chains':chains,'all18LauncherFunctionsUnchanged':True,'originalControllerUnchanged':row(N/'baseline/run_original_anytypecore_cohort.py'),'originalSourceExecutionBindingUnchanged':True,'all40MethodsAnd72SourceBodiesOriginal':True,'candidateAuthorized':False,'newProbes':0,'nativeInvokedYet':False,'protectedCount':len(protected),'protectedBodies':protected,'full28ReviewInputs':reviews,'actual19PayloadInputs':inputs,'payload':payloadRow,'intent':intentRow,'priorR3CustodyStillFailed':True,'supersededRootDraftNotUsed':True}
for x in protected:b=read(x['path']);assert sha(b)==x['sha256']
p=write(D/'actual-root-binding-inverse-r4.json',(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode())
payloadProof=write(D/'actual-payload-double-read-r4.json',(json.dumps({'schema':'pinkha.core40.actual-19-input-payload-double-read/1','all19FullBodiesReadTwiceExact':True,'decodedBytes':842706,'inputs':inputs,'payload':payloadRow,'MacStageOrNativeYet':False},sort_keys=True,indent=2)+'\n').encode())
print(json.dumps({'derivatives':written,'bindingInverse':p,'payload':payloadRow,'payloadProof':payloadProof,'intent':intentRow,'reviewInputs':len(reviews),'decodedPayloadBytes':842706,'protected':len(protected)}))
