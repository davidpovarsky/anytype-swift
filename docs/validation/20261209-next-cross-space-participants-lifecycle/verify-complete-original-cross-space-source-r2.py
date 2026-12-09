import pathlib,json,hashlib,datetime,re,sys
S=pathlib.Path(__file__).resolve().parents[1]
P='Anytype/Sources/ServiceLayer/CrossSpaceParticipants/CrossSpaceParticipantsStorage.swift'
F='AnytypeTests/Services/CrossSpaceParticipantsStorageLifecycleTests.swift'
def sha(b):return hashlib.sha256(b).hexdigest()
def meta(p):
 b=p.read_bytes();return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
proof=json.loads((S/'docs/product-whole-inverse-r1.json').read_text())
observations=[]
for chain in proof['chains']:
 first=(S/chain['from']/P).read_text();final=(S/chain['to']/P).read_text();v=first
 assert sha(v.encode())==chain['fromSHA256']
 for op in chain['operations']:
  i=op['index'];assert v[i:i+len(op['before'])]==op['before']
  v=v[:i]+op['after']+v[i+len(op['before']):]
 assert v==final and sha(v.encode())==chain['toSHA256']
 for op in reversed(chain['operations']):
  i=op['index'];assert v[i:i+len(op['after'])]==op['after']
  v=v[:i]+op['before']+v[i+len(op['after']):]
 assert v==first
 observations.append({'from':chain['from'],'to':chain['to'],'wholeForwardInverse':True,'operations':len(chain['operations'])})
original=(S/'original'/P).read_text();baseline=(S/'baseline'/P).read_text();candidate=(S/'candidate'/P).read_text()
protocol=original[:original.index('actor CrossSpaceParticipantsStorage:')]
assert baseline.startswith(protocol) and candidate.startswith(protocol)
getter=original[original.index('    var allParticipantsSequence: AnyAsyncSequence<[Participant]> {', original.index('actor CrossSpaceParticipantsStorage:')):original.index('\n    init()')]
assert getter in baseline and getter in candidate and 'throttle(milliseconds: 300, latest: true)' in getter
conversion='state.items.compactMap { try? Participant(details: $0) }'
assert conversion in candidate
assert 'data.items.compactMap { try? Participant(details: $0) }' in original
assert candidate.count('Container.shared.crossSpaceParticipantsSubscriptionBuilder()')==1
assert candidate.count('Container.shared.subscriptionStorageProvider()')==1
assert candidate.count('subscriptionStorageProvider.createSubscriptionStorage(subId: subscriptionBuilder.subscriptionId)')==2
assert baseline.count('subscriptionStorageProvider.createSubscriptionStorage(subId: subscriptionBuilder.subscriptionId)')==2
fixture=(S/'candidate'/F).read_bytes();assert fixture==(S/'baseline'/F).read_bytes()
text=fixture.decode();methods=re.findall(r'^    func (test\w+)\(\) async throws \{',text,re.M)
assert len(methods)==len(set(methods))==15
assert 'let storage = SubscriptionStorage(' in text and 'await EventsBunch(contextId: "", middlewareEvents: [message]).send()' in text
assert '@MainActor\nfinal class CrossSpaceParticipantsStorageLifecycleTests: XCTestCase' in text
assert 'timeout: 2' in text and '5_000_000_000' in text and text.count('timeout: 0.05')==2
assert 'Task.detached' not in text
manifest=json.loads((S/'original-contracts/manifest-r1.json').read_text())
protected=[]
for row in manifest['files']:
 p=S/'original-contracts'/row['repoPath'];m=meta(p)
 assert m['bytes']==row['bytes'] and m['sha256']==row['sha256'] and m['gitBlob']==row['gitBlob']
 protected.append(m)
res={'schema':'original-cross-space-source-conservation/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourceFiles':[meta(S/v/P) for v in ('original','baseline','candidate')],'fixture':meta(S/'candidate'/F),'wholeChains':observations,'protocolAndCompleteGetterUnchanged':True,'defaultFactoryOrderAndProviderLifetimePreserved':True,'participantConversionPreserved':True,'sameCompleteFixture':True,'genuineMethodNames':methods,'protectedCompleteContracts':protected,'protectedContractCount':len(protected),'actualExecution':'GCP source-byte and inverse checks only','SwiftTypecheck':'NOT_RUN','AppTests':'NOT_RUN','Native':'NOT_RUN','noTestOutcomeInferred':True}
p=S/'docs/actual-original-source-conservation-r1.json'
with p.open('x') as f:json.dump(res,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'proof':meta(p),'methods':len(methods),'protectedContracts':len(protected),'wholeOperations':sum(x['operations'] for x in observations),'Native':'NOT_RUN'}))
