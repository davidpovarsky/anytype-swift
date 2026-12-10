#!/usr/bin/env python3
"""Static-only distinct review of Root's fixed R31 dependency correction. No controller import/execution."""
import ast, base64, collections, copy, datetime, hashlib, json, pathlib, re
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
C=B/'root-original-r31-current-control-dependency-correction-r1'
D=B/'types-original-current-r31-source493-native633-control-successor-r1'
E=B/'research-root-r31-corrected-controls-peer-r1'
P=B/'root-source158-mac1-runtime-binding-r1'
OLD=B/'research-original-current-r31-controls-peer-r1'
seen={}; checks=0
def ck(ok,msg):
 global checks
 checks+=1
 if not ok: raise AssertionError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def info(b):return {'bytes':len(b),'sha256':sha(b),'gitBlob':blob(b)}
def read(p,h=None,n=None):
 p=pathlib.Path(p);b=p.read_bytes();d=info(b)
 if h:ck(d['sha256']==h,'fixed input SHA '+str(p))
 if n is not None:ck(len(b)==n,'fixed input bytes '+str(p))
 if str(p) in seen:ck(seen[str(p)]==d,'stable repeated input '+str(p))
 seen[str(p)]=d;return b
def rowread(r):
 b=read(r['path'],r['sha256'],r['bytes'])
 if 'gitBlob'in r:ck(blob(b)==r['gitBlob'],'input Git blob '+r['path'])
 return b
def js(p,h=None,n=None):return json.loads(read(p,h,n))
def positions(b,q):
 return [m.start() for m in re.finditer(re.escape(q),b)]
def seg(b,node):
 lines=b.splitlines(keepends=True);start=node.lineno
 if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and node.decorator_list:start=min(start,min(x.lineno for x in node.decorator_list))
 return b''.join(lines[start-1:node.end_lineno])
def assigned(t,name):
 for n in t.body:
  if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id==name for x in n.targets):return n.value
  if isinstance(n,ast.AnnAssign) and isinstance(n.target,ast.Name) and n.target.id==name:return n.value
 raise KeyError(name)
def evaluate(n,env):
 if isinstance(n,ast.Constant):return n.value
 if isinstance(n,ast.Name) and n.id in env:return env[n.id]
 if isinstance(n,(ast.List,ast.Tuple,ast.Set)):
  z=[evaluate(x,env) for x in n.elts]
  return tuple(z) if isinstance(n,ast.Tuple) else set(z) if isinstance(n,ast.Set) else z
 if isinstance(n,ast.Dict):return {evaluate(k,env):evaluate(v,env) for k,v in zip(n.keys,n.values)}
 if isinstance(n,ast.Subscript):return evaluate(n.value,env)[evaluate(n.slice,env)]
 if isinstance(n,ast.BinOp) and isinstance(n.op,ast.Div):return evaluate(n.left,env)/evaluate(n.right,env)
 if isinstance(n,ast.BinOp) and isinstance(n.op,ast.Add):return evaluate(n.left,env)+evaluate(n.right,env)
 if isinstance(n,ast.Call):
  f=ast.unparse(n.func)
  if f in ['pathlib.Path','Path'] and len(n.args)==1:return pathlib.PurePosixPath(evaluate(n.args[0],env))
  if f=='str' and len(n.args)==1:return str(evaluate(n.args[0],env))
  if f=='json.loads' and len(n.args)==1:return json.loads(evaluate(n.args[0],env))
 raise ValueError('Not a permitted literal data expression')
def environment(t):
 out={}
 for n in t.body:
  if isinstance(n,ast.Assign):
   try:v=evaluate(n.value,out)
   except (ValueError,KeyError,TypeError,AttributeError):continue
   for x in n.targets:
    if isinstance(x,ast.Name):out[x.id]=v
  elif isinstance(n,ast.AnnAssign) and isinstance(n.target,ast.Name):
   try:out[n.target.id]=evaluate(n.value,out)
   except (ValueError,KeyError,TypeError,AttributeError):pass
 return out
def literal_field(node,key):
 ck(isinstance(node,ast.Dict),'expected original dictionary')
 for k,v in zip(node.keys,node.values):
  if isinstance(k,ast.Constant) and k.value==key:return v
 raise KeyError(key)
def expr_eq(a,b):return ast.dump(a,include_attributes=False)==ast.dump(b,include_attributes=False)
def actual_hash_assert(t,lhs,digest):
 wanted=ast.parse(lhs,mode='eval').body;out=[]
 for n in ast.walk(t):
  if isinstance(n,ast.Assert) and isinstance(n.test,ast.Compare):
   c=n.test
   if len(c.ops)==1 and isinstance(c.ops[0],ast.Eq) and expr_eq(c.left,wanted) and isinstance(c.comparators[0],ast.Constant) and c.comparators[0].value==digest:out.append(n)
 ck(len(out)==1,'one live exact hash assertion '+lhs)
 return {'line':out[0].lineno,'assertion':ast.unparse(out[0])}
def unbound_json(x,p=''):
 out=[]
 if isinstance(x,dict):
  for k,v in x.items():out+=unbound_json(v,p+'/'+str(k))
 elif isinstance(x,(list,tuple)):
  for i,v in enumerate(x):out+=unbound_json(v,p+'/'+str(i))
 elif isinstance(x,str) and 'UNBOUND' in x:out.append({'path':p,'value':x})
 return out
def serialize_exact(x,wanted):
 for ensure in (False,True):
  for sort in (False,True):
   b=(json.dumps(x,ensure_ascii=ensure,sort_keys=sort,indent=2)+'\n').encode()
   if b==wanted:return {'ensure_ascii':ensure,'sort_keys':sort,'indent':2,'finalNewline':True}
 raise AssertionError('original JSON exact serialization not qualified')
grant=js(P/'EXACT_DISTINCT_ROOT_R31_CORRECTED_CONTROLS_PEER_GRANT_R1.private.json','9fe291d03d25a9624f6fb3bd0db4fb3146498f070231396538de8df515c93f08',5105)
manifest=js(C/'EXACT_ROOT_R31_CORRECTED_FIFTEEN_CONTROL_MANIFEST_R1.private.json','d90135e0273c5f7ba7d26adb285ba750229d9826238c53e77ed394ceeb3e9cb0',8743)
rootProof=js(C/'proof/COMPLETE_ROOT_R31_CURRENT_DEPENDENCY_CORRECTION_FORWARD_INVERSE_R1.private.json','fff600ebd11cf12b8d3a883157a04f5548eb788616b74366661695d27eca80f6',2129784)
baseline=js(OLD/'safe/INDEPENDENT_COMPLETE_R31_CONTROL_DATA_DEPENDENCY_AND_CONSERVATION_R1.json','a972d908ac693d50436cdfd3e30eb40f2fe9be88d9fb5abeff673a6dd9175e8c',351569)
boundaries=js(OLD/'safe/COMPLETE_TWENTY_EDGE_ROOT_SUCCESSOR_RELOCATION_BOUNDARIES_ADDENDUM_R1.json','4e76f6e8cf94e70c38c8dbc7bde59581a046ff9360bd3e76c177ae3a3fafc402',33325)
oldFinal=js(D/'FINAL_ORIGINAL_CURRENT_R31_SOURCE493_NATIVE633_AUTHOR_HANDOFF_R1.json','46e9c8982b75b8bff9b868c76c5e274a5a2e23a854cb66baa061db3f4965d697',15233)
safeOrigin=json.loads(rowread(oldFinal['safePublicationAllowlist']))
ck(safeOrigin['count']==34 and oldFinal['safePublicationAllowlist']['sha256']=='fc9b0480cc801cecea4b27b2c6d51a5ac8d8659f7d1f100caeee3cf9539b6617','qualified original fc9 safe classification')
oldRows=baseline['original15Frozen']; newRows=manifest['current15Controls']
ck(len(oldRows)==len(newRows)==len(rootProof['successors'])==15,'exact15 controls')
oldB=[rowread(r) for r in oldRows]; newB=[rowread(r) for r in newRows]
ck(sum(map(len,newB))==3114583==manifest['current15Bytes'],'complete15 bytes')
ck(manifest['source']=='da897b349d0caa7dffaf83b5d13ed622edb99caf' and manifest['tree']=='5ba78479e34d9df8c931d7aaf1199434834b2b70','fixed R31 source, not R32')
oldT={i:ast.parse(b.decode(),feature_version=(3,9)) for i,b in enumerate(oldB) if i!=8}
newT={i:ast.parse(b.decode(),feature_version=(3,9)) for i,b in enumerate(newB) if i!=8}
oldEnv={i:environment(t) for i,t in oldT.items()}; env={i:environment(t) for i,t in newT.items()}
whole=[]; functions=[]; totalOps=0
for i,r in enumerate(rootProof['successors']):
 ck(r['index']==i and r['original']==oldRows[i] and r['successor']==newRows[i],'exact inverse row inputs '+str(i))
 if i==8:continue
 w=oldB[i];opproof=[]
 for j,op in enumerate(r['operations']):
  old=op['oldUTF8'].encode();new=op['newUTF8'].encode()
  pp=positions(w,old);ck(len(pp)==op['occurrences'] and pp==op['positionsBefore'],'complete old span positions '+str((i,j)))
  w=w.replace(old,new)
  ap=positions(w,new);ck(len(ap)==op['occurrences'] and ap==op['positionsAfter'],'complete new span positions '+str((i,j)))
  opproof.append({'label':op['label'],'oldBytes':len(old),'newBytes':len(new),'oldSHA256':sha(old),'newSHA256':sha(new),'occurrences':len(pp),'positionsBefore':pp,'positionsAfter':ap,'oldUTF8':op['oldUTF8'] if len(old)<1500 else 'COMPLETE_LITERAL_REFERENCED_BY_FROZEN_fff600_PROOF','newUTF8':op['newUTF8'] if len(new)<1500 else 'COMPLETE_LITERAL_REFERENCED_BY_FROZEN_fff600_PROOF'})
 ck(w==newB[i],'whole forward exact '+str(i))
 for op in reversed(r['operations']):
  old=op['oldUTF8'].encode();new=op['newUTF8'].encode()
  ck(w.count(new)==op['occurrences'],'complete reverse span occurrences')
  w=w.replace(new,old)
 ck(w==oldB[i],'whole inverse exact '+str(i))
 of=[n for n in ast.walk(oldT[i]) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
 nf=[n for n in ast.walk(newT[i]) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
 ck(len(of)==len(nf),'all function declarations retained '+str(i))
 for j,(a,b) in enumerate(zip(of,nf)):
  before=seg(oldB[i],a);after=seg(newB[i],b)
  ck(a.name==b.name and before==after,'whole original function byte exact '+str((i,a.name)))
  functions.append({'controlIndex':i,'ordinal':j,'name':a.name,'bytes':len(before),'sha256':sha(before),'byteExact':True})
 totalOps+=len(r['operations']);whole.append({'index':i,'original':oldRows[i],'successor':newRows[i],'forwardExact':True,'inverseExact':True,'operations':opproof})
ck(totalOps==22 and len(functions)==78,'exact22 operations/all78 functions')
ck([i for i in range(15) if oldB[i]==newB[i]]==[0,2,5],'only0/2/5 whole code bodies unchanged')
ospec=json.loads(oldB[8]);spec=json.loads(newB[8])
jsonKeys={k for k in set(ospec)|set(spec) if ospec.get(k)!=spec.get(k)}
wantedJSON={'runner','sourceStage','stageLauncher','currentStrictSuccessReaderProposal'}
ck(jsonKeys==wantedJSON==set(rootProof['onlyChangedJSONKeys']),'only four current JSON descriptors change')
forward=copy.deepcopy(ospec)
for k in wantedJSON:forward[k]=spec[k]
ck(forward==spec,'whole current JSON forward')
reverse=copy.deepcopy(spec)
for k in wantedJSON:reverse[k]=ospec[k]
ck(reverse==ospec,'whole current JSON inverse')
styles={'original':serialize_exact(reverse,oldB[8]),'successor':serialize_exact(forward,newB[8])}
jsonProof={'index':8,'original':oldRows[8],'successor':newRows[8],'wholeForwardAndInverseExact':True,'serialization':styles,'exactFourDescriptors':[{'key':k,'before':ospec[k],'after':spec[k]} for k in sorted(wantedJSON)]}
# All20 current executable dependencies are resolved from AST/data, never mere hash presence.
edges=[]
def edge(fr,to,role,evidence):
 ck(newRows[fr]['path']!=newRows[to]['path'],'no self selected edge')
 edges.append({'from':fr,'to':to,'role':role,'consumer':newRows[fr],'selectedTarget':newRows[to],'actualStaticBinding':evidence,'verified':True})
for fr,to in [(1,0),(3,2),(7,6),(10,9),(13,12)]:
 ck(str(env[fr]['SCRIPT'])==newRows[to]['path'] and env[fr]['BASE']==pathlib.PurePosixPath(newRows[to]['path']).parent,'actual BASE/SCRIPT current file '+str(fr))
 assertion=actual_hash_assert(newT[fr],'hashlib.sha256(SCRIPT.read_bytes()).hexdigest()',newRows[to]['sha256'])
 edge(fr,to,'selected-executable-path-and-pin',{'path':str(env[fr]['SCRIPT']),**assertion})
remote=env[6]
for var,to in [('runner',4),('spec',8)]:
 ck(remote[var].name==pathlib.PurePosixPath(newRows[to]['path']).name and remote[var].parent==remote['r'],'remote exact basename/current directory '+var)
 assertion=actual_hash_assert(newT[6],'hashlib.sha256('+var+'.read_bytes()).hexdigest()',newRows[to]['sha256'])
 edge(6,to,'remote-'+var+'-assertion',{'remotePathExpression':str(remote[var]),**assertion})
dispatch=assigned(newT[6],'dispatch')
runnerReceipt=ast.literal_eval(literal_field(dispatch,'runnerSHA256'));specReceipt=ast.literal_eval(literal_field(dispatch,'specSHA256'))
ck(runnerReceipt==newRows[4]['sha256'] and specReceipt==newRows[8]['sha256'],'live emitted runner and final spec receipt pins')
ck(expr_eq(literal_field(dispatch,'runner'),ast.parse('str(runner)',mode='eval').body),'emitted actual runner path')
edge(6,8,'remote-emitted-spec-receipt',{'runnerSHA256':runnerReceipt,'specSHA256':specReceipt,'actualRunnerPathExpression':'str(runner)'})
for key,to in [('runner',4),('sourceStage',0),('stageLauncher',1),('currentStrictSuccessReaderProposal',5)]:
 ck(spec[key]==newRows[to],'exact existing current spec descriptor '+key)
 ck(rowread(spec[key])==newB[to],'whole current descriptor target input '+key)
 edge(8,to,'current-spec-descriptor-'+key,spec[key])
controls=ast.literal_eval(assigned(newT[9],'CONTROL_FILES'));oldControls=ast.literal_eval(assigned(oldT[9],'CONTROL_FILES'))
ck(len(controls)==len(oldControls)==21,'materializer21 literal records:18historical+2current+future')
materializerNode=assigned(newT[9],'CONTROL_FILES'); oldMaterializerNode=assigned(oldT[9],'CONTROL_FILES')
history=[]
for i in range(18):
 ck(controls[i]==oldControls[i],'complete historical metadata/base64 row '+str(i))
 oldLiteral=ast.get_source_segment(oldB[9].decode(),oldMaterializerNode.elts[i]).encode()
 newLiteral=ast.get_source_segment(newB[9].decode(),materializerNode.elts[i]).encode()
 ck(oldLiteral==newLiteral,'complete historical original literal bytes '+str(i))
 payload=base64.b64decode(controls[i]['contentBase64'],validate=True)
 ck(info(payload)=={k:controls[i][k] for k in ['bytes','sha256','gitBlob']},'decoded full historical payload '+str(i))
 ck({k:v for k,v in controls[i].items() if k!='contentBase64'}==baseline['materialization']['18HistoricalPayloadsByteExact'][i],'qualified historical metadata identity')
 history.append({'index':i,'metadata':{k:v for k,v in controls[i].items() if k!='contentBase64'},'literalBytes':len(oldLiteral),'literalSHA256':sha(oldLiteral),'wholeDecodedPayloadExact':True})
for rowIndex,to in [(18,4),(19,8)]:
 r=controls[rowIndex];payload=base64.b64decode(r['contentBase64'],validate=True)
 ck(payload==newB[to] and info(payload)=={k:r[k] for k in ['bytes','sha256','gitBlob']},'full embedded current exact '+str(to))
 ck(r['name']==pathlib.PurePosixPath(newRows[to]['path']).name,'current embedded executable name')
 edge(9,to,'complete-current-embedded-body',{'row':rowIndex,**{k:v for k,v in r.items() if k!='contentBase64'}})
ck(controls[20]==oldControls[20]==rootProof['futureNativeGrantRowExact'],'future original grant literal values exact')
ck(ast.get_source_segment(newB[9].decode(),materializerNode.elts[20])==ast.get_source_segment(oldB[9].decode(),oldMaterializerNode.elts[20]),'future grant whole original literal exact')
for to in [4,8]:
 name=pathlib.PurePosixPath(newRows[to]['path']).name
 assertion=actual_hash_assert(newT[12],'r["stagedControls"]['+repr(name)+']["sha256"]',newRows[to]['sha256'])
 edge(12,to,'materialized-current-pin',assertion)
invokers=[]
for fr,targets in [(11,[9,10]),(14,[12,13])]:
 expected=env[fr]['expected'];oldExpected=oldEnv[fr]['expected']
 ck(set(expected)==set(oldExpected),'same invocation current/future pairs')
 ck(all(type(v)is tuple and len(v)==2 for v in expected.values()),'exact original tuple types')
 for to in targets:
  name=pathlib.PurePosixPath(newRows[to]['path']).name
  ck(expected[name]==(newRows[to]['bytes'],newRows[to]['sha256']),'current invocation tuple '+str((fr,to)))
  ck(str(env[fr]['D']/name)==newRows[to]['path'],'current invocation path '+str((fr,to)))
  edge(fr,to,'one-use-invoker-current-path-and-tuple',{'path':str(env[fr]['D']/name),'tuple':expected[name],'containerType':'tuple'})
 future={k:v for k,v in expected.items() if k not in {pathlib.PurePosixPath(newRows[t]['path']).name for t in targets}}
 ck(all(v==oldExpected[k] and all(isinstance(x,str) and x.startswith('UNBOUND') for x in v) for k,v in future.items()),'future invocation pairs remain UNBOUND')
 calls=[n for n in ast.walk(newT[fr]) if isinstance(n,ast.Call) and ast.unparse(n.func)=='os.execv']
 ck(len(calls)==1,'one original actual invoker execv site')
 argv=evaluate(calls[0].args[1],env[fr])
 ck(argv[0]=='/usr/bin/python3' and argv[1]==newRows[targets[1]]['path'],'actual selected outer invoked by unchanged original os.execv')
 invokers.append({'index':fr,'currentTargets':targets,'futurePairs':future,'actualExecutionTarget':argv[1],'oneUseOriginalBodyPreserved':True})
ck(len(edges)==20,'complete20 selected dependency edges')
ck([(e['from'],e['to'],e['role']) for e in edges]==[(e['from'],e['to'],e['role']) for e in rootProof['all20SelectedCurrentEdges']],'same complete20 graph with independently resolved inputs')
# The only numeric/runtime description changes are the agreed F4/F5 top-level statements.
beforeGuards=[]
for n in ast.walk(newT[4]):
 if isinstance(n,ast.Assert) and isinstance(n.test,ast.Compare) and ast.unparse(n.test.left)=='len(before)':
  c=n.test;value=evaluate(c.comparators[0].args[0],{}) if isinstance(c.comparators[0],ast.Call) and ast.unparse(c.comparators[0].func)=='int' else None
  beforeGuards.append({'line':n.lineno,'value':value,'statement':ast.unparse(n)})
ck(len(beforeGuards)==1 and beforeGuards[0]['value']=='493','F4 actual len(before) current493')
newNote=rootProof['successors'][4]['operations'][1]['newUTF8'];noteMatches=[]
for n in ast.walk(newT[4]):
 if isinstance(n,ast.Dict):
  for k,v in zip(n.keys,n.values):
   if isinstance(k,ast.Constant) and k.value=='dispatchNote' and isinstance(v,ast.Constant):noteMatches.append(v.value)
ck(newNote in noteMatches and newNote.count('633')==2 and '51 full' in newNote and 'All150' in newNote and 'all779' in newNote,'F5 actual current emitted receipt description')
# Preserve every dynamic grant/host/parent/read closure binding without executing it.
futureProof=[]
for i in oldT:
 oldL=collections.Counter(n.value for n in ast.walk(oldT[i]) if isinstance(n,ast.Constant) and isinstance(n.value,str) and 'UNBOUND' in n.value)
 newL=collections.Counter(n.value for n in ast.walk(newT[i]) if isinstance(n,ast.Constant) and isinstance(n.value,str) and 'UNBOUND' in n.value)
 ck(oldL==newL,'all original Python UNBOUND string values unchanged '+str(i))
 futureProof.append({'controlIndex':i,'distinctUnboundLiterals':len(newL),'totalUnboundLiteralOccurrences':sum(newL.values()),'exactOriginalValues':True})
ck(unbound_json(spec)==unbound_json(ospec),'all JSON future values and paths unchanged')
ck(spec['executionAllowed'] is False and manifest['futureBindings']=='ALL_UNBOUND','no execution authority bound')
for caps in baseline['originalOutputCapsExact']:
 i=caps['controlIndex']
 for line in caps['originalExactBoundLines']:
  ck(line.encode() in oldB[i] and line.encode() in newB[i],'exact original output bound '+str(i))
# Read the frozen maps and descriptors; reuse prior full source/fixture semantics and actual R31 custody.
cohort=json.loads(rowread(manifest['sourceCohort'])); methods=json.loads(rowread(manifest['methodMap']))
ck(cohort['totalInputs']==493 and len(cohort['trackedInputs'])==493 and sum(x['bytes'] for x in cohort['trackedInputs'])==7542211,'current493 full cohort')
ck(cohort['packageInputs']==343 and cohort['appGrammarInputs']==150,'current343/150 source split')
ck(len(spec['expectedMethods'])==len(set(spec['expectedMethods']))==633 and spec['expectedMethods']==methods['expectedMethods'],'all exact633 selected method identities')
ck(len({x.split('.')[0] for x in spec['expectedMethods']})==51 and len(spec['sourceClasses'])==51 and spec['sourceClasses']==methods['classNames'] and set(spec['sourceClasses'])=={x.split('.')[0] for x in spec['expectedMethods']},'51 exact original selected class names')
ck(spec['sourceCount']==493 and spec['sourceBytes']==7542211 and spec['packageFiles']==343 and len(spec['grammar'])==150,'native spec exact source cardinalities')
ck(spec['dependencyFiles']==417 and spec['supplementalContracts']==26,'original417 dependencies and26 current contracts')
ck(spec['source']==manifest['source'] and spec['tree']==manifest['tree'],'current source identity fixed')
for i in [0,9]:
 cfg=env[i]['CFG'];oldcfg=oldEnv[i]['CFG']
 ck(cfg==oldcfg and cfg['source']==manifest['source'] and len(cfg['trackedInputs'])==493 and len(cfg['apps'])==150 and len(cfg['contracts'])==26,'unchanged complete current source/materializer CFG '+str(i))
 ck(cfg['gitOnlyMapSHA256']==manifest['sourceCohort']['sha256'],'actual source map digest '+str(i))
 ck(cfg['sourceBudget']==67108864 and cfg['memoryBudget']==268435456,'original finite source budgets unchanged')
currentDescriptors=[]
for r in baseline['specCurrentDescriptorFullReadbacks']:
 k=r['key'];ck(spec[k]==ospec[k]==r['descriptor'],'unchanged selected current data descriptor '+k)
 rowread(spec[k]);currentDescriptors.append({'key':k,**spec[k],'wholeTargetBytesVerified':True})
retained=[]
for label,key in [('original40','original40'),('originalR30fifteen','priorR30All15')]:
 for r in baseline[key]:
  rowread(r);retained.append({'group':label,**r,'fullBodyHashStable':True})
helperProof=[]
helperHashes=baseline['materialization']['copiedOriginalHelperProofHashes']
helperBindings=env[9]['MAC2_SOURCE_BINDINGS']
ck(helperBindings==oldEnv[9]['MAC2_SOURCE_BINDINGS'],'complete original helper/parent custody bindings unchanged')
cc=next(n for n in ast.walk(newT[9]) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='controlCopies' for x in n.targets))
ck(isinstance(cc.value,ast.List) and len(cc.value.elts)==1 and ast.literal_eval(cc.value.elts[0].elts[2])==helperHashes[0],'actual original helper copy tuple pin')
helperAssert=actual_hash_assert(newT[9],'hashlib.sha256(helper.read_bytes()).hexdigest()',helperHashes[0])
loops=[n for n in ast.walk(newT[9]) if isinstance(n,ast.For) and isinstance(n.target,ast.Tuple) and [x.id for x in n.target.elts if isinstance(x,ast.Name)]==['name','sha'] and isinstance(n.iter,ast.List)]
proofPairs=next(ast.literal_eval(n.iter) for n in loops if len(n.iter.elts)==3)
ck([h for name,h in proofPairs]==helperHashes[1:],'actual three original canonical proof copy pins')
oldLoop=next(n for n in ast.walk(oldT[9]) if isinstance(n,ast.For) and isinstance(n.target,ast.Tuple) and [x.id for x in n.target.elts if isinstance(x,ast.Name)]==['sourcePath','target','sha'])
newLoop=next(n for n in ast.walk(newT[9]) if isinstance(n,ast.For) and isinstance(n.target,ast.Tuple) and [x.id for x in n.target.elts if isinstance(x,ast.Name)]==['sourcePath','target','sha'])
ck(seg(oldB[9],oldLoop)==seg(newB[9],newLoop),'whole original helper/proof guarded copying loop byte exact')
helperProof.append({'name':'canonical-phase-accounting-r2.py','original':helperBindings['helper'],'sha256':helperHashes[0],'actualGuard':helperAssert,'copyingLoopSHA256':sha(seg(newB[9],newLoop)),'qualification':'Same original pinned helper and whole guard/copy body; fresh actual Mac2 replica custody remains UNBOUND, no physical helper body read claimed here.'})
for name,h in proofPairs:
 helperProof.append({'name':name,'sha256':h,'originalDirectory':helperBindings['canonicalProofs']['originalDirectory'],'replicaDirectory':helperBindings['canonicalProofs']['replicaDirectory'],'copyingLoopSHA256':sha(seg(newB[9],newLoop)),'qualification':'Same original exact copy tuple and whole guard/copy body; actual future Mac2 proof bytes remain separately gated, not read by this source peer.'})
# New code is classified by the already-qualified fc9 original code provenance and exact non-secret delta.
allowed={r['path']:r for r in safeOrigin['files']};classification=[]
for i in range(15):
 ck(oldRows[i]['path'] in allowed and all(allowed[oldRows[i]['path']][k]==oldRows[i][k] for k in ['bytes','sha256','gitBlob']),'original selected control was classified fc9-safe '+str(i))
 classification.append({'index':i,'original':oldRows[i],'successor':newRows[i],'originalSafePublicationName':allowed[oldRows[i]['path']]['publicationName'],'provenanceSHA256':'fc9b0480cc801cecea4b27b2c6d51a5ac8d8659f7d1f100caeee3cf9539b6617','classification':'publishable source-only control body after separate Root publication grant; unchanged qualified historical payloads; only current paths, pins, counts and four descriptors differ','runtime':'UNBOUND_NOT_RUN'})
for p,d in list(seen.items()):
 b=pathlib.Path(p).read_bytes();ck(info(b)==d,'stable whole input at completion '+p)
proof={'schema':'independent-complete-Root-R31-corrected-control-source-peer-v1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'verdict':'CORRECTED_CONTROL_SOURCE_CLEAR_ALL_RUNTIME_BINDINGS_UNBOUND','reviewer':{'agent':'agent-30674a23edc04dc3b3771c6d255c64dd','run':'chat-b7578f4c020e43849da5337f9fd906ab'},'grantSHA256':'9fe291d03d25a9624f6fb3bd0db4fb3146498f070231396538de8df515c93f08','exactManifest':{'path':str(C/'EXACT_ROOT_R31_CORRECTED_FIFTEEN_CONTROL_MANIFEST_R1.private.json'),**seen[str(C/'EXACT_ROOT_R31_CORRECTED_FIFTEEN_CONTROL_MANIFEST_R1.private.json')]},'qualifiedOriginalBaselineSHA256':'a972d908ac693d50436cdfd3e30eb40f2fe9be88d9fb5abeff673a6dd9175e8c','wholeRootInverseReference':{'path':str(C/'proof/COMPLETE_ROOT_R31_CURRENT_DEPENDENCY_CORRECTION_FORWARD_INVERSE_R1.private.json'),**seen[str(C/'proof/COMPLETE_ROOT_R31_CURRENT_DEPENDENCY_CORRECTION_FORWARD_INVERSE_R1.private.json')]},'fixedSource':{'commit':manifest['source'],'tree':manifest['tree'],'sourceInputs':493,'sourceBytes':7542211,'packageInputs':343,'appGrammar':150,'selectedNativeMethods':633,'selectedNativeClasses':51,'publishedCore623PlusOriginalExcerptFind10':True,'App779And35Fixtures':'NOT_RUN','currentContracts':26,'dependencyFiles':417,'strictFiles':172,'strictNodesWithRoot':173,'materializedFiles':25,'materializedNodes':28},'selected15':newRows,'selected15Bytes':3114583,'wholeForwardAndReverseRows':whole,'wholeJSONForwardAndReverse':jsonProof,'pythonOperationCount':22,'JSONDescriptorCount':4,'functionConservation':functions,'functionCount':78,'wholeUnchangedIndices':[0,2,5],'actual20DependencyEdges':edges,'historical18FullLiteralAndDecodedBodyConservation':history,'fourOriginalHelperProofs':helperProof,'futureGrantLiteral':controls[20],'futureUNBOUNDPython':futureProof,'futureUNBOUNDJSON':unbound_json(spec),'oneUseInvokerTupleAndCurrentExecutionTargets':invokers,'F1ToF5':{'F1':'Final spec d218 and runner4ec pins match actual remote assertions and emitted receipt.','F2':'Source outer1 SCRIPT resolves to exact existing selected0, with full hash assertion.','F3':'Source terminal outer3 SCRIPT resolves to exact existing selected2, with full hash assertion.','F4':beforeGuards,'F5':newNote},'selectedCurrentDataDescriptors':currentDescriptors,'sourceAndMethodMap':{'cohort':manifest['sourceCohort'],'methods':manifest['methodMap'],'sameActualR31Bodies':True,'noFixtureOrMethodDefinitionChanged':True},'outputCaps':baseline['originalOutputCapsExact'],'readerOutputFitQualification':'Original4MiB materializer-reader stdout ceiling is unchanged. A future actual bound result must fit; no current runtime fit is inferred.','retainedHistoricalBodies':retained,'selectedControlSafeClassification':classification,'privateExclusions':['fresh Asana/Git/HB/server raw authority','original author consent raw message','actual peer claim and heartbeat','raw private runtime/foreign lease/credential payloads'],'inputStableCount':len(seen),'allInputsStableBeforeAfter':True,'fullInputDescriptors':[{'path':p,**d} for p,d in sorted(seen.items())],'checkCount':checks,'actualExecution':'Only this own static byte/AST/JSON checker; no original import/controller/dry-run/NO_DISPATCH/Swift/Mac/Native/CI/Git/Asana/product mutation.','historicalDisposition':'Original46e9 selected15 remain immutable SOURCE_BLOCKED; corrected Root source is a new exact tuple.','futureR32Boundary':'No coverage of R32 Source495 / Native653, no source or runtime retarget.','findings':[],'runtime':'ALL_NOT_RUN; all future grants/host/parent/custody/reader R/H remain UNBOUND.'}
out=E/'safe/INDEPENDENT_COMPLETE_ROOT_R31_CORRECTED_CONTROL_SOURCE_PROOF_R3.json'
out.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'verdict':proof['verdict'],'checks':checks,'proof':str(out),**info(out.read_bytes()),'controls':15,'bytes':3114583,'functions':78,'edges':20,'ops':22,'JSONdescriptors':4,'inputStableCount':len(seen)}))
