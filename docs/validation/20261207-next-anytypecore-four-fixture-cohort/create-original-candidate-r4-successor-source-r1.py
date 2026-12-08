from pathlib import Path
import ast,json,hashlib,datetime,os,stat,re,copy,difflib
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');A=B/'anytypecore-four-fixture-cohort-preclaim'
R=B/'core40-baseline-r3-failure-repair-r1'
N=A/'native-controller-r3-current-pdf-identity';O=A/'native-outer-r4-current-pdf-identity';D=O/'candidate'
N5=A/'native-controller-r5-pcm-tmp-candidate';O6=A/'native-outer-r6-pcm-tmp-candidate';D6=O6/'candidate'
AGENT='agent-e5f3e53795564c35a8d9e0db3f7368b4';RUN='chat-3c33b21eeb3f4aae90058dc1f3074308'
MARK='UNBOUND_ROOT_CORE40_CANDIDATE_R4_SOURCE_REVIEW';OMARK='UNBOUND_ROOT_CORE40_CANDIDATE_R4_OUTER_REVIEW'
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


authority=json.loads((A/'candidate-r4-source-preparation-authority-r1.json').read_text())
assert authority['agent_id']==AGENT and authority['run']==RUN and authority['NativeAuthorized'] is False
accept=R/'root-focused-sampler-source-acceptance-r1.json';rd(accept,'5d317a3fdf56dee1eb6da2c882cf0e8ec447712693507b24b3fccadb8239bace')
sampler=rd(R/'allocated_owned_bytes.pcm-tmp-r1.py','a909306ea8700ad258fe536a0330eb5b1384480ae9cc9264d8c6c2b002e40c8d').decode()
assert not os.path.lexists(N5) and not os.path.lexists(O6)
live=[]
for p in Path('/proc').glob('[0-9]*/cmdline'):
 try:
  b=p.read_bytes()
  if str(N5).encode() in b or str(O6).encode() in b:live.append(int(p.parent.name))
 except (FileNotFoundError,PermissionError,ProcessLookupError):pass
assert not live
roots=(N,O,A/'native-controller-r4-pcm-tmp-baseline',A/'native-outer-r5-pcm-tmp-baseline')
protected=[info(p) for root in roots for p in sorted(root.rglob('*')) if p.is_file() and not p.is_symlink()]
fresh={'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'agent':AGENT,'run':RUN,'scopePathsPreviouslyAbsent':[str(N5),str(O6)],'matchingProcesses':live,'task':'1221258390677659','sourceAuthority':info(A/'candidate-r4-source-preparation-authority-r1.json'),'MacActions':0,'NativeActions':0}
planned={};chains=[];functionProof=[]
origController=N/'candidate/run_original_anytypecore_cohort.py'
oldch='eb3b73f406e95f1edb3b368e4c4e4a1d3bf5b1a520423700dcb1c3f42a946dc7'
ct=rd(origController,oldch).decode();old_sampler=funcs(ct)['allocated_owned_bytes'];assert len(funcs(ct))==43
controller=derivative(origController,N5/'candidate/run_original_anytypecore_cohort.py',[(old_sampler,sampler,1),('candidate-r3','candidate-r4',3)],('allocated_owned_bytes',))
CH=sha(controller.encode());assert funcs(controller)['allocated_owned_bytes']==sampler
baselineR4=funcs(rd(A/'native-controller-r4-pcm-tmp-baseline/baseline/run_original_anytypecore_cohort.py').decode())
assert funcs(controller)==baselineR4
supervisor=derivative(D/'remote_supervisor.py',D6/'remote_supervisor.py',[('candidate-r3','candidate-r4',None),(oldch,CH,1)])
bootstrap=derivative(D/'control_bootstrap.py',D6/'control_bootstrap.py',[('candidate-r3','candidate-r4',None),(oldch,CH,1)],('main',))
cancel=derivative(D/'cancel_native.py',D6/'cancel_native.py',[('candidate-r3','candidate-r4',None)])
closure=derivative(D/'read_native_closure.py',D6/'read_native_closure.py',[('candidate-r3','candidate-r4',None)])
SH,BH,CAH,CLH=map(lambda t:sha(t.encode()),(supervisor,bootstrap,cancel,closure))
oldnative=rd(D/'native-spec.json','698c6af3dba855fcf265ffaa44c9cadf99683b823b95fca48d154b0ca569fdb1').decode();oldns=json.loads(oldnative)
ns=json.loads(oldnative.replace('candidate-r3','candidate-r4'))
ns['controllerSHA256']=CH
assert ns['sourceReview']['newControllerReview']=='UNBOUND_SEPARATE_ROOT_REVIEW_REQUIRED'
ns['sourceReview']['newControllerReview']=MARK
peers=copy.deepcopy(oldns['peers'])
for p in peers:
 if p['label']=='research':
  assert p['agent_id']=='agent-30674a23edc04dc3b3771c6d255c64dd'
  p.update(diskBytes=2624*1024**2,memoryBytes=2304*1024**2,note='Current original Research source64/256 plus Native2560/2048 remains held as2624/2304. Root message records actual Heading R3 continuation; historical archives and owner obligations remain protected. No release inferred by this source binding.')
 elif p['label']=='pdf':
  assert p['agent_id']=='agent-8af61d3d52e94198b2d2a0e250635bbb'
  p.update(diskBytes=2720*1024**2,memoryBytes=2304*1024**2,note='Current original PDF source160/256 plus Native2560/2048 remains held as2720/2304 after actual Atomic baseline job_ca713065e43d. This supersedes the smaller1184/1792 data floor conservatively and grants no new Native authority or release.')
 else:assert p['label']=='root' and p['diskBytes']==p['memoryBytes']==256*1024**2
ns['peers']=peers
disposition=A/'baseline-r4-original-xcresult-read-r1/root-accepted-failed-baseline-disposition-for-independent-candidate-r4.json'
disposition_raw=rd(disposition,'ccc44b2a01ba4c4767e367b80946edbfd396b161ac623510a18be387c94c5448')
assert len(disposition_raw)==5100
disposition_data=json.loads(disposition_raw)
assert disposition_data['candidateSourcePreparationAuthorized'] is True and disposition_data['nativeExecutionAllowedByThisDocument'] is False
assert disposition_data['baseline']['comparativeBaselineQualified'] is False
ns['baselineOutcomeDispositionSHA256']=sha(disposition_raw)
ns['inputs'].append({'bytes':len(disposition_raw),'mode':'100644','path':'qualified-baseline-disposition.json','sha256':sha(disposition_raw)})
assert ns['expectedCases']==oldns['expectedCases'] and len(ns['expectedCases'])==40 and ns['inputs'][:15]==oldns['inputs'] and len(ns['inputs'])==16
for k in ('timeoutsSeconds','resultPolicy','dependencies','ownership','originalPackage','lifecycle','candidateBindingRequirement'):assert ns[k]==oldns[k],k
assert ns['source']=='0af837576d9632f208adab56ce87892be64113cc'
assert ns['resultPolicy']['candidateAuthorized'] is False
native=derivative(D/'native-spec.json',D6/'native-spec.json',[(oldnative,js(ns).decode(),1)])
NH=sha(native.encode())
oldlaunchjson=json.loads(rd(D/'launch-spec.review-bound.template.json','17caa9b7461520b9d3df0a1e70d479060c852bdfb2b23b94ac265cfec7655264'))
historical=oldlaunchjson['reviewInputs'];assert len(historical)==26
reviews=copy.deepcopy(historical)
reviews['historical-r3-controller']=reviews['controller']
reviews['historical-r3-whole-outer']=reviews['whole-new-outer-review']
reviews['controller']={'path':str(N5/'root-controller-source-review-r1.json'),'sha256':MARK}
reviews['whole-new-outer-review']={'path':str(O6/'root-whole-outer-source-review-r1.json'),'sha256':OMARK}
assert len(reviews)==28
for k,v in historical.items():assert reviews[{'controller':'historical-r3-controller','whole-new-outer-review':'historical-r3-whole-outer'}.get(k,k)]==v
histrows=[]
for item in historical.values():
 b=rd(item['path'],item['sha256']);histrows.append(info(item['path'],b))
launcherold=rd(D/'gcp_launcher.review-bound.py','ab9e68a3e8f79320aa98ffabaff6cf33710dd079eedabb9801da64dc8ce703e1').decode()
expected_line=next(x for x in launcherold.splitlines() if x.startswith('expected_reviews='))
launcher=derivative(D/'gcp_launcher.review-bound.py',D6/'gcp_launcher.template.py',[
 ('anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/candidate','anytypecore-four-fixture-cohort-preclaim/native-outer-r6-pcm-tmp-candidate/candidate',1),
 ('SOURCE_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-controller-r3-current-pdf-identity"','SOURCE_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-controller-r5-pcm-tmp-candidate"',1),
 ('candidate-r3','candidate-r4',None),(oldch,CH,1),
 ('698c6af3dba855fcf265ffaa44c9cadf99683b823b95fca48d154b0ca569fdb1',NH,1),
 ('c1b9772e35559039a320766f0a67479eaf1c6b88250e86adddacee5b9aeb75e4',SH,1),
 ('8ba30dbc73f8b8a9a1e2c0baae715d1829f99bb0d9ca39b4524d2874db5241e8',BH,1),
 ('5a6ef90e2a4b1d02029fc63cd4f4ef8fc4fa39f5a44f5a15bd4ab03bfe3e125a',CAH,1),
 ('c04a572a6af10f857cd903ebacf16d87a6941fdaa89514616443566f53b9e4cb',CLH,1),
 (expected_line,'expected_reviews='+json.dumps(reviews,separators=(',',':'),sort_keys=True),1)])
LH=sha(launcher.encode());assert funcs(launcher)==funcs(launcherold) and len(funcs(launcher))==18
allocation=derivative(D/'root-allocation.review-bound.template.json',D6/'root-allocation.template.json',[
 ('candidate-r3','candidate-r4',1),(oldch,CH,1),
 ('698c6af3dba855fcf265ffaa44c9cadf99683b823b95fca48d154b0ca569fdb1',NH,1),
 ('c1b9772e35559039a320766f0a67479eaf1c6b88250e86adddacee5b9aeb75e4',SH,1),
 ('bee8b7de6b43ba60cf8fa8803877078b4514a461c88375522fc32628f1bd5556',MARK,1),
 ('UNBOUND_ACTUAL_BASELINE_ROOT_DISPOSITION',sha(disposition_raw),1)])
AH=sha(allocation.encode());al=json.loads(allocation);assert al['authorized'] is False and al['candidateAuthorized'] is False
newls=copy.deepcopy(oldlaunchjson)
for k,v in list(newls.items()):
 if isinstance(v,str):newls[k]=v.replace(str(O),str(O6)).replace('candidate-r3','candidate-r4')
newls.update(controllerSHA256=CH,nativeSpecSHA256=NH,supervisorSHA256=SH,bootstrapSHA256=BH,cancelReaderSHA256=CAH,closureReaderSHA256=CLH,launcherSHA256=LH,allocationSHA256=AH,rootSourceReviewSHA256=MARK,reviewInputs=reviews,peers=peers,baselineOutcomeDispositionSHA256=sha(disposition_raw))
assert newls['nativeAllocation'] is False and newls['candidateAuthorized'] is False and newls['rootAuthorizationReference']=='UNBOUND_SEPARATE_ROOT_NATIVE_GRANT'
assert newls['peers']==ns['peers']
oldbody=rd(D/'launch-spec.review-bound.template.json').decode();newbody=js(newls).decode()
derivative(D/'launch-spec.review-bound.template.json',D6/'launch-spec.template.json',[(oldbody,newbody,1)])
route=rd(D/'existing-ubuntu-mac1-route-r3.json','5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4')
planned[D6/'existing-ubuntu-mac1-route-r3.json']=route
inputrows=[]
for x in ns['inputs'][:15]:
 p=N/'inputs'/x['path'];b=rd(p,x['sha256']);assert len(b)==x['bytes']
 planned[N5/'inputs'/x['path']]=b;inputrows.append(info(p,b))
assert len(inputrows)==15 and sum(x['bytes'] for x in inputrows)==722766
planned[N5/'inputs/qualified-baseline-disposition.json']=disposition_raw
assert ns['inputs'][-1]['path']=='qualified-baseline-disposition.json' and ns['inputs'][-1]['sha256']==sha(disposition_raw)
for x in protected:assert info(x['path'])==x,x['path']
for p in planned:assert not os.path.lexists(p)
for p in (D6/'root-allocation.json',D6/'launch-spec.json',N5/'inputs/qualified-baseline-disposition.json',B/'anytypecore-cohort40-native-execution/core40-candidate-r4-20261208'):assert not os.path.lexists(p)
N5.mkdir(mode=0o700);O6.mkdir(mode=0o700)
written=[write(p,b) for p,b in planned.items()]
proof={'schema':'pinkha.core40.original-candidate-r4-pcm-temporary-successor-source/1','atUTC':fresh['atUTC'],'freshScope':fresh,'sourceAuthority':info(A/'candidate-r4-source-preparation-authority-r1.json'),'acceptedSamplerReview':info(accept),'acceptedSampler':info(R/'allocated_owned_bytes.pcm-tmp-r1.py'),'reusedActualGCPControls':info(R/'pcm-tmp-boundary-probes-r1.json'),'newRuntimeAuthorized':False,'MacActions':0,'NativeActions':0,'newProbeProcesses':0,'agent':AGENT,'run':RUN,'candidateSourceOnly':True,'candidateAuthorized':False,'actualCases':None,'outputs':written,'fullForwardReverseChains':chains,'functionGroups':functionProof,'protectedOriginals':protected,'historical26ReviewInputs':histrows,'reviewInputs':reviews,'currentReviews':'UNBOUND; Root concise current derivative acceptance required','actualBaselineDisposition':info(disposition,disposition_raw),'comparativeBaselineQualified':False,'baselineDispositionBoundForEligibilityOnly':True,'original15Inputs':inputrows,'originalInputBytes':722766,'original72FilesAnd40CasesUnchanged':True,'original3Pins1028Dependencies80AppPinsUnchanged':True,'allOwnedBudgetAndTimeoutFieldsUnchanged':True,'heldPeerFloorsCurrent':peers,'allOther42NativeFunctionsUnchanged':True,'all43NativeFunctionsEqualExecutedR4Baseline':True,'all18LauncherHelpersUnchanged':True,'actualAllocationAndExecutionPathsAbsent':True,'physicalFailureCachePreserved':True,'futureMacPaths':{'control':ns['control'],'work':ns['work'],'attempt':ns['attempt'],'nativeLease':'/Users/m1/.local/state/mac-storage/leases/pinkha-next-anytypecore-cohort40-255b921a-'+ns['attempt']+'.json'},'outputHashes':{'controller':CH,'spec':NH,'supervisor':SH,'bootstrap':BH,'cancel':CAH,'closure':CLH,'launcher':LH,'allocationTemplate':AH,'launchTemplate':sha(newbody.encode())}}
for x in protected:assert info(x['path'])==x
freeze=write(N5/'complete-original-candidate-r4-source-freeze-r1.json',js(proof))
summary={k:proof[k] for k in ('schema','atUTC','sourceAuthority','acceptedSamplerReview','acceptedSampler','reusedActualGCPControls','newRuntimeAuthorized','MacActions','NativeActions','newProbeProcesses','agent','run','candidateSourceOnly','candidateAuthorized','actualCases','currentReviews','actualBaselineDisposition','comparativeBaselineQualified','baselineDispositionBoundForEligibilityOnly','originalInputBytes','original72FilesAnd40CasesUnchanged','original3Pins1028Dependencies80AppPinsUnchanged','allOwnedBudgetAndTimeoutFieldsUnchanged','allOther42NativeFunctionsUnchanged','all43NativeFunctionsEqualExecutedR4Baseline','all18LauncherHelpersUnchanged','actualAllocationAndExecutionPathsAbsent','physicalFailureCachePreserved','heldPeerFloorsCurrent','futureMacPaths','outputHashes')}
summary.update(freeze=freeze,outputFileCount=len(written),outputBytes=sum(x['bytes'] for x in written),fullInverses=len(chains),protectedCount=len(protected),historicalReviewCount=26,currentReviewCount=2)
delivery=write(N5/'SOURCE_PROPOSAL.json',js(summary))
print(json.dumps({'freeze':freeze,'proposal':delivery,'outputs':len(written),'outputBytes':sum(x['bytes'] for x in written),'fullInverses':len(chains),'protected':len(protected),'functionGroups':[{k:v for k,v in x.items() if k not in ('unchangedFunctionHashes',)} for x in functionProof],'hashes':proof['outputHashes']}))
