import ast,copy,datetime,hashlib,json,pathlib,subprocess,sys,time
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'research-actual-source158-binding-publication-peer-r1'
D=B/'native-capacity-evidence-r3/current-core-original-native-successor-r1/current-core400-repair-successor-r1/current-core471-r20-source158-proposal-r1'
O=D/'actual-source158-bound-r2'
HEAD='3c4e290d60d0805402ce32e484008fdadff0453e';TREE='e64ab2e544c31f3859b9bb0c5e8e2c294196d693'
sha=lambda b:hashlib.sha256(b).hexdigest()
blob=lambda b:hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def read(d):
 p=pathlib.Path(d['path']);b=p.read_bytes()
 assert len(b)==d['bytes'],('bytes',str(p),len(b),d['bytes'])
 assert sha(b)==d['sha256'],('sha',str(p))
 if d.get('gitBlob'):assert blob(b)==d['gitBlob'],('blob',str(p))
 return b
def desc(p):
 b=p.read_bytes();return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlob':blob(b)}
def save(p,j):
 b=(json.dumps(j,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
 with p.open('xb') as f:f.write(b)
 return desc(p)
invp=O/'WHOLE_ACTUAL_SOURCE158_R20_BINDING_INVERSE_R2.json'
assert sha(invp.read_bytes())=='73618593f1d329e108d1bfa937e7e79faf944e2e8eb20e4d02136742268a711b'
iv=json.loads(invp.read_bytes())
manifestp=O/'EXACT_SAFE_SOURCE158_BOUND_PUBLICATION_MANIFEST_R2.json'
assert sha(manifestp.read_bytes())=='dc5ca96381c33d2287f69c37ed54ec75bd04a64a37e4355d9199951cc18848f5'
manifest=json.loads(manifestp.read_bytes())
files=manifest['files'];assert len(files)==49 and sum(x['bytes'] for x in files)==3370242
for d in files:read(d)
assert len({x['publicationPath'] for x in files})==49
basepeer=B/'research-core471-source158-control-peer-r1/INDEPENDENT_ORIGINAL_CORE471_SOURCE158_CONTROL_SOURCE_REVIEW_R1.json'
assert sha(basepeer.read_bytes())=='15f0cf24bff8073b51a0cd85eef64e02edd0dfd26b160c7cdde3a93cfd5a5605'
class Strings(ast.NodeTransformer):
 def visit_Constant(self,n):
  if isinstance(n.value,str):return ast.copy_location(ast.Constant(value='<STRING_LITERAL>'),n)
  return n
def normalized(t):return ast.dump(Strings().visit(ast.parse(t)),include_attributes=False)
def functions(t):
 a=ast.parse(t);out=[]
 for n in ast.walk(a):
  if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
   b=ast.get_source_segment(t,n).encode()
   out.append({'name':n.name,'bytes':len(b),'sha256':sha(b)})
 return out
codes=[]
for c in iv['all9WholeCodeForwardReverseChains']:
 before=read(c['source']);after=read(c['successor']);t=before.decode()
 for op in c['operations']:
  assert sha(t.encode())==op['beforeIntermediateSHA256']
  assert t.count(op['before'])==op['count'],('literal count',c['source']['path'],op['reason'])
  t=t.replace(op['before'],op['after'])
  assert sha(t.encode())==op['afterIntermediateSHA256']
 assert t.encode()==after
 for op in reversed(c['operations']):
  assert sha(t.encode())==op['afterIntermediateSHA256']
  assert t.count(op['after'])==op['count']
  t=t.replace(op['after'],op['before'])
  assert sha(t.encode())==op['beforeIntermediateSHA256']
 assert t.encode()==before
 if c['invariants'].get('count') is None:
  assert before==after;f=[];normal=True
 else:
  f=functions(before.decode());assert f==functions(after.decode())
  assert len(f)==c['invariants']['count'],('function count',c['source']['path'],len(f),c['invariants']['count'])
  normal=normalized(before.decode())==normalized(after.decode());assert normal
 codes.append({'source':c['source'],'successor':c['successor'],'operations':c['operations'],'wholeForwardExact':True,'wholeReverseExact':True,'wholeFunctionsIncludingNested':f,'allWholeFunctionBodiesExact':True,'nonStringASTAndAllNumericConstantsExact':normal})
def serialize_like(v,b):
 for ascii_ in [False,True]:
  for sort_ in [True,False]:
   for indent_ in [2,4,None]:
    for ending in ['\n','']:
     z=(json.dumps(v,ensure_ascii=ascii_,sort_keys=sort_,indent=indent_)+ending).encode()
     if z==b:return {'ensure_ascii':ascii_,'sort_keys':sort_,'indent':indent_},ending
 raise AssertionError('unrecognized original JSON byte encoding')
def parent_at(j,path):
 p=j
 for k in path[:-1]:p=p[k]
 return p,path[-1]
jsons=[]
for c in iv['all6WholeJSONForwardReverseChains']:
 b=read(c['source']);a=read(c['successor']);j=json.loads(b);enc,end=serialize_like(j,b);t=copy.deepcopy(j)
 for op in c['operations']:
  p,k=parent_at(t,op['path']);present=k in p if isinstance(p,dict) else 0<=k<len(p)
  assert present==op['beforePresent']
  if present:assert p[k]==op['before'],('before JSON',op['path'])
  if op.get('afterPresent',True):p[k]=copy.deepcopy(op['after'])
  else:del p[k]
 assert t==json.loads(a)
 assert (json.dumps(t,**enc)+end).encode()==a
 for op in reversed(c['operations']):
  p,k=parent_at(t,op['path'])
  if op.get('afterPresent',True):assert p[k]==op['after']
  if op['beforePresent']:p[k]=copy.deepcopy(op['before'])
  else:del p[k]
 assert (json.dumps(t,**enc)+end).encode()==b
 jsons.append({'source':c['source'],'successor':c['successor'],'operations':c['operations'],'encoding':enc,'ending':repr(end),'wholeForwardBytesExact':True,'wholeReverseBytesExact':True})
assert iv['protectedBefore']==iv['protectedAfter']
assert len(iv['protectedBefore'])==137
for d in iv['protectedBefore']:read(d)
rootrefs={}
for k in ['rootActualPublication','rootActualSourceCohort','rootActualSourceLedger']:
 d=iv[k];rootrefs[k]={'descriptor':d,'json':json.loads(read(d))}
def allvals(v):
 if isinstance(v,dict):
  for z in v.values():yield from allvals(z)
 elif isinstance(v,list):
  for z in v:yield from allvals(z)
 else:yield v
pubvals=list(allvals(rootrefs['rootActualPublication']['json']))
assert HEAD in pubvals and TREE in pubvals
cohort=json.loads((O/'CURRENT_SOURCE_COHORT_R20_SOURCE158_R1.json').read_bytes())
methodmap=json.loads((O/'CURRENT_ORIGINAL471_METHOD_MAP_R20_SOURCE158_R1.json').read_bytes())
app=json.loads((O/'CURRENT_ORIGINAL_APP205_TARGET_ACCEPTANCE_MAP_R20_SOURCE158_R1.json').read_bytes())
scope=json.loads((O/'CURRENT_ORIGINAL_26_SCOPE_AND_CONTRACTS_R20_SOURCE158_R1.json').read_bytes())
spec=json.loads((O/'native/native-spec-current-core471-r20-source158-cold-r1.json').read_bytes())
binding=json.loads((O/'ORIGINAL_SOURCE_NATIVE_ACCEPTANCE_BINDING_PLAN_R20_SOURCE158_R1.json').read_bytes())
inputs=cohort['trackedInputs']
assert len(inputs)==432 and sum(x['bytes'] for x in inputs)==6202104
assert len({x['path'] for x in inputs})==432
assert sum(x['path'].startswith('Modules/PinkhaKit/') for x in inputs)==333
assert len(inputs)-333==99
assert len(methodmap['expectedMethods'])==len(set(methodmap['expectedMethods']))==471
assert len({x.split('.')[0] for x in methodmap['expectedMethods']})==40
assert len(app['fixtures'])==9 and sum(x['methodCount'] for x in app['fixtures'])==205
for x in app['fixtures']:assert len(x['methodNames'])==len(set(x['methodNames']))==x['methodCount'] and x['acceptance']=='NOT_RUN'
assert len(scope['currentExpected'])==len(scope['historicalOriginalContracts'])==26
assert len(scope['apps'])==99
assert spec['dependencyFiles']==417 and spec['jobs']==1
assert spec['executionAllowed'] is False and spec['source']==HEAD
assert cohort['source']==HEAD and cohort['tree']==TREE and methodmap['source']==HEAD and app['source']==HEAD and app['tree']==TREE and scope['source']==HEAD
for k in ['currentFullPackageMap','currentMethodMap','currentOriginalApp205TargetMap','currentScopeAndContracts','currentStrictSuccessReaderProposal','runner','sourceStage','stageLauncher','independentPeer']:read(spec[k])
assert spec['currentFullPackageMap']['sha256']==sha((O/'CURRENT_SOURCE_COHORT_R20_SOURCE158_R1.json').read_bytes())
runner=(O/'native/run-current-core471-r20-source158-mac1-cold-r1.py').read_text()
stage=(O/'source-stage/source-full-package-freeze-core471-r20-source158-r1.py').read_text()
remote=(O/'native-transport/current-core471-r20-source158-native-remote-dispatch-r1.py').read_text()
assert HEAD in runner and HEAD in stage and cohort['rootPublication']==iv['rootActualPublication']
assert sha((O/'CURRENT_SOURCE_COHORT_R20_SOURCE158_R1.json').read_bytes()) in stage
assert sha(runner.encode()) in remote and sha((O/'native/native-spec-current-core471-r20-source158-cold-r1.json').read_bytes()) in remote
assert all('UNBOUND' in str(spec[k]) for k in ['nativeGrant','sourceStageGrant','currentForecast','rootFinalForecast','rootFinalOriginalReview'])
assert spec['actualSourceStage']['children']=='UNBOUND' and spec['actualSourceStage']['observations']=='UNBOUND'
for field in ['closure','freeze','receipt']:
 assert spec['actualSourceStage'][field]['bytes']=='UNBOUND' and spec['actualSourceStage'][field]['sha256']=='UNBOUND'
assert spec['actualSourceStage']['closureChildrenField']=='historicalAllSelectedChildrenClosed'
assert spec['nativeFutureCurrentlyAllocatedMiB']==[0,0]
def dict_lists(v,count):
 if isinstance(v,dict):
  for z in v.values():yield from dict_lists(z,count)
 elif isinstance(v,list):
  if len(v)==count and all(isinstance(z,dict) and 'path' in z for z in v):yield v
  for z in v:yield from dict_lists(z,count)
actual432=list(dict_lists(rootrefs['rootActualSourceCohort']['json'],432))
assert actual432
def identity(rows):
 return sorted((x['path'],x.get('mode','100644'),x.get('oid',x.get('gitBlob',x.get('blob'))),x['bytes']) for x in rows)
assert any(identity(x)==identity(inputs) for x in actual432)
ledger158=list(dict_lists(rootrefs['rootActualSourceLedger']['json'],158));assert ledger158
assert any(sum(x['bytes'] for x in z)==3070018 for z in ledger158)
result={'schema':'research-independent-actual-source158-binding-mechanical/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourceReviewOnly':True,'originalControllersExecuted':0,'MacSwiftNativeGitRefAsanaWrites':0,'originalAcceptedPeer':desc(basepeer),'bindingInverse':desc(invp),'manifest':desc(manifestp),'manifest49Files':files,'manifest49Bytes':3370242,'nineCompleteCodeChains':codes,'sixCompleteJSONChains':jsons,'protected137':iv['protectedBefore'],'all137ActualBodiesUnchanged':True,'rootActualSourceReferences':{k:v['descriptor'] for k,v in rootrefs.items()},'actualSource':HEAD,'actualTree':TREE,'counts':{'source':432,'sourceBytes':6202104,'package':333,'grammar':99,'Core':471,'CoreClasses':40,'App':205,'AppFixtures':9,'contracts':26,'KitDependencyFiles':417,'tracked':158,'trackedBytes':3070018},'currentSource432MatchesRootActualPublication':True,'allRuntimeAuthorityAndActualSourceStageBindingsRemainUnbound':True,'allMethodFixtureAndInputMapsRetainedFromAcceptedR20':True,'scopeQualification':'All source slots bind actual3c4/e64 and dependent hashes only. Inherited allPrior400And406Preserved is method/path preservation with the separately explicit intentional Sidebar replacement, not blanket byte identity. Mac1 original profile preserved; this package does not authorize a Mac2 route.'}
d=save(E/'WHOLE_ACTUAL_SOURCE158_BINDING_MECHANICAL_REVIEW_R1.json',result)
print(json.dumps({'result':'PASS','proof':d,'codeOperations':[len(x['operations']) for x in codes],'functionCounts':[len(x['wholeFunctionsIncludingNested']) for x in codes],'JSONOperations':[len(x['operations']) for x in jsons],'protected':137,'counts':result['counts']},sort_keys=True))
