from pathlib import Path
import json,hashlib,subprocess,base64,datetime,re
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'pdf-p2p-status-lifecycle-source-peer-r1';O=B/'engine-p2p-status-lifecycle-preclaim-r1';S=O/'source-r1'
ROOT='83eac610282470663ef9ae493070ee4576f07d49';PRODUCT='c868c06e75b962006aad1f09353181f315b9c5b2';FIXED='c2f2b7b2f049ee64f46fdfb6ae33f45b85a492fa'
PROD='Anytype/Sources/ServiceLayer/P2PStatus/P2PStatusStorage.swift';TEST='AnytypeTests/Services/P2PStatusStorageLifecycleTests.swift'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def desc(p):
 p=Path(p);d=p.read_bytes();return {'path':str(p),'bytes':len(d),'sha256':sha(d),'gitBlobSHA':blob(d)}
def put(name,data):
 p=E/name;b=data if isinstance(data,bytes) else (json.dumps(data,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
 with p.open('xb') as f:f.write(b)
 return desc(p)
def api(path):
 r=subprocess.run(['gh','api','repos/davidpovarsky/anytype-swift/'+path],capture_output=True,timeout=30)
 assert r.returncode==0,(path,r.returncode,r.stderr.decode())
 return json.loads(r.stdout)
def exact_decl(text,prefix):
 assert text.count(prefix)==1,prefix
 start=text.index(prefix);brace=text.index('{',start);level=1;i=brace+1
 while level:
  if text[i]=='{':level+=1
  elif text[i]=='}':level-=1
  i+=1
 # Producer's full declaration convention includes its one original terminal LF.
 assert text[i:i+1]=='\n',(prefix,'missing final LF')
 return text[start:i+1].encode()
receipt=json.loads((S/'full-public-source-readback-r1.json').read_text())
inverse=json.loads((S/'docs/product-whole-inverse-r1.json').read_text())
cons=json.loads((S/'docs/source-conservation-r1.json').read_text())
sync=B/'engine-sync-status-lifecycle-preclaim-r1/source-r1/candidate'
syncP=sync/'Anytype/Sources/ServiceLayer/SyncStatus/SyncStatusStorage.swift'
syncF=sync/'AnytypeTests/Services/SyncStatusStorageLifecycleTests.swift'
paths=list(dict.fromkeys([S/'full-public-source-readback-r1.json',S/'docs/product-whole-inverse-r1.json',S/'docs/source-conservation-r1.json',S/'baseline'/PROD]+[Path(r['localPath']) for r in receipt['rows']]+[syncP,syncF,O/'complete-exact-p2p-source-ownership-r1.private.json',O/'fresh-original-source-and-owner-preclaim-r1.private.json']))
before={str(p):desc(p) for p in paths}
packet=json.loads((E/'complete-original-fixed-git-response-bodies-r1.json').read_text())
rows=packet['rows'];assert len(rows)==18
decoded={}
for row in rows:
 d=base64.b64decode(row['response']['content'])
 assert row['response']['sha']==blob(d)==row['gitBlobSHA']
 assert d==row['bodyUTF8'].encode() and sha(d)==row['sha256'] and len(d)==row['bytes']
 decoded[(row['kind'],row['key'])]=d
for row in receipt['rows']:
 d=decoded[('public',row['publicPath'])]
 assert d==Path(row['localPath']).read_bytes()
 assert row['gitBlobSHA']==blob(d) and row['sha256']==sha(d) and row['bytes']==len(d)
graph=json.loads((E/'complete-actual-original-git-scope-r1.json').read_text())
assert [p['sha'] for p in graph['commit']['parents']]==[ROOT]
changes={f['filename']:f['status'] for f in graph['commit']['files']}
assert {p:s for p,s in changes.items() if not p.startswith('docs/validation/20261208-next-p2p-status-lifecycle/')}=={PROD:'modified',TEST:'added'}
assert all(f['filename'].startswith('docs/validation/20261208-next-p2p-status-lifecycle/') for f in graph['compare']['files'])
ref=api('git/ref/heads/codex/chatgpt-wave15-next-p2p-status-lifecycle-20261208');assert ref['object']['sha']==FIXED
retainedTrees=json.loads((E/'complete-original-fixed-tree-and-ref-verification-r1.json').read_text())
originalTree=retainedTrees['originalTree'];fixedTree=retainedTrees['fixedTree']
assert originalTree.get('truncated') is False and fixedTree.get('truncated') is False
tree={r['path']:r for r in originalTree['tree']};ft={r['path']:r for r in fixedTree['tree']}
assert TEST not in tree and tree[PROD]['sha']==inverse['baseline']['gitBlobSHA']
for row in receipt['rows']:assert ft[row['publicPath']]['sha']==row['gitBlobSHA']
graph2=desc(E/'complete-original-fixed-tree-and-ref-verification-r1.json')
a=Path(inverse['baseline']['path']).read_bytes();b=Path(inverse['candidate']['path']).read_bytes();f=Path(inverse['fixture']['path']).read_bytes()
assert a==decoded[('contract','original')]
assert sha(a)==inverse['baseline']['sha256'] and sha(b)==inverse['candidate']['sha256'] and sha(f)==inverse['fixture']['sha256']
cur=a;forward=[]
for i,op in enumerate(inverse['operations']):
 old=op['old'].encode();new=op['new'].encode()
 assert sha(cur)==op['beforeSHA256'] and cur.count(old)==op['count']==1
 assert cur.index(old)==op['beforeOffset']
 cur=cur.replace(old,new);assert sha(cur)==op['afterSHA256'] and cur.index(new)==op['afterOffset']
 forward.append({'index':i,'beforeSHA256':op['beforeSHA256'],'afterSHA256':sha(cur),'oldBytes':len(old),'newBytes':len(new),'wholeForwardExact':True})
assert len(forward)==4 and cur==b
for op in reversed(inverse['operations']):
 old=op['old'].encode();new=op['new'].encode()
 assert sha(cur)==op['afterSHA256'] and cur.count(new)==1
 cur=cur.replace(new,old);assert sha(cur)==op['beforeSHA256']
assert cur==a
at=a.decode();bt=b.decode();tf=f.decode()
prefix=at[:at.index('actor P2PStatusStorage')].encode()
assert bt.startswith(prefix.decode()) and len(prefix)==cons['originalProtocolAndImports']['bytes'] and sha(prefix)==cons['originalProtocolAndImports']['sha256']
p='    nonisolated func statusPublisher(spaceId: String) -> AnyPublisher<P2PStatusInfo, Never> {'
pub=exact_decl(at,p);assert pub==exact_decl(bt,p)
assert len(pub)==cons['originalPublisher']['bytes'] and sha(pub)==cons['originalPublisher']['sha256']
ss=syncP.read_text();sf=syncF.read_text();reused=[]
for p,claim in cons['reusedAcceptedSyncLifetimeMethods'].items():
 x=exact_decl(bt,p);y=exact_decl(ss,p)
 assert x==y and len(x)==claim['bytes'] and sha(x)==claim['sha256'],(p,len(x),sha(x))
 reused.append({'prefix':p,'bytes':len(x),'sha256':sha(x),'wholeOriginalSyncBodyEqual':True})
p='private final class RegistrationDriver: @unchecked Sendable {'
driverClass=exact_decl(tf,p)
assert driverClass==exact_decl(sf,p)
header='// This driver controls only the existing async registration boundary. It keeps\n'
assert tf.count(header)==sf.count(header)==1
driver=tf[tf.index(header):].encode();originalDriver=sf[sf.index(header):].encode()
assert driver==originalDriver and driver.endswith(driverClass)
assert len(driver)==cons['originalRegistrationDriver']['bytes'] and sha(driver)==cons['originalRegistrationDriver']['sha256']
methods=re.findall(r'^    func (test\w+)\(',tf,re.M)
assert methods==cons['fixtureMethods'] and len(methods)==15
assert not any(x in tf for x in ['XCTSkip','XCTExpectFailure'])
protectedPublic=[]
for row in rows:
 if row['kind']!='contract':continue
 key=row['key']
 if key in ('invocation','login'):
  # Full original blobs are independently decoded; actual unchanged commit scope also protects their paths.
  protectedPublic.append({k:row[k] for k in ['key','bytes','sha256','gitBlobSHA']});continue
 if key in ('Modules/AnytypeCore/AnytypeCore/Utils/AtomicStorage.swift','Anytype.xcodeproj/project.pbxproj'):path=key
 else:
  c={'eventBus':'Anytype/Sources/Models/Documents/Events/Model/EventBunchSubscribtion.swift','events':'Anytype/Sources/Models/Documents/Events/Model/EventsBunch.swift','publisher':'Modules/AnytypeCore/AnytypeCore/Utils/AtomicPublishedStorage.swift','adapter':'Modules/ProtobufMessages/Sources/ServiceMessageHandlerAdapter.swift','listener':'Anytype/Sources/ApplicationLayer/MiddlewareEventsListener.swift','di':'Anytype/Sources/ServiceLayer/ServicesDI.swift','original':PROD};path=c[key]
 assert tree[path]['sha']==row['gitBlobSHA']
 if key!='original':assert ft[path]['sha']==tree[path]['sha']
 protectedPublic.append({'path':path,**{k:row[k] for k in ['key','bytes','sha256','gitBlobSHA']}})
assert 'guard self.registration === registration, !registration.value.isCancelled else { return }' in bt
assert 'case .p2PStatusUpdate(let update):\n                storage.value[update.spaceID] = update' in bt
assert 'addHandlerAwaiting(handler)' in bt and 'EventBunchSubscribtion.default.addHandler {' not in bt
pbx=decoded[('contract','Anytype.xcodeproj/project.pbxproj')].decode()
assert 'path = AnytypeTests; sourceTree = "<group>";' in pbx and TEST.split('/',1)[1] not in pbx
assert 'fileSystemSynchronizedGroups = (\n\t\t\t\t3D0DC0E12DFC9BC000E555FD /* AnytypeTests */' in pbx
assert 'TEST_HOST = ' in pbx and 'Anytype.app' in pbx
after={str(p):desc(p) for p in paths};assert before==after
proof={'schema':'pinkha.independent-original-p2p-source-mechanical-review/2','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewer':{'agent':'agent-8af61d3d52e94198b2d2a0e250635bbb','run':'chat-f4487ab8e6b34c8dabbdda5d676e76ed','task':'1221288447145234','sourceMiB':[160,256],'native':0},'verdict':'PASS_SOURCE_MECHANICAL_ONLY','fixedProduct':PRODUCT,'fixedDocs':FIXED,'base':ROOT,'publicBodyRows':[{k:v for k,v in r.items() if k not in ('bodyUTF8','response')} for r in rows],'publicProductBodyCount':7,'publicProductBytes':sum(r['bytes'] for r in rows if r['kind']=='public'),'completeFetchedBodyCount':len(rows),'completeFetchedBytes':sum(r['bytes'] for r in rows),'completePublicPacket':desc(E/'complete-original-fixed-git-response-bodies-r1.json'),'actualGitGraph':desc(E/'complete-actual-original-git-scope-r1.json'),'fullFixedTreesAndRef':graph2,'wholeSourceForwardReverse':forward,'wholeSourceForwardAndReverseExact':True,'originalProtectedBodiesStable':list(before.values()),'originalContracts':protectedPublic,'originalProtocolAndImports':cons['originalProtocolAndImports'],'originalPublisher':cons['originalPublisher'],'reusedSyncLifecycleFunctions':reused,'reusedOriginalRegistrationDriver':{'bytes':len(driver),'sha256':sha(driver)},'fixtureMethods':methods,'fullDeclarationHashConvention':'functions include one terminal LF; full reused driver includes its original 301-byte introductory comment and 3374-byte class; whole bytes independently equal','retainedReviewerDiagnostic':desc(E/'reviewer-declaration-final-lf-diagnostic-r1.json'),'actualOriginalAppTarget':{'projectBytes':166737,'projectSHA256':'16ea0510d7e29e5b35cb603e668d76697ae084ad0579e54828fc86a9d5ccdad6','existingSynchronizedAnytypeTestsRoot':True,'newFixtureNotExcluded':True,'originalAnytypeAppHostRetained':True},'productAndProvidersUnchangedOutsideExactScope':True,'swiftCompiled':False,'appTestsRun':0,'macOperations':0,'producerSourceEdits':0,'rawForeignBodiesPublished':False}
pd=put('whole-original-source-mechanical-review-r3.json',proof)
print(json.dumps({'mechanical':pd,'summary':{'inverseOperations':len(forward),'public7Bytes':proof['publicProductBytes'],'completeBodies':len(rows),'completeBytes':proof['completeFetchedBytes'],'stableFiles':len(before),'fixtureMethods':methods,'reused':reused}},ensure_ascii=False))
