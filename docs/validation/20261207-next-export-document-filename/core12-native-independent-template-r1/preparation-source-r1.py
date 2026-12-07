from pathlib import Path
import ast,base64,copy,difflib,hashlib,json
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
P=B/'pdf-hebrew-punctuation-native-plan-r3-bound/postflight-r1'
N=B/'export-document-filename-core12-native-template-r1'
D=B/'export-document-filename-core12-native-independent-template-r1'
assert not D.exists()
def H(s):return hashlib.sha256(s.encode() if isinstance(s,str) else s).hexdigest()
def blob(s):
 b=s.encode() if isinstance(s,str) else s
 return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def read(p,d):
 b=p.read_bytes();assert H(b)==d,(str(p),H(b));return b.decode()
def canon(x):return json.dumps(x,indent=2,sort_keys=True,ensure_ascii=False)+'\n'
old=read(P/'hebrew-punctuation-native-independent-r1.py','b3946f80b002749900bc1a3c02921d6ef68605f8517d4dc646aea9811f4d3bd9')
oldSSH=read(P/'hebrew-punctuation-native-independent-r1-ssh.py','c7974e44012a9f4e6822762e25eaf0ae65aa4c8792c384c8ad2f98681fb222c1')
nativeText=read(N/'document-filename-core12-controller-r1.py','e412e3fb156246cb4ce6aa555476d7b8432fd5ce9003ee4298a766d3ba28b4fc')
specText=read(N/'document-filename-core12-r1-spec.json','eb0e70e7458d40a263582b25ca00c9ee90e0f6095f5d5b22a14ac7ca5e0c728f')
spec=json.loads(specText);methods=[(x['class'],x['method']) for x in spec['methodPairs']]
assert len(methods)==len(set(methods))==12
stage=json.loads((B/'export-document-filename-core12-source-stage-template-r1/document-filename-core12-source-stage-r1-inputs.json').read_bytes())
assert len(stage['packageTree'])==300 and spec['source']==stage['source']=='0852e47bc5894c28f8281c649c5c26557c207762'
punctuation='Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFHebrewPunctuationTests.swift'
assert punctuation not in stage['packageTree']
operations={}
def edit(original,label):
 value=original;ops=[]
 def rep(old,new,count=1):
  nonlocal value
  assert old!=new and value.count(old)==count,(label,old[:120],value.count(old),count)
  for _ in range(count):
   at=value.index(old);before=H(value)
   value=value[:at]+new+value[at+len(old):]
   ops.append({'at':at,'old':old,'new':new,'beforeSHA256':before,'afterSHA256':H(value)})
 def assignment(name,newValue):
  nodes=[n for n in ast.parse(value).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
  assert len(nodes)==1
  oldSegment=ast.get_source_segment(value,nodes[0])
  rep(oldSegment,name+'='+newValue)
 def done():
  back=value
  for o in reversed(ops):
   assert H(back)==o['afterSHA256'] and back[o['at']:o['at']+len(o['new'])]==o['new']
   back=back[:o['at']]+o['old']+back[o['at']+len(o['new']):]
   assert H(back)==o['beforeSHA256']
  assert back==original;operations[label]={'parentSHA256':H(original),'candidateSHA256':H(value),'edits':ops,'wholeInverseExact':True}
  return value
 return rep,assignment,done
rep,assign,done=edit(old,'observer')
rep('"""Actual-bound original Hebrew-punctuation baseline2 terminal-result observer; immutable red result retained."""','"""UNBOUND original whole-PinkhaKit filename Core12 terminal observer; App2 and full export acceptance remain separate."""')
rep("REPO=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/hebrew-punctuation-baseline')","REPO=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/document-filename-core12')")
rep('hebrew-punctuation-baseline-r1','document-filename-core12-r1',old.count('hebrew-punctuation-baseline-r1'))
rep("BRANCH='codex/chatgpt-wave15-next-pdf-hebrew-punctuation-baseline-20261207'","BRANCH='codex/chatgpt-wave15-next-export-document-filename-core12-source-20261207'")
rep("OLD='546644d4984b371a4fe528d1060e59468e67bf81';NEW='cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011'","OLD='0852e47bc5894c28f8281c649c5c26557c207762';NEW='83eac610282470663ef9ae493070ee4576f07d49'")
assign('EXPECTED','None');assign('CONTROL_BINDING','None')
rep('assert len(source)==297','assert len(source)==300 and PUNCTUATION not in source')
rep("      PUNCTUATION:'d7d13b7119bbca8bfb89dd140fb9b2a30f8055fdd35eaf2e4ee6f1bb50280c21',","      'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportFileName.swift':'25eb6d1a9dbf99e17579dabcdcd96db9285978f3af4ef3a36a56b083f2c67fef',\n      'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDocumentExportFileNameTests.swift':'9c3ff37f85da400e4aff94315c76e1dfe5284d93bb32a9634ecf69ec83221af8',")
rep("assert before==after and len(before)==297","assert before==after and len(before)==300 and PUNCTUATION not in before")
rep(" assert out[PUNCTUATION]['sha256']=='d7d13b7119bbca8bfb89dd140fb9b2a30f8055fdd35eaf2e4ee6f1bb50280c21'"," assert out['Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportFileName.swift']['sha256']=='25eb6d1a9dbf99e17579dabcdcd96db9285978f3af4ef3a36a56b083f2c67fef'\n assert out['Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDocumentExportFileNameTests.swift']['sha256']=='9c3ff37f85da400e4aff94315c76e1dfe5284d93bb32a9634ecf69ec83221af8'")
rep('assert len(expected)==2 and len(set(expected))==2','assert len(expected)==12 and len(set(expected))==12')
rep("assert expected==[('PinkhaPDFHebrewPunctuationTests','testOriginalLongHebrewPunctuationBodyDocuments'),('PinkhaPDFHebrewPunctuationTests','testOriginalLongHebrewPunctuationCanonicalTableCells')]","assert expected=="+repr(methods))
rep('# replaced with a two-method total, or counted as a distinct native method.','# replaced with a twelve-method total, or counted as a distinct native method.')
rep('TWO_METHODS_PASSED_PENDING_REMAINING_GUARDS','TWELVE_CORE_METHODS_PASSED_PENDING_REMAINING_GUARDS')
rep('allTwoMethodsPassed','allTwelveMethodsPassed',2)
rep("'pinkha-hebrew-punctuation-independent-native-closure/1'","'pinkha-document-filename-core12-independent-native-closure/1'")
rep("'productAcceptance':'NOT_ASSERTED','baselineObservationOnly':True,","'productAcceptance':'NOT_ASSERTED','baselineObservationOnly':False,'validationScope':'CORE_FILENAME_HELPER12_ONLY','app2Status':'NOT_RUN','adapterAndPayloadAcceptance':'NOT_ASSERTED',")
rep("'ff2d5bcc8764921ea337d56183896113d5bc92ef3d6271a23454d949749926da'","'e412e3fb156246cb4ce6aa555476d7b8432fd5ce9003ee4298a766d3ba28b4fc'")
rep("len(spec['methods'])==2 and spec['classes']==['PinkhaPDFHebrewPunctuationTests']","len(spec['methods'])==12 and spec['classes']==['PinkhaDocumentExportFileNameTests']")
oldScope=" assert native['baselineObservationOnly'] is True\n assert native['punctuationFixtureSHA256']==spec['punctuationFixtureSHA256']=='d7d13b7119bbca8bfb89dd140fb9b2a30f8055fdd35eaf2e4ee6f1bb50280c21'"
newScope=" assert native['baselineObservationOnly'] is False and native['validationScope']=='CORE_FILENAME_HELPER12_ONLY'\n assert native['app2Status']=='NOT_RUN' and native['adapterAndPayloadAcceptance']=='NOT_ASSERTED'\n assert native['filenameHelperSHA256']==spec['filenameHelperSHA256']=='25eb6d1a9dbf99e17579dabcdcd96db9285978f3af4ef3a36a56b083f2c67fef'\n assert native['filenameFixtureSHA256']==spec['filenameFixtureSHA256']=='9c3ff37f85da400e4aff94315c76e1dfe5284d93bb32a9634ecf69ec83221af8'"
rep(oldScope,newScope)
rep("native['inputCount']==len(source)==297","native['inputCount']==len(source)==300")
rep("sourceOK=native['inputsStable'] and native['additionalInputsStable'] and native['dependencyStable'] and native['ownedClosureVerified']","sourceOK=native['inputsStable'] and native['additionalInputsStable'] and native['dependencyStable'] and native['ownedClosureVerified'] and native['retainedPunctuationStable']")
rep("  assert len(binary)==native['binary']['members']==38","  assert 0<len(binary)==native['binary']['members']\n  assert native['binary']['regularFiles']==sum('sha256' in value for value in binary.values())\n  assert native['binary']['executableMembers']==[name for name in binary if name.startswith('Contents/MacOS/')]")
rep("proof['currentLiveAndSealedBinaryMembers']=38;","proof['currentLiveAndSealedBinaryMembers']=len(binary);")
rep("# All three prior bundles are sealed-only after this attempt; no prior","# All four prior bundles are sealed-only after this attempt; no prior")
rep("for key in ['previous','retainedOriginalReference','retainedOriginalNumberedBaseline']:","for key in ['previous','retainedNumberedCandidate','retainedOriginalReference','retainedOriginalNumberedBaseline']:")
retainedFunction=r"""
def retained_punctuation_binding(native):
 prior=spec['previous'];oldRepo=P(prior['repository'])
 assert prior['source']=='546644d4984b371a4fe528d1060e59468e67bf81'
 assert oldRepo==BASE/'hebrew-punctuation-baseline' and oldRepo!=REPO
 assert git('rev-parse','HEAD',where=oldRepo).decode().strip()==prior['source']
 assert git('status','--porcelain=v1','-z','--untracked-files=all',where=oldRepo)==b''
 original=retain('retained-punctuation-result-controller.json',prior['receipt'],prior['receiptSHA256'])
 assert original['source']==prior['source'] and original['phase']=='hebrew-punctuation-baseline-r1'
 assert original['repository']==str(oldRepo) and original['cache']==native['cache']
 assert original['nativeAcceptance'] is False and original['resolveExit']==0 and original['testExit']==1
 assert original['ownedClosureVerified'] and original['inputsStable'] and original['dependencyStable']
 assert original['inputCount']==297 and original['dependencyCount']==417
 methods=['testOriginalLongHebrewPunctuationBodyDocuments','testOriginalLongHebrewPunctuationCanonicalTableCells']
 assert original['startedMethods']==original['failedMethods']==methods and original['passedMethods']==[]
 assert original['nativeCaseSummaries']==[['2','20','0'],['2','20','0'],['2','20','0']]
 inputs=retain('retained-punctuation-source-inputs.json',prior['sourceInputs'],prior['sourceInputsSHA256'])
 assert len(inputs)==297 and j(prior['sourceInputsAfter'],prior['sourceInputsSHA256'])==inputs
 after=retain('previous-punctuation-source-after.json',WORK/'previous-punctuation-source-after.json')
 assert after==inputs and native['retainedPunctuationStable'] is True
 physical={}
 for name,expected in inputs.items():
  safe_rel(name);data=regular_bytes(oldRepo/name,expected['sha256'],expected['bytes'])
  physical[name]={'bytes':len(data),'sha256':h(data)}
 assert physical==inputs and physical[PUNCTUATION]['sha256']=='d7d13b7119bbca8bfb89dd140fb9b2a30f8055fdd35eaf2e4ee6f1bb50280c21'
 manifest=j(prior['manifest'],prior['manifestSHA256'])
 assert prior['manifestSHA256']=='33ffdaa18d009b2d57c8e3e8460a7176c579e7fb09376c90e2fd9a3c544eb722'
 assert len(manifest)==original['binary']['members']==38 and regular_map(P(prior['bundle']))==manifest
 artifacts=regular_map(P(prior['artifacts']));assert artifacts==original['artifactFiles']
 assert len(artifacts)==82 and sum(value['bytes'] for value in artifacts.values())==3141784
 assert retain('previous-punctuation-cache-custody.json',WORK/'previous-punctuation-cache-custody.json')==prior
 return {'source':prior['source'],'repository':str(oldRepo),'sourceCount':297,'sourceInputs':physical,
  'actualMethods':2,'passedMethods':0,'failedMethods':2,'assertionFailures':20,'artifactCount':82,
  'artifactLogicalBytes':3141784,'artifactFiles':artifacts,'sealedManifest':manifest,
  'sealedBundleMembers':38,'comparisonScope':'SEALED_ONLY_AFTER_CORE12_ATTEMPT',
  'oldLiveBundleCompared':False,'currentLiveBundleBelongsOnlyToActualNewResult':True}

"""
rep("documents={};held=[]",retainedFunction+"documents={};held=[]")
productBlock=""" proof['retainedPunctuation']=retained_punctuation_binding(native)
 productSources={}
 assert len(spec['sourceProductFiles'])==4
 for name,expectedProduct in spec['sourceProductFiles'].items():
  safe_rel(name);data=regular_bytes(REPO/name,expectedProduct['sha256'],expectedProduct['bytes'])
  assert stat.S_IMODE((REPO/name).lstat().st_mode)==0o644
  assert git('rev-parse',OLD+':'+name).decode().strip()==blob(data)==expectedProduct['gitBlob']
  productSources[name]={'bytes':len(data),'sha256':h(data),'gitBlob':blob(data),'scope':'SOURCE_IDENTITY_ONLY_NO_APP_EXECUTION'}
 proof['productSourceBindings']=productSources
"""
rep(" artifacts=regular_map(WORK/'artifacts');assert artifacts==native['artifactFiles']",productBlock+" artifacts=regular_map(WORK/'artifacts');assert artifacts==native['artifactFiles']")
rep('ACTUAL_BASELINE_RESULT_AND_INDEPENDENT_CLOSURE_VERIFIED','ACTUAL_CORE12_RESULT_AND_INDEPENDENT_CLOSURE_VERIFIED',2)
rep('BASELINE_CLOSURE_DIAGNOSTIC_ERROR','CORE12_CLOSURE_DIAGNOSTIC_ERROR')
rep('BASELINE_OBSERVER_CLOSURE_PENDING','CORE12_OBSERVER_CLOSURE_PENDING')
rep('BASELINE_OBSERVER_MEMORY_BOUND_FAILED','CORE12_OBSERVER_MEMORY_BOUND_FAILED')
rep('NO_EXECUTED_BASELINE_BUNDLE_ASSERTED','NO_EXECUTED_CORE12_BUNDLE_ASSERTED')
new=done();ast.parse(new)
# The actual terminal source is preserved; the inert template contains no invented actual outcome.
assignments={t.id:ast.literal_eval(n.value) for n in ast.parse(new).body if isinstance(n,ast.Assign) for t in n.targets if isinstance(t,ast.Name) and t.id in ['EXPECTED','CONTROL_BINDING']}
assert assignments=={'EXPECTED':None,'CONTROL_BINDING':None}
rep,assign,done=edit(oldSSH,'ssh')
rep('pdf-hebrew-punctuation-native-plan-r3-bound/postflight-r1','export-document-filename-core12-native-independent-template-r1')
rep('hebrew-punctuation-baseline-r1','document-filename-core12-r1',oldSSH.count('hebrew-punctuation-baseline-r1'))
rep('pinkha-hebrew-punctuation-native-readback-transport/1','pinkha-document-filename-core12-native-readback-transport/1')
assign('REMOTE_B64',repr(base64.b64encode(new.encode()).decode()))
assign('REMOTE_SHA',repr(H(new)))
rep('ACTUAL_BASELINE_RESULT_AND_INDEPENDENT_CLOSURE_VERIFIED','ACTUAL_CORE12_RESULT_AND_INDEPENDENT_CLOSURE_VERIFIED')
newSSH=done();ast.parse(newSSH)
def definitions(s):
 lines=s.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
before=definitions(old);after=definitions(new)
changed=sorted(k for k in before if before[k]!=after[k]);added=sorted(after.keys()-before.keys())
assert changed==['observed_methods','snapshots','source_binding'],changed
assert added==['retained_punctuation_binding'],added
assert definitions(oldSSH)==definitions(newSSH)
bindings={t.id:ast.literal_eval(n.value) for n in ast.parse(newSSH).body if isinstance(n,ast.Assign) for t in n.targets if isinstance(t,ast.Name) and t.id in ['REMOTE_B64','REMOTE_SHA']}
assert base64.b64decode(bindings['REMOTE_B64'],validate=True)==new.encode() and bindings['REMOTE_SHA']==H(new)
sourceContract={'schema':'pinkha-filename-core12-terminal-producer-contract/1','status':'SOURCE_ONLY_UNBOUND','producer':{'path':str(N/'document-filename-core12-controller-r1.py'),'bytes':len(nativeText.encode()),'sha256':H(nativeText)},'spec':{'path':str(N/'document-filename-core12-r1-spec.json'),'bytes':len(specText.encode()),'sha256':H(specText)},'actualParent':{'observer':{'path':str(P/'hebrew-punctuation-native-independent-r1.py'),'sha256':H(old)},'ssh':{'path':str(P/'hebrew-punctuation-native-independent-r1-ssh.py'),'sha256':H(oldSSH)}},'source':spec['source'],'qualifiedRoot':'83eac610282470663ef9ae493070ee4576f07d49','targetInputCount':300,'dependencyCount':417,'referenceCount':71,'referenceLogicalBytes':239563156,'methodPairs':spec['methodPairs'],'currentPunctuationSource':spec['previous']['source'],'currentPunctuationPhysicalSourceCount':297,'punctuationFixtureInNewTarget':False,'retainedPunctuationAfterField':'previous-punctuation-source-after.json','retainedPunctuationCustodyField':'previous-punctuation-cache-custody.json','historicalBundles':[{'key':k,'source':spec[k]['source'],'members':38,'actualMethods':spec[k]['actualMethods'],'passedMethods':spec[k]['passedMethods'],'failedMethods':spec[k]['failedMethods'],'assertionFailures':spec[k]['assertionFailures']} for k in ['previous','retainedNumberedCandidate','retainedOriginalReference','retainedOriginalNumberedBaseline']],'actualExpected':None,'actualControlBinding':None,'nativeInvocations':0,'MacInvocations':0,'newBinaryCountPolicy':'No prospective count invented. Complete actual manifest is bound by the actual result-controller SHA and its manifest SHA/count; full live/sealed map equality and file/executable counts remain mandatory. Every prior bundle stays exactly38 and sealed-only.','App2':'NOT_RUN','acceptanceScope':'CORE_FILENAME_HELPER12_ONLY'}
plan="""# Filename Core12 terminal-reader template

This is an inert source proposal. EXPECTED and CONTROL_BINDING are both null. The remote reader rejects these values before opening its output, and its strict SSH wrapper rejects them before writing stdin or creating an SSH child. No Mac, native, replay or resource allocation is authorized by this template.

The exact parent is the actually executed punctuation terminal reader b394/c797. All its process ownership, masked spawn/reap, permanent retirement, four-lock, 120/155-second, 256 MiB and bounded raw-readback routines remain byte-identical. Only snapshots, source_binding and observed_methods are adjusted for the new original 300-path Core12 cohort. The single new retained_punctuation_binding reads the original 297-path source and its actual red receipt, sealed38 and82 artifacts separately.

Core12 uses the original full PinkhaKit package and dependency417, with all71 original references239,563,156B. It uses exactly the12 declared class/method objects. The current target is Root83e's298 paths plus the filename helper/test2. The unmerged punctuation fixture is absent from that target and remains protected in its original297-source directory. No writer/helper/oracle source is replaced.

A terminal result may report passed methods, failed methods, compile/discovery failure, resolve-only failure, cancellation or partial execution. All native raw exit domains, exact event order and class/method pairs, summaries and diagnostic lines are retained. No-result/admission-only paths stop before inventing a result and require a separately actual-bound closure path. The observer's own success means the actual result and its custody/closure were verified; Core12 acceptance is computed separately and can remain false.

The new native bundle's future member count is not invented. Its complete manifest/count/hash must match the SHA-bound actual result and every current live and sealed node, including regular-file and executable-member counts. All four prior bundles remain exactly38 nodes and sealed-only: punctuation2FAIL20, numbered candidate10PASS, original reference1PASS, and original numbered baseline2FAIL8. No older manifest is applied to the newer live output.

The original punctuation source297, all82 artifacts3,141,784B and sealed38 are independently re-read against the immutable original receipt. The actual native producer's previous-punctuation-source-after.json and previous-punctuation-cache-custody.json are retained and matched exactly. This contributes the retainedPunctuationStable AND guard; an ended lease does not prove release.

All four filename product/test sources are checked for exact bytes and Git identity. This is source identity only: genuine AnytypeTests App2, adapter/PDF/DOCX payload behavior, full App/save/ACK/Undo/device, copy804 and color69 remain unqualified. The template only labels CORE_FILENAME_HELPER12_ONLY acceptance.

After an actual authorized native outcome, bind its exact outer result/receipt/lease identities and the actually executed spec/wrapper hashes, review the whole indexed inverse and public bytes, and only then use a separately authorized observer invocation. No run is implied here. Existing source160 MiB/256 MiB remains; no new native/custody forecast is allocated.
"""
files={'document-filename-core12-native-independent-template-r1.py':new,
'document-filename-core12-native-independent-template-r1-ssh.py':newSSH,
'producer-contract-r1.json':canon(sourceContract),
'full-inverse-and-source-proof-r1.json':canon({'schema':'pinkha-filename-core12-terminal-whole-inverse/1','files':operations,'definitions':{'parentAllASTDefinitions':len(before),'changed':changed,'added':added,'unchanged':sorted(k for k in before if k not in changed),'sshAllNineExact':True,'sshDefinitions':len(definitions(oldSSH))},'nativeInvocations':0,'MacInvocations':0}),
'observer.diff':''.join(difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),fromfile='actual-punctuation-b394.py',tofile='filename-core12-unbound.py')),
'ssh.diff':''.join(difflib.unified_diff(oldSSH.splitlines(keepends=True),newSSH.splitlines(keepends=True),fromfile='actual-punctuation-c797-ssh.py',tofile='filename-core12-unbound-ssh.py')),
'PLAN.md':plan}
D.mkdir();rows=[]
for name,s in files.items():
 b=s.encode()
 with (D/name).open('xb') as f:f.write(b)
 rows.append({'name':name,'bytes':len(b),'sha256':H(b),'gitBlob':blob(b)})
with (D/'publication-manifest-r1.json').open('xb') as f:f.write(canon({'schema':'pinkha-filename-core12-terminal-publication/1','files':rows,'status':'SOURCE_ONLY_UNBOUND'}).encode())
print(json.dumps({'directory':str(D),'files':rows,'observerEdits':len(operations['observer']['edits']),'sshEdits':len(operations['ssh']['edits']),'definitions':{'parent':len(before),'changed':changed,'added':added,'ssh':len(definitions(oldSSH))},'runtimeExecuted':False}))
