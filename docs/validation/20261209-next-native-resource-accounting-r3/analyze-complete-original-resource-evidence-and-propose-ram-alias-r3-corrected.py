import pathlib,json,hashlib,ast,datetime,stat,resource
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'native-capacity-evidence-r3'
inputs=[]
def exact(relative,expected):
 p=B/relative;s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink()
 b=p.read_bytes();a=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)==(a.st_dev,a.st_ino,a.st_size,a.st_mtime_ns)
 h=hashlib.sha256(b).hexdigest();assert h==expected,(str(p),h)
 inputs.append({'path':str(p),'bytes':len(b),'sha256':h})
 return b
cohorts=[
 ('Core18','pdf-shared-documents-core18-native-preparation-r1/terminal-read-r1/actual-selected-originals','bb33dbea37b630685ba454dc39118e4c9105c11d1fc06ba1151cd67633872e4b','82a9f34561743b9999d1c14318ef538f35a0eeeb7bf0a69790b0e9950fc14638'),
 ('Study27','source-study-navigation-preclaim/native27-original-route-r1/terminal-read-r1/actual-selected-originals','ad1423cb854ffc0b0d499c5f28b148c1515b9c0264a51e1e01676d15bb264455','19cc0b235f36afc1530657b85b5096acca392ff8367d03cf0f3d000b77e05317')]
evidence=[]
for name,rel,rh,bh in cohorts:
 r=json.loads(exact(rel+'/receipt.json',rh))
 rows=[json.loads(l) for l in exact(rel+'/cold-budget-observations.jsonl',bh).splitlines()]
 high={
 'samples':len(rows),
 'maxAllocatedBytes':max(v['currentAllocatedObservation']['allocatedBytes'] for v in rows),
 'maxLogicalBytes':max(v['currentAllocatedObservation']['logicalBytes'] for v in rows),
 'maxRSSBytes':max(v['sumRSS'] for v in rows)}
 for k,v in high.items():assert v==r['coldResourceHighWater'][k],(name,k)
 for row in rows:
  assert row['currentAllocatedObservation']['allocatedBytes']<=row['diskStopBytes']
  assert row['currentAllocatedObservation']['logicalBytes']<=row['diskStopBytes']
  assert row['sumRSS']<=row['memoryBytes']
  assert row['freeBytes']>=row['requiredFreeBytes']
 active=[x for x in rows if x['currentAllocatedObservation']['activeMutableObservation']]
 evidence.append({
  'name':name,'recordedSource':r['source'],'fullPackageFiles':r['coldOriginalPackage']['originalInputs'],
  'dependency':'fc4b0aca347e6ad9f9172231b3f06d0fba184fea','dependencyFiles':417,
  'grammarFiles':r['coldOriginalPackage']['AppGrammarOriginalInputs'],
  'selectedMethodCount':len(r['startedMethods']),'originalRecordedPassedMethodCount':len(r['passedMethods']),
  'originalNativeAcceptance':r.get('nativeAcceptance'),'nativeExit':r['exitCode'],
  'resourceAnalysisDoesNotRequalifyOriginalParserOutcome':True,
  'command':r['command'],'resolveExit':r['coldResolution']['exitCode'],
  'recordedHighWater':r['coldResourceHighWater'],'independentCompleteLogAggregation':high,
  'maxObservedActiveAllocatedBytes':max(x['currentAllocatedObservation']['allocatedBytes'] for x in active),
  'maxObservedActiveLogicalBytes':max(x['currentAllocatedObservation']['logicalBytes'] for x in active),
  'nativeChildKernelHighWaterBytes':max(x['childMaxRSSBytes'] for x in r['coldTerminalUsage'].values()),
  'final':{k:r['coldFinalBudget'][k] for k in ['allocationBytes','diskStopBytes','memoryBytes','selfHighWaterRSS','sumRSS','elapsedSeconds']},
  'finalAllocatedBytes':r['coldFinalBudget']['currentAllocatedObservation']['allocatedBytes'],
  'postNativeAllocatedBytes':r['coldPostNativeBudget']['currentAllocatedObservation']['allocatedBytes'],
  'bundleCopyForecastBytes':r['coldBundleCopyBudget']['roundedCopyUpperForecastBytes'],
  'bundleMetadataReserveBytes':r['coldBundleCopyBudget']['metadataReserveBytes'],
  'observationBoundary':'All original complete observations consumed. Sampled maxima are not continuous physical peaks; cold traversal permits only bounded original active compiler transient disappearance. No foreign lease telemetry is included.'})
q='engine-bookmark-candidate-r6-runtime-binding-r1/execution-bound-r1/actual-outcome-intake-r6/complete-raw-read-r6/decoded-private-originals-r1/'
before=json.loads(exact(q+'003-execution-receipt-before-seal.json','1f655c7257430c8b00c722a096828b6db7e662e39140458af664935f584e8ea4'))
final=json.loads(exact(q+'026-receipt.json','44e64eec265ffb9eba1405b8faedca3202859cc144eab336160b82b859d921c8'))
assert before['sourceInputCount']==final['sourceInputCount']==5
assert final['budgetObservations']['allocatedGrowthBytes']==179572736
bookmark={'fullOriginalInputs':5,'sourceInputBytes':final['sourceInputBytes'],'dependencyMeaning':final['dependencyMeaning'],
 'beforeSealBudget':before['budgetObservations'],'finalBudget':final['budgetObservations'],
 'nativeMethods':final['tests_run'],'nativeExit':final['nativeExit'],'peakDiskKnown':False,
 'comparability':'Separate original five-file Bookmark package without external packages. Its final growth cannot bound the 306-file Core112 or 301-file DOCX20 original package.'}
origRel='root-research-study-original-core112-preparation-r1/source-correction-r1/native/run-research-study-core112-mac1-cold-r1.py'
raw=exact(origRel,'c022d08af5e20a6486c4c51131e6c5b8b2f6e07f26a409decb8f876c611de761')
s=raw.decode();tree=ast.parse(s)
origSpec=json.loads(exact('root-research-study-original-core112-preparation-r1/source-correction-r1/native/native-spec-research-study-core112-cold-r1.json','9a06d6a5d2d1ae80102d1c1e6ca05e3b9efa13dac0a35931cfd6f915a8659c4f'))
sourceR2=exact('root-research-study-original-core112-preparation-r1/source-template-r2/source-stage/source-full-package-freeze-r2.py','32f847da63fd30c8026d24a3fe294b6a014b99465f2ef29d77487f9c2dd12f48')
assert 'estimate_ram_bytes' in sourceR2.decode()
specs=[('Core112',origSpec)]
for label,rel,h in [
 ('DOCX20Baseline','pdf-docx-original-property-order-native-preparation-r1/baseline/native-template-r1/native-spec-docx-property-order20-baseline-cold-r1.json','9d227dff60d0aa528494b3c52b002877bdefafaa9369a0157e69c660ac28eb20'),
 ('DOCX20Candidate','pdf-docx-original-property-order-native-preparation-r1/candidate/native-template-r1/native-spec-docx-property-order20-candidate-cold-r1.json','02119531e4c8e6d58d6e501ab8f56cc2a707102d6cd03a8d5a2911ee5cd96174')]:
 specs.append((label,json.loads(exact(rel,h))))
old='memoryKeys=["estimate_incremental_memory_bytes","estimatedMemoryBytes","estimated_memory_bytes","estimate_memory_bytes","memoryBudgetBytes","memory_bytes","ram_bytes"]'
new='memoryKeys=["estimate_incremental_memory_bytes","estimatedMemoryBytes","estimated_memory_bytes","estimate_memory_bytes","memoryBudgetBytes","memory_bytes","ram_bytes","estimate_ram_bytes"]'
assert s.count(old)==1 and new not in s
candidate=s.replace(old,new,1)
assert candidate.replace(new,old,1)==s
ctree=ast.parse(candidate)
def assignment(t,key):
 return next(n for n in t.body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id==key)
origKeys=ast.literal_eval(assignment(tree,'memoryKeys').value)
newKeys=ast.literal_eval(assignment(ctree,'memoryKeys').value)
assert newKeys==origKeys+['estimate_ram_bytes']
for n,m in zip(tree.body,ctree.body):
 if n is assignment(tree,'memoryKeys'):continue
 assert ast.dump(n,include_attributes=False)==ast.dump(m,include_attributes=False)
assert len(tree.body)==len(ctree.body)
functions=[]
for n in tree.body:
 if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
  m=next(x for x in ctree.body if isinstance(x,type(n)) and x.name==n.name)
  ob=ast.get_source_segment(s,n).encode();cb=ast.get_source_segment(candidate,m).encode()
  assert ob==cb
  functions.append({'name':n.name,'bytes':len(ob),'sha256':hashlib.sha256(ob).hexdigest()})
assert [x['name'] for x in functions]==["save_progress","exception_hook","run","output","direct_pids","observed_native_state","native_state","manifest","configs","save_storage_lease","observe_owned_closure","record_owned_closure","close_storage_lease","launch_owned","interrupt_owned","amount","known_exclusive_device_only","lease_growth","lease_memory","peer_matches","terminate_own","cold_checked_file","cold_private_directory","cold_source_snapshot","cold_materialize_original_package","cold_initialize_resource_reader","cold_allocated_snapshot","cold_budget","cold_wait_owned","cold_owned_query","cold_git","cold_dependency_snapshot","cold_bundle_copy_budget","dep_manifest"]
# This executes only the two unchanged pure accounting helpers, never the Native module.
helpers=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['amount','lease_memory']]
assert len(helpers)==2
helperCode=compile(ast.Module(body=helpers,type_ignores=[]),'<exact-original-pure-accounting-helpers>','exec')
def call(keys,lease):
 namespace={'memoryKeys':keys};exec(helperCode,namespace);return namespace['lease_memory'](lease)
tests=[]
def case(name,lease,oldExpected,newExpected):
 a=call(origKeys,lease);b=call(newKeys,lease)
 assert a==oldExpected and b==newExpected
 tests.append({'name':name,'originalBytes':a,'proposedBytes':b,'passed':True})
case('original incremental memory field unchanged',{'estimate_incremental_memory_bytes':268435456},268435456,268435456)
case('known RAM-only declaration now retained',{'estimate_ram_bytes':3221225472},0,3221225472)
case('aliases use maximum rather than double count',{'estimate_ram_bytes':3221225472,'memory_bytes':1073741824},1073741824,3221225472)
for name,lease in [('negative declaration rejected',{'estimate_ram_bytes':-1}),('boolean declaration rejected',{'estimate_ram_bytes':True}),('string declaration rejected',{'estimate_ram_bytes':'3221225472'})]:
 try:call(newKeys,lease)
 except AssertionError:tests.append({'name':name,'passed':True})
 else:raise AssertionError(name)
proposal=D/'proposal'
proposal.mkdir(exist_ok=False)
p=proposal/'run-research-study-core112-mac1-cold-memory-alias-r3.py'
with p.open('xb') as f:f.write(candidate.encode())
proof={'schema':'pinkha.original-native-current-ram-alias-source-proposal/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parentTask':'1221303401646437','originalController':inputs[6] if inputs[6]['path'].endswith('run-research-study-core112-mac1-cold-r1.py') else next(x for x in inputs if x['path'].endswith('run-research-study-core112-mac1-cold-r1.py')),
 'proposedController':{'path':str(p),'bytes':len(candidate.encode()),'sha256':hashlib.sha256(candidate.encode()).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(candidate.encode())).encode()+b'\0'+candidate.encode()).hexdigest()},
 'onlyReplacement':{'old':old,'new':new,'occurrences':1,'wholeInverseExact':True},
 'completeUnchangedFunctions':functions,'unchangedFunctions':len(functions),'allOtherASTNodesUnchanged':True,
 'originalMemoryKeys':origKeys,'proposedMemoryKeys':newKeys,'actualOfflinePureAccountingChecks':tests,
 'unchangedLimits':{'nativeDiskBytes':2560*1024**2,'activeAllocatedAndLogicalDiskBytes':2048*1024**2,'nativeMemoryBytes':2048*1024**2,'OSDiskBytes':4*1024**3,'OSMemoryBytes':3*1024**3//2,'phaseSeconds':1200,'resolveSeconds':180,'testSeconds':600},
 'executionAllowed':False,'nativeGrant':'UNBOUND','sourceStage':'UNBOUND','MacCommands':0,'SwiftCommands':0,'NativeInvocations':0,
 'reviewRequiredBeforeBinding':True,'sourceProductTestsDependenciesAndOriginalsUnchanged':True,
 'reason':'Retain a known original owner RAM field already recognized by the source R2 controller. This is stricter accounting, not a smaller reserve or cap.'}
(proposal/'SOURCE_PROPOSAL.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
targets=[{'name':n,'source':v['source'],'sourceCount':v['sourceCount'],'expectedMethods':len(v['expectedMethods']),'grammarFiles':len(v['grammar']),'wholeOriginalPackage':True,'executionAllowed':v['executionAllowed']} for n,v in specs]
report={'schema':'pinkha.complete-original-native-resource-evidence/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'owner':json.loads((D/'reporter-identity-r1.private.json').read_text()),'completeOriginalInputs':inputs,
 'cohorts':evidence,'bookmark':bookmark,'targetScopes':targets,
 'recommendation':'KEEP ORIGINAL 2560MiB disk / 2048MiB RAM and 2048MiB active logical+allocated ceiling. Resolve original phase-specific resource releases first; bind fresh current forecasts and new one-use authorization only after real SOURCE_PREPARED and original closure.',
 'smallerCapProposal':'NOT_CREATED. Historical sampled maxima are useful for forecast design but do not prove a smaller ceiling for a changed 306-file/112-method package. A potentially sufficient original envelope should be preferred.',
 'identifiedAccountingGap':'Core112 c022 native-template memoryKeys omits estimate_ram_bytes while original source-stage R2 32f847 recognizes it. Isolated stricter proposal preserves all34 helpers, caps,112 methods,source/dependencies andUNBOUND controls.',
 'noFreshCapacityClaim':True,'foreignOwnerRelease':False,'oldFailuresAndNoDispatchPreserved':True,
 'macCommands':0,'nativeInvocations':0,'originalControllerWritten':False,'productSourceWritten':False,
 'measurementCaveats':['Allocation and RAM maxima are sampled, not continuous peaks.','Core18 and Study27 original parser-short counts remain historical; this resource analysis neither reruns nor requalifies tests.','Kernel per-child high water is not simultaneous aggregate group RSS.','Whole phase includes source, private caches, dependency copies, log/evidence and sealed bundle; the final value is not compilation-only storage.','Bookmark has five input files and no external package dependency and is not a full-package estimator.','All raw original lease and other-owner payloads remain private; derived report contains own metrics and source references only.']}
(D/'COMPLETE_RESOURCE_EVIDENCE.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
for x in inputs:assert hashlib.sha256(pathlib.Path(x['path']).read_bytes()).hexdigest()==x['sha256']
summary={'inputs':len(inputs),'originalBytes':sum(x['bytes'] for x in inputs),'completeBudgetRows':sum(x['recordedHighWater']['samples'] for x in evidence),'allOriginalsStable':True,'unchangedFunctions':34,'offlineAccountingChecks':len(tests),'nativeCommands':0,'controller':proof['proposedController'],'selfMaxRSSKiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'files':[{'path':str(x),'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()} for x in [D/'COMPLETE_RESOURCE_EVIDENCE.json',proposal/'SOURCE_PROPOSAL.json']]}
print(json.dumps(summary,sort_keys=True))
