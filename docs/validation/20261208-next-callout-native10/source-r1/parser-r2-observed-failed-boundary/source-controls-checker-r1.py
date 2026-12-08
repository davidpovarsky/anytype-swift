import pathlib,json,hashlib,collections,re,datetime
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
S=B/'source-study-navigation-preclaim/native27-original-route-r1'
D=B/'pdf-original-callout-native10-preparation-r1/parser-r2-observed-failed-boundary'
raw=(S/'terminal-read-r1/actual-selected-originals/swift-test.log').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='c045c62cae9f42aa0b3672f34b478d5c57a85c89c0fe77b77793cfcff0620c46'
source=(S/'native-bound-r1/run-source-study27-mac1-cold-r1.py').read_text()
spec=json.loads((S/'native-bound-r1/native-spec-source-study27-cold-r1.json').read_bytes())
expected=spec['expectedMethods']
assert len(expected)==27 and all(isinstance(x,str) for x in expected)
counter_source='\n'.join(x for x in source.splitlines() if x.startswith('startedNames=') or x.startswith('passedNames='))+'\n'
assert len(counter_source.splitlines())==2
fragment=(D/'strict-original-interleaving-fragment-r2.py').read_text()
assert hashlib.sha256(fragment.encode()).hexdigest()=='bca1103a21c5d49a84c0da284a89902200e51d9c3341dda2941eece736ac9af7'
def counts(data):
 ns={'re':re,'logText':data.decode()};exec(compile(counter_source,'exact-original-counter-lines','exec'),ns)
 started=ns['startedNames'];passed=ns['passedNames']
 return {'starts':len(started),'passes':len(passed),'exactStarted':collections.Counter(started)==collections.Counter(expected),'exactPassed':collections.Counter(passed)==collections.Counter(expected),'strictPass':collections.Counter(started)==collections.Counter(expected) and collections.Counter(passed)==collections.Counter(expected) and 'Executed 27 tests, with 0 failures' in ns['logText']}
warning=raw[130336:130567];record=raw[130327:130715];plain=raw[:130336]+raw[130567:]
original=counts(raw);wrong230=counts(raw[:130336]+raw[130566:])
assert original['starts']==27 and original['passes']==26 and not original['strictPass']
assert wrong230['starts']==27 and wrong230['passes']==26 and not wrong230['strictPass']
startmatch=re.search(rb"(?m)^Test Case '-\[(?:\w+\.)?PinkhaResearchSourceStudy(?:Navigation)?Tests test\w+\]' started\.\n",plain)
passmatch=re.search(rb"(?m)^Test Case '-\[(?:\w+\.)?PinkhaResearchSourceStudy(?:Navigation)?Tests test\w+\]' passed \([^\n]+\n",plain)
assert startmatch and passmatch
cases=[
 ('actual-retained-interleaving',raw,True,1),
 ('already-uninterleaved-original-events',plain,True,0),
 ('altered-warning-not-normalized',raw[:130336]+warning.replace(b'deprecated',b'Deprecated',1)+raw[130567:],False,0),
 ('missing-warning-LF-refused',raw[:130336]+warning[:-1]+raw[130567:],False,0),
 ('non-record-boundary-refused',raw[:130327]+b'X'+raw[130327:],False,None),
 ('incomplete-record-suffix-refused',raw[:130714]+raw[130715:],False,None),
 ('failed-method-never-reconstructed',raw[:130327]+record.replace(b"]' passed (",b"]' failed (",1)+raw[130715:],False,None),
 ('unknown-selected-method-refused',raw[:130327]+record.replace(b'testPreviousNextRefreshAndRequestTokensRetireAuthorityBeforeAwaitedWork',b'testUnknown',1)+raw[130715:],False,None),
 ('duplicate-passed-method-rejected',plain+passmatch.group(0),False,0),
 ('missing-original-start-rejected',plain[:startmatch.start()]+plain[startmatch.end():],False,0),
 ('second-interleaving-refused',raw+record,False,None),
 ('ordinary-warning-outside-record-preserved',warning+plain,True,0)
]
results=[]
for name,data,want,want_count in cases:
 evidence=D/'controls-private-r1'/name;evidence.mkdir(parents=True,exist_ok=False);(evidence/'swift-test.log').write_bytes(data)
 receipt={'logSHA256':hashlib.sha256(data).hexdigest()}
 ns={'evidence':evidence,'receipt':receipt,'expectedNames':expected,'hashlib':hashlib,'re':re,'json':json}
 error=None;view=None;result=None
 try:
  exec(compile(fragment,'exact-future-original-parser-fragment','exec'),ns)
  view=ns['strictLogView'];result=counts(view);accepted=result['strictPass']
 except AssertionError as e:
  error=str(e);accepted=False
 assert accepted==want,(name,accepted,want,error,result)
 if want_count is not None and view is not None:assert len(receipt['originalStrictParserDerivedView']['normalizations'])==want_count
 assert (evidence/'swift-test.log').read_bytes()==data
 row={'name':name,'expectedStrictAcceptance':want,'actualStrictAcceptance':accepted,'inputBytes':len(data),'inputSHA256':hashlib.sha256(data).hexdigest(),'rawUnchanged':True,'counterResult':result,'refusal':error,'derivedView':receipt.get('originalStrictParserDerivedView')}
 results.append(row)
assert results[0]['derivedView']['viewSHA256'].startswith('6d05e23c')

calloutRoot=B/'pdf-original-callout-native10-preparation-r1/baseline/terminal-read-r1'
callout=(calloutRoot/'actual-selected-originals/swift-test.log').read_bytes()
assert len(callout)==129463 and hashlib.sha256(callout).hexdigest()=='40a82d66f2b7d1373364d2d0d9d9d6d3d338670481798591b57028599e70e8a3'
metadata=json.JSONDecoder().raw_decode((calloutRoot/'actual-callout10-baseline-terminal-r1.json').read_text())[0]
calloutExpected=metadata['expectedTestMethods'];assert len(calloutExpected)==10
failedRecord=callout[126969:127349];assert len(failedRecord)==380 and hashlib.sha256(failedRecord).hexdigest()=='1d13e41a9e97f0b94f54500f650760e1189b1441298a73ca00efa9cbb0e70193'
failedWarning=callout[126972:127203];assert failedWarning==warning
calloutPlain=callout[:126972]+callout[127203:]
calloutCases=[
 ('actual-retained-failed-record',callout,True,1),
 ('already-uninterleaved-failing-original-events',calloutPlain,True,0),
 ('changed-failed-warning-preserves-incomplete-raw',callout[:126972]+failedWarning.replace(b'deprecated',b'Deprecated',1)+callout[127203:],False,0),
 ('missing-failed-warning-LF-preserves-incomplete-raw',callout[:126972]+failedWarning[:-1]+callout[127203:],False,0),
 ('failed-record-nonboundary-refused',callout[:126969]+b'X'+callout[126969:],False,None),
 ('failed-record-unterminated-refused',callout[:127348]+callout[127349:],False,None),
 ('failed-record-unknown-method-refused',callout[:126969]+failedRecord.replace(b'testNativeImageIconIDIsExplicitlyRefusedAndNeverReplacedByAnEmoji',b'testUnknown',1)+callout[127349:],False,None),
 ('unobserved-passed-Tes-profile-refused',callout[:126969]+failedRecord.replace(b"]' failed (",b"]' passed (",1)+callout[127349:],False,None),
 ('changed-failed-record-duration-refused',callout[:126969]+failedRecord.replace(b'(0.000 seconds)',b'(0.001 seconds)',1)+callout[127349:],False,None),
 ('second-known-record-interleaving-refused',callout+failedRecord,False,None),
 ('ordinary-warning-before-failed-suite-preserved',warning+calloutPlain,True,0)
]
failedResults=[]
for name,data,wantComplete,wantCount in calloutCases:
 evidence=D/'failed-boundary-controls-private-r1'/name;evidence.mkdir(parents=True,exist_ok=False);(evidence/'swift-test.log').write_bytes(data)
 receipt={'logSHA256':hashlib.sha256(data).hexdigest()}
 ns={'evidence':evidence,'receipt':receipt,'expectedNames':calloutExpected,'hashlib':hashlib,'re':re,'json':json};view=None;error=None;methodRows=None;complete=False;strictPass=False
 try:
  exec(compile(fragment,'exact-original-parser-known-two-profile-fragment','exec'),ns)
  view=ns['strictLogView'];text=view.decode()
  methodRows={state:[".".join(row) for row in re.findall(r"Test Case '-\[(?:\w+\.)?(PinkhaDOCXCalloutExportTests) (test\w+)\]' "+state,text)] for state in ('started','passed','failed')}
  complete=collections.Counter(methodRows['started'])==collections.Counter(calloutExpected) and collections.Counter(methodRows['passed']+methodRows['failed'])==collections.Counter(calloutExpected) and len(methodRows['passed'])==3 and len(methodRows['failed'])==7
  strictPass=collections.Counter(methodRows['started'])==collections.Counter(calloutExpected) and collections.Counter(methodRows['passed'])==collections.Counter(calloutExpected) and 'Executed 10 tests, with 0 failures' in text
 except AssertionError as e:error=str(e)
 assert complete==wantComplete and strictPass is False,(name,complete,strictPass,error,methodRows)
 if wantCount is not None and view is not None:assert len(receipt['originalStrictParserDerivedView']['normalizations'])==wantCount
 assert (evidence/'swift-test.log').read_bytes()==data
 failedResults.append({'name':name,'expectedCompleteFailingWitnesses':wantComplete,'actualCompleteFailingWitnesses':complete,'strictNativePass':strictPass,'inputBytes':len(data),'inputSHA256':hashlib.sha256(data).hexdigest(),'rawUnchanged':True,'methodRows':methodRows,'refusal':error,'derivedView':receipt.get('originalStrictParserDerivedView')})
assert failedResults[0]['derivedView']['viewSHA256']=='ea78dc0e90416a5567aa1b593fe38f41c76c2436aebf47e626af1eedc5831086'

proof={'schema':'pinkha-original-interleaving-source-controls/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'GCP Python parsing of retained genuine original Study27 and failed Callout10 logs only; no Swift, Native or Callout test execution','originalLogSHA256':hashlib.sha256(raw).hexdigest(),'originalStrictResult':original,'incorrect230ByteRemovalStillFails':wrong230,'fragmentSHA256':hashlib.sha256(fragment.encode()).hexdigest(),'exactOriginalCounterSource':counter_source,'actualSourceControls':results,'all12ExpectedOutcomesObserved':True,'calloutFailedBoundaryControls':failedResults,'all11FailedBoundaryOutcomesObserved':True,'all23ExpectedOutcomesObserved':True,'rawLogUnchanged':(S/'terminal-read-r1/actual-selected-originals/swift-test.log').read_bytes()==raw,'Native':False}
p=D/'actual-original-parser-source-controls-r1.json';b=(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode();assert not p.exists();p.write_bytes(b);print(json.dumps({'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'controls':len(results)+len(failedResults),'actualDerivedView':results[0]['derivedView']}))
