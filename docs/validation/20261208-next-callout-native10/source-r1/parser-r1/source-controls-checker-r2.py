import pathlib,json,hashlib,collections,re,datetime
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
S=B/'source-study-navigation-preclaim/native27-original-route-r1'
D=B/'pdf-original-callout-native10-preparation-r1/parser-r1'
raw=(S/'terminal-read-r1/actual-selected-originals/swift-test.log').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='c045c62cae9f42aa0b3672f34b478d5c57a85c89c0fe77b77793cfcff0620c46'
source=(S/'native-bound-r1/run-source-study27-mac1-cold-r1.py').read_text()
spec=json.loads((S/'native-bound-r1/native-spec-source-study27-cold-r1.json').read_bytes())
expected=spec['expectedMethods']
assert len(expected)==27 and all(isinstance(x,str) for x in expected)
counter_source='\n'.join(x for x in source.splitlines() if x.startswith('startedNames=') or x.startswith('passedNames='))+'\n'
assert len(counter_source.splitlines())==2
fragment=(D/'strict-original-interleaving-fragment-r1.py').read_text()
assert hashlib.sha256(fragment.encode()).hexdigest()=='0038976790f6376f213c180890a3a45244f2c2513c5462c722cd8348fbf00ebb'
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
proof={'schema':'pinkha-original-interleaving-source-controls/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'GCP Python parsing of the retained genuine original Study27 log only; no Swift, Native or Callout test execution','originalLogSHA256':hashlib.sha256(raw).hexdigest(),'originalStrictResult':original,'incorrect230ByteRemovalStillFails':wrong230,'fragmentSHA256':hashlib.sha256(fragment.encode()).hexdigest(),'exactOriginalCounterSource':counter_source,'actualSourceControls':results,'all12ExpectedOutcomesObserved':True,'rawLogUnchanged':(S/'terminal-read-r1/actual-selected-originals/swift-test.log').read_bytes()==raw,'Native':False}
p=D/'actual-original-parser-source-controls-r1.json';b=(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode();assert not p.exists();p.write_bytes(b);print(json.dumps({'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'controls':len(results),'actualDerivedView':results[0]['derivedView']}))
