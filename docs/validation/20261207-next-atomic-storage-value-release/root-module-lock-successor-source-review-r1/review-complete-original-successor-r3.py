import pathlib,json,hashlib,ast,stat,datetime,base64
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'atomic-storage-release-preclaim';N=A/'native-acceptance-source-r2-module-lock';O=A/'native-outer-r2-module-lock'
R=A/'root-module-lock-successor-source-review-r1'
public=json.loads((R/'complete-fixed-github-inputs-r1.json').read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def git(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
seen={}
def bound(row):
 p=pathlib.Path(row['path']);s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink(),str(p)
 b=p.read_bytes();a=p.lstat();assert (s.st_dev,s.st_ino,s.st_mtime_ns,s.st_size)==(a.st_dev,a.st_ino,a.st_mtime_ns,a.st_size)
 assert len(b)==row['bytes'] and sha(b)==row['sha256'],str(p)
 if 'gitBlob' in row:assert git(b)==row['gitBlob'],str(p)
 seen[str(p)]={'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlob':git(b)}
 return b
fb=(N/'whole-source-inverse-and-control-freeze-r1.json').read_bytes()
assert len(fb)==280680 and sha(fb)=='801b391bfabe881da1665655665f68306da47f0cc8e44a51e683185fa974a1a5'
assert public['freeze']['content'].encode()==fb and git(fb)==public['freeze']['gitBlob']
rb=(N/'complete-public-source-readback-r1.json').read_bytes()
assert len(rb)==57933 and sha(rb)=='535c0919580e09f1eac2f331c7b558234d9f00a4c763871d84ee791bf7319159'
assert public['readback']['content'].encode()==rb and git(rb)==public['readback']['gitBlob']
f=json.loads(fb)
assert f['agent_id']=='agent-8af61d3d52e94198b2d2a0e250635bbb' and f['run']=='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
old=[bound(x) for x in f['oldOriginalInventory']]
controls=[bound(x) for x in f['allFrozenControls']]
assert len(controls)==42 and sum(map(len,controls))==1367435
def apply_step(raw,s,reverse=False):
 prefix='after' if reverse else 'before';suffix='before' if reverse else 'after'
 assert len(raw)==s[prefix+'Bytes'] and sha(raw)==s[prefix+'SHA256']
 src=s['new' if reverse else 'old'].encode();dest=s['old' if reverse else 'new'].encode()
 offsets=s['newByteOffsets' if reverse else 'oldByteOffsets']
 assert len(offsets)==s['occurrences'] and offsets==sorted(offsets)
 for i in reversed(offsets):
  assert raw[i:i+len(src)]==src
  raw=raw[:i]+dest+raw[i+len(src):]
 assert len(raw)==s[suffix+'Bytes'] and sha(raw)==s[suffix+'SHA256']
 return raw
inverseRows=[]
for row in f['wholeSourceInverses']:
 a=bound(row['original']);b=bound(row['successor']);x=a
 for s in row['steps']:x=apply_step(x,s)
 assert x==b
 for s in reversed(row['steps']):x=apply_step(x,s,True)
 assert x==a
 inverseRows.append({'original':row['original'],'successor':row['successor'],'steps':len(row['steps']),'fullForwardExact':True,'fullReverseExact':True})
assert len(inverseRows)==42
sampler=bound(f['sampler']['root']);adapted=bound(f['sampler']['adapted'])
assert sha(sampler)=='81807f88f5bbe9f8493e782d31fad13b49268e7ff3a2a8dea0e73210159ba1fb'
assert sampler.count(b'original-native40')==sampler.count(b'.anytypecore-cohort40-owner.json')==1
assert sampler.replace(b'original-native40',b'original-native10').replace(b'.anytypecore-cohort40-owner.json',b'.atomic-storage-owner.json')==adapted
x=sampler
for s in f['sampler']['steps']:x=apply_step(x,s)
assert x==adapted
for s in reversed(f['sampler']['steps']):x=apply_step(x,s,True)
assert x==sampler and len(f['sampler']['steps'])==2
def funcs(raw):
 t=raw.decode();return {n.name:ast.get_source_segment(t,n) for n in ast.parse(t).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
functionRows=[]
for row in f['wholeSourceInverses']:
 if not row['successor']['path'].endswith('.py'):continue
 a=bound(row['original']);b=bound(row['successor']);fa,fc=funcs(a),funcs(b)
 assert fa.keys()==fc.keys()
 changed=[k for k in fa if fa[k]!=fc[k]]
 path=pathlib.Path(row['successor']['path'])
 if path.name=='run_original_anytypecore_baseline.py':
  profile=path.parent.name;oldSpec=json.loads((pathlib.Path(row['original']['path']).parent/'native-spec.json').read_bytes());newSpec=json.loads((path.parent/'native-spec.json').read_bytes())
  assert set(changed)=={'allocated_owned_bytes','validate_controls'}
  assert fc['allocated_owned_bytes'].rstrip('\n').encode()==adapted.rstrip(b'\n')
  v=fa['validate_controls'];assert v.count(oldSpec['control'])==v.count(oldSpec['attempt'])==1
  assert v.replace(oldSpec['control'],newSpec['control']).replace(oldSpec['attempt'],newSpec['attempt'])==fc['validate_controls']
  assert len(fc)==(43 if profile=='baseline' else 44)
 else:assert not changed,(str(path),changed)
 if path.name=='gcp_launcher.py':assert len(fc)==18
 compile(b,str(path),'exec')
 functionRows.append({'path':str(path),'functions':len(fc),'rawUnchanged':len(fc)-len(changed),'onlyChanged':changed,'allFullFunctionBodiesChecked':True})
assert len([x for x in functionRows if x['path'].endswith('/run_original_anytypecore_baseline.py')])==2
def changes(a,b,path=''):
 if type(a)!=type(b):return [{'path':path,'before':a,'after':b}]
 if isinstance(a,dict):
  assert a.keys()==b.keys(),path
  return [row for k in a for row in changes(a[k],b[k],path+'/'+k)]
 if isinstance(a,list):
  assert len(a)==len(b),path
  return [row for i in range(len(a)) for row in changes(a[i],b[i],path+'/'+str(i))]
 return [] if a==b else [{'path':path,'before':a,'after':b}]
jsonRows=[]
for row in f['jsonSemanticChanges']:
 oldBase=A/'native-acceptance-source-r1'/row['profile']
 newBase=(N if row['file']=='native-spec.json' else O)/row['profile']
 a=json.loads((oldBase/row['file']).read_bytes());b=json.loads((newBase/row['file']).read_bytes())
 diff=changes(a,b);assert sorted(diff,key=lambda x:x['path'])==sorted(row['allSemanticChanges'],key=lambda x:x['path'])
 if row['file']=='native-spec.json':assert {x['path'] for x in diff}=={'/attempt','/control','/controllerSHA256','/work'}
 jsonRows.append({'profile':row['profile'],'file':row['file'],'actualFullSemanticChanges':diff})
profileRows=[]
for profile in ['baseline','candidate']:
 p=N/profile;op=O/profile;sp=json.loads((p/'native-spec.json').read_bytes())
 assert sp==json.loads((op/'native-spec.json').read_bytes())
 assert sp['source']==('523cfc1622fa9b7ea749fb4b95b0f8f6d614e771' if profile=='baseline' else 'e1d56f2a1474cb486e1acd475670470fe6b7be5a')
 assert sp['controllerSHA256']==sha((p/'run_original_anytypecore_baseline.py').read_bytes())
 assert sp['executionBinding'] is None and sp['methods']==len(sp['expectedCases'])==10
 assert sp['nativeDiskBytes']==2684354560 and sp['nativeMemoryBytes']==2147483648
 assert sp['timeoutsSeconds']=={'cleanup':180,'destination':90,'native':900,'overall':2100,'perMethod':60,'resolve':240,'scheme':90,'xcresultReaderEach':60}
 assert sp['qualifiedRootHEAD']=='83eac610282470663ef9ae493070ee4576f07d49'
 for r in sp['inputs']:
  q=p/'inputs'/r['path']
  if r['path']=='accepted-baseline-disposition.json':
   assert profile=='candidate' and r=={'bytes':None,'mode':'100644','path':'accepted-baseline-disposition.json','sha256':None}
   assert not q.exists() and not q.is_symlink() and sp['baselinePrerequisite'] is None
  else:
   b=q.read_bytes();assert len(b)==r['bytes'] and sha(b)==r['sha256']
 inp=json.loads((p/'inputs/original-package-inputs.json').read_bytes())
 package={x['path']:x['content'].encode() for x in inp['originalBodies']}
 assert len(package)==68
 fixture=inp['newIdenticalFixture'];package[fixture['path']]=fixture['content'].encode()
 if profile=='candidate':
  c=inp['candidateOnlyReplacement'];package[c['path']]=c['content'].encode()
 expected=inp[profile+'Files'];assert set(package)==set(expected) and len(package)==69
 for name,b in package.items():
  row=expected[name];assert len(b)==row.get('bytes',row.get('size')) and sha(b)==row['sha256'] and git(b)==row['gitBlob'],name
 assert sum(map(len,package.values()))==(150664 if profile=='baseline' else 150745)
 import re
 methods=sorted(re.findall(r'\bfunc\s+(test\w+)\s*\(',fixture['content']))
 assert len(methods)==len(set(methods))==10
 assert sorted('AtomicStorageReleaseTests/'+x+'()' for x in methods)==sorted(sp['expectedCases'])
 assert len(json.loads((p/'inputs/original-App-Package.resolved').read_bytes())['pins'])==80
 dep=(p/'inputs/original-dependency-git-map.json').read_bytes();assert sha(dep)=='f63e585e4308c82276910f8a1a9ea6d1fca0e715e3a64a40341519d78b5bd82c'
 allocation=json.loads((op/'root-allocation.template.json').read_bytes());launch=json.loads((op/'launch-spec.template.json').read_bytes())
 assert allocation['authorized'] is False and launch['nativeAllocation'] is False
 assert sp['executionBinding'] is None and all(x is None for x in sp['sourceReview'].values())
 assert allocation['source']==sp['source'] and allocation['controllerSHA256']==sp['controllerSHA256']
 assert launch['controllerSHA256']==sp['controllerSHA256'] and launch['nativeSpecSHA256']==sha((p/'native-spec.json').read_bytes())
 for k,name in [('supervisorSHA256','remote_supervisor.py'),('bootstrapSHA256','control_bootstrap.py'),('closureReaderSHA256','read_native_closure.py'),('cancelReaderSHA256','cancel_native.py'),('launcherSHA256','gcp_launcher.py')]:assert launch[k]==sha((op/name).read_bytes())
 assert all(v['sha256'] is None for k,v in launch['reviewInputs'].items() if k in ['controller','whole-new-outer-review'])
 if profile=='candidate':
  assert allocation['candidateAuthorized'] is True and launch['candidateAuthorized'] is True and sp['resultPolicy']['candidateAuthorized'] is False
  assert launch['baselinePrerequisite'] is None and launch['reviewInputs']['actual-baseline-disposition']=={'path':None,'sha256':None}
  assert sp.get('baselinePrerequisite') is None
 profileRows.append({'profile':profile,'source':sp['source'],'originalPackageFiles':69,'originalPackageBytes':sum(map(len,package.values())),'originalMethods':methods,'originalAppPins':80,'dependencyMapSHA256':sha(dep),'dependencyMapWholeUnchanged':True,'sourceSpec':sp,'allocation':allocation,'launch':launch,'noMacActions':True,'actualNativeAuthorization':False})
for row in list(seen.values()):bound(row)
rootPrior=bound({'path':str(A/'native-acceptance-source-r1/root-complete-native-source-review-r1.json'),'bytes':25818,'sha256':'6bc9ff4815799e71a7b165b45a695300a7e02b7c8b29ddbff7639b4f5b9c3147'})
report={'schema':'pinkha-root-atomic-module-lock-whole-source-review/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewer':'agent-47d24eb4e77347f6a89ad79ed46edd17','conversation':'conv-255b921ab603498188a57fe1ea49dfdb','state':'SOURCE_CLEAR_NOT_NATIVE','currentAsana':'1221258535194862','currentAsanaModified':'2026-12-07T23:25:34.035Z','currentGit':'28c56654415e80043a97160018ea488134b5fc14','sourceGit':'dc5cbb731131109d1ca9788513f979118418c9d9','sourceFreezeSHA256':sha(fb),'publicFreezeAndReadbackWholeBodiesExact':True,'originalRootReviewSHA256':sha(rootPrior),'fullFrozenControls':42,'fullFrozenControlBytes':1367435,'originalR1Files':len(old),'allOriginalR1BytesRemainExact':True,'wholeForwardReverseChains':inverseRows,'functionRows':functionRows,'sourceSemanticRows':jsonRows,'profiles':profileRows,'allReadInputsBeforeAfter':list(seen.values()),'samplerExactTwoLiteralInverse':True,'native0':True,'runtimeSourceExecuted':False,'pythonASTParsedOnly':True,'resourceRelease':False,'nativeReadiness':'Requires separately reviewed exact Root bindings, fresh current peer identities/allocations, actual capacity and one-use Native grant. Heading logical/physical budget diagnosis remains separate; no inferred sparse allowance.','originalSourceOnlyQualificationPreserved':True}
def save(p,obj):
 b=(json.dumps(obj,indent=2,ensure_ascii=False)+'\n').encode()
 with p.open('xb') as f:f.write(b)
 return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlob':git(b)}
common=save(R/'root-complete-source-review-r1.json',report)
outputs=[]
for profile in ['baseline','candidate']:
 for kind,path in [('controller',N/profile/'root-controller-source-review-r1.json'),('outer',O/profile/'root-whole-outer-source-review-r1.json')]:
  record={'schema':'pinkha-root-atomic-exact-source-review-binding/1','profile':profile,'kind':kind,'reviewer':report['reviewer'],'conversation':report['conversation'],'state':'SOURCE_CLEAR_NOT_NATIVE','wholeSourceReview':common,'sourceFreezeSHA256':sha(fb),'source':f['profiles'][profile]['source'],'controller':f['profiles'][profile]['controller'],'nativeSpec':f['profiles'][profile]['nativeSpec'],'rootSampler':'81807f88f5bbe9f8493e782d31fad13b49268e7ff3a2a8dea0e73210159ba1fb','adaptedSamplerSHA256':sha(adapted),'originalInputsAndFixtureUnchanged':True,'currentNativeAuthorization':False,'noAllocationRelease':True,'originalCandidateProfileMarkerPreserved':profile=='candidate','candidateActualBaselinePrerequisiteStillRequired':profile=='candidate','reviewOnlyNotMac':True}
  outputs.append(save(path,record))
print(json.dumps({'common':common,'profileReviews':outputs,'frozenFiles':42,'frozenBytes':1367435,'wholeInverseRows':42,'functionRows':len(functionRows),'originalR1Files':len(old),'sourceOnly':True,'noMacOrNative':True}))
