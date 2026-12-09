import pathlib,json,hashlib,ast,copy,re,datetime
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
P=B/'pdf-shared-documents-core18-native-preparation-r1'
E=B/'pdf-docx-original-property-order-native-preparation-r1'
G=E/'git-inputs-r1'
helper=B/'pdf-original-callout-native10-preparation-r1/author-original-source-stage-r1.py'
ht=ast.parse(helper.read_text())
exec(compile(ast.Module(body=[n for n in ht.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))],type_ignores=[]),'original-indexed-author-helpers','exec'))
nh=B/'pdf-original-callout-native10-preparation-r1/author-original-native-controls-r2.py'
nt=ast.parse(nh.read_text())
exec(compile(ast.Module(body=[n for n in ast.walk(nt) if isinstance(n,ast.FunctionDef) and n.name in ['remember','walkInputs','setv']],type_ignores=[]),'original-native-input-helpers','exec'))
AGENT='agent-8af61d3d52e94198b2d2a0e250635bbb';RUN='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
ROLE=B/'current-native-role-dispositions-20261208-0724-r1/root-current-source-role-after-bookmark15-r6-qualified-r1.json'
assert desc(ROLE)['sha256']=='3a7e0cc00d515a39fff3a116dd54394b3f1f6b44db607bdcf36e3d2c710f3781'
parentRunner=P/'native-bound-r3/run-shared-documents-core18-mac1-cold-r1.py'
parentSpec=P/'native-bound-r3/native-spec-shared-documents-core18-cold-r1.json'
parentRemote=P/'native-transport-bound-r3/shared-documents-core18-native-remote-dispatch-r1.py'
parentLauncher=P/'native-transport-bound-r3/launch-shared-documents-core18-native-r1.py'
parents=[parentRunner,parentSpec,parentRemote,parentLauncher]
hashes=['b049cc0a87117bf6297cf08b5ac0a5f503b6e13c13cda58b8c6fa8e40b2f1603e','82bf0c3e908d1246a5bc966b2c3a8cf56dbf7aa1f00854ad62cc793d1b5d273c','ea5b6122131916185bdf04e8e0f6a7c8a778f992d136f1f9dca97927820be210','f0e5ccb0749fa1c311ec5db845412e0203b8c711ee6162a9d13a29ef5ecc1d4b']
hashes[0]='b049cc0a87117bf6297cf08b5ac0a5f503b6e13c13da58b8c6fa8e40b2f1603e'
for p,h in zip(parents,hashes):assert desc(p)['sha256']==h
oldSpec=json.loads(parentSpec.read_bytes())
originalInputs={}
for p in parents+[ROLE,helper,nh,E/'root-message-original-source-allocation-r1.json',E/'whole-original-docx20-source-stage-inverse-r1.json']:remember(p)
walkInputs(oldSpec)
peerRoot=B/'research-docx-property-order-source-peer-r1'
sourcePeer=peerRoot/'independent-original-docx-property-order-source-review-r1.json'
sourceMechanical=peerRoot/'complete-original-source-and-schema-mechanical-review-r1.json'
productEntry=B/'pdf-docx-original-property-order-read-r1/source-r1/source-review-entry-r1.json'
goldenAuthority=B/'root-source-question-study-original-peer-r1/root-one-original-callout-golden-literal-handoff-r1.json'
fragmentPath=P/'parser-r3-observed-shared18-boundary/strict-original-interleaving-fragment-r3.py'
fragment=fragmentPath.read_text()
assert desc(fragmentPath)['sha256']=='db0dee09dfaef07308646a66205b943877ca7555e767d32aae06e422b0b26b36'
oldFragmentPath=pathlib.Path(oldSpec['originalStrictParserSourceChange']['fragment']['path'])
oldFragment=oldFragmentPath.read_text();assert oldFragment.rstrip('\n') in parentRunner.read_text()
parserAcceptance=B/'root-shared18-parser-and-actual-log-reconciliation-r1/root-original-shared18-source-peer-and-actual-log-reconciliation-r1.json'
terminalHistory=B/'root-shared18-actual-terminal-disposition-r1/root-complete-original-shared18-failure-terminal-disposition-r1.json'
for p in [sourcePeer,sourceMechanical,productEntry,goldenAuthority,fragmentPath,oldFragmentPath,parserAcceptance,terminalHistory]:remember(p)
calloutParent=B/'pdf-original-callout-native10-preparation-r1/candidate/native-bound-r1/run-callout10-candidate-mac1-cold-r1.py'
remember(calloutParent)
calloutText=calloutParent.read_text()
artifact=calloutText[calloutText.index('nativeEnvironment=dict(coldEnvironment)'):calloutText.index('\nwith (evidence/"swift-test.log").open("w") as log:',calloutText.index('nativeEnvironment=dict(coldEnvironment)'))]
assert 'PINKHA_CALLOUT_ARTIFACTS' in artifact
pending=[];phaseProofs=[]
def proposed(a,p,parse=True):
 if parse:ast.parse(a.text)
 replay=a.original
 for op in a.ops:
  i=op['offset'];assert replay[i:i+len(op['old'])]==op['old']
  replay=replay[:i]+op['new']+replay[i+len(op['old']):]
 assert replay==a.text
 for op in reversed(a.ops):
  i=op['offset'];assert replay[i:i+len(op['new'])]==op['new']
  replay=replay[:i]+op['old']+replay[i+len(op['new']):]
 assert replay==a.original and not p.exists()
 raw=a.text.encode()
 d={'path':str(p),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
 pending.append((a,p,parse,d))
 return {'original':desc(a.parent),'candidate':d,'operations':a.ops,'wholeForwardEqual':True,'wholeInverseEqual':True}
phases={'baseline':'49030cddaa025a06b8bdab859d8b47a6a1a24708','candidate':'b27db2a5a0d45ee0822afc4ec23538b638730b0b'}
for phase,source in phases.items():
 label='docx-property-order20-'+phase
 N=E/phase/'native-template-r1';T=E/phase/'native-transport-template-r1'
 assert not N.exists() and not T.exists()
 mp=G/(phase+'-original-full-package-git-map-r1.json');mapping=json.loads(mp.read_bytes())
 mm=G/(phase+'-original-docx20-method-map-r1.json');methodMap=json.loads(mm.read_bytes())
 sp=E/phase/'source-stage-template-r1/source-stage-profile-r1.json';stage=json.loads(sp.read_bytes())
 assert mapping['totalTrackedInputs']==304 and mapping['wholePackageBlobs']==301 and methodMap['count']==20
 for p in [mp,mm,sp,G/'complete-six-original-docx-contracts-r1.json',G/'complete-original-two-phase-package-input-map-proof-r1.json']:remember(p)
 for p in (G/phase).rglob('*'):
  if p.is_file():remember(p)
 work='/Users/m1/builds/pinkha-next-255b921a/'+label;nativeRoot=work+'-native'
 phasePath=nativeRoot+'/mac1-'+label+'-cold-r1';controlPath=nativeRoot+'/'+label+'-cold-r1-control-inputs';pre=work+'-preclaim'
 grant='UNBOUND_ORIGINAL_DOCX20_'+phase.upper()+'_NATIVE_GRANT'
 stageBindings={'freeze':{'path':pre+'/native-source-freeze-r1.json','bytes':'UNBOUND','sha256':'UNBOUND'},'receipt':{'path':pre+'/source-full-package-freeze-r1.json','bytes':'UNBOUND','sha256':'UNBOUND'},'closure':{'path':pre+'/source-full-package-freeze-r1-independent-closure.json','bytes':'UNBOUND','sha256':'UNBOUND'},'children':'UNBOUND','observations':'UNBOUND','closureChildrenField':'UNBOUND'}
 apps=['Anytype/Sources/Pinkha/Authoring/Native/PinkhaNativeExportSnapshot.swift','Anytype/Sources/Pinkha/Authoring/Native/PinkhaNativeExportTextColor.swift','Anytype/Sources/Pinkha/Authoring/Native/PinkhaNativeImageExportCapture.swift']
 a=Derivative(parentRunner);lines=a.original.splitlines()
 find=lambda start:next(x for x in lines if x.startswith(start))
 a.replace(find('COLD_GRANT_SHA256='),'COLD_GRANT_SHA256='+json.dumps(grant),1)
 a.replace(find('SOURCE_STAGE_BINDINGS='),'SOURCE_STAGE_BINDINGS='+repr(stageBindings),1)
 a.replace(find('source='),'source='+json.dumps(source),1)
 a.replace(find('apps='),'apps=[root/name for name in '+json.dumps(apps)+']',1)
 a.replace('shared-documents-core18',label)
 a.replace('sourceStage["sourceCount"]==302 and sourceStage["sourceBytes"]==3670768','sourceStage["sourceCount"]==304 and sourceStage["sourceBytes"]=='+str(mapping['totalLiteralBytes']),1)
 a.replace('sourceFreeze["sourceCount"]==len(sourceFreeze["sourceGitBindings"])==302 and sourceFreeze["sourceBytes"]==3670768','sourceFreeze["sourceCount"]==len(sourceFreeze["sourceGitBindings"])==304 and sourceFreeze["sourceBytes"]=='+str(mapping['totalLiteralBytes']),1)
 a.replace('assert len(before)==int("302")','assert len(before)==int("304")',1)
 oldPaths=[
 'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchSharedDocuments.swift',
 'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSharedDocumentsTests.swift',
 'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSharedDocumentsRetryTests.swift']
 newPaths=['Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDOCXExport.swift',*[r['repoPath'] for r in methodMap['fixtures']]]
 for oldPath,newPath in zip(oldPaths,newPaths):
  old=next(x for x in lines if x.startswith('assert before['+json.dumps(oldPath)+']'))
  a.replace(old,'assert before['+json.dumps(newPath)+']["sha256"]=='+json.dumps(stage['scope'][newPath]['sha256']),1)
 a.replace(r'\bPinkhaResearchSharedDocuments(?:Retry)?Tests\b',r'\bPinkhaDOCX(?:CalloutExport|PropertyOrdering)Tests\b',1)
 for name in ['startedNames=','passedNames=']:
  old=find(name)
  a.replace(old,old.replace('(PinkhaResearchSharedDocuments(?:Retry)?Tests)','(PinkhaDOCX(?:CalloutExport|PropertyOrdering)Tests)'),1)
 tests=[(x['className'],x['repoPath'].removeprefix('Modules/PinkhaKit/'),len(x['methods'])) for x in methodMap['fixtures']]
 a.replace(find('testFiles='),'testFiles='+repr(tests),1)
 a.replace('assert len(expectedNames)==len(set(expectedNames))==18','assert len(expectedNames)==len(set(expectedNames))==20',1)
 a.replace('"Executed 18 tests, with 0 failures"','"Executed 20 tests, with 0 failures"',1)
 a.replace('Original full PinkhaKit Core18','Original full PinkhaKit DOCX20')
 a.replace('"original-cold-native18"','"original-cold-docx20"',1)
 # Exact whole-package cardinalities in the original copy helper, not a reduced subset.
 a.replace('assert len(package_rows)==299 and len(before)==302','assert len(package_rows)==301 and len(before)==304',1)
 a.replace('receipt["coldOriginalPackage"]={"originalInputs":299,','receipt["coldOriginalPackage"]={"originalInputs":301,',1)
 a.replace(oldFragment.rstrip('\n'),fragment.rstrip('\n'),1)
 a.replace('nativeEnvironment=coldEnvironment',artifact,1)
 oldDispatch=next(x for x in lines if '"dispatchNote":' in x)
 a.replace(oldDispatch,'   "dispatchNote":"Original DOCX20 '+phase+': all ten unchanged property-ordering methods and all ten original Callout methods with the exact Root09ec golden literal. The complete original package, values, color/copy/full-document and provenance assertions remain intact. Baseline outcome is observed, never assumed PASS; candidate requires the original complete strict gate.",',1)
 oldPrior=next(x for x in lines if '"priorAttempt":"Fresh SharedDocuments' in x)
 a.replace(oldPrior,'    "priorAttempt":"Fresh DOCX20 '+phase+' namespace derived from the same owner original Core18 cold mechanism. All old stage/native grants and intents are consumed and remain immutable. No warm cache, historical source or ownership is reused or released."}',1)
 a.replace(find('receipt["appGrammarNote"]'),'receipt["appGrammarNote"]="Three unchanged original export capture consumers receive syntax parsing only. No App typecheck, actual capture/provider, Word rendering, PDF, mounted UI, device or TestFlight acceptance is inferred."',1)
 a.replace(find('receipt["qualificationBoundary"]'),'receipt["qualificationBoundary"]="Exactly20 genuine original DOCX methods in two complete identical baseline/candidate fixtures. New ordering10 and original Callout10 preserve all source/color/copy/full-document assertions. This '+phase+' outcome is not presumed; source, command, exact counters, original budgets and closure/custody gates remain authoritative. App/provider/Word/PDF/device gates remain separate."',1)
 reviewRows=[{'reviewer':'/root/research_workspace','source':phases['candidate'],'result':'SOURCE_CLEAR_PENDING_ORIGINAL_DOCX_AND_APP_WORD_ACCEPTANCE','proofSHA256':desc(sourcePeer)['sha256']},{'reviewer':'/root/research_workspace','source':phases['candidate'],'result':'FULL_ORIGINAL_SOURCE_SCHEMA_AND_GOLDEN_INVERSES','proofSHA256':desc(sourceMechanical)['sha256']}]
 a.replace(find('receipt["sourceReviews"]'),'receipt["sourceReviews"]='+json.dumps(reviewRows,separators=(',',':')),1)
 oldPeer=next(x for x in lines if '(evidence/"peer-budget-closure-bindings.json").write_text' in x)
 a.replace(oldPeer,'(evidence/"peer-budget-closure-bindings.json").write_text(json.dumps({"proofs":peerClosureProofs,"scope":"Historical completed Space baseline and custody only. Current3a7e source role binds Root256/256 Engine64/256 Research64/256 PDF160/256, Native0. Every future Native allocation needs its own exact current-role binding; live foreign leases remain accounted. No owner/UI/workspace release."},indent=2,sort_keys=True))',1)
 peers=[
 {'owner':'Root source256/256 under3a7e0cc0; Native0','disk':256*1024**2,'memory':256*1024**2,'processes':2,'agent':'agent-47d24eb4e77347f6a89ad79ed46edd17'},
 {'owner':'Engine source64/256 under3a7e0cc0; Native0; all physical originals retained','disk':64*1024**2,'memory':256*1024**2,'processes':4,'agent':'agent-e5f3e53795564c35a8d9e0db3f7368b4'},
 {'owner':'Own PDF source160/256 under3a7e0cc0; proposed Native2560/2048 is UNBOUND and unallocated','disk':160*1024**2,'memory':256*1024**2,'processes':4,'agent':AGENT},
 {'owner':'Research source64/256 under3a7e0cc0; Native0 and original product/cache ownership retained','disk':64*1024**2,'memory':256*1024**2,'processes':2,'agent':'agent-30674a23edc04dc3b3771c6d255c64dd'}]
 oldAnnounced=a.original[a.original.index('announced=[\n'):a.original.index('\npendingDisk=0;pendingMemory=0',a.original.index('announced=[\n'))]
 newAnnounced='announced=[\'+'.replace("\\'+",'\n') if False else 'announced=[\n'+',\n'.join(' '+repr({k:v for k,v in row.items() if k!='agent'})[:-1]+',"matches":peer_matches('+repr(row['agent'])+')}' for row in peers)+'\n]'
 a.replace(oldAnnounced,newAnnounced,1)
 oldAuthority=next(x for x in lines if '"authority":"UNBOUND original SharedDocuments Core18' in x)
 a.replace(oldAuthority,'     "authority":"UNBOUND original DOCX20 '+phase+' source proposal. Current3a7e '+desc(ROLE)['sha256']+' is source-only; proposed Native2560/2048 is not allocated. Separate exact Root source-stage acceptance and one-use Native allocation are mandatory. All original live canonical, foreign/unknown-owner, OS and strict resource gates are unchanged."}',1)
 oldFns=functions(a.original);newFns=functions(a.text)
 assert len(oldFns)==len(newFns)==35 and set(oldFns)==set(newFns)
 changed={name for name in oldFns if oldFns[name]!=newFns[name]}
 assert changed=={'exception_hook','launch_owned','cold_allocated_snapshot','cold_materialize_original_package'},changed
 for name in changed-{'cold_materialize_original_package'}:
  assert newFns[name].replace('Original full PinkhaKit DOCX20','Original full PinkhaKit Core18')==oldFns[name],name
 assert newFns['cold_materialize_original_package'].replace('len(package_rows)==301 and len(before)==304','len(package_rows)==299 and len(before)==302').replace('"originalInputs":301','"originalInputs":299')==oldFns['cold_materialize_original_package']
 assert a.text.count(fragment.rstrip('\n'))==1 and 'source="9585573' not in a.text
 rc=proposed(a,N/('run-'+label+'-mac1-cold-r1.py'))
 spec=copy.deepcopy(oldSpec);history={}
 setv('schema','pinkha-original-docx20-cold-source-proposal/1')
 setv('source',source);setv('phase','mac1-'+label+'-cold-r1');setv('workspace',work)
 setv('sourceCount',304);setv('executionAllowed',False);setv('reviewStateAtFreeze','UNBOUND_SOURCE_PROPOSAL_NOT_RUN')
 setv('runner',rc['candidate'])
 setv('command',[x.replace('shared-documents-core18',label).replace(r'\bPinkhaResearchSharedDocuments(?:Retry)?Tests\b',r'\bPinkhaDOCX(?:CalloutExport|PropertyOrdering)Tests\b') for x in oldSpec['command']])
 setv('resolveCommand',[x.replace('shared-documents-core18',label) for x in oldSpec['resolveCommand']])
 setv('grammar',apps);setv('sourceClass',r'\bPinkhaDOCX(?:CalloutExport|PropertyOrdering)Tests\b');setv('sourceClasses',[x['className'] for x in methodMap['fixtures']]);setv('expectedMethods',methodMap['methods'])
 setv('scopedSource',{n:{'size':v['bytes'],'sha256':v['sha256'],'gitBlob':v['gitBlob']} for n,v in stage['scope'].items()})
 setv('frozenSource',{**stageBindings['freeze'],'count':304,'sourceBytes':mapping['totalLiteralBytes']})
 setv('qualifiedSourceStage',{'status':'UNBOUND','source':source,'sourceCount':304,'sourceBytes':mapping['totalLiteralBytes'],'contracts':6,'parentPointers':4,'native':0,'sourcePrepared':False,'allOwnedChildrenClosed':'NOT_OBSERVED','children':'UNBOUND','currentObservations':'UNBOUND','closureChildrenField':'UNBOUND','receipt':stageBindings['receipt'],'independentClosure':stageBindings['closure'],'physicalSourceFreeze':stageBindings['freeze'],'sourceProposal':desc(E/'whole-original-docx20-source-stage-inverse-r1.json'),'rootAcceptance':'UNBOUND'})
 setv('originalSupplementalContracts',{'count':6,'ref':source,'custodyManifest':pre+'/native-source-freeze-r1.json','freshPreAndPostRegularBytesAndModesRequired':True,'bindings':{n:{**v,'path':pre+'/original-contracts-r1/'+n} for n,v in stage['contracts'].items()}})
 setv('coldGrant',{'state':'UNBOUND','literal':grant,'expectedPath':controlPath+'/root-one-'+label+'-native-allocation-r1.json','beforeAnyMutation':False,'oneDistinctAttemptOnly':True,'unboundLiteralBeforeAnyMutation':True,'boundActualGrantAfterEmptyOwnPhaseMkdir':True,'source':{'path':str(N/('root-one-'+label+'-native-allocation-r1.json')),'bytes':'UNBOUND','sha256':'UNBOUND'}})
 setv('newPrivatePaths',{k:v.replace('shared-documents-core18',label) if isinstance(v,str) else v for k,v in oldSpec['newPrivatePaths'].items()})
 setv('originalDependencyGitMap',{**oldSpec['originalDependencyGitMap'],'stagedPath':controlPath+'/original-fc4-git-inputs.json'})
 setv('coldWholeOriginalPackage',{**oldSpec['coldWholeOriginalPackage'],'originalPackageInputs':301,'sourceTotal':304})
 setv('sourceAllocation',{'task':'1221303547326484','sourceControlOperator':AGENT,'productOwner':AGENT,'sourcePreparationAuthority':desc(E/'root-message-original-source-allocation-r1.json'),'sourceStageAuthority':'UNBOUND','originalPostStageReadAuthority':'UNBOUND','rootSourceAcceptance':'UNBOUND','nativeGrant':'UNBOUND','currentRoleAuthority':desc(ROLE),'currentSourceOnlyAuthority':desc(ROLE)})
 setv('sourceReviews',[desc(sourcePeer),desc(sourceMechanical),desc(productEntry),desc(goldenAuthority)])
 for key in ['currentRoleForecastAuthority','currentPDFForecastAuthority','currentContinuingBaselineHoldAuthority']:setv(key,desc(ROLE))
 setv('currentQualifiedRootObserved',{'sourceBase':'83eac610282470663ef9ae493070ee4576f07d49','currentReadEvidence':desc(E/'fresh-original-task-r1.private.json'),'atExecution':'UNBOUND','observationBoundary':'Actual fixed baseline/candidate complete Git maps and current source role are bound; no current Mac source/parent/resource observation or stage has been performed.'})
 setv('currentSourceOnlyForecast',{'diskBytes':160*1024**2,'memoryBytes':256*1024**2,'native':0})
 setv('peerForecasts',[{k:v for k,v in x.items() if k not in ('agent','processes')}|{'agent_id':x['agent']} for x in peers])
 setv('originalMethodMap',desc(mm));setv('originalFullPackageMap',desc(mp));setv('originalFullPackageProof',desc(G/'complete-original-two-phase-package-input-map-proof-r1.json'))
 setv('qualificationBoundary','Original DOCX20 '+phase+': both exact genuine fixtures and whole301-file package plus3 original capture grammar inputs. App capture/provider, Word rendering, PDF/full-document visual/device/TestFlight gates remain separate.')
 setv('candidateBaselineQualification',{'requiredForCandidate':True,'state':'UNBOUND_ACTUAL_BASELINE_QUALIFICATION' if phase=='candidate' else 'BASELINE_OUTCOME_NOT_RUN','baselineSource':phases['baseline'],'candidateSource':phases['candidate'],'sameFixtureMethods':20,'sameCompleteFixtureBodies':methodMap['fixtures'],'expectedBaselinePass':None,'expectedBaselineFailureCount':None,'actualBaselineDisposition':'UNBOUND','rootGoldenAuthority':desc(goldenAuthority),'requirement':'Preserve actual baseline named outcomes and all original gates. Candidate allocation follows separate Root qualification; do not invent a PASS or failure count.'})
 setv('actualFailedBaselineIntakePendingRootQualification',{'state':'NOT_RUN','actual':'UNBOUND','historicalCore18ReceiptPreserved':desc(terminalHistory)})
 setv('originalCalloutArtifactEnvironment',{'applicable':True,'exactOriginalEnvironmentRestored':True,'originalController':desc(calloutParent),'variable':'PINKHA_CALLOUT_ARTIFACTS','path':phasePath+'/callout-xml-artifacts','sourceDeclaredSets':['hebrew-styled','table-and-note','long-document','no-callout'],'fixtureUnchanged':True,'actualContents':'NOT_RUN_FULL_CUSTODY_REQUIRED'})
 setv('newControllerChanges',['Exact original baseline49030 or candidateb27; all301 package files plus3 original export App consumers and6 canonical contracts.','All20 genuine fixture methods unchanged and identical across profiles; same Root09ec golden literal.','Fresh unique source/work/control/cache/lease namespaces and unbound grants; no original evidence mutation.','31/35 Native functions byte-exact; three Core18-to-DOCX20 labels only and original copy-helper exact301/304 cardinalities. No control-flow, resource or deadline relaxation.','Accepted strict parser db0dee09 replaces only the complete prior bca1103a region; full raw bytes and exact counters/predicate retained.','Restore the exact original Callout XML artifact environment for its unchanged fixture; no source/test replacement.','Current3a7e source-only snapshot; all actual source-stage/Native/execution roles must be bound separately.'])
 setv('pendingConditions',['Independent exact source review and normal classified-safe publication/full readback.','Fresh original parent307b/pin43761/policies/ownership/canonical resource checks and separate Root source-stage grant.','ONE original source stage and complete original post-stage source/child/controller/lock reader; bind actual full bytes without replay.','Separate exact current Root Native role/grant, original create-only25-file controls and full independent readback.','Fresh original admission and one original command; preserve every actual failure and ambiguity without automatic retry.','Baseline result qualified truthfully for comparison; candidate exact20 outcomes/zero suite plus original custody, budgets and closures.'])
 setv('orderedExecutionAuthority',['SOURCE_ONLY_NO_EXECUTION_AUTHORITY','Source stage and original full source reader require separately bound exact authority.','Native requires accepted actual source and current allocation, materialization/readback and live canonical admission.','Necessary original terminal/custody mechanism preserves actual selected originals and closure; full archive and product App/Word gates are separate.'])
 setv('attemptNumberScope','First unexecuted original DOCX20 '+phase+' source proposal. Every previous original stage/Native authority and intent remains consumed.')
 setv('currentRoleScope','Current3a7e source-only Root256/256 Engine64/256 Research64/256 PDF160/256 MiB, team544/1024. Native0 on both hosts. Future2560/2048 is proposed only.')
 setv('lifecycleInverse',{'originalFunctions':35,'originalFunctionsByteExact':31,'exactRuntimeLabelOnlyFunctions':['cold_allocated_snapshot','exception_hook','launch_owned'],'exactCurrentPackageCardinalityOnlyFunction':'cold_materialize_original_package','newHelperCount':0,'wholeDirectParentInverseExact':True,'nativeExecution':'NOT_RUN'})
 setv('originalStrictParserSourceChange',{'fragment':desc(fragmentPath),'wholeInverse':desc(P/'parser-r3-observed-shared18-boundary/whole-original-shared18-warning-profile-source-inverse-r1.json'),'rootAcceptance':desc(parserAcceptance),'rawPreserved':True,'strictCountersUnchangedExceptSelected20':True,'exactCompleteFragmentByteIdentical':True,'onlyOriginalThreeProfiles':True,'historicalSharedRecordCannotQualifyDOCXSelectedMethods':True,'newControlSuite':'NOT_RUN; accepted original controls reused unchanged'})
 setv('candidateParserIndependentPeer',desc(parserAcceptance))
 setv('routeSelection',{'sourceProposedHost':'scaleway-mac','mac1OriginalColdRouteProvenance':desc(parentRunner),'mac2CurrentParentAndHarnessOwnership':'NOT_ESTABLISHED','actualRouterAndHostRead':'NOT_RUN','noWarmOwnershipInference':True})
 spec['historicalReplacedCurrentCore18Bindings']=history
 spec['historicalOriginalCore18SourceSpec']=desc(parentSpec)
 spec['historicalActualCore18TerminalDisposition']=desc(terminalHistory)
 specText=json.dumps(spec,sort_keys=True,indent=2,ensure_ascii=False)+'\n'
 sd=Derivative(parentSpec);sd.replace(sd.original,specText,1);sc=proposed(sd,N/('native-spec-'+label+'-cold-r1.json'),False)
 remote=Derivative(parentRemote)
 remote.replace('e6ec8a13cf6846aec4fe5a557eb2358d81841d8df8aff8b5f6eea5f3009cc669',grant,1)
 remote.replace('shared-documents-core18',label)
 remote.replace(hashes[0],rc['candidate']['sha256'],2);remote.replace(hashes[1],sc['candidate']['sha256'],2)
 remote.replace('9585573de71ff804c0f8ac39e442761c23e2340a',source,1)
 dc=proposed(remote,T/(label+'-native-remote-dispatch-r1.py'))
 launcher=Derivative(parentLauncher)
 launcher.replace('e6ec8a13cf6846aec4fe5a557eb2358d81841d8df8aff8b5f6eea5f3009cc669',grant,1)
 launcher.replace(str(parentLauncher.parent),str(T),1);launcher.replace('shared-documents-core18',label)
 launcher.replace(hashes[2],dc['candidate']['sha256'],1);launcher.replace('9585573de71ff804c0f8ac39e442761c23e2340a',source,1)
 assert functions(launcher.original)==functions(launcher.text) and len(functions(launcher.text))==4
 lc=proposed(launcher,T/('launch-'+label+'-native-r1.py'))
 phaseProofs.append({'phase':phase,'source':source,'chains':[rc,sc,dc,lc],'functionGroups':[{'kind':'Native','count':35,'byteExact31':sorted(set(oldFns)-changed),'labelOnly3':sorted(changed-{'cold_materialize_original_package'}),'cardinalityOnly1':'cold_materialize_original_package','controlFlowBudgetsDeadlinesUnchanged':True},{'kind':'outer','count':4,'names':sorted(functions(launcher.text)),'allBodiesByteExact':True}],'methods':desc(mm),'profile':{'runner':rc['candidate'],'spec':sc['candidate'],'remoteDispatch':dc['candidate'],'launcher':lc['candidate'],'sourceStage':desc(sp),'stageGrant':'UNBOUND','nativeGrant':'UNBOUND','actualSource':'UNBOUND'}})
for p,d in originalInputs.items():assert desc(pathlib.Path(p))==d,p
for a,p,parse,d in pending:assert a.write(p,parse)['candidate']==d
proofFiles=[]
for phaseProof in phaseProofs:
 proof={**phaseProof,'schema':'pinkha-original-docx20-native-whole-inverses/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourceOwner':AGENT,'run':RUN,'protectedOriginals':list(originalInputs.values()),'allOriginalBodiesUnchanged':True,'strictParserFragment':desc(fragmentPath),'noMacStageNative':True}
 proofFiles.append(dump(E/phaseProof['phase']/'whole-original-docx20-native-inverse-r1.json',proof))
summary=dump(E/'complete-original-docx20-native-source-derivation-r1.json',{'schema':'pinkha-original-docx20-complete-native-source-derivation/1','phases':[{'phase':p['phase'],'source':p['source'],'profile':p['profile'],'functionGroups':p['functionGroups']} for p in phaseProofs],'fullWholeInverseProofs':proofFiles,'protectedOriginals':len(originalInputs),'protectedBytes':sum(x['bytes'] for x in originalInputs.values()),'allActualExecutionBindings':'UNBOUND','Native':False})
print(json.dumps({'summary':summary,'inverses':proofFiles,'profiles':[p['profile'] for p in phaseProofs],'protectedOriginals':len(originalInputs),'protectedBytes':sum(x['bytes'] for x in originalInputs.values()),'Native':False}))
