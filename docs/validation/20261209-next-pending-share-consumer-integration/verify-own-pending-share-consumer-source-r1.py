import pathlib,json,hashlib,base64,datetime,resource,time
resource.setrlimit(resource.RLIMIT_AS,(96*1024*1024,96*1024*1024));started=time.monotonic()
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/pending-share-original-consumer-integration-r3')
def git(kind,b):return hashlib.sha1(kind.encode()+b' '+str(len(b)).encode()+b'\0'+b).hexdigest()
def bound(m):
 b=pathlib.Path(m['path']).read_bytes();assert len(b)==m['bytes'] and hashlib.sha256(b).hexdigest()==m['sha256'],m['path'];return json.loads(b)
ip=D/'complete-pending-share-consumer-inputs-r1.private.json';ib=ip.read_bytes()
assert len(ib)==922322 and hashlib.sha256(ib).hexdigest()=='9b58c960b8044cf53ff6b5526a6efccc08b8a2d2aa9bf7aaa5d6858dff7b2d98'
v=json.loads(ib);bound(v['rootAuthority']);bound(v['ownAuthority']);trees={}
def absorb(ts):
 for h,t in ts.items():
  if h in trees:assert trees[h]['tree']==t['tree'],h
  trees[h]=t
nav=bound(v['treeLayers']['navigationBaseInput']);five=bound(nav['baseTreeSources']['originalFiveInput'])
for m in five['originalTreeParts']:absorb(bound(m))
absorb(five['newCompleteTrees']);absorb(bound(nav['baseTreeSources']['missing79Trees'])['completeTrees']);absorb(bound(nav['baseTreeSources']['publishedFiveTrees'])['completeChangedGitTrees'])
for m in nav['deltaTreeParts']:absorb(bound(m))
absorb(bound(v['treeLayers']['navigationSourcePublication'])['completeChangedGitTrees'])
absorb(bound(v['treeLayers']['navigationEvidencePublication'])['completeEvidenceChangedGitTrees'])
absorb(bound(v['treeLayers']['navigationFinalLeaf'])['fullFinalChangedGitTrees'])
absorb(bound(v['treeLayers']['pendingChatOriginalTrees']));absorb(v['newCompleteRootTrees'])
def treebody(t):
 es=sorted(t['tree'],key=lambda e:e['path'].encode()+(b'/' if e['type']=='tree' else b''))
 return b''.join((('40000' if e['mode']=='040000' else e['mode'])+' '+e['path']).encode()+b'\0'+bytes.fromhex(e['sha']) for e in es)
for h,t in trees.items():assert t['sha']==h and not t.get('truncated') and git('tree',treebody(t))==h,h
treecount=len(trees)
def at(root,path):
 h=root;ps=path.split('/')
 for i,s in enumerate(ps):
  e=next((r for r in trees[h]['tree'] if r['path']==s),None)
  if e is None:return None
  if i==len(ps)-1:return e
  assert e['type']=='tree';h=e['sha']
root=v['firstParent']['tree']['sha'];commits={**v['originalCommits'],v['firstParent']['sha']:v['firstParent']}
assert v['firstParent']['sha']=='0e4d4ba9f4ee41bdf20a18c1cdcb298cf027971d'
bodies={};sourceReads=[]
for r in v['sourceReads']:
 b=base64.b64decode(''.join(r['data']['content'].split()),validate=True);e=at(commits[r['ref']]['tree']['sha'],r['path'])
 assert e and git('blob',b)==e['sha']==r['expected']['sha']==r['data']['sha'] and len(b)==e['size']==r['expected']['size']
 bodies[(r['label'],r['path'])]=b;sourceReads.append({'label':r['label'],'path':r['path'],'ref':r['ref'],'bytes':len(b),'gitBlob':git('blob',b),'sha256':hashlib.sha256(b).hexdigest()})
assert len(sourceReads)==14
di='Anytype/Sources/ServiceLayer/ServicesDI.swift';base=bodies[('base',di)];pending=bodies[('original',di)];current=bodies[('currentRoot',di)]
assert git('blob',base)=='5aa2e8e5883b19c05035bcbc93d862755a88cc90'
assert git('blob',pending)=='af046bbb0406286744aa00b9b2139dc785a9ea07'
assert git('blob',current)=='03f22ff1985b288e512f9144b4402929dd08feec'
p=v['exactOriginalDIHunks']['originalPendingEdits'];m=v['exactOriginalDIHunks']['currentBaseEdits'];assert len(p)==len(m)==1 and not v['exactOriginalDIHunks']['overlappingBaseHunks']
pb=p[0]['before'].encode();pa=p[0]['after'].encode();mb=m[0]['before'].encode();ma=m[0]['after'].encode()
assert all(base.count(x)==1 for x in (pb,mb))
assert pending==base.replace(pb,pa,1) and current==base.replace(mb,ma,1)
assert current.count(pb)==1 and current.count(ma)==1 and current.count(mb)==0
assert pending.count(mb)==1 and pending.count(pa)==1 and pending.count(pb)==0
union=current.replace(pb,pa,1);assert union==pending.replace(mb,ma,1)
assert union.replace(pa,pb,1)==current and union.replace(ma,mb,1)==pending
assert union.replace(pa,pb,1).replace(ma,mb,1)==base and union.replace(ma,mb,1).replace(pa,pb,1)==base
assert len(union)==19455 and len(union)-len(current)==219 and len(union)-len(pending)==31
assert union.count(pa)==union.count(ma)==1
changes=[]
for r in v['sourceChanges']:
 before=at(root,r['path']);originalBase=at(commits[r['base']]['tree']['sha'],r['path']);after=at(commits[r['head']]['tree']['sha'],r['path'])
 assert (before or {}).get('sha')==(r['current'] or {}).get('sha') and (originalBase or {}).get('sha')==(r['before'] or {}).get('sha')
 assert after and after['sha']==r['after']['sha']
 raw=union if r['path']==di else bodies[('original',r['path'])]
 if r['path']!=di:
  assert (before or {}).get('sha')==(originalBase or {}).get('sha')
  if before:assert bodies[('currentRoot',r['path'])]==bodies[('base',r['path'])]
  assert git('blob',raw)==after['sha']
 changes.append({'path':r['path'],'before':None if before is None else before['sha'],'originalBase':None if originalBase is None else originalBase['sha'],'originalPostimage':after['sha'],'after':git('blob',raw),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'mode':after['mode'],'type':after['type'],'originalHead':r['head'],'consumption':'exact original PendingShare factory hunk on current Media body' if r['path']==di else 'exact original whole body'})
assert len(changes)==6 and sum(r['bytes'] for r in changes)==80433
quick=[]
for r in v['quickCaptureRootBodies']:
 raw=base64.b64decode(''.join(r['data']['content'].split()),validate=True);e=at(root,r['path'])
 assert e and git('blob',raw)==e['sha']==r['data']['sha']==r['expected']['sha'] and len(raw)==e['size']
 quick.append({'path':r['path'],'bytes':len(raw),'gitBlob':git('blob',raw),'sha256':hashlib.sha256(raw).hexdigest(),'originalConsumerRoot':v['firstParent']['sha'],'protectedQuickCapture':True})
assert len(quick)==3 and sum(r['bytes'] for r in quick)==74561
old=bound(v['previous93Proof']);preserved96=old['previous79']+[{**r,'gitBlob':r['after']} for r in old['sourcePaths']]+quick
assert len(preserved96)==96 and len({r['path'] for r in preserved96})==96 and sum(r['bytes'] for r in preserved96)==1553887
assert {r['path'] for r in preserved96}&{r['path'] for r in changes}=={di}
for r in preserved96:
 e=at(root,r['path']);assert e and e['sha']==r['gitBlob'] and e['size']==r['bytes']
preserved95=[r for r in preserved96 if r['path']!=di]
state=v['stateReference'];r=state['body'];raw=base64.b64decode(''.join(r['data']['content'].split()),validate=True)
stateMeta={'path':r['path'],'bytes':len(raw),'gitBlob':git('blob',raw),'sha256':hashlib.sha256(raw).hexdigest()}
assert len(raw)==360 and stateMeta['gitBlob']=='9ccba81c4a86a0dfa1ac1b6c92eb1d111c32ed93'
for x in state['reads']:assert at(commits[x['ref']]['tree']['sha'],x['path'])['sha']==stateMeta['gitBlob']
docs=[]
for r in v['selectedDocs']:
 raw=base64.b64decode(''.join(r['data']['content'].split()),validate=True);e=at(commits[r['ref']]['tree']['sha'],r['path'])
 assert e and git('blob',raw)==e['sha']==r['data']['sha']==r['expected']['sha'] and len(raw)==e['size']==r['expected']['size']
 assert at(root,r['path']) is None
 docs.append({'path':r['path'],'originalHead':r['ref'],'bytes':len(raw),'gitBlob':git('blob',raw),'sha256':hashlib.sha256(raw).hexdigest(),'mode':e['mode'],'type':e['type']})
assert len(docs)==6 and sum(r['bytes'] for r in docs)==43724
def walkdiff(a,b,prefix=''):
 if a==b:return []
 aa={} if a is None else {e['path']:e for e in trees[a]['tree']};bb={} if b is None else {e['path']:e for e in trees[b]['tree']};out=[]
 for name in sorted(set(aa)|set(bb)):
  x=aa.get(name);y=bb.get(name)
  if x and y and (x['sha'],x['mode'],x['type'])==(y['sha'],y['mode'],y['type']):continue
  if (x is None or x['type']=='tree') and (y is None or y['type']=='tree'):out+=walkdiff(x['sha'] if x else None,y['sha'] if y else None,prefix+name+'/')
  else:out.append({'path':prefix+name,'before':x,'after':y})
 return out
c=v['component'];originalDiff=walkdiff(commits[c['base']]['tree']['sha'],commits[c['head']]['tree']['sha'])
assert len(originalDiff)==44 and len([r for r in originalDiff if not r['path'].startswith('docs/')])==6
assert {r['path'] for r in originalDiff if not r['path'].startswith('docs/')}=={r['path'] for r in changes}
def roots_without_docs(sha):return {e['path']:(e['sha'],e['mode'],e['type']) for e in trees[sha]['tree'] if e['path']!='docs'}
assert roots_without_docs(commits[c['product']]['tree']['sha'])==roots_without_docs(commits[c['head']]['tree']['sha'])
elements=[{'path':r['path'],'mode':r['mode'],'type':r['type'],'sha':r['after']} for r in changes]+[{'path':r['path'],'mode':r['mode'],'type':r['type'],'sha':r['gitBlob']} for r in docs]
assert len(elements)==12 and len({r['path'] for r in elements})==12
trie={}
for r in elements:
 node=trie;ps=r['path'].split('/')
 for part in ps[:-1]:node=node.setdefault(part,{})
 node[ps[-1]]=r
derived={}
def rebuild(h,node):
 es={} if h is None else {r['path']:dict(r) for r in trees[h]['tree']}
 for name,ch in node.items():
  if 'sha' in ch:es[name]={'path':name,'sha':ch['sha'],'mode':ch['mode'],'type':ch['type']}
  else:
   old=es.get(name);assert old is None or old['type']=='tree'
   es[name]={'path':name,'mode':'040000','type':'tree','sha':rebuild(old['sha'] if old else None,ch)}
 t={'tree':list(es.values()),'truncated':False};h=git('tree',treebody(t));t['sha']=h;trees[h]=t;derived[h]=t;return h
expected=rebuild(root,trie);changed=walkdiff(root,expected)
assert {r['path'] for r in changed}=={r['path'] for r in elements}
for r in changed:assert r['after'] and r['after']['sha']==next(x['sha'] for x in elements if x['path']==r['path'])
for r in preserved95:assert at(expected,r['path'])['sha']==r['gitBlob']
assert at(expected,stateMeta['path'])['sha']==stateMeta['gitBlob']
media=next(r for r in preserved96 if r['path']==di)
unionMeta={'path':di,'baseBlob':git('blob',base),'originalPendingBlob':git('blob',pending),'currentMediaBlob':git('blob',current),'consumerUnionBlob':git('blob',union),'bytes':len(union),'sha256':hashlib.sha256(union).hexdigest(),'exactOriginalPendingHunk':p[0],'exactPreservedMediaHunk':m[0],'forwardFromCurrentPlusPendingEqualsForwardFromPendingPlusMedia':True,'reversePendingRestoresCurrentMediaByteExact':True,'reverseMediaRestoresOriginalPendingByteExact':True,'reverseBothOrdersRestoreOriginalBaseByteExact':True,'mediaInjectionBodyPreservedByteExact':True,'noOtherByteChanges':True,'existingMediaProvenance':media,'onlyConsumerCompositionBody':True}
proof={'schema':'pending-share-original-consumer-source-proof/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'identity':v['identity'],'branch':v['branch'],'input':{'path':str(ip),'bytes':len(ib),'sha256':hashlib.sha256(ib).hexdigest()},'rootAuthority':v['rootAuthority'],'orderedParents':[v['firstParent']['sha'],c['head']],'baseTree':root,'expectedTree':expected,'completeGitTreesVerified':treecount,'newDerivedTrees':len(derived),'fullOriginalAndCurrentSourceReads':sourceReads,'sourceBodyReadCount':14,'sourceBodyReadBytes':sum(r['bytes'] for r in sourceReads),'sourcePaths':changes,'sourcePathCount':6,'sourceBytes':80433,'exactOriginalWholeBodies':5,'soleConsumerDIUnion':unionMeta,'originalFrozenProduct':c['product'],'originalFinal':c['head'],'allOriginalNonDocsRootsFrozen':True,'completeOriginalInventoryCount':44,'originalSourceCount':6,'originalDocsCount':38,'selectedExactOriginalDocs':docs,'selectedOriginalDocsBytes':43724,'previous96':preserved96,'previous96Bytes':1553887,'exactPreserved95':preserved95,'exactPreserved95Bytes':sum(r['bytes'] for r in preserved95),'protectedQuickCaptureBodies':quick,'protectedOriginalState':stateMeta,'combinedTrackedSourceFixtureCount':101,'combinedTrackedSourceFixtureBytes':sum(r['bytes'] for r in preserved95)+80433,'wholeChangedLeaves':12,'wholeChangedBodyBytes':124157,'allOtherCurrentRootTreesAndBlobsPreserved':True,'protectedDependenciesSDKAndProjectConfigUnchanged':True,'ChatExcludedAndUnchanged':True,'native19':'NOT_RUN','combinedAppSDKRPCDevicesTestFlight':'NOT_RUN','originalOwnerHeld':c['originalOwner'],'originalSourcePeerQualification':'Historical Root/Research CLEAR is recorded in original task. Standalone peer receipt was not located in this consumer intake; no peer acceptance is fabricated or replayed.','originalCheckersReexecuted':False,'MacCommands':0,'NativeCommands':0,'budget':v['budget'],'verificationAddressSpaceCeilingBytes':96*1024*1024,'verificationPeakRSSBytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'verificationSeconds':time.monotonic()-started}
assert proof['combinedTrackedSourceFixtureBytes']==1615084
inventory={'schema':'pending-share-complete-original-inventory/1','originalBase':c['base'],'originalProduct':c['product'],'originalFinal':c['head'],'wholeChangedLeaves':[{**r,'selectedOriginalDoc':r['path'] in {x['path'] for x in docs},'selectedSource':r['path'] in {x['path'] for x in changes}} for r in originalDiff],'selectedDocCount':6,'excludedDocsRemainAddressableInOriginalParent':True}
files={}
for name,obj in [('complete-pending-share-consumer-source-proof-r1.json',proof),('exact-pending-share-consumer-tree-elements-r1.json',elements),('original-pending-share-DI-forward-reverse-union-r1.json',unionMeta),('complete-pending-share-original-inventory-r1.json',inventory),('complete-pending-share-derived-trees-r1.private.json',derived)]:
 raw=(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode();p=D/name;assert not p.exists();p.write_bytes(raw);p.chmod(0o600);files[name]={'path':str(p),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
p=D/'ServicesDI.swift';assert not p.exists();p.write_bytes(union);p.chmod(0o600)
script=pathlib.Path(__file__).read_bytes();sp=D/'verify-own-pending-share-consumer-source-r1.py';assert not sp.exists();sp.write_bytes(script);sp.chmod(0o600);files[sp.name]={'path':str(sp),'bytes':len(script),'sha256':hashlib.sha256(script).hexdigest()}
print(json.dumps({'result':'PASS_ORIGINAL_PENDINGSHARE_SOURCE_INTEGRATION_MECHANICS_ONLY','files':files,'expectedTree':expected,'treeElements':elements,'sourcePaths':changes,'preserved95':preserved95,'protectedQuickCapture':quick,'protectedState':stateMeta,'union':{'path':str(p),'bytes':len(union),'sha256':hashlib.sha256(union).hexdigest(),'gitBlob':git('blob',union),'base64':base64.b64encode(union).decode()},'counts':{'originalAndCurrentSourceBodies':14,'exactOriginalWholeBodies':5,'explicitDIUnion':1,'sourcePaths':6,'sourceBytes':80433,'originalDocs':6,'originalDocBytes':43724,'changedLeaves':12,'changedBodyBytes':124157,'exactPreservedSourceBodies':95,'combinedTrackedSourceBodies':101,'combinedTrackedSourceBytes':1615084,'completeOriginalGitTrees':treecount},'resources':{'peakRSSBytes':proof['verificationPeakRSSBytes'],'addressSpaceCeilingBytes':96*1024*1024,'seconds':proof['verificationSeconds']},'originalCheckersReexecuted':False,'Native':0,'Mac':0}))
