from pathlib import Path
import ast,json,hashlib,datetime,os,stat,re,copy,difflib
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');A=B/'anytypecore-four-fixture-cohort-preclaim'
R=B/'core40-baseline-r3-failure-repair-r1'
N=A/'native-controller-r3-current-pdf-identity';O=A/'native-outer-r4-current-pdf-identity';D=O/'baseline'
N4=A/'native-controller-r4-pcm-tmp-baseline';O5=A/'native-outer-r5-pcm-tmp-baseline';D5=O5/'baseline'
AGENT='agent-e5f3e53795564c35a8d9e0db3f7368b4';RUN='chat-3c33b21eeb3f4aae90058dc1f3074308'
MARK='UNBOUND_ROOT_CORE40_R4_SOURCE_REVIEW';OMARK='UNBOUND_ROOT_CORE40_R4_OUTER_REVIEW'
def sha(b):return hashlib.sha256(b).hexdigest()
def rd(p,expected=None):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink()
 b=p.read_bytes();z=p.lstat();assert (a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 if expected:assert sha(b)==expected,str(p)
 return b
def info(p,b=None):
 p=Path(p);b=rd(p) if b is None else b;return {'path':str(p),'bytes':len(b),'sha256':sha(b)}
def write(p,b):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 assert rd(p)==b
 return info(p,b)
def js(v):return (json.dumps(v,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
def funcs(t):
 lines=t.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(t).body if isinstance(n,ast.FunctionDef)}
def inverse(old,new,changes):
 now=new
 for op in reversed(changes):
  assert sha(now.encode())==op['afterSHA256']
  for p in reversed(op['newPositions']):
   assert now[p:p+len(op['new'])]==op['new']
   now=now[:p]+op['old']+now[p+len(op['new']):]
  assert sha(now.encode())==op['beforeSHA256']
 assert now==old
def replace(t,a,b,changes,expected=None):
 n=t.count(a);assert n>0 and (expected is None or n==expected),(a[:100],n,expected)
 ps=[m.start() for m in re.finditer(re.escape(a),t)];out=t.replace(a,b)
 changes.append({'old':a,'new':b,'count':n,'oldPositions':ps,'newPositions':[x+i*(len(b)-len(a)) for i,x in enumerate(ps)],'beforeSHA256':sha(t.encode()),'afterSHA256':sha(out.encode())})
 return out
grant=R/'root-original-r4-source-continuation-r1.json';rd(grant,'627484eb2f2202bc2a7015ebb0ad8a0dac784a7b598b01b5695dcae94188b9d9')
accept=R/'root-focused-sampler-source-acceptance-r1.json';rd(accept,'5d317a3fdf56dee1eb6da2c882cf0e8ec447712693507b24b3fccadb8239bace')
sampler=rd(R/'allocated_owned_bytes.pcm-tmp-r1.py','a909306ea8700ad258fe536a0330eb5b1384480ae9cc9264d8c6c2b002e40c8d').decode()
assert not os.path.lexists(N4) and not os.path.lexists(O5)
live=[]
for p in Path('/proc').glob('[0-9]*/cmdline'):
 try:
  b=p.read_bytes()
  if str(N4).encode() in b or str(O5).encode() in b:live.append(int(p.parent.name))
 except (FileNotFoundError,PermissionError,ProcessLookupError):pass
assert not live
protected=[info(p) for root in (N,O) for p in sorted(root.rglob('*')) if p.is_file() and not p.is_symlink()]
fresh={'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'agent':AGENT,'run':RUN,'scopePathsPreviouslyAbsent':[str(N4),str(O5)],'matchingProcesses':live,'task':'1221258390677659','sourceGrant':info(grant),'MacActions':0,'NativeActions':0,'currentRootAdmissionReference':str(B/'core40-current-native-admission-r4-root/actual-root-mac1-ownership-and-capacity-read-r4.json')}
planned={};chains=[];functionProof=[]
def derivative(src,dst,maps,allowed_functions=()):
 old=rd(src).decode();new=old;steps=[]
 for a,b,count in maps:new=replace(new,a,b,steps,count)
 inverse(old,new,steps)
 if str(src).endswith('.py'):
  fo=funcs(old);fn=funcs(new);assert set(fo)==set(fn)
  changed=[k for k in fo if fo[k]!=fn[k]];assert set(changed)<=set(allowed_functions),(str(src),changed)
  functionProof.append({'original':str(src),'successor':str(dst),'changedFunctions':changed,'unchangedFunctionHashes':{k:sha(v.encode()) for k,v in fo.items() if k not in changed},'unchangedCount':len(fo)-len(changed),'functionCount':len(fo)})
  ast.parse(new)
 planned[Path(dst)]=new.encode();chains.append({'original':info(src),'output':info(dst,new.encode()),'operations':steps,'fullInverseExact':True})
 return new
def paths_only(src,dst,extra=(),allowed_functions=()):
 return derivative(src,dst,[('baseline-r3','baseline-r4',None),*extra],allowed_functions)
origController=N/'baseline/run_original_anytypecore_cohort.py'
ct=rd(origController,'6d13c006e56ed30406a62f119f9916a436e6874450d021d6e4a31260204d70b5').decode()
old_sampler=funcs(ct)['allocated_owned_bytes'];assert len(funcs(ct))==43
controller=derivative(origController,N4/'baseline/run_original_anytypecore_cohort.py',[(old_sampler,sampler,1),('baseline-r3','baseline-r4',3)],('allocated_owned_bytes',))
CH=sha(controller.encode());assert funcs(controller)['allocated_owned_bytes']==sampler
supervisor=paths_only(D/'remote_supervisor.py',D5/'remote_supervisor.py',[('6d13c006e56ed30406a62f119f9916a436e6874450d021d6e4a31260204d70b5',CH,1)])
bootstrap=paths_only(D/'control_bootstrap.py',D5/'control_bootstrap.py',[('6d13c006e56ed30406a62f119f9916a436e6874450d021d6e4a31260204d70b5',CH,1)],('main',))
cancel=paths_only(D/'cancel_native.py',D5/'cancel_native.py')
closure=paths_only(D/'read_native_closure.py',D5/'read_native_closure.py')
SH,BH,CAH,CLH=map(lambda t:sha(t.encode()),(supervisor,bootstrap,cancel,closure))
native=derivative(D/'native-spec.execution-bound.json',D5/'native-spec.json',[('baseline-r3','baseline-r4',3),('6d13c006e56ed30406a62f119f9916a436e6874450d021d6e4a31260204d70b5',CH,1),('bee8b7de6b43ba60cf8fa8803877078b4514a461c88375522fc32628f1bd5556',MARK,1)])
NH=sha(native.encode());ns=json.loads(native);oldns=json.loads(rd(D/'native-spec.execution-bound.json'))
assert ns['expectedCases']==oldns['expectedCases'] and len(ns['expectedCases'])==40 and ns['inputs']==oldns['inputs']
for k in ('peers','timeoutsSeconds','resultPolicy','dependencies','executionBinding','ownership','originalPackage','lifecycle'):assert ns[k]==oldns[k],k
assert ns['executionBinding']['NativeAuthorized'] is False and ns['resultPolicy']['candidateAuthorized'] is False
oldlaunchjson=json.loads(rd(D/'launch-spec.execution-bound.template.json','eca9265c8a751ef05beabe23972242d1b1f6c1653cb8916a881c971c3d36014e'))
historical=oldlaunchjson['reviewInputs'];assert len(historical)==26
reviews=copy.deepcopy(historical)
reviews['historical-r3-controller']=reviews['controller']
reviews['historical-r3-whole-outer']=reviews['whole-new-outer-review']
reviews['controller']={'path':str(N4/'root-controller-source-review-r1.json'),'sha256':MARK}
reviews['whole-new-outer-review']={'path':str(O5/'root-whole-outer-source-review-r1.json'),'sha256':OMARK}
assert len(reviews)==28
for k,v in historical.items():assert reviews[{'controller':'historical-r3-controller','whole-new-outer-review':'historical-r3-whole-outer'}.get(k,k)]==v
histrows=[]
for item in historical.values():b=rd(item['path'],item['sha256']);histrows.append(info(item['path'],b))
launcherold=rd(D/'gcp_launcher.execution-bound.py','b0427609bbcce473e391e0416e28e4c37a91071e0993871559209d6ffdc709c0').decode()
expected_line=next(x for x in launcherold.splitlines() if x.startswith('expected_reviews='))
launcher=derivative(D/'gcp_launcher.execution-bound.py',D5/'gcp_launcher.template.py',[
 ('anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline','anytypecore-four-fixture-cohort-preclaim/native-outer-r5-pcm-tmp-baseline/baseline',1),
 ('SOURCE_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-controller-r3-current-pdf-identity"','SOURCE_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-controller-r4-pcm-tmp-baseline"',1),
 ('baseline-r3','baseline-r4',None),('6d13c006e56ed30406a62f119f9916a436e6874450d021d6e4a31260204d70b5',CH,1),
 ('57aabb2479f7d3746c6ac2a216826da12fc6b4c3dc8c293840bbf1535c858dad',NH,1),
 ('7205c1a073db9792fdd8276da0a792b714a09b1024add10d4b6021647690b792',SH,1),
 ('a89639ef11210c15c19a9ff6d8729104093db7c2fe1aaecaea6cf04822e04cc6',BH,1),
 ('5464c7289931b2244c49a20f19278ca9097386d3fa04f6efe424c54d158958da',CAH,1),
 ('6cb42a34bf5eaecb75acb2ceca386b64ac55d6ef30640dd2bc4070ad9ec90a3e',CLH,1),
 ('native-spec.execution-bound.json','native-spec.json',2),
 (expected_line,'expected_reviews='+json.dumps(reviews,separators=(',',':'),sort_keys=True),1)])
LH=sha(launcher.encode());assert funcs(launcher)==funcs(launcherold) and len(funcs(launcher))==18
allocation=derivative(D/'root-allocation.execution-bound.template.json',D5/'root-allocation.template.json',[
 ('baseline-r3','baseline-r4',1),('6d13c006e56ed30406a62f119f9916a436e6874450d021d6e4a31260204d70b5',CH,1),
 ('57aabb2479f7d3746c6ac2a216826da12fc6b4c3dc8c293840bbf1535c858dad',NH,1),
 ('7205c1a073db9792fdd8276da0a792b714a09b1024add10d4b6021647690b792',SH,1),
 ('bee8b7de6b43ba60cf8fa8803877078b4514a461c88375522fc32628f1bd5556',MARK,1)])
AH=sha(allocation.encode());al=json.loads(allocation);assert al['authorized'] is False and al['candidateAuthorized'] is False
newls=copy.deepcopy(oldlaunchjson)
for k,v in list(newls.items()):
 if isinstance(v,str):
  newls[k]=v.replace(str(O),str(O5)).replace('baseline-r3','baseline-r4')
newls.update(controllerSHA256=CH,nativeSpecSHA256=NH,supervisorSHA256=SH,bootstrapSHA256=BH,cancelReaderSHA256=CAH,closureReaderSHA256=CLH,launcherSHA256=LH,allocationSHA256=AH,rootSourceReviewSHA256=MARK,reviewInputs=reviews)
assert newls['nativeAllocation'] is False and newls['candidateAuthorized'] is False and newls['rootAuthorizationReference']=='UNBOUND_SEPARATE_ROOT_NATIVE_GRANT'
assert newls['peers']==oldlaunchjson['peers']==ns['peers']
oldbody=rd(D/'launch-spec.execution-bound.template.json').decode();newbody=js(newls).decode()
derivative(D/'launch-spec.execution-bound.template.json',D5/'launch-spec.template.json',[(oldbody,newbody,1)])
route=rd(D/'existing-ubuntu-mac1-route-r3.json','5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4')
planned[D5/'existing-ubuntu-mac1-route-r3.json']=route
inputrows=[]
for x in ns['inputs']:
 p=N/'inputs'/x['path'];b=rd(p,x['sha256']);assert len(b)==x['bytes']
 planned[N4/'inputs'/x['path']]=b;inputrows.append(info(p,b))
assert len(inputrows)==15 and sum(x['bytes'] for x in inputrows)==722766
# Verify every planned target is new, preserve all prior product/runtime evidence.
for x in protected:assert info(x['path'])==x,x['path']
for p in planned:assert not os.path.lexists(p)
assert not os.path.lexists(D5/'root-allocation.json') and not os.path.lexists(D5/'launch-spec.json')
assert not os.path.lexists(B/'anytypecore-cohort40-native-execution/core40-baseline-r4-20261208')
N4.mkdir(mode=0o700);O5.mkdir(mode=0o700)
written=[write(p,b) for p,b in planned.items()]
proof={'schema':'pinkha.core40.original-r4-pcm-temporary-successor-source/1','atUTC':fresh['atUTC'],'freshScope':fresh,'sourceGrant':info(grant),'acceptedSamplerReview':info(accept),'acceptedSampler':info(R/'allocated_owned_bytes.pcm-tmp-r1.py'),'reusedActualGCPControls':info(R/'pcm-tmp-boundary-probes-r1.json'),'newRuntimeAuthorized':False,'MacActions':0,'NativeActions':0,'newProbeProcesses':0,'agent':AGENT,'run':RUN,'baselineOnly':True,'candidateAuthorized':False,'actualCases':None,'outputs':written,'fullForwardReverseChains':chains,'functionGroups':functionProof,'protectedOriginals':protected,'historical26ReviewInputs':histrows,'reviewInputs':reviews,'currentReviews':'UNBOUND; Root concise current literal derivative acceptance required','original15Inputs':inputrows,'originalInputBytes':722766,'original72FilesAnd40CasesUnchanged':True,'original3Pins1028Dependencies80AppPinsUnchanged':True,'allBudgetAndTimeoutFieldsUnchanged':True,'allOther42NativeFunctionsUnchanged':True,'all18LauncherHelpersUnchanged':True,'actualAllocationAndExecutionPathsAbsent':True,'physicalFailureCachePreserved':True,'heldPeers':ns['peers'],'futureMacPaths':{'control':ns['control'],'work':ns['work'],'attempt':ns['attempt'],'nativeLease':'/Users/m1/.local/state/mac-storage/leases/pinkha-next-anytypecore-cohort40-255b921a-'+ns['attempt']+'.json'},'outputHashes':{'controller':CH,'spec':NH,'supervisor':SH,'bootstrap':BH,'cancel':CAH,'closure':CLH,'launcher':LH,'allocationTemplate':AH,'launchTemplate':sha(newbody.encode())}}
for x in protected:assert info(x['path'])==x
freeze=write(N4/'complete-original-r4-source-freeze-r1.json',js(proof))
summary={k:proof[k] for k in ('schema','atUTC','sourceGrant','acceptedSamplerReview','acceptedSampler','reusedActualGCPControls','newRuntimeAuthorized','MacActions','NativeActions','newProbeProcesses','agent','run','baselineOnly','candidateAuthorized','actualCases','currentReviews','originalInputBytes','original72FilesAnd40CasesUnchanged','original3Pins1028Dependencies80AppPinsUnchanged','allBudgetAndTimeoutFieldsUnchanged','allOther42NativeFunctionsUnchanged','all18LauncherHelpersUnchanged','actualAllocationAndExecutionPathsAbsent','physicalFailureCachePreserved','heldPeers','futureMacPaths','outputHashes')}
summary.update(freeze=freeze,outputFileCount=len(written),outputBytes=sum(x['bytes'] for x in written),fullInverses=len(chains),protectedCount=len(protected),historicalReviewCount=26,currentReviewCount=2)
delivery=write(N4/'SOURCE_PROPOSAL.json',js(summary))
print(json.dumps({'freeze':freeze,'proposal':delivery,'outputs':len(written),'outputBytes':sum(x['bytes'] for x in written),'fullInverses':len(chains),'protected':len(protected),'functionGroups':[{k:v for k,v in x.items() if k not in ('unchangedFunctionHashes',)} for x in functionProof],'hashes':proof['outputHashes']}))
