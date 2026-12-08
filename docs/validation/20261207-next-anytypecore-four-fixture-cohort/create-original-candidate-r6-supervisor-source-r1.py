from pathlib import Path
import ast,json,hashlib,datetime,os,stat,re,copy,difflib
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');A=B/'anytypecore-four-fixture-cohort-preclaim'
R=B/'core40-candidate-r4-extraction-race-source-r1';M=A/'supervisor-receipt-memory-source-r1'
N=A/'native-controller-r6-protoc-extraction-candidate';O=A/'native-outer-r7-protoc-extraction-candidate';D=O/'candidate'
N7=A/'native-controller-r7-supervisor-memory-lifetime';O8=A/'native-outer-r8-supervisor-memory-lifetime';D8=O8/'candidate'
AGENT='agent-e5f3e53795564c35a8d9e0db3f7368b4';RUN='chat-3c33b21eeb3f4aae90058dc1f3074308'
MARK='UNBOUND_ROOT_CORE40_CANDIDATE_R6_SOURCE_REVIEW';OMARK='UNBOUND_ROOT_CORE40_CANDIDATE_R6_OUTER_REVIEW'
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



authority_path=A/'candidate-r6-supervisor-source-preparation-authority-r1.json'
authority=json.loads(rd(authority_path))
assert authority['agent_id']==AGENT and authority['run']==RUN and authority['NativeAuthorized'] is False and authority['sourceOnlyIntegrationAuthorized'] is True
sampler_path=R/'allocated_owned_bytes.protoc-extraction-r2.py'
sampler=rd(sampler_path,'e7844429694391b08945c7b30ca91c7a96ee506068a93c05e3ee4b08aececc86').decode()
sampler_review=R/'root-complete-original-protoc-extraction-sampler-review-r2.json'
rd(sampler_review,'e2f6903787db8970b724006eca161616b9dd7757dab91054db594667000a0cf2')
memory_source=M/'remote_supervisor.memory-lifetime.py'
memory_body=rd(memory_source,'9bb3a113b3ea5a807d0384c6fcb06786cfe37aa10f1160c65bcfb613fa536a9a').decode()
memory_proof=M/'actual-original-reconcile-lifetime-controls-r1.json'
measured=json.loads(rd(memory_proof,'869f0d973968cda92d4dfeb079840e4bd2a70f48017cc7c85c5640de80259970'))
assert measured['status']=='PASS' and measured['tracedPeakBytesSaved']==4403495
assert measured['completeObjectAndSupervisorResultEquivalent'] is True and measured['macGuardPassAfterChange'] is None
memory_inverse=M/'whole-supervisor-source-inverse-r1.json'
rd(memory_inverse,'938bde9889b780bbcb52ce6ba298e3e4181c8975175f5f68e5c3d532a201b87d')
memory_report=M/'SOURCE_REPORT.json';rd(memory_report,'dcbbf4082add8abc4ea2da85b32d7d7275076efae0d2fa46a1285b9f0b14ab57')
floor_path=B/'current-native-role-dispositions-20261208-0724-r1/root-current-held-role-floor-with-heading-native-r6-r1.json'
floor=json.loads(rd(floor_path,'f55fdc543211250cf286304298d74dd1bb32a486903d5e8e1b0f4c43bf28d7bb'))
floor_by_agent={x['agent']:x for x in floor['roles']}
assert (floor_by_agent[AGENT]['diskMiB'],floor_by_agent[AGENT]['memoryMiB'])==(64,256)
assert not any(x['owner']==AGENT for x in floor['nativeAllocations'])
assert not os.path.lexists(N7) and not os.path.lexists(O8)
live=[]
for p in Path('/proc').glob('[0-9]*/cmdline'):
 try:
  b=p.read_bytes()
  if str(N7).encode() in b or str(O8).encode() in b:live.append(int(p.parent.name))
 except (FileNotFoundError,PermissionError,ProcessLookupError):pass
assert not live
roots=(N,O,A/'native-controller-r5-pcm-tmp-candidate',A/'native-outer-r6-pcm-tmp-candidate',A/'native-controller-r4-pcm-tmp-baseline',A/'native-outer-r5-pcm-tmp-baseline',A/'native-controller-r3-current-pdf-identity',A/'native-outer-r4-current-pdf-identity')
protected=[info(p) for root in roots for p in sorted(root.rglob('*')) if p.is_file() and not p.is_symlink()]
protected.extend(info(p) for p in (memory_source,memory_proof,memory_inverse,memory_report))
fresh={'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'agent':AGENT,'run':RUN,'scopePathsPreviouslyAbsent':[str(N7),str(O8)],'matchingProcesses':live,'task':'1221258390677659','journal':'1221268787134246','sourceAuthority':info(authority_path),'MacActions':0,'NativeActions':0}
planned={};chains=[];functionProof=[]
origController=N/'candidate/run_original_anytypecore_cohort.py'
oldch='bf0eedac2c50d5d75503c46a0ad8836dd8d1df27fd1a1222f9d9d5166cd55db8'
ct=rd(origController,oldch).decode();assert len(funcs(ct))==43 and funcs(ct)['allocated_owned_bytes']==sampler
controller=derivative(origController,N7/'candidate/run_original_anytypecore_cohort.py',[('candidate-r5','candidate-r6',3)])
CH=sha(controller.encode());assert funcs(controller)==funcs(ct)
original_supervisor=rd(D/'remote_supervisor.py','935c5898dd70b6e272e9dfb24c132c2b5996320ea4c20fbf5710721369275125').decode()
sf0,sf1=funcs(original_supervisor),funcs(memory_body)
assert len(sf0)==12 and set(sf0)==set(sf1) and [k for k in sf0 if sf0[k]!=sf1[k]]==['reconcile']
assert original_supervisor.replace(sf0['reconcile'],'<RECONCILE>')==memory_body.replace(sf1['reconcile'],'<RECONCILE>')
supervisor=derivative(D/'remote_supervisor.py',D8/'remote_supervisor.py',[(sf0['reconcile'],sf1['reconcile'],1),('candidate-r5','candidate-r6',None),(oldch,CH,1)],('reconcile',))
assert funcs(supervisor)['reconcile']==sf1['reconcile']
for k in sf0:
 if k!='reconcile':assert funcs(supervisor)[k]==sf0[k]
assert 'if r["wrapperKernelMaxRSSBytes"]>24*MIB:' in supervisor
bootstrap=derivative(D/'control_bootstrap.py',D8/'control_bootstrap.py',[('candidate-r5','candidate-r6',None),(oldch,CH,1)],('main',))
cancel=derivative(D/'cancel_native.py',D8/'cancel_native.py',[('candidate-r5','candidate-r6',None)])
closure=derivative(D/'read_native_closure.py',D8/'read_native_closure.py',[('candidate-r5','candidate-r6',None)])
SH,BH,CAH,CLH=map(lambda t:sha(t.encode()),(supervisor,bootstrap,cancel,closure))
oldnative=rd(D/'native-spec.json','3ba8d04c791e40d9d9096bd4b2bb75724429f557a211c42bdfa539b69b1cccaa').decode();oldns=json.loads(oldnative)
ns=json.loads(oldnative.replace('candidate-r5','candidate-r6'))
ns['controllerSHA256']=CH
assert ns['sourceReview']['newControllerReview']=='UNBOUND_ROOT_CORE40_CANDIDATE_R5_SOURCE_REVIEW'
ns['sourceReview']['newControllerReview']=MARK
peers=copy.deepcopy(oldns['peers'])
for p in peers:
 f=floor_by_agent[p['agent_id']]
 assert p['diskBytes']==f['diskMiB']*1024**2 and p['memoryBytes']==f['memoryMiB']*1024**2
 if p['label']=='pdf':
  assert p['agent_id']=='agent-8af61d3d52e94198b2d2a0e250635bbb' and (f['diskMiB'],f['memoryMiB'])==(160,256)
  p['note']='Current original PDF/Atomic source160/256 under Rootf55fdc54 after independently closed actual candidateR6. Ended futureNative forecast retired only; all physical archives, caches and historical owners remain protected.'
 elif p['label']=='research':
  assert p['agent_id']=='agent-30674a23edc04dc3b3771c6d255c64dd' and (f['diskMiB'],f['memoryMiB'])==(2624,2304)
  p['note']='Current original Research2624/2304 includes ONE HeadingR6 Native commitment under Rootf55fdc54. All physical archives and historical owners remain protected; no release inferred by this source binding.'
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
native=derivative(D/'native-spec.json',D8/'native-spec.json',[(oldnative,js(ns).decode(),1)])
NH=sha(native.encode())
oldlaunchjson=json.loads(rd(D/'launch-spec.template.json','5a1bef4c4fbe5b1adf1d6add18ba7a99a4aa67d81563fd64fd2fe5779bb64c64'))
historical={k:v for k,v in oldlaunchjson['reviewInputs'].items() if k not in ('controller','whole-new-outer-review')}
assert len(historical)==26
reviews=copy.deepcopy(oldlaunchjson['reviewInputs'])
reviews['controller']={'path':str(N7/'root-controller-source-review-r1.json'),'sha256':MARK}
reviews['whole-new-outer-review']={'path':str(O8/'root-whole-outer-source-review-r1.json'),'sha256':OMARK}
assert len(reviews)==28
for k,v in historical.items():assert reviews[k]==v
histrows=[]
for item in historical.values():
 b=rd(item['path'],item['sha256']);histrows.append(info(item['path'],b))
launcherold=rd(D/'gcp_launcher.template.py','930278f8f4b329b1fa0c0cbef01ec67029660ce8cd4b13ab9495d73dd3ce21ca').decode()
expected_line=next(x for x in launcherold.splitlines() if x.startswith('expected_reviews='))
launcher=derivative(D/'gcp_launcher.template.py',D8/'gcp_launcher.template.py',[
 ('anytypecore-four-fixture-cohort-preclaim/native-outer-r7-protoc-extraction-candidate/candidate','anytypecore-four-fixture-cohort-preclaim/native-outer-r8-supervisor-memory-lifetime/candidate',1),
 ('SOURCE_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-controller-r6-protoc-extraction-candidate"','SOURCE_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-controller-r7-supervisor-memory-lifetime"',1),
 ('candidate-r5','candidate-r6',None),(oldch,CH,1),
 ('3ba8d04c791e40d9d9096bd4b2bb75724429f557a211c42bdfa539b69b1cccaa',NH,1),
 ('935c5898dd70b6e272e9dfb24c132c2b5996320ea4c20fbf5710721369275125',SH,1),
 ('37927748d624311482e0f9e28b89b1179486d56388b92c2776cbe5c8f79c1203',BH,1),
 ('e60a65bbc763a738b9efda51259c97ab5e5b1f02059e8db2264357fd56032391',CAH,1),
 ('4a619679ce48062b653c258e8ba332a35c50c9c4a2188780d36e422d32824a89',CLH,1),
 (expected_line,'expected_reviews='+json.dumps(reviews,separators=(',',':'),sort_keys=True),1)])
LH=sha(launcher.encode());assert funcs(launcher)==funcs(launcherold) and len(funcs(launcher))==18
allocation=derivative(D/'root-allocation.template.json',D8/'root-allocation.template.json',[
 ('candidate-r5','candidate-r6',1),(oldch,CH,1),
 ('3ba8d04c791e40d9d9096bd4b2bb75724429f557a211c42bdfa539b69b1cccaa',NH,1),
 ('935c5898dd70b6e272e9dfb24c132c2b5996320ea4c20fbf5710721369275125',SH,1),
 ('UNBOUND_ROOT_CORE40_CANDIDATE_R5_SOURCE_REVIEW',MARK,1)])
AH=sha(allocation.encode());al=json.loads(allocation);assert al['authorized'] is False and al['candidateAuthorized'] is False
newls=copy.deepcopy(oldlaunchjson)
for k,v in list(newls.items()):
 if isinstance(v,str):newls[k]=v.replace(str(O),str(O8)).replace('candidate-r5','candidate-r6')
newls.update(controllerSHA256=CH,nativeSpecSHA256=NH,supervisorSHA256=SH,bootstrapSHA256=BH,cancelReaderSHA256=CAH,closureReaderSHA256=CLH,launcherSHA256=LH,allocationSHA256=AH,rootSourceReviewSHA256=MARK,reviewInputs=reviews,peers=peers)
assert newls['nativeAllocation'] is False and newls['candidateAuthorized'] is False and newls['rootAuthorizationReference']=='UNBOUND_SEPARATE_ROOT_NATIVE_GRANT'
assert newls['peers']==ns['peers']
oldbody=rd(D/'launch-spec.template.json').decode();newbody=js(newls).decode()
derivative(D/'launch-spec.template.json',D8/'launch-spec.template.json',[(oldbody,newbody,1)])
route=rd(D/'existing-ubuntu-mac1-route-r3.json','5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4')
planned[D8/'existing-ubuntu-mac1-route-r3.json']=route
inputrows=[]
for x in ns['inputs']:
 p=N/'inputs'/x['path'];b=rd(p,x['sha256']);assert len(b)==x['bytes']
 planned[N7/'inputs'/x['path']]=b;inputrows.append(info(p,b))
assert len(inputrows)==16 and sum(x['bytes'] for x in inputrows)==727866
assert len(inputrows[:15])==15 and sum(x['bytes'] for x in inputrows[:15])==722766
assert planned[N7/'inputs/qualified-baseline-disposition.json']==disposition_raw
for x in protected:assert info(x['path'])==x,x['path']
for p in planned:assert not os.path.lexists(p)
for p in (D8/'root-allocation.json',D8/'launch-spec.json',B/'anytypecore-cohort40-native-execution/core40-candidate-r6-20261208'):assert not os.path.lexists(p)
original_author=A/'create-original-candidate-r5-successor-source-r1.py'
original_author_body=rd(original_author,'47e01601800d331158f470456154fea398b745a3ef3d0d84bba85c444d638b76').decode()
current_author=Path(__file__);current_author_body=rd(current_author).decode()
assert funcs(original_author_body)==funcs(current_author_body) and len(funcs(current_author_body))==9
for text in (supervisor,bootstrap,launcher):
 assert oldch not in text and CH in text
assert 'CONTROLLER_SHA = "'+CH+'"' in supervisor
assert 'CONTROL_SHA="'+CH+'"' in bootstrap
assert 'CONTROLLER_SHA="'+CH+'"' in launcher
N7.mkdir(mode=0o700);O8.mkdir(mode=0o700)
written=[write(p,b) for p,b in planned.items()]
proof={'schema':'pinkha.core40.original-candidate-r6-supervisor-lifetime-successor-source/1','atUTC':fresh['atUTC'],'freshScope':fresh,'sourceAuthority':info(authority_path),'currentFloorAuthority':info(floor_path),'acceptedSamplerReview':info(sampler_review),'unchangedSampler':info(sampler_path),'memorySourceChange':info(memory_source),'memorySourceInverse':info(memory_inverse),'memorySourceReport':info(memory_report),'reusedActualGCPControls':info(memory_proof),'newRuntimeAuthorized':False,'MacActions':0,'NativeActions':0,'newProbeProcesses':0,'agent':AGENT,'run':RUN,'candidateSourceOnly':True,'candidateAuthorized':False,'actualCases':None,'outputs':written,'fullForwardReverseChains':chains,'functionGroups':functionProof,'protectedOriginals':protected,'historical26ReviewInputs':histrows,'reviewInputs':reviews,'currentReviews':'UNBOUND; exact current derivative Root acceptance and separate one-use grant required','actualBaselineDisposition':info(disposition,disposition_raw),'comparativeBaselineQualified':False,'baselineDispositionBoundForEligibilityOnly':True,'original16Inputs':inputrows,'original15InputBytes':722766,'original16InputBytes':727866,'original72FilesAnd40CasesUnchanged':True,'original3Pins1028Dependencies80AppPinsUnchanged':True,'allOwnedBudgetAndTimeoutFieldsUnchanged':True,'heldPeerFloorsCurrent':peers,'currentEngineSourceEnvelopeMiB':[64,256],'newEngineNativeBudgetGranted':False,'all43NativeFunctionsEqualExecutedR5':True,'allOther11SupervisorFunctionsUnchanged':True,'supervisorReconcileEqualsMeasured9bbSource':True,'original24MiBSupervisorGuardUnchanged':True,'postChangeMacMemoryPeak':None,'postChangeMacGuardPass':None,'allThreeExecutableControllerIdentityConsumersCurrent':True,'all18LauncherHelpersUnchanged':True,'allNineOriginalSourceAuthorHelpersUnchanged':True,'originalSourceAuthor':info(original_author),'currentSourceAuthor':info(current_author),'actualAllocationAndExecutionPathsAbsent':True,'physicalFailureCachePreserved':True,'priorActualNative40PassRetained':True,'priorActualSupervisorExit1Retained':True,'futureMacPathsNotObservedByThisSourceWork':True,'futureMacPaths':{'control':ns['control'],'work':ns['work'],'attempt':ns['attempt'],'nativeLease':'/Users/m1/.local/state/mac-storage/leases/pinkha-next-anytypecore-cohort40-255b921a-'+ns['attempt']+'.json'},'outputHashes':{'controller':CH,'spec':NH,'supervisor':SH,'bootstrap':BH,'cancel':CAH,'closure':CLH,'launcher':LH,'allocationTemplate':AH,'launchTemplate':sha(newbody.encode())}}
for x in protected:assert info(x['path'])==x
freeze=write(N7/'complete-original-candidate-r6-source-freeze-r1.json',js(proof))
summary={k:proof[k] for k in ('schema','atUTC','sourceAuthority','currentFloorAuthority','acceptedSamplerReview','unchangedSampler','memorySourceChange','memorySourceInverse','memorySourceReport','reusedActualGCPControls','newRuntimeAuthorized','MacActions','NativeActions','newProbeProcesses','agent','run','candidateSourceOnly','candidateAuthorized','actualCases','currentReviews','actualBaselineDisposition','comparativeBaselineQualified','baselineDispositionBoundForEligibilityOnly','original15InputBytes','original16InputBytes','original72FilesAnd40CasesUnchanged','original3Pins1028Dependencies80AppPinsUnchanged','allOwnedBudgetAndTimeoutFieldsUnchanged','all43NativeFunctionsEqualExecutedR5','allOther11SupervisorFunctionsUnchanged','supervisorReconcileEqualsMeasured9bbSource','original24MiBSupervisorGuardUnchanged','postChangeMacMemoryPeak','postChangeMacGuardPass','allThreeExecutableControllerIdentityConsumersCurrent','all18LauncherHelpersUnchanged','allNineOriginalSourceAuthorHelpersUnchanged','actualAllocationAndExecutionPathsAbsent','physicalFailureCachePreserved','priorActualNative40PassRetained','priorActualSupervisorExit1Retained','futureMacPathsNotObservedByThisSourceWork','heldPeerFloorsCurrent','currentEngineSourceEnvelopeMiB','newEngineNativeBudgetGranted','futureMacPaths','outputHashes')}
summary.update(freeze=freeze,outputFileCount=len(written),outputBytes=sum(x['bytes'] for x in written),fullInverses=len(chains),protectedCount=len(protected),historicalReviewCount=26,currentReviewCount=2)
delivery=write(N7/'SOURCE_PROPOSAL.json',js(summary))
print(json.dumps({'freeze':freeze,'proposal':delivery,'outputs':len(written),'outputBytes':sum(x['bytes'] for x in written),'fullInverses':len(chains),'protected':len(protected),'functionGroups':[{k:v for k,v in x.items() if k not in ('unchangedFunctionHashes',)} for x in functionProof],'hashes':proof['outputHashes']}))
