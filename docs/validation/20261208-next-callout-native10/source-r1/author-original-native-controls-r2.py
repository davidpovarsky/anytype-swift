import pathlib,json,hashlib,ast,copy,re,datetime
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'pdf-original-callout-native10-preparation-r1'
S=B/'source-study-navigation-preclaim/native27-original-route-r1'
G=D/'git-inputs-r1'
# Reuse the exact source author's existing indexed whole-byte inverse helpers.
helperTree=ast.parse((D/'author-original-source-stage-r1.py').read_text())
exec(compile(ast.Module(body=[n for n in helperTree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))],type_ignores=[]),'original-indexed-author-helpers','exec'))
AGENT='agent-8af61d3d52e94198b2d2a0e250635bbb'
RUN='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
ROLE=B/'current-native-role-dispositions-20261208-0724-r1/root-current-source-role-floor-after-study27-r1.json'
assert desc(ROLE)['sha256']=='a50a0f403d5f089ed83700d96889b704053c09a99f7ca30ebda8dfe870f91c86'
parentRunner=S/'native-bound-r1/run-source-study27-mac1-cold-r1.py'
parentSpec=S/'native-bound-r1/native-spec-source-study27-cold-r1.json'
parentRemote=S/'native-transport-r1/source-study27-native-remote-dispatch-r1.py'
parentLauncher=S/'native-transport-r1/launch-source-study27-native-r1.py'
assert desc(parentRunner)['sha256']=='f11539dd33591cfe68b059d1af48f18fa4b35d0862a4ce500e1c35b4d27da369'
assert desc(parentSpec)['sha256']=='8fae3f022f615bd5c22310e7516e0d39cbf149da5a6367d2c359897f0f57ab1a'
oldSpec=json.loads(parentSpec.read_bytes())
stageProof=json.loads((D/'whole-original-two-phase-source-stage-inverse-r1.json').read_bytes())
fragmentPath=D/'parser-r1/strict-original-interleaving-fragment-r1.py'
fragment=fragmentPath.read_text()
assert desc(fragmentPath)['sha256']=='0038976790f6376f213c180890a3a45244f2c2513c5462c722cd8348fbf00ebb'
parserProof=D/'parser-r1/actual-original-parser-source-controls-r1.json'
assert desc(parserProof)['sha256']=='db43277d0a8b55233297302dc1c18f2805dcf012a42390f68f46660c13a02558'
oldText=parentRunner.read_text()
originalTop=ast.parse(oldText)
lines=oldText.splitlines(keepends=True)
oldStageLine=next(x.rstrip('\n') for x in lines if x.startswith('SOURCE_STAGE_BINDINGS='))
oldAppsLine=next(x.rstrip('\n') for x in lines if x.startswith('apps='))
oldAnnounced=oldText[oldText.index('announced=[\n'):oldText.index('\npendingDisk=0;pendingMemory=0',oldText.index('announced=[\n'))]
oldAuthorityLine=next(x.rstrip('\n') for x in lines if '"authority":"Root authorized ONE original Study27' in x)
oldDispatchLine=next(x.rstrip('\n') for x in lines if '"dispatchNote":' in x)
oldPriorAttemptLine=next(x.rstrip('\n') for x in lines if '"priorAttempt":"Fresh Study27' in x)
oldGrammarLine=next(x.rstrip('\n') for x in lines if x.startswith('receipt["appGrammarNote"]'))
oldBoundaryLine=next(x.rstrip('\n') for x in lines if x.startswith('receipt["qualificationBoundary"]'))
oldTestFiles='testFiles=[\n ("PinkhaResearchSourceStudyTests","Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceStudyTests.swift",10),\n ("PinkhaResearchSourceStudyNavigationTests","Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceStudyNavigationTests.swift",17)]'
assert oldTestFiles in oldText
originalInputs={}
def remember(p,expected=None):
 p=pathlib.Path(p)
 assert p.is_file(),str(p)
 row=desc(p)
 if expected:
  if isinstance(expected.get('bytes'),int):assert row['bytes']==expected['bytes'],(str(p),'bytes')
  if re.fullmatch('[0-9a-f]{64}',str(expected.get('sha256',''))):assert row['sha256']==expected['sha256'],(str(p),'sha')
 originalInputs[str(p)]=row
def walkInputs(value):
 if isinstance(value,dict):
  p=value.get('path');h=value.get('sha256')
  if isinstance(p,str) and p.startswith(str(B)+'/') and re.fullmatch('[0-9a-f]{64}',str(h or '')):remember(p,value)
  for x in value.values():walkInputs(x)
 elif isinstance(value,list):
  for x in value:walkInputs(x)
for p in [parentRunner,parentSpec,parentRemote,parentLauncher,ROLE,fragmentPath,parserProof,D/'whole-original-two-phase-source-stage-inverse-r1.json']:
 remember(p)
walkInputs(oldSpec)
productPeer=B/'pdf-original-callout-docx-source-peer-r1/independent-original-callout-source-review-r1.json'
productInverse=B/'original-callout-docx-preclaim-r1/source-r1/complete-original-callout-source-and-fixture-inverse-r1.json'
# Resolve the exact retained Root inverse by its already accepted complete SHA if its filename differs.
if not productInverse.exists():
 matches=[p for p in (B/'original-callout-docx-preclaim-r1/source-r1').iterdir() if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()=='1f0356ccab4e2018f8f3daa6833dd9cf0f435aafcc924ec752f148d2640afda2']
 assert len(matches)==1
 productInverse=matches[0]
remember(productPeer);remember(productInverse)
phases={x['phase']:x for x in stageProof['phaseProfiles']}
chains=[];functionGroups=[];profileRows=[];methodMaps=[]
for phase in ['baseline','candidate']:
 current=phases[phase];source=current['source'];label='callout10-'+phase
 N=D/phase/'native-template-r1';T=D/phase/'native-transport-template-r1'
 N.mkdir(parents=True,exist_ok=True);T.mkdir(parents=True,exist_ok=True)
 assert set(p.name for p in N.iterdir())<= {'original-callout10-method-map-r1.json'} and not list(T.iterdir())
 work='/Users/m1/builds/pinkha-next-255b921a/'+label
 nativeRoot='/Users/m1/builds/pinkha-next-255b921a/'+label+'-native'
 phasePath=nativeRoot+'/mac1-'+label+'-cold-r1'
 controlPath=nativeRoot+'/'+label+'-cold-r1-control-inputs'
 pre='/Users/m1/builds/pinkha-next-255b921a/'+label+'-preclaim'
 grant='UNBOUND_ORIGINAL_CALLOUT10_'+phase.upper()+'_NATIVE_GRANT'
 stageBindings={
  'freeze':{'path':pre+'/native-source-freeze-r1.json','bytes':'UNBOUND','sha256':'UNBOUND'},
  'receipt':{'path':pre+'/source-full-package-freeze-r1.json','bytes':'UNBOUND','sha256':'UNBOUND'},
  'closure':{'path':pre+'/source-full-package-freeze-r1-independent-closure.json','bytes':'UNBOUND','sha256':'UNBOUND'},
  'children':'UNBOUND','observations':'UNBOUND','closureChildrenField':'UNBOUND'
 }
 gitMapPath=pathlib.Path(current['sourceMap']['path']);gitMap=json.loads(gitMapPath.read_bytes())
 sourceBytes=gitMap['totalLiteralBytes'];assert sourceBytes in [3576444,3577819]
 scope=current['scope'];apps=[n for n in scope if n.startswith('Anytype/')]
 assert len(apps)==3 and len(scope)==6
 fixturePath='Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDOCXCalloutExportTests.swift'
 fixture=G/phase/fixturePath;fb=fixture.read_bytes();assert hashlib.sha256(fb).hexdigest()=='4f49c275df0893acafd0f6d8cd219dd638cd939e123332788b8a377973d35591'
 names=sorted(re.findall(r'\bfunc (test\w+)\(',fb.decode()));assert len(names)==len(set(names))==10
 qualifiedNames=['PinkhaDOCXCalloutExportTests.'+n for n in names]
 methodMap={'source':source,'fixture':desc(fixture),'originalClass':'PinkhaDOCXCalloutExportTests','methods':qualifiedNames,
  'actualMethodCount':10,'identicalBaselineCandidateFixture':True,'testSourceUnchanged':True,'SwiftOrNativeExecuted':False}
 methodFile=N/'original-callout10-method-map-r1.json'
 if methodFile.exists():
  assert methodFile.read_bytes()==(json.dumps(methodMap,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()
  methodDesc=desc(methodFile)
 else:methodDesc=dump(methodFile,methodMap)
 methodMaps.append(methodDesc)
 a=Derivative(parentRunner)
 a.replace('COLD_GRANT_SHA256="09828f55f4d4c59c86428a0974391fb96663c84bb832c7e180edb555ab288ce9"','COLD_GRANT_SHA256='+json.dumps(grant),1)
 a.replace(oldStageLine,'SOURCE_STAGE_BINDINGS='+repr(stageBindings),1)
 a.replace(oldAppsLine,'apps=[root/name for name in '+json.dumps(apps)+']',1)
 a.replace('source="993f00c343dd4336cc7f0c693007935e65a7687c"','source='+json.dumps(source),1)
 a.replace('source-study27',label)
 a.replace('sourceStage["sourceBytes"]==3637597','sourceStage["sourceBytes"]=='+str(sourceBytes),1)
 a.replace('sourceFreeze["sourceBytes"]==3637597','sourceFreeze["sourceBytes"]=='+str(sourceBytes),1)
 oldScope=[
  ('Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchSourceStudy.swift','0fe8475ef3a2d5e12218fa7da3fd2f5f5d1e55c721f5b5910ddfc237536b0395'),
  ('Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceStudyTests.swift','2f8f794cbec57653e9fd60fbf2e617154536f5c877f5d532a60b88e52aafc8b8'),
  ('Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchSourceStudyNavigationTests.swift','0ce02d516342b940111cf3bef3cf1315a410c57fc2644bd182e403d34e71dfc8')]
 newScope=[
  'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportSnapshot.swift',
  'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDOCXExport.swift',fixturePath]
 for (oldPath,oldHash),newPath in zip(oldScope,newScope):
  a.replace('assert before['+json.dumps(oldPath)+']["sha256"]=='+json.dumps(oldHash),
   'assert before['+json.dumps(newPath)+']["sha256"]=='+json.dumps(scope[newPath]['sha256']),1)
 a.replace(r'PinkhaResearchSourceStudy(?:Navigation)?Tests','PinkhaDOCXCalloutExportTests',3)
 a.replace(oldTestFiles,'testFiles=[("PinkhaDOCXCalloutExportTests","Tests/PinkhaKitTests/Authoring/PinkhaDOCXCalloutExportTests.swift",10)]',1)
 a.replace('assert len(expectedNames)==len(set(expectedNames))==27','assert len(expectedNames)==len(set(expectedNames))==10',1)
 a.replace('"Executed 27 tests, with 0 failures"','"Executed 10 tests, with 0 failures"',1)
 a.replace('Original full PinkhaKit Core27','Original full PinkhaKit Core10')
 a.replace(oldDispatchLine.replace('Original full PinkhaKit Core27','Original full PinkhaKit Core10'),
  '   "dispatchNote":"Original Callout DOCX baseline/candidate, identical10 genuine OOXML fixture methods in the whole original package. Colors, Unicode, RTL, links, notes, tables and document completeness assertions remain exact. Original capture/PDF consumers receive syntax parsing only; full App, Word, devices and TestFlight NOT_RUN.",',1)
 a.replace(oldPriorAttemptLine,
  '    "priorAttempt":"Fresh Callout10 '+phase+' route derived from the retained original Study27 cold route. No prior phase is replayed; every historical failure, raw parser result and sealed original input remains protected."}',1)
 a.replace(oldGrammarLine,
  'receipt["appGrammarNote"]="Three exact original export App consumers receive syntax parsing only: NativeExportSnapshot, NativeExportTextColor and NativeImageExportCapture. No App typecheck, captured Callout behavior, Word/device or TestFlight acceptance is inferred. Core10 executes in the whole original package."',1)
 a.replace(oldBoundaryLine,
  'receipt["qualificationBoundary"]="Exactly10 genuine original PinkhaDOCXCalloutExportTests methods with identical baseline/candidate fixture. Original DOCX XML body/style/color/RTL/link/footnote/table/completeness and capability refusal assertions remain unchanged. XML artifacts retained; physical Word rendering, original App capture, PDF Callout support, devices and TestFlight remain NOT_RUN."',1)
 peerRows=[
  {"owner":"Root current source256/256 under a50a; no extra Native","disk":256*1024**2,"memory":256*1024**2,"processes":2,"agent":"agent-47d24eb4e77347f6a89ad79ed46edd17"},
  {"owner":"Engine current source64/256 under a50a; Native0","disk":64*1024**2,"memory":256*1024**2,"processes":4,"agent":"agent-e5f3e53795564c35a8d9e0db3f7368b4"},
  {"owner":"Own PDF continuing source160/256 under a50a; proposed original Native2560/2048 counted separately only after a new Root grant","disk":160*1024**2,"memory":256*1024**2,"processes":4,"agent":AGENT},
  {"owner":"Research current source64/256 under a50a; ended Study27 future-only dispositionc137, physical evidence and ownership retained","disk":64*1024**2,"memory":256*1024**2,"processes":2,"agent":"agent-30674a23edc04dc3b3771c6d255c64dd"}
 ]
 announced='announced=[\n'+',\n'.join(' '+repr({k:v for k,v in x.items() if k!='agent'})[:-1]+',"matches":peer_matches('+repr(x['agent'])+')}' for x in peerRows)+'\n]'
 a.replace(oldAnnounced,announced,1)
 a.replace(oldAuthorityLine,'     "authority":"UNBOUND original Callout10 '+phase+' source proposal. Current source authority '+desc(ROLE)['sha256']+' binds Root256/256, Engine64/256, Research64/256 and PDF160/256. A separate exact one-use Root Native grant is mandatory before adding original2560/2048; no Native reservation exists now. All live-plus-max-difference, OS/foreign/unknown-owner and original runtime resource guards remain unchanged."}',1)
 oldLeaseLine=next(x.rstrip('\n') for x in lines if x.startswith('storageLease={'))
 newLeaseLine=oldLeaseLine.replace('agent-30674a23edc04dc3b3771c6d255c64dd',AGENT).replace('chat-b7578f4c020e43849da5337f9fd906ab',RUN)
 a.replace(oldLeaseLine,newLeaseLine,1)
 a.replace('owner={"schema":"pinkha-heading-original-cold-owner/1","agent_id":"agent-30674a23edc04dc3b3771c6d255c64dd",',
  'owner={"schema":"pinkha-heading-original-cold-owner/1","agent_id":'+json.dumps(AGENT)+',',1)
 a.replace('nativeEnvironment=coldEnvironment',
  'nativeEnvironment=dict(coldEnvironment)\nnativeEnvironment["PINKHA_CALLOUT_ARTIFACTS"]=str(evidence/"callout-xml-artifacts")\nreceipt["calloutArtifactEnvironment"]={"path":nativeEnvironment["PINKHA_CALLOUT_ARTIFACTS"],"originalFixtureUnchanged":True,"sourceDeclaredSets":["hebrew-styled","table-and-note","long-document","no-callout"],"actualContents":"PENDING_REAL_TEST_EXECUTION_AND_FULL_CUSTODY"}',1)
 a.replace('receipt["unchangedAcceptanceMethodsNotSelected"]=[]',
  'receipt["unchangedAcceptanceMethodsNotSelected"]=[]\n'+fragment.rstrip('\n'),1)
 runnerName='run-'+label+'-mac1-cold-r1.py'
 rc=a.write(N/runnerName);chains.append(rc)
 oldFuncs=functions(a.original);newFuncs=functions(a.text);assert set(oldFuncs)==set(newFuncs) and len(oldFuncs)==35
 changed={k for k in oldFuncs if oldFuncs[k]!=newFuncs[k]}
 assert changed=={'exception_hook','launch_owned','cold_allocated_snapshot','cold_materialize_original_package'},changed
 for name in changed:
  restored=newFuncs[name].replace('Original full PinkhaKit Core10','Original full PinkhaKit Core27').replace(AGENT,'agent-30674a23edc04dc3b3771c6d255c64dd')
  assert restored==oldFuncs[name],name
 functionGroups.append({'phase':phase,'kind':'native','all35OriginalNamesPreserved':True,'rawUnchanged31':sorted(set(oldFuncs)-changed),'exactLiteralOnly4':sorted(changed),'allControlFlowAndOtherBytesExact':True})
 # Update only current bindings; all original historical proof trees remain intact.
 spec=copy.deepcopy(oldSpec);history={}
 def setv(key,value):
  if spec.get(key)!=value:history[key]=copy.deepcopy(spec.get(key));spec[key]=value
 setv('schema','pinkha-callout10-original-cold-source-proposal/1')
 setv('agent_id',AGENT);setv('run',RUN);setv('source',source);setv('phase','mac1-'+label+'-cold-r1');setv('workspace',work)
 setv('executionAllowed',False);setv('reviewStateAtFreeze','UNBOUND_SOURCE_PROPOSAL_NOT_RUN')
 setv('currentSourceOnlyForecast',{'diskBytes':160*1024**2,'memoryBytes':256*1024**2,'native':0})
 setv('runner',rc['candidate'])
 setv('command',[x.replace('source-study27',label).replace(r'\bPinkhaResearchSourceStudy(?:Navigation)?Tests\b',r'\bPinkhaDOCXCalloutExportTests\b') for x in oldSpec['command']])
 setv('resolveCommand',[x.replace('source-study27',label) for x in oldSpec['resolveCommand']])
 setv('grammar',apps);setv('sourceClass',r'\bPinkhaDOCXCalloutExportTests\b');setv('sourceClasses',['PinkhaDOCXCalloutExportTests'])
 setv('expectedMethods',qualifiedNames)
 setv('scopedSource',{n:{'size':v['bytes'],'sha256':v['sha256'],'gitBlob':v['gitBlob']} for n,v in scope.items()})
 setv('frozenSource',{**stageBindings['freeze'],'count':302,'sourceBytes':sourceBytes})
 setv('qualifiedSourceStage',{'status':'UNBOUND','source':source,'sourceCount':302,'sourceBytes':sourceBytes,'contracts':6,'parentPointers':4,'native':0,
  'sourcePrepared':False,'allOwnedChildrenClosed':'NOT_OBSERVED','children':'UNBOUND','currentObservations':'UNBOUND','closureChildrenField':'UNBOUND',
  'receipt':stageBindings['receipt'],'independentClosure':stageBindings['closure'],'physicalSourceFreeze':stageBindings['freeze'],
  'sourceProposal':desc(D/'whole-original-two-phase-source-stage-inverse-r1.json'),'rootAcceptance':'UNBOUND'})
 setv('originalSupplementalContracts',{'count':6,'ref':source,'custodyManifest':pre+'/native-source-freeze-r1.json','freshPreAndPostRegularBytesAndModesRequired':True,
  'bindings':{n:{**v,'path':pre+'/original-contracts-r1/'+n} for n,v in current['contracts'].items()}})
 setv('coldGrant',{'state':'UNBOUND','literal':grant,'expectedPath':controlPath+'/root-one-'+label+'-native-allocation-r1.json',
  'beforeAnyMutation':False,'oneDistinctAttemptOnly':True,'unboundLiteralBeforeAnyMutation':True,'boundActualGrantAfterEmptyOwnPhaseMkdir':True,
  'source':{'path':str(N/('root-one-'+label+'-native-allocation-r1.json')),'bytes':'UNBOUND','sha256':'UNBOUND'}})
 setv('newPrivatePaths',{k:v.replace('source-study27',label) if isinstance(v,str) else v for k,v in oldSpec['newPrivatePaths'].items()})
 setv('originalDependencyGitMap',{**oldSpec['originalDependencyGitMap'],'stagedPath':controlPath+'/original-fc4-git-inputs.json'})
 setv('sourceAllocation',{'task':'1221279543708837','sourceControlOperator':AGENT,'productOwner':'Root agent-47d24eb4e77347f6a89ad79ed46edd17',
  'sourceStageAuthority':'UNBOUND','nativeGrant':'UNBOUND','currentSourceOnlyAuthority':desc(ROLE)})
 setv('sourceReviews',[desc(productPeer),desc(productInverse),desc(G/'complete-six-original-product-source-readback-r1.json')])
 setv('currentRoleForecastAuthority',desc(ROLE));setv('currentPDFForecastAuthority',desc(ROLE))
 setv('currentQualifiedRootObserved',{'sourceBase':'83eac610282470663ef9ae493070ee4576f07d49','atExecution':'UNBOUND',
  'observationBoundary':'Current fixed Git source ancestry verified; actual parent/server/ownership and current resource observations are separate prerequisites before a stage or Native grant.'})
 setv('separateGCPSourceForecastMiB',[160,256])
 setv('peerForecasts',[{k:v for k,v in x.items() if k not in ('agent','processes')}|{'agent_id':x['agent']} for x in peerRows])
 setv('originalMethodMap',methodDesc);setv('originalFullPackageMap',desc(gitMapPath));setv('originalFullPackageProof',desc(G/'complete-original-two-phase-input-map-proof-r1.json'))
 setv('qualificationBoundary','Exactly10 original Callout DOCX XML methods; actual Mac execution and full XML/binary/artifact custody pending. Original App consumers get syntax only; capture/PDF/Word/device/TF remain NOT_RUN.')
 setv('newControllerChanges',[
  'Exact current5a0/b77 source, same10 genuine methods and302 original files plus six canonical callout contracts.',
  'Fresh own phase/control/storage namespaces and identity literals; all historical custody proofs and17 original retained input bindings unchanged.',
  'All35 original Native helper names preserved;31 complete bodies byte-identical and4 contain only original runtime-label/owner literal changes.',
  'Known exact231-byte SwiftPM interleaving produces a metadata-bound derived view only; original strict method counters/exit/suite checks and rawlog are preserved.',
  'Original fixture artifact environment retained inside the fresh phase; no test/source/target/manifest adaptation.',
  'Source-only current a50a role data; original own Native2560/2048 stays UNBOUND until a separate one-use Root grant.'
 ])
 setv('pendingConditions',[
  'Independent exact source review and normal publication/full readback.',
  'Separate exact Root source-stage authorization after fresh parent, host, ownership and current live resource observation.',
  'Actual source-stage bytes and all original owned child/controller/lock closure, then bind exact SOURCE_STAGE_BINDINGS.',
  'Separate exact Root Native allocation, current role authority and original create-only control materialization/readback.',
  'Original fresh canonical/foreign resource and ownership admission must pass; no retries or reused one-use namespace.',
  'Candidate additionally requires Root qualification of this exact original baseline; no candidate Native is currently allocated.'
 ])
 spec['originalCalloutArtifactEnvironment']={'key':'PINKHA_CALLOUT_ARTIFACTS','path':phasePath+'/callout-xml-artifacts','originalFixtureChanged':False,'sourceDeclaredSets':['hebrew-styled','table-and-note','long-document','no-callout'],'actualArtifactCustody':'NOT_RUN'}
 spec['originalStrictParserSourceChange']={'fragment':desc(fragmentPath),'sourceControls':desc(parserProof),'rawPreserved':True,'knownInsertedBytes':231,'strictCountersUnchanged':True}
 spec['candidateBaselineQualification']={'required':phase=='candidate','state':'UNBOUND' if phase=='candidate' else 'THIS_IS_THE_ORIGINAL_BASELINE','baselineSource':phases['baseline']['source'],'candidateSource':phases['candidate']['source'],'identicalFixtureSHA256':hashlib.sha256(fb).hexdigest(),'originalStrictAcceptanceNotWeakenedForFailingBaseline':True}
 spec['historicalOriginalStudy27SourceSpec']=desc(parentSpec)
 spec['historicalReplacedCurrentStudy27Bindings']=history
 spec['currentRoleScope']='Current source544/1024MiB total; own160/256. Native forecast0 now; hypothetical future own2560/2048 is not an allocation.'
 spec['classification']='Full original historical raw payload bodies are private; this source specification contains exact source and primary hash references only.'
 specText=json.dumps(spec,sort_keys=True,indent=2,ensure_ascii=False)+'\n'
 sp=Derivative(parentSpec);sp.replace(sp.original,specText,1);sc=sp.write(N/('native-spec-'+label+'-cold-r1.json'),parse=False);chains.append(sc)
 remote=Derivative(parentRemote)
 remote.replace('09828f55f4d4c59c86428a0974391fb96663c84bb832c7e180edb555ab288ce9',grant,1)
 remote.replace('source-study27',label)
 remote.replace('f11539dd33591cfe68b059d1af48f18fa4b35d0862a4ce500e1c35b4d27da369',rc['candidate']['sha256'],2)
 remote.replace('8fae3f022f615bd5c22310e7516e0d39cbf149da5a6367d2c359897f0f57ab1a',sc['candidate']['sha256'],2)
 remote.replace('993f00c343dd4336cc7f0c693007935e65a7687c',source,1)
 dc=remote.write(T/(label+'-native-remote-dispatch-r1.py'));chains.append(dc)
 launcher=Derivative(parentLauncher)
 launcher.replace('09828f55f4d4c59c86428a0974391fb96663c84bb832c7e180edb555ab288ce9',grant,1)
 launcher.replace(str(parentLauncher.parent),str(T),1)
 launcher.replace('source-study27',label)
 launcher.replace('5d856017b83df7118a7de2fd57481d2158e5817d4f34217917deb271762bbca0',dc['candidate']['sha256'],1)
 launcher.replace('993f00c343dd4336cc7f0c693007935e65a7687c',source,1)
 lc=launcher.write(T/('launch-'+label+'-native-r1.py'));chains.append(lc)
 assert functions(launcher.original)==functions(launcher.text) and len(functions(launcher.text))==4
 functionGroups.append({'phase':phase,'kind':'native-transport','all4HelpersByteExact':True,'names':sorted(functions(launcher.text))})
 profileRows.append({'phase':phase,'source':source,'runner':rc['candidate'],'spec':sc['candidate'],'remoteDispatch':dc['candidate'],'launcher':lc['candidate'],'methods':methodDesc,'stageProfile':current['profileFile'],'grant':'UNBOUND','physicalSourceStage':'UNBOUND','Native':False})
for p,expected in originalInputs.items():assert desc(pathlib.Path(p))==expected,p
proof={'schema':'pinkha-callout-original-native-whole-inverses/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'sourceOwner':AGENT,'run':RUN,'phaseProfiles':profileRows,'chains':chains,'originalFunctionGroups':functionGroups,
 'protectedOriginals':list(originalInputs.values()),'allOriginalBodiesUnchanged':True,'parserSourceControls':desc(parserProof),
 'sourceExecution':'GCP Python source construction and exact inverse checks only; no Swift, SSH, Mac, stage or Native'}
q=dump(D/'whole-original-two-phase-native-inverse-r1.json',proof)
print(json.dumps({'proof':q,'profiles':profileRows,'functionGroups':functionGroups,'protectedOriginals':len(originalInputs),'originalBytes':sum(x['bytes'] for x in originalInputs.values())}))
