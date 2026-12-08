import json,sys,pathlib,hashlib,datetime,re
c=json.loads(''.join(sys.argv[1:])); E=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/engine-topic-question-batching-source-peer-r1'); S=E.parent/'topic-question-batching-preclaim-r1/source-r1'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def metadata(p):
 b=p.read_bytes();return {'path':str(p),'bytes':len(b),'sha256':sha(b)}
def write(p,j):
 b=(json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode();assert not p.exists(),str(p)
 with p.open('xb') as f:f.write(b)
 assert p.read_bytes()==b
 return metadata(p)
packet=write(E/'independent-complete-public-response-packet-r1.json',c)
rows=[]
for d in c['publicRows']:
 e=d['expected'];a=d['actual'];b=a['content'].encode()
 assert len(b)==e['bytes'] and sha(b)==e['sha256'] and blob(b)==e['gitBlob']==a['sha']
 if e['path'].startswith('docs/'):
  p=S/'docs'/pathlib.Path(e['path']).name
 else:
  profile='candidate' if e['ref'].startswith('bcf707') else 'baseline'
  p=S/profile/e['path']
 assert p.read_bytes()==b
 rows.append(e|{'independentCompleteBodyEqual':True,'localPath':str(p)})
oldrows=[]
for d in c['oldFixtures']:
 e=d['expected'];a=d['actual'];b=a['content'].encode()
 assert len(b)==e['bytes'] and sha(b)==e['sha256'] and blob(b)==e['gitBlob']==a['sha']
 assert pathlib.Path(e['path']).read_bytes()==b
 methods=re.findall(r'    func (test\w+)\(',a['content'])
 assert methods==e['methods']
 oldrows.append({'ref':d['ref'],'path':d['path'],'bytes':len(b),'sha256':sha(b),'gitBlob':a['sha'],'methods':methods,'completeEqual':True})
for i in range(0,len(c['oldFixtures']),2):
 assert c['oldFixtures'][i]['actual']['content']==c['oldFixtures'][i+1]['actual']['content']
assert c['candidateCommit']['parents'][0]['sha']=='a37e8ce3b29c8ba195eae99bf9efbc55df511f67'
assert len(c['candidateCommit']['parents'])==1
assert c['baselineCommit']['parents'][0]['sha']=='83eac610282470663ef9ae493070ee4576f07d49'
assert len(c['baselineCommit']['parents'])==1
assert c['ref']['object']['sha']=='40fc0b824d002cb344a3f1dd31b3cb5a927546d2'
inverse=json.loads(c['publicRows'][8]['actual']['content']); chains=[]
for p in inverse['profiles']:
 before=pathlib.Path(p['parent']['path']).read_text(); after=pathlib.Path(p['child']['path']).read_text()
 assert sha(before.encode())==p['parent']['sha256'] and sha(after.encode())==p['child']['sha256']
 cur=before;steps=[]
 for op in p['operations']:
  assert sha(cur.encode())==op['parentSHA256']
  k=op['startCharacter'];old=op['before'];new=op['after']
  assert cur[k:k+len(old)]==old
  cur=cur[:k]+new+cur[k+len(old):]
  assert sha(cur.encode())==op['childSHA256']
  steps.append({'ordinal':op['ordinal'],'startCharacter':k,'beforeBytes':len(old.encode()),'afterBytes':len(new.encode()),'parentSHA256':op['parentSHA256'],'childSHA256':op['childSHA256'],'forwardExact':True})
 assert cur==after
 for op in reversed(p['operations']):
  assert sha(cur.encode())==op['childSHA256'];k=op['startCharacter'];new=op['after'];old=op['before']
  assert cur[k:k+len(new)]==new;cur=cur[:k]+old+cur[k+len(new):]
  assert sha(cur.encode())==op['parentSHA256']
 assert cur==before
 chains.append({'path':p['repositoryPath'],'parent':p['parent'],'child':p['child'],'steps':steps,'wholeForwardAndReverseExact':True})
fixture=c['publicRows'][2]['actual']['content']
assert fixture==c['publicRows'][10]['actual']['content']
methods=re.findall(r'    func (test\w+)\(',fixture)
assert methods==inverse['sameFixtureBothProfiles']['methods'] and len(methods)==10
assert '.Batch' not in fixture and '.retargeted' not in fixture and '.sharesQuestionSnapshot' not in fixture
bs=c['publicRows'][11]['actual']['content'];cs=c['publicRows'][0]['actual']['content']
bt=c['publicRows'][12]['actual']['content'];ct=c['publicRows'][1]['actual']['content']
def between(s,a,b):
 assert s.count(a)==1 and s.count(b)==1,(a,b)
 return s[s.index(a):s.index(b)]
equalSections=[]
def same(label,a,b):
 assert a==b,label
 equalSections.append({'name':label,'bytes':len(a.encode()),'sha256':sha(a.encode()),'byteExact':True})
same('Source original public Input initializer',between(bs,'        public init(source:','        /// Presentation only:'),between(cs,'        public init(source:','        /// Reuse this immutable'))
same('Source complete presentation/full validation/equality/hash',between(bs,'        /// Presentation only:','    public enum Scope:'),between(cs,'        /// Presentation only:','    public enum Scope:'))
same('Source Scope Row StorageKey and public stored fields',between(bs,'    public enum Scope:','    public init(input:'),between(cs,'    public enum Scope:','    public init(input:'))
same('Source complete action resolver/witness/load state',bs[bs.index('    /// Resolve a reviewed row'):],cs[cs.index('    /// Resolve a reviewed row'):])
same('Topic original group/input acquisition and validation',bt[:bt.index('        public func sourceInput(')],ct[:ct.index('        public func sourceInput(')])
same('Topic complete input witnesses and Match Coverage Row declarations',between(bt,'        public static func ==','    public init(input:'),between(ct,'        public static func ==','    public init(input:'))
same('Topic complete action resolver and state machine',bt[bt.index('    /// Called on a fresh authorized projection'):],ct[ct.index('    /// Called on a fresh authorized projection'):])
assert bt.count('try Task.checkCancellation()')==ct.count('try Task.checkCancellation()')==3
oldBody=between(bs,'            do {\n','        // Supplier order')
newBody=between(cs,'                do {\n','            // Keep the original')
normalized=''.join(line[4:] if line.startswith('    ') else line for line in newBody.splitlines(keepends=True)).replace('PinkhaResearchSourceQuestions.witness(record)','Self.witness(record)')
same('Original per-record resolver body with only indentation and Self qualification',oldBody,normalized)
assert 'providerID = Data(providerID.utf8)' in cs and 'canonicalKey = Data(canonicalKey.utf8)' in cs
assert cs.index('counts = Dictionary(grouping: scoped, by: StorageKey.init)')<cs.index('recordsByReference = Dictionary(grouping: scoped.filter { $0.item.kind == .ref })')
proof={'schema':'pinkha-independent-topic-batching-source-mechanics/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewer':'agent-e5f3e53795564c35a8d9e0db3f7368b4','run':'chat-3c33b21eeb3f4aae90058dc1f3074308','producer':'agent-30674a23edc04dc3b3771c6d255c64dd','task':'1221278824255810','fixedCandidate':c['candidateCommit']['sha'],'fixedBaseline':c['baselineCommit']['sha'],'fixedCurrentDocs':c['ref']['object']['sha'],'completeActualPublicPacket':packet,'publicRows':rows,'oldFixtureRows':oldrows,'completePublicBodies':len(rows)+len(oldrows),'completePublicBytes':sum(x['bytes'] for x in rows+oldrows),'chains':chains,'unchangedSections':equalSections,'fixtureMethods':methods,'sameFixtureBothProfiles':True,'oldMethodsUnchanged':22,'allMethodsPlanned':32,'cancellationChecks':3,'noInternalBatchAPIInFixture':True,'allWholeSourceChecksPassed':True,'NativeInvocations':0,'SwiftInvocations':0,'unitTestsExecuted':0,'timingResult':'NOT_RUN','sourceOwnerUnchanged':True}
out=write(E/'independent-whole-source-mechanical-review-r1.json',proof)
checker=pathlib.Path(sys.argv[0]).read_bytes();cp=E/'verify-original-topic-batching-source-r1.py'
assert not cp.exists()
with cp.open('xb') as f:f.write(checker)
print(json.dumps({'proof':out,'checker':metadata(cp),'packet':packet,'summary':{'bodies':proof['completePublicBodies'],'bytes':proof['completePublicBytes'],'inverseChains':[len(x['steps']) for x in chains],'unchangedSections':len(equalSections),'fixtureMethods':len(methods),'oldMethods':22,'Native':0,'testsRun':0}},ensure_ascii=False))
