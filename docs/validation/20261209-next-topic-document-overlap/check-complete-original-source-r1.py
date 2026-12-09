import pathlib,json,hashlib,re,difflib,datetime
E=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/research-original-topic-document-overlap-r1')
B=E.parent
P=E/'preimages'
def desc(p):
 b=p.read_bytes()
 return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def save(name,v):
 p=E/'docs'/name
 with p.open('x') as f:f.write(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
 return desc(p)
proof=json.loads((E/'docs/PRODUCTION_TWO_FILE_WHOLE_INVERSE_R1.json').read_bytes())
inverse=[]
for row in proof['chains']:
 original=(P/row['path']).read_text();candidate=(E/'source-r1'/row['path']).read_text()
 value=original
 for op in row['operations']:
  if op.get('append'):value+=op['new']
  else:
   assert value.count(op['old'])==1,(row['path'],op['label'])
   value=value.replace(op['old'],op['new'],1)
 assert value==candidate
 for op in reversed(row['operations']):
  if op.get('append'):
   assert value.endswith(op['new']);value=value[:-len(op['new'])]
  else:
   assert value.count(op['new'])==1,(row['path'],op['label'])
   value=value.replace(op['new'],op['old'],1)
 assert value==original
 inverse.append({'path':row['path'],'original':desc(P/row['path']),'candidate':desc(E/'source-r1'/row['path']),'fullForwardReverse':True,'operations':len(row['operations'])})
def methods(text):
 masked=re.sub(r'"(?:\\.|[^"\\])*"',lambda m:' '*len(m.group()),text)
 masked=re.sub(r'//[^\n]*',lambda m:' '*len(m.group()),masked)
 out=[]
 for m in re.finditer(r'(?m)^[ \t]*(?:(?:public|private|fileprivate|mutating|static|class|override|final|nonisolated)\s+)*func\s+(\w+)',masked):
  start=masked.find('{',m.end());assert start>=0
  depth=1;i=start+1
  while depth:
   assert i<len(masked)
   depth+=(masked[i]=='{')-(masked[i]=='}');i+=1
  body=text[m.start():i]
  out.append({'name':m.group(1),'body':body,'bytes':len(body.encode()),'sha256':hashlib.sha256(body.encode()).hexdigest()})
 return out
preserved=[]
for row in proof['chains']:
 original=(P/row['path']).read_text();candidate=(E/'source-r1'/row['path']).read_text()
 allowed=set() if row['path'].startswith('Modules/') else {'retry','retire'}
 functions=[]
 for method in methods(original):
  same=method['body'] in candidate
  assert same or method['name'] in allowed,(row['path'],method['name'])
  functions.append({k:v for k,v in method.items() if k!='body'}|{'completeOriginalBodyRetained':same})
 preserved.append({'path':row['path'],'functions':functions})
core=inverse[0]['path'];app=inverse[1]['path']
coreText=(E/'source-r1'/core).read_text();appText=(E/'source-r1'/app).read_text()
assert coreText.startswith((P/core).read_text())
originalApp=(P/app).read_text()
assert appText.count('Task {')==originalApp.count('Task {')
assert 'open(original, review: review)' in appText
assert '.onChange(of: load.review?.id)' in appText
assert 'if let review = load.review, contextIsCurrent { overlap.accept(review) }' in appText
assert 'Button(tr("סיום", "Done")) { retire(); dismiss() }' in appText
assert 'private let providerBytes: Data' in coreText and 'private let referenceBytes: Data' in coreText
assert 'selectedSourceIDs.isSubset(of: Set(sources.map(\\.id)))' in coreText
assert 'return Document(original: document, evidence: evidence)' in coreText
assert 'return snapshot == nil ? .unavailable : .returnedWithoutRecord' in coreText
assert 'review.filteredDocuments(matching: query, sourceID: sourceID' in coreText
protected=[]
for p in sorted(P.rglob('*.swift')):
 rel=str(p.relative_to(P))
 if rel in {r['path'] for r in proof['chains']}:continue
 d=desc(p);d['repositoryPath']=rel
 d['methods']=re.findall(r'(?m)^\s*func (test\w+)\s*\(',p.read_text())
 protected.append(d)
oldTests=[r for r in protected if r['repositoryPath'].endswith(('PinkhaResearchTopicDocumentsTests.swift','PinkhaResearchTopicDocumentFilteringTests.swift'))]
assert len(oldTests)==2 and sorted(len(r['methods']) for r in oldTests)==[10,10]
oldFilter=next(r for r in oldTests if r['repositoryPath'].endswith('FilteringTests.swift'))
assert 'elementsEqual(secondRef.utf8)' in pathlib.Path(oldFilter['path']).read_text()
candidate=[]
for p in sorted((E/'source-r1').rglob('*.swift')):
 s=p.read_text();d=desc(p);d['repositoryPath']=str(p.relative_to(E/'source-r1'))
 assert all(not line.endswith((' ','\t')) for line in s.splitlines())
 assert '\r' not in s
 d['methods']=re.findall(r'(?m)^\s*func (test\w+)\s*\(',s)
 d['assertions']=len(re.findall(r'\bXCT(?:Assert\w*|Unwrap|Fail)\(',s))
 assert len(d['methods'])==len(set(d['methods']))
 candidate.append(d)
assert len(candidate)==4 and sorted(len(r['methods']) for r in candidate if r['methods'])==[16,16]
configs=json.loads((E/'docs/EXACT_ORIGINAL_CONFIGURATION_INPUTS_R1.json').read_bytes())
for row in configs:
 assert desc(pathlib.Path(row['localPath']))['sha256']==row['sha256']
pbx=(E/'original/Anytype.xcodeproj/project.pbxproj').read_text()
assert 'path = AnytypeTests;' in pbx and '3D0DC0E12DFC9BC000E555FD' in pbx
assert '03C5C53F22DFD90C00DD91DE' in pbx
start=pbx.index('3D0DC1052DFC9BC000E555FD /* PBXFileSystemSynchronizedBuildFileExceptionSet */ =')
end=pbx.index('\n\t\t};',start);exceptions=pbx[start:end]
assert 'PinkhaResearchTopicDocumentOverlapPresentationTests.swift' not in exceptions
pkg=(E/'original/Modules/PinkhaKit/Package.swift').read_text()
assert 'name: "PinkhaKitTests"' in pkg and 'path: "Tests/PinkhaKitTests"' in pkg
plan=json.loads((E/'original/AnytypeTests/AnytypeTests.xctestplan').read_text())
assert any(t['target']['identifier']=='03C5C53F22DFD90C00DD91DE' for t in plan['testTargets'])
register=json.loads((E/'docs/EXACT_APPEND_ONLY_PROVENANCE_REGISTER_R1.json').read_text())
old=(E/'original'/register['path']).read_bytes();actual=(E/'source-r1'/register['path']).read_bytes()
assert actual[:len(old)]==old and len(old)==register['baseBytes']==152137
assert hashlib.sha256(actual).hexdigest()==register['sha256']
ledgerPath=B/'research-outline-layout-original-integration-r1/public/PROPOSED_ORIGINAL158_SOURCE_LEDGER_R1.json'
ledger=json.loads(ledgerPath.read_text());assert len(ledger['sources'])==158 and sum(x['bytes'] for x in ledger['sources'])==3070018
new={x['repositoryPath']:x for x in candidate};union=[]
for prior in ledger['sources']:
 row=dict(prior)
 if prior['path'] in new:
  fresh=new.pop(prior['path']);before=desc(P/prior['path'])
  assert prior['gitBlob']==before['gitBlob']
  row.update({k:fresh[k] for k in ['bytes','sha256','gitBlob']})
  row['change']='exact granted original TopicDocuments multiple-source connection successor'
 for retained in protected:
  if prior['path']==retained['repositoryPath']:assert prior['gitBlob']==retained['gitBlob']
 union.append(row)
for path,fresh in new.items():
 union.append({'path':path,**{k:fresh[k] for k in ['bytes','sha256','gitBlob']},'mode':'100644','change':'new genuine canonical fixture'})
assert len(union)==160 and len(new)==2
union.sort(key=lambda x:x['path'])
unionDoc={'schema':'pinkha-original-topic-document-overlap-proposed-source160/1','base':'3c4e290d60d0805402ce32e484008fdadff0453e','original158Map':desc(ledgerPath),'baseMapQualification':'Reused accepted integration vector bound to actual3c4. No second complete158 body fetch is claimed.','retainedPriorBodies':156,'intentionalOriginalConsumerReplacements':2,'newFixtures':2,'count':160,'bytes':sum(x['bytes'] for x in union),'sources':union,'execution':'UNALLOCATED_NOT_RUN','rootFrozenInputs':'Original Root source158/432 and Core471 unchanged.'}
ledgerDesc=save('PROPOSED_ORIGINAL160_SOURCE_LEDGER_R1.json',unionDoc)
out={'schema':'pinkha-original-topic-document-overlap-source-conservation/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'SOURCE_MECHANICS_PASS_RUNTIME_NOT_RUN','base':'3c4e290d60d0805402ce32e484008fdadff0453e','candidate':candidate,'wholeInverses':inverse,'originalFunctionConservation':preserved,'protectedOriginalBodies':protected,'fullOriginalCorePrefixByteExact':True,'originalFixtureMethods':20,'newCoreMethods':16,'newAppMethods':16,'focusedCore':36,'newApp':16,'realPresentationConsumedByOriginalView':True,'originalReadAndOpenFunctionsByteExact':True,'originalTaskCountUnchanged':True,'targetBinding':{'Core':'PinkhaKitTests / Tests/PinkhaKitTests','App':'AnytypeTests / 03C5C53F22DFD90C00DD91DE','synchronizedGroup':'3D0DC0E12DFC9BC000E555FD','excluded':False,'configurations':configs,'scheme':'Anytype','configuration':'Debug'},'registerAppend':register,'proposedLedger':ledgerDesc,'limits':['No Swift parser, compiler, XCTest, Mac, Native reader, mounted App, VoiceOver, RTL device or timing execution.','Whole-text preservation and inverse checks are not compiler acceptance.','App fixtures exercise the actual local presentation consumed by the View and original validated DTOs; no fake provider or Editor authority.','Observed links do not establish corpus completeness, atomic reads, freshness or absence of other links.']}
proofDesc=save('COMPLETE_ORIGINAL_SOURCE_CONSERVATION_R1.json',out)
diffs=[]
for row in proof['chains']:
 a=(P/row['path']).read_text();b=(E/'source-r1'/row['path']).read_text()
 diffs.extend(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='original/'+row['path'],tofile='candidate/'+row['path']))
with (E/'docs/EXACT_TWO_ORIGINAL_CONSUMER_DIFF_R1.patch').open('x') as f:f.write(''.join(diffs))
print(json.dumps({'status':out['status'],'candidate':[{k:r[k] for k in ['repositoryPath','bytes','sha256','gitBlob','assertions']} for r in candidate],'oldMethods':20,'newMethods':[16,16],'protectedBodies':len(protected),'inverses':[{k:x[k] for k in ['path','operations','fullForwardReverse']} for x in inverse],'oldFunctions':[len(x['functions']) for x in preserved],'proposedUnion':[160,unionDoc['bytes']],'proof':proofDesc},ensure_ascii=False))
