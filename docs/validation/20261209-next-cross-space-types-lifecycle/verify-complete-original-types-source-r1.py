import pathlib,json,hashlib,re,datetime
S=pathlib.Path(__file__).resolve().parents[1]
P='Anytype/Sources/ServiceLayer/CrossSpaceTypes/CrossSpaceTypesStorage.swift'
F='AnytypeTests/Services/CrossSpaceTypesStorageLifecycleTests.swift'
def sha(b):return hashlib.sha256(b).hexdigest()
def meta(p):
 b=p.read_bytes();return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
proof=json.loads((S/'docs/product-whole-inverse-r1.json').read_bytes())
observations=[]
for chain in proof['chains']:
 first=(S/chain['from']/P).read_text();last=(S/chain['to']/P).read_text();current=first
 assert sha(current.encode())==chain['fromSHA256']
 for op in chain['operations']:
  i=op['index'];assert current[i:i+len(op['before'])]==op['before']
  current=current[:i]+op['after']+current[i+len(op['before']):]
 assert current==last and sha(current.encode())==chain['toSHA256']
 for op in reversed(chain['operations']):
  i=op['index'];assert current[i:i+len(op['after'])]==op['after']
  current=current[:i]+op['before']+current[i+len(op['after']):]
 assert current==first
 observations.append({'from':chain['from'],'to':chain['to'],'wholeForwardAndInverseExact':True,'operations':len(chain['operations'])})
original=(S/'original'/P).read_text();baseline=(S/'baseline'/P).read_text();candidate=(S/'candidate'/P).read_text()
prefix=original[:original.index('actor CrossSpaceTypesStorage:')]
assert baseline.startswith(prefix) and candidate.startswith(prefix)
getter=original[original.index('    var allTypesSequence: AnyAsyncSequence<[ObjectDetails]> {',original.index('actor CrossSpaceTypesStorage:')):original.index('\n    init()')]
assert getter in baseline and getter in candidate
originalStartStop=original[original.index('    func startSubscription() async {'):]
assert baseline[baseline.index('    func startSubscription() async {'):]==originalStartStop
assert 'allTypesStream.send(state.items)' in candidate and '.compactMap' not in candidate
for body in (baseline,candidate):
 assert body.count('Container.shared.crossSpaceTypesSubscriptionBuilder()')==1
 assert body.count('Container.shared.subscriptionStorageProvider()')==1
 assert body.count('subscriptionStorageProvider.createSubscriptionStorage(subId: subscriptionBuilder.subscriptionId)')==2
 assert body.index('Container.shared.crossSpaceTypesSubscriptionBuilder()') < body.index('Container.shared.subscriptionStorageProvider()') < body.index('subscriptionStorageProvider.createSubscriptionStorage(')
fixture=(S/'candidate'/F).read_bytes();assert fixture==(S/'baseline'/F).read_bytes()
text=fixture.decode()
methods=re.findall(r'^    func (test\w+)\(\) async throws \{',text,re.M)
assert len(methods)==len(set(methods))==15
assert '@MainActor\nfinal class CrossSpaceTypesStorageLifecycleTests: XCTestCase' in text
assert 'let storage = SubscriptionStorage(' in text
assert 'await EventsBunch(contextId: "", middlewareEvents: [message]).send()' in text
assert 'ObjectDetailsStorage()' in text and 'fixture.opaque.type.value' in text
assert 'Participant' not in text and 'Task.detached' not in text
assert 'timeout: 2' in text and '5_000_000_000' in text and text.count('timeout: 0.05')==2
manifest=json.loads((S/'original-contracts/manifest-r1.json').read_bytes())
protected=[]
for row in manifest['files']:
 p=S/'original-contracts'/row['repoPath'];m=meta(p)
 assert m['bytes']==row['bytes'] and m['sha256']==row['sha256'] and m['gitBlob']==row['gitBlob']
 protected.append(m)
builder=(S/'original-contracts/Anytype/Sources/ServiceLayer/CrossSpaceTypes/CrossSpaceTypesSubscriptionBuilder.swift').read_text()
expectedKeys=re.findall(r'BundledPropertyKey\.(\w+)\.rawValue',builder)
assert expectedKeys==['id','name','pluralName','uniqueKey','spaceId','resolvedLayout','recommendedLayout','iconEmoji','iconName','iconOption','isHidden','isDeleted','lastUsedDate']
assert 'SearchHelper.layoutFilter([.objectType])' in builder and 'noDepSubscription: true' in builder
project=(S/'original-app-target/project.pbxproj').read_text()
assert '3D0DC0E12DFC9BC000E555FD' in project and '03C5C53F22DFD90C00DD91DE' in project
app=json.loads((S/'docs/original-app-target-source-membership-r1.json').read_bytes())
assert app['fixture']==F and app['projectFileEdited'] is False
assert meta(S/'original-app-target/project.pbxproj')['sha256']==app['originalProject']['sha256']
res={'schema':'original-types-source-conservation/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourceFiles':[meta(S/k/P) for k in ('original','baseline','candidate')],'fixture':meta(S/'candidate'/F),'wholeChains':observations,'originalProtocolAndWholeSequenceGetterExact':True,'baselineOriginalStartStopBodiesExact':True,'defaultFactoriesRemainBuilderThenProviderThenStorage':True,'completeObjectDetailsPassthroughRetained':True,'originalBuilder13Keys':expectedKeys,'sameComplete15Fixture':True,'genuineMethodNames':methods,'protectedCompleteContracts':protected,'protectedContractCount':len(protected),'originalAppProject':meta(S/'original-app-target/project.pbxproj'),'actualExecution':'GCP source bytes, indexed inverse and source membership only','SwiftTypecheck':'NOT_RUN','AppTests':'NOT_RUN','Native':'NOT_RUN','noTestOutcomeInferred':True}
p=S/'docs/actual-original-source-conservation-r1.json'
with p.open('x') as f:json.dump(res,f,ensure_ascii=False,sort_keys=True,indent=2);f.write('\n')
print(json.dumps({'proof':meta(p),'methods':len(methods),'contracts':len(protected),'wholeOperations':sum(x['operations'] for x in observations),'Swift':'NOT_RUN','App':'NOT_RUN','Native':'NOT_RUN'}))
