import pathlib,json,hashlib,re,datetime,sys
E=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/engine-document-comparison-selection-source-peer-r1')
packet=E/'complete-original-fixed-git-response-bodies-r1.json'
assert hashlib.sha256(packet.read_bytes()).hexdigest()=='9650773fe7ee5c085a51ad68241bd8d220042af24a66b3d1c11d61affe412da9'
p=json.loads(packet.read_bytes());rows=[];by={}
def h(b):return hashlib.sha256(b).hexdigest()
def body(s):return s.encode()
def meta(b):return {'bytes':len(b),'sha256':h(b)}
specs=p['specs']+p['docSpecs'];responses=p['bodies']+p['docs']
before={}
for spec,r in zip(specs,responses):
 b=body(r['content']);own=pathlib.Path(spec['path']).read_bytes()
 assert own==b
 assert len(b)==spec['bytes'] and h(b)==spec['sha256']
 blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 assert blob==spec['gitBlob']==r['sha']
 key=(spec.get('kind',spec.get('key')),spec['repoPath'])
 assert key not in by;by[key]=r['content'];before[spec['path']]=h(own)
 rows.append({'path':spec['repoPath'],'kind':key[0],**meta(b),'gitBlob':blob,'wholeLocalEqualsFixedGit':True})
assert len(rows)==16
inv=json.loads(p['docs'][4]['content']);assert inv['baseCommit']=='83eac610282470663ef9ae493070ee4576f07d49'
chains=[]
for index,chain in enumerate(inv['operations']):
 original=by[('baseline',chain['path'])];candidate=by[('candidate',chain['path'])]
 assert h(body(original))==chain['parentSHA256']
 assert h(body(candidate))==chain['childSHA256']
 value=original;steps=[]
 for n,s in enumerate(chain['steps']):
  assert h(body(value))==s['parentSHA256']
  o=s['offsetCharacters'];a=s['before'];b=s['after']
  assert value[o:o+len(a)]==a
  value=value[:o]+b+value[o+len(a):]
  assert h(body(value))==s['childSHA256']
  steps.append({'index':n,'offsetCharacters':o,'before':meta(body(a)),'after':meta(body(b)),'parentSHA256':s['parentSHA256'],'childSHA256':s['childSHA256']})
 assert value==candidate
 for s in reversed(chain['steps']):
  assert h(body(value))==s['childSHA256']
  o=s['offsetCharacters'];a=s['before'];b=s['after']
  assert value[o:o+len(b)]==b
  value=value[:o]+a+value[o+len(b):]
  assert h(body(value))==s['parentSHA256']
 assert value==original
 chains.append({'path':chain['path'],'steps':steps,'completeForwardEqualsCandidate':True,'completeReverseEqualsOriginal':True})
assert [len(x['steps']) for x in chains]==[2,6]
new=inv['newFixture'];assert new['previouslyAbsent'] is True
fixture=by[('candidate',new['path'])]
assert body(fixture)==body(new['content']) and len(body(fixture))==new['bytes'] and h(body(fixture))==new['sha256']
core0=p['bodies'][3]['content'];core=p['bodies'][0]['content']
view0=p['bodies'][4]['content'];view=p['bodies'][1]['content']
protected=json.loads(p['docs'][3]['content'])
regionPairs=[
 ('corePairRequestsAndWholePresentation',core0[core0.index('    public struct Pair:'):],core[core.index('    public struct Pair:'):]),
 ('wholeOriginalAppSession',view0[:view0.index('@MainActor\nstruct PinkhaDocumentReferenceComparisonView:')],view[:view.index('@MainActor\nstruct PinkhaDocumentReferenceComparisonView:')]),
 ('originalChoiceLocationAndErrorHelpers',view0[view0.index('    private func choice('):],view[view.index('    private func choice('):])]
regions=[]
for name,a,b in regionPairs:
 assert a==b; m=meta(body(a))
 assert m['bytes']==protected[name]['bytes'] and m['sha256']==protected[name]['sha256']
 regions.append({'name':name,**m,'completeOriginalEqual':True})
oldFixture=p['bodies'][5]['content']
oldMethods=re.findall(r'^    func (test\w+)\(',oldFixture,re.M)
newMethods=re.findall(r'^    func (test\w+)\(',fixture,re.M)
assert oldMethods==protected['originalMethods'] and newMethods==protected['newMethods']
assert len(oldMethods)==11 and len(newMethods)==10
assert len(set(oldMethods+newMethods))==21
assert 'Task.sleep' not in fixture and 'Task.yield' not in fixture
assert 'return rows' in core and 'return rows.filter { row in' in core
assert 'terms.allSatisfy' in core and '.caseInsensitive, .diacriticInsensitive' in core
assert 'row.source?.sourceContext?.editionID ?? ""' in core
assert 'ForEach(visibleRows)' in view and 'review.rows.first(where: { $0.id == id })' in view
assert 'session.compare(reviewID: review.id)' in view
assert 'let visibleIDs = Set(visibleRows.map(\\.id))' in view
assert '.onChange(of: session.state.review?.id)' in view
# Inspect exact original current action route strings in their complete bodies.
model=p['bodies'][8]['content'];workspace=p['bodies'][9]['content'];citation=p['bodies'][10]['content']
assert 'try await citationReviewInput(scope)' in model
assert 'let records = try await readNative { try await readQuestionTopics() }' in model
assert 'return try .init(scope: scope, records: records)' in model
assert 'try validateCitationReviewScope(scope)\n        openSource(selection)' in model
assert 'documentReferenceComparison === documentComparisonSession' in workspace
assert 'admitsDocumentReferenceReader(documentComparisonSession)' in workspace
assert 'scope == other.scope && records == other.records && recordBytes == other.recordBytes' in citation
assert 'createdBits: $0.item.createdAt?.timeIntervalSinceReferenceDate.bitPattern' in citation
assert 'itemUnknown: $0.item.unknownFields' in citation
assert 'recordUnknown: $0.unknownFields' in citation
assert 'exact(lhs.spaceID, rhs.spaceID) && exact(lhs.objectID, rhs.objectID)' in citation
for path,digest in before.items():assert h(pathlib.Path(path).read_bytes())==digest
proof={
 'schema':'independent-original-document-comparison-source-mechanical/1',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'reviewerAgent':'agent-e5f3e53795564c35a8d9e0db3f7368b4',
 'reviewerRun':'chat-3c33b21eeb3f4aae90058dc1f3074308',
 'producerAgent':'agent-30674a23edc04dc3b3771c6d255c64dd',
 'sourceTask':'1221292169917622',
 'productCommit':'f73c80d2e68fc199edc3a1ad40e9240c2cf98b6b',
 'fixedDocsRef':'0bf42599df6de65b8ad250cbc034840cc96ac546',
 'completePublicPacket':{'path':str(packet),**meta(packet.read_bytes())},
 'fullBodies':len(rows),'fullBytes':sum(x['bytes'] for x in rows),'files':rows,
 'wholeInverseChains':chains,'originalProtectedRegions':regions,
 'originalFixtureMethods':oldMethods,'newFixtureMethods':newMethods,
 'currentComponentMethods':21,'currentComponentExecution':'NOT_RUN',
 'originalContractsReadFull':5,'protectedLocalFilesUnchanged':len(before),
 'productWrites':0,'SwiftCompile':False,'Native':False,'Mac':False,
 'sourceOnly':True,'foreignCanonicalRawIncluded':False}
out=E/'whole-original-source-mechanical-review-r1.json'
with out.open('x') as f:f.write(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
checker=E/'check-complete-original-source-r1.py'
with checker.open('xb') as f:f.write(pathlib.Path(__file__).read_bytes())
print(json.dumps({'proof':{'path':str(out),**meta(out.read_bytes())},'checker':{'path':str(checker),**meta(checker.read_bytes())},'fullBodies':len(rows),'fullBytes':proof['fullBytes'],'inverseSteps':[len(x['steps']) for x in chains],'protectedFiles':len(before),'runtime':'NOT_RUN'}))
