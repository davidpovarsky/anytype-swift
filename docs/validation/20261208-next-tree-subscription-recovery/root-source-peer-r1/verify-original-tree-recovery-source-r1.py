import pathlib,json,hashlib,re,datetime
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
S=B/'engine-tree-subscription-recovery-preclaim-r1/source-r1'
D=B/'root-tree-subscription-recovery-source-peer-r1'
readlog=[]
def rd(p):
 p=pathlib.Path(p);a=p.stat();b=p.read_bytes();z=p.stat()
 assert (a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns)
 readlog.append({'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
 return b
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def check(b,m):
 assert len(b)==m['bytes'] and sha(b)==m['sha256']
 if m.get('gitBlobSHA'):assert blob(b)==m['gitBlobSHA']
fixed={}
gitrows=[]
for p in sorted(D.glob('full-fixed-git-packet-*-r1.private.json')):
 for x in json.loads(rd(p)):
  b=x['response']['content'].encode();assert x['response']['encoding']=='utf-8';assert blob(b)==x['response']['sha']
  key=(x['ref'],x['path']);assert key not in fixed;fixed[key]=b
  gitrows.append({'ref':x['ref'],'path':x['path'],'bytes':len(b),'sha256':sha(b),'gitBlobSHA':blob(b)})
assert len(fixed)==13 and sum(len(x) for x in fixed.values())==74872
freeze=json.loads(rd(S/'SOURCE_FREEZE_r1.json'));inverse=json.loads(rd(S/'docs/product-whole-inverse-r1.json'));cons=json.loads(rd(S/'docs/source-conservation-r1.json'))
assert sha((S/'SOURCE_FREEZE_r1.json').read_bytes())=='f46c0794f03413adfd9e06bd20e54693bd0ba31316e333a4c25f24bf26472b38'
base='83eac610282470663ef9ae493070ee4576f07d49';baseline='2bf14479b9614fdc0f2a488320c1ef764c6e230f';candidate='0fad7e7341703ee282650d1d349ed5e90f73be23'
manager='Anytype/Sources/ServiceLayer/Subscriptions/Tree/TreeSubscriptionManager.swift'
fixture='AnytypeTests/Services/TreeSubscriptionManagerRecoveryTests.swift'
for m in cons['fullFixedGitInputs']:
 b=rd(m['path']);check(b,m);rel=str(pathlib.Path(m['path']).relative_to(S/'original'))
 ref=base if rel==manager else candidate
 assert b==fixed[(ref,rel)]
assert len(cons['fullFixedGitInputs'])==8
for label,ref in [('baseline',baseline),('candidate',candidate)]:
 for name in [manager,fixture]:
  p=S/label/name;b=rd(p);assert b==fixed[(ref,name)]
  m=next(x for x in freeze['outputs'] if x['path']==str(p));check(b,m)
for m in freeze['docs']:
 check(rd(m['path']),m)
check(rd(freeze['proof']['path']),freeze['proof'])
values={k:rd(inverse[k]['path']) for k in ['original','baseline','candidate']}
nops=0
for chain in inverse['chains']:
 parent=values[chain['parent']];child=values[chain['child']];x=parent
 for op in chain['operations']:
  before=op['before'].encode();after=op['after'].encode();assert x.count(before)==1,op['name'];x=x.replace(before,after,1);nops+=1
 assert x==child
 for op in reversed(chain['operations']):
  before=op['before'].encode();after=op['after'].encode();assert x.count(after)==1,op['name'];x=x.replace(after,before,1)
 assert x==parent
assert nops==5
assert fixed[(baseline,fixture)]==fixed[(candidate,fixture)]
text=values['original'].decode();old=values['baseline'].decode();new=values['candidate'].decode();test=fixed[(candidate,fixture)].decode()
methods=re.findall(r'\bfunc\s+(test[A-Za-z0-9_]+)\s*\(',test)
assert len(methods)==len(set(methods))==15 and methods==cons['methods']
start='    func startOrUpdateSubscription(spaceId: String, objectIds newObjectIds: [String]) async -> Bool {'
assert text[text.index(start):]==old[old.index(start):]
protocol=text[text.index('protocol TreeSubscriptionManagerProtocol'):text.index('actor TreeSubscriptionManager')]
assert protocol in old and protocol in new
pub=text[text.index('        detailsPublisher = subscriptionStorage.statePublisher'):text.index('    }\n    \n    // MARK: - TreeSubscriptionDataBuilderProtocol')]
assert pub in old and pub in new
ids='        let newObjectIdsSet = Set(newObjectIds)\n        let objectIdsSet = Set(objectIds)\n        guard objectIdsSet != newObjectIdsSet || !subscriptionStarted else { return false }'
assert ids in old and ids in new
tail='        try? await subscriptionStorage.stopSubscription()\n        objectIds.removeAll()\n        subscriptionStarted = false'
assert tail in text and tail in old and tail in new
assert new.count('defer { endMutation() }')==2
assert new.index('objectIds = newObjectIds')>new.index('} catch {')
assert 'self.subscriptionStorageProvider = subscriptionStorageProvider' in old and 'subscriptionStorageProvider: provider)' in old
callerpath='Anytype/Sources/PresentationLayer/Modules/HomeWidgets/Widgets/Tree/Common/TreeWidgetViewModel.swift'
caller=fixed[(candidate,callerpath)].decode()
assert blob(fixed[(candidate,callerpath)])=='48b8fe9bab3e8ad81b3b3fa88d74cfb15c381c31'
assert 'let updated = await subscriptionManager.startOrUpdateSubscription(spaceId: widgetObject.spaceId, objectIds: childLinks)\n        if !updated {\n            updateTree()\n        }' in caller
assert '@MainActor\nfinal class TreeWidgetViewModel' in caller
scope=json.loads(rd(D/'actual-fixed-commit-scopes-r1.json'))
sm={x['label']:x for x in scope}
assert sm['candidateCommit']['parents']==[baseline] and [x['filename'] for x in sm['candidateCommit']['files']]==[manager]
assert sm['baselineCommit']['parents']==[base] and set(x['filename'] for x in sm['baselineCommit']['files'])=={manager,fixture}
assert sm['docsCommit']['parents']==[candidate] and all(x['filename'].startswith('docs/validation/20261208-next-tree-subscription-recovery/') for x in sm['docsCommit']['files'])
mechanical={'schema':'pinkha-root-original-tree-recovery-independent-mechanical/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'fixedGitBodies':gitrows,'fixedGitCount':13,'fixedGitBytes':74872,'wholeChains':2,'wholeOperations':5,'unchangedOriginalInputs':8,'fixtureMethods':methods,'sameBaselineAndCandidateFixture':True,'baselineOriginalStartAndStopWholeBodiesExact':True,'protocolPublisherIDSetStopResetExact':True,'originalDefaultFactoriesAndProviderLifetimeRetained':True,'originalCallerFullReadAndFalseRedrawVerified':True,'commitScopes':scope,'fullStableReads':readlog,'nativeInvocations':0,'AppBuild':'NOT_RUN','mountedUI':'NOT_RUN','performance':'NOT_MEASURED'}
p=D/'complete-original-tree-recovery-independent-mechanical-r1.json';b=(json.dumps(mechanical,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
with p.open('xb') as f:f.write(b)
print(json.dumps({'path':str(p),'bytes':len(b),'sha256':sha(b),'stableReads':len(readlog),'fixedGitBodies':13,'fixedGitBytes':74872,'methods':15,'sourceMechanical':'PASS'}))
