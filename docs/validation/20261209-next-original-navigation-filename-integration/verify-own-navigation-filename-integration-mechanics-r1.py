import pathlib,json,hashlib,base64,datetime,resource,time
resource.setrlimit(resource.RLIMIT_AS,(96*1024*1024,96*1024*1024))
started=time.monotonic()
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/navigation-filename-original-product-integration-r3')
def git(kind,b):return hashlib.sha1(kind.encode()+b' '+str(len(b)).encode()+b'\0'+b).hexdigest()
def read_bound(meta):
 b=pathlib.Path(meta['path']).read_bytes()
 assert len(b)==meta['bytes'] and hashlib.sha256(b).hexdigest()==meta['sha256'],meta['path']
 return json.loads(b)
ip=D/'complete-original-navigation-filename-inputs-r1.private.json';ib=ip.read_bytes()
assert len(ib)==1069298 and hashlib.sha256(ib).hexdigest()=='a566c10cebf4d899a18235a7b26a29f0a2adbed2cd7de5ba505d93e36463fe93'
v=json.loads(ib);read_bound(v['rootAuthority'])
trees={}
def absorb(ts):
 for h,t in ts.items():
  if h in trees:assert trees[h]['tree']==t['tree'],h
  trees[h]=t
old=read_bound(v['baseTreeSources']['originalFiveInput'])
for m in old['originalTreeParts']:absorb(read_bound(m))
absorb(old['newCompleteTrees'])
absorb(read_bound(v['baseTreeSources']['missing79Trees'])['completeTrees'])
absorb(read_bound(v['baseTreeSources']['publishedFiveTrees'])['completeChangedGitTrees'])
for m in v['deltaTreeParts']:absorb(read_bound(m))
def treebody(t):
 es=sorted(t['tree'],key=lambda e:e['path'].encode()+(b'/' if e['type']=='tree' else b''))
 return b''.join((('40000' if e['mode']=='040000' else e['mode'])+' '+e['path']).encode()+b'\0'+bytes.fromhex(e['sha']) for e in es)
for h,t in trees.items():
 assert t['sha']==h and not t.get('truncated') and git('tree',treebody(t))==h,h
checked_trees=len(trees)
def at(root,path):
 sha=root;parts=path.split('/')
 for i,p in enumerate(parts):
  e=next((q for q in trees[sha]['tree'] if q['path']==p),None)
  if e is None:return None
  if i==len(parts)-1:return e
  assert e['type']=='tree',path
  sha=e['sha']
root=v['firstParent']['tree']['sha'];commits=v['commits']
assert v['firstParent']['sha']=='c3dec7012bca70688de05ba6f29a7a1eb6e8ab15'
bodies={};metadata=[]
for row in v['sourceReads']:
 data=row['data'];e=at(commits[row['ref']]['tree']['sha'],row['path'])
 assert data['encoding']=='base64'
 raw=base64.b64decode(''.join(data['content'].split()),validate=True);h=git('blob',raw)
 assert e and h==e['sha']==data['sha']==row['expected']['sha'] and len(raw)==e['size']==row['expected']['size']
 bodies[(row['kind'],row['label'],row['path'])]=raw
 metadata.append({'kind':row['kind'],'label':row['label'],'ref':row['ref'],'path':row['path'],'bytes':len(raw),'gitBlob':h,'sha256':hashlib.sha256(raw).hexdigest()})
assert len(metadata)==18
changes=[]
for row in v['sourceChanges']:
 current=at(root,row['path']);before=row['before'];after=row['after']
 assert (current or {}).get('sha')==(before or {}).get('sha'),row['path']
 assert (at(commits[row['base']]['tree']['sha'],row['path']) or {}).get('sha')==(before or {}).get('sha'),row['path']
 raw=bodies[(row['kind'],'original',row['path'])]
 assert git('blob',raw)==after['sha'] and len(raw)==after['size']
 if before:assert bodies[(row['kind'],'current',row['path'])]==bodies[(row['kind'],'base',row['path'])]
 changes.append({'kind':row['kind'],'path':row['path'],'before':None if before is None else before['sha'],'after':after['sha'],'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'mode':after['mode'],'type':after['type'],'originalHead':row['ref'],'originalBase':row['base']})
assert len(changes)==13 and sum(r['bytes'] for r in changes)==248483 and len({r['path'] for r in changes})==13
assert sum(r['before'] is not None for r in changes)==2
canonical=v['fixturePathResolution']['canonical'];legacy=v['fixturePathResolution']['legacyExcluded']
assert at(root,legacy) is None and at(root,canonical) is None
config={};configuration=[]
for row in v['configurationReferences']:
 raw=base64.b64decode(''.join(row['data']['content'].split()),validate=True);e=at(root,row['path'])
 assert e and git('blob',raw)==e['sha']==row['data']['sha'] and len(raw)==e['size']
 config[row['path']]=raw
 configuration.append({'path':row['path'],'bytes':len(raw),'gitBlob':e['sha'],'sha256':hashlib.sha256(raw).hexdigest(),'readOnly':True})
runtime=[]
for m in v['originalRuntimeSourceMapEvidence']:
 original=read_bound(m);assert len(original)==m['rows']
 selected=[]
 for path,witness in m['selected'].items():
  assert original[path]==witness,path
  raw=config.get(path)
  if raw is None:raw=bodies[(m['kind'],'originalIntermediate' if path.endswith('/PinkhaAuthoringSidebar.swift') else 'original',path)]
  assert hashlib.sha256(raw).hexdigest()==witness['sha256'] and len(raw)==witness.get('bytes',witness.get('size')),path
  target=next((r for r in changes if r['path']==path),None)
  finalsha=target['after'] if target else at(root,path)['sha']
  selected.append({'path':path,'originalBytes':len(raw),'originalSHA256':hashlib.sha256(raw).hexdigest(),'originalGitBlob':git('blob',raw),'targetGitBlob':finalsha,'sameExactFinalBody':finalsha==git('blob',raw)})
 runtime.append({'kind':m['kind'],'originalInputMap':{k:m[k] for k in ('path','bytes','sha256','rows')},'bindings':selected,'originalRunnerReexecuted':False})
assert [r['path'] for group in runtime for r in group['bindings'] if not r['sameExactFinalBody']]==['Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift']
docinput=read_bound(v['selectedDocBodyIntake']);docmeta=[]
for row in docinput['rows']:
 raw=base64.b64decode(''.join(row['data']['content'].split()),validate=True);h=git('blob',raw)
 e=at(commits[row['ref']]['tree']['sha'],row['path'])
 assert e and h==e['sha']==row['sha']==row['data']['sha'] and len(raw)==e['size']==row['size']
 selected=next(r for r in v['selectedDocs'] if r['path']==row['path'] and r['ref']==row['ref'])
 assert selected['gitBlob']==h and selected['bytes']==len(raw) and selected['sha256']==hashlib.sha256(raw).hexdigest()
 assert at(root,row['path']) is None
 docmeta.append({'kind':row['kind'],'path':row['path'],'bytes':len(raw),'gitBlob':h,'sha256':hashlib.sha256(raw).hexdigest(),'originalHead':row['ref'],'mode':e['mode'],'type':e['type']})
assert len(docmeta)==39 and sum(r['bytes'] for r in docmeta)==308306
e=v['extraOriginalQualification'];raw=pathlib.Path(e['source']).read_bytes();copy=(D/e['name']).read_bytes()
assert raw==copy and len(raw)==e['bytes']==29700 and hashlib.sha256(raw).hexdigest()==e['sha256']
assert at(root,e['path']) is None
extra=[{**e,'gitBlob':git('blob',raw),'mode':'100644','type':'blob','exactOriginalBody':True}]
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
originaldiffs=[];inventories=[]
expected_counts={'heading':(21,5),'occurrences':(43,9),'filename':(367,4)}
sidebar='Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift'
for c in v['components']:
 ds=walkdiff(commits[c['base']]['tree']['sha'],commits[c['head']]['tree']['sha'])
 src=[r for r in ds if not r['path'].startswith('docs/')]
 assert (len(ds),len(src))==expected_counts[c['kind']],(c['kind'],len(ds),len(src))
 own={r['path'] for r in changes if r['kind']==c['kind']}
 if c['kind']=='heading':expected_paths=own|{sidebar}
 elif c['kind']=='occurrences':expected_paths=own|{r['path'] for r in changes if r['kind']=='heading' and r['path']!=canonical}|{legacy}
 else:expected_paths=own
 assert {r['path'] for r in src}==expected_paths
 for r in src:
  if r['path']==legacy:assert r['after']['sha']==v['fixturePathResolution']['blob']
  elif c['kind']=='heading' and r['path']==sidebar:assert r['after']['sha']==git('blob',bodies[('heading','originalIntermediate',sidebar)])
  else:assert r['after']['sha']==next(x['after'] for x in changes if x['path']==r['path'])
 selection={r['path'] for r in docmeta if r['originalHead']==c['head']}
 originaldiffs.append({'kind':c['kind'],'head':c['head'],'base':c['base'],'completeLeaves':len(ds),'sourceLeaves':len(src),'docsLeaves':len(ds)-len(src),'selectedDocLeaves':len(selection),'docsBytes':sum(r['after']['size'] for r in ds if r['path'].startswith('docs/') and r['after'])})
 inventories.append({'kind':c['kind'],'head':c['head'],'base':c['base'],'completeOriginalChangedLeaves':[{**r,'selectedExactOriginalDoc':r['path'] in selection,'selectedCurrentSource':r['path'] in {x['path'] for x in changes if x['originalHead']==c['head']}} for r in ds]})
prior=read_bound(v['previous93Proof'])
preserved=prior['previous79']+[{**r,'gitBlob':r['after']} for r in prior['sourcePaths']]
assert len(preserved)==93 and len({r['path'] for r in preserved})==93 and sum(r['bytes'] for r in preserved)==1479326
assert not {r['path'] for r in preserved}&{r['path'] for r in changes}
for r in preserved:
 e=at(root,r['path']);assert e and e['sha']==r['gitBlob'] and e['size']==r['bytes'],r['path']
elements=[{'path':r['path'],'mode':r['mode'],'type':r['type'],'sha':r['after']} for r in changes]+[{'path':r['path'],'mode':r['mode'],'type':r['type'],'sha':r['gitBlob']} for r in docmeta+extra]
assert len(elements)==53 and len({r['path'] for r in elements})==53
trie={}
for r in elements:
 node=trie;ps=r['path'].split('/')
 for p in ps[:-1]:node=node.setdefault(p,{})
 node[ps[-1]]=r
derived={}
def rebuild(sha,node):
 entries={} if sha is None else {e['path']:dict(e) for e in trees[sha]['tree']}
 for name,child in node.items():
  if 'sha' in child:entries[name]={'path':name,'mode':child['mode'],'type':child['type'],'sha':child['sha']}
  else:
   e=entries.get(name);assert e is None or e['type']=='tree'
   sub=rebuild(e['sha'] if e else None,child)
   entries[name]={'path':name,'mode':'040000','type':'tree','sha':sub}
 t={'tree':list(entries.values()),'truncated':False};h=git('tree',treebody(t));t['sha']=h;trees[h]=t;derived[h]=t;return h
expected=rebuild(root,trie);actual=walkdiff(root,expected)
assert {r['path'] for r in actual}=={r['path'] for r in elements}
for r in actual:assert r['after'] and r['after']['sha']==next(e['sha'] for e in elements if e['path']==r['path'])
for r in preserved:assert at(expected,r['path'])['sha']==r['gitBlob']
for r in configuration:assert at(expected,r['path'])['sha']==r['gitBlob']
assert at(expected,legacy) is None and at(expected,canonical)['sha']==v['fixturePathResolution']['blob']
proof={'schema':'original-navigation-filename-source-integration-proof/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'identity':v['identity'],'branch':v['branch'],'input':{'path':str(ip),'bytes':len(ib),'sha256':hashlib.sha256(ib).hexdigest()},'rootAuthority':v['rootAuthority'],'orderedParents':[v['firstParent']['sha']]+[c['head'] for c in v['components']],'baseTree':root,'expectedTree':expected,'completeOriginalGitTreesVerified':checked_trees,'newDerivedTrees':len(derived),'sourceBodyReads':metadata,'sourceBodyReadCount':len(metadata),'sourceBodyReadBytes':sum(r['bytes'] for r in metadata),'sourcePaths':changes,'sourcePathCount':13,'sourceBytes':248483,'productionSourcePaths':7,'fixturePaths':6,'originalDiffs':originaldiffs,'exactOriginalDocs':docmeta,'exactAdditionalOriginalQualification':extra,'sourceReviewReusedWithoutReplay':True,'originalRuntimeSourceAndConfigBindings':runtime,'configurationReferenceBodies':configuration,'allOtherOriginalTreesAndBlobsPreserved':True,'previous93':preserved,'previous93Bytes':1479326,'combinedTrackedSourceFixtureCount':106,'combinedTrackedSourceFixtureBytes':1727809,'wholeChangedLeaves':53,'wholeChangedBodyBytes':586489,'deletions':0,'threeWayConflicts':0,'synthesizedProductBodies':0,'protectedDependenciesAndSDKUnchanged':True,'canonicalHeadingFixture':v['fixturePathResolution'],'legacyHeadingFixtureAbsent':True,'combinedAppTypecheckRuntimeDevicesTestFlight':'NOT_RUN','NativeBudget':0,'MacCommands':0,'originalCheckersReexecuted':False,'qualification':[{'kind':c['kind'],'task':c['task'],'continuationTask':c['continuationTask'],'originalHead':c['head'],'originalProduct':c['product'],'result':c['qualification']} for c in v['components']],'budget':v['budget'],'verificationAddressSpaceCeilingBytes':96*1024*1024,'verificationPeakRSSBytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'verificationSeconds':time.monotonic()-started}
out={}
for name,obj in [('complete-original-navigation-filename-source-proof-r1.json',proof),('exact-original-navigation-filename-tree-elements-r1.json',elements),('complete-original-navigation-filename-inventories-r1.json',inventories),('complete-original-navigation-filename-derived-trees-r1.private.json',derived)]:
 raw=(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode();p=D/name;assert not p.exists();p.write_bytes(raw);p.chmod(0o600);out[name]={'path':str(p),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
script=pathlib.Path(__file__).read_bytes();sp=D/'verify-own-navigation-filename-integration-mechanics-r1.py';assert not sp.exists();sp.write_bytes(script);sp.chmod(0o600)
out[sp.name]={'path':str(sp),'bytes':len(script),'sha256':hashlib.sha256(script).hexdigest()}
print(json.dumps({'result':'PASS_EXACT_ORIGINAL_SOURCE_INTEGRATION_MECHANICS_ONLY','files':out,'expectedTree':expected,'treeElements':elements,'sourcePaths':changes,'counts':{'completeOriginalGitTrees':checked_trees,'fullSourceBodies':18,'configurationReferences':2,'sourcePaths':13,'sourceBytes':248483,'originalDocs':39,'extraOriginalQualification':1,'changedLeaves':53,'fullChangedBodyBytes':586489,'preservedSourceFiles':93,'combinedTrackedSourceFiles':106},'resources':{'addressSpaceCeilingBytes':96*1024*1024,'peakRSSBytes':proof['verificationPeakRSSBytes'],'seconds':proof['verificationSeconds']},'native':0,'originalCheckersReexecuted':False},ensure_ascii=False))
