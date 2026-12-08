import ast,base64,datetime,difflib,hashlib,json,pathlib,re,sys
P=pathlib.Path
B=P('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'engine-revision-bookmark-identity-preclaim-r1'
N=E/'native-retained-controls-r1'
T=B/'task-stream-completion-preclaim/native-controller-r9-current-engine-work5'
O=B/'task-stream-completion-preclaim/native-outer-r8-current-engine-work5'
data=json.loads(sys.argv[1])
def sha(b):return hashlib.sha256(b).hexdigest()
def git(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def meta(p):
 b=p.read_bytes();return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlobSHA':git(b)}
def put(p,b):
 if isinstance(b,str):b=b.encode()
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 p.chmod(0o644);assert p.read_bytes()==b
 return meta(p)
def js(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,indent=2)+'\n'
def funcs(s):
 ls=s.splitlines(keepends=True)
 return {n.name:''.join(ls[n.lineno-1:n.end_lineno]) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
def change(s,a,b,count=None):
 got=s.count(a);assert got>0,(a[:100],got)
 if count is not None:assert got==count,(a[:100],got,count)
 return s.replace(a,b)
def swapfn(s,name,value):
 before=funcs(s)[name];assert s.count(before)==1
 return s.replace(before,value.rstrip('\n')+'\n',1)
def inverse(p,before,after,origin):
 assert before!=after
 result={'origin':origin,'target':meta(p),'beforeSHA256':sha(before.encode()),'afterSHA256':sha(after.encode()),
  'operations':[{'index':0,'offset':0,'before':before,'after':after}]}
 assert before.replace(result['operations'][0]['before'],result['operations'][0]['after'],1)==after
 assert after.replace(result['operations'][0]['after'],result['operations'][0]['before'],1)==before
 return result
assert not N.exists()
role=B/'current-native-role-dispositions-20261208-0724-r1/root-current-source-role-floor-after-core40-r6-refusal-r1.json'
assert sha(role.read_bytes())=='6a4dcd8f4afb96d1f01507d451c830d018a17636bf798989e08ca153c0b0fa8c'
original=(T/'run_original_task_stream_baseline.py').read_text()
assert sha(original.encode())=='1b2688080219285e079aabfaa656fe4378cedec7a19e885e1b1d22923bbc5bba'
historical=E/'native-component-source-r1/original-aa2bc66d'
assert len(list(historical.iterdir()))==13
proof=E/'native-component-source-r1/complete-original-five-input-component-freeze-r1.json'
assert sha(proof.read_bytes())=='a1c720388743374f43437be80ebe44d7b59c9bbbb18aaff62d18cd37ad5d44c4'
peer=B/'pdf-revision-bookmark-identity-source-peer-r1/independent-original-source-and-fixture-review-r1.json'
assert sha(peer.read_bytes())=='61298f130b78eb3425da855caf964e9bc8f479fc661374bd3ff2d556776db40b'
outer_original={name:(O/name).read_text() for name in ['remote_supervisor.py','control_bootstrap.py','gcp_launcher.template.py','cancel_native.py','read_native_closure.py','launch-spec.template.json','root-allocation.template.json']}
protected=[meta(T/'run_original_task_stream_baseline.py'),meta(role),meta(proof),meta(peer)]
protected += [meta(O/name) for name in outer_original]
protected += [meta(p) for p in historical.iterdir() if p.is_file()]
protected += [meta(p) for p in (E/'native-component-source-r1').rglob('*') if p.is_file() and p.parent!=historical]
N.mkdir(mode=0o700)
chains=[];profiles=[];all_outputs=[]
MIB=1024**2
newf=data['functions']
component_paths=['Sources/PinkhaKit/Authoring/RevisionBookmarks/PinkhaRevisionBookmarks.swift','Sources/PinkhaKit/Authoring/Research/PinkhaResearchMetadataStore.swift','Tests/PinkhaKitTests/Authoring/PinkhaRevisionBookmarksTests.swift','Package.swift']
canon=[p for p in (T/'inputs').rglob('*') if p.is_file() and (p.name=='canonical-phase-accounting-r2.py' or 'canonical-phase-proof-inputs' in p.parts)]
assert len(canon)==4
for cohort,source,runner_name in [('baseline','83eac610282470663ef9ae493070ee4576f07d49','run-baseline.py'),('candidate','fb46c3e00019fd2f12e93a264f46d4a9c0b4bcb4','run-final.py')]:
 d=N/cohort;od=d/'outer';d.mkdir();od.mkdir()
 work='/Users/m1/builds/pinkha-next-revision-bookmark-identity-'+cohort+'-r1-255b921a'
 control_root='/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a'
 control=control_root+'/'+cohort+'-r1'
 attempt='bookmark-'+cohort+'-r1-20261208'
 oldwork='/Users/m1/builds/pinkha-next-task-stream-completion-r5-255b921a'
 oldroot='/Users/m1/builds/pinkha-next-task-stream-controls-255b921a'
 repl=[
 (oldwork,work),(oldroot,control_root),('native-r5',cohort+'-r1'),
 ('baseline-r5-20261208-0700',attempt),('pinkha-next-task-stream-255b921a','pinkha-next-revision-bookmark-255b921a'),
 ('task-stream','revision-bookmark'),('TASK_STREAM_PARENT_SIGNAL_MASK','REVISION_BOOKMARK_PARENT_SIGNAL_MASK'),
 ('run_original_task_stream_baseline.py','run_original_revision_bookmarks.py'),
 ('808c5075ab260a57844ba2c5127c7e1299ec9ffe',source),
 ('original-native13','original-native15'),('original-baseline13','original-'+cohort+'15'),
 ('BASELINE13','BOOKMARK15'),('complete13','complete15'),('AS13','AS15')]
 def literals(s):
  for a,b in repl:s=s.replace(a,b)
  return s
 s=original
 for k,v in newf.items():
  if k in funcs(s):s=swapfn(s,k,v)
  else:s=s.replace('def validate_controls(args):',v+'\ndef validate_controls(args):',1)
 for name in ['swiftpm_arguments','dependency_snapshot','protected_resolve_failure_snapshot','protected_failure_snapshot','original_swiftpm_command']:
  s=swapfn(s,name,'')
 s=literals(s)
 s=s.replace('pinkha.revision-bookmark-baseline-native-spec/1','pinkha.revision-bookmark-component-native-spec/1')
 s=change(s,'OWN_DISK, OWN_MEMORY = 2*GIB, 1536*MIB','OWN_DISK, OWN_MEMORY = 2560*MIB, 2048*MIB',1)
 s=change(s,'"""One allocated original AsyncTools package cohort. No copied implementation.\n\nThe original15-file package, unchanged manifest and genuine resolved lock are\nmaterialized byte-exactly. Baseline and candidate run the same13 new methods.\nSource-only until an exact separate Root allocation is supplied.\n"""','"""Original aa2bc66d Bookmark five-input component with retained TaskStream lifecycle.\n\nThe original Package.swift, original production/protocol and genuine 15-method\nXCTest fixture are unchanged. The original swift test command remains jobs2,\nfilter PinkhaRevisionBookmarksTests, and native deadline180. Separate Root grant required.\n"""',1)
 v=funcs(s)['validate_controls']
 v=change(v,'spec["cohort"]=="baseline" and spec["methods"]==13','spec["cohort"]=='+repr(cohort)+' and spec["methods"]==15',1)
 v=change(v,'"cohort":"baseline","methods":13','"cohort":'+repr(cohort)+',"methods":15',1)
 v=change(v,'allocation["candidateAuthorized"] is False','allocation["candidateAuthorized"] is '+str(cohort=='candidate'),1)
 v=change(v,'package=WORK/"source"/"Modules"/"AsyncTools"','package=WORK/"component"',1)
 v=change(v,'cohort="baseline",','cohort='+repr(cohort)+',',1)
 v=change(v,'sourceInputCount=15,sourceInputBytes=54669,fixtureMethods=13,','sourceInputCount=5,sourceInputBytes=sum(x["bytes"] for x in inputs.values()),fixtureMethods=15,',1)
 v=change(v,'futureCandidateAuthorized=False','futureCandidateAuthorized=False',1)
 s=swapfn(s,'validate_controls',v)
 # Exact historical data is protected as immutable input, not reclassified or read from old Mac workspaces.
 s=s.replace('priorFailureBefore','originalRouteBefore').replace('priorFailureAfter','originalRouteAfter').replace('priorFailureStable','originalRouteStable').replace('priorFailurePostflightError','originalRoutePostflightError').replace('protected_failure_snapshot()','protected_original_route_snapshot()').replace('Protected original failure changed','Protected original route evidence changed')
 s=s.replace('.task-stream-owner.json','.revision-bookmark-owner.json')
 # Full actual component tree, including its original scratch and module caches, is archived once.
 oldmap='payloads={"original-package":package,"original-scratch":WORK/"cache/scratch",\n              "original-repository-cache":WORK/"cache/repositories",\n              "original-config":WORK/"cache/configuration","original-security":WORK/"cache/security",\n              "original-clang-modules":WORK/"cache/clang-modules","original-swift-modules":WORK/"cache/swift-modules",\n              "original-temp":WORK/"cache/tmp"}'
 s=change(s,oldmap,'payloads={"original-component":package}',1)
 s=s.replace('ACTUAL_BOOKMARK15_PASS_ALL_CUSTODY_CLOSED','ACTUAL_BOOKMARK15_PASS_ALL_CUSTODY_CLOSED')
 # Dependency-free original manifest remains exact even for an actual nonzero baseline.
 close=funcs(s)['close_phase']
 close=change(close,'r["sourceStable"]=r["sourceAfter"]==r.get("sourceBefore")','r["sourceStable"]=r["sourceAfter"]==r.get("sourceBefore")\n                r["dependenciesStable"]=r["sourceStable"]\n                r["sourceAndDependencyProofComplete"]=r["sourceStable"]',1)
 s=swapfn(s,'close_phase',close)
 ast.parse(s);assert 'TaskStreamCompletionTests' not in s and 'AsyncTools' not in s
 cp=d/'run_original_revision_bookmarks.py';all_outputs.append(put(cp,s));controller_sha=sha(s.encode())
 chains.append(inverse(cp,original,s,meta(T/'run_original_task_stream_baseline.py')))
 # Original 4 Swift/package inputs plus the retained original command runner form the same five-input component.
 rows=[]
 for name in component_paths:
  raw=(E/'native-component-source-r1'/cohort/name).read_bytes()
  item={'relative':name,'sha':git(raw),'sha256':sha(raw),'bytes':len(raw),'mode':'100644'}
  rows.append(item);all_outputs.append(put(d/'inputs/original-blobs'/item['sha'],raw))
 item={'relative':runner_name,'sha':git(s.encode()),'sha256':controller_sha,'bytes':len(s.encode()),'mode':'100644'}
 rows.append(item);all_outputs.append(put(d/'inputs/original-blobs'/item['sha'],s))
 component={'schema':'pinkha.original-revision-bookmark-five-input-component/1','source':source,'cohort':cohort,
   'originalRouteCommit':'aa2bc66d85e79b7467a5328740879a7f48dd1138','files':rows,
   'originalManifestUnchanged':True,'originalProductionProtocolUnchanged':True,'methods':15,'originalMethods':12,'newMethods':3,
   'nativeCommand':['/usr/bin/xcrun','swift','test','--package-path',work+'/component','--scratch-path',work+'/component/.build','--jobs','2','--filter','PinkhaRevisionBookmarksTests'],
   'nativeDeadlineSeconds':180,'retainedRunnerIsExecutionInstrumentationOnly':True}
 cm=put(d/'inputs/original-component.json',js(component));all_outputs.append(cm)
 for p in canon:all_outputs.append(put(d/'inputs'/p.relative_to(T/'inputs'),p.read_bytes()))
 for p in sorted(historical.iterdir()):all_outputs.append(put(d/'inputs/original-route'/p.name,p.read_bytes()))
 inputs=[{'path':str(p.relative_to(d/'inputs')),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes()),'mode':'100644'} for p in sorted((d/'inputs').rglob('*')) if p.is_file()]
 assert len(inputs)==23
 roles=json.loads(role.read_bytes())['roles']
 peers=[{'agent_id':r['agent'],'conversation_id':'conv-255b921ab603498188a57fe1ea49dfdb','label':r['role'],'diskBytes':r['diskMiB']*MIB,'memoryBytes':r['memoryMiB']*MIB} for r in roles if r['role']!='engine']
 spec={'schema':'pinkha.revision-bookmark-component-native-spec/1','status':'SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT','source':source,'cohort':cohort,'methods':15,'attempt':attempt,
  'controllerSHA256':controller_sha,'work':work,'control':control,'host':'109bcd84-6a7a-475f-9c53-0cf427912d04','nativeDiskBytes':2560*MIB,'nativeMemoryBytes':2048*MIB,
  'sourceDiskBytes':64*MIB,'sourceMemoryBytes':256*MIB,'inputs':inputs,'peers':peers,'componentManifestSHA256':cm['sha256'],'componentRunner':runner_name,
  'sourceBytes':sum(r['bytes'] for r in rows),'wholeComponentFiles':5,'originalRouteCommit':'aa2bc66d85e79b7467a5328740879a7f48dd1138',
  'timeoutsSeconds':{'native':180,'work':900,'cleanup':120},'sourceOnlyNativeAuthorized':False,'baselineDisposition':None,
  'originalXCTestFixtureSHA256':'e0534d54b4df839cbbdaa00e79d7b2c1f3e1387cc58f9c5dcca07a8f960f4f2f','currentRoleAuthority':meta(role),
  'originalHistoricalXcode':'27.2 / 27B52, Mac2; retained history only','currentExactToolchainGate':'Original Mac1 Xcode27.0 / 27A266a, original policy_and_toolchain() unchanged',
  'originalNativeInvocationUnchangedExceptNewRootAndFull15Filter':True,'native':'NOT_RUN','wholeAppAcceptance':False}
 ns=put(d/'native-spec.json',js(spec));all_outputs.append(ns);all_outputs.append(put(od/'native-spec.json',js(spec)))
 raw_super=outer_original['remote_supervisor.py'];sup=literals(raw_super)
 sup=change(sup,'1b2688080219285e079aabfaa656fe4378cedec7a19e885e1b1d22923bbc5bba',controller_sha)
 sup=change(sup,'==13','==15');sup=change(sup,'1536*MIB','2048*MIB');sup=change(sup,'2*1024**3','2560*MIB')
 sup=change(sup,'v["sourceInputCount"]==15 and v["sourceInputBytes"]==54669','v["sourceInputCount"]==5 and v["sourceInputBytes"]=='+str(spec['sourceBytes']),1)
 sup=sup.replace('priorFailureStable','originalRouteStable')
 if cohort=='candidate':
  sup=sup.replace('v["cohort"]=="baseline"','v["cohort"]=="candidate"').replace('allocation["cohort"]=="baseline"','allocation["cohort"]=="candidate"').replace('allocation["candidateAuthorized"] is False','allocation["candidateAuthorized"] is True')
 # Apply the exact accepted original two-operation binary-buffer lifetime correction.
 sup=change(sup,'raw=regular(PHASE/"receipt.json",16*MIB);v=json.loads(raw)','raw=regular(PHASE/"receipt.json",16*MIB)\n    receipt_input={"path":str(PHASE/"receipt.json"),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}\n    # json.loads(bytes) decodes the same text while its caller still owns raw.\n    # Retire that full binary copy before allocating the complete JSON object.\n    text=raw.decode(json.detect_encoding(raw),"surrogatepass")\n    del raw\n    v=json.loads(text)\n    del text',1)
 sup=change(sup,'r["innerReceipt"]={"path":str(PHASE/"receipt.json"),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}','r["innerReceipt"]=receipt_input',1)
 ast.parse(sup);sp=od/'remote_supervisor.py';sm=put(sp,sup);all_outputs.append(sm);chains.append(inverse(sp,raw_super,sup,meta(O/'remote_supervisor.py')))
 # Original retained SSH helpers, same-PID bootstrap, cancellation and closure.
 transformed={}
 for name in ['control_bootstrap.py','cancel_native.py','read_native_closure.py']:
  raw=outer_original[name];out=literals(raw)
  out=out.replace('1b2688080219285e079aabfaa656fe4378cedec7a19e885e1b1d22923bbc5bba',controller_sha)
  out=out.replace('==13','==15').replace('"methods":13','"methods":15').replace('1536*MIB','2048*MIB').replace('2*1024**3','2560*MIB')
  out=out.replace('priorFailureStable','originalRouteStable')
  if cohort=='candidate':
   out=out.replace('"cohort":"baseline"','"cohort":"candidate"').replace('inner["cohort"]=="baseline"','inner["cohort"]=="candidate"').replace('allocation["candidateAuthorized"] is False','allocation["candidateAuthorized"] is True')
  if name=='control_bootstrap.py':out=change(out,'len(expected)==36','len(expected)==27',1)
  ast.parse(out);p=od/name;m=put(p,out);all_outputs.append(m);chains.append(inverse(p,raw,out,meta(O/name)));transformed[name]=m
 reviews={
  'controller':{'path':str(N/'root-controller-source-review-r1.json'),'sha256':'UNBOUND_ROOT_CONTROLLER_SOURCE_REVIEW_SHA256'},
  'outer':{'path':str(N/'root-whole-outer-source-review-r1.json'),'sha256':'UNBOUND_ROOT_OUTER_SOURCE_REVIEW_SHA256'},
  'original-bookmark-product':{'path':str(peer),'sha256':sha(peer.read_bytes())},
  'original-route':{'path':str(proof),'sha256':sha(proof.read_bytes())},
  'current-held-peer-envelopes':{'path':str(role),'sha256':sha(role.read_bytes())}}
 launcher=literals(outer_original['gcp_launcher.template.py'])
 launcher=launcher.replace('BASE/"revision-bookmark-completion-preclaim/native-outer-r8-current-engine-work5"','BASE/'+repr(str(od.relative_to(B))))
 launcher=launcher.replace('BASE/"revision-bookmark-completion-preclaim/native-controller-r9-current-engine-work5"','BASE/'+repr(str(d.relative_to(B))))
 launcher=launcher.replace('1b2688080219285e079aabfaa656fe4378cedec7a19e885e1b1d22923bbc5bba',controller_sha)
 for old,new in [('4f69eecc27fbd153c51d68c742d02deb26006acb30953a77082c3c0d369e4965',ns['sha256']),('35d938923094d3f222321413f29fb1e96d05349aa14a09ff123fbb845be8d1ff',sm['sha256']),('9df7e3f0dd37331c6f1a4cd6ec478ad628e17946f609889882a7f0fb2b2193de',transformed['control_bootstrap.py']['sha256']),('f705c04a92d4cd82dbab4049293688a3837c7cf6ff59b3c021b8ce104bc7dc22',transformed['cancel_native.py']['sha256']),('06663bcd0c81e0422db927f9ab727da76e79a68f57cae1779abc52bf8ea8971a',transformed['read_native_closure.py']['sha256'])]:launcher=change(launcher,old,new)
 launcher=launcher.replace('1536*MIB','2048*MIB').replace('2*1024**3','2560*MIB').replace('"methods":13','"methods":15')
 launcher=change(launcher,'assert len(fixed_inputs)==35','assert len(fixed_inputs)==26',1)
 launcher=change(launcher,'len(payload_files)==36','len(payload_files)==27',1)
 line=next(x for x in launcher.splitlines() if x.startswith('expected_reviews='))
 launcher=change(launcher,line,'expected_reviews='+json.dumps(reviews,sort_keys=True,separators=(',',':')),1)
 if cohort=='candidate':
  launcher=launcher.replace('ROOT_ALLOCATED_ONE_ORIGINAL_BASELINE','ROOT_ALLOCATED_ONE_ORIGINAL_CANDIDATE')
  launcher=launcher.replace('"cohort":"baseline"','"cohort":"candidate"').replace('spec["candidateAuthorized"] is False','spec["candidateAuthorized"] is True').replace('allocation["candidateAuthorized"] is False','allocation["candidateAuthorized"] is True')
 ast.parse(launcher);lp=od/'gcp_launcher.template.py';lm=put(lp,launcher);all_outputs.append(lm);chains.append(inverse(lp,outer_original['gcp_launcher.template.py'],launcher,meta(O/'gcp_launcher.template.py')))
 route=O/'existing-ubuntu-mac1-route-r3.json';all_outputs.append(put(od/route.name,route.read_bytes()))
 alloc=json.loads(outer_original['root-allocation.template.json'])
 for k,v in {'schema':'pinkha.revision-bookmark-root-native-allocation/1','attempt':attempt,'source':source,'cohort':cohort,'methods':15,'controllerSHA256':controller_sha,'specSHA256':ns['sha256'],'supervisorSHA256':sm['sha256'],'nativeDiskBytes':2560*MIB,'nativeMemoryBytes':2048*MIB,'candidateAuthorized':cohort=='candidate','authorized':False}.items():alloc[k]=v
 alloc['baselineDisposition']=None
 am=put(od/'root-allocation.template.json',js(alloc));all_outputs.append(am)
 chains.append(inverse(od/'root-allocation.template.json',outer_original['root-allocation.template.json'],js(alloc),meta(O/'root-allocation.template.json')))
 launch=json.loads(outer_original['launch-spec.template.json'])
 for k,v in {'schema':'pinkha.revision-bookmark-native-launch-spec/1','attempt':attempt,'source':source,'control':control,'workspace':work,'controllerSHA256':controller_sha,'nativeSpecSHA256':ns['sha256'],'supervisorSHA256':sm['sha256'],'bootstrapSHA256':transformed['control_bootstrap.py']['sha256'],'cancelReaderSHA256':transformed['cancel_native.py']['sha256'],'closureReaderSHA256':transformed['read_native_closure.py']['sha256'],'launcherSHA256':lm['sha256'],'nativeDiskBytes':2560*MIB,'nativeMemoryBytes':2048*MIB,'candidateAuthorized':cohort=='candidate','allocationGCPPath':str(od/'root-allocation.json'),'reviewInputs':reviews}.items():launch[k]=v
 lm2=put(od/'launch-spec.template.json',js(launch));all_outputs.append(lm2)
 chains.append(inverse(od/'launch-spec.template.json',outer_original['launch-spec.template.json'],js(launch),meta(O/'launch-spec.template.json')))
 oldf,newfuncs=funcs(original),funcs(s)
 unchanged={k:sha(v.encode()) for k,v in oldf.items() if newfuncs.get(k)==v}
 assert all(k in unchanged for k in ['command','stop_owned','reap_owned','current_child_closure','capacity','load_accounting','policy_inputs','policy_and_toolchain','observe_budget','allocated_owned_bytes'])
 profiles.append({'cohort':cohort,'source':source,'sourceRoot':str(d),'outerRoot':str(od),'work':work,'control':control,'attempt':attempt,
  'controller':meta(cp),'spec':ns,'component':cm,'supervisor':sm,'launcher':lm,'allocationTemplate':am,'launchTemplate':lm2,
  'sourceFiles':rows,'unchangedOriginalControllerFunctions':unchanged,'newOrChangedFunctions':{k:sha(v.encode()) for k,v in newfuncs.items() if oldf.get(k)!=v},
  'methods':15,'allOriginalNativeMethodsNotRun':True,'actualRootAllocationAbsent':not(od/'root-allocation.json').exists(),'actualLaunchSpecAbsent':not(od/'launch-spec.json').exists()})
assert all(meta(P(x['path']))==x for x in protected)
report={'schema':'pinkha.original-bookmark15-retained-component-source-freeze/1','createdAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'agent':'agent-e5f3e53795564c35a8d9e0db3f7368b4','run':'chat-3c33b21eeb3f4aae90058dc1f3074308','conversation':'conv-255b921ab603498188a57fe1ea49dfdb',
 'currentSourceMiB':[64,256],'nativeAllocated':False,'proposedSeparatePhaseNativeMiB':[2560,2048],
 'originalRoute':meta(proof),'originalProductPeer':meta(peer),'currentRole':meta(role),'profiles':profiles,
 'wholeFileForwardReverseChains':chains,'allProtectedOriginalBodies':protected,'outputs':all_outputs,
 'originalNativeCommand':{'route':'aa2bc66d','tool':'/usr/bin/xcrun swift test','jobs':2,'nativeSeconds':180,'filter':'PinkhaRevisionBookmarksTests','methods':15},
 'sourceOnly':True,'actualMacActions':0,'actualSwiftRuns':0,'checks':'GCP Python syntax and complete source/inverse/hash checks only. No executable control was invoked.',
 'boundaries':['No historical detached stage executed','No old workspace overwrite','No external SDK, Journal or revision-provider implementation','No gate or original assertion weakened','Native grant and exact current Root reviews remain unbound']}
rp=N/'complete-original-retained-bookmark15-source-freeze-r1.json';m=put(rp,js(report))
print(json.dumps({'freeze':m,'profiles':[{k:p[k] for k in ['cohort','controller','spec','supervisor','launcher','work','control','attempt']} for p in profiles],
 'wholeChains':len(chains),'protected':len(protected),'outputs':len(all_outputs),'sourceOnly':True,'nativeAllocated':False}))
