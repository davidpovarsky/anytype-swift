import pathlib,json,hashlib,ast,copy,re,datetime
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
P=B/'pdf-original-callout-native10-preparation-r1'
C=P/'candidate'
E=B/'pdf-shared-documents-core18-native-preparation-r1'
G=E/'git-inputs-r1'
helperTree=ast.parse((P/'author-original-source-stage-r1.py').read_text())
exec(compile(ast.Module(body=[n for n in helperTree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))],type_ignores=[]),'original-indexed-author-helpers','exec'))
nativeAuthorTree=ast.parse((P/'author-original-native-controls-r2.py').read_text())
exec(compile(ast.Module(body=[n for n in ast.walk(nativeAuthorTree) if isinstance(n,ast.FunctionDef) and n.name in ['remember','walkInputs','setv']],type_ignores=[]),'original-native-author-input-and-binding-helpers','exec'))
AGENT='agent-8af61d3d52e94198b2d2a0e250635bbb'
RUN='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
SOURCE='9585573de71ff804c0f8ac39e442761c23e2340a'
LABEL='shared-documents-core18'
ROLE=B/'current-native-role-dispositions-20261208-0724-r1/root-current-source-only-role-floor-after-bookmark-r3-callout-candidate-r1.json'
assert desc(ROLE)['sha256']=='f97c625809d973d9781a3a81f3d746fc1459a5955cb9b66b3b918b5fe235c21e'
parentRunner=C/'native-bound-r1/run-callout10-candidate-mac1-cold-r1.py'
parentSpec=C/'native-bound-r1/native-spec-callout10-candidate-cold-r1.json'
parentRemote=C/'native-transport-bound-r1/callout10-candidate-native-remote-dispatch-r1.py'
parentLauncher=C/'native-transport-bound-r1/launch-callout10-candidate-native-r1.py'
parentHashes=['67905ddc2f42c8f155c8faf04d6044d48c5337b3335b80e084c02e5eb3a31478','10a92281df8708d94a1c742fb402f472bf818cd81ac06c434f380c47cebf9662','292fbab5fedcf328d49235c9f962fe8dae3d76a9c004f9f53d2621c6a8c39532','b055068c902b52844a828a1df3beadae19bd6aaa79a3c62d4def390c019102e7']
# Exact complete parent identity; no inherited original phase is executed.
parentHashes[0]='67905ddc2f42c8f155c8faf04d6044d48c5337b3335f80e084c02e5eb3a31478'
for p,h in zip([parentRunner,parentSpec,parentRemote,parentLauncher],parentHashes):assert desc(p)['sha256']==h
oldSpec=json.loads(parentSpec.read_bytes())
originalInputs={}
for p in [parentRunner,parentSpec,parentRemote,parentLauncher,ROLE,P/'author-original-source-stage-r1.py',P/'author-original-native-controls-r2.py']:
 remember(p)
walkInputs(oldSpec)
stageProfilePath=E/'source-stage-template-r1/source-stage-profile-r1.json'
stageProfile=json.loads(stageProfilePath.read_bytes())
stageProof=E/'whole-original-shared18-source-stage-inverse-r1.json'
mappingPath=G/'candidate-original-full-package-git-map-r1.json'
mapping=json.loads(mappingPath.read_bytes())
methodPath=G/'original-shared18-method-map-r1.json'
methodMap=json.loads(methodPath.read_bytes())
assert methodMap['count']==18 and methodMap['baselineRequired'] is False and len(methodMap['methods'])==18
for p in [stageProfilePath,stageProof,mappingPath,methodPath,G/'complete-six-original-shared-contracts-r1.json',G/'complete-original-candidate-package-input-map-proof-r1.json']:
 remember(p)
for p in (G/SOURCE).rglob('*'):
 if p.is_file():remember(p)
sourcePeer=B/'pdf-shared-documents-retry-source-peer-r1/independent-original-shared-documents-retry-source-review-r1.json'
sourceMechanical=B/'pdf-shared-documents-retry-source-peer-r1/whole-original-shared-retry-mechanical-review-r1.json'
productEntry=B/'shared-documents-retry-preclaim-r1/source-r1/source-review-entry-r1.json'
originalNative8=B/'shared-documents-retry-preclaim-r1/original/docs/verification/pinkha-shared-documents-native8-20261206.md'
for p in [sourcePeer,sourceMechanical,productEntry,originalNative8]:remember(p)
fragmentPath=pathlib.Path(oldSpec['originalStrictParserSourceChange']['fragment']['path'])
fragment=fragmentPath.read_text()
assert desc(fragmentPath)['sha256']=='bca1103a21c5d49a84c0da284a89902200e51d9c3341dda2941eece736ac9af7'
N=E/'native-template-r1';T=E/'native-transport-template-r1'
assert not N.exists() and not T.exists()
work='/Users/m1/builds/pinkha-next-255b921a/'+LABEL
nativeRoot=work+'-native';phasePath=nativeRoot+'/mac1-'+LABEL+'-cold-r1';controlPath=nativeRoot+'/'+LABEL+'-cold-r1-control-inputs';pre=work+'-preclaim'
grant='UNBOUND_ORIGINAL_SHARED_DOCUMENTS_CORE18_NATIVE_GRANT'
stageBindings={'freeze':{'path':pre+'/native-source-freeze-r1.json','bytes':'UNBOUND','sha256':'UNBOUND'},
 'receipt':{'path':pre+'/source-full-package-freeze-r1.json','bytes':'UNBOUND','sha256':'UNBOUND'},
 'closure':{'path':pre+'/source-full-package-freeze-r1-independent-closure.json','bytes':'UNBOUND','sha256':'UNBOUND'},
 'children':'UNBOUND','observations':'UNBOUND','closureChildrenField':'UNBOUND'}
scope=stageProfile['scope'];apps=list(stageProfile['scope'])[0:0]+[n for n in stageProfile['scope'] if n.startswith('Anytype/')]
# Scope dictionary is sorted on disk; preserve the original declared App order.
apps=['Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchSharedDocumentsView.swift','Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift','Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift']
assert set(apps)=={n for n in scope if n.startswith('Anytype/')} and len(scope)==6
a=Derivative(parentRunner);lines=a.original.splitlines()
oldStageLine=next(x for x in lines if x.startswith('SOURCE_STAGE_BINDINGS='))
oldAppsLine=next(x for x in lines if x.startswith('apps='))
oldAnnounced=a.original[a.original.index('announced=[\n'):a.original.index('\npendingDisk=0;pendingMemory=0',a.original.index('announced=[\n'))]
oldAuthorityLine=next(x for x in lines if '"authority":"ONE original Callout10 candidate Native grant ' in x)
oldDispatchLine=next(x for x in lines if '"dispatchNote":' in x)
oldPriorAttemptLine=next(x for x in lines if '"priorAttempt":"Fresh Callout10' in x)
oldGrammarLine=next(x for x in lines if x.startswith('receipt["appGrammarNote"]'))
oldBoundaryLine=next(x for x in lines if x.startswith('receipt["qualificationBoundary"]'))
oldSourceReviewLine=next(x for x in lines if x.startswith('receipt["sourceReviews"]'))
oldPeerDescriptionLine=next(x for x in lines if '(evidence/"peer-budget-closure-bindings.json").write_text' in x)
a.replace('COLD_GRANT_SHA256="e1be58a35d383fdcdaa223580d3eac814e3d48602ab54c3f2837de135ea8d1d2"','COLD_GRANT_SHA256='+json.dumps(grant),1)
a.replace(oldStageLine,'SOURCE_STAGE_BINDINGS='+repr(stageBindings),1)
a.replace(oldAppsLine,'apps=[root/name for name in '+json.dumps(apps)+']',1)
a.replace('source="b77cf4eecfd4e21b0fe6d501a974def950fea6bc"','source='+json.dumps(SOURCE),1)
a.replace('callout10-candidate',LABEL)
a.replace('sourceStage["sourceBytes"]==3577819','sourceStage["sourceBytes"]==3670768',1)
a.replace('sourceFreeze["sourceBytes"]==3577819','sourceFreeze["sourceBytes"]==3670768',1)
oldScope=[
 ('Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportSnapshot.swift','0b5273bfc67535c97bd947e0a2c00e09c08be8904017469c056ca6fc857cb825'),
 ('Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDOCXExport.swift','d70716b0b340b2613c6d048e1f02538202bad47de9038d37d77aae21579395c6'),
 ('Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDOCXCalloutExportTests.swift','4f49c275df0893acafd0f6d8cd219dd638cd939e123332788b8a377973d35591')]
newScope=['Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchSharedDocuments.swift',methodMap['fixtures'][0]['repoPath'],methodMap['fixtures'][1]['repoPath']]
for (oldPath,oldHash),newPath in zip(oldScope,newScope):
 a.replace('assert before['+json.dumps(oldPath)+']["sha256"]=='+json.dumps(oldHash),'assert before['+json.dumps(newPath)+']["sha256"]=='+json.dumps(scope[newPath]['sha256']),1)
# Only selectors change. The retained exact failed-record parser profile is not generalized.
a.replace(r'--filter",r"\bPinkhaDOCXCalloutExportTests\b"',r'--filter",r"\bPinkhaResearchSharedDocuments(?:Retry)?Tests\b"',1)
for kind in ['started','passed']:
 old='(PinkhaDOCXCalloutExportTests) (test\\w+)\\]'.replace('\\]',"\\]' "+kind)
 # Bind the complete original selector literal, leaving the complete parser fragment untouched.
 selector=next(x for x in a.text.splitlines() if x.startswith(kind+'Names='))
 a.replace(selector,selector.replace('(PinkhaDOCXCalloutExportTests)','(PinkhaResearchSharedDocuments(?:Retry)?Tests)'),1)
oldTests='testFiles=[("PinkhaDOCXCalloutExportTests","Tests/PinkhaKitTests/Authoring/PinkhaDOCXCalloutExportTests.swift",10)]'
testRows=[(x['className'],x['repoPath'].removeprefix('Modules/PinkhaKit/'),len(x['methods'])) for x in methodMap['fixtures']]
a.replace(oldTests,'testFiles='+repr(testRows),1)
a.replace('assert len(expectedNames)==len(set(expectedNames))==10','assert len(expectedNames)==len(set(expectedNames))==18',1)
a.replace('"Executed 10 tests, with 0 failures"','"Executed 18 tests, with 0 failures"',1)
a.replace('Original full PinkhaKit Core10','Original full PinkhaKit Core18')
a.replace('"original-cold-native10"','"original-cold-native18"')
a.replace(oldDispatchLine,'   "dispatchNote":"Original SharedDocuments candidate Core18: all eight unchanged original methods and ten new retry methods in the whole original package. All canonical identities, complete capture payloads, coverage, failure, cancellation, stale token and fresh opening witnesses remain unchanged. The three original App consumers receive syntax parsing only; mounted App, provider RPC, devices and TestFlight are NOT_RUN.",',1)
a.replace(oldPriorAttemptLine,'    "priorAttempt":"Fresh SharedDocuments Core18 candidate route derived from this same owner\\u0027s qualified original Callout cold route. Research native8 warm worktree/cache remains held and is not reused. No historical phase or grant is replayed; all failures and original evidence remain protected."}',1)
a.replace(oldGrammarLine,'receipt["appGrammarNote"]="Three exact original SharedDocuments App consumers receive syntax parsing only: SharedDocumentsView, ResearchWorkspaceModel and ResearchWorkspaceView. No App typecheck, mounted retry UI, provider authorization/RPC, navigation, device or TestFlight acceptance is inferred. Core18 executes in the whole original package."',1)
a.replace(oldBoundaryLine,'receipt["qualificationBoundary"]="Exactly18 genuine original SharedDocuments XCTest methods: eight unchanged original methods and ten retry methods, complete exact fixture bodies in the full original package. No old-API baseline is invented. Mounted App retry and navigation, actual provider authorization/RPC, device and TestFlight gates remain NOT_RUN."',1)
reviewRows=[{'reviewer':'/root/pdf_export_r2','source':SOURCE,'result':'SOURCE_CLEAR_PENDING_ORIGINAL_CORE18_AND_APP_ACCEPTANCE','proofSHA256':desc(sourcePeer)['sha256']},{'reviewer':'/root/pdf_export_r2','source':SOURCE,'result':'COMPLETE_ORIGINAL_INVERSES_AND_CONTRACTS_SOURCE_ONLY','proofSHA256':desc(sourceMechanical)['sha256']}]
a.replace(oldSourceReviewLine,'receipt["sourceReviews"]='+json.dumps(reviewRows,separators=(',',':')),1)
a.replace(oldPeerDescriptionLine,'(evidence/"peer-budget-closure-bindings.json").write_text(json.dumps({"proofs":peerClosureProofs,"scope":"Historical completed Space baseline and custody only. Current role f97c6258 has Engine source64/256 and no Native forecast; any later allocation requires an explicit current-role binding. All current live foreign leases remain accounted. No owner/UI/workspace release."},indent=2,sort_keys=True))',1)
peerRows=[
 {'owner':'Root current source256/256 under f97c6258; Native0','disk':256*1024**2,'memory':256*1024**2,'processes':2,'agent':'agent-47d24eb4e77347f6a89ad79ed46edd17'},
 {'owner':'Engine current source64/256 under f97c6258; Native0 and all physical originals retained','disk':64*1024**2,'memory':256*1024**2,'processes':4,'agent':'agent-e5f3e53795564c35a8d9e0db3f7368b4'},
 {'owner':'Own PDF continuing source160/256 under f97c6258; proposed original Native2560/2048 is not allocated and requires a separate exact grant','disk':160*1024**2,'memory':256*1024**2,'processes':4,'agent':AGENT},
 {'owner':'Research current source64/256 under f97c6258; Native0 and original product/cache ownership retained','disk':64*1024**2,'memory':256*1024**2,'processes':2,'agent':'agent-30674a23edc04dc3b3771c6d255c64dd'}]
announced='announced=[\'+'.replace("\\'+",'\n') if False else 'announced=[\n'+',\n'.join(' '+repr({k:v for k,v in x.items() if k!='agent'})[:-1]+',"matches":peer_matches('+repr(x['agent'])+')}' for x in peerRows)+'\n]'
a.replace(oldAnnounced,announced,1)
a.replace(oldAuthorityLine,'     "authority":"UNBOUND original SharedDocuments Core18 candidate source proposal. Current source authority '+desc(ROLE)['sha256']+' binds Root256/256, Engine64/256, Research64/256 and PDF160/256. Separate exact Root source-stage acceptance and one-use Native allocation are required. Proposed ownNative2560/2048 is not currently committed. All live-plus-max-difference, OS/foreign/unknown-owner and original runtime resource guards remain unchanged; historical source observations are not current Native admission."}',1)
artifact='nativeEnvironment=dict(coldEnvironment)\nnativeEnvironment["PINKHA_CALLOUT_ARTIFACTS"]=str(evidence/"callout-xml-artifacts")\nreceipt["calloutArtifactEnvironment"]={"path":nativeEnvironment["PINKHA_CALLOUT_ARTIFACTS"],"originalFixtureUnchanged":True,"sourceDeclaredSets":["hebrew-styled","table-and-note","long-document","no-callout"],"actualContents":"PENDING_REAL_TEST_EXECUTION_AND_FULL_CUSTODY"}'
a.replace(artifact,'nativeEnvironment=coldEnvironment',1)
assert fragment.rstrip('\n') in a.text and a.text.count(fragment.rstrip('\n'))==1
oldFns=functions(a.original);newFns=functions(a.text);assert len(oldFns)==len(newFns)==35 and set(oldFns)==set(newFns)
changed={name for name in oldFns if oldFns[name]!=newFns[name]}
assert changed=={'exception_hook','launch_owned','cold_allocated_snapshot'},changed
for name in changed:assert newFns[name].replace('Original full PinkhaKit Core18','Original full PinkhaKit Core10')==oldFns[name],name
assert 'PINKHA_CALLOUT_ARTIFACTS' not in a.text and 'nativeEnvironment=coldEnvironment' in a.text
assert a.text.count('PinkhaDOCXCalloutExportTests')==1,'Only exact retained historical failed-record parser profile may name Callout'
ast.parse(a.text)
rc=a.write(N/('run-'+LABEL+'-mac1-cold-r1.py'))
# Preserve the full original specification while replacing only current source/phase bindings.
spec=copy.deepcopy(oldSpec);history={}
setv('schema','pinkha-shared-documents-core18-original-cold-source-proposal/1')
setv('source',SOURCE);setv('phase','mac1-'+LABEL+'-cold-r1');setv('workspace',work)
setv('executionAllowed',False);setv('reviewStateAtFreeze','UNBOUND_SOURCE_PROPOSAL_NOT_RUN')
setv('runner',rc['candidate'])
setv('command',[x.replace('callout10-candidate',LABEL).replace(r'\bPinkhaDOCXCalloutExportTests\b',r'\bPinkhaResearchSharedDocuments(?:Retry)?Tests\b') for x in oldSpec['command']])
setv('resolveCommand',[x.replace('callout10-candidate',LABEL) for x in oldSpec['resolveCommand']])
setv('grammar',apps);setv('sourceClass',r'\bPinkhaResearchSharedDocuments(?:Retry)?Tests\b');setv('sourceClasses',[x['className'] for x in methodMap['fixtures']]);setv('expectedMethods',methodMap['methods'])
setv('scopedSource',{n:{'size':v['bytes'],'sha256':v['sha256'],'gitBlob':v['gitBlob']} for n,v in scope.items()})
setv('frozenSource',{**stageBindings['freeze'],'count':302,'sourceBytes':3670768})
setv('qualifiedSourceStage',{'status':'UNBOUND','source':SOURCE,'sourceCount':302,'sourceBytes':3670768,'contracts':6,'parentPointers':4,'native':0,'sourcePrepared':False,
 'allOwnedChildrenClosed':'NOT_OBSERVED','children':'UNBOUND','currentObservations':'UNBOUND','closureChildrenField':'UNBOUND','receipt':stageBindings['receipt'],
 'independentClosure':stageBindings['closure'],'physicalSourceFreeze':stageBindings['freeze'],'sourceProposal':desc(stageProof),'rootAcceptance':'UNBOUND'})
setv('originalSupplementalContracts',{'count':6,'ref':SOURCE,'custodyManifest':pre+'/native-source-freeze-r1.json','freshPreAndPostRegularBytesAndModesRequired':True,
 'bindings':{n:{**v,'path':pre+'/original-contracts-r1/'+n} for n,v in stageProfile['contracts'].items()}})
setv('coldGrant',{'state':'UNBOUND','literal':grant,'expectedPath':controlPath+'/root-one-'+LABEL+'-native-allocation-r1.json','beforeAnyMutation':False,
 'oneDistinctAttemptOnly':True,'unboundLiteralBeforeAnyMutation':True,'boundActualGrantAfterEmptyOwnPhaseMkdir':True,'source':{'path':str(N/('root-one-'+LABEL+'-native-allocation-r1.json')),'bytes':'UNBOUND','sha256':'UNBOUND'}})
setv('newPrivatePaths',{k:v.replace('callout10-candidate',LABEL) if isinstance(v,str) else v for k,v in oldSpec['newPrivatePaths'].items()})
setv('originalDependencyGitMap',{**oldSpec['originalDependencyGitMap'],'stagedPath':controlPath+'/original-fc4-git-inputs.json'})
setv('sourceAllocation',{'task':'1221293779665760','sourceControlOperator':AGENT,'productOwner':'Research agent-30674a23edc04dc3b3771c6d255c64dd','sourcePreparationAuthority':desc(E/'root-message-original-source-allocation-r1.json'),
 'sourceStageAuthority':'UNBOUND','originalPostStageReadAuthority':'UNBOUND','rootSourceAcceptance':'UNBOUND','nativeGrant':'UNBOUND','currentRoleAuthority':desc(ROLE),'currentSourceOnlyAuthority':desc(ROLE)})
setv('sourceReviews',[desc(sourcePeer),desc(sourceMechanical),desc(productEntry)])
for key in ['currentRoleForecastAuthority','currentPDFForecastAuthority','currentContinuingBaselineHoldAuthority']:setv(key,desc(ROLE))
setv('currentQualifiedRootObserved',{'sourceBase':'83eac610282470663ef9ae493070ee4576f07d49','currentReadEvidence':desc(E/'fresh-original-core18-source-authority.private.json'),'atExecution':'UNBOUND','observationBoundary':'Fresh fixed Git source and current source owners verified; actual parent/server/resource read not allocated or performed.'})
setv('currentSourceOnlyForecast',{'diskBytes':160*1024**2,'memoryBytes':256*1024**2,'native':0})
setv('peerForecasts',[{k:v for k,v in x.items() if k not in ('agent','processes')}|{'agent_id':x['agent']} for x in peerRows])
setv('originalMethodMap',desc(methodPath));setv('originalFullPackageMap',desc(mappingPath));setv('originalFullPackageProof',desc(G/'complete-original-candidate-package-input-map-proof-r1.json'))
setv('qualificationBoundary','Candidate Core18 only: both complete original fixtures, all canonical identity, coverage, retry and opening-witness assertions. Three App files syntax only. App typecheck, mounted UI, provider RPC, devices, cross-app SDK and TestFlight NOT_RUN.')
setv('candidateBaselineQualification',{'required':False,'state':'NOT_APPLICABLE_NEW_RETRY_API_CANDIDATE_GATE','candidateSource':SOURCE,'candidateMethods':18,'unchangedOldMethods':8,'newMethods':10,'reason':methodMap['baselineReason'],'historicalNative8':desc(originalNative8),'historicalNative8DoesNotQualifyCurrentCandidate':True})
setv('actualFailedBaselineIntakePendingRootQualification',{'required':False,'state':'NOT_APPLICABLE_TO_SHARED_CORE18','historicalCalloutFailurePreservedInPriorSpec':desc(parentSpec)})
setv('originalCalloutArtifactEnvironment',{'applicable':False,'reason':'The unchanged SharedDocuments fixtures do not expose the Callout XML exporter environment. Restored original nativeEnvironment=coldEnvironment, retaining complete original command/log/binary/result custody.'})
setv('newControllerChanges',[
 'Exact Research candidate958557, entire original299-file package plus3 actual App inputs and6 full supplementary contexts.',
 'All18 genuine fixture methods, eight original and ten new, no new harness or fabricated baseline.',
 'Fresh own source/work/control/storage namespaces; every original historical guard and retained input binding preserved.',
 'All35 Native function bodies preserved except three exact Core10-to-Core18 labels; all control flow and numeric guards byte-identical.',
 'Original strict interleaving fragment bca1103a is byte-identical. Its exact historical Callout failure profile is retained and cannot qualify a different selected method.',
 'Remove only the inapplicable Callout-specific XML artifact environment, restoring the original unchanged nativeEnvironment.',
 'Current f97c source-only peers; all source-stage/actual-source/Native grant fields UNBOUND.'])
setv('pendingConditions',[
 'Independent exact source review and normal classified-safe publication/full readback.',
 'Separate Root grant after actual current Mac parent/host/ownership/canonical resource read; no host-idle inference.',
 'ONE original source stage and complete independent source/child/controller/lock readback; bind their actual complete bytes.',
 'Separate exact Root Native allocation and current role authority; original create-only25-file controls and full independent readback.',
 'Fresh original canonical foreign resource/ownership gates must pass before one command; ambiguous attempts reconcile without replay.',
 'All18 exact method starts/passes once, complete suite and exit0 plus original full result/source/dependency/closure evidence. App/provider/device gates remain separate.'])
setv('orderedExecutionAuthority',['SOURCE_ONLY_NO_EXECUTION_AUTHORITY','Future source stage requires a separate concrete Root grant and original finite lifecycle.','Future Native requires actual source acceptance, exact role allocation, original control materialization/readback and canonical admission.','Necessary original terminal reader will preserve complete selected originals/closures; full archive is a separate actual gate.'])
setv('attemptNumberScope','First proposed SharedDocuments Core18 candidate cold phase. No source-stage or Native attempt is allocated or executed by this source packet. Every historical Callout/Study/Heading grant remains consumed.')
setv('currentRoleScope','Current source-only f97c: Root256/256 Engine64/256 Research64/256 PDF160/256 MiB; total544/1024. Native0 both hosts. Proposed future2560/2048 is not allocated.')
setv('lifecycleInverse',{'originalFunctions':35,'originalFunctionsByteExact':32,'exactRuntimeLabelOnlyFunctions':sorted(changed),'originalFunctionASTsExactExceptLiteralValues':35,'newHelperCount':0,'wholeDirectParentInverseExact':True,'nativeExecution':'NOT_RUN'})
setv('originalStrictParserSourceChange',{**oldSpec['originalStrictParserSourceChange'],'peerReview':desc(pathlib.Path(oldSpec['candidateParserIndependentPeer']['path'])),'exactFragmentUnchangedForShared18':True,'historicalFailedRecordCannotMatchSharedSelectedMethods':True})
spec['historicalReplacedCurrentCallout10Bindings']=history
spec['historicalOriginalCallout10SourceSpec']=desc(parentSpec)
spec['historicalOriginalNative8Contract']=desc(originalNative8)
spec['routeSelection']={'sourceProposedHost':'scaleway-mac','mac1OriginalColdRouteProvenance':desc(parentRunner),'mac2CurrentParentAndHarnessOwnership':'NOT_ESTABLISHED','actualRouterAndHostRead':'NOT_RUN','noMac2OrOldWarmOwnershipInference':True}
specText=json.dumps(spec,sort_keys=True,indent=2,ensure_ascii=False)+'\n'
sp=Derivative(parentSpec);sp.replace(sp.original,specText,1);sc=sp.write(N/('native-spec-'+LABEL+'-cold-r1.json'),parse=False)
remote=Derivative(parentRemote)
remote.replace('e1be58a35d383fdcdaa223580d3eac814e3d48602ab54c3f2837de135ea8d1d2',grant,1)
remote.replace('callout10-candidate',LABEL)
remote.replace(parentHashes[0],rc['candidate']['sha256'],2)
remote.replace(parentHashes[1],sc['candidate']['sha256'],2)
remote.replace('b77cf4eecfd4e21b0fe6d501a974def950fea6bc',SOURCE,1)
dc=remote.write(T/(LABEL+'-native-remote-dispatch-r1.py'))
launcher=Derivative(parentLauncher)
launcher.replace('e1be58a35d383fdcdaa223580d3eac814e3d48602ab54c3f2837de135ea8d1d2',grant,1)
launcher.replace(str(parentLauncher.parent),str(T),1)
launcher.replace('callout10-candidate',LABEL)
launcher.replace(parentHashes[2],dc['candidate']['sha256'],1)
launcher.replace('b77cf4eecfd4e21b0fe6d501a974def950fea6bc',SOURCE,1)
assert functions(launcher.original)==functions(launcher.text) and len(functions(launcher.text))==4
lc=launcher.write(T/('launch-'+LABEL+'-native-r1.py'))
for p,d in originalInputs.items():assert desc(pathlib.Path(p))==d,p
proof={'schema':'pinkha-shared-documents-core18-original-native-whole-inverses/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourceOwner':AGENT,'run':RUN,
 'profile':{'source':SOURCE,'runner':rc['candidate'],'spec':sc['candidate'],'remoteDispatch':dc['candidate'],'launcher':lc['candidate'],'stageProfile':desc(stageProfilePath),'methods':desc(methodPath),'stageGrant':'UNBOUND','nativeGrant':'UNBOUND','actualSource':'UNBOUND'},
 'chains':[rc,sc,dc,lc],'functionGroups':[{'kind':'Native','count':35,'rawUnchanged32':sorted(set(oldFns)-changed),'exactCoreLabelOnly3':sorted(changed),'noControlFlowOrNumericChange':True},{'kind':'outer','count':4,'names':sorted(functions(launcher.text)),'allBodiesByteExact':True}],
 'protectedOriginals':list(originalInputs.values()),'allOriginalBodiesUnchanged':True,'strictParserFragmentByteExact':desc(fragmentPath),'fixtureMethods':18,
 'candidateOnlyNoArtificialBaseline':True,'sourceExecution':'GCP Python source construction and complete byte inverses only; no Swift, Mac, SSH, stage, Native, cache or lease action.'}
pd=dump(E/'whole-original-shared18-native-inverse-r1.json',proof)
print(json.dumps({'proof':pd,'profile':proof['profile'],'functionGroups':proof['functionGroups'],'protectedOriginals':len(originalInputs),'protectedBytes':sum(x['bytes'] for x in originalInputs.values()),'Mac':False,'Native':False}))
