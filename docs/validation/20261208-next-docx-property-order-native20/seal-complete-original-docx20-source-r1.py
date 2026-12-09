import pathlib,json,hashlib,ast,re,datetime,copy
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'pdf-docx-original-property-order-native-preparation-r1'
P=B/'pdf-shared-documents-core18-native-preparation-r1'
G=E/'git-inputs-r1'
def desc(p):
 b=p.read_bytes();return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def dump(p,x):
 assert not p.exists()
 p.write_text(json.dumps(x,sort_keys=True,indent=2,ensure_ascii=False)+'\n');return desc(p)
def funcs(text):
 lines=text.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.walk(ast.parse(text)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
proofPaths=[E/'whole-original-docx20-source-stage-inverse-r1.json',E/'baseline/whole-original-docx20-native-inverse-r1.json',E/'candidate/whole-original-docx20-native-inverse-r1.json',E/'whole-original-docx20-poststage-reader-inverse-r1.json']
proofs=[json.loads(p.read_bytes()) for p in proofPaths]
chains=[c for p in proofs for c in p['chains']]
assert len(chains)==18
protected={}
for pr in proofs:
 for row in pr['protectedOriginals']:
  assert desc(pathlib.Path(row['path']))==row
  protected[row['path']]=row
reviewed=[];functionRows=[]
for c in chains:
 op=pathlib.Path(c['original']['path']);cp=pathlib.Path(c['candidate']['path'])
 assert desc(op)==c['original'] and desc(cp)==c['candidate']
 original=op.read_text();candidate=cp.read_text();work=original
 for action in c['operations']:
  i=action['offset'];assert work[i:i+len(action['old'])]==action['old']
  work=work[:i]+action['new']+work[i+len(action['old']):]
 assert work==candidate
 for action in reversed(c['operations']):
  i=action['offset'];assert work[i:i+len(action['new'])]==action['new']
  work=work[:i]+action['old']+work[i+len(action['new']):]
 assert work==original
 reviewed.append({'original':c['original'],'candidate':c['candidate'],'wholeOperations':len(c['operations']),'wholeForward':True,'wholeInverse':True})
 if cp.suffix=='.py' and not cp.name.endswith('-body.py'):
  af=funcs(original);bf=funcs(candidate);assert set(af)==set(bf)
  functionRows.append({'path':str(cp),'count':len(af),'unchanged':[n for n in af if af[n]==bf[n]],'changed':[n for n in af if af[n]!=bf[n]],'fullBodies':[{'name':n,'originalSHA256':hashlib.sha256(af[n].encode()).hexdigest(),'currentSHA256':hashlib.sha256(bf[n].encode()).hexdigest()} for n in af]})
fragment=P/'parser-r3-observed-shared18-boundary/strict-original-interleaving-fragment-r3.py';fragmentText=fragment.read_text()
assert desc(fragment)['sha256']=='db0dee09dfaef07308646a66205b943877ca7555e767d32aae06e422b0b26b36'
phaseRows=[];methodBodies=[]
for phase,source in [('baseline','49030cddaa025a06b8bdab859d8b47a6a1a24708'),('candidate','b27db2a5a0d45ee0822afc4ec23538b638730b0b')]:
 label='docx-property-order20-'+phase
 st=E/phase/'source-stage-template-r1'
 nt=E/phase/'native-template-r1';tr=E/phase/'native-transport-template-r1';sr=E/phase/'source-stage-independent-template-r1'
 runner=nt/('run-'+label+'-mac1-cold-r1.py');specp=nt/('native-spec-'+label+'-cold-r1.json')
 rs=runner.read_text();spec=json.loads(specp.read_bytes())
 stage=(st/'source-full-package-freeze-r1.py').read_text()
 node=next(n for n in ast.parse(stage).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CFG' for t in n.targets))
 cfg=json.loads(ast.literal_eval(node.value.args[0]))
 mp=G/(phase+'-original-full-package-git-map-r1.json');mapping=json.loads(mp.read_bytes())
 mm=G/(phase+'-original-docx20-method-map-r1.json');methods=json.loads(mm.read_bytes())
 assert cfg['trackedInputs']==mapping['trackedInputs'] and cfg['source']==spec['source']==source
 assert cfg['allocationSHA'].startswith('UNBOUND_') and spec['coldGrant']['literal'].startswith('UNBOUND_') and spec['executionAllowed'] is False
 assert 'UNBOUND' in spec['qualifiedSourceStage']['status'] and spec['sourceAllocation']['nativeGrant']=='UNBOUND'
 assert cfg['sourceBudget']==64*1024**2 and cfg['memoryBudget']==256*1024**2
 assert spec['runner']==desc(runner) and spec['sourceCount']==304
 assert spec['coldWholeOriginalPackage']['originalPackageInputs']==301 and spec['coldWholeOriginalPackage']['sourceTotal']==304
 assert spec['expectedMethods']==methods['methods'] and len(methods['methods'])==20
 assert fragmentText.rstrip('\n') in rs and rs.count(fragmentText.rstrip('\n'))==1
 assert '--build-system","native"' in rs
 assert 'COLD_PHASE_SECONDS=1200' in rs and 'COLD_RESOLVE_SECONDS=180' in rs and 'COLD_TEST_SECONDS=600' in rs
 assert 'COLD_DISK=2560*1024**2' in rs and 'COLD_BUILD_DISK_STOP=2048*1024**2' in rs and 'COLD_MEMORY=2048*1024**2' in rs
 assert 'receipt["exitCode"]==0 and collections.Counter(startedNames)==collections.Counter(expectedNames)' in rs
 assert 'collections.Counter(passedNames)==collections.Counter(expectedNames) and "Executed 20 tests, with 0 failures"' in rs
 for row in methods['fixtures']:
  body=G/phase/row['repoPath'];d=desc(body)
  assert d['bytes']==row['bytes'] and d['sha256']==row['sha256'] and d['gitBlob']==row['gitBlob']
  actual=sorted(row['className']+'.'+x for x in re.findall(r'^    func (test\w+)\(',body.read_text(),re.M))
  assert actual==row['methods'] and len(actual)==10
  methodBodies.append({'phase':phase,'repoPath':row['repoPath'],**d})
 remote=tr/(label+'-native-remote-dispatch-r1.py');remoteText=remote.read_text()
 assert remoteText.count(desc(runner)['sha256'])==2 and remoteText.count(desc(specp)['sha256'])==2
 launcher=tr/('launch-'+label+'-native-r1.py')
 assert desc(remote)['sha256'] in launcher.read_text()
 assert desc(st/'source-full-package-freeze-r1.py')['sha256'] in (st/'launch-source-full-package-freeze-r1.py').read_text()
 assert desc(sr/'source-independent-read-r1.py')['sha256'] in (sr/'launch-source-independent-read-r1.py').read_text()
 phaseRows.append({'phase':phase,'source':source,'stageProfile':desc(st/'source-stage-profile-r1.json'),'stage':desc(st/'source-full-package-freeze-r1.py'),'stageLauncher':desc(st/'launch-source-full-package-freeze-r1.py'),'postStageReaderProfile':desc(sr/'source-independent-read-profile-r1.json'),'postStageReader':desc(sr/'source-independent-read-r1.py'),'postStageLauncher':desc(sr/'launch-source-independent-read-r1.py'),'nativeController':desc(runner),'nativeSpec':desc(specp),'nativeRemote':desc(remote),'nativeLauncher':desc(launcher),'map':desc(mp),'methodMap':desc(mm),'packageFiles':301,'sourceInputs':304,'sourceBytes':mapping['totalLiteralBytes'],'methodCount':20,'allStageAndNativeBindings':'UNBOUND'})
for a,b in zip(methodBodies[:2],methodBodies[2:]):assert a['sha256']==b['sha256']
for p,row in protected.items():assert desc(pathlib.Path(p))==row
conservation={'schema':'pinkha-original-docx20-complete-source-conservation/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'originalInverseProofs':[desc(p) for p in proofPaths],'chains':reviewed,'wholeChains':18,'wholeOperations':sum(x['wholeOperations'] for x in reviewed),'functionGroups':functionRows,'uniqueProtectedOriginals':list(protected.values()),'protectedCount':len(protected),'protectedBytes':sum(x['bytes'] for x in protected.values()),'allWholeProtectedBodiesStable':True,'methods':methodBodies,'sameFixtureBodies':True,'allRuntimeDataBindingsConsistent':True,'strictParserFragment':desc(fragment),'priorControls':'Retained accepted original parser and lossless-codec controls, no repeat execution.','Native':'NOT_RUN','MacActions':0,'newRuntimeHelpers':0}
cd=dump(E/'complete-original-docx20-source-conservation-r1.json',conservation)
peer=B/'research-docx-property-order-source-peer-r1'
pub=B/'pdf-docx-original-property-order-read-r1/source-r1/research-peer-publication-r1'
publication={'sourcePeer':desc(peer/'independent-original-docx-property-order-source-review-r1.json'),'sixSafeFiles':json.loads((peer/'DELIVERY_R1.json').read_bytes())['safeFiles'],'publicCommit':'4a057456ef5fd42ac10b3ba6e8f0cce6ab311ffd','readbackLeaf':'9dea70bb8afa866e74859393967340e16698bf53','completeReadback':desc(pub/'independent-source-peer-full-public-readback-r1.json'),'leafReadback':desc(pub/'independent-source-peer-receipt-verification-r1.json')}
pd=dump(E/'original-docx-source-peer-publication-handoff-r1.json',publication)
entry={'schema':'pinkha-original-docx20-source-review-entry/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'agent':AGENT if 'AGENT' in globals() else 'agent-8af61d3d52e94198b2d2a0e250635bbb','run':'chat-f4487ab8e6b34c8dabbdda5d676e76ed','task':'1221303547326484','sourceAuthority':desc(E/'root-message-original-source-allocation-r1.json'),'currentSourceRole':desc(B/'current-native-role-dispositions-20261208-0724-r1/root-current-source-role-after-bookmark15-r6-qualified-r1.json'),'sourceRoleMiB':[160,256],'Native':False,'branch':'codex/chatgpt-wave15-next-docx-property-order-native20-20261208','normalParent':'9dea70bb8afa866e74859393967340e16698bf53','productAndSourcePeer':pd,'phases':phaseRows,'completeConservation':cd,'wholeInverseProofs':[desc(p) for p in proofPaths],'originalColdLifecycleParent':desc(P/'native-bound-r3/run-shared-documents-core18-mac1-cold-r1.py'),'originalPostStageReaderParent':desc(P/'source-stage-bound-r1/independent-r1/source-independent-read-r1.py'),'originalPostStageLauncherParent':desc(P/'source-stage-bound-r1/independent-r1/launch-source-independent-read-r1.py'),'acceptedStrictParser':desc(fragment),'parserAcceptance':desc(B/'root-shared18-parser-and-actual-log-reconciliation-r1/root-original-shared18-source-peer-and-actual-log-reconciliation-r1.json'),'counts':{'profiles':2,'methodsPerProfile':20,'packageFiles':301,'sourceInputs':304,'contracts':6,'stageHelpersExact':8,'stageTransportHelpersExact':4,'postStageHelpersExact':2,'postStageTransportHelpersExact':4,'nativeFunctions':35,'nativeFunctionsByteExact':31,'nativeLabelsOnly':3,'nativePackageCardinalityOnly':1,'nativeTransportHelpersExact':4,'newRuntimeHelpers':0},'baselineDisposition':'Actual outcome NOT_RUN; no expected PASS or invented failure count. Same complete fixtures in both profiles. Candidate requires separate actual baseline qualification and Root allocation.','remainingBindings':['Independent exact source review and fixed safe-publication/full readback.','Original fresh parent307b/pin43761/source namespace/policy/canonical capacity and ownership checks before separate source-stage authority.','Actual source-stage and full independent reader receipt/freeze hashes, byte lengths, controller/child/observation identities and two-lock closure, currently UNBOUND.','Current exact Root one-use Native role/grant and original25-file create-only materialization + full independent control readback; no historical grant/intent reuse.','One original Native command and necessary original full terminal/custody mechanism; baseline failures retained and candidate acceptance follows actual results.'],'separateUnqualifiedGates':['Native/Swift NOT_RUN','App typecheck and mounted actual export capture/provider NOT_RUN','Word/PDF/device/TestFlight NOT_RUN','Full actual binary/archive custody not claimed','Root Core112 is separate; no duplicate authoring or execution'],'classification':'Own source, unchanged public-original derivations, safe proof/hash descriptors only. Foreign leases, canonical raw runtime inventories and private authority packets remain GCP/Mac-only.'}
ed=dump(E/'SOURCE_ENTRY_R1.json',entry)
print(json.dumps({'entry':ed,'conservation':cd,'peerHandoff':pd,'chains':18,'operations':conservation['wholeOperations'],'protectedCount':len(protected),'protectedBytes':conservation['protectedBytes'],'profiles':phaseRows,'Native':False}))
