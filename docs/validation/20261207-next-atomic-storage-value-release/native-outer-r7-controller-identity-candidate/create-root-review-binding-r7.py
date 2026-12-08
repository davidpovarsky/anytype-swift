# Original nine-helper mechanism; exact current review data binding only.
import ast,base64,datetime,difflib,hashlib,json,os,stat,subprocess,re
from pathlib import Path
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'atomic-storage-release-preclaim'
N=A/'native-acceptance-source-r7-controller-identity-candidate'
O=A/'native-outer-r7-controller-identity-candidate'
S=N/'candidate';D=O/'candidate'
PREFIX='docs/validation/20261207-next-atomic-storage-value-release/'
EXPECTED_REVIEWS=json.loads("{\"controller\":{\"bytes\":31480,\"sha256\":\"8d5c793a0cde784ed13a39e9090bff2c93e02205c4bdf6325c6e47295206e6aa\"},\"whole-new-outer-review\":{\"bytes\":32560,\"sha256\":\"565c6b148dd01b1402fd885f55923efe556329dac717503e2b581b81e6fcd841\"}}")
OWNERSHIP_INTAKE=json.loads("{\"atUTC\":\"2026-12-08T08:13:36.959330+00:00\",\"matchingProcesses\":[],\"ownHeartbeat\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-f4487ab8e6b34c8dabbdda5d676e76ed\",\"state\":\"working\",\"stage\":\"Atomic R7 identity propagation fully public; original review binding preparation\",\"evidence\":\"5411bae2/3a3f33:50 full bodies1266045B exact44eb5a61.22 inverses8fd55/422 protected;15-field identity5c3b. All43+18/12/5/5 helpers exact; c360/3cb14/6010/60244. Native0 source160/256 a0ed; f70 retained.\",\"at\":1796717362,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-8af61d3d52e94198b2d2a0e250635bbb\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO / PDF R2\",\"first_at\":1796683685},\"asanaTask\":\"1221258535194862\",\"asanaModifiedAt\":\"2026-12-08T08:09:25.184Z\",\"githubParent\":\"3a3f33dca900f56a53608782bbb70544117c2298\",\"rootExactCurrentAcceptance\":[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-acceptance-source-r7-controller-identity-candidate/candidate/root-controller-source-review-r1.json\",\"bytes\":31480,\"sha256\":\"8d5c793a0cde784ed13a39e9090bff2c93e02205c4bdf6325c6e47295206e6aa\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r7-controller-identity-candidate/candidate/root-whole-outer-source-review-r1.json\",\"bytes\":32560,\"sha256\":\"565c6b148dd01b1402fd885f55923efe556329dac717503e2b581b81e6fcd841\"}],\"currentOwnCommitmentMiB\":[160,256],\"MacReadOrNativeAuthority\":false,\"exactNewPaths\":[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r7-controller-identity-candidate/candidate/gcp_launcher.review-bound.py\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r7-controller-identity-candidate/candidate/root-allocation.review-bound.template.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r7-controller-identity-candidate/candidate/launch-spec.review-bound.template.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r7-controller-identity-candidate/candidate/root-allocation.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r7-controller-identity-candidate/candidate/launch-spec.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-native-execution/candidate-r6-controller-identity-20261208-f4487ab8\",\"absent\":true}]}")

def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def ident(s): return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def read(p):
 p=Path(p); s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink(),str(p)
 b=p.read_bytes()
 assert len(b)==s.st_size and ident(s)==ident(p.lstat()),str(p)
 return b
def info(p,b=None):
 if b is None:b=read(p)
 return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlobSHA':blob(b)}
def encoded(j):return (json.dumps(j,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()
def transform(p,b,ops):
 initial=b; records=[]
 for old,new,count in ops:
  x=old.encode(); y=new.encode()
  assert b.count(x)==count,(str(p),old,b.count(x),count)
  offsets=[]; start=0
  while True:
   i=b.find(x,start)
   if i<0:break
   offsets.append(i);start=i+len(x)
  before=sha(b);b=b.replace(x,y)
  records.append({'old':old,'new':new,'occurrences':count,'byteOffsetsBefore':offsets,'sha256Before':before,'sha256After':sha(b)})
 back=b
 for r in reversed(records):
  assert sha(back)==r['sha256After']
  assert back.count(r['new'].encode())==r['occurrences']
  back=back.replace(r['new'].encode(),r['old'].encode())
  assert sha(back)==r['sha256Before']
 assert back==initial
 return b,{'parent':info(p,initial),'childBytes':len(b),'childSHA256':sha(b),'operations':records,'wholeForwardAndReverseExact':True}
def functions(b):
 s=b.decode();t=ast.parse(s)
 return {n.name:ast.get_source_segment(s,n).encode() for n in t.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def reviews(b):
 t=ast.parse(b); v=[n.value for n in t.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='expected_reviews' for x in n.targets)]
 assert len(v)==1
 return ast.literal_eval(v[0])




# Existing exact nine-helper authoring mechanism; this program only writes source.

ORIGINAL=A/'native-outer-r3-current-engine-identity/create-root-review-binding-r1.py'
ob=read(ORIGINAL);assert len(ob)==43985 and sha(ob)=='7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb'
originalHelpers=functions(ob);assert len(originalHelpers)==9 and functions(read(__file__))==originalHelpers
review_paths={'controller':S/'root-controller-source-review-r1.json','whole-new-outer-review':D/'root-whole-outer-source-review-r1.json'}
root_bodies={}
for label,p in review_paths.items():
 b=read(p);r=EXPECTED_REVIEWS[label];assert len(b)==r['bytes'] and sha(b)==r['sha256']
 root_bodies[label]=b
for label,b in root_bodies.items():
 r=json.loads(b)
 assert r['accepted'] is True and r['acceptedSourceOnly'] is True and r['nativeAuthorized'] is False
 assert r['ownerAgent']=='agent-8af61d3d52e94198b2d2a0e250635bbb' and r['ownerRun']=='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
 assert r['sourceCommit']=='5411bae2cc62bd908f6a5b3ca519d89757bf258a'
 assert r['wholeSourceFreeze']['sha256']=='8fd55b4dfdd2900bff41003bc0a00a4630ec2e673a555d6ace5b8f22255bb6fc'
 assert r['baselineDispositionPreserved']=='0397f5efc93336faeeccd2662d4c5401a7045a3f5ced52fdd09b07acc94af549'
assert json.loads(root_bodies['whole-new-outer-review'])['acceptedControllerReview']['sha256']==EXPECTED_REVIEWS['controller']['sha256']
assert json.loads(root_bodies['whole-new-outer-review'])['nextBinding']=="Bind only these exact review leaves and existing historical/current-role descriptors using the original three-file binder. Recompute full15-field original bootstrap allocation equality and dependent digest consistency after the final grant is bound. Publish/full-readback. A separate current one-use Native grant is still required."
rootReviewSHA=EXPECTED_REVIEWS['controller']['sha256']
freezePath=N/'whole-source-inverse-and-control-freeze-r1.json';fb=read(freezePath)
assert len(fb)==309642 and sha(fb)=='8fd55b4dfdd2900bff41003bc0a00a4630ec2e673a555d6ace5b8f22255bb6fc'
freeze=json.loads(fb)
assert freeze['protectedOriginalCount']==422 and len(freeze['protectedOriginals'])==422
assert freeze['fullInverseCount']==22 and len(freeze['allFrozenControls'])==22
protected={}
for row in freeze['protectedOriginals']+freeze['allFrozenControls']:
 p=Path(row['path']);b=read(p);assert len(b)==row['bytes'] and sha(b)==row['sha256']
 if 'gitBlob'in row:assert blob(b)==row['gitBlob']
 if 'gitBlobSHA'in row:assert blob(b)==row['gitBlobSHA']
 protected[str(p)]=info(p,b)
for p in [ORIGINAL,freezePath,*review_paths.values(),N/'complete-public-source-readback-r1.json',N/'readback-only-leaf-delivery-r1.json']:
 protected[str(p)]=info(p)
ancestors={os.getpid()};cur=os.getppid()
while cur>1 and cur not in ancestors:
 ancestors.add(cur)
 try:cur=int(Path('/proc/'+str(cur)+'/stat').read_text().split(') ',1)[1].split()[1])
 except (OSError,ValueError,IndexError):break
ps=subprocess.run(['ps','-eo','pid=,ppid=,args='],capture_output=True,text=True,check=True,timeout=5).stdout
matches=[]
for line in ps.splitlines():
 z=line.strip().split(None,2)
 if len(z)==3 and int(z[0]) not in ancestors and any(str(p) in z[2] for p in [N,O]):matches.append({'pid':int(z[0]),'ppid':int(z[1]),'args':z[2]})
assert not matches,matches
OWNERSHIP_INTAKE.update(prewriteAtUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),prewriteMatchingProcesses=matches,prewriteAncestors=sorted(ancestors))
native=read(S/'native-spec.json');assert len(native)==10614 and sha(native)=='3cb14a66c63708eafbd926c83e2199684772a9a143867ee290dc9bf8b55b6e0e'
assert read(D/'native-spec.json')==native
n0=json.loads(native);binding=n0['executionBinding']
assert binding['state']=='BOUND_FOR_SEPARATE_ROOT_ALLOCATION' and binding['sourceOnly'] is True and binding['actualNativeAuthority']=='SEPARATE_ROOT_GRANT_REQUIRED'
assert binding['resourceRelease'] is False and n0['status']=='SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT'
assert all(x is None for x in n0['sourceReview'].values())
assert n0['resultPolicy']['candidateAuthorized'] is False and n0['methods']==10
assert n0['baselinePrerequisite']=={'bytes':12850,'cohort':'baseline','qualifiedMethodCount':10,'sha256':'0397f5efc93336faeeccd2662d4c5401a7045a3f5ced52fdd09b07acc94af549','source':'523cfc1622fa9b7ea749fb4b95b0f8f6d614e771'}
peerEvidence=[]
for row in binding['currentPeerEvidence']:
 p=Path(row['path']);b=read(p);assert len(b)==row['bytes'] and sha(b)==row['sha256']
 peerEvidence.append(info(p,b));protected[str(p)]=info(p,b)
assert len(peerEvidence)==3
assert {row['sha256'] for row in peerEvidence}=={'a0ed502d753ea37f3de187699375c9ae027e36b339ea9aad9dc0c6dfa40a5502'}
launchSource=read(D/'gcp_launcher.py');assert len(launchSource)==26360 and sha(launchSource)=='14d81161a2497096660c8cd8c4cd515be17f67a6d6121de1f4ca8acac2a5191e'
rv0=reviews(launchSource);rv=json.loads(json.dumps(rv0));assert len(rv)==9
ops=[]
for label in ['controller','whole-new-outer-review']:
 before=rv0[label];assert before['sha256'] is None and before['path']==str(review_paths[label])
 after={**before,'sha256':EXPECTED_REVIEWS[label]['sha256']};rv[label]=after
 ops.append((repr(before),repr(after),1))
launcher,lp=transform(D/'gcp_launcher.py',launchSource,ops)
assert reviews(launcher)==rv and functions(launchSource)==functions(launcher) and len(functions(launcher))==18
sourceReviews=[]
for label,row in rv.items():
 b=read(row['path']);assert sha(b)==row['sha256']
 sourceReviews.append({'label':label,**info(row['path'],b)});protected[row['path']]=info(row['path'],b)
 if label not in ['controller','whole-new-outer-review']:assert rv0[label]==row
assert len(sourceReviews)==9
allocation=read(D/'root-allocation.template.json');assert len(allocation)==1178 and sha(allocation)=='6ec540e9d7ea90f65eaf687a53b285c109f76d03e07e37c4243501601f9a7c4b'
allocBound,ap=transform(D/'root-allocation.template.json',allocation,[
 ('"rootSourceReviewSHA256": null','"rootSourceReviewSHA256": '+json.dumps(rootReviewSHA),1)])
a0=json.loads(allocation);a1=json.loads(allocBound);ea=json.loads(allocation);ea.update(rootSourceReviewSHA256=rootReviewSHA);assert a1==ea
assert a1['authorized'] is False and a1['candidateAuthorized'] is True and a1['rootAuthorizationReference'] is None
assert a1['specSHA256']==sha(native) and a1['baselineActualMethods']==10 and a1['baselineDispositionSHA256']==n0['baselinePrerequisite']['sha256']
launch=read(D/'launch-spec.template.json');assert len(launch)==8419 and sha(launch)=='8df69216e7c50b3e9e11d0011e4551525fe3004a0479f68007e55156fa5a9dd6'
l0=json.loads(launch);assert l0['reviewInputs']==rv0 and l0['executionBinding']==binding
assert l0['nativeSpecSHA256']==sha(native) and l0['launcherSHA256']==sha(launchSource) and l0['allocationSHA256']==sha(allocation)
launchOps=[]
for label in ['controller','whole-new-outer-review']:
 before=json.dumps(rv0[label],sort_keys=True,indent=2).replace('\n','\n    ')
 after=json.dumps(rv[label],sort_keys=True,indent=2).replace('\n','\n    ')
 launchOps.append((json.dumps(label)+': '+before,json.dumps(label)+': '+after,1))
launchOps.extend([
 ('"rootSourceReviewSHA256": null','"rootSourceReviewSHA256": '+json.dumps(rootReviewSHA),1),
 ('"launcherSHA256": '+json.dumps(sha(launchSource)),'"launcherSHA256": '+json.dumps(sha(launcher)),1),
 ('"allocationSHA256": '+json.dumps(sha(allocation)),'"allocationSHA256": '+json.dumps(sha(allocBound)),1)])
launchBound,sp=transform(D/'launch-spec.template.json',launch,launchOps)
l1=json.loads(launchBound);el=json.loads(launch);el.update(reviewInputs=rv,rootSourceReviewSHA256=rootReviewSHA,launcherSHA256=sha(launcher),allocationSHA256=sha(allocBound));assert l1==el
assert l1['nativeAllocation'] is False and l1['candidateAuthorized'] is True and l1['automaticRetry'] is False
assert l1['rootAuthorizationReference'] is None and l1['status']==l0['status']
controller=read(S/'run_original_anytypecore_baseline.py')
assert len(controller)==85609 and sha(controller)=='c360d78d3b958bda9d36c5257fd76d6606b236959380b3c460ecfabbcb2a029f'
assert len(functions(controller))==44
# The original bootstrap allocation expression is checked again after Root binding.
bootstrap=read(D/'control_bootstrap.py');supervisor=read(D/'remote_supervisor.py')
assert sha(bootstrap)=='6010d4f1e7f47a8896e08a849b3cc9dbb2afc39eefedd1d80fe0c78c67052960'
assert sha(supervisor)=='60244c3cb451d324d2947d3cb288b15f735eca38be3c93ce869bfee2250c876e'
current_constants={}
for label,body in [('bootstrap',bootstrap),('supervisor',supervisor),('launcher',launcher)]:
 values={}
 for node in ast.parse(body).body:
  if isinstance(node,ast.Assign)and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
   try:values[node.targets[0].id]=ast.literal_eval(node.value)
   except (ValueError,TypeError):pass
 current_constants[label]=values
assert current_constants['bootstrap']['CONTROL_SHA']==current_constants['supervisor']['CONTROLLER_SHA']==current_constants['launcher']['CONTROLLER_SHA']==sha(controller)
assert a1['controllerSHA256']==l1['controllerSHA256']==n0['controllerSHA256']==sha(controller)
assert current_constants['launcher']['NATIVE_SPEC_SHA']==a1['specSHA256']==l1['nativeSpecSHA256']==sha(native)
assert current_constants['launcher']['SUPERVISOR_SHA']==a1['supervisorSHA256']==l1['supervisorSHA256']==sha(supervisor)
assert current_constants['launcher']['BOOTSTRAP_SHA']==l1['bootstrapSHA256']==sha(bootstrap)
assert current_constants['launcher']['CANCEL_SHA']==l1['cancelReaderSHA256']==sha(read(D/'cancel_native.py'))
assert current_constants['launcher']['SNAPSHOT_SHA']==l1['closureReaderSHA256']==sha(read(D/'read_native_closure.py'))
assert l1['launcherSHA256']==sha(launcher) and l1['allocationSHA256']==sha(allocBound)
payload_bodies={'run_original_anytypecore_baseline.py':controller,'native-spec.json':native,'remote_supervisor.py':supervisor,'root-allocation.json':allocBound}
assert len(n0['inputs'])==11
for item in n0['inputs']:
 body=read(S/'inputs'/item['path']);assert len(body)==item['bytes']and sha(body)==item['sha256']
 payload_bodies['inputs/'+item['path']]=body
assert len(payload_bodies)==15 and all(len(x)<=1024**2 for x in payload_bodies.values())
source_payload={'schema':'pinkha.atomic-storage-native-control-payload/1','agent_id':a1['agent_id'],'conversation_id':a1['conversation_id'],'run':a1['run'],'source':a1['source'],'attempt':a1['attempt'],'files':{k:{'bytes':len(b),'sha256':sha(b),'base64':base64.b64encode(b).decode()}for k,b in payload_bodies.items()}}
source_payload_raw=(json.dumps(source_payload,sort_keys=True)+'\n').encode();assert len(source_payload_raw)<=2*1024**2
cfg={**l1,'agent':a1['agent_id'],'conversation':a1['conversation_id'],'run':a1['run'],'allocationRecord':a1,'allocationRaw':allocBound.decode(),'payloadSHA256':sha(source_payload_raw),'fileIdentities':{k:{'bytes':len(b),'sha256':sha(b)}for k,b in payload_bodies.items()}}
node=[x for x in ast.walk(ast.parse(bootstrap))if isinstance(x,ast.For)and ast.unparse(x.target)=='(key, expected_value)']
assert len(node)==1 and isinstance(node[0].iter.func.value,ast.Dict)
expect=eval(compile(ast.Expression(node[0].iter.func.value),'original-bootstrap-allocation-dictionary-only','eval'),{'__builtins__':{}},{**current_constants['bootstrap'],'CFG':cfg,'obj':source_payload,'MIB':1024**2})
assert len(expect)==15 and all(a1[k]==v for k,v in expect.items())
identity_comparison={'exactOriginalBootstrapAllocationFields':expect,'fieldCount':15,'allFieldsMatchAfterCurrentRootSourceReviewBinding':True,'full15PayloadBodies':[{'path':k,'bytes':len(b),'sha256':sha(b)}for k,b in payload_bodies.items()],'payloadBytes':len(source_payload_raw),'payloadSHA256':sha(source_payload_raw),'allCurrentControllerConsumerDigestsMatch':True,'sourceOnly':True,'runtimeFunctionsExecuted':0}

absent=[D/'root-allocation.json',D/'launch-spec.json',Path(l1['gcpExecutionDirectory'])]
for p in absent:assert not os.path.lexists(p),str(p)
outputs={};chains=[]
for p,b,parent,parentData,chain in [
 (D/'gcp_launcher.review-bound.py',launcher,D/'gcp_launcher.py',launchSource,lp),
 (D/'root-allocation.review-bound.template.json',allocBound,D/'root-allocation.template.json',allocation,ap),
 (D/'launch-spec.review-bound.template.json',launchBound,D/'launch-spec.template.json',launch,sp)]:
 outputs[p]=b
 c=json.loads(json.dumps(chain));c['parent']=info(parent,parentData);c['childPath']=str(p);c['childGitBlobSHA']=blob(b);chains.append(c)
 outputs[Path(str(p)+'.diff')]=''.join(difflib.unified_diff(parentData.decode().splitlines(True),b.decode().splitlines(True),fromfile=str(parent),tofile=str(p))).encode()
for p,row in protected.items():assert info(p)==row,('protected_changed',p)
proof={
 'schema':'pinkha.atomic-original-candidate-r7-exact-root-review-binding/1',
 'status':'CURRENT_SOURCE_REVIEWS_BOUND_NATIVE_UNALLOCATED',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'sourceCommit':'5411bae2cc62bd908f6a5b3ca519d89757bf258a',
 'parentCommit':'3a3f33dca900f56a53608782bbb70544117c2298',
 'agent':'agent-8af61d3d52e94198b2d2a0e250635bbb','run':'chat-f4487ab8e6b34c8dabbdda5d676e76ed','conversation':'conv-255b921ab603498188a57fe1ea49dfdb',
 'currentRootSourceReviews':[{ 'label':k,**info(p)}for k,p in review_paths.items()],
 'acceptedSourceFreeze':info(freezePath),'originalNineHelperMechanism':info(ORIGINAL),
 'allNineAuthorFunctionsByteExact':{k:sha(v)for k,v in originalHelpers.items()},
 'fullOriginal15FieldIdentityCheckAfterReviewBinding':identity_comparison,
 'fullForwardReverseChains':chains,'fullChainCount':3,
 'all18LauncherHelpersByteExact':{k:sha(v)for k,v in functions(launcher).items()},
 'nativeControllerUnchanged':info(S/'run_original_anytypecore_baseline.py'),
 'nativeSpecsUnchanged':[info(S/'native-spec.json'),info(D/'native-spec.json')],
 'all44NativeFunctionBodiesUnchangedByBinding':True,
 'completeNineSourceReviewInputs':sourceReviews,
 'sixHistoricalAndProductReviewsAndActualFailedBaselineUnchanged':True,
 'sourceExecutionBindingUnchanged':binding,'threeDistinctPeerRowsShareSameAuthoritativeRootRoleRecord':True,
 'fullCurrentPeerEvidenceChecked':peerEvidence,
 'all422ProtectedOriginalsAnd22FrozenSourceBodiesUnchanged':True,
 'protectedBeforeAfterExact':list(protected.values()),
 'immutableTemplatesPreserved':True,'originalNativeSourceReviewNullFieldsUntouched':True,
 'NativeAuthority':False,'MacInvocations':0,'generatedRuntimeInvocations':0,
 'actualAllocationAndExecutionPathsAbsent':[str(p)for p in absent],
 'originalProduct69AndTenMethodsAnd3Pins1028And80AppPinsUnchanged':True,
 'candidateInertMarkerTrueRemainsDistinctFromFalseActualAuthorization':True,
 'baselineNative3Pass7FailExit65AndWrapper31_625Over24MiBFailuresPreserved':True,
 'existing39GCPControlsReused':True,'newControlRuns':0,
 'ownCurrentMiB':[160,256],
 'peerFloorsMiB':{'root':[256,256],'engine':[64,256],'research':[64,256]},
 'resourceRelease':False,'requiredNext':'Separate exact Root one-use candidate Native allocation; original live capacity, ownership and unused namespace gates remain mandatory.'
}
proofPath=O/'root-review-binding-r7.json';outputs[proofPath]=encoded(proof)
outputs[O/'root-review-binding-ownership-intake-r7.json']=encoded(OWNERSHIP_INTAKE)
outputs[O/'ROOT_REVIEW_BINDING_R7.md']=("""# Atomic candidate R7: exact current source review binding

The original nine author helpers produce three separate outer derivatives. Only the two current Root review descriptors, the allocation source-review SHA, and their strictly dependent launcher/allocation digests change. All eighteen launcher helpers, all forty-four native functions and both native-spec bodies remain byte-exact.

The actual Root-qualified failing baseline 0397 remains the eleventh original input. All six historical/product reviews and the baseline review stay unchanged. The original ten fixtures,69 sources,3 pins/1028 dependency entries,80 App pins,0180 sampler and48 MiB supervisor allowance remain unchanged.

Source-only authorized/nativeAllocation flags remain false and actual grant references null. The original candidateAuthorized=true template marker is inert. Atomic is currently160/256 MiB; Root256/256,Engine64/256 andResearch64/256 floors remain bound to the complete a0ed authority. No runtime, Mac command, control-suite rerun, resource release, cache or archive mutation occurred. A separate one-use Native grant and the original live admission gates are still required.
""").encode()
authorp=O/'create-root-review-binding-r7.py';authorb=read(__file__)
sourceReadback=N/'complete-public-source-readback-r1.json';srb=read(sourceReadback)
assert len(srb)==69367 and sha(srb)=='44eb5a61bf6180340e739828316a1299c57126ae9b0a155eea4673619a6f9e36'
leafReadback=N/'readback-only-leaf-delivery-r1.json';lrb=read(leafReadback)
assert len(lrb)==2609 and sha(lrb)=='c8601fe8546699cd4e4097b9bdc4d44431a99f8c33b8b7978136a9e6cb16b1ee'
publish={**outputs,authorp:authorb,**{p:root_bodies[k]for k,p in review_paths.items()},leafReadback:lrb}
indexp=O/'root-review-binding-publication-input-r7.json'
rows=[{'publicPath':PREFIX+str(p.relative_to(A)),**info(p,b)}for p,b in publish.items()]
idx={'schema':'pinkha.atomic-r7-root-review-binding-publication-input/1','parentCommit':'3a3f33dca900f56a53608782bbb70544117c2298','rows':rows,'fileCount':len(rows),'totalBytes':sum(x['bytes']for x in rows),'NativeAuthority':False}
for p in [*outputs,authorp,indexp]:assert not os.path.lexists(p),str(p)
for p,b in {**outputs,authorp:authorb}.items():
 assert p.is_relative_to(N) or p.is_relative_to(O)
 with p.open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert read(p)==b
with indexp.open('xb')as f:f.write(encoded(idx));f.flush();os.fsync(f.fileno())
for p,row in protected.items():assert info(p)==row,('final_protected_changed',p)
print(json.dumps(dict(status=proof['status'],proof=info(proofPath),index=info(indexp),publicationFiles=idx['fileCount']+1,publicationBytes=idx['totalBytes']+len(read(indexp)),bound=[info(Path(x['childPath']))for x in chains],protectedFiles=len(protected),actualNative=False,MacActions=0)))
