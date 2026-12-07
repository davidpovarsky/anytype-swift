import pathlib,json,hashlib,ast,os,re,datetime,gzip,copy
JOB=json.loads("{\"ok\":true,\"job\":{\"id\":\"job_dd50a119267b\",\"type\":\"job_result\",\"source\":\"script_run@host_d9371d7904a92eba\",\"severity\":\"info\",\"tool\":\"script_run\",\"host\":\"host_d9371d7904a92eba\",\"status\":\"succeeded\",\"exit_code\":0,\"created_at\":1796662152.65087,\"started_at\":\"2026-12-07T16:49:12.682281+00:00\",\"finished_at\":\"2026-12-07T16:49:16.144993+00:00\",\"duration_s\":3.46,\"error\":null,\"output_truncated\":false,\"timeout_s\":75,\"read\":false,\"notified\":{\"telegram\":null,\"resend\":null},\"notify_spec\":{},\"output\":\"{\\\"receipt\\\": \\\"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/baseline10-current-owner-capacity-read-r2/ownership-audit-transport-r2.json\\\", \\\"sha256\\\": \\\"cdf92484fd9f727f9d8f115e7080e90f93655a5a0afee77acfd2839b2515ec31\\\", \\\"error\\\": null, \\\"allOwnedGroupsClosed\\\": true, \\\"summaries\\\": [{\\\"host\\\": \\\"mac1\\\", \\\"path\\\": \\\"/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/baseline10-current-owner-capacity-read-r2/ownership-mac1-r2.json\\\", \\\"bytes\\\": 948800, \\\"sha256\\\": \\\"90f59cd2a0453f1c2b9ab1e80237bc6d3e55f57e0b5fcc975aaf1a1169d50cb1\\\", \\\"registrations\\\": 0, \\\"rows\\\": 0, \\\"dirty\\\": [], \\\"unvisited\\\": 0, \\\"errors\\\": 0, \\\"absent\\\": 0, \\\"bare\\\": 0, \\\"allOwnedCommandGroupsClosed\\\": true, \\\"peakSelfRSSBytes\\\": 20725760, \\\"elapsed\\\": null}]}\"}}")
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a');K=B/'synchronized-dictionary-release-preclaim';D=K/'baseline10-current-owner-capacity-read-r2';D1=K/'baseline10-current-ownership-proposal-r1';N=K/'native-controller-r1';O=K/'native-outer-r1';MIB=1024**2;GIB=1024**3
AGENT='agent-3f0aa566e5f5467cb3a39b8f30884658';CONV='conv-255b921ab603498188a57fe1ea49dfdb'
def H(b):return hashlib.sha256(b).hexdigest()
def meta(p):b=p.read_bytes();return {'path':str(p),'bytes':len(b),'sha256':H(b)}
def write(name,raw):
 p=D/name;assert not os.path.lexists(p)
 with p.open('xb') as f:f.write(raw)
 assert p.read_bytes()==raw;return meta(p)
b=(D/'ownership-mac1-r2.json').read_bytes();assert H(b)=='90f59cd2a0453f1c2b9ab1e80237bc6d3e55f57e0b5fcc975aaf1a1169d50cb1';assert b==(D/'ownership-mac1-r2.stdout').read_bytes();x=json.loads(b)
tb=(D/'ownership-audit-transport-r2.json').read_bytes();assert H(tb)=='cdf92484fd9f727f9d8f115e7080e90f93655a5a0afee77acfd2839b2515ec31';t=json.loads(tb)
assert x['errors']==[] and len(x['commands'])==9 and x['allOwnedCommandGroupsClosed'] and t['allOwnedGroupsClosed'] and t['error'] is None
assert all(v['verified'] and v['reaped'] and v['exitCode']==0 and v['pidState']==v['groupState']=='ESRCH' for v in x['commands'])
assert len(t['rows'])==1 and t['rows'][0]['verified'] and t['rows'][0]['exitCode']==0
assert (D/'ownership-mac1-r2.stderr').read_bytes()==b''
currentGCP=[]
for r in t['rows']:
 q={'pid':r['pid'],'pgid':r['pgid']}
 for name,fn,val in [('pid',os.kill,r['pid']),('group',os.killpg,r['pgid'])]:
  try:fn(val,0);q[name+'State']='PRESENT'
  except ProcessLookupError:q[name+'State']='ESRCH'
  except PermissionError:q[name+'State']='EPERM'
 assert q['pidState']==q['groupState']=='ESRCH';currentGCP.append(q)
assert x['root']['qualifiedHeadObserved'] and x['root']['scopeCleanObserved'] and all(v['exact'] for v in x['policies'])
assert x['declaredCacheMetadataStableObserved'] and len(x['declaredCachePathsBefore'])==12 and all(not v['present'] and v['absenceKind']=='FileNotFoundError' for v in x['declaredCachePathsBefore'])
assert all(not p['present'] for p in x['paths'] if 'pinkha-next-synchronized-dictionary-' in p['path'])
cs=(N/'run_original_anytypecore_baseline.py').read_text();assert H(cs.encode())=='90c803c170d29e733e01d6ea687243bd1b8aabd6345206710c4bd42f60d492f8';st=ast.parse(cs);amountSource=ast.get_source_segment(cs,next(n for n in st.body if isinstance(n,ast.FunctionDef) and n.name=='amount'));capacitySource=ast.get_source_segment(cs,next(n for n in st.body if isinstance(n,ast.FunctionDef) and n.name=='capacity'))
ns={};exec(compile(amountSource,'<original-pure-amount-only>','exec'),ns);amount=ns['amount']
dk=['estimate_incremental_bytes','diskBudgetBytes','incremental_bytes','estimatedIncrementalBytes','estimated_incremental_bytes'];mk=['estimate_memory_bytes','estimate_incremental_memory_bytes','memoryBudgetBytes','memory_bytes','ram_bytes','estimatedMemoryBytes','estimated_memory_bytes']
live=[]
for v in x['leases']:
 if v['classification']['terminal']:continue
 value=v['record'];disk=amount(value,dk);memory=amount(value,mk)
 device=(value.get('schema')=='cherri-app109-owned-device-reservation/1' and value.get('exclusiveDeviceScope') is True and value.get('uuid')=='FA7778D8-CC73-45AA-9385-C31E2073E312' and value.get('runtime')=='com.apple.CoreSimulator.SimRuntime.iOS-27-2' and value.get('workspace')=='/Users/m1/builds/cherri-complete202-final-20261202-01/source')
 assert disk is not None or device
 live.append({**v,'declaredDiskBytes':disk,'declaredMemoryBytes':memory,'exactKnownDeviceOnly':device,'ownerAndDeviceObligationsReleased':False})
assert len(live)==3
own=[r for r in live if r['record'].get('agent_id')==AGENT and r['record'].get('conversation_id')==CONV]
sourceD=max(0,64*MIB-sum(r['declaredDiskBytes'] or 0 for r in own));sourceM=max(0,256*MIB-sum(r['declaredMemoryBytes'] or 0 for r in own))
assert own[0]['sha256']=='67fe599b92b09e7259857705b9709aa8dd90983d1f1388c51b41c04c05489002' and sourceD==60*MIB and sourceM==232*MIB
assert x['memoryPressure']['code']==x['physicalMemory']['code']==0
physical=int(x['physicalMemory']['stdout']);pct=float(re.search(r'System-wide memory free percentage:\s*(\d+(?:\.\d+)?)%',x['memoryPressure']['stdout']).group(1));available=int(physical*pct/100)
spec=json.loads((N/'native-spec.json').read_bytes());assert H((N/'native-spec.json').read_bytes())=='90bbe5aad2580e07ff66822a20c2d2614fe25ebeb3f4669d4c8f9924248703c6'
def scenario(peers,label,condition):
 disks=sum(v['declaredDiskBytes'] or 0 for v in live);memories=sum(v['declaredMemoryBytes'] or 0 for v in live);ps=[]
 for p in peers:
  matches=[v for v in live if v['record'].get('agent_id')==p['agent_id'] and v['record'].get('conversation_id')==p['conversation_id']]
  d=max(0,p['diskBytes']-sum(v['declaredDiskBytes'] or 0 for v in matches));m=max(0,p['memoryBytes']-sum(v['declaredMemoryBytes'] or 0 for v in matches));disks+=d;memories+=m;ps.append({**p,'additionalDisk':d,'additionalMemory':m,'matchedRecords':[v['path'] for v in matches]})
 rd=spec['nativeDiskBytes']+4*GIB+disks+sourceD;rm=spec['nativeMemoryBytes']+2*GIB+memories+sourceM
 return {'label':label,'condition':condition,'peers':ps,'freeDiskBytes':x['freeDiskBytes'],'availableMemoryEstimateBytes':available,'requiredDiskBytes':rd,'requiredMemoryBytes':rm,'diskFitsAtRead':x['freeDiskBytes']>rd,'memoryFitsAtRead':available>rm,'diskHeadroomBytes':x['freeDiskBytes']-rd,'memoryHeadroomBytes':available-rm,'ownNativeDiskBytes':spec['nativeDiskBytes'],'ownNativeMemoryBytes':spec['nativeMemoryBytes'],'additionalOwnSourceDiskBytes':sourceD,'additionalOwnSourceMemoryBytes':sourceM,'OSDiskBytes':4*GIB,'OSMemoryBytes':2*GIB,'unknownMemory':'Retained explicitly with original policy; availability and all positive explicit forecasts apply.','admissionOrAllocation':False}
scenarios=[scenario(x['contextualPeerForecasts'],'CURRENT_HEADING_HELD_CONTEXT','Heading manual576/1792 is retained until explicit Root disposition. This is observation arithmetic only, not concurrent native authority.'),scenario(spec['peers'],'UNCHANGED_FROZEN_PEERS_AFTER_REQUIRED_DISPOSITIONS','Only after actual Heading ended-hold disposition and subsequent PDF512/512 source-stage closure return both peers to the frozen source-only forecasts. Those future boundaries are not claimed here.')]
prior=json.loads((D1/'ownership-mac1-r1.json').read_bytes());priorHeld=[v for v in prior['leases'] if not v['classification']['terminal']];currentByPath={v['path']:v for v in x['leases']};changedPrior=[]
for v in priorHeld:
 now=currentByPath.get(v['path'])
 if now is None or now['classification']['terminal']:changedPrior.append({'path':v['path'],'priorSHA256':v['sha256'],'currentSHA256':now['sha256'] if now else None,'currentClassification':now['classification'] if now else 'ABSENT_FROM_CURRENT_REGISTRY_READ','ownershipReleased':False})
jobmeta=write('actual-readonly-job-r2.json',(json.dumps(JOB,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode())
gz=gzip.compress(b,compresslevel=9,mtime=0);assert gzip.decompress(gz)==b;gzipmeta=write('ownership-mac1-r2.json.gz',gz)
proposal=json.loads((D1/'baseline10-execution-proposal-r1.json').read_bytes())
for label,p in [('actualAllocation',O/'root-allocation.json'),('actualLaunch',O/'launch-spec.json'),('GCPAttempt',B/'synchronized-dictionary-native-execution/baseline-r1-20261207')]:assert not os.path.lexists(p),(label,str(p))
report={'schema':'pinkha-dictionary-current-owner-capacity-source-path-review/2','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'ACTUAL_READ_ONLY_CLOSED_NATIVE_NOT_ALLOCATED','oneJob':'job_dd50a119267b','rawObservation':meta(D/'ownership-mac1-r2.json'),'rawTransport':meta(D/'ownership-audit-transport-r2.json'),'originalToolJob':jobmeta,'losslessPublicRawCopy':gzipmeta,'startedUTC':x['startedUTC'],'endedUTC':x['endedUTC'],'readerIdentity':{'pid':x['readerPid'],'pgid':x['readerPGID'],'terminalJSONAndStrictSSHExitZero':True,'independentNumericReaderAbsenceNotClaimed':True},'actualReadCommandCount':len(x['commands']),'allReadCommandsReapedAndNumericIDsAbsent':True,'readCommands':x['commands'],'actualSSH':t['rows'],'freshGCPSSHNumericAbsences':currentGCP,'noAdditionalMacInvocationForThisReport':True,'root':x['root'],'policies':x['policies'],'paths':x['paths'],'declaredCachePathSource':x['declaredCachePathSource'],'declaredCachePathsBefore':x['declaredCachePathsBefore'],'declaredCachePathsAfter':x['declaredCachePathsAfter'],'cacheMetadataStableObserved':True,'cacheMetadataObservations':24,'cacheContentReads':0,'coldWorkspaceAndControlAbsent':True,'canonicalAccountingSHA256':x['canonicalAccountingSHA256'],'leaseRecordCount':len(x['leases']),'terminalFiniteRecordCount':len(x['leases'])-len(live),'nonterminalRecords':live,'legacyPending67feRetainedAndCounted':True,'capacityOriginalControllerSHA256':H(cs.encode()),'capacityFunctionSHA256':H(capacitySource.encode()),'amountFunctionSHA256':H(amountSource.encode()),'capacityScenarios':scenarios,'knownHistoricalChange':{'priorRead':meta(D1/'ownership-mac1-r1.json'),'priorFreeDisk':prior['freeDiskBytes'],'currentFreeDisk':x['freeDiskBytes'],'priorNonterminalRecordsNowTerminalOrAbsent':changedPrior,'causeOfCapacityEvent':'UNCLAIMED; no cleanup or lease mutation by this lane.'},'processObservation':x['processObservation'],'notAdmission':True,'nativeInvocations':0,'sourceWritesOnMac':0,'gitWrites':0,'cacheWrites':0,'ownerRelease':False,'sourceFootprintMiB':{'disk':64,'memory':256},'unchangedNativeTuple':{'controller':meta(N/'run_original_anytypecore_baseline.py'),'spec':meta(N/'native-spec.json'),'launcher':meta(O/'gcp_launcher.py')},'readyToBind':proposal['grantMaterialization'],'existingPublicProposal':{'sourceCommit':'c491366d3cbfc59873ea758aa33ff16ce98ed15f','readbackLeaf':'15e636d4c79e10abe1e95888c5a8eb89fcaa6461','proposal':meta(D1/'baseline10-execution-proposal-r1.json'),'fullReadback':meta(D1/'public-full-readback-r1.json')},'queue':'Root: actual Heading ended-only disposition, then one separately granted PDF source512/512 stage and its actual closure, then one separately granted original Dictionary baseline10. No automatic retry/candidate.'}
r=write('current-observation-and-capacity-r2.json',(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode())
print(json.dumps({'report':r,'rawGzip':gzipmeta,'job':jobmeta,'sourceOnly':True,'capacitySummary':[{k:s[k]for k in ['label','freeDiskBytes','availableMemoryEstimateBytes','requiredDiskBytes','requiredMemoryBytes','diskFitsAtRead','memoryFitsAtRead']}for s in scenarios],'actualNativeFilesStillAbsent':True}))