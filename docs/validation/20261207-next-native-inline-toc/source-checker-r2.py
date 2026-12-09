import pathlib,json,hashlib,re,sys,datetime,difflib
N=pathlib.Path(sys.argv[1]); D=N/'source-r1'
receipt=json.loads((D/'source-write-receipt-r1.json').read_text())
for e in receipt['files']:
 b=pathlib.Path(e['path']).read_bytes()
 assert len(b)==e['bytes'] and hashlib.sha256(b).hexdigest()==e['sha256']
source='Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/TableOfContents/TableOfContentsContentProvider.swift'
fixture='AnytypeTests/TableOfContentsContentProviderTests.swift'
before=(D/'baseline'/source).read_text();after=(D/'candidate'/source).read_text();tests=(D/'candidate'/fixture).read_text()
def functions(text):
 rows={}
 pattern=r'(?m)^    (?:(?:private|public|internal) )?(?:func ([A-Za-z_][A-Za-z_0-9]*)|init)(?=\()'
 for m in re.finditer(pattern,text):
  start=m.start(); opening=text.index('{',m.end());level=0;end=None
  for i in range(opening,len(text)):
   if text[i]=='{':level+=1
   elif text[i]=='}':
    level-=1
    if level==0:end=i+1;break
  assert end is not None
  name=m.group(1) or 'init'; assert name not in rows
  body=text[start:end]; rows[name]={'body':body,'bytes':len(body.encode()),'sha256':hashlib.sha256(body.encode()).hexdigest()}
 return rows
a=functions(before);b=functions(after)
assert set(a)=={'init','startUpdateContent','updateContent','buildTableOfContents','setupSubsriptionFor'}
assert set(b)==set(a)|{'affectsTableOfContents'}
unchanged=[n for n in a if a[n]['body']==b[n]['body']]
assert unchanged==['init','updateContent','buildTableOfContents','setupSubsriptionFor'],unchanged
new=(after.replace(b['startUpdateContent']['body'],a['startUpdateContent']['body'])
 .replace(b['affectsTableOfContents']['body']+'\n    \n',''))
assert new==before,'Whole provider inverse is not exact'
suite=tests.split('\nprivate func tocText(',1)[0]
names=re.findall(r'(?m)^    func ([A-Za-z_0-9]+)\(\) async throws \{',suite)
assert len(names)==14 and len(set(names))==14
assert tests.count('    @Test(')==14
assert (D/'baseline'/fixture).read_bytes()==(D/'candidate'/fixture).read_bytes()
assert '.disabled' not in tests and 'Task.sleep' not in tests and 'usleep' not in tests
diff=''.join(difflib.unified_diff(before.splitlines(keepends=True),after.splitlines(keepends=True),fromfile='baseline/'+source,tofile='candidate/'+source))
(D/'provider-minimal-diff-r1.patch').open('x').write(diff)
result={'createdAt':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'SOURCE_ONLY_STATIC_CHECK_COMPLETE_NOT_SWIFT_COMPILED',
'rootGrantSHA256':'9123c7e0635d3da4379e182b6b85d3e78a5852b135bad03a9bd74e8ce4436526',
'baselineFunctionCount':len(a),'candidateFunctionCount':len(b),'rawUnchangedFunctions':unchanged,'wholeProviderInverseVerified':True,
'originalFunctions':a,'candidateFunctions':b,'sameFixtureBytes':True,'fixtureTestCount':14,'fixtureTests':names,
'fixtureDelivery':'Original receiveOnMain schedules on DispatchQueue.main; two explicit continuation queue turns cover provider update and its subsequent initial heading-value deliveries. No sleeps or timing thresholds.',
'meaningfulObservations':['Exact public content IDs, titles and hierarchy','Heading reference identity','Actual subscriptions/cancellations at original protocol publisher boundary','Original unhandled title with unchanged children snapshot','No TOC content replacement for unrelated paragraph changes','Provider weak-reference release and cancellation balance'],
'notClaimed':['Swift parse/typecheck','Compiled App target membership','Executed baseline failure or candidate pass','Measured wall-clock speedup','BaseDocument event producer acceptance','UIKit rendering, device interaction or deployment'],
'diff':{'path':str(D/'provider-minimal-diff-r1.patch'),'bytes':len(diff.encode()),'sha256':hashlib.sha256(diff.encode()).hexdigest()},
'testsExecuted':0,'nativeRuns':0,'sourceStagedOnMac':False}
out=D/'complete-source-inverse-and-fixture-review-r2.json';data=(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode();out.open('xb').write(data)
print(json.dumps({'path':str(out),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'unchangedFunctions':unchanged,'fixtureTestCount':14,'diff':result['diff']}))
print(diff)
