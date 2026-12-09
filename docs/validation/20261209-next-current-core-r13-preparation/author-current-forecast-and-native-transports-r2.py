"""Source-only author. Reads originals and writes one isolated unbound current forecast.
It never imports or executes an original controller, contacts a Mac, binds a grant,
changes a live lease, or changes product, fixture, package, SDK, or policy bytes.
"""
import ast,copy,datetime,hashlib,json,pathlib,resource
resource.setrlimit(resource.RLIMIT_AS,(128*1024**2,128*1024**2))
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'native-capacity-evidence-r3/current-core-original-native-successor-r1'
BASE=D/'cohort-base'
OUT=D/'current-forecast-r1'
R=B/'root-research-study-original-core112-preparation-r1/source-correction-r1'
SOURCE='45c5465f0ff3292ab1e3f5aaab100981d2825133'
TASK='1221310996515406'
MANIFEST=D/'CURRENT_PHASE_FORECAST_INPUT_R1.json'
assert MANIFEST.is_file()
assert not OUT.exists(), 'One immutable output only; preserve any prior diagnostics and output'
def sha(b):return hashlib.sha256(b).hexdigest()
def desc(p):
 b=p.read_bytes()
 return {'path':str(p),'bytes':len(b),'sha256':sha(b)}
def json_bytes(x):return (json.dumps(x,indent=2,sort_keys=True)+'\n').encode()
def read(p,expected=None):
 b=p.read_bytes()
 if expected:assert sha(b)==expected,(str(p),sha(b),expected)
 return b
def assign(s,name):
 matches=[n for n in ast.walk(ast.parse(s)) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
 assert len(matches)==1,(name,len(matches))
 return matches[0]
def functions(s):
 return [(n.name,ast.get_source_segment(s,n)) for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
def ast_without_assignment(s,name):
 t=ast.parse(s)
 class Remove(ast.NodeTransformer):
  def visit_Assign(self,n):
   if any(isinstance(z,ast.Name) and z.id==name for z in n.targets):return ast.Pass()
   return self.generic_visit(n)
 return ast.dump(Remove().visit(t),include_attributes=False)
def replace(s,old,new,count):
 assert old!=new and s.count(old)==count,('replace-count',old[:150],s.count(old),count)
 return s.replace(old,new),{'old':old,'new':new,'count':count}
chains=[]
def derivative(original_path,new_relative,replacements,expected_sha,function_count):
 original=read(original_path,expected_sha).decode()
 out=original;ops=[]
 for old,new,count in replacements:
  out,op=replace(out,old,new,count);ops.append(op)
 reverse=out
 for op in reversed(ops):
  assert reverse.count(op['new'])==op['count'],('inverse-count',new_relative,op['new'][:120])
  reverse=reverse.replace(op['new'],op['old'])
 assert reverse.encode()==original.encode()
 ast.parse(out)
 assert functions(out)==functions(original)
 assert len(functions(out))==function_count,(new_relative,len(functions(out)))
 p=OUT/new_relative
 files[new_relative]=out.encode()
 chains.append({'original':desc(original_path),'output':{'path':str(p),'bytes':len(out.encode()),'sha256':sha(out.encode())},
  'operations':ops,'wholeForwardExact':True,'wholeInverseExact':True,'functionsIncludingNested':function_count,'everyFunctionBodyByteExact':True})
 return out
manifestRaw=read(MANIFEST);manifest=json.loads(manifestRaw)
assert manifest['source']==SOURCE and manifest['grantBound'] is False and manifest['MacCalls']==0
sourceRows=manifest['sourceRows'];nativeRows=manifest['nativeRows']
assert all(isinstance(r['disk'],int) and r['disk']>=0 and isinstance(r['memory'],int) and r['memory']>=0 for r in sourceRows+nativeRows)
assert len({r['agent_id'] for r in sourceRows})==len(sourceRows)
assert len({r['agent_id'] for r in nativeRows})==len(nativeRows)
approved={}
for row in manifest['qualifiedEndedPhases']:
 assert row['commitment'] not in approved
 approved[row['commitment']]=row
 for proof in row['RootProofs']:
  p=pathlib.Path(proof['path']);b=read(p,proof['sha256'])
  assert len(b)==proof['bytes']
assert set(approved).isdisjoint(x['commitment'] for x in manifest['heldPhaseComponents'] if x.get('commitment'))
assert manifest['RootUnknownRAMCushionsBytes']=={'GSD':1073741824,'LorvexNative':1073741824}
protectedPaths=[p for p in BASE.rglob('*') if p.is_file()]
protectedPaths += [R/'native/native-spec-research-study-core112-cold-r1.json',
 R/'native-transport/launch-research-study-core112-native-r1.py',
 R/'native-transport/research-study-core112-native-remote-dispatch-r1.py']
protected={str(p):desc(p) for p in protectedPaths}
files={}
sp=BASE/'source-stage/source-full-package-freeze-core400-r13-r1.py';s=read(sp,'bd08a2f11bd40dc41264d4ef8f3f1f13eb7b9c0b540b7e6c8f5f54417beec2ca').decode()
sn=assign(s,'peers');oldSourceRows=ast.literal_eval(sn.value)
assert sourceRows[:4]==oldSourceRows[:4]
sourceOld=ast.get_source_segment(s,sn.value);sourceNew=repr(sourceRows)
sourceOut=derivative(sp,'source-stage/source-full-package-freeze-core400-r13-r1.py',[(sourceOld,sourceNew,1)],
 'bd08a2f11bd40dc41264d4ef8f3f1f13eb7b9c0b540b7e6c8f5f54417beec2ca',8)
assert ast_without_assignment(sourceOut,'peers')==ast_without_assignment(s,'peers')
cfg=json.loads(ast.literal_eval(assign(s,'CFG').value.args[0]))
newCfg=json.loads(ast.literal_eval(assign(sourceOut,'CFG').value.args[0]))
assert newCfg==cfg and len(cfg['trackedInputs'])==405 and len(cfg['apps'])==79
assert len(cfg['contracts'])==len(cfg['expected'])==26 and cfg['source']==SOURCE
assert cfg['sourceBudget']==64*1024**2 and cfg['memoryBudget']==256*1024**2
assert cfg['allocationSHA']=='UNBOUND_ORIGINAL_CURRENT_CORE400_R13_SOURCE_STAGE_GRANT_R1'
lp=BASE/'source-stage/launch-source-full-package-freeze-core400-r13-r1.py'
sourceLauncher=derivative(lp,'source-stage/launch-source-full-package-freeze-core400-r13-r1.py',
 [(str(BASE/'source-stage'),str(OUT/'source-stage'),1),
  ('bd08a2f11bd40dc41264d4ef8f3f1f13eb7b9c0b540b7e6c8f5f54417beec2ca',sha(sourceOut.encode()),1)],
 '69f95b3974982377c5aa17030b8e870f676e953e923a5620839299496eb484f9',4)
np=BASE/'native/run-current-core400-r13-mac1-cold-r1.py';nativeOriginal=read(np,'77fcfc45f0fda90aef127164b5122bf1451d8d1e357a65127ebe78be48413a76').decode()
ann=assign(nativeOriginal,'announced')
assert isinstance(ann.value,ast.List)
first4=[ast.get_source_segment(nativeOriginal,n) for n in ann.value.elts[:4]]
for row,n in zip(nativeRows[:4],ann.value.elts[:4]):
 d={ast.literal_eval(k):v for k,v in zip(n.keys,n.values)}
 assert row['owner']==ast.literal_eval(d['owner']) and row['disk']==ast.literal_eval(d['disk']) and row['memory']==ast.literal_eval(d['memory']) and row['processes']==ast.literal_eval(d['processes'])
 assert d['matches'].func.id=='peer_matches' and ast.literal_eval(d['matches'].args[0])==row['agent_id']
newEntries=list(first4)
for row in nativeRows[4:]:
 assert row['processes']==4
 q={k:row[k] for k in ['owner','disk','memory','processes']}
 newEntries.append(repr(q)[:-1]+', "matches":peer_matches('+repr(row['agent_id'])+')}')
nativeNew='[\n '+',\n '.join(newEntries)+'\n]'
nativeOut=derivative(np,'native/run-current-core400-r13-mac1-cold-r1.py',
 [(ast.get_source_segment(nativeOriginal,ann.value),nativeNew,1)],
 '77fcfc45f0fda90aef127164b5122bf1451d8d1e357a65127ebe78be48413a76',35)
assert ast_without_assignment(nativeOut,'announced')==ast_without_assignment(nativeOriginal,'announced')
assert len(functions(nativeOut))==35
catalogPath=BASE/'CURRENT_SOURCE_COHORT_R13.json'
catalog=json.loads(read(catalogPath,'32f96569c1d780c4f363fe8f676a18a806dca5bc2d65691a613ad24ebbc29fa7'))
assert (catalog['source'],catalog['selectedMethods'],catalog['classes'],catalog['totalInputs'],catalog['packageInputs'],catalog['appGrammarInputs'],catalog['sourceBytes'])==(SOURCE,400,37,405,326,79,5616978)
assert all(set(row)=={'path','bytes','mode','gitBlob'} for row in catalog['trackedInputs'])
assert all(set(row)=={'path','bytes','mode','oid'} for row in cfg['trackedInputs'])
catalogInputMap={row['path']:(row['bytes'],row['mode'],row['gitBlob']) for row in catalog['trackedInputs']}
controllerInputMap={row['path']:(row['bytes'],row['mode'],row['oid']) for row in cfg['trackedInputs']}
assert len(catalogInputMap)==len(controllerInputMap)==405
assert catalogInputMap==controllerInputMap, 'Exact case-sensitive path/bytes/mode/Git identity; catalog order and Git field names differ'
assert sum(row[0] for row in catalogInputMap.values())==5616978
testFiles=ast.literal_eval(assign(nativeOut,'testFiles').value)
assert testFiles==[(r['className'],r['path'].removeprefix('Modules/PinkhaKit/'),r['methodCount']) for r in catalog['catalog']]
methods=sorted(r['className']+'.'+m for r in catalog['catalog'] for m in r['methods'])
assert len(methods)==len(set(methods))==400
classes=[r['className'] for r in catalog['catalog']]
cmd=assign(nativeOut,'cmd').value
filterValue=ast.literal_eval(cmd.elts[-1])
assert filterValue==r'\b(?:'+'|'.join(classes)+r')\b'
bindings=ast.literal_eval(assign(nativeOut,'SOURCE_STAGE_BINDINGS').value)
assert sum(str(v).count('UNBOUND') for v in bindings.values())==9
scope={
 'schema':'pinkha.current400-original26-contract-bindings/1','source':SOURCE,
 'historicalOriginalContracts':cfg['contracts'],'currentExpected':cfg['expected'],
 'historicalOriginalContractsCount':26,'currentExpectedCount':26,
 'sourceOrFixtureMutation':False,'appGrammar':cfg['apps'],
 'fourChangedExpectedBodiesAlreadyDeliveredAndRootReviewed':True
}
files['CURRENT_ORIGINAL_26_SCOPE_AND_CONTRACTS_R1.json']=json_bytes(scope)
def output_desc(rel):
 b=files[rel];return {'path':str(OUT/rel),'bytes':len(b),'sha256':sha(b)}
oldSpecPath=R/'native/native-spec-research-study-core112-cold-r1.json'
oldSpecRaw=read(oldSpecPath,'9a06d6a5d2d1ae80102d1c1e6ca05e3b9efa13dac0a35931cfd6f915a8659c4f')
oldSpec=json.loads(oldSpecRaw)
assert json_bytes(oldSpec)==oldSpecRaw
spec=copy.deepcopy(oldSpec)
updates={
 'schema':'pinkha.original-current-core400-r13-source-native-proposal/1',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'source':SOURCE,'sourceCount':405,'sourceBytes':5616978,'packageFiles':326,
 'sourceClasses':classes,'expectedMethods':methods,'grammar':cfg['apps'],
 'currentFullPackageMap':desc(catalogPath),
 'currentScopeAndContracts':output_desc('CURRENT_ORIGINAL_26_SCOPE_AND_CONTRACTS_R1.json'),
 'currentMethodMap':desc(catalogPath),
 'historicalCore112Specification':desc(oldSpecPath),
 'currentForecast':desc(MANIFEST),
 'preparedBy':{'agent_id':'agent-0db136745c644c7385a477fb533ca4a9','run':'chat-cafe66b7766647a3a98bc61fd1bfee0d','Mac':0,'Native':0},
 'runner':output_desc('native/run-current-core400-r13-mac1-cold-r1.py'),
 'sourceStage':output_desc('source-stage/source-full-package-freeze-core400-r13-r1.py'),
 'stageLauncher':output_desc('source-stage/launch-source-full-package-freeze-core400-r13-r1.py'),
 'actualSourceStage':bindings,
 'newNativeRoot':'/Users/m1/builds/pinkha-next-255b921a/current-core400-r13-native',
 'newEvidence':'/Users/m1/builds/pinkha-next-255b921a/current-core400-r13-native/mac1-current-core400-r13-cold-r1',
 'workspace':'/Users/m1/builds/pinkha-next-255b921a/current-core400-r13',
 'task':TASK,'nativeFilter':filterValue,
 'nativeAcceptancePredicate':'Original exit0 plus exact complete started and passed counters plus exact Executed400/0failure summary; no missed methods or skips admitted. All original112 methods remain included unchanged.',
 'orderedNext':oldSpec['orderedNext'][:-1]+['Separate one-use original Core400 native grant and actual result qualification'],
 'currentCohortBoundary':'Frozen45c: 400 original methods/37 complete fixtures, whole326-file Package and79 App/fixture grammar inputs. All26 historical contracts and all original strict assertions remain. Grammar is not typecheck or App/runtime/device/TestFlight acceptance.',
 'sourceStageGrant':'UNBOUND','nativeGrant':'UNBOUND','independentPeer':'PENDING'
}
for k,v in updates.items():spec[k]=v
assert set(oldSpec['expectedMethods']).issubset(methods)
for k in oldSpec:
 if k not in updates:assert spec[k]==oldSpec[k],k
assert spec['historicalOriginalSpecification']==oldSpec['historicalOriginalSpecification']
assert spec['originalLimits']==oldSpec['originalLimits']
assert spec['originalMethodMap']==oldSpec['originalMethodMap']
assert spec['executionAllowed'] is False and spec['nativeFutureCurrentlyAllocatedMiB']==[0,0]
specOps=[{'key':k,'existed':k in oldSpec,'before':oldSpec.get(k),'after':spec[k]} for k in sorted(updates) if k not in oldSpec or spec[k]!=oldSpec[k]]
inverse=copy.deepcopy(spec)
for op in reversed(specOps):
 if op['existed']:inverse[op['key']]=op['before']
 else:del inverse[op['key']]
assert json_bytes(inverse)==oldSpecRaw
specRel='native/native-spec-current-core400-r13-cold-r1.json'
files[specRel]=json_bytes(spec)
chains.append({'original':desc(oldSpecPath),'output':output_desc(specRel),'fieldOperations':specOps,
 'wholeForwardExact':True,'wholeInverseExact':True,'allHistoricalOriginal114FieldsUnchanged':len(spec['historicalOriginalSpecification'])==114,
 'allOriginalLimitsAndSDKAndRolesUnchanged':True})
dp=R/'native-transport/research-study-core112-native-remote-dispatch-r1.py'
dpOriginal=read(dp,'18bf5ae0e7ec2a6e1930d174ce9cd96dc8e5856316050bb0bb5abc4f28e9e764').decode()
dispatcher=derivative(dp,'native-transport/current-core400-r13-native-remote-dispatch-r1.py',[
 ('UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_NATIVE_GRANT','UNBOUND_ORIGINAL_CURRENT_CORE400_R13_NATIVE_GRANT_R1',1),
 ('research-study-core112','current-core400-r13',dpOriginal.count('research-study-core112')),
 ('8f9a623294a98d8f1779e1c0ba721e0eebd84651',SOURCE,1),
 ('c022d08af5e20a6486c4c51131e6c5b8b2f6e07f26a409decb8f876c611de761',sha(nativeOut.encode()),2),
 ('9a06d6a5d2d1ae80102d1c1e6ca05e3b9efa13dac0a35931cfd6f915a8659c4f',sha(files[specRel]),2)],
 '18bf5ae0e7ec2a6e1930d174ce9cd96dc8e5856316050bb0bb5abc4f28e9e764',0)
tp=R/'native-transport/launch-research-study-core112-native-r1.py';tpOriginal=read(tp,'828d308fe24b49d604e94976f601d361cf8365d7d50104e5e71a01b67db8747a').decode()
nativeTransport=derivative(tp,'native-transport/launch-current-core400-r13-native-r1.py',[
 ('UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_NATIVE_GRANT','UNBOUND_ORIGINAL_CURRENT_CORE400_R13_NATIVE_GRANT_R1',1),
 (str(R/'native-transport'),str(OUT/'native-transport'),1),
 ('research-study-core112','current-core400-r13',tpOriginal.count('research-study-core112')),
 ('18bf5ae0e7ec2a6e1930d174ce9cd96dc8e5856316050bb0bb5abc4f28e9e764',sha(dispatcher.encode()),1),
 ('8f9a623294a98d8f1779e1c0ba721e0eebd84651',SOURCE,1)],
 '828d308fe24b49d604e94976f601d361cf8365d7d50104e5e71a01b67db8747a',4)
assert '"StrictHostKeyChecking=yes"' in nativeTransport
assert 'p.wait(timeout=1500)' in nativeTransport and 'signal.alarm(1530)' in nativeTransport
assert 'remotePhaseClosure' in nativeTransport and 'PENDING_INDEPENDENT_READBACK' in nativeTransport
assert sourceLauncher.count('p.wait(timeout=180)')==1 and sourceLauncher.count('signal.alarm(210)')==1
proof={
 'schema':'pinkha.current400-forecast-and-original-native-transport-whole-inverses/1',
 'source':SOURCE,'sourceTree':catalog['tree'],'preparerAgent':'agent-0db136745c644c7385a477fb533ca4a9',
 'preparerRun':'chat-cafe66b7766647a3a98bc61fd1bfee0d','sourceOnly':True,
 'grantBound':False,'MacCalls':0,'NativeCalls':0,'SwiftCalls':0,
 'forecastManifest':desc(MANIFEST),'changes':chains,
 'sourceFunctionsByteExact':8,'sourceLauncherFunctionsByteExact':4,'nativeFunctionsIncludingNestedByteExact':35,
 'nativeDispatcherFunctions':0,'nativeTransportFunctionsByteExact':4,
 'sourceCFGAndBodyAndRolesExact':True,'nativeAllOtherASTExact':True,
 'cohort':{'source':SOURCE,'methods':400,'classes':37,'PackageInputs':326,'grammarInputs':79,'allInputs':405,'bytes':5616978,'historicalContracts':26},
 'sourceTerminalUnmodified':[
 desc(BASE/'source-terminal/source-independent-read-core400-r13-r1.py'),
 desc(BASE/'source-terminal/launch-source-independent-read-core400-r13-r1.py')],
 'sourceAndNativeCapsAndOSMarginsUnchanged':True,'allOriginalAssertionsAndMethodCountersUnchanged':True,
 'allProtectedOriginalsBefore':list(protected.values()),
 'noNewCanonicalLeaseException':True,'noOwnerWideRelease':True,
 'actualMacAdmission':'NOT_PERFORMED','sourcePreparation':'NOT_RUN','nativeAcceptance':'NOT_RUN',
 'nextOperator':'Root only, after independent review, fresh current authority/resource admission, and separately bound one-use grants.'
}
for p in protectedPaths:assert desc(p)==protected[str(p)],str(p)
proof['allProtectedOriginalsAfter']=[desc(p) for p in protectedPaths]
proof['allProtectedOriginalsByteExact']=True
files['WHOLE_CURRENT_FORECAST_AND_TRANSPORT_INVERSE_R1.json']=json_bytes(proof)
files['CURRENT_PHASE_FORECAST_INPUT_R1.json']=manifestRaw
rootReview=B/'root-current-core400-controls-review-r3/ROOT_CURRENT_CORE400_ORIGINAL_CONTROLS_REVIEW_R3.json'
files['ROOT_CURRENT_CORE400_ORIGINAL_CONTROLS_REVIEW_R3.json']=read(rootReview,'10125c5419d41a3598a258f57a4f4af88df97c70b480913386ae74bda8784bc1')
files['PUBLIC_COMPLETE_COHORT_READBACK_R1.json']=read(D/'PUBLIC_COMPLETE_COHORT_READBACK_R1.json','de6083a58f109f7141e2295ca3d71db6b3c58e75d20b75116b1e803712cfd519')
assert not OUT.exists()
OUT.mkdir()
for rel,b in files.items():
 p=OUT/rel;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 assert p.read_bytes()==b
for p in protectedPaths:assert desc(p)==protected[str(p)],str(p)
receipt={
 'schema':'pinkha.current400-current-forecast-author-actual/1',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':SOURCE,
 'actualAuthorExitChecks':'ALL_ASSERTIONS_COMPLETED','sourceOnly':True,'grantBound':False,
 'MacCalls':0,'NativeCalls':0,'SwiftCalls':0,'files':[desc(OUT/rel) for rel in files],
 'wholeInverseChains':len(chains),'originalControllersExecuted':False,
 'sourceOperatorAfterBinding':['sudo','-n','python3',str(OUT/'source-stage/launch-source-full-package-freeze-core400-r13-r1.py')],
 'sourceOperatorCommandIsNotCurrentPermission':True,
 'nativeOperatorAfterSeparateSourceSuccessClosureAndGrant':['sudo','-n','python3',str(OUT/'native-transport/launch-current-core400-r13-native-r1.py')],
 'nativeOriginalRemoteDispatcherRequiresRootStagedExactRunnerAndSpec':True
}
p=OUT/'ACTUAL_CURRENT_FORECAST_AUTHOR_RECEIPT_R1.json'
with p.open('xb') as f:f.write(json_bytes(receipt))
print(json.dumps({'receipt':desc(p),'fileCount':len(files)+1,'allFileBytes':sum(len(b) for b in files.values())+p.stat().st_size,'sourceController':output_desc('source-stage/source-full-package-freeze-core400-r13-r1.py'),'sourceLauncher':output_desc('source-stage/launch-source-full-package-freeze-core400-r13-r1.py'),'nativeController':output_desc('native/run-current-core400-r13-mac1-cold-r1.py'),'nativeSpec':output_desc(specRel),'inverse':output_desc('WHOLE_CURRENT_FORECAST_AND_TRANSPORT_INVERSE_R1.json'),'MacCalls':0,'NativeCalls':0}))
