#!/usr/bin/env python3
"""Verify exact original Types integration without executing Swift or prior tests."""
import base64, hashlib, json, pathlib, sys, time
D=pathlib.Path(__file__).resolve().parent
INPUT=D/'complete-original-integration-inputs-r1.private.json'
def sha256(b): return hashlib.sha256(b).hexdigest()
def gitobj(kind,b): return hashlib.sha1(kind.encode()+b' '+str(len(b)).encode()+b'\0'+b).hexdigest()
def emit(path,d):
 b=(json.dumps(d,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
 p=D/path
 assert not p.exists(),str(p)
 p.write_bytes(b)
 return {'path':str(p),'bytes':len(b),'sha256':sha256(b),'gitBlob':gitobj('blob',b)}
def tree_bytes(entries):
 pieces=[]
 for e in sorted(entries,key=lambda x:x['path'].encode()+ (b'/' if x['type']=='tree' else b'')):
  mode='40000' if e['type']=='tree' else e['mode']
  pieces.append(mode.encode()+b' '+e['path'].encode()+b'\0'+bytes.fromhex(e['sha']))
 return b''.join(pieces)
def main():
 started=time.monotonic()
 raw=INPUT.read_bytes();d=json.loads(raw);cache=d['completeTrees'];original_tree_count=len(cache)
 for key,t in cache.items():
  assert t['sha']==key and not t.get('truncated')
  assert gitobj('tree',tree_bytes(t['tree']))==key,('incomplete-tree',key)
 def leaf(root,path):
  cur=root;parts=path.split('/')
  for i,name in enumerate(parts):
   t=cache[cur];e=next((x for x in t['tree'] if x['path']==name),None)
   if e is None:return None
   if i==len(parts)-1:return e
   assert e['type']=='tree',path
   cur=e['sha']
 def compare(a,b,prefix=''):
  if a==b:return []
  aa={x['path']:x for x in cache[a]['tree']} if a else {}
  bb={x['path']:x for x in cache[b]['tree']} if b else {}
  result=[]
  for name in sorted(set(aa)|set(bb)):
   x,y=aa.get(name),bb.get(name);p=prefix+name
   if x and y and x['sha']==y['sha'] and x['mode']==y['mode']:continue
   if (not x or x['type']=='tree') and (not y or y['type']=='tree'):
    result.extend(compare(x['sha'] if x else None,y['sha'] if y else None,p+'/'))
   else:result.append({'path':p,'before':x,'after':y})
  return result
 roots={k:d[v]['tree']['sha'] for k,v in [('shared','sourceBase'),('root','firstParent'),('types','secondParent')]}
 diffs=compare(roots['shared'],roots['types'])
 compact=lambda rs:sorted([(r['path'],(r['before'] or {}).get('sha'),(r['after'] or {}).get('sha'),(r['after'] or {}).get('mode')) for r in rs])
 assert compact(diffs)==compact(d['completeDiff']) and len(diffs)==12
 body_witnesses=[]
 for f in d['fullFixedBodies']:
  r=f['response'];b=base64.b64decode(r['content']);assert r['encoding']=='base64'
  assert gitobj('blob',b)==r['sha'],f['path']
  which={'83eac610282470663ef9ae493070ee4576f07d49':'shared','96f893ac7d31b2516ebe7cf19262c1a58b1320cd':'root','730084b381bc0b2a5692ac1016f5adf400b02ecd':'types'}[f['ref']]
  e=leaf(roots[which],f['path']);assert e['sha']==r['sha'] and e['size']==len(b)
  body_witnesses.append({'path':f['path'],'ref':f['ref'],'bytes':len(b),'sha256':sha256(b),'gitBlob':r['sha']})
 assert len(body_witnesses)==14
 preserved=d['originalRootSource']['sourceBodies']
 assert len(preserved)==61 and sum(x['bytes'] for x in preserved)==1053881
 original_paths={x['path'] for x in preserved}
 elements=[]
 for r in diffs:
  assert r['after'] is not None and r['after']['type']=='blob' and r['after']['mode']=='100644'
  assert r['path'] not in original_paths
  before=leaf(roots['root'],r['path'])
  assert (before or {}).get('sha')==(r['before'] or {}).get('sha'),r['path']
  elements.append({'path':r['path'],'mode':r['after']['mode'],'type':'blob','sha':r['after']['sha']})
 peer=d['peerDelivery']['data']
 assert peer['verdict']=='SOURCE_CLEAR_PENDING_ORIGINAL_APP15_ACCEPTANCE'
 peer_witnesses=[]
 for f in peer['safeFiles']:
  p=pathlib.Path(f['path']);b=p.read_bytes()
  assert len(b)==f['bytes'] and sha256(b)==f['sha256'] and gitobj('blob',b)==f['gitBlob']
  assert '.private.' not in p.name
  dst=d['safePeerPrefix']+p.name
  assert leaf(roots['root'],dst) is None,dst
  elements.append({'path':dst,'mode':'100644','type':'blob','sha':f['gitBlob']})
  peer_witnesses.append({**f,'repoPath':dst})
 assert len(peer_witnesses)==7 and sum(x['bytes'] for x in peer_witnesses)==124406
 assert len(elements)==19 and len({x['path'] for x in elements})==19
 def put(root,path,entry):
  parts=path.split('/');entries={x['path']:{k:x[k] for k in ('path','mode','type','sha')} for x in cache[root]['tree']} if root else {}
  name=parts[0]
  if len(parts)==1:entries[name]={'path':name,'mode':entry['mode'],'type':entry['type'],'sha':entry['sha']}
  else:
   old=entries.get(name);assert not old or old['type']=='tree'
   child=put(old['sha'] if old else None,'/'.join(parts[1:]),entry)
   entries[name]={'path':name,'mode':'040000','type':'tree','sha':child}
  arr=list(entries.values());key=gitobj('tree',tree_bytes(arr));cache[key]={'sha':key,'tree':arr,'truncated':False};return key
 final=roots['root']
 for e in elements:final=put(final,e['path'],e)
 actual_diff=compare(roots['root'],final)
 assert len(actual_diff)==19 and {x['path'] for x in actual_diff}=={x['path'] for x in elements}
 for f in preserved:
  assert leaf(roots['root'],f['path'])['sha']==f['gitBlob']
  assert leaf(final,f['path'])['sha']==f['gitBlob']
 for e in elements:assert leaf(final,e['path'])['sha']==e['sha']
 source_rows=[x for x in body_witnesses if x['ref']==d['secondParent']['sha'] and x['path'].endswith('.swift')]
 assert len(source_rows)==2 and sum(x['bytes'] for x in source_rows)==32015
 proof={'schema':'types-original-isolated-source-integration-proof/1','disposition':'SOURCE_MERGE_PREPARED_RUNTIME_NOT_RUN','branch':d['branch'],'orderedParents':[d['firstParent']['sha'],d['secondParent']['sha']],'expectedTree':final,'completeOriginalGitTreesVerified':original_tree_count,'fullFixedBodies':body_witnesses,'fullFixedBodyCount':len(body_witnesses),'fullFixedBytes':sum(x['bytes'] for x in body_witnesses),'completeOriginalBranchChangedLeaves':12,'sourceAndFixtureLeaves':2,'originalEvidenceLeaves':10,'safePeerFiles':peer_witnesses,'safePeerFileCount':7,'safePeerBytes':124406,'completeFinalChangedLeaves':19,'originalRootSourceFilesPreserved':61,'originalRootSourceBytesPreserved':1053881,'originalRootSourceWitness':{'receiptSHA256':'36d4796540791cf0bd52c1ad0cede4d2e7be4b9b83f2243e360b692d141e837c','sourceMerge':'ddec5601777033d13fba8bb8cb0447c8062e53dc','sourceTree':'8498b359a5f71e57d2900c86f1faee726618a04f','method':'REUSED complete prior body readback; fresh exact Merkle path and unchanged blob checks in integration, no duplicate full-body reread.'},'newSourceFiles':source_rows,'threeWayConflicts':0,'deletions':0,'allOtherOriginalTreesAndBlobsPreserved':True,'originalOwnerAndProducerBranchesUnchanged':True,'priorProducerOrPeerCheckersRerun':False,'SwiftAppNativeDevice':'NOT_RUN','App15Executed':0,'freshUpstream':d['freshUpstream']['object']['sha'],'input':{'path':str(INPUT),'bytes':len(raw),'sha256':sha256(raw)},'identity':d['identity'],'budget':{'GCPDiskMiB':128,'GCPRAMMiB':128,'MacNative':0}}
 el=emit('exact-original-integration-tree-elements-r1.json',{'expectedTree':final,'elements':elements})
 pr=emit('complete-original-types-integration-source-proof-r1.json',proof)
 derived=emit('complete-derived-merkle-trees-r1.private.json',cache)
 ex=emit('actual-integration-source-verification-r1.json',{'exit':0,'seconds':round(time.monotonic()-started,6),'proof':pr,'treeElements':el,'derivedTrees':derived,'runtime':'GCP Python source integration only; no Swift or product acceptance'})
 print(json.dumps({'proof':pr,'treeElements':el,'execution':ex,'expectedTree':final,'sourceFilesPreserved':61,'newSourceFiles':2,'publicLeaves':19}))
if __name__=='__main__': main()
