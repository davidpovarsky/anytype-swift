import base64,datetime,hashlib,json,os,re,stat,zlib
from pathlib import Path
P=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/postflight-r1')
R=P/'readback';MIB=1024**2
def h(b):return hashlib.sha256(b).hexdigest()
def record(q):
 b=q.read_bytes();return {'path':str(q),'bytes':len(b),'sha256':h(b)}
tp=P/'document-filename-core12-r1-full-custody-independent.transport.json'
tb=tp.read_bytes();assert len(tb)==7279 and h(tb)=='97754ea152c4fe8725e07de7a14142d41e395009e9791550c32c9b7c83fc0458'
tr=json.loads(tb);assert tr['status']=='READBACK_CLOSED' and tr['exitCode']==0 and tr['allOwnedTransportProcessesClosed'] and tr['activePIDs']==[]
assert tr['nativeInvocations']==0 and tr['readOnlyRemote'] is True
assert tr['remoteSourceSHA256']=='46e4cf458a7e304d86e24c83cc2c15e161e61f9339c25cc0a226a255dceeec91'
assert tr['launcherSHA256']=='5fa384641791bddc7cdea0cd38a79681a5204bb2d10df867369762ba2e6fe51c'
sp=P/'document-filename-core12-r1-full-custody-independent.stdout';ep=P/'document-filename-core12-r1-full-custody-independent.stderr'
sb=sp.read_bytes();eb=ep.read_bytes();assert len(sb)<=4*MIB and eb==b''
value=json.loads(sb);assert {k:v for k,v in value.items() if k!='bundleZ'}==tr['remoteProof']
compressed=base64.b64decode(value['bundleZ'],validate=True);dc=zlib.decompressobj();bundle=dc.decompress(compressed,8*MIB+1)
assert dc.eof and not dc.unused_data and not dc.unconsumed_tail and len(bundle)<=8*MIB
assert len(bundle)==value['bundleBytes']==7435837 and h(bundle)==value['bundleSHA256']=='766c9b68371458de6b5cfad28e280685cb6f93576da8f6076c5beb727aeba29a'
rows=json.loads(bundle);expectedNames=set("""additional-inputs-after.json additional-inputs-before.json admission.json archive-manifest.json binary-manifest.json custody-lease.json dependency-after.json dependency-before.json dependency-git-bindings.json full-seal-result.json independent-closure.json inputs-after.json inputs-before.json launch-lease.json native-lease.json native-reconciliation.json native-test.log original-reference-git-bindings.json outer.json previous-native-result.json previous-punctuation-cache-custody.json previous-punctuation-source-after.json prior-native-independent-closure.json result-controller.json retained-punctuation-result-controller.json retained-punctuation-source-inputs.json retainedNumberedCandidate-native-result.json retainedOriginalNumberedBaseline-native-result.json retainedOriginalReference-native-result.json source-git-bindings.json spec.json storage-plan.json wrapper-launch-result.json""".split())
assert set(rows)==expectedNames and len(rows)==33 and set(q.name for q in R.iterdir())==expectedNames
declared={r['file']:r for r in tr['files']};assert set(declared)==expectedNames
raw={};parsed={};files=[]
for name,row in rows.items():
 assert '/' not in name and '\\' not in name and name not in ('.','..')
 b=base64.b64decode(row['base64'],validate=True);q=R/name
 assert len(b)==row['bytes']==declared[name]['bytes'] and h(b)==row['sha256']==declared[name]['sha256']
 assert q.is_file() and not q.is_symlink() and q.read_bytes()==b
 raw[name]=b;files.append(record(q))
 if name.endswith('.json'):parsed[name]=json.loads(b)
p=parsed['independent-closure.json'];seal=parsed['full-seal-result.json'];manifest=parsed['archive-manifest.json'];n=parsed['result-controller.json'];spec=parsed['spec.json'];recon=parsed['native-reconciliation.json'];prior=parsed['prior-native-independent-closure.json']
assert p['status']=='ACTUAL_CORE12_FULL_CUSTODY_AND_CLOSURE_VERIFIED' and p['allOwnObserverGroupsClosed'] and p['observerActivePIDs']==[]
assert p['observerPID']==p['observerPGID']==value['observerPID']==14670
assert len(raw['independent-closure.json'])==value['proofBytes']==414107 and h(raw['independent-closure.json'])==value['proofSHA256']=='0a44e2b08b8427b18e8bdd0c9389f9082e3ca67bacf6bd7ea927a2776e3a767e'
assert p['source']=='0852e47bc5894c28f8281c649c5c26557c207762' and n['source']==p['source']
assert p['sourceCount']==n['inputCount']==300 and p['dependencyCount']==n['dependencyCount']==417
assert p['referenceCount']==71 and p['referenceLogicalBytes']==239563156
assert n['resolveExit']==n['testExit']==0 and n['nativeAcceptance'] is True and n['ownedClosureVerified'] and n['retainedPunctuationStable']
assert n['inputsStable'] and n['dependencyStable'] and n['additionalInputsStable'] and n['artifactFiles']=={}
assert len(n['startedMethods'])==len(n['passedMethods'])==12 and n['startedMethods']==n['passedMethods'] and n['failedMethods']==[]
assert n['nativeCaseSummaries']==p['nativeCaseSummaries']==[['12','0','0']]*3
assert p['methods']['counts']=={'started':12,'passed':12,'failed':0} and p['methods']['failureLines']==[] and p['methods']['allTwelveMethodsPassed']
log=raw['native-test.log'].decode();assert h(raw['native-test.log'])=='2a148d01fb1c7a6f662e323ff24bc89f6e7ac69c35a20189d9b9c264fd7d72cc'
caseLines=[line for line in log.splitlines() if line.startswith('Test Case ')]
assert len(caseLines)==24
for method in n['startedMethods']:
 matches=[line for line in caseLines if ' '+method+']' in line]
 assert len(matches)==2 and 'started' in matches[0] and 'passed' in matches[1],(method,matches)
assert re.findall(r'Executed (\d+) tests?, with (\d+) failures? \((\d+) unexpected\)',log)==[('12','0','0')]*3
for before,after,count in [('inputs-before.json','inputs-after.json',300),('dependency-before.json','dependency-after.json',417),('additional-inputs-before.json','additional-inputs-after.json',71)]:
 assert raw[before]==raw[after] and len(parsed[before])==count
assert parsed['source-git-bindings.json']==p['sourceGitBindings'] and len(p['sourceGitBindings'])==300
assert parsed['dependency-git-bindings.json']==p['dependencyGitBindings'] and len(p['dependencyGitBindings'])==417
assert parsed['original-reference-git-bindings.json']==p['originalReferenceGitBindings'] and len(p['originalReferenceGitBindings'])==71
for name,row in p['sourceGitBindings'].items():assert parsed['inputs-before.json'][name]=={k:row[k] for k in ('bytes','sha256')}
assert len(parsed['binary-manifest.json'])==p['currentLiveAndSealedBinaryMembers']==38
assert p['artifactFiles']=={} and p['artifactCount']==p['artifactLogicalBytes']==0
assert p['productAcceptance']=='NOT_ASSERTED' and p['app2Status']=='NOT_RUN' and p['adapterAndPayloadAcceptance']=='NOT_ASSERTED'
assert p['actualComponentNativeAcceptance'] is True and p['validationScope']=='CORE_FILENAME_HELPER12_ONLY'
assert p['nativeReplays']==0 and p['nativeManualHoldReleased'] is False and p['rootRepositoryAccessed'] is False
assert h(raw['prior-native-independent-closure.json'])=='b26b786daf3b59ef32370e0dc1c3572689a5a46bf2f19e0c6be56d772d0af614'
assert p['historicalNativeRootSnapshotPreserved']['sha256']==h(raw['prior-native-independent-closure.json'])
assert len(p['retainedHistoricalBundles'])==4 and all(x['members']==38 and x['comparisonScope']=='SEALED_ONLY' for x in p['retainedHistoricalBundles'])
hist={x['source']:(x['actualMethods'],x['passedMethods'],x['failedMethods'],x['assertionFailures']) for x in p['retainedHistoricalBundles']}
assert hist=={'546644d4984b371a4fe528d1060e59468e67bf81':(2,0,2,20),'dd3724011258f5a8a748fee179ef511d71ecee02':(10,10,0,0),'0434644ea14d526e5e4583237deaa2022a9332f9':(1,1,0,0),'27759903b7abe28c75f732c30aea1fcfbc585099':(2,0,2,8)}
assert p['retainedPunctuation']==seal['retainedPunctuation']==recon['retainedPunctuation']
assert p['retainedPunctuation']['sourceCount']==297 and p['retainedPunctuation']['failedMethods']==2 and p['retainedPunctuation']['assertionFailures']==20 and p['retainedPunctuation']['artifactCount']==82
assert p['retainedPunctuationCases']==seal['retainedPunctuationCases']==recon['retainedPunctuationCases']
assert p['retainedPunctuationCases']['assertionFailures']==20 and len(p['retainedPunctuationCases']['cases'])==40
assert seal['status']=='CORE12_FULL_PACKET_SEALED' and seal['nativeExecuted'] is False and seal['nativeInvocations']==0 and seal['allOwnChildGroupsClosed'] and seal['ownActiveCount']==0 and seal['locksReleased']
assert seal['controllerPID']==seal['controllerPGID']==1801 and len(seal['ownRetired'])==46
assert seal['actualMethods']==seal['passedMethods']==12 and seal['failedMethods']==seal['assertionFailures']==seal['unexpectedFailures']==0
assert seal['sourceInputs']==300 and seal['dependencyInputs']==417 and seal['originalReferenceInputs']==71 and seal['executedBundleMembers']==38
assert seal['artifactFiles']==seal['artifactBytes']==0 and seal['fullMemberReadback'] and seal['nativeManualHoldReleased'] is False
assert len(raw['full-seal-result.json'])==1693245 and h(raw['full-seal-result.json'])=='9b3d990e0bf47012a4c7c1185cce0da623c742ff589a3f3f3b9e700bbbe8308b'
assert manifest['schema']=='pinkha-complete-tar-member-manifest/1' and manifest['nativeSource']==n['source'] and manifest['rawResultSHA256']==h(raw['result-controller.json'])
assert manifest['nativeOutcome']=='ORIGINAL_CORE12_12_PASS_0_ASSERTIONS_0_UNEXPECTED' and manifest['noNativeReplay'] is True and manifest['productAcceptance']=='NOT_ASSERTED'
members=manifest['members'];assert len(members)==manifest['nodeCount']==1177
assert sum(x['type']=='file' for x in members.values())==manifest['regularFiles']==987
assert sum(x.get('bytes',0) for x in members.values())==manifest['regularBytes']==313910955
assert p['fullArchiveReadback']=={'nodeCount':1177,'regularFiles':987,'regularBytes':313910955,'allBytesAndMetadataExact':True,'currentPhaseAndMetadataTreesExact':True}
assert p['packet']['bytes']==seal['packet']['bytes']==34225505 and p['packet']['sha256']==seal['packet']['sha256']=='3b7316b8c5c9873d3468beb40492170e628c1c62f996733724dd30d9d11da474'
assert p['manifest']['sha256']==h(raw['archive-manifest.json'])==seal['manifest']['sha256']=='bf3347df5ec370c3412dec22ffe726834e55e9567359a5ff8794f47bca3f48b8'
def closed(x):return x['pidProbe']==x['groupProbe']=='ESRCH' and x['groupMembers']==[]
for key,count in [('nativeProcessObservations',5),('sealerProcessObservations',47),('priorNativeAndObserverObservations',28),('freshObserverChildren',20)]:
 assert len(p[key])==count and all(closed(x) for x in p[key])
assert len(p['observerChildren'])==20 and all(x['retired'] and x['wait4ReapedExactOwnPID'] and x['groupObservationAfterRetirement']==[] and x['exit']==0 for x in p['observerChildren'])
assert p['locksReleasedAfterRead'] and len(p['fourLocks'])==4 and all(x['availableBeforeRead'] and x['heldDuringRead'] for x in p['fourLocks'])
for name in ('native-lease.json','launch-lease.json'):
 q=parsed[name];assert q['state']=='finished' and q['closure_state']=='verified' and not q.get('closure_pending',False) and q['exit']==0
cl=parsed['custody-lease.json'];assert cl==p['custodyLeaseValue'] and cl['state']=='finished' and cl['closure_state']=='verified' and cl['closure_pending'] is False and cl['nativeInvocations']==0 and cl['outcome']=='CORE12_FULL_PACKET_SEALED' and cl['parentNativeManualHoldReleased'] is False
assert cl['pid']==cl['pgid']==1801 and h(raw['custody-lease.json'])=='35af390aa15e47f2c9fb1338369d82598b1c5442be27b691f1b31bb78b9c7117'
intent=json.loads((P/'one-full-custody-independent-read-intent-r1.json').read_bytes())
sealerIntent=json.loads((P.parent/'one-full-custody-intent-r1.json').read_bytes())
targets=[('observerController',intent['pid'],intent['pgid']),('observerSSH',tr['sshPID'],tr['sshPGID']),('sealerController',sealerIntent['pid'],sealerIntent['pgid']),('sealerSSH',2212740,2212740)]
processes=[]
for d in Path('/proc').iterdir():
 if not d.name.isdigit():continue
 try:s=(d/'stat').read_text()
 except (FileNotFoundError,ProcessLookupError):continue
 f=s[s.rfind(')')+2:].split()
 if len(f)>2:processes.append((int(d.name),int(f[2])))
fresh=[]
for label,pid,pgid in targets:
 q={'kind':label,'numericPID':pid,'numericPGID':pgid,'groupMembers':sorted(p for p,g in processes if g==pgid)}
 for key,fn,num in [('pidProbe',os.kill,pid),('groupProbe',os.killpg,pgid)]:
  try:fn(num,0);q[key]='PRESENT'
  except ProcessLookupError:q[key]='ESRCH'
  except PermissionError:q[key]='EPERM'
 fresh.append(q)
assert all(closed(x) for x in fresh)
job=json.loads("{\"id\":\"job_3f2e84217649\",\"type\":\"job_result\",\"source\":\"script_run@host_d9371d7904a92eba\",\"severity\":\"info\",\"tool\":\"script_run\",\"host\":\"host_d9371d7904a92eba\",\"status\":\"succeeded\",\"exit_code\":0,\"created_at\":1796672945.6107266,\"started_at\":\"2026-12-07T19:49:05.640309+00:00\",\"finished_at\":\"2026-12-07T19:49:14.174267+00:00\",\"duration_s\":8.53,\"error\":null,\"output_truncated\":false,\"timeout_s\":210,\"read\":false,\"notified\":{\"telegram\":null,\"resend\":null},\"notify_spec\":{},\"output\":\"{\\\"status\\\": \\\"READBACK_CLOSED\\\", \\\"exitCode\\\": 0, \\\"receipt\\\": \\\"/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/postflight-r1/document-filename-core12-r1-full-custody-independent.transport.json\\\", \\\"sha256\\\": \\\"97754ea152c4fe8725e07de7a14142d41e395009e9791550c32c9b7c83fc0458\\\", \\\"allOwnedTransportProcessesClosed\\\": true, \\\"remoteProof\\\": {\\\"status\\\": \\\"ACTUAL_CORE12_FULL_CUSTODY_AND_CLOSURE_VERIFIED\\\", \\\"nativeReplays\\\": 0, \\\"proofPath\\\": \\\"/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/document-filename-core12-r1-full-custody-independent-closure.json\\\", \\\"proofBytes\\\": 414107, \\\"proofSHA256\\\": \\\"0a44e2b08b8427b18e8bdd0c9389f9082e3ca67bacf6bd7ea927a2776e3a767e\\\", \\\"bundleBytes\\\": 7435837, \\\"bundleSHA256\\\": \\\"766c9b68371458de6b5cfad28e280685cb6f93576da8f6076c5beb727aeba29a\\\", \\\"artifactCount\\\": 0, \\\"artifactLogicalBytes\\\": 0, \\\"observerPID\\\": 14670, \\\"observerPGID\\\": 14670}, \\\"actualAdmission\\\": null, \\\"error\\\": null, \\\"closureError\\\": null}\"}");assert job['id']=='job_3f2e84217649' and job['exit_code']==0 and job['status']=='succeeded' and job['output_truncated'] is False
jobFile=P/'actual-full-custody-independent-job-r1.json'
jobBytes=(json.dumps({'schema':'pinkha-core12-full-custody-independent-job/1','job':job,'transport':record(tp),'manualHoldReleased':False},sort_keys=True,indent=2)+'\n').encode()
report={'schema':'pinkha-core12-actual-full-custody-gcp-verification/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'ALL_33_RAW_DOCS_AND_EXECUTED_MAC_CUSTODY_PROOF_GCP_VERIFIED','source':'0852e47bc5894c28f8281c649c5c26557c207762','actualCounts':p['methods']['counts'],'rawCaseSummaries':p['nativeCaseSummaries'],'fullRawFiles':files,'fullRawFileCount':len(files),'fullRawBytes':sum(x['bytes'] for x in files),'fullEnvelope':{'bytes':len(bundle),'sha256':h(bundle),'capBytes':8*MIB,'headroomBytes':8*MIB-len(bundle),'completeStrictBase64ZlibJSONRoundtrip':True},'stdout':record(sp),'stderr':record(ep),'transport':record(tp),'manifest':record(R/'archive-manifest.json'),'packet':seal['packet'],'fullArchiveReadbackByExecutedMacObserver':p['fullArchiveReadback'],'archiveCopiedToGCP':False,'newGCPPhysicalArchiveStreamPerformed':False,'sourceCount':300,'dependencyCount':417,'referenceCount':71,'referenceBytes':239563156,'currentBundleMembers':38,'currentArtifacts':0,'historicalBundles':p['retainedHistoricalBundles'],'retainedPunctuation':{'methods':2,'passed':0,'failed':2,'assertionFailures':20,'sourceCount':297,'artifacts':82,'fullCases':40},'fullHistoricalRootSnapshot':p['historicalNativeRootSnapshotPreserved'],'freshRootReadPerformed':False,'sealerIdentities':p['sealerProcessObservations'],'priorNativeAndObserverIdentities':p['priorNativeAndObserverObservations'],'nativeIdentities':p['nativeProcessObservations'],'observerChildren':p['observerChildren'],'freshObserverChildren':p['freshObserverChildren'],'fourLocks':p['fourLocks'],'locksReleasedAfterRead':True,'finishedLeaseFiles':[record(R/x) for x in ('native-lease.json','launch-lease.json','custody-lease.json')],'nativeLeaseClosurePendingFields':{name:{'present':'closure_pending' in parsed[name],'value':parsed[name].get('closure_pending')} for name in ('native-lease.json','launch-lease.json')},'freshGCP':fresh,'observerSelfClosure':'Synchronous exact strict SSH exit0 plus all20 owned children absent; no separate fresh Mac self-PID probe claimed','observerPID':14670,'observerPGID':14670,'manualPDFHeldMiB':[1184,1792],'manualHoldReleased':False,'nativeReplay':False,'physicalBytesFreed':0,'app2':'NOT_RUN','adapterAndPayloadAcceptance':'NOT_ASSERTED','productAcceptance':'NOT_ASSERTED','scope':'CORE_FILENAME_HELPER12_ONLY','rawJob':{'path':str(jobFile),'bytes':len(jobBytes),'sha256':h(jobBytes)}}
reportFile=P/'actual-full-custody-raw-and-gcp-closure-r1.json';reportBytes=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
for q,b in [(jobFile,jobBytes),(reportFile,reportBytes)]:
 with q.open('xb') as f:f.write(b)
print(json.dumps({'status':report['status'],'report':record(reportFile),'job':record(jobFile),'fullRawFileCount':33,'fullRawBytes':report['fullRawBytes'],'fullEnvelopeBytes':len(bundle),'freshGCP':fresh,'observerChildren':20,'sealerIdentities':47,'priorIdentities':28,'manualHoldReleased':False}))
