from pathlib import Path
import hashlib,json,re,difflib,datetime
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'research-original-topic-question-overlap-r1'
S=E/'source-r1'
D=E/'docs-r1'
D.mkdir(exist_ok=True)
claim=json.loads((E/'ACTUAL_EXACT_FOUR_FILE_SOURCE_CLAIM_R1.json').read_text())
paths=claim['exactProductPaths']
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def descriptor(p,repo=None):
 b=p.read_bytes()
 return {'path':repo or str(p),'bytes':len(b),'sha256':sha(b),'gitBlob':blob(b)}
def save(name,value):
 p=D/name;b=(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()
 with p.open('xb') as f:f.write(b)
 return descriptor(p)
def block(s,start):
 i=s.index('{',start);depth=1;j=i+1;string=False;comment=0
 while depth:
  if j>=len(s):raise AssertionError('unclosed Swift block')
  if comment:
   if s.startswith('/*',j):comment+=1;j+=2;continue
   if s.startswith('*/',j):comment-=1;j+=2;continue
   j+=1;continue
  if string:
   if s[j]=='\\':j+=2;continue
   if s[j]=='"':string=False
   j+=1;continue
  if s.startswith('//',j):
   k=s.find('\n',j);j=len(s) if k<0 else k;continue
  if s.startswith('/*',j):comment=1;j+=2;continue
  if s[j]=='"':string=True;j+=1;continue
  if s[j]=='{':depth+=1
  elif s[j]=='}':depth-=1
  j+=1
 return s[start:j]
def func(s,name):
 m=re.search(r'(?m)^    (?:private )?(?:mutating )?func '+re.escape(name)+r'\b',s)
 assert m,name
 return block(s,m.start())
def methods(s):
 out=[]
 for m in re.finditer(r'(?m)^    func (test[A-Za-z0-9_]+)\(',s):
  body=block(s,m.start());out.append({'name':m.group(1),'bytes':len(body.encode()),'sha256':sha(body.encode())})
 return out
protected=[]
for x in claim['preimages']:
 p=Path(x['path']);r=descriptor(p,x['repositoryPath'])
 assert r['bytes']==x['bytes'] and r['sha256']==x['sha256'],x['path']
 if 'gitBlob' in x:assert r['gitBlob']==x['gitBlob'],x['path']
 protected.append(r)
assert len(protected)==17 and sum(x['bytes'] for x in protected)==482111
core,view,coretest,apptest=paths
oldcore=(E/'preimages'/core).read_text();newcore=(S/core).read_text()
oldview=(E/'preimages'/view).read_text();newview=(S/view).read_text()
assert newcore.startswith(oldcore) and len(newcore)>len(oldcore)
frozen={
 core:'e336a2be6b5323d66335975f0aa6c7fa0768398f8e10ba1f9c8315c0d76e5e0e',
 view:'221eb74989b81e9986bbda10a9e34b414b9fa0af7d4fba6b237571ab2867f030',
 coretest:'431440a719a3aeb2728f61b64a43058ff93e668a23fcf4017cadd15fa19cf6d8',
 apptest:'93c5bfded2140c260804cbc48bf441cab090b7affb68035db09e618b6d82f343'}
source=[]
for path in paths:
 r=descriptor(S/path,path);assert r['sha256']==frozen[path];source.append(r)
chains=[]
for path,old,new in [(core,oldcore,newcore),(view,oldview,newview)]:
 a=old.splitlines(keepends=True);b=new.splitlines(keepends=True);ops=[]
 for tag,i,j,k,l in difflib.SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes():
  if tag=='equal':continue
  ops.append({'operation':tag,'oldStartLine':i,'oldEndLine':j,'newStartLine':k,'newEndLine':l,
              'before':''.join(a[i:j]),'after':''.join(b[k:l])})
 forward=a[:]
 for op in reversed(ops):forward[op['oldStartLine']:op['oldEndLine']]=op['after'].splitlines(keepends=True)
 inverse=b[:]
 for op in reversed(ops):inverse[op['newStartLine']:op['newEndLine']]=op['before'].splitlines(keepends=True)
 assert ''.join(forward)==new and ''.join(inverse)==old
 chains.append({'path':path,'original':descriptor(E/'preimages'/path,path),
  'current':descriptor(S/path,path),'operationCount':len(ops),'forwardAndInverseFullBytesExact':True,'operations':ops})
protectedFunctions=[]
for name in ['sourceLabel','scopeLabel','readQuestions','navigate','questionStudyDidDismiss','questionEditorDidDismiss','finishWork']:
 a=func(oldview,name);b=func(newview,name);assert a==b,name
 protectedFunctions.append({'name':name,'bytes':len(a.encode()),'sha256':sha(a.encode())})
for name in ['activeQuestions','canPresentQuestion']:
 pattern='    private var '+name
 a=block(oldview,oldview.index(pattern));b=block(newview,newview.index(pattern));assert a==b
 protectedFunctions.append({'name':name,'bytes':len(a.encode()),'sha256':sha(a.encode())})
a=func(oldview,'startStudy');b=func(newview,'startStudy');mark='        let operation = UUID()\n'
assert a[a.index(mark):]==b[b.index(mark):]
protectedFunctions.append({'name':'startStudy original asynchronous reread/action/session suffix','bytes':len(a[a.index(mark):].encode()),'sha256':sha(a[a.index(mark):].encode())})
for token in ['try model.validateTopicQuestionsInput(visible.input)',
 'guard let row = visible.rows.first(where: { $0.id == selection.startingQuestionID }) else {',
 'action = try state.beginAction(row)']:
 assert token in a and token in b
fixtureMaps=[]
oldCount=0
for row in protected:
 if row['path'].endswith('Tests.swift'):
  p=E/'preimages'/row['path'];m=methods(p.read_text());oldCount+=len(m)
  fixtureMaps.append({'path':row['path'],'status':'unchanged original','target':'PinkhaKitTests','methods':m,**{k:row[k] for k in ['bytes','sha256','gitBlob']}})
assert oldCount==40
newcounts=[]
for path,target in [(coretest,'PinkhaKitTests'),(apptest,'AnytypeTests')]:
 text=(S/path).read_text();m=methods(text);assert len(m)==16;newcounts.append(len(m))
 assert len({x['name'] for x in m})==16
 fixtureMaps.append({'path':path,'status':'genuine production projection/presentation fixture; NOT_RUN','target':target,
 'methods':m,'xctAssertExpressions':len(re.findall(r'\bXCTAssert\w*\(',text)),
 'xctUnwrapExpressions':len(re.findall(r'\bXCTUnwrap\(',text)),
 **{k:descriptor(S/path)[k] for k in ['bytes','sha256','gitBlob']}})
assert 'overlap.visibleRows(reviewID: projection.id' in newview
assert 'selection = try overlap.prepareStudy(reviewID: visible.id' in newview
assert 'sharedEvidence(row)' in newview and 'overlap.retire()' in func(newview,'retire')
assert 'Task.detached' not in newcore and 'actor ' not in newcore
configPaths=['Modules/PinkhaKit/Package.swift','Anytype.xcodeproj/project.pbxproj',
 'AnytypeTests/AnytypeTests.xctestplan','Anytype.xcodeproj/xcshareddata/xcschemes/Anytype.xcscheme']
config=[descriptor(E/'original'/p,p) for p in configPaths]
pbx=(E/'original'/configPaths[1]).read_text()
assert '03C5C53F22DFD90C00DD91DE' in pbx and '3D0DC0E12DFC9BC000E555FD' in pbx
assert Path(apptest).name not in pbx
package=(E/'original'/configPaths[0]).read_text()
assert 'PinkhaKitTests' in package
register='docs/architecture/UPSTREAM_EXCEPTION_REGISTER.md'
rp=B/'original-status-tag-workflow-r3/preimages'/register
prefix=rp.read_bytes()
assert len(prefix)==152137 and sha(prefix)=='f71d43e9fce84651349d72b5cb2b8aa8043be54c2d393562a174dd2e223956d4'
append="""

## Original collected-group shared-question study — 2026-12-09

Task: 1221344209978995; original parent 1221287165818597. This is the authorized
Research consumer continuation from 3c4e290d60d0805402ce32e484008fdadff0453e.

The two original TopicQuestions consumers now let the user choose two or more
distinct raw-byte provider/reference identities, inspect the retained captures
and exact link scopes, and study only the questions with observed links to all
selected sources. Repeated editions count once for selection; their full UUIDs,
ordinals, payloads and per-capture unavailable-link counts remain preserved.

The original complete Input, canonical record witness, batching, fresh authorized
reread, once-only action and QuestionStudy session/acknowledgement/dismissal
protocols are unchanged. An absent observed link is not a negative relationship
proof, and the captured Study membership is not a live subscription to links.
Workspace, providers, SourceQuestions, BoardProjection, SDK and editor/Coordinator
producers are not changed by this isolated continuation.

Exact product paths:
- Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchTopicQuestions.swift
- Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchTopicQuestionsView.swift
- Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicQuestionOverlapTests.swift
- AnytypeTests/PinkhaResearchTopicQuestionOverlapPresentationTests.swift

All 40 existing TopicQuestions/filter/study/batching methods remain byte-exact.
The 16 new Core and 16 new App methods exercise the real projection and the
presentation consumed by the live View. No Swift, App, Native, mounted UI, RTL,
device, timing or memory acceptance has been executed for this feature.
Full source/inverse/target evidence: docs/validation/20261209-next-topic-question-overlap/.
"""
reg=S/register;reg.parent.mkdir(parents=True,exist_ok=True)
with reg.open('xb') as f:f.write(prefix+append.encode())
assert reg.read_bytes()[:len(prefix)]==prefix
originalLedger=json.loads((B/'research-outline-layout-original-integration-r1/public/PROPOSED_ORIGINAL158_SOURCE_LEDGER_R1.json').read_text())
ledger={x['path']:dict(x) for x in originalLedger['sources']}
assert len(ledger)==158 and sum(x['bytes'] for x in ledger.values())==3070018
for path in [core,view]:
 assert ledger[path]['gitBlob']==descriptor(E/'preimages'/path)['gitBlob']
for row in source:
 before=ledger.get(row['path']);ledger[row['path']]={**row,'mode':'100644','sourceRef':'UNBOUND_ISOLATED_PRODUCT_COMMIT','change':'exact original consumer successor' if before else 'new genuine fixture'}
assert len(ledger)==160
stamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
inverse=save('WHOLE_ORIGINAL_TOPIC_QUESTION_OVERLAP_SOURCE_INVERSE_R1.json',{
 'schema':'original-topic-question-overlap-whole-inverse-v1','base':claim['base'],'baseTree':claim['tree'],
 'chains':chains,'originalCoreEntirePrefixExact':True,'newFixtures':source[2:],'runtime':'NOT_RUN'})
conservation=save('COMPLETE_ORIGINAL_TOPIC_QUESTION_OVERLAP_SOURCE_CONSERVATION_R1.json',{
 'schema':'original-topic-question-overlap-source-conservation-v1','atUTC':stamp,'base':claim['base'],
 'source':source,'protectedOriginals':protected,'protectedCount':17,'protectedBytes':482111,
 'wholeInverse':inverse,'originalCoreEntirePrefixExact':True,'protectedViewRegions':protectedFunctions,
 'originalStudyAdmissionMarkersExact':True,'original40FixtureMethodsExact':True,
 'actualViewUsesNewProductionPresentation':True,'register':{'original':descriptor(rp,register),'current':descriptor(reg,register),'prefixExact':True,'appendBytes':len(append.encode())},
 'noCompilerOrRuntimeExecution':True})
fixtures=save('GENUINE_ORIGINAL_FIXTURE_AND_TARGET_MAP_R1.json',{
 'schema':'original-topic-question-overlap-genuine-fixture-map-v1','fixtures':fixtureMaps,
 'oldCoreMethods':40,'newCoreMethods':16,'newAppMethods':16,'focusedCoreMethods':56,
 'canonicalConfigurations':config,'appTarget':'03C5C53F22DFD90C00DD91DE',
 'synchronizedGroup':'3D0DC0E12DFC9BC000E555FD','scheme':'Anytype','configuration':'Debug',
 'newAppFixtureHasNoExplicitExclusion':True,'packageTarget':'PinkhaKitTests',
 'scope':'Source target membership only; no typecheck, compile, test, mounted UI, device or performance claim.',
 'runtime':'NOT_RUN'})
ledgerProof=save('PROPOSED_ISOLATED160_SOURCE_LEDGER_R1.json',{
 'schema':'isolated-original-topic-question-overlap-source-ledger-v1','base':claim['base'],'baseTree':claim['tree'],
 'status':'SOURCE_ONLY_NOT_SHARED_OR_NATIVE_ACCEPTED','priorBodyCount':158,'priorBytes':3070018,
 'unchangedPriorBodies':156,'intentionalReplacements':[core,view],'newFixturePaths':[coretest,apptest],
 'bodyCount':len(ledger),'bytes':sum(x['bytes'] for x in ledger.values()),
 'sources':sorted(ledger.values(),key=lambda x:x['path']),'runtime':'NOT_RUN'})
print(json.dumps({'mechanical':'PASS_SOURCE_ONLY','source':source,'operationCounts':[x['operationCount'] for x in chains],
 'protected17Bytes':sum(x['bytes'] for x in protected),'methods':[40,*newcounts],
 'assertions':[(x['path'],x.get('xctAssertExpressions'),x.get('xctUnwrapExpressions')) for x in fixtureMaps[-2:]],
 'inverse':inverse,'conservation':conservation,'fixtureMap':fixtures,'ledger':ledgerProof,
 'register':descriptor(reg,register),'isolated160Bytes':sum(x['bytes'] for x in ledger.values())}))
