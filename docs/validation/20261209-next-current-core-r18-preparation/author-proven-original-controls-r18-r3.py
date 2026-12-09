import ast,base64,collections,copy,datetime,hashlib,json,pathlib,re,resource
resource.setrlimit(resource.RLIMIT_AS,(128*1024**2,128*1024**2))
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'native-capacity-evidence-r3/current-core-original-native-successor-r1'
Q=D/'current-core400-repair-successor-r1'
S=B/'root-current-core400-source-bound-r1'
R=B/'root-current-core400-native-bound-r1'
SOURCE='74f21f940631f7377a28ac5e33aa5210801c256f'
TREE='41e68a8d54a98107d79af0991591002c0b2091ce'
WORK='current-core400-r18';PRE='current-core400-r18-preclaim-r1'
FREEZE='source-full-package-freeze-core400-r18-r1';READ='source-independent-read-core400-r18-r1'
TASK='1221310996515406'
def digest(raw):return hashlib.sha256(raw).hexdigest()
def info(path):
 raw=path.read_bytes();return {'path':str(path),'bytes':len(raw),'sha256':digest(raw)}
def node_named(s,name):
 xs=[n for n in ast.walk(ast.parse(s)) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
 assert len(xs)==1,(name,len(xs));return xs[0]
def node_text(s,name):return ast.get_source_segment(s,node_named(s,name))
def functions(s):
 return {str((n.name,n.lineno)):ast.get_source_segment(s,n) for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def function_bodies(s):
 return {n.name:ast.get_source_segment(s,n) for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
class Derivative:
 def __init__(self,path):self.path=path;self.original=path.read_text();self.s=self.original;self.ops=[]
 def replace(self,label,old,new,count=1):
  assert old!=new and self.s.count(old)==count,(label,'expected',count,'actual',self.s.count(old))
  self.s=self.s.replace(old,new);self.ops.append({'label':label,'count':count,'old':old,'new':new})
 def assignment(self,name,new):
  self.replace('assignment:'+name,node_text(self.s,name),new)
 def finish(self,out,allow_functions=()):
  ast.parse(self.s,filename=str(out))
  reverse=self.s
  for op in reversed(self.ops):
   assert reverse.count(op['new'])==op['count'],('inverse',op['label'],reverse.count(op['new']),op['count'])
   reverse=reverse.replace(op['new'],op['old'])
  assert reverse==self.original
  oldf=function_bodies(self.original);newf=function_bodies(self.s);assert set(oldf)==set(newf)
  changed=[k for k in oldf if oldf[k]!=newf[k]]
  assert set(changed)==set(allow_functions),(str(out),changed)
  row={'original':info(self.path),'output':{'path':str(out),'bytes':len(self.s.encode()),'sha256':digest(self.s.encode())},
   'operations':self.ops,'wholeForwardAndInverseExact':True,'functionCount':len(oldf),'changedFunctions':changed,
   'unchangedFunctionBodySHA256':{k:digest(oldf[k].encode()) for k in oldf if k not in changed}}
  return self.s,row

def git_tree_hash(entries):
 raw=b''
 for x in sorted(entries,key=lambda x:x['path'].encode()+(b'/' if x['type']=='tree' else b'')):
  mode='40000' if x['type']=='tree' else x['mode']
  raw+=mode.encode()+b' '+x['path'].encode()+b'\0'+bytes.fromhex(x['sha'])
 return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def exact_json(path,n,h):
 b=path.read_bytes();assert len(b)==n and digest(b)==h,str(path);return json.loads(b)
meta=exact_json(Q/'CURRENT_IMMUTABLE_ROOT_GIT_INPUTS_R18.private.json',294841,'c7af99aebaaac9a3c39bca369061cc4e8df538ef13eb24a96f3cfb27f59df47f')
body_rows=exact_json(Q/'CURRENT_EXACT_CHANGED_BODIES_R18.private.json',137285,'089990fc59e2ef30fd9f527b118ee59ab27a6242a0c00fe281d434fa83caa8df')
authority=exact_json(Q/'CURRENT_FINAL_ROOT_AUTHORITY_R18_R1.private.json',5428,'5a9d515b15e2221a3d91785f590e0ac76c52e812801b58187d3ec1bb55189d70')
rootpub=exact_json(B/'root-original-research-compile-repair-review-r1/ROOT_R18_PUBLICATION_RECEIPT_R1.json',1128,'cf949e04a0987bdf807e63883312c86d88e505cd7060f9996fa7b9cc1d2ba841')
assert authority['rootRef']['object']['sha']==rootpub['rootCommit']==SOURCE
assert rootpub['rootTree']==meta['rootTree']['sha']==TREE and rootpub['actualRefExact']
assert meta['rootCommit']['sha']==SOURCE and meta['rootCommit']['tree']['sha']==TREE
assert [x['sha'] for x in meta['rootCommit']['parents']]==['c1376dd0b09a755fdc4112520f5bb5240039587c','16a5140a58b16f300ff96c89374d8a57feaf6ab4']
tree_checks=[]
for tree in [meta['rootTree'],meta['modulesTree'],*meta['appsFromCurrentC137']['trees'].values()]:
 assert not tree['truncated'] and git_tree_hash(tree['tree'])==tree['sha']
 tree_checks.append({'sha':tree['sha'],'entries':len(tree['tree'])})
oldroot=meta['appsFromCurrentC137']['trees'][meta['appsFromCurrentC137']['root']]
oldroots={x['path']:x for x in oldroot['tree']};newroots={x['path']:x for x in meta['rootTree']['tree']}
assert set(oldroots)==set(newroots)
for name,x in oldroots.items():
 if name not in ['Modules','docs']:assert x==newroots[name],name
assert newroots['Modules']['sha']==meta['modulesTree']['sha']
pkg=meta['packageRecursive'];assert not pkg['truncated']
assert next(x for x in meta['modulesTree']['tree'] if x['path']=='PinkhaKit')['sha']==pkg['sha']
pack_trees={'':pkg['sha']}
for x in pkg['tree']:
 if x['type']=='tree':pack_trees[x['path']]=x['sha']
for prefix,want in pack_trees.items():
 rows=[]
 for x in pkg['tree']:
  parent,_,name=x['path'].rpartition('/')
  if parent==prefix:rows.append({**x,'path':name})
 assert git_tree_hash(rows)==want,prefix
 tree_checks.append({'sha':want,'prefix':'Modules/PinkhaKit/'+prefix,'entries':len(rows)})
inputs=[{'path':'Modules/PinkhaKit/'+x['path'],'mode':x['mode'],'oid':x['sha'],'bytes':x['size']} for x in pkg['tree'] if x['type']=='blob']
assert len(inputs)==327 and all(x['mode'] in ['100644','100755'] for x in inputs)
inputs+=meta['appsFromCurrentC137']['files']
inputs=sorted(inputs,key=lambda x:x['path'])
assert len(inputs)==406 and len({x['path'] for x in inputs})==406 and sum(x['bytes'] for x in inputs)==5664790
input_map={x['path']:x for x in inputs}
for path in meta['appsFromCurrentC137']['paths']:
 parts=path.split('/');tree=oldroot
 for i,part in enumerate(parts):
  entry=next(x for x in tree['tree'] if x['path']==part)
  if i==len(parts)-1:
   row=input_map[path];assert (row['oid'],row['mode'],row['bytes'])==(entry['sha'],entry['mode'],entry['size'])
  else:tree=meta['appsFromCurrentC137']['trees'][entry['sha']]
changed_bodies={}
for x in body_rows:
 assert x['encoding']=='base64'
 raw=base64.b64decode(x['content'])
 blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 assert blob==x['sha']==input_map[x['path']]['oid'] and len(raw)==input_map[x['path']]['bytes']
 changed_bodies[x['path']]=raw
assert len(changed_bodies)==4
oldcatalog_path=D/'cohort-base/CURRENT_SOURCE_COHORT_R13.json'
oldcatalog=exact_json(oldcatalog_path,136184,'32f96569c1d780c4f363fe8f676a18a806dca5bc2d65691a613ad24ebbc29fa7')
catalog=[]
for old in oldcatalog['catalog']:
 path=old['path'];raw=changed_bodies.get(path)
 if raw is None:raw=(D/'complete-current-test-bodies'/path).read_bytes()
 blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 assert blob==input_map[path]['oid'] and len(raw)==input_map[path]['bytes']
 text=raw.decode();assert re.search(r'\bclass\s+'+old['className']+r'\s*:\s*XCTestCase',text)
 methods=sorted(re.findall(r'\bfunc (test\w+)\(',text))
 assert methods==old['methods'] and len(methods)==len(set(methods))==old['methodCount']
 catalog.append({**old,'bytes':len(raw),'sha256':digest(raw),'gitBlob':blob,'methods':methods})
assert len(catalog)==37 and sum(x['methodCount'] for x in catalog)==400
oldspec_path=R/'native/native-spec-current-core400-r13-cold-r1.json'
oldspec=exact_json(oldspec_path,230520,'41e98ef2a79621113ee53cd771926bc9eb10e0c152ec1de05d9de2f44bb896ae')
names=sorted(x['className']+'.'+method for x in catalog for method in x['methods'])
assert names==oldspec['expectedMethods'] and [x['className'] for x in catalog]==oldspec['sourceClasses']
state='Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchQuestionStudyStateChangeTests.swift'
topic='Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchTopicDocumentFilteringTests.swift'
old_state=(D/'complete-current-test-bodies'/state).read_text();new_state=changed_bodies[state].decode()
old_topic=(D/'complete-current-test-bodies'/topic).read_text();new_topic=changed_bodies[topic].decode()
a='XCTAssertEqual(try payload(submitted), payload(expected))';b='XCTAssertEqual(try payload(submitted), try payload(expected))'
c='XCTAssertEqual(try payload(value.current.question), payload(submitted))';d='XCTAssertEqual(try payload(value.current.question), try payload(submitted))'
assert old_state.count(a)==new_state.count(b)==2 and old_state.count(c)==new_state.count(d)==1
assert old_state.replace(a,b).replace(c,d)==new_state and new_state.replace(b,a).replace(d,c)==old_state
a2='.utf8.elementsEqual(secondRef)';b2='.utf8.elementsEqual(secondRef.utf8)'
assert old_topic.count(a2)==new_topic.count(b2)==1 and old_topic.replace(a2,b2)==new_topic and new_topic.replace(b2,a2)==old_topic
assert len(new_state.encode())-len(old_state.encode())==12 and len(new_topic.encode())-len(old_topic.encode())==5
assert sum(len(re.findall(r'\bXCTAssert\w*\s*\(',x)) for x in [new_state,new_topic])==sum(len(re.findall(r'\bXCTAssert\w*\s*\(',x)) for x in [old_state,old_topic])==223
assert sum(len(re.findall(r'\bXCTUnwrap\s*\(',x)) for x in [new_state,new_topic])==sum(len(re.findall(r'\bXCTUnwrap\s*\(',x)) for x in [old_state,old_topic])==48
assert sum(len(re.findall(r'\bXCT\w*\s*\(',x)) for x in [new_state,new_topic])==sum(len(re.findall(r'\bXCT\w*\s*\(',x)) for x in [old_state,old_topic])==271
original_stage=S/'source-full-package-freeze-core400-r13-r1.py'
stage=Derivative(original_stage)
assert info(original_stage)['sha256']=='35082b37fd5880db0c42bc7ccb04d14740a161af37578853cdbeb31c912aa1ec'
cfg=json.loads(ast.literal_eval(node_named(stage.s,'CFG').value.args[0]));old_cfg=copy.deepcopy(cfg)
apps=cfg['apps'];assert apps==oldspec['grammar'] and len(apps)==79
assert set(apps)==set(meta['appsFromCurrentC137']['paths'])
changes={}
for path,old in cfg['expected'].items():
 row=input_map[path]
 if row['oid']!=old['gitBlob'] or row['bytes']!=old['bytes']:
  raw=changed_bodies[path]
  cfg['expected'][path]={'bytes':len(raw),'gitBlob':row['oid'],'sha256':digest(raw)}
  changes[path]={'old':old,'new':cfg['expected'][path]}
assert set(changes)=={state,'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchQuestionSources.swift','Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchQuestionReviewView.swift'}
cfg.update(source=SOURCE,allocationSHA='UNBOUND_ORIGINAL_CURRENT_CORE400_R18_SOURCE_STAGE_GRANT_R1',
 localBranch='codex/chatgpt-wave15-current-core400-r18-mac1-r1',trackedInputs=inputs)
for key in old_cfg:
 if key not in ['source','allocationSHA','localBranch','trackedInputs','expected']:assert cfg[key]==old_cfg[key],key
assert len(cfg['contracts'])==len(cfg['expected'])==26
stage.assignment('CFG','CFG=json.loads('+repr(json.dumps(cfg,sort_keys=True,separators=(',',':')))+')')
stage.replace('new isolated current source namespace',"work=root/'current-core400-r13';pre=root/'current-core400-r13-preclaim-r1'",f"work=root/{WORK!r};pre=root/{PRE!r}")
stage.replace('new isolated source receipt',"receiptPath=pre/'source-full-package-freeze-core400-r13-r1.json'",f"receiptPath=pre/{(FREEZE+'.json')!r}")
body=Derivative(D/'cohort-base/source-stage/source-full-package-freeze-core400-r13-r1-body.py')
assert info(body.path)['sha256']=='a49e8b4b2861861536865fc8161c2352fe68307725964ffd7f74d44db38f31e7'
body.replace('complete current source cardinality','len(manifest)==405','len(manifest)==406')
body.replace('new source retention label','Current R13 Core400 candidate isolated full-package source freeze under ','Current R18 Core400 candidate isolated full-package source freeze under ')
stage.replace('whole original indented source body current data',body.original,body.s)
body_inverse=body.s
for op in reversed(body.ops):
 assert body_inverse.count(op['new'])==op['count'];body_inverse=body_inverse.replace(op['new'],op['old'])
assert body_inverse==body.original
body_out=Q/'source-stage'/f'{FREEZE}-body.py'
body_proof={'original':info(body.path),'output':{'path':str(body_out),'bytes':len(body.s.encode()),'sha256':digest(body.s.encode())},'operations':body.ops,'wholeForwardAndInverseExact':True,'indentedSuiteParsedOnlyAsPartOfFullSource':True}
stage_out=Q/'source-stage'/f'{FREEZE}.py';stage_s,stage_proof=stage.finish(stage_out)
launcher=Derivative(S/'launch-source-full-package-freeze-core400-r13-r1.py')
assert info(launcher.path)['sha256']=='00667b9e4a68f65789c5086d26480c3003cee70cbe565e274c246057a6f90778'
launcher.assignment('BASE','BASE=pathlib.Path('+repr(str(stage_out.parent))+')')
launcher.replace('current source phase family','source-full-package-freeze-core400-r13-r1',FREEZE,4)
launcher.replace('current source immutable SHA',old_cfg['source'],SOURCE)
launcher.replace('exact coupled source controller hash',info(original_stage)['sha256'],digest(stage_s.encode()))
launcher_out=stage_out.parent/f'launch-{FREEZE}.py';launcher_s,launcher_proof=launcher.finish(launcher_out)
reader=Derivative(D/'cohort-base/source-terminal/source-independent-read-core400-r13-r1.py')
assert info(reader.path)['sha256']=='3b64b956f5d138f6051a77cf3bf25be66a85879a86574eb911ec49f1e88e3f60'
reader.replace('current source SHA',old_cfg['source'],SOURCE)
reader.replace('new current work and preclaim namespaces','current-core400-r13','current-core400-r18',2)
reader.replace('new current source receipt family','source-full-package-freeze-core400-r13-r1',FREEZE,2)
reader.replace('current exact source cardinality','==405','==406',2)
reader.replace('current exact source byte total','5616978','5664790',2)
reader.replace('current source proof cardinality','"sourceInputs":405','"sourceInputs":406')
assert all(v=='UNBOUND' for v in ast.literal_eval(node_named(reader.s,'SOURCE_READ_BINDINGS').value).values())
reader_out=Q/'source-terminal'/f'{READ}.py';reader_s,reader_proof=reader.finish(reader_out)
outer=Derivative(D/'cohort-base/source-terminal/launch-source-independent-read-core400-r13-r1.py')
assert info(outer.path)['sha256']=='6dd16c084db8a3b51ce838406a1f984e734e32b7037f76a5c195f4b7f5f919de'
outer.assignment('BASE','BASE=pathlib.Path('+repr(str(reader_out.parent))+')')
outer.replace('current source SHA',old_cfg['source'],SOURCE)
outer.replace('new current phase family','core400-r13','core400-r18',6)
outer.replace('current exact source cardinality','==405','==406')
outer.replace('current exact source bytes','5616978','5664790')
outer.replace('exact coupled terminal source hash',info(reader.path)['sha256'],digest(reader_s.encode()))
outer_out=reader_out.parent/f'launch-{READ}.py';outer_s,outer_proof=outer.finish(outer_out)
native=Derivative(R/'native/run-current-core400-r13-mac1-cold-r1.py')
assert info(native.path)['sha256']=='dd5763192f3ffba33dafdcad91f622231cb17b224164a83f0c3bcaf49be6e7ea'
native.assignment('source','source='+repr(SOURCE))
native.assignment('COLD_GRANT_SHA256',"COLD_GRANT_SHA256='UNBOUND_ORIGINAL_CURRENT_CORE400_R18_NATIVE_GRANT_R1'")
bindings=ast.literal_eval(node_named(native.s,'SOURCE_STAGE_BINDINGS').value)
for key,name in [('freeze','native-source-freeze-r1.json'),('receipt',FREEZE+'.json'),('closure',FREEZE+'-independent-closure.json')]:
 bindings[key]={'path':'/Users/m1/builds/pinkha-next-255b921a/'+PRE+'/'+name,'bytes':'UNBOUND','sha256':'UNBOUND'}
bindings['children']='UNBOUND';bindings['observations']='UNBOUND'
native.assignment('SOURCE_STAGE_BINDINGS','SOURCE_STAGE_BINDINGS='+repr(bindings))
native.assignment('root','root=pathlib.Path('+repr('/Users/m1/builds/pinkha-next-255b921a/'+WORK)+')')
native.assignment('nativeRoot','nativeRoot=root.parent/'+repr(WORK+'-native'))
native.assignment('evidence','evidence=nativeRoot/'+repr('mac1-current-core400-r18-cold-r1'))
for path,pair in changes.items():
 old='assert before['+json.dumps(path)+']["sha256"]=='+json.dumps(pair['old']['sha256'])
 new='assert before['+json.dumps(path)+']["sha256"]=='+json.dumps(pair['new']['sha256'])
 native.replace('current original delivered body '+path,old,new)
native.replace('current whole source count','==405','==406',3)
native.replace('current whole source byte sum','5616978','5664790',2)
native.replace('current whole source int count','int("405")','int("406")')
native.replace('current whole package count','len(package_rows)==326','len(package_rows)==327')
native.replace('current copied package count','"originalInputs":326,"AppGrammarOriginalInputs":79','"originalInputs":327,"AppGrammarOriginalInputs":79')
oldboundary=next(ast.get_source_segment(native.s,n) for n in ast.walk(ast.parse(native.s)) if isinstance(n,ast.Assign) and any(ast.unparse(t)=="receipt['qualificationBoundary']" for t in n.targets))
newboundary='receipt["qualificationBoundary"]='+json.dumps('Selected400 original XCTest methods in37 complete fixtures from current74f21f94 after the original two-fixture compile repair (3 try insertions and1 .utf8; method identities and271 XCTest calls (223 XCTAssert plus48 XCTUnwrap) preserved). Complete327-file current original package plus the same79 current App/fixture grammar inputs and26 historical contracts. All original112 method identities and strict color/copy/document/PDFKit assertions retained. Native acceptance still requires every original selected start/pass record, exact400 zero-failure summary and successful exit; no acceptance follows from source preparation or grammar. All original resource/lifecycle/deadline/lease/custody/process/dependency/strict-parser guards remain. Mounted App/UI/provider/device/RTL/TestFlight acceptance remains separate.')
native.replace('truthful current-source qualification data',oldboundary,newboundary)
native_out=Q/'native/run-current-core400-r18-mac1-cold-r1.py';native_s,native_proof=native.finish(native_out,('cold_materialize_original_package',))
oldf=function_bodies(native.original)['cold_materialize_original_package'];newf=function_bodies(native_s)['cold_materialize_original_package']
assert oldf.replace('len(package_rows)==326 and len(before)==405','len(package_rows)==327 and len(before)==406').replace('"originalInputs":326,"AppGrammarOriginalInputs":79','"originalInputs":327,"AppGrammarOriginalInputs":79')==newf
assert node_text(native.original,'testFiles')==node_text(native_s,'testFiles')
assert node_text(native.original,'apps')==node_text(native_s,'apps')
assert node_text(native.original,'knownInterleavingProfiles')==node_text(native_s,'knownInterleavingProfiles')
for literal in ['len(set(expectedNames))==400','Executed 400 tests, with 0 failures']:
 assert native.original.count(literal)==native_s.count(literal)==1
protected_paths=[original_stage,body.path,launcher.path,reader.path,outer.path,native.path,oldspec_path,oldcatalog_path,
 D/'current-forecast-r1/CURRENT_ORIGINAL_26_SCOPE_AND_CONTRACTS_R1.json',
 B/'root-original-research-compile-repair-review-r1/ROOT_R18_PUBLICATION_RECEIPT_R1.json',
 R/'ROOT_EXACT_FAILED_NATIVE400_PHASE_DISPOSITION_R1.json',
 Q/'CURRENT_IMMUTABLE_ROOT_GIT_INPUTS_R18.private.json',Q/'CURRENT_EXACT_CHANGED_BODIES_R18.private.json',
 Q/'CURRENT_FINAL_ROOT_AUTHORITY_R18_R1.private.json']
protected_before={str(p):info(p) for p in protected_paths}
catalog_doc={'schema':'pinkha-current-r18-original400-cohort/1','source':SOURCE,'tree':TREE,'actualCurrentRefVerified':True,'packageInputs':327,'appGrammarInputs':79,'totalInputs':406,'sourceBytes':5664790,'historicalContracts':26,'classes':37,'selectedMethods':400,'catalog':catalog,'trackedInputs':inputs,'all400MethodIdentitiesUnchanged':True,'sourceOrFixtureEditedByThisAuthor':False,'fixtureRepairsFromOriginalProducerOnly':{'files':2,'bytesAdded':17,'tryInsertions':3,'utf8Insertions':1,'xctestCallsRetained':271,'assertCallsRetained':223,'unwrapCallsRetained':48},'AppGrammarNotRuntime':True,'resourceCapsUnchanged':True,'rootPublication':info(B/'root-original-research-compile-repair-review-r1/ROOT_R18_PUBLICATION_RECEIPT_R1.json'),'completeCanonicalTreeChecks':tree_checks}
scope={'schema':'pinkha-current-r18-original26-contract-bindings/1','source':SOURCE,'historicalOriginalContracts':cfg['contracts'],'historicalOriginalContractsCount':26,'currentExpected':cfg['expected'],'currentExpectedCount':26,'currentChangesFromPrior45c':changes,'apps':apps,'sourceOrFixtureMutation':False}
methodmap={'schema':'pinkha-current-r18-original400-method-map/1','source':SOURCE,'classes':37,'methods':400,'expectedMethods':names,'nativeFilter':oldspec['nativeFilter'],'testFilesLiteral':node_text(native_s,'testFiles'),'same400Methods37ClassesAndFilter':True}
proof={'schema':'pinkha-current-r18-proven-original-controls-whole-inverse/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':SOURCE,'tree':TREE,'task':TASK,'actualAuthor':'agent-0db136745c644c7385a477fb533ca4a9','operator':'ROOT_ONLY','qualification':'CURRENT_SOURCE_CONTROLS_UNBOUND_NO_EXECUTION','original400Methods37ClassesFilterUnchanged':True,'original79GrammarPathsUnchanged':True,'all26HistoricalContractsExact':cfg['contracts']==old_cfg['contracts'],'currentExpected3BodyUpdates':changes,'chains':[stage_proof,body_proof,launcher_proof,reader_proof,outer_proof,native_proof],'nativeOnlyColdMaterialize3CardinalityLiteralsChanged':True,'sourceAllocationSHA':'UNBOUND','nativeGrantSHA':'UNBOUND','allEightSourceTerminalBindings':'UNBOUND','allNewNativeSourceStageActualBindings':'UNBOUND','protectedBefore':protected_before,'forecastBoundary':'Original proven source/native forecast literals remain unchanged. Root must apply qualified exact-current allocation data and fresh live admission before a separate one-use binding. No peer release, old grant replay, cleanup or allocation was performed by this source author.','Mac':0,'Native':0}
proof['protectedAfter']={str(p):info(p) for p in protected_paths};assert proof['protectedBefore']==proof['protectedAfter']
outputs={stage_out:stage_s,body_out:body.s,launcher_out:launcher_s,reader_out:reader_s,outer_out:outer_s,native_out:native_s,
 Q/'CURRENT_SOURCE_COHORT_R18_R1.json':json.dumps(catalog_doc,ensure_ascii=False,sort_keys=True,indent=2)+'\n',
 Q/'CURRENT_ORIGINAL_26_SCOPE_AND_CONTRACTS_R18_R1.json':json.dumps(scope,ensure_ascii=False,sort_keys=True,indent=2)+'\n',
 Q/'CURRENT_ORIGINAL400_METHOD_MAP_R18_R1.json':json.dumps(methodmap,ensure_ascii=False,sort_keys=True,indent=2)+'\n',
 Q/'WHOLE_PROVEN_ORIGINAL_CONTROLS_INVERSE_R18_R1.json':json.dumps(proof,ensure_ascii=False,sort_keys=True,indent=2)+'\n'}
for p in outputs:assert not p.exists(),str(p)
for p,s in outputs.items():p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
receipt={'schema':'pinkha-current-r18-original-controls-author-actual/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':SOURCE,'tree':TREE,'outputs':[info(p) for p in outputs],'actualMac':0,'actualNative':0,'allSixWholeInverses':True,'allOriginal400MethodsUnchanged':True,'currentSourceFiles':406,'currentSourceBytes':5664790,'protectedOriginals':len(protected_paths),'functions':[{'path':x['output']['path'],'count':x.get('functionCount'),'changed':x.get('changedFunctions',[])} for x in proof['chains']],'qualification':'GCP Python data derivation/AST/hash/inverse only; original controllers were not executed'}
rp=Q/'ACTUAL_ORIGINAL_CONTROLS_AUTHOR_RECEIPT_R18_R1.json';rp.write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
for row in receipt['outputs']:assert info(pathlib.Path(row['path']))==row
print(json.dumps({'status':'SOURCE_ONLY_ORIGINAL_CONTROLS_READY','receipt':info(rp),'outputs':receipt['outputs'],'functions':receipt['functions'],'source':SOURCE,'tests':400,'classes':37,'inputs':406,'bytes':5664790,'historicalContracts':26,'grants':'UNBOUND','nativeCalls':0,'macCalls':0}))
