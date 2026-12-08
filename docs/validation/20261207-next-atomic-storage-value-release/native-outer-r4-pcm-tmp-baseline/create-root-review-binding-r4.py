import ast,datetime,difflib,hashlib,json,os,stat,subprocess,re
from pathlib import Path
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'atomic-storage-release-preclaim'
N=A/'native-acceptance-source-r4-pcm-tmp-baseline'
O=A/'native-outer-r4-pcm-tmp-baseline'
PREFIX='docs/validation/20261207-next-atomic-storage-value-release/'
OWN_INTAKE=json.loads("{\"atUTC\":\"2026-12-08T04:00:10.211418+00:00\",\"freezeKeys\":{\"acceptedSampler\":6,\"actualVerification\":10,\"agent\":\"agent-8af61d3d52e94198b2d2a0e250635bbb\",\"allFrozenControls\":21,\"allProtectedOriginalsUnchanged\":283,\"atUTC\":\"2026-12-08T03:36:12.986183+00:00\",\"branch\":\"codex/chatgpt-wave15-next-atomic-storage-value-release-20261207\",\"conversation\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"currentPeers\":4,\"diffs\":10,\"expectedParent\":\"b32453fb2b58ee94bb5a5d83ea25ddb5e921d8ba\",\"freshOwnership\":4,\"frozenControlBytes\":684497,\"frozenControlCount\":21,\"grant\":4,\"jsonSemanticChanges\":3,\"nativeFunctions\":6,\"originalAuthorHelpers\":3,\"originalPackage\":8,\"originalProductAndNativeOwnerRetained\":true,\"outerFunctions\":5,\"parentFreeze\":4,\"parentReviewBinding\":4,\"profile\":19,\"protectedOriginalCount\":283,\"run\":\"chat-f4487ab8e6b34c8dabbdda5d676e76ed\",\"safety\":11,\"schema\":\"pinkha.original-atomic-baseline10-r4-pcm-held-peers-source-freeze/1\",\"status\":\"SOURCE_IMPLEMENTED_UNBOUND_NO_MAC_NO_NATIVE\",\"task\":\"1221258535194862\",\"wholeSourceInverses\":21},\"matchingProcesses\":[],\"ancestors\":[1515633,2529895,2529897],\"heartbeats\":[{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-f4487ab8e6b34c8dabbdda5d676e76ed.json\",\"sha256\":\"de68d95355d44c5a5eb2511870dfd9962e3e56a6b476cb55432b39e913d610e1\",\"body\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-f4487ab8e6b34c8dabbdda5d676e76ed\",\"state\":\"working\",\"stage\":\"Atomic original PCM sampler implemented, Root accepted and fully published b32453fb. Preparing fresh original baseline10 source; GCP160/256, Mac0/Native0.\",\"evidence\":\"Source89d83f, proof257f34d2, Root11a8a576, full17/565641B readbackdba658d4. Reused36 Core controls; no new runtime. Original product/10fixtures/69sources/3pins1028/80App pins exact; candidate gated, no release.\",\"at\":1796700196,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-8af61d3d52e94198b2d2a0e250635bbb\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO / PDF R2\",\"first_at\":1796683685}},{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-3c33b21eeb3f4aae90058dc1f3074308.json\",\"sha256\":\"3ec52b5f27b18147a8ef5602c32b78bdc7684b9452498a0b02a9d514b5678515\",\"body\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-3c33b21eeb3f4aae90058dc1f3074308\",\"state\":\"working\",\"stage\":\"Core40 R4 source frozen; exact held R3 GCP accounting and original sealer source prepared\",\"evidence\":\"R4 fed2/a8f56/docs8535 immutable, Native ungranted. GCP219nodes210files45912684B fully rehashed; sealer7127 source-only, proof292f. No archive execution/Mac/retry/release. Old hold2624/2304 remains.\",\"at\":1796701124,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-e5f3e53795564c35a8d9e0db3f7368b4\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO\",\"first_at\":1796683698}},{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-b7578f4c020e43849da5337f9fd906ab.json\",\"sha256\":\"ca7de26742e79da8f9d76f71bac7c401ebc84ded93b24d734b836f0e6cd6559e\",\"body\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-b7578f4c020e43849da5337f9fd906ab\",\"state\":\"working\",\"stage\":\"R3 transport source published; original stage sparse-history preservation boundary identified\",\"evidence\":\"R3 ba7c/3dc1 source-only public3a40, full6/21148B readback416e. Original stage8MiB/32MiB old-tree cap cannot cover retained37GiB CAS; reportf6c066 sent Root. No Mac/Native; Mac2624/2304 + GCP256/512 held.\",\"at\":1796700857,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-30674a23edc04dc3b3771c6d255c64dd\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"Pinkha Research Workspace\",\"first_at\":1796504342}},{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-244d5457ef784b1384cfaa7e4fc4d880.json\",\"sha256\":\"a1005dd01acfb44b7956c3e3ee23c422cb4ba488ca0ed1a3697957ebd460f640\",\"body\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-244d5457ef784b1384cfaa7e4fc4d880\",\"state\":\"working\",\"stage\":\"Original Core40 one baseline1cf2 and Heading one stagee7af issued; Atomic R4 accepted24a4; all three actual workers resumed\",\"evidence\":\"Core96ca/1cf2, Heading16eb/e7af, Atomic24a4 binding; no new actual job reported. Root+3 resumed03:53 after interrupted status; no duplicate dispatch. ForeignMac1 notice2211 acknowledged9d451. NEXT110SENT03:37:40; NEXT111target04:02:40/max04:07:40.\",\"at\":1796702224,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-47d24eb4e77347f6a89ad79ed46edd17\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO\",\"first_at\":1796504269}}],\"newOutputAbsence\":[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-acceptance-source-r4-pcm-tmp-baseline/baseline/native-spec.review-bound.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r4-pcm-tmp-baseline/baseline/native-spec.review-bound.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r4-pcm-tmp-baseline/baseline/gcp_launcher.review-bound.py\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r4-pcm-tmp-baseline/baseline/root-allocation.review-bound.template.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r4-pcm-tmp-baseline/baseline/launch-spec.review-bound.template.json\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r4-pcm-tmp-baseline/create-root-review-binding-r4.py\",\"absent\":true},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r4-pcm-tmp-baseline/root-review-binding-r4.json\",\"absent\":true}],\"asana\":{\"task\":\"1221258535194862\",\"modified_at\":\"2026-12-08T03:22:41.559Z\"},\"git\":{\"parent\":\"cff5cba53c6e2ad1cff60b93ed5be82627f58020\",\"refUpdate\":{\"success\":true}}}")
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
reviewPath=N/'baseline/root-controller-source-review-r1.json';rb=read(reviewPath)
reviewSHA='24a403c69ce51a8c1cca806b74c4f50a62d4299e22555cc5ec56c88864fb7fed'
assert len(rb)==24604 and sha(rb)==reviewSHA and read(O/'baseline/root-whole-outer-source-review-r1.json')==rb
root=json.loads(rb);assert root['sourceAccepted'] is True and root['MacNativeAuthorized'] is False and root['baselineOnly'] is True
assert root['operatorAgent']=='agent-8af61d3d52e94198b2d2a0e250635bbb' and root['operatorRun']=='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
binding=root['sourceExecutionBinding'];assert binding['state']=='BOUND_FOR_SEPARATE_ROOT_ALLOCATION'
assert binding['sourceOnly'] is True and binding['resourceRelease'] is False and binding['actualNativeAuthority']=='SEPARATE_ROOT_GRANT_REQUIRED'
assert binding['qualifiedRootHEAD']=='83eac610282470663ef9ae493070ee4576f07d49' and len(binding['currentPeerEvidence'])==3
peerEvidence=[]
for row in binding['currentPeerEvidence']:
 p=Path(row['path']);b=read(p);assert len(b)==row['bytes'] and sha(b)==row['sha256'];peerEvidence.append(info(p,b))
freezePath=N/'whole-source-inverse-and-control-freeze-r1.json';fb=read(freezePath)
assert len(fb)==267856 and sha(fb)=='b5544bc287d4e50ba3bc467c9b7788b2a860d04745c1540cd178ae0837a19787'
freeze=json.loads(fb);assert len(freeze['allProtectedOriginalsUnchanged'])==283 and len(freeze['allFrozenControls'])==21
protected={}
for row in freeze['allProtectedOriginalsUnchanged']+freeze['allFrozenControls']:
 p=Path(row['path']);b=read(p);assert len(b)==row['bytes'] and sha(b)==row['sha256']
 if 'gitBlob'in row:assert blob(b)==row['gitBlob']
 protected[str(p)]=info(p,b)
for p in [ORIGINAL,freezePath,reviewPath,O/'baseline/root-whole-outer-source-review-r1.json',N/'current-root-held-envelope-source-mapping-r1.json']:
 protected[str(p)]=info(p)
for row in peerEvidence:protected[row['path']]=row
# Current own source scope checked again, excluding only the live observer ancestry.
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
OWN_INTAKE.update(prewriteAtUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),prewriteMatchingProcesses=matches,prewriteAncestors=sorted(ancestors))
S=N/'baseline';D=O/'baseline'
native=read(S/'native-spec.json');assert sha(native)=='cf86584c31e18057586b26da6355ba376fe36b27132025366a9c95f7ccce567a'
assert read(D/'native-spec.json')==native
n0=json.loads(native);assert n0['executionBinding'] is None and n0['status']=='SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT'
assert all(x is None for x in n0['sourceReview'].values())
assert n0['resultPolicy']['candidateAuthorized'] is False and n0['methods']==10
insert=json.dumps(binding,sort_keys=True,ensure_ascii=False,indent=2).replace('\n','\n  ')
nativeBound,np=transform(S/'native-spec.json',native,[('"executionBinding": null','"executionBinding": '+insert,1)])
n1=json.loads(nativeBound);expectedNative=json.loads(native);expectedNative['executionBinding']=binding;assert n1==expectedNative
assert n1['sourceReview']==n0['sourceReview'] and n1['status']==n0['status']
# Preserve the two independent existing review paths, despite the identical SHA.
launchSource=read(D/'gcp_launcher.py');assert sha(launchSource)=='b0028f1f86d4e1b62da5424c33f8ae23f0f5bf35117773a9e534f1134eb35c67'
rv0=reviews(launchSource);rv=json.loads(json.dumps(rv0));assert len(rv)==8
ops=[]
for label in ['controller','whole-new-outer-review']:
 before=rv0[label];assert before['sha256'] is None
 after={**before,'sha256':reviewSHA};rv[label]=after
 ops.append((repr(before),repr(after),1))
ops.extend([('NATIVE_SPEC_SHA="'+sha(native)+'"','NATIVE_SPEC_SHA="'+sha(nativeBound)+'"',1),('TRANSPORT_ROOT/"native-spec.json"','TRANSPORT_ROOT/"native-spec.review-bound.json"',2)])
launcher,lp=transform(D/'gcp_launcher.py',launchSource,ops)
assert reviews(launcher)==rv and functions(launchSource)==functions(launcher) and len(functions(launcher))==18
sourceReviews=[]
for label,row in rv.items():
 b=read(row['path']);assert sha(b)==row['sha256']
 sourceReviews.append({'label':label,**info(row['path'],b)});protected[row['path']]=info(row['path'],b)
 if label not in ['controller','whole-new-outer-review']:assert rv0[label]==row
assert len(sourceReviews)==8
# Source-only allocation stays false; only the accepted review and dependent spec.
allocation=read(D/'root-allocation.template.json');assert sha(allocation)=='db00ad519f35c06ce8def1df204dd3842e4c8ab4f99bb199be2abc6caf697890'
allocBound,ap=transform(D/'root-allocation.template.json',allocation,[
 ('"rootSourceReviewSHA256": null','"rootSourceReviewSHA256": '+json.dumps(reviewSHA),1),
 ('"specSHA256": '+json.dumps(sha(native)),'"specSHA256": '+json.dumps(sha(nativeBound)),1)])
a0=json.loads(allocation);a1=json.loads(allocBound);ea=json.loads(allocation);ea.update(rootSourceReviewSHA256=reviewSHA,specSHA256=sha(nativeBound));assert a1==ea
assert a1['authorized'] is False and a1['candidateAuthorized'] is False and a1['rootAuthorizationReference'] is None
# Preserve every other launch field and full original lifecycle function body.
launch=read(D/'launch-spec.template.json');assert sha(launch)=='46dc0bd1a114e8061e6c3f755d8324484d89f59d2163edd1867d2727e2bcb890'
l0=json.loads(launch);assert l0['reviewInputs']==rv0 and l0['executionBinding'] is None
launchOps=[]
for label in ['controller','whole-new-outer-review']:
 before=json.dumps(rv0[label],sort_keys=True,indent=2).replace('\n','\n    ')
 after=json.dumps(rv[label],sort_keys=True,indent=2).replace('\n','\n    ')
 launchOps.append((json.dumps(label)+': '+before,json.dumps(label)+': '+after,1))
launchOps.extend([
 ('"rootSourceReviewSHA256": null','"rootSourceReviewSHA256": '+json.dumps(reviewSHA),1),
 ('"nativeSpecSHA256": '+json.dumps(sha(native)),'"nativeSpecSHA256": '+json.dumps(sha(nativeBound)),1),
 ('"launcherSHA256": '+json.dumps(sha(launchSource)),'"launcherSHA256": '+json.dumps(sha(launcher)),1),
 ('"allocationSHA256": '+json.dumps(sha(allocation)),'"allocationSHA256": '+json.dumps(sha(allocBound)),1),
 ('"executionBinding": null','"executionBinding": '+insert,1)])
launchBound,sp=transform(D/'launch-spec.template.json',launch,launchOps)
l1=json.loads(launchBound);el=json.loads(launch);el.update(reviewInputs=rv,rootSourceReviewSHA256=reviewSHA,nativeSpecSHA256=sha(nativeBound),launcherSHA256=sha(launcher),allocationSHA256=sha(allocBound),executionBinding=binding);assert l1==el
assert l1['nativeAllocation'] is False and l1['candidateAuthorized'] is False and l1['automaticRetry'] is False
assert l1['rootAuthorizationReference'] is None and l1['status']==l0['status']
controller=read(S/'run_original_anytypecore_baseline.py');assert sha(controller)=='d9fe2ec4142b139cac6574717dc3a7c0522d5ee828f1db8e948321bc4ed6357c'
assert len(functions(controller))==43
absent=[D/'root-allocation.json',D/'root-launch-spec.json',Path(l1['gcpExecutionDirectory'])]
for p in absent:assert not os.path.lexists(p)
# Actual controls remain untouched; new files are derived read-only inputs.
outputs={};chains=[]
for p,b,parent,parentData,chain in [
 (S/'native-spec.review-bound.json',nativeBound,S/'native-spec.json',native,np),
 (D/'native-spec.review-bound.json',nativeBound,D/'native-spec.json',native,np),
 (D/'gcp_launcher.review-bound.py',launcher,D/'gcp_launcher.py',launchSource,lp),
 (D/'root-allocation.review-bound.template.json',allocBound,D/'root-allocation.template.json',allocation,ap),
 (D/'launch-spec.review-bound.template.json',launchBound,D/'launch-spec.template.json',launch,sp)]:
 outputs[p]=b
 c=json.loads(json.dumps(chain));c['parent']=info(parent,parentData);c['childPath']=str(p);c['childGitBlobSHA']=blob(b);chains.append(c)
 outputs[Path(str(p)+'.diff')]=''.join(difflib.unified_diff(parentData.decode().splitlines(True),b.decode().splitlines(True),fromfile=str(parent),tofile=str(p))).encode()
for p,row in protected.items():assert info(p)==row,('protected_changed',p)
proof={
 'schema':'pinkha.atomic-original-baseline10-r4-exact-root-review-binding/1',
 'status':'SOURCE_REVIEW_AND_EXECUTION_BINDING_BOUND_NATIVE_UNALLOCATED',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'sourceCommit':'cff5cba53c6e2ad1cff60b93ed5be82627f58020',
 'agent':root['operatorAgent'],'run':root['operatorRun'],'conversation':'conv-255b921ab603498188a57fe1ea49dfdb',
 'rootCombinedAcceptance':info(reviewPath),'rootOuterSameFullAcceptance':info(O/'baseline/root-whole-outer-source-review-r1.json'),
 'acceptedSourceFreeze':info(freezePath),'originalNineHelperMechanism':info(ORIGINAL),
 'allNineAuthorFunctionsByteExact':{k:sha(v)for k,v in originalHelpers.items()},
 'fullForwardReverseChains':chains,'fullChainCount':5,
 'all18LauncherHelpersByteExact':{k:sha(v)for k,v in functions(launcher).items()},
 'nativeControllerUnchanged':info(S/'run_original_anytypecore_baseline.py'),
 'all43NativeFunctionBodiesUnchangedByBinding':True,
 'completeSourceReviewInputs':sourceReviews,'currentTwoReviewPathsBoundToSameExactSHA':True,
 'sixHistoricalAndProductReviewBodiesUnchanged':True,'sourceExecutionBinding':binding,
 'fullCurrentPeerEvidenceChecked':peerEvidence,
 'all283ProtectedOriginalsUnchanged':True,'all21FrozenControlsUnchanged':True,
 'protectedBeforeAfterExact':list(protected.values()),
 'immutableTemplatesPreserved':True,'originalNativeSourceReviewNullFieldsUntouched':True,
 'NativeAuthority':False,'MacInvocations':0,'generatedRuntimeInvocations':0,
 'actualAllocationAndExecutionPathsAbsent':[str(p)for p in absent],
 'originalProduct69AndTenMethodsAnd3Pins1028And80AppPinsUnchanged':True,
 'candidateUnchangedAndNotAuthorized':True,
 'existing36GCPControlsReused':True,'newControlRuns':0,
 'ownSourceMiB':[160,256],'ownHeldFloorMiB':[1184,1792],
 'peerFloorsMiB':{'root':[256,256],'engine':[2624,2304],'research':[2624,2304]},
 'resourceRelease':False,'requiredNext':'Fresh bounded original Mac1 admission and a separate exact Root one-use allocation; current data binding is not permission to execute.'
}
proofPath=O/'root-review-binding-r4.json';outputs[proofPath]=encoded(proof)
outputs[O/'root-review-binding-ownership-intake-r4.json']=encoded(OWN_INTAKE)
outputs[O/'ROOT_REVIEW_BINDING_R4.md']=("""# Original Atomic baseline10 R4: exact accepted source binding

The same complete Root acceptance 24a403c6 is bound at the two existing controller and outer review paths. All six historical and product reviews remain byte-exact. The original nine author helpers and eighteen runtime launcher helpers are reused unchanged.

The only native-spec change is the exact sourceExecutionBinding supplied by Root. The native controller remains d9fe2ec4; the accepted PCM sampler, all ten original test methods, original package and dependency source are unchanged. The two spec copies are separate .review-bound files. The launcher reads the new spec filename but keeps native-spec.json as the original remote payload name. Strictly dependent hashes are propagated through the source-only allocation and launch templates. Five complete forward/reverse chains are retained.

Actual allocation/nativeAllocation stay false, actual Root authorization stays null, candidate stays untouched, and no generated runtime program was invoked. The source status remains source-only and requires a separate grant. No extra36-control suite was executed. Both Engine and Research floors are2624/2304MiB; Root256/256MiB and the current own PDF1184/1792MiB floor remain held. Fresh actual admission and Root scheduling must account every current positive reservation, including the separate Lorvex notice; this source binding cannot release or supersede another hold.
""").encode()
# Canonical readback of the complete prior source commit is included unchanged.
sourceReadback=N/'complete-public-source-readback-r2.json';srb=read(sourceReadback)
assert len(srb)==180886 and sha(srb)=='73bf90d2350110ccd991b9472ba492e3f7771bf18458c6ba5e7766756fe5a1e2'
publish={**outputs,Path(__file__):read(__file__),reviewPath:rb,O/'baseline/root-whole-outer-source-review-r1.json':rb,sourceReadback:srb}
indexp=O/'root-review-binding-publication-input-r4.json'
rows=[{'publicPath':PREFIX+str(p.relative_to(A)),**info(p,b)}for p,b in publish.items()]
idx={'schema':'pinkha.atomic-r4-root-review-binding-publication-input/1','parentCommit':'cff5cba53c6e2ad1cff60b93ed5be82627f58020','rows':rows,'fileCount':len(rows),'totalBytes':sum(x['bytes']for x in rows),'NativeAuthority':False}
for p in [*outputs,indexp]:assert not os.path.lexists(p),str(p)
for p,b in outputs.items():
 assert p.is_relative_to(N) or p.is_relative_to(O)
 with p.open('xb')as f:f.write(b)
 assert read(p)==b
with indexp.open('xb')as f:f.write(encoded(idx))
for p,row in protected.items():assert info(p)==row,('final_protected_changed',p)
print(json.dumps(dict(status=proof['status'],proof=info(proofPath),index=info(indexp),publicationFiles=idx['fileCount']+1,publicationBytes=idx['totalBytes']+len(read(indexp)),bound=[info(Path(x['childPath']))for x in chains],protectedFiles=len(protected),actualNative=False,MacActions=0)))
