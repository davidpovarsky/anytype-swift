import ast,copy,datetime,hashlib,json,pathlib,resource
resource.setrlimit(resource.RLIMIT_AS,(128*1024**2,128*1024**2))
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'native-capacity-evidence-r3/current-core-original-native-successor-r1'
Q=D/'current-core400-repair-successor-r1'
P=Q/'native-package-proposal-r1';T=P/'native-transport'
R=B/'root-current-core400-native-bound-r1'
SOURCE='74f21f940631f7377a28ac5e33aa5210801c256f'
NROOT='/Users/m1/builds/pinkha-next-255b921a/current-core400-r18-native'
WORK='/Users/m1/builds/pinkha-next-255b921a/current-core400-r18'
UNBOUND='UNBOUND_ORIGINAL_CURRENT_CORE400_R18_NATIVE_GRANT_R1'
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

def ginfo(path):
 row=info(path);b=path.read_bytes();row['gitBlob']=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();return row
oldspec_path=R/'native/native-spec-current-core400-r13-cold-r1.json'
oldraw=oldspec_path.read_bytes()
assert len(oldraw)==230520 and digest(oldraw)=='41e98ef2a79621113ee53cd771926bc9eb10e0c152ec1de05d9de2f44bb896ae'
old=json.loads(oldraw);spec=copy.deepcopy(old)
canonical=[]
for ensure in [False,True]:
 for newline in ['\n','']:
  if (json.dumps(old,ensure_ascii=ensure,sort_keys=True,indent=2)+newline).encode()==oldraw:canonical.append((ensure,newline))
assert canonical,'Original exact canonical JSON format must be known'
ensure,newline=canonical[0]
serialize=lambda v:(json.dumps(v,ensure_ascii=ensure,sort_keys=True,indent=2)+newline).encode()
runner_path=Q/'native/run-current-core400-r18-mac1-cold-r1.py'
assert info(runner_path)['sha256']=='291b5f94429b6dbd301a911d864fd2b763ec1d295c4108f72557beb65a1c74ad'
runner=runner_path.read_text()
bindings=ast.literal_eval(node_named(runner,'SOURCE_STAGE_BINDINGS').value)
assert bindings['children']==bindings['observations']=='UNBOUND'
for key in ['freeze','receipt','closure']:assert bindings[key]['sha256']==bindings[key]['bytes']=='UNBOUND'
assert ast.literal_eval(node_named(runner,'COLD_GRANT_SHA256').value)==UNBOUND
catalog_path=Q/'CURRENT_SOURCE_COHORT_R18_R1.json';catalog=json.loads(catalog_path.read_bytes())
method_path=Q/'CURRENT_ORIGINAL400_METHOD_MAP_R18_R1.json';methods=json.loads(method_path.read_bytes())
scope_path=Q/'CURRENT_ORIGINAL_26_SCOPE_AND_CONTRACTS_R18_R1.json';scope=json.loads(scope_path.read_bytes())
assert catalog['source']==methods['source']==scope['source']==SOURCE
assert catalog['selectedMethods']==400 and catalog['classes']==37 and catalog['totalInputs']==406 and catalog['sourceBytes']==5664790
assert methods['expectedMethods']==old['expectedMethods'] and methods['nativeFilter']==old['nativeFilter']
assert scope['historicalOriginalContractsCount']==26
changed={}
def put(key,value):
 if key in spec and spec[key]==value:return
 changed[key]={'existed':key in spec,'old':copy.deepcopy(spec.get(key)),'new':copy.deepcopy(value)}
 spec[key]=value
unknown={'path':'UNBOUND_CURRENT_ROOT_AUTHORITY_PATH','bytes':'UNBOUND','sha256':'UNBOUND'}
put('atUTC',datetime.datetime.now(datetime.timezone.utc).isoformat())
put('source',SOURCE);put('workspace',WORK)
put('runner',ginfo(runner_path))
put('sourceStage',ginfo(Q/'source-stage/source-full-package-freeze-core400-r18-r1.py'))
put('stageLauncher',ginfo(Q/'source-stage/launch-source-full-package-freeze-core400-r18-r1.py'))
put('sourceStageGrant',{'path':'UNBOUND_CURRENT_CORE400_R18_SOURCE_STAGE_GRANT','bytes':'UNBOUND','sha256':'UNBOUND'})
put('nativeGrant',{'path':'UNBOUND_CURRENT_CORE400_R18_NATIVE_GRANT','bytes':'UNBOUND','sha256':'UNBOUND'})
put('actualSourceStage',bindings)
put('currentFullPackageMap',ginfo(catalog_path));put('currentMethodMap',ginfo(method_path));put('currentScopeAndContracts',ginfo(scope_path))
put('sourceCount',406);put('sourceBytes',5664790);put('packageFiles',327)
put('newNativeRoot',NROOT);put('newEvidence',NROOT+'/mac1-current-core400-r18-cold-r1')
put('executionAllowed',False);put('nativeAcceptance','NOT_RUN_CURRENT_R18')
put('nativeFutureCurrentlyAllocatedMiB',[0,0])
put('freshMacOwnershipAndCapacity','UNBOUND_CURRENT_R18. Exact prior a9fb phase ended by Root87b8; no current Source or Native grant is issued by this source proposal. Root must supply fresh authority and every unchanged original live guard must pass.')
put('currentForecast',copy.deepcopy(unknown));put('rootFinalForecast',copy.deepcopy(unknown))
put('independentPeer','UNBOUND_CURRENT_R18_ORIGINAL_CONTROL_REVIEW')
put('rootFinalOriginalReview',copy.deepcopy(unknown))
put('currentCohortBoundary','Current74f: same400 original methods/37 complete fixtures, whole327-file current Package plus the same79 current App/fixture grammar paths, total406 files5664790B. Original producer repaired only3 try calls and1 .utf8; all271 XCTest calls (223 XCTAssert plus48 XCTUnwrap) retained. All26 historical contracts remain exact. Grammar is not App/typecheck/runtime/device/TestFlight acceptance.')
put('orderedNext',[
 'Root independently verifies the current source-only control proposal and exact current allocation.',
 'Root issues/binds one new original Source grant, invokes the original source-stage once and obtains its actual original independent closure.',
 'Root binds all8 actual source fields and a separate new Native grant; original materializer must preallocate full2560MiB/2048MiB and obtain its original independent closure.',
 'Root alone invokes the original bounded Native transport once. Exact400 methods and every original acceptance/resource/lifecycle/custody guard remain required.'])
put('currentOriginalSourceControlPublication',{'head':'c4379ac8322302359720484f26158b5e9ebcecff','tree':'f145383e7857e961aed00dfd5cd11841703bbb35','readback':ginfo(Q/'FULL_PUBLIC_ORIGINAL_CONTROLS_READBACK_R18_R1.json'),'sourceOnly':True})
put('originalProducerCompileRepair',{'rootSource':SOURCE,'files':2,'bytesAdded':17,'tryInsertions':3,'utf8Insertions':1,'xctestCallsRetained':271,'assertCallsRetained':223,'unwrapCallsRetained':48,'fixtureMutationByThisAuthor':False})
put('historicalConsumedOriginalCore400R13Specification',ginfo(oldspec_path))
put('historicalOriginalFailedNative400Disposition',ginfo(R/'ROOT_EXACT_FAILED_NATIVE400_PHASE_DISPOSITION_R1.json'))
put('originalFullNativePreallocationStillRequired',{'diskBytes':2684354560,'memoryBytes':2147483648,'sourceDiskBytes':268435456,'sourceMemoryBytes':268435456,'newStageGrant':'UNBOUND','newNativeGrant':'UNBOUND','physicalReclaimedBytes':0})
for key in old:
 if key not in changed:assert spec[key]==old[key],key
for key in ['nativeFilter','expectedMethods','sourceClasses','grammar','originalLimits','originalController','originalMethodMap','originalStrictParser','dependency','dependencyFiles','nativeAcceptancePredicate','currentRootSourceMiB','currentTeamSourceMiB','proposedNativeMiB','rootContinuingSourceRemainderMiB','sourceStageWithinRootMiB','fixtureAdaptations']:
 assert spec[key]==old[key],key
assert spec['originalLimits']['nativeDiskBytes']==2684354560 and spec['originalLimits']['nativeMemoryBytes']==2147483648
raw=serialize(spec)
restored=copy.deepcopy(spec)
for key,op in reversed(list(changed.items())):
 assert restored[key]==op['new']
 if op['existed']:restored[key]=op['old']
 else:del restored[key]
assert restored==old and serialize(restored)==oldraw
spec_path=P/'native-spec-current-core400-r18-cold-r1.json'
remote=Derivative(R/'native-transport/current-core400-r13-native-remote-dispatch-r1.py')
assert info(remote.path)['sha256']=='b871d462527ba5d16dd447738b7b58a1d3c70bf0c303fc0e49b613b0d2b0ab6e'
remote.assignment('ROOT_REVIEW_SHA256','ROOT_REVIEW_SHA256='+repr(UNBOUND))
remote.replace('new isolated Mac phase names','core400-r13','core400-r18',5)
remote.replace('current original runner hash','dd5763192f3ffba33dafdcad91f622231cb17b224164a83f0c3bcaf49be6e7ea',info(runner_path)['sha256'],2)
remote.replace('current original spec hash',digest(oldraw),digest(raw),2)
remote.replace('current source',old['source'],SOURCE)
remote_out=T/'current-core400-r18-native-remote-dispatch-r1.py'
remote_s,remote_proof=remote.finish(remote_out)
outer=Derivative(R/'native-transport/launch-current-core400-r13-native-r1.py')
assert info(outer.path)['sha256']=='a83c2978a4633781c5dd519d9e2e1ad240d66941b8dd7c57a4252291c5cbaf93'
outer.assignment('ROOT_COLD_GRANT_SHA256','ROOT_COLD_GRANT_SHA256='+repr(UNBOUND))
outer.assignment('BASE','BASE=pathlib.Path('+repr(str(T))+')')
outer.replace('new phase receipt names and schema','core400-r13','core400-r18',5)
outer.replace('current source',old['source'],SOURCE)
outer.replace('current exact remote body hash',info(remote.path)['sha256'],digest(remote_s.encode()))
outer_out=T/'launch-current-core400-r18-native-r1.py'
outer_s,outer_proof=outer.finish(outer_out)
assert node_text(outer.original,'signals')==node_text(outer_s,'signals')
for literal in ['signal.alarm(1530)','p.wait(timeout=1500)','OUT.stat().st_size<=2*1024**2 and ERR.stat().st_size<=1024**2']:
 assert literal in outer_s and literal in outer.original
protected_paths=[oldspec_path,runner_path,catalog_path,method_path,scope_path,remote.path,outer.path,
 Q/'source-stage/source-full-package-freeze-core400-r18-r1.py',Q/'source-stage/launch-source-full-package-freeze-core400-r18-r1.py',
 Q/'FULL_PUBLIC_ORIGINAL_CONTROLS_READBACK_R18_R1.json',R/'ROOT_EXACT_FAILED_NATIVE400_PHASE_DISPOSITION_R1.json']
before=[info(p) for p in protected_paths]
assert not P.exists()
P.mkdir();T.mkdir()
spec_path.write_bytes(raw);remote_out.write_text(remote_s);outer_out.write_text(outer_s)
proof={'schema':'pinkha-current-r18-original-native-spec-transport-inverse/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':SOURCE,
 'spec':{'original':info(oldspec_path),'result':info(spec_path),'originalCanonicalSerialization':{'ensureAscii':ensure,'indent':2,'sortKeys':True,'suffix':repr(newline)},'changedKeys':changed,'allOtherKeysExact':True,'wholeJSONForwardAndInverseBytesExact':True},
 'controls':[remote_proof,outer_proof],'all0And4FunctionsExact':True,'allOriginalBoundsExact':True,
 'sourceActualBindings':'UNBOUND','nativeGrant':'UNBOUND','materializerGrant':'UNBOUND','originalCaps2560Disk2048RAMUnchanged':True,
 'protectedBefore':before,'protectedAfter':[info(p) for p in protected_paths],'macCalls':0,'nativeCalls':0}
assert proof['protectedBefore']==proof['protectedAfter']
proof_path=P/'WHOLE_ORIGINAL_NATIVE_SPEC_TRANSPORT_INVERSE_R18_R1.json'
proof_path.write_text(json.dumps(proof,sort_keys=True,indent=2)+'\n')
plan={'schema':'pinkha-current-r18-original-native-package-proposal/1','source':SOURCE,'nativeSource':ginfo(runner_path),'spec':ginfo(spec_path),'remoteDispatcher':ginfo(remote_out),'originalOuter':ginfo(outer_out),'rootOperatorOnly':True,'executionAllowed':False,
 'originalOperatorCommandAfterAllBindings':'sudo -n python3 '+str(outer_out),
 'bindingOrder':['actual new Source grant/controller/freeze/receipt/independent closure','Native source8 actual bindings and exact new Native grant','spec actual fields, exact runner hash','remote exact runner/spec/grant hashes','outer exact remote hash/grant','original materializer with all25 exact controls and full Native2560/2048 preallocation','original materializer independent closure','Root one-use original Native invocation'],
 'limitsUnchanged':spec['originalLimits'],'currentRootSourceMiB':spec['currentRootSourceMiB'],'currentTeamSourceMiB':spec['currentTeamSourceMiB'],
 'same400Methods37ClassesFilterAnd79GrammarPaths':True,'all26HistoricalContracts':True,
 'pastFailedPhaseRetirementOnly':ginfo(R/'ROOT_EXACT_FAILED_NATIVE400_PHASE_DISPOSITION_R1.json'),
 'allRetainedPhysicalSourcesCachesPinsAndOtherOwnersRemain':True,'noForecastMutationByThisAuthor':True,
 'metadataUnknownsAreNotAllocations':True,'noNewControllerOrScheduler':True,'noNativePassClaim':True}
plan_path=P/'ORIGINAL_NATIVE_PACKAGE_PLAN_R18_R1.json';plan_path.write_text(json.dumps(plan,sort_keys=True,indent=2)+'\n')
files=[info(p) for p in [spec_path,remote_out,outer_out,proof_path,plan_path]]
for f in files:assert info(pathlib.Path(f['path']))==f
r={'schema':'pinkha-current-r18-native-spec-transports-actual-author/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':SOURCE,'outputs':files,'allWholeInversesExact':True,'remoteFunctions':0,'outerFunctions':4,'grantsAndActualBindings':'UNBOUND','macCalls':0,'nativeCalls':0}
rp=P/'ACTUAL_ORIGINAL_NATIVE_PACKAGE_AUTHOR_RECEIPT_R18_R1.json';rp.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
print(json.dumps({'status':'SOURCE_ONLY_UNBOUND_ORIGINAL_NATIVE_PACKAGE_READY','receipt':info(rp),'outputs':files,'changedSpecKeys':len(changed),'functions':[0,4],'source':SOURCE,'nativeCalls':0,'macCalls':0}))
