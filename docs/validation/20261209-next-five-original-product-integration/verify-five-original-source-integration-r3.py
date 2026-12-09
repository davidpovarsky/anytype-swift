import pathlib,json,hashlib,base64,datetime,resource,time
resource.setrlimit(resource.RLIMIT_AS,(96*1024*1024,96*1024*1024))
started=time.monotonic()
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/five-original-product-integration-r3')
def git(kind,b):return hashlib.sha1(kind.encode()+b' '+str(len(b)).encode()+b'\0'+b).hexdigest()
def read_bound(meta):
 b=pathlib.Path(meta['path']).read_bytes()
 assert len(b)==meta['bytes'] and hashlib.sha256(b).hexdigest()==meta['sha256'],meta['path']
 return json.loads(b)
ib=(D/'complete-five-original-integration-inputs-r2.private.json').read_bytes()
assert hashlib.sha256(ib).hexdigest()=='5106f35a6d9280093af45b31083ef773497f01f13bad7b45c7f7f1dd39e5b1fd'
v=json.loads(ib);read_bound(v['rootAuthority'])
trees={};parts=[]
for m in v['originalTreeParts']:
 t=read_bound(m);trees.update(t);parts.append(m)
trees.update(v['newCompleteTrees'])
missing_tree_intake=read_bound(json.loads("{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/five-original-product-integration-r3/complete-preserved79-missing-git-tree-intake-r3.private.json\",\"bytes\":137831,\"sha256\":\"6475264ea522ea99d74b6e69ee9f3955cbd929ee42220283cdd8ea60de43eb04\",\"trees\":37,\"paths\":79}"))
trees.update(missing_tree_intake['completeTrees'])
prior=read_bound(v['preserved79Inputs']);priorproof=read_bound(v['preserved79Proof'])
for m in prior['completeTreeParts']:
 mm={**m,'path':str(pathlib.Path(v['preserved79Inputs']['path']).parent/m['name'])}
 t=read_bound(mm)
 for h,x in t.items():
  if h in trees:assert trees[h]['tree']==x['tree']
  trees[h]=x
 parts.append(mm)
def treebody(t):
 es=sorted(t['tree'],key=lambda e:e['path'].encode()+(b'/' if e['type']=='tree' else b''))
 return b''.join((('40000' if e['mode']=='040000' else e['mode'])+' '+e['path']).encode()+b'\0'+bytes.fromhex(e['sha']) for e in es)
for sha,t in trees.items():
 assert t['sha']==sha and not t.get('truncated'),sha
 assert git('tree',treebody(t))==sha,sha
checked_tree_count=len(trees)
def at(root,path):
 sha=root
 for i,p in enumerate(path.split('/')):
  t=trees[sha];e=next((q for q in t['tree'] if q['path']==p),None)
  if e is None:return None
  if i==len(path.split('/'))-1:return e
  assert e['type']=='tree',path
  sha=e['sha']
def roots_equal(a,b,skip=()):
 aa={e['path']:(e['sha'],e['mode'],e['type']) for e in trees[a]['tree'] if e['path'] not in skip}
 bb={e['path']:(e['sha'],e['mode'],e['type']) for e in trees[b]['tree'] if e['path'] not in skip}
 assert aa==bb
root=v['firstParent']['tree']['sha'];old=v['originalCommits']['6a3ea6daa9218b97e4d98bc2531f063203ab341f']['tree']['sha']
roots_equal(root,old,('docs',))
bodies={};metadata=[]
for row in v['sourceReads']:
 data=row['data'];c=v['originalCommits'][row['ref']];e=at(c['tree']['sha'],row['path'])
 if data.get('encoding')!='base64':
  assert e is None and row['label'] in ('base','current'),row['path']
  continue
 raw=base64.b64decode(''.join(data['content'].split()),validate=True)
 h=git('blob',raw);assert e and h==e['sha']==data['sha'] and len(raw)==e['size']
 bodies[(row['kind'],row['label'],row['path'])]=raw
 metadata.append({'kind':row['kind'],'label':row['label'],'ref':row['ref'],'path':row['path'],'bytes':len(raw),'gitBlob':h,'sha256':hashlib.sha256(raw).hexdigest()})
assert len(metadata)==32,len(metadata)
changes=[]
for row in v['sourceChanges']:
 current=at(root,row['path']);before=row['before'];after=row['after']
 assert (current or {}).get('sha')==(before or {}).get('sha'),row['path']
 raw=bodies[(row['kind'],'original',row['path'])]
 assert git('blob',raw)==after['sha'] and len(raw)==after['size']
 if before:
  assert bodies[(row['kind'],'current',row['path'])]==bodies[(row['kind'],'base',row['path'])]
  assert git('blob',bodies[(row['kind'],'current',row['path'])])==current['sha']
 changes.append({'kind':row['kind'],'path':row['path'],'before':None if before is None else before['sha'],'after':after['sha'],'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'mode':after['mode'],'type':after['type'],'originalHead':row['head'],'originalBase':row['originalBase']})
assert len(changes)==14 and len({r['path'] for r in changes})==14
docs=read_bound(v['completeSelectedDocIntake'])
docmeta=[]
for row in docs['rows']:
 raw=base64.b64decode(''.join(row['data']['content'].split()),validate=True);h=git('blob',raw)
 e=at(v['originalCommits'][row['ref']]['tree']['sha'],row['path'])
 assert e and h==e['sha']==row['expected']['sha']==row['data']['sha'] and len(raw)==row['expected']['size']
 assert at(root,row['path']) is None
 docmeta.append({'kind':row['kind'],'path':row['path'],'bytes':len(raw),'gitBlob':h,'sha256':hashlib.sha256(raw).hexdigest(),'originalHead':row['ref'],'mode':e['mode'],'type':e['type']})
assert len(docmeta)==48 and sum(r['bytes'] for r in docmeta)==373432
extra=[]
for e in v['extraOriginalPeers']:
 raw=pathlib.Path(e['source']).read_bytes();copy=(D/e['name']).read_bytes()
 assert raw==copy and len(raw)==e['bytes'] and hashlib.sha256(raw).hexdigest()==e['sha256']
 assert at(root,e['path']) is None
 extra.append({**e,'gitBlob':git('blob',raw),'mode':'100644','type':'blob','exactOriginalBody':True})
assert len(extra)==4 and sum(r['bytes'] for r in extra)==27917
def walkdiff(a,b,prefix=''):
 if a==b:return []
 aa={} if a is None else {x['path']:x for x in trees[a]['tree']}
 bb={} if b is None else {x['path']:x for x in trees[b]['tree']}
 out=[]
 for name in sorted(set(aa)|set(bb)):
  x=aa.get(name);y=bb.get(name);path=prefix+name
  if x==y or (x and y and x['sha']==y['sha'] and x['mode']==y['mode'] and x['type']==y['type']):continue
  if (x is None or x['type']=='tree') and (y is None or y['type']=='tree'):
   out.extend(walkdiff(x['sha'] if x else None,y['sha'] if y else None,path+'/'))
  else:out.append({'path':path,'before':x,'after':y})
 return out
originaldiffs=[]
for c in v['components']:
 rows=[r for r in v['sourceChanges'] if r['kind']==c['kind']]
 base=rows[0]['originalBase'];ds=walkdiff(v['originalCommits'][base]['tree']['sha'],v['originalCommits'][c['head']]['tree']['sha'])
 src=[r for r in ds if not r['path'].startswith('docs/')]
 assert {r['path'] for r in src}=={r['path'] for r in rows}
 originaldiffs.append({'kind':c['kind'],'head':c['head'],'base':base,'completeLeaves':len(ds),'sourceLeaves':len(src),'docsLeaves':len(ds)-len(src),'docsBytes':sum(r['after']['size'] for r in ds if r['path'].startswith('docs/') and r['after'])})
preserved=prior['preserved63']+priorproof['newOriginalProductFixtureBodies']
assert len(preserved)==79 and len({r['path'] for r in preserved})==79
assert sum(r['bytes'] for r in preserved)==1252777
assert not {r['path'] for r in preserved}&{r['path'] for r in changes}
for r in preserved:
 e=at(root,r['path']);assert e and e['sha']==r['gitBlob'] and e['size']==r['bytes'],r['path']
elements=[{'path':r['path'],'mode':r['mode'],'type':r['type'],'sha':r['after']} for r in changes]+[{'path':r['path'],'mode':r['mode'],'type':r['type'],'sha':r['gitBlob']} for r in docmeta+extra]
assert len(elements)==66 and len({r['path'] for r in elements})==66
trie={}
for r in elements:
 node=trie;ps=r['path'].split('/')
 for p in ps[:-1]:node=node.setdefault(p,{})
 node[ps[-1]]=r
derived={}
def rebuild(sha,node):
 oldentries={} if sha is None else {e['path']:dict(e) for e in trees[sha]['tree']}
 for name,child in node.items():
  if 'sha' in child:
   oldentries[name]={'path':name,'mode':child['mode'],'type':child['type'],'sha':child['sha']}
  else:
   e=oldentries.get(name);assert e is None or e['type']=='tree'
   sub=rebuild(e['sha'] if e else None,child)
   oldentries[name]={'path':name,'mode':'040000','type':'tree','sha':sub}
 arr=list(oldentries.values());t={'tree':arr,'truncated':False}
 h=git('tree',treebody(t));t['sha']=h;trees[h]=t;derived[h]=t;return h
expected=rebuild(root,trie)
actual=walkdiff(root,expected)
assert {r['path'] for r in actual}=={r['path'] for r in elements}
for r in actual:assert r['after'] and r['after']['sha']==next(e['sha'] for e in elements if e['path']==r['path'])
for r in preserved:assert at(expected,r['path'])['sha']==r['gitBlob']
proof={'schema':'five-original-product-integration-source-proof/2','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'identity':v['identity'],'branch':v['branch'],'input':{'path':str(D/'complete-five-original-integration-inputs-r2.private.json'),'bytes':len(ib),'sha256':hashlib.sha256(ib).hexdigest()},'rootAuthority':v['rootAuthority'],'orderedParents':[v['firstParent']['sha']]+[c['head'] for c in v['components']],'baseTree':root,'expectedTree':expected,'completeOriginalGitTreesVerified':checked_tree_count,'newDerivedTrees':len(derived),'sourceBodyReads':metadata,'sourceBodyReadCount':len(metadata),'sourceBodyReadBytes':sum(r['bytes'] for r in metadata),'sourcePaths':changes,'sourcePathCount':14,'sourceBytes':sum(r['bytes'] for r in changes),'originalDiffs':originaldiffs,'exactOriginalDocs':docmeta,'exactAdditionalOriginalPeerReceipts':extra,'sourceReviewReusedWithoutReplay':True,'allOtherOriginalTreesAndBlobsPreserved':True,'previous79':preserved,'previous79Bytes':1252777,'combinedSourceFixtureCount':93,'combinedSourceFixtureBytes':1252777+sum(r['bytes'] for r in changes),'wholeChangedLeaves':66,'deletions':0,'threeWayConflicts':0,'protectedDependenciesAndSDKUnchanged':True,'combinedAppTypecheckRuntimeDevicesTestFlight':'NOT_RUN','NativeBudget':0,'MacCommands':0,'originalCheckersReexecuted':False,'qualification':[{'kind':c['kind'],'task':c['task'],'originalHead':c['head'],'originalProduct':c['product'],'result':c['nativeStatus']} for c in v['components']],'budget':v['budget'],'missingTreeIntake':json.loads("{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/five-original-product-integration-r3/complete-preserved79-missing-git-tree-intake-r3.private.json\",\"bytes\":137831,\"sha256\":\"6475264ea522ea99d74b6e69ee9f3955cbd929ee42220283cdd8ea60de43eb04\",\"trees\":37,\"paths\":79}"),'preservedReadOnlyDiagnosticSHA256':'8d2a5722deddb7619b0a4dee824552d7f3ef460af970af3c7f3b3280e1098b4f','verificationAddressSpaceCeilingBytes':96*1024*1024,'verificationPeakRSSBytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'verificationSeconds':time.monotonic()-started}
out={}
for name,obj in [('complete-five-original-source-integration-proof-r2.json',proof),('exact-five-original-integration-tree-elements-r2.json',elements),('complete-five-original-derived-merkle-trees-r2.private.json',derived)]:
 raw=(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode();p=D/name;assert not p.exists();p.write_bytes(raw);p.chmod(0o600);out[name]={'path':str(p),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
print(json.dumps({'result':'PASS_SOURCE_INTEGRATION_MECHANICS_ONLY','files':out,'expectedTree':expected,'treeElements':elements,'sourcePaths':changes,'counts':{'completeOriginalGitTrees':checked_tree_count,'fullSourceBodies':len(metadata),'sourcePaths':14,'sourceBytes':proof['sourceBytes'],'originalDocs':48,'extraOriginalPeers':4,'changedLeaves':66,'preservedSourceFiles':79,'combinedSourceFiles':93},'resources':{'addressSpaceCeilingBytes':96*1024*1024,'peakRSSBytes':proof['verificationPeakRSSBytes'],'seconds':proof['verificationSeconds']},'native':0,'originalCheckersReexecuted':False},ensure_ascii=False))
