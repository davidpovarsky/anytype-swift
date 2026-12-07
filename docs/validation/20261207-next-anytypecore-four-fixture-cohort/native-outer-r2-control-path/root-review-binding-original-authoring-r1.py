import ast,datetime,difflib,hashlib,json,os,stat
from pathlib import Path
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'anytypecore-four-fixture-cohort-preclaim'
N=A/'native-controller-r1'
O=A/'native-outer-r2-control-path'
PREFIX='docs/validation/20261207-next-anytypecore-four-fixture-cohort/'
EXPECTED=json.loads("{\"baseline\":{\"launcher\":\"cd48f08327837f7ab4c4b6125bd9d8e61f59b2d9630dbaa90572d38d68a1974b\",\"allocation\":\"1f3a2dc1d210082a10b9e3e84c8add86171907769beab558b58f22a11c00b53e\",\"launch\":\"054e0dff78273f80b7084c10a440c7cd8d925e874532628dba8c22b5b5a2ab17\",\"controller\":\"d250f092242db8d669dd39bee86371eb6acb712b1774f8857f882e9b1ee87cd5\",\"spec\":\"4e0faec469c9e3b19f2fa70d8119a7dcde9faf57819b0a316cb576d4763544eb\"},\"candidate\":{\"launcher\":\"813f2ca1183cefc3a0404b9feaa61c78494053a17ca62844cf9c0c49974f926d\",\"allocation\":\"f185caa153d1727704e16c00fef2c793d54c37a5afeb17684e6e0256ee0e2fa4\",\"launch\":\"843e2df3637081e458904c7555cbb0202aca64b1bfb41604699a7c89d3bb6bd9\",\"controller\":\"310ad2b44c948380bdb2a80814e9ec94d4a25fa73f1bc0a65fce7cac8c8093db\",\"spec\":\"601beee6fc5024b0c575d13080ce2219565c3c83ae17dd92e2215e6ba442883c\"}}")
INNER='a0f9a284bf1f2e3a2e7adcaf3e35baa109c9f2b975a0707ce5de5429389bb02a'
OUTER='a22e461bfedccbc1219a66f06bfa1f3b9da3d1547c619c15dfe3c596201be021'
OLD_PATH=str(N/'root-controller-source-review-r1.json')
NEW_PATH=str(N/'root-original-inner-and72-source-review-r1.json')
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def ident(s): return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def read(p):
 p=Path(p); s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink(),str(p)
 b=p.read_bytes()
 assert len(b)==s.st_size and ident(s)==ident(p.lstat()),str(p)
 return b
def info(p,b=None):
 if b is None:b=read(p)
 return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlobSHA':blob(b)}
def encoded(j):return (json.dumps(j,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()
def transform(p,b,ops):
 initial=b; records=[]
 for old,new,count in ops:
  x=old.encode(); y=new.encode()
  assert b.count(x)==count,(str(p),old,b.count(x),count)
  offsets=[]; start=0
  while True:
   i=b.find(x,start)
   if i<0:break
   offsets.append(i);start=i+len(x)
  before=sha(b);b=b.replace(x,y)
  records.append({'old':old,'new':new,'occurrences':count,'byteOffsetsBefore':offsets,'sha256Before':before,'sha256After':sha(b)})
 back=b
 for r in reversed(records):
  assert sha(back)==r['sha256After']
  assert back.count(r['new'].encode())==r['occurrences']
  back=back.replace(r['new'].encode(),r['old'].encode())
  assert sha(back)==r['sha256Before']
 assert back==initial
 return b,{'parent':info(p,initial),'childBytes':len(b),'childSHA256':sha(b),'operations':records,'wholeForwardAndReverseExact':True}
def functions(b):
 s=b.decode();t=ast.parse(s)
 return {n.name:ast.get_source_segment(s,n).encode() for n in t.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def reviews(b):
 t=ast.parse(b); v=[n.value for n in t.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='expected_reviews' for x in n.targets)]
 assert len(v)==1
 return ast.literal_eval(v[0])
assert sha(read(NEW_PATH))==INNER
assert sha(read(O/'root-whole-outer-source-review-r1.json'))==OUTER
protected={}
for cohort,e in EXPECTED.items():
 for p,h in [(O/cohort/'gcp_launcher.template.py',e['launcher']),(O/cohort/'root-allocation.template.json',e['allocation']),(O/cohort/'launch-spec.template.json',e['launch']),(N/cohort/'run_original_anytypecore_cohort.py',e['controller']),(N/cohort/'native-spec.json',e['spec']),(O/cohort/'native-spec.json',e['spec'])]:
  b=read(p);assert sha(b)==h,(p,sha(b),h);protected[str(p)]=info(p,b)
 for name in ('remote_supervisor.py','control_bootstrap.py','read_native_closure.py','cancel_native.py','existing-ubuntu-mac1-route-r3.json','namespace-input-audit-r1.json'):
  p=O/cohort/name;protected[str(p)]=info(p)
 for p in (O/cohort/'root-allocation.json',O/cohort/'root-launch-spec.json'):
  assert not os.path.lexists(p),str(p)
inputs=sorted((N/'inputs').iterdir())
assert len(inputs)==15,len(inputs)
for p in inputs: protected[str(p)]=info(p)
assert sum(protected[str(p)]['bytes'] for p in inputs)==722766
outputs={}; profiles={}
common=[(OLD_PATH,NEW_PATH,1),('UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW',INNER,1),('UNBOUND_ROOT_CORE40_OUTER_REVIEW',OUTER,1)]
for cohort,e in EXPECTED.items():
 D=O/cohort
 source=read(D/'gcp_launcher.template.py')
 bound,sp=transform(D/'gcp_launcher.template.py',source,common)
 beforefunc=functions(source);afterfunc=functions(bound)
 assert len(beforefunc)==18 and beforefunc==afterfunc
 rv=reviews(bound);assert len(rv)==26
 expected_reviews=reviews(source)
 expected_reviews['controller']={'path':NEW_PATH,'sha256':INNER}
 expected_reviews['whole-new-outer-review']['sha256']=OUTER
 assert rv==expected_reviews
 rb=[]
 for name,v in sorted(rv.items()):
  b=read(v['path']);assert sha(b)==v['sha256'],(name,v)
  rb.append({'label':name,**info(v['path'],b)})
 oldalloc=read(D/'root-allocation.template.json')
 alloc,ap=transform(D/'root-allocation.template.json',oldalloc,[('UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW',INNER,1)])
 av=json.loads(alloc); ao=json.loads(oldalloc)
 ao['rootSourceReviewSHA256']=INNER;assert av==ao
 assert av['authorized'] is False and av['candidateAuthorized'] is False and av['otherCohortAuthorized'] is False
 assert av['rootAuthorizationReference']=='UNBOUND_SEPARATE_ROOT_NATIVE_GRANT'
 oldlaunch=read(D/'launch-spec.template.json')
 launch,lp=transform(D/'launch-spec.template.json',oldlaunch,[(OLD_PATH,NEW_PATH,1),('UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW',INNER,2),('UNBOUND_ROOT_CORE40_OUTER_REVIEW',OUTER,1),(e['launcher'],sha(bound),1),(e['allocation'],sha(alloc),1)])
 lv=json.loads(launch);lo=json.loads(oldlaunch)
 lo['reviewInputs']=rv
 lo['rootSourceReviewSHA256']=INNER
 lo['launcherSHA256']=sha(bound)
 lo['allocationSHA256']=sha(alloc)
 assert lv==lo
 assert lv['nativeAllocation'] is False and lv['candidateAuthorized'] is False and lv['automaticRetry'] is False
 assert lv['rootAuthorizationReference']=='UNBOUND_SEPARATE_ROOT_NATIVE_GRANT'
 assert lv['status']=='SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION'
 assert not os.path.lexists(lv['gcpExecutionDirectory']),lv['gcpExecutionDirectory']
 assert not os.path.lexists(lv['allocationGCPPath']),lv['allocationGCPPath']
 if cohort=='candidate':
  assert lv['baselineOutcomeDispositionSHA256']=='UNBOUND_ACTUAL_BASELINE_ROOT_DISPOSITION'
  assert not os.path.lexists(N/'inputs'/'qualified-baseline-disposition.json')
 else:assert lv['baselineOutcomeDispositionSHA256']=='NOT_REQUIRED_FOR_FIRST_BASELINE'
 for name,b,parent in [('gcp_launcher.review-bound.py',bound,source),('root-allocation.review-bound.template.json',alloc,oldalloc),('launch-spec.review-bound.template.json',launch,oldlaunch)]:
  p=D/name;outputs[p]=b
  outputs[D/(name+'.diff')]=''.join(difflib.unified_diff(parent.decode().splitlines(True),b.decode().splitlines(True),fromfile=str(D/({'gcp_launcher.review-bound.py':'gcp_launcher.template.py','root-allocation.review-bound.template.json':'root-allocation.template.json','launch-spec.review-bound.template.json':'launch-spec.template.json'}[name])),tofile=str(p))).encode()
 sp['childPath']=str(D/'gcp_launcher.review-bound.py')
 ap['childPath']=str(D/'root-allocation.review-bound.template.json')
 lp['childPath']=str(D/'launch-spec.review-bound.template.json')
 profiles[cohort]={'launcher':sp,'allocation':ap,'launch':lp,'unchanged18Functions':{k:sha(v) for k,v in beforefunc.items()},'complete26ReviewInputs':rb,'nativeAuthorization':False,'actualAllocationAbsent':True,'gcpAttemptAbsent':True,'controllerUnchanged':e['controller'],'nativeSpecUnchanged':e['spec'],'onlyChangedJSONLeafPaths':['allocation.rootSourceReviewSHA256','launch.reviewInputs.controller.path','launch.reviewInputs.controller.sha256','launch.reviewInputs.whole-new-outer-review.sha256','launch.rootSourceReviewSHA256','launch.launcherSHA256','launch.allocationSHA256'],'candidateActualDispositionPresent':False if cohort=='candidate' else None}
for p,row in protected.items():
 assert info(p)==row,('protected_changed',p)
proof={'schema':'pinkha.core40-exact-root-review-binding/1','status':'SOURCE_REVIEW_BOUND_NATIVE_UNALLOCATED','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parentCommit':'a9f7870991aa198784b5244fdd14d781295cae11','rootInnerReview':info(NEW_PATH),'rootOuterReview':info(O/'root-whole-outer-source-review-r1.json'),'scope':'Exactly two Root review hashes, actual inner-review filename, and dependent launcher/allocation hashes. No runtime function or native authorization changes.','profiles':profiles,'protectedBeforeAfterExact':list(protected.values()),'nativeInputs':{'count':15,'bytes':722766,'unchanged':True},'nativeInvocations':0,'MacActions':0,'sourceOnlyDiskBytes':67108864,'sourceOnlyMemoryBytes':268435456,'runtimeOutcomesClaimed':False,'immutableTemplatesPreserved':True}
outputs[O/'root-review-binding-r1.json']=encoded(proof)
outputs[O/'ROOT_REVIEW_BINDING.md']=('''# Core40 exact Root review binding

This source-only successor binds the completed Root inner review a0f9a284 and outer review a22e461b in both previously reviewed O2 profiles. The inner review filename is corrected to its actual retained file. Only these literals and the dependent launcher/allocation hashes change. Whole forward/reverse proofs and all eighteen unchanged launcher function bodies are recorded in root-review-binding-r1.json.

Both original launcher, allocation and launch templates remain retained. New review-bound allocation and launch files are still templates: authorized, nativeAllocation and candidateAuthorized remain false; Root native authorization is UNBOUND. Actual root-allocation.json and GCP attempt directories are absent. Candidate still requires a separately accepted actual baseline disposition and a distinct allocation. No baseline result, native invocation or resource grant is supplied by this publication.

The two inner controllers, native specs, four other outer programs per profile, exact fifteen original inputs, all frozen peer floors and lifecycle/resource guards remain byte-identical. The full twenty-six review inputs were read and rehashed. This mechanical publication grants no change to original workspaces, caches, source owners, or retained failure evidence.
''').encode()
outputs[O/'create-root-review-binding-r1.py']=Path(__file__).read_bytes()
for p in outputs:assert not os.path.lexists(p),('already_exists',str(p))
indexp=O/'root-review-binding-publication-input-r1.json';assert not os.path.lexists(indexp),str(indexp)
for p,b in outputs.items():
 with open(p,'xb') as f:f.write(b)
 assert read(p)==b
extras=[
 (O/'root-whole-outer-source-review-r1.json',PREFIX+'native-outer-r2-control-path/root-whole-outer-source-review-r1.json',OUTER),
 (O/'root-full-public-outer-readback-r1.json',PREFIX+'native-outer-r2-control-path/root-full-public-outer-readback-r1.json','c88b0409436127091f22144facf11cf0dc396d9d223e99605aa1e799a9d4943f'),
 (N/'root-full-public-inner-readback-r1.json',PREFIX+'native-controller-r1/root-full-public-inner-readback-r1.json','2981f907fcb577f82ab8ac9c49005039cba5aa9430cf05e316cd0e89b63fed32'),
]
# Root's exact already-read public proof hash is checked from the retained bytes below.
extras[2]=(extras[2][0],extras[2][1],'2981f907fcb577f82ab8ac9c49005039cba3aa9430cf05e316cd0e89b63fed32')
extras += [
 (N/'root-checker-disposition-literal-diagnostic-r1.json',PREFIX+'native-controller-r1/root-checker-disposition-literal-diagnostic-r1.json','b9c029a1a4f9417987caff9da76a5871eda1fcee569437ca1b3211dbcc5f6f06'),
 (B/'research-core40-outer-producer-schema-source-review-r1.json',PREFIX+'peer-reviews/research-outer-producer-schema-source-review-r1.json','75124bf6db982e438d25968104faf04aa3878db1050a949cbca9321c6a72e553'),
 (B/'engine-atomic10-native-source-peer-r1.json',PREFIX+'peer-reviews/engine-atomic10-native-source-peer-r1.json','77f236a25e63c93d43e61b483c9f60337761c16eaa81c92581e4ac44dacdb8af'),
 (O/'reviews-public-full-readback-r1.json',PREFIX+'native-outer-r2-control-path/reviews-public-full-readback-r1.json','b6069d8baea26735ec80bd7d4c3ab29a35c7d5a0a8ebb1ecd8cc66940d1ca7f7')
]
rows=[{'publicPath':PREFIX+'native-outer-r2-control-path/'+str(p.relative_to(O)),**info(p,b)} for p,b in outputs.items()]
for p,public,h in extras:
 b=read(p);assert sha(b)==h,(str(p),sha(b),h)
 rows.append({'publicPath':public,**info(p,b)})
index={'schema':'pinkha.core40-review-binding-publication-input/1','parentCommit':proof['parentCommit'],'rows':rows,'fileCount':len(rows),'totalBytes':sum(x['bytes'] for x in rows),'nativeAuthority':False}
ib=encoded(index)
with open(indexp,'xb') as f:f.write(ib)
assert read(indexp)==ib
for p,row in protected.items():assert info(p)==row,('final_protected_changed',p)
print(json.dumps({'status':proof['status'],'proof':info(O/'root-review-binding-r1.json'),'publicationIndex':info(indexp),'files':len(rows),'bytes':index['totalBytes'],'profiles':{c:{'launcher':info(O/c/'gcp_launcher.review-bound.py'),'allocation':info(O/c/'root-allocation.review-bound.template.json'),'launch':info(O/c/'launch-spec.review-bound.template.json'),'unchangedFunctions':18,'reviewInputs':26,'authorized':False} for c in EXPECTED}},sort_keys=True))
