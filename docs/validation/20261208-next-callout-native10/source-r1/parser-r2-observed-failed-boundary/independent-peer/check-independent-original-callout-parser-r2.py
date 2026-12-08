import pathlib,json,hashlib,ast,re,collections,datetime
E=pathlib.Path(__file__).parent
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'pdf-original-callout-native10-preparation-r1'
P=D/'parser-r2-observed-failed-boundary'
FIXED='b866b6a3044df268c574b0e2507f727d33dd0e3d'
def digest(b):return hashlib.sha256(b).hexdigest()
def row(p):
 b=p.read_bytes()
 return {'path':str(p),'bytes':len(b),'sha256':digest(b),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def write_new(p,obj):
 b=(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
 with p.open('xb') as f:f.write(b)
 return row(p)
def func(src,name):
 tree=ast.parse(src);n=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
 return ''.join(src.splitlines(keepends=True)[n.lineno-1:n.end_lineno])
inputs=json.loads((E/'fixed-public-original-inputs.private.json').read_bytes())
assert inputs['commit']==FIXED and len(inputs['publicBodies'])==5
public=[]
for name,item in inputs['publicBodies'].items():
 b=item['content'].encode('utf-8');p=P/name
 r=row(p)
 assert p.read_bytes()==b and r['gitBlob']==item['sha'],name
 public.append(r)
inv=json.loads((P/'whole-original-parser-failed-boundary-source-inverse-r1.json').read_bytes())
protected=[]
for r in inv['allOriginalProtectedInputs']:
 p=pathlib.Path(r['path']);actual=row(p)
 assert actual==r
 protected.append(actual)
assert len(protected)==8
chains=[]
for chain in inv['chains']:
 original=pathlib.Path(chain['original']['path']).read_bytes()
 candidate=pathlib.Path(chain['candidate']['path']).read_bytes()
 assert row(pathlib.Path(chain['original']['path']))==chain['original']
 assert row(pathlib.Path(chain['candidate']['path']))==chain['candidate']
 cur=original.decode()
 for index,op in enumerate(chain['operations']):
  at=op['offset'];old=op['old'];new=op['new']
  assert cur[at:at+len(old)]==old,(index,'forward')
  cur=cur[:at]+new+cur[at+len(old):]
 assert cur.encode()==candidate
 for index,op in reversed(list(enumerate(chain['operations']))):
  at=op['offset'];old=op['old'];new=op['new']
  assert cur[at:at+len(new)]==new,(index,'inverse')
  cur=cur[:at]+old+cur[at+len(new):]
 assert cur.encode()==original
 chains.append({'original':chain['original'],'candidate':chain['candidate'],'operations':len(chain['operations']),'wholeForwardEqual':True,'wholeInverseEqual':True})
assert [x['operations'] for x in chains]==[6,7]
oldsource=(D/'parser-r1/source-controls-checker-r2.py').read_text()
newsource=(P/'source-controls-checker-r1.py').read_text()
oldfunc=func(oldsource,'counts');newfunc=func(newsource,'counts')
assert oldfunc==newfunc
start='cases=[\n'
stop="assert results[0]['derivedView']['viewSHA256'].startswith('6d05e23c')\n"
oldcases=oldsource[oldsource.index(start):oldsource.index(stop)+len(stop)]
newcases=newsource[newsource.index(start):newsource.index(stop)+len(stop)]
assert oldcases==newcases
oldproof=json.loads((D/'parser-r1/actual-original-parser-source-controls-r1.json').read_bytes())
proof=json.loads((P/'actual-original-parser-source-controls-r1.json').read_bytes())
assert proof['Native'] is False and proof['all23ExpectedOutcomesObserved'] is True
assert len(proof['actualSourceControls'])==12 and len(proof['calloutFailedBoundaryControls'])==11
assert oldproof['exactOriginalCounterSource']==proof['exactOriginalCounterSource']
oldresults=[]
for old,new in zip(oldproof['actualSourceControls'],proof['actualSourceControls']):
 for key in ('name','inputBytes','inputSHA256','expectedStrictAcceptance','actualStrictAcceptance','rawUnchanged','counterResult'):
  assert old[key]==new[key],(new['name'],key)
 assert bool(old['refusal'])==bool(new['refusal'])
 if old['derivedView'] is None:assert new['derivedView'] is None
 else:
  a=dict(old['derivedView']);b=dict(new['derivedView']);a.pop('boundary');b.pop('boundary');assert a==b
 oldresults.append({'name':new['name'],'inputSHA256':new['inputSHA256'],'originalExpectedAcceptance':old['expectedStrictAcceptance'],'currentAcceptance':new['actualStrictAcceptance'],'completeCounterResultsEqual':True,'refusalRemainsRefusal':bool(new['refusal']),'derivedBytesAndWitnessesEqual':True})
controlrows=[]
for group,folder in [('actualSourceControls','controls-private-r1'),('calloutFailedBoundaryControls','failed-boundary-controls-private-r1')]:
 for r in proof[group]:
  p=P/folder/r['name']/'swift-test.log';rr=row(p)
  assert rr['bytes']==r['inputBytes'] and rr['sha256']==r['inputSHA256'] and r['rawUnchanged'] is True
  if r['derivedView'] is not None:
   audit=json.loads((p.parent/'xctest-log-derived-view.json').read_bytes())
   assert audit==r['derivedView']
   assert audit['rawSHA256']==rr['sha256'] and audit['rawBytes']==rr['bytes'] and audit['originalRawPreserved'] is True
  if group=='calloutFailedBoundaryControls':
   assert r['strictNativePass'] is False and r['actualCompleteFailingWitnesses']==r['expectedCompleteFailingWitnesses']
  else:assert r['actualStrictAcceptance']==r['expectedStrictAcceptance']
  controlrows.append({'group':group,'name':r['name'],'fullInput':rr,'storedAuditEqualsProof':r['derivedView'] is not None,'producerExpectedOutcomeMet':True,'calloutStrictNativePass':r.get('strictNativePass')})
assert len(controlrows)==23
stdout=P/'source-controls.stdout.txt';stderr=P/'source-controls.stderr.txt'
out=json.loads(stdout.read_text())
assert stderr.read_bytes()==b''
assert out['sha256']==row(P/'actual-original-parser-source-controls-r1.json')['sha256'] and out['controls']==23
rawpath=D/'baseline/terminal-read-r1/actual-selected-originals/swift-test.log'
raw=rawpath.read_bytes();assert len(raw)==129463 and digest(raw)=='40a82d66f2b7d1373364d2d0d9d9d6d3d338670481798591b57028599e70e8a3'
metadata=json.JSONDecoder().raw_decode((D/'baseline/terminal-read-r1/actual-callout10-baseline-terminal-r1.json').read_text())[0]
expected=metadata['expectedTestMethods'];assert len(expected)==10 and len(set(expected))==10
record=raw[126969:127349];warning=raw[126972:127203];derived=raw[:126972]+raw[127203:]
assert len(record)==380 and digest(record)=='1d13e41a9e97f0b94f54500f650760e1189b1441298a73ca00efa9cbb0e70193'
assert len(warning)==231 and digest(warning)=='8d13865527b64b7506e0c65bc7df4ac68841c6d2c6329546be9de001355584bb'
assert digest(derived)=='ea78dc0e90416a5567aa1b593fe38f41c76c2436aebf47e626af1eedc5831086'
fragment=(P/'strict-original-interleaving-fragment-r2.py').read_text()
profiles=ast.literal_eval(next(n.value for n in ast.parse(fragment).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='knownInterleavingProfiles' for t in n.targets)))
exactrecord=record[:3]+record[3+231:]
assert profiles==[(b'Test Case',b'passed',None),(b'Tes',b'failed',exactrecord)]
assert exactrecord==b"Test Case '-[PinkhaKitTests.PinkhaDOCXCalloutExportTests testNativeImageIconIDIsExplicitlyRefusedAndNeverReplacedByAnEmoji]' failed (0.000 seconds).\n"
parseRows=[]
for label,path,want in [
 ('original-passed-profile',D/'parser-r1/strict-original-interleaving-fragment-r1.py',(10,3,6,0)),
 ('current-exact-failed-profile',P/'strict-original-interleaving-fragment-r2.py',(10,3,7,1))]:
 evidence=E/'complete-retained-log-parse.private'/label
 evidence.mkdir(parents=True,exist_ok=False)
 with (evidence/'swift-test.log').open('xb') as f:f.write(raw)
 receipt={'logSHA256':digest(raw)}
 ns={'evidence':evidence,'receipt':receipt,'expectedNames':expected,'hashlib':hashlib,'re':re,'json':json}
 exec(compile(path.read_bytes(),str(path),'exec'),ns)
 view=ns['strictLogView'];text=view.decode()
 methods={state:['.'.join(x) for x in re.findall(r"(?m)^Test Case '-\[(?:\w+\.)?(PinkhaDOCXCalloutExportTests) (test\w+)\]' "+state+r"\b",text)] for state in ('started','passed','failed')}
 counts=tuple(len(methods[x]) for x in ('started','passed','failed'))+(len(receipt['originalStrictParserDerivedView']['normalizations']),)
 assert counts==want
 assert collections.Counter(methods['started'])==collections.Counter(expected)
 complete=collections.Counter(methods['passed']+methods['failed'])==collections.Counter(expected)
 strictpass=collections.Counter(methods['passed'])==collections.Counter(expected) and 'Executed 10 tests, with 0 failures' in text
 assert strictpass is False and complete==(label=='current-exact-failed-profile')
 assert (evidence/'swift-test.log').read_bytes()==raw and rawpath.read_bytes()==raw
 if label=='current-exact-failed-profile':
  assert view==derived and receipt['originalStrictParserDerivedView']==proof['calloutFailedBoundaryControls'][0]['derivedView']
 else:assert view==raw
 parseRows.append({'profile':label,'source':row(path),'counts':{'started':counts[0],'passed':counts[1],'failed':counts[2],'normalizations':counts[3]},'fullMethodRows':methods,'exactCompleteFailingWitnessSet':complete,'strictNativePass':strictpass,'derivedView':receipt['originalStrictParserDerivedView'],'originalRawUnchanged':True,'scope':'One pure GCP parse of the full retained original log; no test process or Native execution'})
assert [row(pathlib.Path(r['path'])) for r in protected]==protected
assert [row(pathlib.Path(r['path'])) for r in public]==public
for r in controlrows:assert row(pathlib.Path(r['fullInput']['path']))==r['fullInput']
result={'schema':'pinkha-engine-independent-callout-parser-source-peer/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'reviewer':{'agent':'agent-e5f3e53795564c35a8d9e0db3f7368b4','run':'chat-3c33b21eeb3f4aae90058dc1f3074308','conversation':'conv-255b921ab603498188a57fe1ea49dfdb'},
 'fixedGitCommit':FIXED,'completePublicBodies':public,'completePublicBytes':sum(x['bytes'] for x in public),
 'indexedWholeForwardReverseChains':chains,'handoffCountClarification':'Authoritative inverse contains 6 fragment and 7 checker operations; producer confirmed the earlier chat 6+8 was a reporting mistake. No source or inverse changed.',
 'originalCountsHelper':{'bytes':len(oldfunc.encode()),'sha256':digest(oldfunc.encode()),'byteExact':True},
 'originalTwelveCasesAndLoop':{'bytes':len(oldcases.encode()),'sha256':digest(oldcases.encode()),'byteExact':True},
 'originalExactCounterLines':proof['exactOriginalCounterSource'],'oldTwelveOutcomeComparisons':oldresults,
 'producerRetainedTwentyThreeControlInputs':controlrows,'producerOriginalControlsProof':row(P/'actual-original-parser-source-controls-r1.json'),
 'producerStdout':row(stdout),'producerStderr':row(stderr),'producerAll23ActualOutcomesVerifiedWithoutRerun':True,
 'completeOriginalRaw':row(rawpath),'exactFailedRecord':{'offset':126969,'end':127349,'bytes':380,'sha256':digest(record),'warningOffset':126972,'warningEnd':127203,'warningBytes':231,'warningSHA256':digest(warning),'derivedRecordBytes':len(exactrecord),'derivedRecordSHA256':digest(exactrecord),'exactFailedStateMethodAndZeroDurationRetained':True},
 'independentFullActualLogParses':parseRows,'allEightOriginalProtectedBeforeAfter':protected,
 'allProducerControlInputsAndFivePublicSourcesUnchanged':True,'sourceFinding':'SOURCE_CLEAR; no actionable source defect in the narrow original failed-record profile. Native acceptance remains false.',
 'NativeRun':False,'MacAction':False,'producerSourceEdits':False,'testsRerun':False,'allOriginalNativeControlsUnchanged':True,
 'publicationBoundary':'This proof and checker contain only own source/results and private-original hash references. Full raw logs, full native receipts, authority and canonical lease material remain private.'}
print(json.dumps({'proof':write_new(E/'independent-whole-source-and-actual-control-proof-r1.json',result),'publicBodies':len(public),'publicBytes':sum(x['bytes'] for x in public),'wholeOperations':[x['operations'] for x in chains],'retainedControls':len(controlrows),'independentParseCounts':[x['counts'] for x in parseRows],'originalProtected':len(protected),'Native':False}))
