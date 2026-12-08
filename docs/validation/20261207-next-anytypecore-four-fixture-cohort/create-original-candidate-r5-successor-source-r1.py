from pathlib import Path
import ast,json,hashlib,datetime,os,stat,re,copy,difflib
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');A=B/'anytypecore-four-fixture-cohort-preclaim'
R=B/'core40-candidate-r4-extraction-race-source-r1'
N=A/'native-controller-r5-pcm-tmp-candidate';O=A/'native-outer-r6-pcm-tmp-candidate';D=O/'candidate'
N6=A/'native-controller-r6-protoc-extraction-candidate';O7=A/'native-outer-r7-protoc-extraction-candidate';D7=O7/'candidate'
AGENT='agent-e5f3e53795564c35a8d9e0db3f7368b4';RUN='chat-3c33b21eeb3f4aae90058dc1f3074308'
MARK='UNBOUND_ROOT_CORE40_CANDIDATE_R5_SOURCE_REVIEW';OMARK='UNBOUND_ROOT_CORE40_CANDIDATE_R5_OUTER_REVIEW'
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


authority_path=A/'candidate-r5-source-preparation-authority-r1.json'
authority=json.loads(rd(authority_path))
assert authority['agent_id']==AGENT and authority['run']==RUN and authority['NativeAuthorized'] is False
accept=R/'root-complete-original-protoc-extraction-sampler-review-r2.json';rd(accept,'e2f6903787db8970b724006eca161616b9dd7757dab91054db594667000a0cf2')
sampler_path=R/'allocated_owned_bytes.protoc-extraction-r2.py'
sampler=rd(sampler_path,'e7844429694391b08945c7b30ca91c7a96ee506068a93c05e3ee4b08aececc86').decode()
floor_path=B/'current-ended-native-forecast-retirement-20261208-r1/root-current-held-peer-envelopes-20261208-0602-r1.json'
floor=json.loads(rd(floor_path,'14998aa0df389de682e91344205c9fe385ba04ced08059973e973a72fa9be673'))
assert floor['nativeExecutionGrant'] is False
assert not os.path.lexists(N6) and not os.path.lexists(O7)
live=[]
for p in Path('/proc').glob('[0-9]*/cmdline'):
 try:
  b=p.read_bytes()
  if str(N6).encode() in b or str(O7).encode() in b:live.append(int(p.parent.name))
 except (FileNotFoundError,PermissionError,ProcessLookupError):pass
assert not live
roots=(N,O,A/'native-controller-r4-pcm-tmp-baseline',A/'native-outer-r5-pcm-tmp-baseline',A/'native-controller-r3-current-pdf-identity',A/'native-outer-r4-current-pdf-identity')
protected=[info(p) for root in roots for p in sorted(root.rglob('*')) if p.is_file() and not p.is_symlink()]
fresh={'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'agent':AGENT,'run':RUN,'scopePathsPreviouslyAbsent':[str(N6),str(O7)],'matchingProcesses':live,'task':'1221258390677659','journal':'1221268787134246','sourceAuthority':info(authority_path),'MacActions':0,'NativeActions':0}
planned={};chains=[];functionProof=[]
origController=N/'candidate/run_original_anytypecore_cohort.py'
oldch='b6b1148837d4942da791513c45b1b0696a7fd3f3f2122aadddc0caa347a7b263'
ct=rd(origController,oldch).decode();old_sampler=funcs(ct)['allocated_owned_bytes'];assert len(funcs(ct))==43
assert sha(old_sampler.encode())=='a909306ea8700ad258fe536a0330eb5b1384480ae9cc9264d8c6c2b002e40c8d'
controller=derivative(origController,N6/'candidate/run_original_anytypecore_cohort.py',[(old_sampler,sampler,1),('candidate-r4','candidate-r5',3)],('allocated_owned_bytes',))
CH=sha(controller.encode());assert funcs(controller)['allocated_owned_bytes']==sampler
accepted_prototype=rd(R/'candidate-controller-source-only-prototype-r2.py','93bf9ddd8ba69d9a203e73c007660cd49352d75bada268654dca4822ae96f2bb').decode()
assert funcs(controller)==funcs(accepted_prototype)
supervisor=derivative(D/'remote_supervisor.py',D7/'remote_supervisor.py',[('candidate-r4','candidate-r5',None),(oldch,CH,1)])
bootstrap=derivative(D/'control_bootstrap.py',D7/'control_bootstrap.py',[('candidate-r4','candidate-r5',None),(oldch,CH,1)],('main',))
cancel=derivative(D/'cancel_native.py',D7/'cancel_native.py',[('candidate-r4','candidate-r5',None)])
closure=derivative(D/'read_native_closure.py',D7/'read_native_closure.py',[('candidate-r4','candidate-r5',None)])
SH,BH,CAH,CLH=map(lambda t:sha(t.encode()),(supervisor,bootstrap,cancel,closure))
oldnative=rd(D/'native-spec.json','e05e51cc44f3beef314e555050e3bb1f5e6fb4f43e144749c4ff5e6cefd91824').decode();oldns=json.loads(oldnative)
ns=json.loads(oldnative.replace('candidate-r4','candidate-r5'))
ns['controllerSHA256']=CH
assert ns['sourceReview']['newControllerReview']=='UNBOUND_ROOT_CORE40_CANDIDATE_R4_SOURCE_REVIEW'
ns['sourceReview']['newControllerReview']=MARK
peers=copy.deepcopy(oldns['peers'])
floor_by_agent={x['agent']:x for x in floor['entries']}
for p in peers:
 f=floor_by_agent[p['agent_id']]
 if p['label']=='pdf':
  assert p['agent_id']=='agent-8af61d3d52e94198b2d2a0e250635bbb' and (f['diskMiB'],f['memoryMiB'])==(160,256)
  p.update(diskBytes=f['diskMiB']*1024**2,memoryBytes=f['memoryMiB']*1024**2,note='Current original PDF/Atomic source160/256 under Root14998aa0 after independently closed actual baseline Native; ended futureNative2560/2048 forecast retired only. All physical archives, caches and historical owners remain protected; no new Native authority.')
 elif p['label']=='research':
  assert p['agent_id']=='agent-30674a23edc04dc3b3771c6d255c64dd' and (f['diskMiB'],f['memoryMiB'])==(2624,2304)
  assert p['diskBytes']==f['diskMiB']*1024**2 and p['memoryBytes']==f['memoryMiB']*1024**2
  p['note']='Current original Research2624/2304 remains held under Root14998aa0 and current original Heading continuation. All physical archives and historical owners remain protected; no release inferred by this source binding.'
 else:
  assert p['label']=='root' and p['diskBytes']==p['memoryBytes']==256*1024**2
ns['peers']=peers
disposition=A/'baseline-r4-original-xcresult-read-r1/root-accepted-failed-baseline-disposition-for-independent-candidate-r4.json'
disposition_raw=rd(disposition,'ccc44b2a01ba4c4767e367b80946edbfd396b161ac623510a18be387c94c5448')
assert len(disposition_raw)==5100
disposition_data=json.loads(disposition_raw)
assert disposition_data['candidateSourcePreparationAuthorized'] is True and disposition_data['nativeExecutionAllowedByThisDocument'] is False
assert disposition_data['baseline']['comparativeBaselineQualified'] is False
assert ns['baselineOutcomeDispositionSHA256']==sha(disposition_raw)
assert ns['expectedCases']==oldns['expectedCases'] and len(ns['expectedCases'])==40 and ns['inputs']==oldns['inputs'] and len(ns['inputs'])==16
for k in ('timeoutsSeconds','resultPolicy','dependencies','ownership','originalPackage','lifecycle','candidateBindingRequirement','nativeDiskBytes','nativeMemoryBytes','sourceDiskBytes','sourceMemoryBytes'):
 assert ns[k]==oldns[k],k
assert ns['source']=='0af837576d9632f208adab56ce87892be64113cc' and ns['resultPolicy']['candidateAuthorized'] is False
native=derivative(D/'native-spec.json',D7/'native-spec.json',[(oldnative,js(ns).decode(),1)])
NH=sha(native.encode())
oldlaunchjson=json.loads(rd(D/'launch-spec.template.json','2df48413c2777057f704b0b403544318e5222262553d189901647ce5f18729f6'))
historical={k:v for k,v in oldlaunchjson['reviewInputs'].items() if k not in ('controller','whole-new-outer-review')}
assert len(historical)==26
reviews=copy.deepcopy(oldlaunchjson['reviewInputs'])
reviews['controller']={'path':str(N6/'root-controller-source-review-r1.json'),'sha256':MARK}
reviews['whole-new-outer-review']={'path':str(O7/'root-whole-outer-source-review-r1.json'),'sha256':OMARK}
assert len(reviews)==28
for k,v in historical.items():assert reviews[k]==v
histrows=[]
for item in historical.values():
 b=rd(item['path'],item['sha256']);histrows.append(info(item['path'],b))
launcherold=rd(D/'gcp_launcher.template.py','1c302cf3fb7fed4bf7f61108c90b1078c85d0d7ecff17a1859d466b65f8ace5f').decode()
expected_line=next(x for x in launcherold.splitlines() if x.startswith('expected_reviews='))
launcher=derivative(D/'gcp_launcher.template.py',D7/'gcp_launcher.template.py',[
 ('anytypecore-four-fixture-cohort-preclaim/native-outer-r6-pcm-tmp-candidate/candidate','anytypecore-four-fixture-cohort-preclaim/native-outer-r7-protoc-extraction-candidate/candidate',1),
 ('SOURCE_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-controller-r5-pcm-tmp-candidate"','SOURCE_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-controller-r6-protoc-extraction-candidate"',1),
 ('candidate-r4','candidate-r5',None),(oldch,CH,1),
 ('e05e51cc44f3beef314e555050e3bb1f5e6fb4f43e144749c4ff5e6cefd91824',NH,1),
 ('250ebf4086b75f52749b2a9ccd4a89dca0b9320fb267fecae7d7f46469a65ef2',SH,1),
 ('ec44f3ab00cef92a20c37be9af1fac86573476b44eeb9d12273d11472d89f886',BH,1),
 ('beb06b123439bbbf45e120e760241ff51725290bb37726595d5e6278fa567d35',CAH,1),
 ('0edc5df06a401d47293d667337984e4d0b7c2de9bdaf141e0244f5def2fc7b96',CLH,1),
 (expected_line,'expected_reviews='+json.dumps(reviews,separators=(',',':'),sort_keys=True),1)])
LH=sha(launcher.encode());assert funcs(launcher)==funcs(launcherold) and len(funcs(launcher))==18
allocation=derivative(D/'root-allocation.template.json',D7/'root-allocation.template.json',[
 ('candidate-r4','candidate-r5',1),(oldch,CH,1),
 ('e05e51cc44f3beef314e555050e3bb1f5e6fb4f43e144749c4ff5e6cefd91824',NH,1),
 ('250ebf4086b75f52749b2a9ccd4a89dca0b9320fb267fecae7d7f46469a65ef2',SH,1),
 ('UNBOUND_ROOT_CORE40_CANDIDATE_R4_SOURCE_REVIEW',MARK,1)])
AH=sha(allocation.encode());al=json.loads(allocation);assert al['authorized'] is False and al['candidateAuthorized'] is False
newls=copy.deepcopy(oldlaunchjson)
for k,v in list(newls.items()):
 if isinstance(v,str):newls[k]=v.replace(str(O),str(O7)).replace('candidate-r4','candidate-r5')
newls.update(controllerSHA256=CH,nativeSpecSHA256=NH,supervisorSHA256=SH,bootstrapSHA256=BH,cancelReaderSHA256=CAH,closureReaderSHA256=CLH,launcherSHA256=LH,allocationSHA256=AH,rootSourceReviewSHA256=MARK,reviewInputs=reviews,peers=peers)
assert newls['nativeAllocation'] is False and newls['candidateAuthorized'] is False and newls['rootAuthorizationReference']=='UNBOUND_SEPARATE_ROOT_NATIVE_GRANT'
assert newls['peers']==ns['peers']
oldbody=rd(D/'launch-spec.template.json').decode();newbody=js(newls).decode()
derivative(D/'launch-spec.template.json',D7/'launch-spec.template.json',[(oldbody,newbody,1)])
route=rd(D/'existing-ubuntu-mac1-route-r3.json','5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4')
planned[D7/'existing-ubuntu-mac1-route-r3.json']=route
inputrows=[]
for x in ns['inputs']:
 p=N/'inputs'/x['path'];b=rd(p,x['sha256']);assert len(b)==x['bytes']
 planned[N6/'inputs'/x['path']]=b;inputrows.append(info(p,b))
assert len(inputrows)==16 and sum(x['bytes'] for x in inputrows)==727866
assert len(inputrows[:15])==15 and sum(x['bytes'] for x in inputrows[:15])==722766
assert planned[N6/'inputs/qualified-baseline-disposition.json']==disposition_raw
for x in protected:assert info(x['path'])==x,x['path']
for p in planned:assert not os.path.lexists(p)
for p in (D7/'root-allocation.json',D7/'launch-spec.json',B/'anytypecore-cohort40-native-execution/core40-candidate-r5-20261208'):assert not os.path.lexists(p)
original_author=A/'create-original-candidate-r4-successor-source-r1.py'
original_author_body=rd(original_author,'2cb806a6e5086344bdaea86045bbc34769bf309883aa86a371afa0dd7d3a1453').decode()
current_author=Path(__file__);current_author_body=rd(current_author).decode()
assert funcs(original_author_body)==funcs(current_author_body) and len(funcs(current_author_body))==9
N6.mkdir(mode=0o700);O7.mkdir(mode=0o700)
written=[write(p,b) for p,b in planned.items()]
proof={'schema':'pinkha.core40.original-candidate-r5-protoc-extraction-successor-source/1','atUTC':fresh['atUTC'],'freshScope':fresh,'sourceAuthority':info(authority_path),'currentFloorAuthority':info(floor_path),'acceptedSamplerReview':info(accept),'acceptedSampler':info(sampler_path),'reusedActualGCPControls':info(R/'protoc-extraction-boundary-probes-r1.json'),'newRuntimeAuthorized':False,'MacActions':0,'NativeActions':0,'newProbeProcesses':0,'agent':AGENT,'run':RUN,'candidateSourceOnly':True,'candidateAuthorized':False,'actualCases':None,'outputs':written,'fullForwardReverseChains':chains,'functionGroups':functionProof,'protectedOriginals':protected,'historical26ReviewInputs':histrows,'reviewInputs':reviews,'currentReviews':'UNBOUND; exact current derivative Root acceptance and separate one-use grant required','actualBaselineDisposition':info(disposition,disposition_raw),'comparativeBaselineQualified':False,'baselineDispositionBoundForEligibilityOnly':True,'original16Inputs':inputrows,'original15InputBytes':722766,'original16InputBytes':727866,'original72FilesAnd40CasesUnchanged':True,'original3Pins1028Dependencies80AppPinsUnchanged':True,'allOwnedBudgetAndTimeoutFieldsUnchanged':True,'heldPeerFloorsCurrent':peers,'currentEngineSourceEnvelopeMiB':[64,256],'newEngineNativeBudgetGranted':False,'allOther42NativeFunctionsUnchanged':True,'all43NativeFunctionsEqualAcceptedExtractionPrototype':True,'all18LauncherHelpersUnchanged':True,'allNineOriginalSourceAuthorHelpersUnchanged':True,'originalSourceAuthor':info(original_author),'currentSourceAuthor':info(current_author),'actualAllocationAndExecutionPathsAbsent':True,'physicalFailureCachePreserved':True,'futureMacPaths':{'control':ns['control'],'work':ns['work'],'attempt':ns['attempt'],'nativeLease':'/Users/m1/.local/state/mac-storage/leases/pinkha-next-anytypecore-cohort40-255b921a-'+ns['attempt']+'.json'},'outputHashes':{'controller':CH,'spec':NH,'supervisor':SH,'bootstrap':BH,'cancel':CAH,'closure':CLH,'launcher':LH,'allocationTemplate':AH,'launchTemplate':sha(newbody.encode())}}
for x in protected:assert info(x['path'])==x
freeze=write(N6/'complete-original-candidate-r5-source-freeze-r1.json',js(proof))
summary={k:proof[k] for k in ('schema','atUTC','sourceAuthority','currentFloorAuthority','acceptedSamplerReview','acceptedSampler','reusedActualGCPControls','newRuntimeAuthorized','MacActions','NativeActions','newProbeProcesses','agent','run','candidateSourceOnly','candidateAuthorized','actualCases','currentReviews','actualBaselineDisposition','comparativeBaselineQualified','baselineDispositionBoundForEligibilityOnly','original15InputBytes','original16InputBytes','original72FilesAnd40CasesUnchanged','original3Pins1028Dependencies80AppPinsUnchanged','allOwnedBudgetAndTimeoutFieldsUnchanged','allOther42NativeFunctionsUnchanged','all43NativeFunctionsEqualAcceptedExtractionPrototype','all18LauncherHelpersUnchanged','allNineOriginalSourceAuthorHelpersUnchanged','actualAllocationAndExecutionPathsAbsent','physicalFailureCachePreserved','heldPeerFloorsCurrent','currentEngineSourceEnvelopeMiB','newEngineNativeBudgetGranted','futureMacPaths','outputHashes')}
summary.update(freeze=freeze,outputFileCount=len(written),outputBytes=sum(x['bytes'] for x in written),fullInverses=len(chains),protectedCount=len(protected),historicalReviewCount=26,currentReviewCount=2)
delivery=write(N6/'SOURCE_PROPOSAL.json',js(summary))
print(json.dumps({'freeze':freeze,'proposal':delivery,'outputs':len(written),'outputBytes':sum(x['bytes'] for x in written),'fullInverses':len(chains),'protected':len(protected),'functionGroups':[{k:v for k,v in x.items() if k not in ('unchangedFunctionHashes',)} for x in functionProof],'hashes':proof['outputHashes']}))
