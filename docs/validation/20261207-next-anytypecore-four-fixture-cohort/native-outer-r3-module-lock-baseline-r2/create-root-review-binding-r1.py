import ast,datetime,difflib,hashlib,json,os,stat
from pathlib import Path
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'anytypecore-four-fixture-cohort-preclaim'
N=A/'native-controller-r2-module-lock'
O=A/'native-outer-r3-module-lock-baseline-r2'
PREFIX='docs/validation/20261207-next-anytypecore-four-fixture-cohort/'
EXPECTED=json.loads("{\"baseline\":{\"launcher\":\"4d7a796fc396fcbb3fea495bea98ce16bd864f8447a1affc1d1aac347370b862\",\"allocation\":\"840c51cd4fa2286bf5ddcf2da86dc5a154c84a74c7cb870ac2100e80e2b19191\",\"launch\":\"4ec42f0f2ed0a5c459f6187cc3bcff4dda971d6b7478bfe2ab64613c700b94f7\",\"controller\":\"77547cab6bcac38b0cfa14ba72d43d90899e4f5612633670720cfebc8f1a241e\",\"spec\":\"ecd659e46151bcc3b1e4348601dc5dfdc95f1704d52a38fb937b0cd8a8e22598\"},\"candidate\":{\"launcher\":\"f8be2c8a1de2c08d8f619793a76bcb5f282ea48c4773df1413700e1fcb4530fe\",\"allocation\":\"742a805bcfd595d9cc08651d9d68d1159919d94ce0198f4da6b9bed834c0aa61\",\"launch\":\"6039ec9bfc493d78659b308daef35363a89cd25eef7552ce711a7fcdf310d0cf\",\"controller\":\"9ff449278a74150f11fd4b4e58bcd461e7a761e7072fbe51d0b23de631680d1b\",\"spec\":\"f9f031e2150f7b2ef3e27c00614d324a9dee07899aac71c8b9c1cf0babe3b4cf\"}}")
INNER='527f953e0b619e650754d5681be4be9a47250ee252a9c15e614026f41d29b6de'
OUTER='80d2a5e2a0395487440b8ed7fe77f3ba424469f1b53a9155f8e70698f29c18b7'
NEW_PATH=str(N/'root-controller-source-review-r1.json')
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


# Reuse the original create-only review-binding mechanism; do not execute any controller.
ORIGINAL=A/'native-outer-r2-control-path/create-root-review-binding-r1.py'
original=read(ORIGINAL);assert sha(original)=='e524efe9ff3311f3f81a08ca6f417e07c4948b8b61bc6e68e93ea825cdcb1c5a'
originalHelpers=functions(original);currentHelpers=functions(Path(__file__).read_bytes())
assert len(originalHelpers)==len(currentHelpers)==9 and originalHelpers==currentHelpers
grantPath=N/'root-reviewed-source-binding-allocation-r1.json'
grantBytes=read(grantPath);assert len(grantBytes)==2882 and sha(grantBytes)=='6d8ece9ca601aa0ce4ae629d1eaf463df6fe480c4b69311577c470f2fd728e72'
grant=json.loads(grantBytes)
assert grant['authorized']=='SOURCE_ONLY_EXACT_REVIEW_BINDING' and grant['assigneeAgent']=='agent-e5f3e53795564c35a8d9e0db3f7368b4'
assert grant['assigneeRun']=='chat-3c33b21eeb3f4aae90058dc1f3074308' and grant['nativeDiskMiB']==grant['nativeMemoryMiB']==0
innerBytes=read(NEW_PATH);outerBytes=read(O/'root-whole-outer-source-review-r1.json')
assert len(innerBytes)==114071 and sha(innerBytes)==INNER
assert len(outerBytes)==114734 and sha(outerBytes)==OUTER
innerReview=json.loads(innerBytes);outerReview=json.loads(outerBytes)
for review in [innerReview,outerReview]:
 assert review['status']=='SOURCE_REVIEW_CLEAR_NATIVE_UNBOUND'
 assert review['MacStageAuthorized'] is False and review['candidateGrantAuthorized'] is False
 assert review['resourceAllocation'] is False and review['SwiftOrNativeRuns']==0
 assert review['sourceOwner']==grant['assigneeAgent'] and review['sourceRun']==grant['assigneeRun']
assert innerReview['all51FullSourceBodies']==outerReview['all51FullSourceBodies']
assert len(innerReview['all51FullSourceBodies'])==51 and sum(x['bytes'] for x in innerReview['all51FullSourceBodies'])==1195006
protected={}
for row in innerReview['all51FullSourceBodies']:
 p=Path(row['path']);b=read(p)
 assert len(b)==row['bytes'] and sha(b)==row['sha256'] and blob(b)==row['gitBlob'],str(p)
 protected[str(p)]=info(p,b)
for p in [Path(NEW_PATH),O/'root-whole-outer-source-review-r1.json',grantPath,ORIGINAL,N/'whole-source-inverse-and-control-freeze-r1.json',N/'source-owner.json',O/'source-owner.json']:
 protected[str(p)]=info(p)
assert protected[str(N/'whole-source-inverse-and-control-freeze-r1.json')]['sha256']=='261ee44f5d8d06dbf0e4d94c146acb2603afa466bc18eb426433e9ddfc1c444a'
for cohort,e in EXPECTED.items():
 for p,h in [(O/cohort/'gcp_launcher.template.py',e['launcher']),(O/cohort/'root-allocation.template.json',e['allocation']),(O/cohort/'launch-spec.template.json',e['launch']),(N/cohort/'run_original_anytypecore_cohort.py',e['controller']),(N/cohort/'native-spec.json',e['spec']),(O/cohort/'native-spec.json',e['spec'])]:
  b=read(p);assert sha(b)==h,(p,sha(b),h);assert str(p) in protected
 for p in (O/cohort/'root-allocation.json',O/cohort/'root-launch-spec.json'):
  assert not os.path.lexists(p),str(p)
declared=json.loads(read(N/'baseline/native-spec.json'))['inputs']
assert len(declared)==15 and declared==json.loads(read(N/'candidate/native-spec.json'))['inputs']
inputs=[]
for entry in declared:
 p=N/'inputs'/entry['path'];b=read(p)
 assert len(b)==entry['bytes'] and sha(b)==entry['sha256'],entry
 inputs.append(p);assert str(p) in protected
actual=[]
for p in sorted((N/'inputs').rglob('*')):
 s=p.lstat();assert not stat.S_ISLNK(s.st_mode),str(p)
 if stat.S_ISDIR(s.st_mode):continue
 assert stat.S_ISREG(s.st_mode),str(p);actual.append(p)
assert sorted(inputs)==actual and sum(protected[str(p)]['bytes'] for p in inputs)==722766
outputs={};profiles={}
common=[('UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW',INNER,1),('UNBOUND_ROOT_CORE40_OUTER_REVIEW',OUTER,1)]
for cohort,e in EXPECTED.items():
 D=O/cohort
 source=read(D/'gcp_launcher.template.py')
 bound,sp=transform(D/'gcp_launcher.template.py',source,common)
 beforefunc=functions(source);afterfunc=functions(bound)
 assert len(beforefunc)==18 and beforefunc==afterfunc
 rv=reviews(bound);assert len(rv)==26
 expected_reviews=reviews(source)
 assert expected_reviews['controller']['path']==NEW_PATH
 assert expected_reviews['whole-new-outer-review']['path']==str(O/'root-whole-outer-source-review-r1.json')
 expected_reviews['controller']['sha256']=INNER
 expected_reviews['whole-new-outer-review']['sha256']=OUTER
 assert rv==expected_reviews
 rb=[]
 for name,v in sorted(rv.items()):
  b=read(v['path']);assert sha(b)==v['sha256'],(name,v)
  row=info(v['path'],b);rb.append({'label':name,**row});protected[str(v['path'])]=row
 oldalloc=read(D/'root-allocation.template.json')
 alloc,ap=transform(D/'root-allocation.template.json',oldalloc,[('UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW',INNER,1)])
 av=json.loads(alloc);ao=json.loads(oldalloc)
 ao['rootSourceReviewSHA256']=INNER;assert av==ao
 assert av['authorized'] is False and av['candidateAuthorized'] is False and av['otherCohortAuthorized'] is False
 assert av['rootAuthorizationReference']=='UNBOUND_SEPARATE_ROOT_NATIVE_GRANT'
 oldlaunch=read(D/'launch-spec.template.json')
 launch,lp=transform(D/'launch-spec.template.json',oldlaunch,[('UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW',INNER,2),('UNBOUND_ROOT_CORE40_OUTER_REVIEW',OUTER,1),(e['launcher'],sha(bound),1),(e['allocation'],sha(alloc),1)])
 lv=json.loads(launch);lo=json.loads(oldlaunch)
 lo['reviewInputs']=rv;lo['rootSourceReviewSHA256']=INNER;lo['launcherSHA256']=sha(bound);lo['allocationSHA256']=sha(alloc)
 assert lv==lo
 assert lv['nativeAllocation'] is False and lv['candidateAuthorized'] is False and lv['automaticRetry'] is False
 assert lv['rootAuthorizationReference']=='UNBOUND_SEPARATE_ROOT_NATIVE_GRANT'
 assert lv['status']=='SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION'
 assert not os.path.lexists(lv['gcpExecutionDirectory']),lv['gcpExecutionDirectory']
 assert not os.path.lexists(lv['allocationGCPPath']),lv['allocationGCPPath']
 if cohort=='candidate':
  assert lv['baselineOutcomeDispositionSHA256']=='UNBOUND_ACTUAL_BASELINE_ROOT_DISPOSITION'
  assert not os.path.lexists(N/'inputs'/'qualified-baseline-disposition.json')
 else:assert lv['baselineOutcomeDispositionSHA256']=='NOT_REQUIRED_FOR_FIRST_BASELINE'
 for name,b,parent in [('gcp_launcher.review-bound.py',bound,source),('root-allocation.review-bound.template.json',alloc,oldalloc),('launch-spec.review-bound.template.json',launch,oldlaunch)]:
  p=D/name;outputs[p]=b
  parentName={'gcp_launcher.review-bound.py':'gcp_launcher.template.py','root-allocation.review-bound.template.json':'root-allocation.template.json','launch-spec.review-bound.template.json':'launch-spec.template.json'}[name]
  outputs[D/(name+'.diff')]=''.join(difflib.unified_diff(parent.decode().splitlines(True),b.decode().splitlines(True),fromfile=str(D/parentName),tofile=str(p))).encode()
 sp['childPath']=str(D/'gcp_launcher.review-bound.py');ap['childPath']=str(D/'root-allocation.review-bound.template.json');lp['childPath']=str(D/'launch-spec.review-bound.template.json')
 profiles[cohort]={'launcher':sp,'allocation':ap,'launch':lp,
  'unchanged18Functions':{k:sha(v) for k,v in beforefunc.items()},'complete26ReviewInputs':rb,
  'nativeAuthorization':False,'actualAllocationAbsent':True,'gcpAttemptAbsent':True,
  'controllerUnchanged':e['controller'],'nativeSpecUnchanged':e['spec'],
  'onlyChangedJSONLeafPaths':['allocation.rootSourceReviewSHA256','launch.reviewInputs.controller.sha256','launch.reviewInputs.whole-new-outer-review.sha256','launch.rootSourceReviewSHA256','launch.launcherSHA256','launch.allocationSHA256'],
  'reviewPathsUnchanged':True,'candidateActualDispositionPresent':False if cohort=='candidate' else None}
for p,row in protected.items():assert info(p)==row,('protected_changed',p)
proof={'schema':'pinkha.core40-r2-exact-root-review-binding/1','status':'SOURCE_REVIEW_BOUND_NATIVE_UNALLOCATED',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parentCommit':'10eca8261030d7a627131dc200c09bcfd8bedcba',
 'agentId':grant['assigneeAgent'],'runId':grant['assigneeRun'],'conversationId':grant['conversation'],
 'sourceBindingGrant':info(grantPath),'rootInnerReview':info(NEW_PATH),'rootOuterReview':info(O/'root-whole-outer-source-review-r1.json'),
 'originalBindingMechanism':info(ORIGINAL),'originalNinePureAuthoringFunctionsExact':True,
 'scope':'Exactly the two current Root review hash literals and dependent launcher/allocation hashes; existing review paths already correct.',
 'profiles':profiles,'protectedBeforeAfterExact':list(protected.values()),
 'frozenRuntimeFiles':51,'frozenRuntimeBytes':1195006,'nativeInputs':{'count':15,'bytes':722766,'unchanged':True},
 'originalSourceInputs':'72 source files; four unchanged ten-method fixtures (40 total); three pins and1028 dependency-map rows remain unchanged.',
 'nativeInvocations':0,'MacActions':0,'sourceOnlyDiskBytes':67108864,'sourceOnlyMemoryBytes':268435456,
 'currentHeadingHoldMiB':{'disk':2624,'memory':2304},'runtimeOutcomesClaimed':False,
 'immutableTemplatesPreserved':True,'actualNativeGrant':'UNBOUND_SEPARATE_ROOT_NATIVE_GRANT',
 'candidateActualBaselineDisposition':'UNBOUND_ACTUAL_BASELINE_ROOT_DISPOSITION','physicalDeletion':False}
outputs[O/'root-review-binding-r1.json']=encoded(proof)
outputs[O/'ROOT_REVIEW_BINDING.md']=("""# Core40 R2 exact Root source review binding

The completed Root controller review 527f953e and outer review 80d2a5e2 are bound in separate baseline and candidate review-bound outputs. Existing review paths already name the current source files. Only two review hash literals and dependent launcher/allocation hashes change.

The original binding mechanism e524efe9 is retained. Its nine pure authoring helper functions are byte-exact. Complete forward/reverse proofs and all eighteen unchanged launcher function bodies per profile are recorded in root-review-binding-r1.json. All 26 review inputs per profile were read in full and rehashed.

All original templates remain unchanged. New allocation and launch files are still templates: authorized, nativeAllocation and candidateAuthorized remain false, and Root Native authority remains UNBOUND. Actual allocation and GCP attempt paths remain absent. Candidate still requires a separately accepted actual qualified baseline disposition and its own distinct grant.

All 51 frozen source/control files (1,195,006 bytes), including the exact fifteen original input files (722,766 bytes), were rechecked unchanged. Native controllers, specs, supervisor, bootstrap, closure reader, cancellation helper, source and dependency maps retain their original bodies. The four original ten-method fixtures still specify 40 tests.

This is GCP source work under64 MiB disk/256 MiB memory. No Mac action, staging, Swift/Xcode command or Native invocation took place. The still-held Heading2624 MiB/2304 MiB reservation is unchanged. Only Root may separately dispose of that ended allocation after complete original custody and authorize a new real baseline.
""").encode()
outputs[O/'create-root-review-binding-r1.py']=Path(__file__).read_bytes()
outputs[O/'root-review-binding-ownership-intake-r1.json']=encoded(json.loads("{\"at\":\"2026-12-07T23:26:37.889378+00:00\",\"conversation\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent\":\"agent-e5f3e53795564c35a8d9e0db3f7368b4\",\"run\":\"chat-3c33b21eeb3f4aae90058dc1f3074308\",\"asana\":{\"task\":\"1221258390677659\",\"modified_at\":\"2026-12-07T23:09:46.737Z\"},\"git\":{\"ref\":\"refs/heads/codex/chatgpt-wave15-next-anytypecore-cohort40-20261207\",\"node_id\":\"REF_kwDOTOG_cdoAQnJlZnMvaGVhZHMvY29kZXgvY2hhdGdwdC13YXZlMTUtbmV4dC1hbnl0eXBlY29yZS1jb2hvcnQ0MC0yMDI2MTIwNw\",\"url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/git/refs/heads/codex/chatgpt-wave15-next-anytypecore-cohort40-20261207\",\"object\":{\"sha\":\"10eca8261030d7a627131dc200c09bcfd8bedcba\",\"type\":\"commit\",\"url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/git/commits/10eca8261030d7a627131dc200c09bcfd8bedcba\"}},\"server\":{\"at\":\"2026-12-07T23:26:37.889378+00:00\",\"rgUnavailableFallback\":\"bounded pathlib discovery\",\"candidateBindingPaths\":[\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-review-binding-r1.json\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/create-root-review-binding-r1.py\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-review-binding-readback-publication-r1.json\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-review-binding-publication-input-r1.json\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-review-binding-authoring-diagnostics-r1.json\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-exact-review-binding-acceptance-r1.json\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-review-binding-original-authoring-r1.py\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/root-review-binding-public-full-readback-r1.json\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-controller-r2-module-lock/root-reviewed-source-binding-allocation-r1.json\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/source-r1/docs/public-ref-binding-r2.json\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/candidate/root-allocation.review-bound.template.json\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/candidate/gcp_launcher.review-bound.py\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/candidate/launch-spec.review-bound.template.json\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/root-allocation.review-bound.template.json\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/gcp_launcher.review-bound.py\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/launch-spec.review-bound.template.json\",\"/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/baseline/actual-root-binding-inverse-r1.json\"],\"currentOwnHB\":[{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-3c33b21eeb3f4aae90058dc1f3074308\",\"state\":\"working\",\"stage\":\"READONLY independent Heading R2 actualfailure custody-source peer; original0f084 producer/5ee3+e6ec readers read. Research newdiagnostic freeze pending; noMac/Native.\",\"evidence\":\"SourceCore40 fullydelivered1b9a2b/10eca peerCLEAR; Headingjob3d05 failednative budgetceiling, actualwhichsize/cases unknown untilraw. Verified journalwrittenbeforeassert; preserve separate fullcustody, no32MiBearlyphase reuse.\",\"at\":1796684973,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-e5f3e53795564c35a8d9e0db3f7368b4\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO\",\"first_at\":1796683698},{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-3c33b21eeb3f4aae90058dc1f3074308\",\"state\":\"working\",\"stage\":\"READONLY independent Heading R2 actualfailure custody-source peer; original0f084 producer/5ee3+e6ec readers read. Research newdiagnostic freeze pending; noMac/Native.\",\"evidence\":\"SourceCore40 fullydelivered1b9a2b/10eca peerCLEAR; Headingjob3d05 failednative budgetceiling, actualwhichsize/cases unknown untilraw. Verified journalwrittenbeforeassert; preserve separate fullcustody, no32MiBearlyphase reuse.\",\"at\":1796684973,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-e5f3e53795564c35a8d9e0db3f7368b4\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO\",\"first_at\":1796683698}],\"matchingProcesses\":[],\"n2Top\":[\"DELIVERY.json\",\"PLAN.json\",\"README.md\",\"author-source-r1.py\",\"author-source-r2.py\",\"authority\",\"baseline\",\"candidate\",\"complete-r1-custody-public-full-readback-r1.json\",\"fifteen-original-inputs-full-public-readback-r1.json\",\"initial-ownership-intake-r1.json\",\"inputs\",\"preparation-diagnostics-r1.json\",\"public-full-source-readback-r1.json\",\"publication-input-r1.json\",\"root-controller-source-review-r1.json\",\"root-reviewed-source-binding-allocation-r1.json\",\"source-owner.json\",\"whole-source-inverse-and-control-freeze-r1.json\"],\"o3Top\":[\"PLAN.json\",\"baseline\",\"candidate\",\"root-whole-outer-source-review-r1.json\",\"source-owner.json\"],\"baselineN2Files\":[\"native-spec.json\",\"root-allocation.template.json\",\"run_original_anytypecore_cohort.py\",\"run_original_anytypecore_cohort.py.diff\"],\"baselineO3Files\":[\"cancel_native.py\",\"cancel_native.py.diff\",\"control_bootstrap.py\",\"control_bootstrap.py.diff\",\"existing-ubuntu-mac1-route-r3.json\",\"gcp_launcher.template.py\",\"gcp_launcher.template.py.diff\",\"launch-spec.template.json\",\"native-spec.json\",\"read_native_closure.py\",\"read_native_closure.py.diff\",\"remote_supervisor.py\",\"remote_supervisor.py.diff\",\"root-allocation.template.json\"]},\"heartbeat\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-3c33b21eeb3f4aae90058dc1f3074308\",\"state\":\"working\",\"stage\":\"Heading diagnostic source peer CLEAR b4b52/5653; implementing Root-authorized Core40 exact source-review binding, source64/256, Native0.\",\"evidence\":\"Own 14 complete inputs439352B, 314/269 inverses, 3+4 helpers and critical3 Git full bodies exact. Root binding grant6d8ece9c, review527f953e/80d2a5e2; freshGit10eca, ownAsana/HB, GCP writers absent. No Mac or Native.\",\"at\":1796686028,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-e5f3e53795564c35a8d9e0db3f7368b4\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO\",\"first_at\":1796683698},\"sourceOnly\":true,\"native\":0,\"macAction\":0,\"readOnlyDiagnostics\":[\"rg unavailable; bounded pathlib discovery used.\",\"One read-only Sentinel connector -32603 Internal error; exact source read retried successfully. No mutation or runtime dispatch in either read.\"]}"))

for p in outputs:assert not os.path.lexists(p),('already_exists',str(p))
indexp=O/'root-review-binding-publication-input-r1.json';assert not os.path.lexists(indexp),str(indexp)
rows=[{'publicPath':PREFIX+str(p.relative_to(A)),**info(p,b)} for p,b in outputs.items()]
for p in [Path(NEW_PATH),O/'root-whole-outer-source-review-r1.json',grantPath]:
 rows.append({'publicPath':PREFIX+str(p.relative_to(A)),**info(p)})
index={'schema':'pinkha.core40-r2-review-binding-publication-input/1','parentCommit':proof['parentCommit'],
 'rows':rows,'fileCount':len(rows),'totalBytes':sum(x['bytes'] for x in rows),'nativeAuthority':False}
ib=encoded(index)
assert index['totalBytes']<4*1024**2
for p,b in outputs.items():
 with open(p,'xb') as f:f.write(b)
 assert read(p)==b
with open(indexp,'xb') as f:f.write(ib)
assert read(indexp)==ib
for p,row in protected.items():assert info(p)==row,('final_protected_changed',p)
print(json.dumps({'status':proof['status'],'proof':info(O/'root-review-binding-r1.json'),'publicationIndex':info(indexp),
 'files':len(rows),'bytes':index['totalBytes'],'all51FrozenControlsUnchanged':True,
 'profiles':{c:{'launcher':info(O/c/'gcp_launcher.review-bound.py'),'allocation':info(O/c/'root-allocation.review-bound.template.json'),
 'launch':info(O/c/'launch-spec.review-bound.template.json'),'unchangedFunctions':18,'reviewInputs':26,'authorized':False} for c in EXPECTED}},sort_keys=True))
