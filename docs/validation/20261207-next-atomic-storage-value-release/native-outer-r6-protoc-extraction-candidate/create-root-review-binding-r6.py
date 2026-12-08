# Original nine-helper mechanism; exact current review data binding only.
import ast,datetime,difflib,hashlib,json,os,stat,subprocess,re
from pathlib import Path
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'atomic-storage-release-preclaim'
N=A/'native-acceptance-source-r6-protoc-extraction-candidate'
O=A/'native-outer-r6-protoc-extraction-candidate'
S=N/'candidate';D=O/'candidate'
PREFIX='docs/validation/20261207-next-atomic-storage-value-release/'
EXPECTED_REVIEWS=json.loads("{\"controller\":{\"bytes\":4785,\"sha256\":\"5d986cd81e6332591cdf5880feedfe154da261d41fc05b2c06e1f1dc50adb6a6\"},\"whole-new-outer-review\":{\"bytes\":6394,\"sha256\":\"ac48a4341b49469166da5f509ba981f0a367b4958fae1ccc78be2672d0b969c9\"}}")
OWNERSHIP_INTAKE=json.loads("{\"atUTC\":\"2026-12-08T07:16:09.243441+00:00\",\"matchingProcesses\":[],\"ownHeartbeat\":{\"bytes\":695,\"sha256\":\"77e6eee08b02f611ea9dcca3ad23d088396ae513b7d6d5f2c59cd80fcdf17bb7\",\"body\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-f4487ab8e6b34c8dabbdda5d676e76ed\",\"state\":\"working\",\"stage\":\"Atomic R6 exact original binding prepared; current Root reviews pending\",\"evidence\":\"R6 c7b778/e445;44 full bodies exact df511.3-file original binder prepared; unchanged 43 native funcs/18 helpers.0397 qualified failing baseline; candidate0,Mac0,current160/256.Original15file payload and22witness gates retained.\",\"at\":1796713763,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-8af61d3d52e94198b2d2a0e250635bbb\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO / PDF R2\",\"first_at\":1796683685}},\"asanaTask\":\"1221258535194862\",\"asanaModifiedAt\":\"2026-12-08T06:59:35.191Z\",\"githubParent\":\"e445584e3f60e0bb94992c24c6679cba0a76defe\",\"rootExactCurrentAcceptance\":[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-acceptance-source-r6-protoc-extraction-candidate/candidate/root-controller-source-review-r1.json\",\"bytes\":4785,\"sha256\":\"5d986cd81e6332591cdf5880feedfe154da261d41fc05b2c06e1f1dc50adb6a6\"},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r6-protoc-extraction-candidate/candidate/root-whole-outer-source-review-r1.json\",\"bytes\":6394,\"sha256\":\"ac48a4341b49469166da5f509ba981f0a367b4958fae1ccc78be2672d0b969c9\"}],\"currentOwnCommitmentMiB\":[160,256],\"MacReadOrNativeAuthority\":false}")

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
 assert r['accepted'] is True and r['sourceOnly'] is True and r['nativeAuthorized'] is False
 assert r['agent']=='agent-8af61d3d52e94198b2d2a0e250635bbb' and r['run']=='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
 assert r['sourceCommit']=='c7b778c14d41aedf626f30fe3789b360f6b86a34'
 assert r['wholeFreeze']['sha256']=='893fcd5ae48bfc453c0e7b41a1ecfbac05b51f7ca2762e92f415a1f105bfe2b6'
 assert r['acceptedFailedBaseline']['sha256']=='0397f5efc93336faeeccd2662d4c5401a7045a3f5ced52fdd09b07acc94af549'
assert json.loads(root_bodies['whole-new-outer-review'])['allowedNextSourceBinding']['files']==['gcp_launcher.review-bound.py','root-allocation.review-bound.template.json','launch-spec.review-bound.template.json']
rootReviewSHA=EXPECTED_REVIEWS['controller']['sha256']
freezePath=N/'whole-source-inverse-and-control-freeze-r1.json';fb=read(freezePath)
assert len(fb)==267127 and sha(fb)=='893fcd5ae48bfc453c0e7b41a1ecfbac05b51f7ca2762e92f415a1f105bfe2b6'
freeze=json.loads(fb)
assert freeze['protectedOriginalCount']==346 and len(freeze['protectedOriginals'])==346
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
native=read(S/'native-spec.json');assert len(native)==10290 and sha(native)=='5e2581e2f91aa7e96c8e1b2e53422199156986b8dedbb6db78067045b348de7b'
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
assert {row['sha256'] for row in peerEvidence}=={'f1496663a2f37a8c9663c38c59e948ad466279cb36dfb6297527f610f5235a03'}
launchSource=read(D/'gcp_launcher.py');assert len(launchSource)==26304 and sha(launchSource)=='ce3f3a57fa0981fc9325a936c77acd74fab3d2b337bd74ffbc18ffa6fd0c035d'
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
allocation=read(D/'root-allocation.template.json');assert len(allocation)==1166 and sha(allocation)=='28e830215e129babedd09f30ebaf342d344d90ad0c5931dd28090d99e0436d0b'
allocBound,ap=transform(D/'root-allocation.template.json',allocation,[
 ('"rootSourceReviewSHA256": null','"rootSourceReviewSHA256": '+json.dumps(rootReviewSHA),1)])
a0=json.loads(allocation);a1=json.loads(allocBound);ea=json.loads(allocation);ea.update(rootSourceReviewSHA256=rootReviewSHA);assert a1==ea
assert a1['authorized'] is False and a1['candidateAuthorized'] is True and a1['rootAuthorizationReference'] is None
assert a1['specSHA256']==sha(native) and a1['baselineActualMethods']==10 and a1['baselineDispositionSHA256']==n0['baselinePrerequisite']['sha256']
launch=read(D/'launch-spec.template.json');assert len(launch)==8077 and sha(launch)=='f62c8143bd20c367f59af0560049a97321fbf019245cfea7341f302251a4393d'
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
assert len(controller)==85561 and sha(controller)=='0267fe79e81af8a2e57c801faf817591edeb315ef49fcfb8d360482e2510ea26'
assert len(functions(controller))==44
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
 'schema':'pinkha.atomic-original-candidate-r6-exact-root-review-binding/1',
 'status':'CURRENT_SOURCE_REVIEWS_BOUND_NATIVE_UNALLOCATED',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'sourceCommit':'c7b778c14d41aedf626f30fe3789b360f6b86a34',
 'parentCommit':'e445584e3f60e0bb94992c24c6679cba0a76defe',
 'agent':'agent-8af61d3d52e94198b2d2a0e250635bbb','run':'chat-f4487ab8e6b34c8dabbdda5d676e76ed','conversation':'conv-255b921ab603498188a57fe1ea49dfdb',
 'currentRootSourceReviews':[{ 'label':k,**info(p)}for k,p in review_paths.items()],
 'acceptedSourceFreeze':info(freezePath),'originalNineHelperMechanism':info(ORIGINAL),
 'allNineAuthorFunctionsByteExact':{k:sha(v)for k,v in originalHelpers.items()},
 'fullForwardReverseChains':chains,'fullChainCount':3,
 'all18LauncherHelpersByteExact':{k:sha(v)for k,v in functions(launcher).items()},
 'nativeControllerUnchanged':info(S/'run_original_anytypecore_baseline.py'),
 'nativeSpecsUnchanged':[info(S/'native-spec.json'),info(D/'native-spec.json')],
 'all44NativeFunctionBodiesUnchangedByBinding':True,
 'completeNineSourceReviewInputs':sourceReviews,
 'sixHistoricalAndProductReviewsAndActualFailedBaselineUnchanged':True,
 'sourceExecutionBindingUnchanged':binding,'threeDistinctPeerRowsShareSameAuthoritativeRootRoleRecord':True,
 'fullCurrentPeerEvidenceChecked':peerEvidence,
 'all346ProtectedOriginalsAnd22FrozenSourceBodiesUnchanged':True,
 'protectedBeforeAfterExact':list(protected.values()),
 'immutableTemplatesPreserved':True,'originalNativeSourceReviewNullFieldsUntouched':True,
 'NativeAuthority':False,'MacInvocations':0,'generatedRuntimeInvocations':0,
 'actualAllocationAndExecutionPathsAbsent':[str(p)for p in absent],
 'originalProduct69AndTenMethodsAnd3Pins1028And80AppPinsUnchanged':True,
 'candidateInertMarkerTrueRemainsDistinctFromFalseActualAuthorization':True,
 'baselineNative3Pass7FailExit65AndWrapper31_625Over24MiBFailuresPreserved':True,
 'existing39GCPControlsReused':True,'newControlRuns':0,
 'ownCurrentMiB':[160,256],
 'peerFloorsMiB':{'root':[256,256],'engine':[2624,2304],'research':[2624,2304]},
 'resourceRelease':False,'requiredNext':'Separate exact Root one-use candidate Native allocation; original live capacity, ownership and unused namespace gates remain mandatory.'
}
proofPath=O/'root-review-binding-r6.json';outputs[proofPath]=encoded(proof)
outputs[O/'root-review-binding-ownership-intake-r6.json']=encoded(OWNERSHIP_INTAKE)
outputs[O/'ROOT_REVIEW_BINDING_R6.md']=("""# Atomic candidate R6: exact current source review binding

The original nine author helpers produce three separate outer derivatives. Only the two current Root review descriptors, the allocation source-review SHA, and their strictly dependent launcher/allocation digests change. All eighteen launcher helpers, all forty-four native functions and both native-spec bodies remain byte-exact.

The actual Root-qualified failing baseline 0397 remains the eleventh original input. All six historical/product reviews and the baseline review stay unchanged. The original ten fixtures,69 sources,3 pins/1028 dependency entries,80 App pins,0180 sampler and48 MiB supervisor allowance remain unchanged.

Source-only authorized/nativeAllocation flags remain false and actual grant references null. The original candidateAuthorized=true template marker is inert. Atomic is currently160/256 MiB; Root256/256,Engine2624/2304 andResearch2624/2304 floors remain bound to the complete f149 authority. No runtime, Mac command, control-suite rerun, resource release, cache or archive mutation occurred. A separate one-use Native grant and the original live admission gates are still required.
""").encode()
authorp=O/'create-root-review-binding-r6.py';authorb=read(__file__)
sourceReadback=N/'complete-public-source-readback-r1.json';srb=read(sourceReadback)
assert len(srb)==60907 and sha(srb)=='df511bfea240b48a6e5d11f87c9b91e05095e84065b41455a0dff3476d53d453'
leafReadback=N/'readback-only-leaf-delivery-r1.json';lrb=read(leafReadback)
assert len(lrb)==2400 and sha(lrb)=='86c02c55303b3b69b43564920a7010f8e7b423adc6fe656c23d2cf4b30f779e2'
publish={**outputs,authorp:authorb,**{p:root_bodies[k]for k,p in review_paths.items()},leafReadback:lrb}
indexp=O/'root-review-binding-publication-input-r6.json'
rows=[{'publicPath':PREFIX+str(p.relative_to(A)),**info(p,b)}for p,b in publish.items()]
idx={'schema':'pinkha.atomic-r6-root-review-binding-publication-input/1','parentCommit':'e445584e3f60e0bb94992c24c6679cba0a76defe','rows':rows,'fileCount':len(rows),'totalBytes':sum(x['bytes']for x in rows),'NativeAuthority':False}
for p in [*outputs,authorp,indexp]:assert not os.path.lexists(p),str(p)
for p,b in {**outputs,authorp:authorb}.items():
 assert p.is_relative_to(N) or p.is_relative_to(O)
 with p.open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert read(p)==b
with indexp.open('xb')as f:f.write(encoded(idx));f.flush();os.fsync(f.fileno())
for p,row in protected.items():assert info(p)==row,('final_protected_changed',p)
print(json.dumps(dict(status=proof['status'],proof=info(proofPath),index=info(indexp),publicationFiles=idx['fileCount']+1,publicationBytes=idx['totalBytes']+len(read(indexp)),bound=[info(Path(x['childPath']))for x in chains],protectedFiles=len(protected),actualNative=False,MacActions=0)))
