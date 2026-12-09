import pathlib,json,hashlib,collections,re,datetime,ast,copy
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'pdf-shared-documents-core18-native-preparation-r1'
D=E/'parser-r3-observed-shared18-boundary'
F=E/'terminal-read-r1'
P=B/'pdf-original-callout-native10-preparation-r1/parser-r2-observed-failed-boundary'
def desc(p):
 b=p.read_bytes()
 return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
rawPath=F/'actual-selected-originals/swift-test.log';raw=rawPath.read_bytes()
assert len(raw)==130353 and hashlib.sha256(raw).hexdigest()=='bf5d7ec0462a8311eb6823cf2227c09050faa5b0b8facfd2b59ec2502ca0e731'
receiptPath=F/'actual-selected-originals/receipt.json';actual=json.loads(receiptPath.read_bytes())
assert actual['exitCode']==0 and actual['nativeAcceptance'] is False
sourcePath=E/'native-bound-r3/run-shared-documents-core18-mac1-cold-r1.py'
source=sourcePath.read_text()
assert hashlib.sha256(source.encode()).hexdigest()=='b049cc0a87117bf6297cf08b5ac0a5f503b6e13c13da58b8c6fa8e40b2f1603e'
specPath=E/'native-bound-r3/native-spec-shared-documents-core18-cold-r1.json'
spec=json.loads(specPath.read_bytes());expected=spec['expectedMethods']
assert expected==actual['expectedMethods'] and len(expected)==len(set(expected))==18
counter_source='\n'.join(x for x in source.splitlines() if x.startswith('startedNames=') or x.startswith('passedNames='))+'\n'
assert len(counter_source.splitlines())==2
native_tree=ast.parse(source)
predicates=[n for n in native_tree.body if isinstance(n,ast.Assign) and isinstance(n.value,ast.BoolOp) and any(isinstance(t,ast.Subscript) and isinstance(t.value,ast.Name) and t.value.id=='receipt' and isinstance(t.slice,ast.Constant) and t.slice.value=='nativeAcceptance' for t in n.targets)]
assert len(predicates)==1
predicate_source=ast.get_source_segment(source,predicates[0])
fragmentPath=D/'strict-original-interleaving-fragment-r3.py'
fragment=fragmentPath.read_text()
assert hashlib.sha256(fragment.encode()).hexdigest()=='db0dee09dfaef07308646a66205b943877ca7555e767d32aae06e422b0b26b36'
diagnosticPath=F/'original-parser-interleaving-diagnostic-shared18-r1.json'
diagnostic=json.loads(diagnosticPath.read_bytes())
recordStart=diagnostic['recordStart'];recordEnd=diagnostic['recordEndExclusive']
warningStart=diagnostic['warningStart'];warningEnd=diagnostic['warningEndExclusive']
warning=raw[warningStart:warningEnd];record=raw[recordStart:recordEnd]
assert (recordStart,recordEnd,warningStart,warningEnd)==(127793,128174,127913,128144) and len(warning)==231
plain=raw[:warningStart]+raw[warningEnd:]
assert plain[:warningStart]+warning+plain[warningStart:]==raw
protected=[rawPath,receiptPath,sourcePath,specPath,fragmentPath,D/'whole-original-shared18-warning-profile-source-inverse-r1.json',diagnosticPath,F/'complete-actual-original-terminal-read-intake-r1.json',P/'strict-original-interleaving-fragment-r2.py',P/'source-controls-checker-r1.py',P/'actual-original-parser-source-controls-r1.json']
before=[desc(p) for p in protected]
def counts(data):
 ns={'re':re,'logText':data.decode()};exec(compile(counter_source,'exact-original-counter-lines','exec'),ns)
 started=ns['startedNames'];passed=ns['passedNames']
 return {'starts':len(started),'passes':len(passed),'exactStarted':collections.Counter(started)==collections.Counter(expected),'exactPassed':collections.Counter(passed)==collections.Counter(expected),'strictPass':collections.Counter(started)==collections.Counter(expected) and collections.Counter(passed)==collections.Counter(expected) and 'Executed 18 tests, with 0 failures' in ns['logText']}


original=counts(raw)
assert original['starts']==18 and original['passes']==17 and not original['strictPass']
assert counts(plain)['strictPass']
startmatch=re.search(rb"(?m)^Test Case '-\[(?:\w+\.)?PinkhaResearchSharedDocuments(?:Retry)?Tests test\w+\]' started\.\n",plain)
passmatch=re.search(rb"(?m)^Test Case '-\[(?:\w+\.)?PinkhaResearchSharedDocuments(?:Retry)?Tests test\w+\]' passed \([^\n]+\n",plain)
assert startmatch and passmatch
target=diagnostic['exactDerivedRecord'].encode()
assert target in plain
cases=[
 ('authentic-complete-current-log',raw,0,True,1),
 ('already-exact-derived-records',plain,0,True,0),
 ('changed-warning-not-normalized',raw[:warningStart]+warning.replace(b'deprecated',b'Deprecated',1)+raw[warningEnd:],0,False,0),
 ('missing-warning-LF-not-normalized',raw[:warningStart]+warning[:-1]+raw[warningEnd:],0,False,0),
 ('non-record-boundary-refused',raw[:recordStart]+b'X'+raw[recordStart:],0,False,None),
 ('changed-exact-record-duration-refused',raw[:recordStart]+record.replace(b'(0.000 seconds)',b'(0.001 seconds)',1)+raw[recordEnd:],0,False,None),
 ('changed-exact-record-state-refused',raw[:recordStart]+record.replace(b"]' passed (",b"]' failed (",1)+raw[recordEnd:],0,False,None),
 ('unexpected-original-method-rejected',plain.replace(target,target.replace(b'testCapturePairRequiresDistinctCanonicalSourcesAndExactScope',b'testUnexpectedSharedDocumentMethod'),1),0,False,0),
 ('second-observed-interleaving-refused',raw+record,0,False,None),
 ('duplicate-original-passed-record-rejected',plain+passmatch.group(0),0,False,0),
 ('missing-original-start-rejected',plain[:startmatch.start()]+plain[startmatch.end():],0,False,0),
 ('nonzero-command-exit-retains-failure',raw,1,False,1),
 ('ordinary-warning-outside-record-preserved',warning+plain,0,True,0),
 ('missing-whole-suite-zero-marker-rejected',plain.replace(b'Executed 18 tests, with 0 failures',b'Executed 18 tests, with 1 failures'),0,False,0)
]
results=[]
for name,data,exitCode,want,wantCount in cases:
 evidence=D/'focused-controls-private-r2'/name;evidence.mkdir(parents=True,exist_ok=False);(evidence/'swift-test.log').write_bytes(data)
 receipt={'logSHA256':hashlib.sha256(data).hexdigest(),'exitCode':exitCode}
 ns={'evidence':evidence,'receipt':receipt,'expectedNames':expected,'hashlib':hashlib,'re':re,'json':json}
 error=None;view=None;result=None;accepted=False;methodRows=None
 try:
  exec(compile(fragment,'exact-original-three-profile-parser-fragment','exec'),ns)
  view=ns['strictLogView'];result=counts(view)
  predicateNS={'receipt':receipt,'re':re,'collections':collections,'expectedNames':expected,'logText':view.decode()}
  exec(compile(counter_source,'unchanged-executed-controller-counter-lines','exec'),predicateNS)
  exec(compile(predicate_source,'unchanged-executed-native-acceptance-predicate','exec'),predicateNS)
  accepted=receipt['nativeAcceptance']
  methodRows={'started':predicateNS['startedNames'],'passed':predicateNS['passedNames']}
 except AssertionError as e:
  error=str(e);accepted=False
 assert accepted==want,(name,accepted,want,error,result)
 if wantCount is not None and view is not None:assert len(receipt['originalStrictParserDerivedView']['normalizations'])==wantCount
 assert (evidence/'swift-test.log').read_bytes()==data
 if name=='ordinary-warning-outside-record-preserved':assert view==warning+plain
 results.append({'name':name,'expectedProspectiveOriginalPredicate':want,'actualProspectiveOriginalPredicate':accepted,'localExitCodeInput':exitCode,'inputBytes':len(data),'inputSHA256':hashlib.sha256(data).hexdigest(),'rawUnchanged':True,'counterResult':result,'methodRows':methodRows,'refusal':error,'derivedView':receipt.get('originalStrictParserDerivedView')})
assert len(results)==14 and results[0]['derivedView']['viewSHA256']==hashlib.sha256(plain).hexdigest()
assert before==[desc(p) for p in protected]
gateNames=['inputsUnchanged','dependencyUnchanged','configurationUnchanged','oldSourcePointersUnchanged','priorHeadingPointersUnchanged','priorStudyPointersUnchanged','priorExcerptPointersUnchanged','originalContractsUnchanged','ownedRetentionPinUnchanged','coldOriginalPackageUnchanged','coldOriginal417ProvenanceUnchanged','oldWarmPathStillAbsent','oldDownloadsRootMetadataUnchanged','nativeProcessClosureVerified']
assert all(actual[k] is True for k in gateNames)
assert actual['ownNativeAfter']==[] and actual.get('timeout') is None
proof={'schema':'pinkha-original-shared18-authentic-parser-focused-regression/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'One focused GCP parser-source regression on the complete physically retained current log and explicit corruptions; no Native rerun, Swift, Mac or product test execution','originalLog':desc(rawPath),'originalReceipt':desc(receiptPath),'originalController':desc(sourcePath),'originalSpec':desc(specPath),'fragment':desc(fragmentPath),'originalCounterSource':counter_source,'originalNativeAcceptancePredicate':predicate_source,'fullExpected18Methods':expected,'originalStrictRawResult':original,'originalActualNativeAcceptance':False,'originalActualOuterExit':1,'originalActualNativeExit':0,'actualReceiptGatesRetained':{k:actual[k] for k in gateNames},'originalWholeTerminalCustody':desc(F/'complete-actual-original-terminal-read-intake-r1.json'),'cases':results,'all14ExpectedOutcomesObserved':True,'protectedBefore':before,'protectedAfter':[desc(p) for p in protected],'old23ControlsRetainedNotRerun':desc(P/'actual-original-parser-source-controls-r1.json'),'sourceConclusion':'Exact new profile repairs only the authentic record; original expected identities, counters, command-exit and suite predicate remain unchanged. Root actual qualification remains separate.','nativeAcceptanceOverride':False,'NativeReplay':False,'resourceRelease':False}
p=D/'actual-original-shared18-focused-parser-regression-r2.json'
b=(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode()
assert not p.exists();p.write_bytes(b)
print(json.dumps({'proof':desc(p),'controls':len(results),'originalRawStartsPasses':[original['starts'],original['passes']],'firstProspectivePredicate':results[0]['actualProspectiveOriginalPredicate'],'firstDerivedView':results[0]['derivedView'],'allOriginalInputsUnchanged':True,'NativeReplay':False}))
