import pathlib,json,hashlib,re,difflib,datetime
E=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/research-original-study-comparison-r1')
B=E.parent
P=B/'research-project-rescan-r24/source-study-comparison-preclaim-r1/preimages'
def desc(p):
 b=p.read_bytes()
 return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
proof=json.loads((E/'docs/PRODUCT_WHOLE_INVERSE_R2.json').read_bytes())
inverse=[]
for row in proof['files']:
 p=E/'source-r1'/row['path'];raw=p.read_bytes();s=raw.decode()
 assert desc(p)['sha256']==row['candidate']['sha256']
 for op in reversed(row['operations']):
  if op.get('append'):
   assert s.endswith(op['new']);s=s[:-len(op['new'])]
  else:
   assert s.count(op['new'])==1,(row['path'],op['new'][:100],s.count(op['new']))
   s=s.replace(op['new'],op['old'],1)
 assert s.encode()==(P/row['path']).read_bytes()
 inverse.append({'path':row['path'],'fullForwardReverse':True,'operations':len(row['operations'])})
def methods(text):
 masked=re.sub(r'"(?:\\.|[^"\\])*"',lambda m:' '*len(m.group()),text)
 masked=re.sub(r'//[^\n]*',lambda m:' '*len(m.group()),masked)
 out=[]
 for m in re.finditer(r'(?m)^    (?:(?:public|private|fileprivate|mutating|static|class|override|final|nonisolated)\s+)*func\s+(\w+)',masked):
  start=masked.find('{',m.end());depth=1;i=start+1
  while depth:
   assert i<len(masked)
   depth+=(masked[i]=='{')-(masked[i]=='}');i+=1
  out.append((m.group(1),text[m.start():i]))
 return out
preservation=[]
for row in proof['files']:
 before=(P/row['path']).read_text();after=(E/'source-r1'/row['path']).read_text()
 allowed={'discard','request'} if row['path'].startswith('Modules/') else {'invalidate','retire','controls'}
 rows=[]
 for name,body in methods(before):
  same=body in after
  assert same or name in allowed,(row['path'],name)
  rows.append({'name':name,'bytes':len(body.encode()),'sha256':hashlib.sha256(body.encode()).hexdigest(),'completeOriginalBodyRetained':same})
 preservation.append({'path':row['path'],'functions':rows})
protected=[]
for p in sorted(P.rglob('*.swift')):
 rel=str(p.relative_to(P))
 if rel in {r['path'] for r in proof['files']}:continue
 d=desc(p);d['repositoryPath']=rel
 d['methods']=re.findall(r'(?m)^\s*func (test\w+)\s*\(',p.read_text())
 protected.append(d)
oldTests=[r for r in protected if r['repositoryPath'].endswith(('PinkhaResearchSourceStudyTests.swift','PinkhaResearchSourceStudyNavigationTests.swift'))]
assert sorted(len(r['methods']) for r in oldTests)==[10,17]
candidate=[]
for p in sorted((E/'source-r1').rglob('*.swift')):
 s=p.read_text();d=desc(p);d['repositoryPath']=str(p.relative_to(E/'source-r1'))
 assert all(not line.endswith((' ','\t')) for line in s.splitlines())
 assert '\r' not in s
 d['methods']=re.findall(r'(?m)^\s*func (test\w+)\s*\(',s)
 d['assertions']=len(re.findall(r'\bXCT(?:Assert\w*|Unwrap|Fail)\(',s))
 candidate.append(d)
assert len(candidate)==4
assert sorted(len(r['methods']) for r in candidate if r['methods'])==[16,16]
assert not any('WorkspaceModel.swift' in r['repositoryPath'] for r in candidate)
configs=json.loads((E/'docs/EXACT_ORIGINAL_CONFIGURATION_AND_REGISTER_INPUTS_R1.json').read_bytes())
for row in configs:
 p=pathlib.Path(row['localPath']);assert desc(p)['sha256']==row['sha256']
pbx=(E/'original/Anytype.xcodeproj/project.pbxproj').read_text()
assert 'path = AnytypeTests;' in pbx and '3D0DC0E12DFC9BC000E555FD' in pbx
assert '03C5C53F22DFD90C00DD91DE' in pbx
start=pbx.index('3D0DC1052DFC9BC000E555FD /* PBXFileSystemSynchronizedBuildFileExceptionSet */ =')
end=pbx.index('\n\t\t};',start)
exceptions=pbx[start:end]
assert 'PinkhaResearchSourceStudyComparisonSessionTests.swift' not in exceptions
pkg=(E/'original/Modules/PinkhaKit/Package.swift').read_text()
assert 'name: "PinkhaKitTests"' in pkg and 'path: "Tests/PinkhaKitTests"' in pkg
plan=json.loads((E/'original/AnytypeTests/AnytypeTests.xctestplan').read_text())
assert any(t['target']['identifier']=='03C5C53F22DFD90C00DD91DE' for t in plan['testTargets'])
register=json.loads((E/'docs/EXACT_APPEND_ONLY_PROVENANCE_REGISTER_R1.json').read_text())
original=(E/'original'/register['path']).read_bytes();actual=(E/'source-r1'/register['path']).read_bytes()
assert actual[:len(original)]==original and len(original)==register['baseBytes']
assert hashlib.sha256(actual).hexdigest()==register['sha256']
ledgerPath=B/'research-outline-layout-original-integration-r1/public/PROPOSED_ORIGINAL158_SOURCE_LEDGER_R1.json'
ledger=json.loads(ledgerPath.read_text());assert len(ledger['sources'])==158 and sum(x['bytes'] for x in ledger['sources'])==3070018
new={x['repositoryPath']:x for x in candidate}
union=[]
for old in ledger['sources']:
 row=dict(old)
 if old['path'] in new:
  fresh=new.pop(old['path'])
  originalRow=next(x for x in proof['files'] if x['path']==old['path'])['original']
  assert old['gitBlob']==originalRow['gitBlob']
  row.update({k:fresh[k] for k in ['bytes','sha256','gitBlob']})
  row['change']='exact granted original Study comparison consumer successor'
 union.append(row)
for path,fresh in new.items():
 union.append({'path':path,**{k:fresh[k] for k in ['bytes','sha256','gitBlob']},'mode':'100644','change':'new genuine canonical fixture'})
assert len(union)==160 and len(new)==2
union.sort(key=lambda x:x['path'])
unionDoc={'schema':'pinkha-original-study-comparison-proposed-source160/1','base':'3c4e290d60d0805402ce32e484008fdadff0453e','original158Map':desc(ledgerPath),'baseMapQualification':'Reused accepted integration vector; immutable base3c4 is the grant/actual Git parent. This check does not claim another158 body fetch.','retainedPriorBodies':156,'intentionalOriginalConsumerReplacements':2,'newFixtures':2,'count':160,'bytes':sum(x['bytes'] for x in union),'sources':union,'execution':'UNALLOCATED_NOT_RUN','rootFrozenInputs':'Original Root source158/432 and Core471 unchanged.'}
(E/'docs/PROPOSED_ORIGINAL160_SOURCE_LEDGER_R1.json').write_text(json.dumps(unionDoc,ensure_ascii=False,indent=2)+'\n')
out={'schema':'pinkha-original-study-comparison-source-conservation/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'SOURCE_MECHANICS_PASS_RUNTIME_NOT_RUN','base':'3c4e290d60d0805402ce32e484008fdadff0453e','candidate':candidate,'wholeInverses':inverse,'originalFunctionConservation':preservation,'protectedOriginalBodies':protected,'originalFixtureMethods':27,'newCoreMethods':16,'newAppMethods':16,'focusedCore':43,'newApp':16,'targetBinding':{'Core':'PinkhaKitTests / Tests/PinkhaKitTests','App':'AnytypeTests / 03C5C53F22DFD90C00DD91DE','synchronizedGroup':'3D0DC0E12DFC9BC000E555FD','excluded':False,'configurations':configs[1:],'scheme':'Anytype','configuration':'Debug'},'registerAppend':register,'proposedLedger':desc(E/'docs/PROPOSED_ORIGINAL160_SOURCE_LEDGER_R1.json'),'limits':['No Swift parser, compiler, XCTest, Mac, native reader, mounted sheet, VoiceOver, RTL device or timing execution.','Function text preservation and complete inverse checks are not compiler acceptance.','App fixtures exercise the actual new consumer with injected read/navigation controls, never production Editor authority.']}
(E/'docs/COMPLETE_ORIGINAL_SOURCE_CONSERVATION_R1.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
diffs=[]
for row in proof['files']:
 a=(P/row['path']).read_text();b=(E/'source-r1'/row['path']).read_text()
 diffs.extend(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='original/'+row['path'],tofile='candidate/'+row['path']))
(E/'docs/EXACT_TWO_ORIGINAL_CONSUMER_DIFF_R1.patch').write_text(''.join(diffs))
print(json.dumps({'status':out['status'],'candidate':[{k:r[k] for k in ['repositoryPath','bytes','sha256','gitBlob']} for r in candidate],'oldMethods':27,'newMethods':[16,16],'protectedBodies':len(protected),'inverses':inverse,'oldFunctions':[len(x['functions']) for x in preservation],'proposedUnion':[160,unionDoc['bytes']],'proof':desc(E/'docs/COMPLETE_ORIGINAL_SOURCE_CONSERVATION_R1.json')}))
