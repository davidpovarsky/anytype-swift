from pathlib import Path
import ast,collections,copy,datetime,hashlib,json,re,time
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'research-core471-source158-control-peer-r1'
D=B/'native-capacity-evidence-r3/current-core-original-native-successor-r1/current-core400-repair-successor-r1/current-core471-r20-source158-proposal-r1'
R=D.parent/'current-core458-r19-original-source-proposal-r1/current-source151-successor-r2'
started=time.monotonic()
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def desc(p):
 b=Path(p).read_bytes()
 return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlob':blob(b)}
def read(d):
 p=Path(d['path']); b=p.read_bytes()
 assert len(b)==d['bytes'] and sha(b)==d['sha256'],str(p)
 if 'gitBlob' in d:assert blob(b)==d['gitBlob'],str(p)
 return b
def j(p):return json.loads(Path(p).read_bytes())
def put(p,v):
 b=(json.dumps(v,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
 with Path(p).open('xb') as f:f.write(b)
 return desc(p)
def assignments(s):
 result={}
 for n in ast.walk(ast.parse(s)):
  if isinstance(n,ast.Assign):
   for t in n.targets:
    if isinstance(t,ast.Name):result.setdefault(t.id,[]).append(n.value)
 return result
def literal(s,name):
 n=assignments(s)[name];assert len(n)==1,(name,len(n))
 return ast.literal_eval(n[0])
def funcs(s):
 a=ast.parse(s);out={}
 for n in sorted((n for n in ast.walk(a) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))),key=lambda x:x.lineno):
  assert n.name not in out,n.name
  out[n.name]=ast.get_source_segment(s,n)
 return out
def cfg(s):
 n=assignments(s)['CFG'];assert len(n)==1
 assert isinstance(n[0],ast.Call) and ast.unparse(n[0].func)=='json.loads'
 return json.loads(ast.literal_eval(n[0].args[0]))
m=j(D/'FULL_CURRENT_R20_SOURCE158_ORIGINAL_CODE_READBACK_R1.json')
assert len(m['files'])==17
outbytes={}
for row in m['files']:
 b=read(row);outbytes[row['path']]=b
 p=E/'inputs'/Path(row['path']).relative_to(D)
 assert p.read_bytes()==b
assert sum(len(b) for b in outbytes.values())==1635551
iv=j(D/'WHOLE_ORIGINAL_SOURCE_NATIVE_ACCEPTANCE_INVERSE_R20_SOURCE158_R1.json')
assert len(iv['protectedBefore'])==len(iv['protectedAfter'])==106
assert iv['protectedBefore']==iv['protectedAfter']
protected=[]
for row in iv['protectedBefore']:
 read(row); protected.append(row)
assert sum(x['bytes'] for x in protected)==5951326
chains=iv['all9RuntimeAndBodyChains']
assert len(chains)==9
expected_ops=[4,2,4,7,8,18,9,9,20]
expected_functions=[8,None,4,2,4,35,0,4,3]
chainProof=[]
for index,chain in enumerate(chains):
 old=read(chain['original']);new=read(chain['output'])
 cur=old
 ops=chain['operations'];assert len(ops)==expected_ops[index]
 opProof=[]
 for op in ops:
  assert sha(cur)==op['beforeSHA256']
  a=op['old'].encode(); b=op['new'].encode()
  assert cur.count(a)==op['count'],(index,op['label'],cur.count(a),op['count'])
  cur=cur.replace(a,b)
  assert sha(cur)==op['afterSHA256'],(index,op['label'])
  opProof.append({'label':op['label'],'count':op['count'],'oldBytes':len(a),'newBytes':len(b),'oldSHA256':sha(a),'newSHA256':sha(b),'intermediateSHA256':sha(cur)})
 assert cur==new,(index,'forward')
 for op in reversed(ops):
  a=op['new'].encode();b=op['old'].encode()
  assert cur.count(a)==op['count'],(index,'reverse',op['label'],cur.count(a),op['count'])
  cur=cur.replace(a,b)
  assert sha(cur)==op['beforeSHA256']
 assert cur==old,(index,'reverse')
 fp=[]
 if index!=1:
  oldfunc=funcs(old.decode());newfunc=funcs(new.decode())
  assert list(oldfunc)==list(newfunc) and len(oldfunc)==expected_functions[index]
  changed=[]
  for name,a in oldfunc.items():
   b=newfunc[name]
   if a!=b:
    changed.append(name)
    assert index==5 and name=='cold_materialize_original_package'
    pairs=[('len(package_rows)==331','len(package_rows)==333'),('len(before)==425','len(before)==432'),('"originalInputs":331','"originalInputs":333'),('"AppGrammarOriginalInputs":94','"AppGrammarOriginalInputs":99')]
    ab=a
    for x,y in pairs:assert ab.count(x)==1;(None)
    for x,y in pairs:ab=ab.replace(x,y)
    assert ab==b,'cold function nonliteral drift'
   fp.append({'name':name,'bytesBefore':len(a.encode()),'bytesAfter':len(b.encode()),'sha256Before':sha(a.encode()),'sha256After':sha(b.encode()),'exact':a==b})
  assert changed==(['cold_materialize_original_package'] if index==5 else [])
 else:
  assert len(old)==len(new)==8695
  assert new==old.replace(b'len(manifest)==425',b'len(manifest)==432').replace(b'Current R19 Core458 source151 candidate',b'Current R20 Core471 source158 candidate')
 chainProof.append({'index':index,'original':chain['original'],'output':chain['output'],'operations':opProof,'wholeForwardAndReverse':True,'functions':fp,'functionCount':expected_functions[index]})
siv=iv['nativeSpecWholeJSONChain']
specOldRaw=read(siv['original']);specNewRaw=read(siv['output'])
specOld=json.loads(specOldRaw);spec=json.loads(specNewRaw);cur=copy.deepcopy(specOld)
for op in siv['operations']:
 k=op['key']
 assert (k in cur)==op['oldPresent']
 if op['oldPresent']:assert cur[k]==op['old']
 cur[k]=copy.deepcopy(op['new'])
assert cur==spec
for op in reversed(siv['operations']):
 assert cur[op['key']]==op['new']
 if op['oldPresent']:cur[op['key']]=copy.deepcopy(op['old'])
 else:del cur[op['key']]
assert cur==specOld
formats=[]
for ascii_value in [True,False]:
 for sort in [True,False]:
  a=(json.dumps(specOld,ensure_ascii=ascii_value,sort_keys=sort,indent=2)+'\n').encode()
  b=(json.dumps(spec,ensure_ascii=ascii_value,sort_keys=sort,indent=2)+'\n').encode()
  if a==specOldRaw and b==specNewRaw:formats.append({'ensureAscii':ascii_value,'sortKeys':sort,'indent':2,'newline':True})
assert formats,'complete spec JSON byte roundtrip'
current=j(D/'CURRENT_SOURCE_COHORT_R20_SOURCE158_R1.json')
prior=j(R/'CURRENT_SOURCE_COHORT_R19_SOURCE151_R2.json')
union=json.loads(read(iv['researchSourceUnion']))
ledger=json.loads(read(iv['researchSource158Ledger']))
acceptance=json.loads(read(iv['researchAcceptanceMap']))
methods=j(D/'CURRENT_ORIGINAL471_METHOD_MAP_R20_SOURCE158_R1.json')
oldmethods=j(R/'CURRENT_ORIGINAL458_METHOD_MAP_R19_SOURCE151_R2.json')
app=j(D/'CURRENT_ORIGINAL_APP205_TARGET_ACCEPTANCE_MAP_R20_SOURCE158_R1.json')
oldapp=j(R/'CURRENT_ORIGINAL_APP136_TARGET_ACCEPTANCE_MAP_R19_SOURCE151_R2.json')
scope=j(D/'CURRENT_ORIGINAL_26_SCOPE_AND_CONTRACTS_R20_SOURCE158_R1.json')
oldscope=j(R/'CURRENT_ORIGINAL_26_SCOPE_AND_CONTRACTS_R19_SOURCE151_R2.json')
assert current['source']=='UNBOUND_ROOT_ACTUAL_NORMAL_MERGE_SOURCE158' and current['tree']=='UNBOUND_ROOT_ACTUAL_NORMAL_MERGE_SOURCE158_TREE'
assert current['trackedInputs']==union['trackedInputs']
rows=current['trackedInputs']; before=prior['trackedInputs']
by={x['path']:x for x in rows};oldby={x['path']:x for x in before}
assert len(rows)==len(by)==432 and len(before)==len(oldby)==425
assert sum(x['bytes'] for x in rows)==6202104
assert len([x for x in rows if x['path'].startswith('Modules/PinkhaKit/')])==333
assert set(oldby)<=set(by)
changed=[p for p in oldby if oldby[p]!=by[p]]
assert changed==['Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaAuthoringSidebar.swift'],changed
added=sorted(set(by)-set(oldby));assert len(added)==7
assert [by[p] for p in added]==sorted(iv['exactSevenAddedInputs'],key=lambda x:x['path'])
assert oldby[changed[0]]==iv['intentionalSidebarChange']['before'] and by[changed[0]]==iv['intentionalSidebarChange']['after']
assert ledger['bodyCount']==len(ledger['sources'])==158 and ledger['bytes']==sum(x['bytes'] for x in ledger['sources'])==3070018
assert ledger['unchangedPriorBodies']==150
assert current['catalog']==union['catalog'] and len(current['catalog'])==40
cat=current['catalog'];qualified=sorted(c['className']+'.'+name for c in cat for name in c['methods'])
assert len(qualified)==len(set(qualified))==471
assert qualified==methods['expectedMethods']==spec['expectedMethods']
assert qualified==sorted(acceptance['Core']['expectedMethods'])
assert acceptance['Core']['expectedMethods'][:458]==oldmethods['expectedMethods']
assert set(oldmethods['expectedMethods'])<=set(qualified) and len(oldmethods['expectedMethods'])==458
assert methods['original400MethodIdentities']==oldmethods['original400MethodIdentities'] and len(methods['original400MethodIdentities'])==400
assert cat[:-1]==prior['catalog']
assert methods['testFilesLiteral'].startswith('testFiles=')
tests=ast.literal_eval(methods['testFilesLiteral'].split('=',1)[1])
oldtests=ast.literal_eval(oldmethods['testFilesLiteral'].split('=',1)[1])
assert tests[:-1]==oldtests and len(tests)==40 and sum(x[2] for x in tests)==471
assert [(c['className'],c['path'].removeprefix('Modules/PinkhaKit/'),c['methodCount']) for c in cat]==tests
assert all(c['methodCount']==len(c['methods'])==len(set(c['methods'])) for c in cat)
assert methods['nativeFilter']==spec['nativeFilter']==r'\b(?:'+'|'.join(x[0] for x in tests)+r')\b'
assert app['fixtures'][:6]==oldapp['fixtures']
assert len(app['fixtures'])==app['fixtureCount']==9 and sum(f['methodCount'] for f in app['fixtures'])==205
assert app['requiredOriginalMethods']==205
assert all(f['methodCount']==len(f['methodNames'])==len(set(f['methodNames'])) for f in app['fixtures'])
assert app['originalApp205NotAllProjectAppTests'] is True and app['AppNativeRuntimeExecutions']==0
assert acceptance['App']['methods']==205 and acceptance['App']['classes']==9
assert app['originalTarget']=='AnytypeTests'
for k in ['originalConfigurations','originalScheme','originalBuildConfiguration','originalTarget','originalTestPlan','originalAppHostedTargetID']:
 assert app[k]==oldapp[k],k
for c in iv['originalConfigurationBodies']:
 read(c);assert Path(c['path']).read_bytes()==Path(c['original']['path']).read_bytes()
for row in iv['allEightOriginalDonorSwiftBodiesRehashed']:
 raw=read(row);repo=row['repositoryPath']
 assert by[repo]['oid']==blob(raw) and by[repo]['bytes']==len(raw) and by[repo]['mode']==row['mode']
 if '/Tests/' in repo or repo.startswith('AnytypeTests/'):
  names=re.findall(r'\bfunc\s+(test[A-Za-z0-9_]+)\s*\(',raw.decode())
  match=[x for x in cat if x['path']==repo]+[x for x in app['fixtures'] if x['repositoryPath']==repo]
  assert len(match)==1,repo
  expected=match[0].get('methods',match[0].get('methodNames'))
  assert sorted(names)==sorted(expected) and len(names)==len(set(names))
assert scope['historicalOriginalContracts']==oldscope['historicalOriginalContracts'] and scope['currentExpected']==oldscope['currentExpected']
assert len(scope['historicalOriginalContracts'])==len(scope['currentExpected'])==26
src=read(chains[0]['output']).decode();oldsrc=read(chains[0]['original']).decode();CF=cfg(src);oldCF=cfg(oldsrc)
assert CF['trackedInputs']==rows and CF['apps']==scope['apps']==spec['grammar'] and len(CF['apps'])==99
assert sorted(CF['apps'])==sorted(x['path'] for x in rows if not x['path'].startswith('Modules/PinkhaKit/'))
assert CF['contracts']==scope['historicalOriginalContracts']==oldCF['contracts']
assert CF['expected']==scope['currentExpected']==oldCF['expected']
cfgChanges={k for k in set(CF)|set(oldCF) if CF.get(k)!=oldCF.get(k)}
assert cfgChanges=={'allocationSHA','apps','gitOnlyMapSHA256','localBranch','source','trackedInputs'},cfgChanges
assert CF['gitOnlyMapSHA256']==sha((D/'CURRENT_SOURCE_COHORT_R20_SOURCE158_R1.json').read_bytes())
assert CF['sourceBudget']==64*1024**2 and CF['memoryBudget']==256*1024**2
assert read(chains[1]['output']).decode() in src
native=read(chains[5]['output']).decode(); strict=read(chains[8]['output']).decode(); remote=read(chains[6]['output']).decode()
assert literal(native,'source')==CF['source']
assert 'dispatch["source"]=="'+CF['source']+'"' in strict
assert literal(native,'testFiles')==literal(strict,'testFiles')==tests
nativeApps=assignments(native)['apps'][0]
assert isinstance(nativeApps,ast.ListComp) and ast.literal_eval(nativeApps.generators[0].iter)==CF['apps']
assert literal(strict,'expectedApps')==CF['apps']
selected=literal(strict,'selectedNames')
assert len(selected)==len(set(selected))==121 and len([n for n in selected if n.endswith('-grammar.log')])==99
assert literal(native,'COLD_GRANT_SHA256').startswith('UNBOUND_')
assert literal(remote,'ROOT_REVIEW_SHA256')==literal(native,'COLD_GRANT_SHA256')
assert 'UNBOUND' in json.dumps(literal(native,'SOURCE_STAGE_BINDINGS'),sort_keys=True)
for k,value in {'COLD_PHASE_SECONDS':1200,'COLD_RESOLVE_SECONDS':180,'COLD_TEST_SECONDS':600}.items():assert literal(native,k)==value
assert 'COLD_DISK=2560*1024**2' in native and 'COLD_BUILD_DISK_STOP=2048*1024**2' in native and 'COLD_MEMORY=2048*1024**2' in native
for pred in iv['strictPredicatesRetained']:assert pred in strict,pred
for phrase in ['len(expectedNames)==len(set(expectedNames))==471','Executed 471 tests, with 0 failures (0 unexpected)','len(byName)==len(nodes)==122','len(copyRows)==333','len(apps)==99']:assert phrase in strict,phrase
for phrase in ['len(expectedNames)==len(set(expectedNames))==471','Executed 471 tests, with 0 failures','len(package_rows)==333','len(before)==432','"originalInputs":333,"AppGrammarOriginalInputs":99']:assert phrase in native,phrase
assert spec['executionAllowed'] is False and spec['nativeFutureCurrentlyAllocatedMiB']==[0,0]
assert spec['sourceCount']==432 and spec['sourceBytes']==6202104 and spec['packageFiles']==333 and spec['dependencyFiles']==417 and spec['supplementalContracts']==26
assert spec['sourceStage']['sha256']==chains[0]['output']['sha256'] and spec['stageLauncher']['sha256']==chains[2]['output']['sha256']
assert spec['runner']['sha256']==chains[5]['output']['sha256']
assert spec['currentStrictSuccessReaderProposal']['sha256']==chains[8]['output']['sha256']
for name in ['sourceStage','stageLauncher','runner','currentFullPackageMap','currentMethodMap','currentScopeAndContracts','currentStrictSuccessReaderProposal','currentOriginalApp205TargetMap']:read(spec[name])
assert spec['currentForecast']['sha256']==spec['rootFinalForecast']['sha256']==spec['rootFinalOriginalReview']['sha256']=='UNBOUND'
assert spec['sourceStageGrant']['sha256']==spec['nativeGrant']['sha256']=='UNBOUND'
assert spec['currentRootActualSourcePublication']['sha256']=='UNBOUND'
assert 'UNBOUND' in spec['currentOriginalSourceControlPublication']['head']
assert chains[0]['output']['sha256'] in read(chains[2]['output']).decode()
assert chains[3]['output']['sha256'] in read(chains[4]['output']).decode()
assert chains[5]['output']['sha256'] in remote and siv['output']['sha256'] in remote
assert chains[6]['output']['sha256'] in read(chains[7]['output']).decode()
oldnative=read(chains[5]['original']).decode()
parserHash=iv['originalNativeInterleavingParserWholeBytesExact']['sha256']
parserSize=iv['originalNativeInterleavingParserWholeBytesExact']['bytes']
parser=native[native.index('# Preserve the physical log;'):native.index('startedNames=')]
oldParser=oldnative[oldnative.index('# Preserve the physical log;'):oldnative.index('startedNames=')]
assert parser==oldParser and len(parser.encode())==parserSize and sha(parser.encode())==parserHash,'full original strict parser bytes'
old406=j(D.parent/'CURRENT_SOURCE_COHORT_R18_R1.json')
old406by={x['path']:x for x in old406['trackedInputs']}
metadataQualification={'allPrior400And406Preserved':spec['allPrior400And406Preserved'],'actualOld406SidebarPresent':changed[0] in old406by,'allOld406PathMembershipRetained':set(old406by)<=set(by),'actualOld406ByteExceptions':[p for p in old406by if old406by[p]!=by[p]],'meaningRequired':'Preserved method identities and path membership, with the explicitly declared Sidebar body replacement; not a claim that every old406 body is identical.'}
assert metadataQualification['actualOld406ByteExceptions']==changed
for row in protected:read(row)
proof={'schema':'pinkha-independent-original-r20-source158-complete-mechanical-peer/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewer':'agent-30674a23edc04dc3b3771c6d255c64dd','durationSeconds':time.monotonic()-started,'fullOutputs':m['files'],'fullOutputCount':17,'fullOutputBytes':1635551,'protectedOriginals':protected,'protectedCount':106,'protectedBytes':5951326,'allOriginalsBeforeAndAfterExact':True,'wholeChains':chainProof,'specWholeJSON':{'original':siv['original'],'output':siv['output'],'keysChanged':[o['key'] for o in siv['operations']],'operations':len(siv['operations']),'wholeForwardReverse':True,'exactByteSerialization':formats},'cohort':{'source':'UNBOUND_ROOT_ACTUAL_NORMAL_MERGE_SOURCE158','inputs':432,'bytes':6202104,'package':333,'grammar':99,'old425PathsRetained':True,'old424OtherBindingsExact':True,'intentionalSidebarReplacement':iv['intentionalSidebarChange'],'sevenAdditions':[by[p] for p in added],'trackedBodies':158,'trackedBytes':3070018,'contracts':26,'Kit':417},'methods':{'Core':471,'CoreClasses':40,'allPrior458And400NamesExact':True,'newCore13':methods['additional13'],'AppIncremental':205,'AppClasses':9,'allPrior136SixRecordsExact':True,'AppNotWholeProjectCount':True,'newApp69':[{'class':f['class'],'methodCount':f['methodCount'],'methods':f['methodNames']} for f in app['fixtures'][6:]],'originalTargetsAndFourConfigurationBodiesExact':True},'cfgChanges':sorted(cfgChanges),'parser':{'bytes':parserSize,'sha256':parserHash,'wholeLiteralExact':True},'strictPredicates':iv['strictPredicatesRetained'],'limits':iv['originalLimits'],'wholeBody8695ExactTwoAuthorizedChanges':True,'coupling':{'controllerMapLauncher':True,'sourceReaderOuter':True,'specRunnerSource':True,'nativeRemoteOuter':True,'runnerStrictSameAttempt':True,'actualMergeAndRuntimeUnbound':True},'metadataQualification':metadataQualification,'execution':{'originalControllers':0,'Swift':0,'Mac':0,'Native':0,'testMethods':0,'onlyThisPureReadHashASTJSONChecker':True},'status':'MECHANICAL_SOURCE_CONSERVATION_PASS_RUNTIME_NOT_RUN'}
result=put(E/'WHOLE_ORIGINAL_R20_SOURCE158_CONTROL_MECHANICAL_REVIEW_R1.json',proof)
print(json.dumps({'result':result,'durationSeconds':proof['durationSeconds'],'outputCount':17,'outputBytes':1635551,'protectedCount':106,'protectedBytes':5951326,'chainOps':expected_ops,'functionCounts':expected_functions,'source':432,'Core':471,'App':205,'metadataQualification':metadataQualification,'runtimeExecuted':False},ensure_ascii=False))
