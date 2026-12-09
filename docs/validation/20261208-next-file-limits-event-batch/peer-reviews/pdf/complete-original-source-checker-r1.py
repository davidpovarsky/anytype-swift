from pathlib import Path
import base64,concurrent.futures,datetime,hashlib,json,re,subprocess
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
S=B/'engine-file-limits-event-batch-preclaim-r1/source-r1'
E=B/'pdf-file-limits-event-batch-source-peer-r1';E.mkdir(exist_ok=True)
def h(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
seen={}
def checked(p,want=None,size=None):
 p=Path(p);b=p.read_bytes()
 if want:assert h(b)==want,(str(p),h(b),want)
 if size is not None:assert len(b)==size
 seen[str(p)]={'path':str(p),'bytes':len(b),'sha256':h(b)}
 return b
def out(name,v):
 b=(json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode();p=E/name
 with p.open('xb') as f:f.write(b)
 return {'path':str(p),'bytes':len(b),'sha256':h(b)}
pub=json.loads(checked(S/'full-public-source-readback-r1.json','da1b59297fd9bc984ced43ff94045cbe603825846b75c8069905d1b795dbbbd2',3300))
inv=json.loads(checked(S/'docs/product-whole-inverse-r1.json','74d00dc610c0bc92f3108e05ce028d0e505fdc062fdaf617eae3c9347c5746c4',3941))
cons=json.loads(checked(S/'docs/source-conservation-r1.json','774eccfc923924ce267f6a14d5d085518df4176fa7c9c55a68d7f5f76df2b3ea',4923))
types=json.loads(checked(S/'docs/original-event-type-contracts-r1.json','198004a3f7add9e2dc27a8bb92a853ece0895816c80314d56c2a19519d94603f',1759))
own=json.loads(checked(S.parent/'original-ownership-summary-r1.json','6d01033ae84fad94ddc505a6244227c5b3acf1ed69f0ec8b03b2fd40796746f2',5107))
private=own['privateCompleteProof'];checked(private['path'],private['sha256'],private['bytes'])
assert own['observedCommands']==2609 and own['allObservedChildGroupsAndTransportsClosed']
assert own['currentExactDirtyOrDifferentBodyConflicts']==0 and own['ownerReleaseInferred'] is False and own['boundedDiscoveryNotExhaustive'] is True
for r in cons['records']:checked(r['path'],r['sha256'],r['bytes'])
paths={r['path']:('candidate/'+r['path'] if r['path'].startswith(('Anytype/','AnytypeTests/')) else 'docs/'+r['path'].split('/')[-1]) for r in pub['records']}
requests=[]
for r in pub['records']:requests.append({'kind':'public','ref':pub['fixedPublicRef'],'path':r['path'],'local':str(S/paths[r['path']]),'expected':r})
for r in types['records']:requests.append({'kind':'contract','ref':r['ref'],'path':r['repositoryPath'],'local':str(S/'contracts'/r['repositoryPath'].split('/')[-1]),'expected':r})
for r in [{"path":"Anytype/Sources/Models/Documents/Events/Model/EventBunchSubscribtion.swift","mode":"100644","type":"blob","sha":"50648745e91360e1dd3700c4bc78eee684a6e200","size":2004,"url":"https://api.github.com/repos/davidpovarsky/anytype-swift/git/blobs/50648745e91360e1dd3700c4bc78eee684a6e200"},{"path":"Anytype/Sources/Models/Documents/Events/Model/EventsBunch.swift","mode":"100644","type":"blob","sha":"d28e55bd1e31bbb3380b52661f1b2603e6f421f3","size":1675,"url":"https://api.github.com/repos/davidpovarsky/anytype-swift/git/blobs/d28e55bd1e31bbb3380b52661f1b2603e6f421f3"},{"path":"Anytype/Sources/ServiceLayer/Block/File/FileActionsService.swift","mode":"100644","type":"blob","sha":"d02ec2aa6ec9becad6d2f36a4c1fbb95027030da","size":9968,"url":"https://api.github.com/repos/davidpovarsky/anytype-swift/git/blobs/d02ec2aa6ec9becad6d2f36a4c1fbb95027030da"},{"path":"Anytype/Sources/ServiceLayer/Block/File/FileActionsServiceProtocol.swift","mode":"100644","type":"blob","sha":"1cdad58eaf2505ec9010f43d36fe26c8cb7f945c","size":2786,"url":"https://api.github.com/repos/davidpovarsky/anytype-swift/git/blobs/1cdad58eaf2505ec9010f43d36fe26c8cb7f945c"},{"path":"Modules/Services/Sources/Models/Usage/NodeUsage.swift","mode":"100644","type":"blob","sha":"5313cb038687c1f860bd6f25c52783d628aa8e07","size":1052,"url":"https://api.github.com/repos/davidpovarsky/anytype-swift/git/blobs/5313cb038687c1f860bd6f25c52783d628aa8e07"},{"path":"Modules/Services/Sources/Models/Usage/NodeUsageInfo.swift","mode":"100644","type":"blob","sha":"c29b942557f15265265c7cd89eebecdb7e017ddb","size":479,"url":"https://api.github.com/repos/davidpovarsky/anytype-swift/git/blobs/c29b942557f15265265c7cd89eebecdb7e017ddb"},{"path":"Modules/Services/Sources/Models/Usage/SpaceUsage.swift","mode":"100644","type":"blob","sha":"11db09a6d2f67e6eac18179b192d41a1ac8670f6","size":731,"url":"https://api.github.com/repos/davidpovarsky/anytype-swift/git/blobs/11db09a6d2f67e6eac18179b192d41a1ac8670f6"}]:
 name=r['path'].split('/')[-1]
 local=S/'contracts'/name
 requests.append({'kind':'contract','ref':'83eac610282470663ef9ae493070ee4576f07d49','path':r['path'],'local':str(local) if local.exists() else None,'expected':{'bytes':r['size'],'gitBlobSHA':r['sha']}})
requests.extend([
 {'kind':'original','ref':'83eac610282470663ef9ae493070ee4576f07d49','path':'Anytype/Sources/ServiceLayer/FileLimitsStorage/FileLimitsStorage.swift','local':str(S/'original/Anytype/Sources/ServiceLayer/FileLimitsStorage/FileLimitsStorage.swift'),'expected':{'bytes':2058,'sha256':inv['originalSHA256']}},
 {'kind':'upstream','repo':'anyproto/anytype-swift','ref':'7f4faf14b1d14274564a182c223d408527ce028f','path':'Anytype/Sources/ServiceLayer/FileLimitsStorage/FileLimitsStorage.swift','local':str(S/'original/Anytype/Sources/ServiceLayer/FileLimitsStorage/FileLimitsStorage.swift'),'expected':{'bytes':2058,'sha256':inv['originalSHA256']}},
 {'kind':'app-project','ref':'83eac610282470663ef9ae493070ee4576f07d49','path':'Anytype.xcodeproj/project.pbxproj','local':None,'expected':{'bytes':166737,'sha256':'16ea0510d7e29e5b35cb603e668d76697ae084ad0579e54828fc86a9d5ccdad6','gitBlobSHA':'88772019f5aa881432cc6b1bea1fc4bb2a63c108'}}
])
def fetch(r):
 repo=r.get('repo','davidpovarsky/anytype-swift')
 p=subprocess.run(['gh','api','repos/'+repo+'/contents/'+r['path']+'?ref='+r['ref']],capture_output=True,timeout=35)
 assert p.returncode==0,(r['path'],p.returncode,p.stderr.decode())
 j=json.loads(p.stdout);b=base64.b64decode(j['content'])
 assert len(b)==j['size'] and blob(b)==j['sha']
 expected=r['expected'];assert len(b)==expected['bytes']
 if 'sha256' in expected:assert h(b)==expected['sha256']
 if 'gitBlobSHA' in expected:assert blob(b)==expected['gitBlobSHA']
 if r['local']:assert Path(r['local']).read_bytes()==b
 return r,j,b
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:actual=list(pool.map(fetch,requests))
rows=[];responses=[];bodies={}
for r,j,b in actual:
 k=r['path'];bodies[(r['kind'],k)]=b
 rows.append({'kind':r['kind'],'repository':r.get('repo','davidpovarsky/anytype-swift'),'ref':r['ref'],'path':k,'bytes':len(b),'sha256':h(b),'gitBlobSHA':blob(b),'localEqual':bool(r['local'])})
 responses.append({'request':r,'response':j})
 p=E/'complete-fixed-original-public-source'/r['kind']/k;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
packet=out('complete-fixed-public-source-and-contract-responses-r1.json',responses)
# Complete current commit graphs, no inferred shared integration.
graphs={}
for key,endpoint in {
 'branch':'git/ref/heads/codex/chatgpt-wave15-next-file-limits-event-batch-20261208',
 'product':'commits/50fcd7cd6418ba6cf7eb1543960004138eacf83d',
 'docs':'commits/60f194dc4b86497c154a3104e27cf4b9a66d6abc',
 'readback':'commits/88900276cd016499580b3305ba7cc4a871e63c7b'
}.items():
 rr=subprocess.run(['gh','api','repos/davidpovarsky/anytype-swift/'+endpoint],capture_output=True,timeout=35,check=True)
 graphs[key]=json.loads(rr.stdout)
assert graphs['branch']['object']['sha']=='88900276cd016499580b3305ba7cc4a871e63c7b'
assert [p['sha'] for p in graphs['product']['parents']]==['83eac610282470663ef9ae493070ee4576f07d49']
assert {f['filename'] for f in graphs['product']['files']}==set(cons['productPaths'])
assert [p['sha'] for p in graphs['docs']['parents']]==['50fcd7cd6418ba6cf7eb1543960004138eacf83d']
assert len(graphs['docs']['files'])==6 and all(f['status']=='added' and f['filename'].startswith('docs/validation/20261208-next-file-limits-event-batch/') for f in graphs['docs']['files'])
assert [p['sha'] for p in graphs['readback']['parents']]==['60f194dc4b86497c154a3104e27cf4b9a66d6abc']
assert len(graphs['readback']['files'])==1 and graphs['readback']['files'][0]['filename'].endswith('/full-public-source-readback-r1.json')
graph=out('complete-current-original-commit-graphs-r1.json',graphs)
path='Anytype/Sources/ServiceLayer/FileLimitsStorage/FileLimitsStorage.swift'
original=bodies[('original',path)];candidate=bodies[('public',path)]
t=original.decode();operations=[]
for x in inv['operations']:
 assert h(t.encode())==x['beforeSHA256']
 i=x['offsetCodepoints'];assert t[i:i+len(x['old'])]==x['old']
 t=t[:i]+x['new']+t[i+len(x['old']):]
 assert h(t.encode())==x['afterSHA256']
 operations.append({'index':x['index'],'name':x['name'],'offsetCodepoints':i,'beforeSHA256':x['beforeSHA256'],'afterSHA256':x['afterSHA256']})
assert t.encode()==candidate
for x in reversed(inv['operations']):
 i=x['offsetCodepoints'];assert t[i:i+len(x['new'])]==x['new']
 t=t[:i]+x['old']+t[i+len(x['new']):]
 assert h(t.encode())==x['beforeSHA256']
assert t.encode()==original
def decl(text,key):
 i=text.index(key);a=text.index('{',i);level=0
 for z in range(a,len(text)):
  if text[z]=='{':level+=1
  elif text[z]=='}':
   level-=1
   if level==0:return text[i:z+1]
 raise AssertionError(key)
a=original.decode();c=candidate.decode()
stable=[]
for key in ['protocol FileLimitsStorageProtocol','var nodeUsage: AnyPublisher','private func stopSubscription()']:
 assert decl(a,key)==decl(c,key)
 stable.append({'declaration':key,'bytes':len(decl(a,key).encode()),'sha256':h(decl(a,key).encode())})
expectedHandle=decl(a,'private func handle(events: EventsBunch)').replace('else { return }','else { continue }')
assert expectedHandle==decl(c,'private func handle(events: EventsBunch)')
assert c.count('Int64(clamping:')==a.count('Int64(clamping:')==3
assert decl(a,'private func setupInitialState()').replace('fileService.nodeUsage()','loadNodeUsage()')==decl(c,'private func setupInitialState()')
assert decl(a,'private func setupSubscription()').replace('EventBunchSubscribtion.default.addHandler','registerHandler')==decl(c,'private func setupSubscription()')
assert 'let fileService = Container.shared.fileActionsService()' in c
assert 'loadNodeUsage: { try await fileService.nodeUsage() }' in c
assert 'registerHandler: { EventBunchSubscribtion.default.addHandler($0) }' in c
fixture=bodies[('public','AnytypeTests/Services/FileLimitsStorageEventsTests.swift')].decode()
methods=re.findall(r'^    func (test\w+)\(\) async throws \{',fixture,re.M)
assert methods==cons['AppHostedFixtureMethods'] and len(methods)==len(set(methods))==7
assert 'private func handle' not in fixture and 'FileLimitsStorage(' in fixture and '@testable import Anytype' in fixture
assert 'XCTWaiter.fulfillment(of: [terminal], timeout: 2)' in fixture
assert 'throw FileLimitsEventFixtureError.finalEventDidNotPublish' in fixture
assert 'terminal.assertForOverFulfill = true' in fixture
assert 'withExtendedLifetime(storage) {}' in fixture
assert 'UInt64.max' in fixture and 'Int64.max' in fixture
for field in ('filesCount','cidsCount','bytesUsage','bytesLeft','bytesLimit','localBytesUsage'):assert 'actual.node.'+field in fixture
for field in ('spaceID','filesCount','cidsCount','bytesUsage'):assert 'actualSpace.'+field in fixture
pbx=bodies[('app-project','Anytype.xcodeproj/project.pbxproj')].decode()
assert 'PBXFileSystemSynchronizedRootGroup' in pbx and 'path = AnytypeTests;' in pbx and 'Anytype.app' in pbx and 'TEST_HOST' in pbx
for name,field in [('LocalUsage','localBytesUsage'),('SpaceUsage','bytesUsage'),('LimitUpdated','bytesLimit')]:
 p='Modules/ProtobufMessages/Sources/Protocol/Events/Anytype_Event.File.'+name+'.swift'
 body=bodies[('contract',p)].decode()
 assert re.search(r'var\s+'+field+r'\s*:\s*UInt64',body)
assert all(h(Path(p).read_bytes())==r['sha256'] for p,r in seen.items())
publicRows=[r for r in rows if r['kind']=='public'];assert len(publicRows)==8 and sum(r['bytes'] for r in publicRows)==36145
proof={'schema':'pinkha-independent-original-file-limits-source-mechanical-review/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'status':'PASS','task':'1221292564197486','productCommit':graphs['product']['sha'],'currentDocs':graphs['branch']['object']['sha'],
 'completePublicAndOriginalBodies':rows,'publicCount':len(publicRows),'publicBytes':sum(x['bytes'] for x in publicRows),'allCompleteReadBytes':sum(x['bytes'] for x in rows),
 'wholeForwardReverseOperations':operations,'allOriginalBodiesStable':True,'checkedLocalInputs':list(seen.values()),'stableOriginalDeclarations':stable,
 'handleOnlyUnknownReturnToContinue':True,'allThreeOriginalInt64ClampsExact':True,'originalInitialLoadAndNestedTaskExceptInjectedCallsExact':True,'sameDefaultFactoryAndDispatcher':True,
 'fixtureMethods':methods,'fixtureUsesActualOriginalStoreAndModels':True,'realTerminalPublisherWaitWithExplicitTimeoutFailure':True,'allOriginalNodeAndSpaceMetadataAsserted':True,
 'originalAppHostAndSynchronizedAnytypeTestsGroupRetained':True,'wholeOriginalCommitGraphs':graph,'completeFixedResponses':packet,
 'ownership':'Fresh exact task/HB/Git/GCP checked, Root allocation and current Engine exclusive freeze. Original audit all2609 groups/3 transports closed;409 unknown rows and all historical ownership retained.',
 'runtimeTestsExecuted':0,'SwiftCompile':'NOT_RUN','AppTests':'NOT_RUN','Native':0,'MacActions':0,'productEdits':0,'sourceReviewOnly':True}
print(json.dumps(out('whole-original-file-limits-source-mechanical-review-r1.json',proof)))
