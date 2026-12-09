#!/usr/bin/env python3
"""Verify six immutable original UI handoffs in one isolated source integration."""
import base64,hashlib,json,pathlib,resource,time
D=pathlib.Path(__file__).resolve().parent
def sh(b):return hashlib.sha256(b).hexdigest()
def git(k,b):return hashlib.sha1(k.encode()+b' '+str(len(b)).encode()+b'\0'+b).hexdigest()
def tb(es):
 return b''.join(('40000' if e['type']=='tree' else e['mode']).encode()+b' '+e['path'].encode()+b'\0'+bytes.fromhex(e['sha']) for e in sorted(es,key=lambda x:x['path'].encode()+(b'/' if x['type']=='tree' else b'')))
def emit(name,value):
 p=D/name;assert not p.exists();b=(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode();p.write_bytes(b)
 return {'path':str(p),'bytes':len(b),'sha256':sh(b),'gitBlob':git('blob',b)}
def main():
 started=time.monotonic()
 resource.setrlimit(resource.RLIMIT_AS,(80*1024*1024,80*1024*1024))
 ip=D/'complete-original-ui-integration-inputs-r1.private.json';raw=ip.read_bytes();d=json.loads(raw)
 cache={}
 for part in d['completeTreeParts']:
  b=(D/part['name']).read_bytes();assert len(b)==part['bytes'] and sh(b)==part['sha256'];obj=json.loads(b);assert len(obj)==part['trees'];assert not set(obj)&set(cache);cache.update(obj)
 tree_count=len(cache)
 assert tree_count==167
 for k,v in cache.items():assert k==v['sha'] and not v.get('truncated') and git('tree',tb(v['tree']))==k,k
 def leaf(root,path):
  cur=root;parts=path.split('/')
  for i,name in enumerate(parts):
   e=next((x for x in cache[cur]['tree'] if x['path']==name),None)
   if e is None:return None
   if i==len(parts)-1:return e
   assert e['type']=='tree';cur=e['sha']
 def diff(a,b,prefix=''):
  if a==b:return []
  ma={x['path']:x for x in cache[a]['tree']} if a else {}
  mb={x['path']:x for x in cache[b]['tree']} if b else {}
  out=[]
  for name in sorted(set(ma)|set(mb)):
   x,y=ma.get(name),mb.get(name);path=prefix+name
   if x and y and x['sha']==y['sha'] and x['mode']==y['mode']:continue
   if (not x or x['type']=='tree') and (not y or y['type']=='tree'):out.extend(diff(x['sha'] if x else None,y['sha'] if y else None,path+'/'))
   else:out.append({'path':path,'before':x,'after':y})
  return out
 compact=lambda rows:sorted([(x['path'],(x['before'] or {}).get('sha'),(x['after'] or {}).get('sha'),(x['after'] or {}).get('mode')) for x in rows])
 shared=d['shared']['tree']['sha'];root=d['firstParent']['tree']['sha']
 refs={d['shared']['sha']:shared,d['firstParent']['sha']:root}
 components=d['components'];assert len(components)==6 and sum(x['methods'] for x in components)==70
 allrows=[]
 for c in components:
  commit=d['originalCommits'][c['key']];assert commit['sha']==c['head'];refs[c['head']]=commit['tree']['sha']
  rows=diff(shared,commit['tree']['sha'])
  assert compact(rows)==compact(d['diffs'][c['key']]),c['key']
  for row in rows:allrows.append({'component':c['key'],**row})
 assert len(allrows)==71 and len({x['path'] for x in allrows})==71
 fixed=[]
 for f in d['fullFixedBodies']:
  r=f['response'];assert r['encoding']=='base64';b=base64.b64decode(r['content']);e=leaf(refs[f['ref']],f['path'])
  assert e['sha']==r['sha']==git('blob',b) and e['size']==len(b),f['path']
  fixed.append({'component':f['key'],'kind':f['kind'],'path':f['path'],'ref':f['ref'],'bytes':len(b),'sha256':sh(b),'gitBlob':r['sha']})
 assert len(fixed)==32
 newsource=[x for x in fixed if x['kind']=='source'];peers=[x for x in fixed if x['kind']=='peer'];preimages=[x for x in fixed if x['kind']=='preimage']
 assert len(newsource)==16 and len(peers)==6 and len(preimages)==10
 for c in components:
  for expected in c['sourcePaths']:
   row=next(x for x in newsource if x['path']==expected['path'])
   assert row['bytes']==expected['sourceBytes'] and row['sha256']==expected['sourceSHA256'] and row['gitBlob']==expected['sourceSHA']
  expected=c['recordedIndependentSourceReview'];row=next(x for x in peers if x['component']==c['key'])
  assert row['bytes']==expected['bytes'] and row['sha256']==expected['sha256'] and row['gitBlob']==expected['gitBlob']
 original=d['preserved63'];assert len(original)==63 and sum(x['bytes'] for x in original)==1085896
 original_paths={x['path'] for x in original};elements=[]
 for r in allrows:
  a=r['after'];assert a and a['mode']=='100644' and a['type']=='blob' and '.private.' not in r['path']
  before=leaf(root,r['path']);assert (before or {}).get('sha')==(r['before'] or {}).get('sha')
  assert r['path'] not in original_paths
  elements.append({'path':r['path'],'mode':'100644','type':'blob','sha':a['sha']})
 assert sum(not x['path'].startswith('docs/') for x in elements)==16
 assert {x['path'] for x in elements if not x['path'].startswith('docs/')}=={x['path'] for x in newsource}
 trie={}
 for e in elements:
  cur=trie;parts=e['path'].split('/')
  for p in parts[:-1]:cur=cur.setdefault(p,{})
  assert parts[-1] not in cur;cur[parts[-1]]={'_entry':e}
 def apply(old,changes):
  entries={x['path']:{k:x[k] for k in ('path','mode','type','sha')} for x in cache[old]['tree']} if old else {}
  for name,change in changes.items():
   if '_entry' in change:
    e=change['_entry'];entries[name]={'path':name,'mode':e['mode'],'type':e['type'],'sha':e['sha']}
   else:
    before=entries.get(name);assert not before or before['type']=='tree'
    child=apply(before['sha'] if before else None,change)
    entries[name]={'path':name,'mode':'040000','type':'tree','sha':child}
  arr=list(entries.values());key=git('tree',tb(arr));cache[key]={'sha':key,'tree':arr,'truncated':False};return key
 final=apply(root,trie)
 actual=diff(root,final)
 assert compact(actual)==compact(allrows)
 for f in original:assert leaf(root,f['path'])['sha']==f['gitBlob']==leaf(final,f['path'])['sha']
 for e in elements:assert leaf(final,e['path'])['sha']==e['sha']
 propertypaths=['Anytype/Sources/ServiceLayer/PropertyStorage/PropertyDetailsStorage.swift','AnytypeTests/Services/PropertyDetailsStorageSnapshotTests.swift']
 for p in propertypaths:assert p in original_paths and p not in {x['path'] for x in elements}
 parents=[d['firstParent']['sha']]+[c['head'] for c in components]
 assert len(parents)==7 and len(set(parents))==7
 proof={'schema':'six-original-ui-source-integration-proof/1','disposition':'SOURCE_INTEGRATION_PREPARED_ORIGINAL_APP70_NOT_RUN','branch':d['branch'],'orderedParents':parents,'expectedTree':final,'completeOriginalGitTreesVerified':tree_count,'originalBranchDiffs':{c['key']:len(d['diffs'][c['key']]) for c in components},'completeSourceBranchLeaves':71,'productFiles':10,'genuineFixtureFiles':6,'originalEvidenceLeaves':55,'fullOriginalSourcePeerPreimageBodies':fixed,'fullFixedBodies':32,'fullFixedBytes':sum(x['bytes'] for x in fixed),'newOriginalProductFixtureBodies':newsource,'newOriginalProductFixtureBytes':sum(x['bytes'] for x in newsource),'sourceReviewReused':[{'component':c['key'],**c['recordedIndependentSourceReview']} for c in components],'originalRootTypesBodiesPreserved':63,'originalRootTypesBytesPreserved':1085896,'allOtherOriginalTreesAndBlobsPreserved':True,'preservationMethod':'REUSE prior completeRoot61 receipt36d479 plus own Types full19 receipt67f549; fresh63 Merkle paths checked in exact reconstructed final root. No duplicate semantic or runtime checks.','propertyPairAlreadyPresentAndPreserved':propertypaths,'combinedDeliveredProductFixtureFiles':79,'threeWayConflicts':0,'deletions':0,'originalProducersAndRootBranchUnchanged':True,'originalProducerAndPeerCheckersRerun':False,'originalAppMethods':70,'SwiftAppNativeDevice':'NOT_RUN','MacCommands':0,'NativeBudget':0,'identity':d['identity'],'input':{'path':str(ip),'bytes':len(raw),'sha256':sh(raw)},'treeParts':d['completeTreeParts'],'originalInventorySHA256':d['inventorySHA256'],'freshUpstream':d['freshUpstream']['object']['sha'],'budget':d['budget']}
 pr=emit('complete-six-original-ui-source-integration-proof-r1.json',proof)
 el=emit('exact-six-original-ui-tree-elements-r1.json',{'expectedTree':final,'elements':elements})
 derived=emit('complete-six-ui-derived-merkle-trees-r1.private.json',cache)
 ex=emit('actual-six-ui-integration-source-verification-r1.json',{'exit':0,'seconds':round(time.monotonic()-started,6),'peakChildRSSBytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'childAddressSpaceCeilingBytes':80*1024*1024,'runtime':'GCP Python source integration only; no Swift/product runtime','proof':pr,'elements':el,'derivedTrees':derived})
 print(json.dumps({'proof':pr,'treeElements':el,'execution':ex,'expectedTree':final,'sourceFilesPreserved':63,'newSourceFiles':16,'publicLeaves':71,'sourceBytes':sum(x['bytes'] for x in newsource)}))
if __name__=='__main__':main()
