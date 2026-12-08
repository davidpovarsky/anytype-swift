import ast,base64,datetime,errno,hashlib,json,os,pathlib,shlex,stat
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'atomic-storage-release-preclaim';D=A/'native-outer-r6-protoc-extraction-candidate/candidate'
E=B/'atomic-storage-native-execution/candidate-r5-pcm-tmp-20261208-f4487ab8'
F=A/'candidate-r5-control-staging-failure-r1'
assert not os.path.lexists(F)
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def info(p,b):return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlobSHA':blob(b)}
def read(p):
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_size<=2*1024**2
 b=p.read_bytes();q=p.lstat();assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(q.st_dev,q.st_ino,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
 return b
def enc(v):return (json.dumps(v,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()
terminal=json.loads("{\"ok\":true,\"job\":{\"id\":\"job_f70ebb6e757c\",\"type\":\"job_result\",\"source\":\"script_run@host_d9371d7904a92eba\",\"severity\":\"warning\",\"tool\":\"script_run\",\"host\":\"host_d9371d7904a92eba\",\"status\":\"failed\",\"exit_code\":2,\"created_at\":1796715634.2078092,\"started_at\":\"2026-12-08T07:40:34.228493+00:00\",\"finished_at\":\"2026-12-08T07:40:38.395495+00:00\",\"duration_s\":4.17,\"error\":null,\"output_truncated\":false,\"timeout_s\":2700,\"read\":false,\"notified\":{\"telegram\":null,\"resend\":null},\"notify_spec\":{},\"output\":\"{\\\"oneUseMarker\\\": \\\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r6-protoc-extraction-candidate/candidate/one-use-dispatch-start-r6.json\\\", \\\"localPID\\\": 2707606, \\\"status\\\": \\\"EXACT_LOCAL_EXEC_REQUESTED_REMOTE_ADMISSION_UNKNOWN\\\"}\\n{\\\"status\\\": \\\"ACTUAL_CANDIDATE_RESULT_AND_BOTH_HOST_CLOSURES_RETAINED\\\", \\\"exitCode\\\": 2, \\\"receipt\\\": \\\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-native-execution/candidate-r5-pcm-tmp-20261208-f4487ab8/receipt.json\\\", \\\"allLocalProcessesClosed\\\": true, \\\"allRemoteProcessesClosed\\\": true, \\\"nativeResult\\\": {\\\"error\\\": {\\\"message\\\": \\\"\\\", \\\"traceback\\\": \\\"Traceback (most recent call last):\\\\n  File \\\\\\\"<string>\\\\\\\", line 135, in <module>\\\\nAssertionError\\\\n\\\", \\\"type\\\": \\\"AssertionError\\\"}, \\\"nativeDispatched\\\": false, \\\"status\\\": \\\"CONTROL_STAGING_FAILED_RETAINED\\\", \\\"tests_run\\\": 0}, \\\"error\\\": null, \\\"remoteClosureReadError\\\": null}\"}}")
assert terminal['ok'] and terminal['job']['id']=='job_f70ebb6e757c' and terminal['job']['exit_code']==2 and terminal['job']['duration_s']==4.17 and terminal['job']['output_truncated'] is False
expected_names={'actual-remote-closure-input.py','actual-remote-closure.stderr','actual-remote-closure.stdout','control-payload.json','one-native-launch.stderr','one-native-launch.stdout','receipt.json'}
assert {p.name for p in E.iterdir()}==expected_names
data={p.name:read(p)for p in sorted(E.iterdir())}
receipt=json.loads(data['receipt.json']);assert len(data['receipt.json'])==39930 and sha(data['receipt.json'])=='edb6986b33263622fbbc26ad233a8685fa1a632a8d116579a821dd7df2119267'
assert receipt['state']=='finished' and receipt['exitCode']==2 and receipt['closure_pending'] is False
assert receipt['allLocalProcessesClosed'] is True and receipt['allRemoteProcessesClosed'] is True
assert receipt['nativeResult']['nativeDispatched'] is False and receipt['nativeResult']['tests_run']==0 and receipt['nativeResult']['status']=='CONTROL_STAGING_FAILED_RETAINED'
assert receipt['compilerCommands']==receipt['generatorInvocations']==receipt['deviceActions']==receipt['nativeTestsByGCP']==0
bs=json.loads(data['one-native-launch.stdout'])['bootstrap']
assert bs['pid']==bs['pgid']==10718 and bs['childrenSpawned']==0 and bs['handoffStarted'] is False and bs['files']=={}
assert bs['kernelSelfMaxRSSBytes']==18841600 and bs['nativeTestsByBootstrap']==0
closure=json.loads(data['actual-remote-closure.stdout'])
assert closure==receipt['remoteSnapshot'] and closure['allOriginalProcessesClosed'] is True and closure['signalsSent'] is False
assert closure['processes']==[{'groupAbsent':True,'historicalClosedIdentityDoesNotReacquireOwnership':False,'label':'actual-bootstrap','pgid':10718,'pid':10718,'pidAbsent':True,'requiredCurrentClosure':True,'signalsSent':False}]
assert data['one-native-launch.stderr']==data['actual-remote-closure.stderr']==b''
payload=json.loads(data['control-payload.json']);assert len(payload['files'])==15 and sha(data['control-payload.json'])=='99bd61560fe368811bc7c09f23ced1c1c1cc100131cd6841b533fd496bffd6dc'
allocation=json.loads(base64.b64decode(payload['files']['root-allocation.json']['base64'],validate=True))
actual_code=shlex.split(receipt['commands'][0]['argv'][-1])[2];actual_tree=ast.parse(actual_code)
cfg=json.loads(ast.literal_eval(actual_tree.body[1].value.args[0]))
bootstrap=read(D/'control_bootstrap.py');assert sha(bootstrap)=='b12fb565e686d748aa4bbc892a2cd3754e55cb0663343a8ccd2af24024de415b'
assert actual_code.endswith(bootstrap.decode()) and actual_code.splitlines()[134]=='        assert allocation[key]==expected_value'
ns={'CFG':cfg,'obj':payload,'MIB':1024**2}
for n in ast.parse(bootstrap).body:
 if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
  try:ns[n.targets[0].id]=ast.literal_eval(n.value)
  except (ValueError,TypeError):pass
loop=[n for n in ast.walk(ast.parse(bootstrap))if isinstance(n,ast.For)and ast.unparse(n.target)=='(key, expected_value)']
assert len(loop)==1 and isinstance(loop[0].iter,ast.Call) and isinstance(loop[0].iter.func,ast.Attribute) and loop[0].iter.func.attr=='items' and isinstance(loop[0].iter.func.value,ast.Dict)
expected=eval(compile(ast.Expression(loop[0].iter.func.value),'exact-original-bootstrap-allocation-dict','eval'),{'__builtins__':{}},ns)
mismatches=[{'key':key,'actualAllocationValue':allocation[key],'expectedBootstrapValue':val}for key,val in expected.items()if allocation[key]!=val]
assert mismatches==[{'key':'controllerSHA256','actualAllocationValue':'0267fe79e81af8a2e57c801faf817591edeb315ef49fcfb8d360482e2510ea26','expectedBootstrapValue':'a69bf1947c553e972c092739ceb571f20a8d0c0a6e54b4abdf5d69f3fb49e3bd'}]
originals=json.loads("{\"actualCfgIdentities\":{\"allocationSHA256\":\"62a428bdb5ab65712d06dfe4ffdb6c9a7ea1538b234775a8ec39fd296832153f\",\"attempt\":\"candidate-r5-pcm-tmp-20261208-f4487ab8\",\"bootstrapSHA256\":\"b12fb565e686d748aa4bbc892a2cd3754e55cb0663343a8ccd2af24024de415b\",\"cancelReaderSHA256\":\"176155b4c0c13d00f3f77b5568d83677b02d08257dbf0130e48ec76f33a57ecb\",\"closureReaderSHA256\":\"b4c6b4756d9045535cc9e5acf20aaeff0d42df8d56b3eb758045cc773f9d595c\",\"control\":\"/Users/m1/builds/pinkha-next-atomic-storage-controls-r5-pcm-tmp-255b921a-f4487ab8/native-candidate-r5-pcm-tmp\",\"controllerSHA256\":\"0267fe79e81af8a2e57c801faf817591edeb315ef49fcfb8d360482e2510ea26\",\"launcherSHA256\":\"023cadd6f94b296ec3323ec23d6c8a4325dc54cab6d1639a9e1ceec096f2e2fc\",\"nativeSpecSHA256\":\"aac51595e8c1548ed7d01802c94f077c36f8dc4f06e5f5793a29874590e8f6aa\",\"payloadSHA256\":\"99bd61560fe368811bc7c09f23ced1c1c1cc100131cd6841b533fd496bffd6dc\",\"rootSourceReviewSHA256\":\"5d986cd81e6332591cdf5880feedfe154da261d41fc05b2c06e1f1dc50adb6a6\",\"routeBindingSHA256\":\"5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4\",\"supervisorSHA256\":\"d811d3ad195c25096c36a030a6e1209dfb852279376e80b876954d6ba9dcd328\"},\"runtimeConsumers\":[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r6-protoc-extraction-candidate/candidate/control_bootstrap.py\",\"bytes\":12878,\"sha256\":\"b12fb565e686d748aa4bbc892a2cd3754e55cb0663343a8ccd2af24024de415b\",\"moduleIdentityConstants\":[{\"targets\":[\"SOURCE\"],\"value\":\"e1d56f2a1474cb486e1acd475670470fe6b7be5a\",\"lineno\":11},{\"targets\":[\"CONTROL_SHA\"],\"value\":\"a69bf1947c553e972c092739ceb571f20a8d0c0a6e54b4abdf5d69f3fb49e3bd\",\"lineno\":12}],\"oldControllerOccurrences\":[[12,\"CONTROL_SHA=\\\"a69bf1947c553e972c092739ceb571f20a8d0c0a6e54b4abdf5d69f3fb49e3bd\\\"\"]]},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r6-protoc-extraction-candidate/candidate/remote_supervisor.py\",\"bytes\":19775,\"sha256\":\"d811d3ad195c25096c36a030a6e1209dfb852279376e80b876954d6ba9dcd328\",\"moduleIdentityConstants\":[{\"targets\":[\"SOURCE\"],\"value\":\"e1d56f2a1474cb486e1acd475670470fe6b7be5a\",\"lineno\":22},{\"targets\":[\"CONTROLLER_SHA\"],\"value\":\"a69bf1947c553e972c092739ceb571f20a8d0c0a6e54b4abdf5d69f3fb49e3bd\",\"lineno\":23}],\"oldControllerOccurrences\":[[23,\"CONTROLLER_SHA = \\\"a69bf1947c553e972c092739ceb571f20a8d0c0a6e54b4abdf5d69f3fb49e3bd\\\"\"]]},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r6-protoc-extraction-candidate/candidate/gcp_launcher.current-role-r1.py\",\"bytes\":26460,\"sha256\":\"023cadd6f94b296ec3323ec23d6c8a4325dc54cab6d1639a9e1ceec096f2e2fc\",\"moduleIdentityConstants\":[{\"targets\":[\"SOURCE\"],\"value\":\"e1d56f2a1474cb486e1acd475670470fe6b7be5a\",\"lineno\":15},{\"targets\":[\"CONTROLLER_SHA\"],\"value\":\"0267fe79e81af8a2e57c801faf817591edeb315ef49fcfb8d360482e2510ea26\",\"lineno\":16},{\"targets\":[\"NATIVE_SPEC_SHA\"],\"value\":\"aac51595e8c1548ed7d01802c94f077c36f8dc4f06e5f5793a29874590e8f6aa\",\"lineno\":17},{\"targets\":[\"SUPERVISOR_SHA\"],\"value\":\"d811d3ad195c25096c36a030a6e1209dfb852279376e80b876954d6ba9dcd328\",\"lineno\":18},{\"targets\":[\"BOOTSTRAP_SHA\"],\"value\":\"b12fb565e686d748aa4bbc892a2cd3754e55cb0663343a8ccd2af24024de415b\",\"lineno\":19},{\"targets\":[\"CANCEL_SHA\"],\"value\":\"176155b4c0c13d00f3f77b5568d83677b02d08257dbf0130e48ec76f33a57ecb\",\"lineno\":20},{\"targets\":[\"SNAPSHOT_SHA\"],\"value\":\"b4c6b4756d9045535cc9e5acf20aaeff0d42df8d56b3eb758045cc773f9d595c\",\"lineno\":21}],\"oldControllerOccurrences\":[]},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r6-protoc-extraction-candidate/candidate/read_native_closure.py\",\"bytes\":10566,\"sha256\":\"b4c6b4756d9045535cc9e5acf20aaeff0d42df8d56b3eb758045cc773f9d595c\",\"moduleIdentityConstants\":[],\"oldControllerOccurrences\":[]},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r6-protoc-extraction-candidate/candidate/cancel_native.py\",\"bytes\":2802,\"sha256\":\"176155b4c0c13d00f3f77b5568d83677b02d08257dbf0130e48ec76f33a57ecb\",\"moduleIdentityConstants\":[],\"oldControllerOccurrences\":[]},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-acceptance-source-r6-protoc-extraction-candidate/candidate/run_original_anytypecore_baseline.py\",\"bytes\":85561,\"sha256\":\"0267fe79e81af8a2e57c801faf817591edeb315ef49fcfb8d360482e2510ea26\",\"moduleIdentityConstants\":[],\"oldControllerOccurrences\":[]}]}")
for row in originals['runtimeConsumers']:
 p=pathlib.Path(row['path']);b=read(p);assert len(b)==row['bytes'] and sha(b)==row['sha256']
 assert [(i+1,line)for i,line in enumerate(b.decode().splitlines())if 'a69bf1947c553e972c092739ceb571f20a8d0c0a6e54b4abdf5d69f3fb49e3bd' in line]==[tuple(x)for x in row['oldControllerOccurrences']]
markerraw=read(D/'one-use-dispatch-start-r6.json')
marker,used=json.JSONDecoder().raw_decode(markerraw.decode());trailer=markerraw.decode()[used:]
assert trailer=='\\n'
assert marker['pid']==2707606 and marker['grantSHA256']=='66e9578fc514f4da97bef96a5964dfee1f0e8e8060399b863130dc3786779000'
observations=[]
for pid,pgid,label in [(marker['pid'],marker['pgid'],'actual-GCP-launcher')]+[(x['pid'],x['pgid'],x['label'])for x in receipt['commands']]:
 states=[]
 for value,group in [(pid,False),(pgid,True)]:
  try:
   (os.killpg if group else os.kill)(value,0);state='PRESENT'
  except ProcessLookupError:state='ESRCH'
  except PermissionError:state='EPERM'
  states.append(state)
 observations.append({'label':label,'pid':pid,'pgid':pgid,'pidState':states[0],'groupState':states[1],'signalNumber':0,'noOwnershipReacquired':True})
assert all(x['pidState']=='ESRCH'and x['groupState']=='ESRCH'for x in observations)
diagnosis={'schema':'pinkha.atomic-r5-actual-bootstrap-controller-digest-failure-diagnosis/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'actualExecutedLine':135,'lineText':actual_code.splitlines()[134],'soleActualIdentityMismatch':mismatches,'expectedOriginalAllocationIdentityDictionary':expected,'actualAllocation':allocation,'actualCFGIdentities':originals['actualCfgIdentities'],'fullSixRuntimeConsumerSourceInventory':originals['runtimeConsumers'],'exactSameStaleModuleDigestAlsoInSupervisor':True,'actualBootstrapBody':info(D/'control_bootstrap.py',bootstrap),'actualExecutedCodeBytes':len(actual_code.encode()),'actualExecutedCodeSHA256':sha(actual_code.encode()),'sourceWorkspaceAssertionAlreadyPassed':True,'diskAdmissionNotReached':True,'controlDirectoryCreationNotReached':True,'bootstrapControlFilesWritten':0,'NativeControllerNotDispatched':True,'NativeTestsRun':0,'original15PayloadMembershipCorrect':True,'RootGrantConsumedOnce':True,'noSourceRepairOrRuntimeRetryPerformed':True,'originalAssertionsRemainUnchanged':True,'permittedNext':'Only under next exact Root source allocation: propagate current executable controller identity into both original bootstrap/supervisor constants and strictly dependent digests; retain every original guard/helper/fixture and use the required fresh one-use namespaces.'}
outputs={F/'execution'/name:body for name,body in data.items()}
outputs[F/'terminal-tool-result.json']=enc(terminal)
outputs[F/'source-identity-dependency-diagnosis-r1.json']=enc(diagnosis)
outputs[F/'one-use-dispatch-start-r6.original.json']=markerraw
outputs[F/'actual-sentinel-one-use-invoker-r6.original.py']=read(D/'actual-sentinel-one-use-invoker-r6.py')
outputs[F/'actual-one-candidate-submission-r6.json']=read(D/'actual-one-candidate-submission-r6.json')
outputs[F/'final-one-use-dispatch-public-readback-r6.json']=read(D/'final-one-use-dispatch-public-readback-r6.json')
report={'schema':'pinkha.atomic-r5-complete-actual-control-staging-failure/1','atUTC':diagnosis['atUTC'],'agent':'agent-8af61d3d52e94198b2d2a0e250635bbb','run':'chat-f4487ab8e6b34c8dabbdda5d676e76ed','task':'1221258535194862','job':'job_f70ebb6e757c','actualExit':2,'actualDurationSeconds':4.17,'actualStart':terminal['job']['started_at'],'actualFinish':terminal['job']['finished_at'],'nativeDispatched':False,'tests_run':0,'actualCases':None,'nativeAcceptance':False,'candidateProductOutcome':'NOT_RUN','sourceFailure':'Original bootstrap and supervisor retain N5 a69 controller constant while current R6 controller/allocation use0267. The unchanged bootstrap assertion prevented any control/native write.','actualGCPReceipt':info(E/'receipt.json',data['receipt.json']),'fullOriginalExecutionFiles':[info(E/name,body)for name,body in data.items()],'completeBootstrapStdout':bs,'completeOriginalMacClosure':closure,'originalSSHClosures':receipt['localClosure'],'freshGCPLocalZeroSignalObservations':observations,'newMacObservation':False,'currentGCPObserver':{'pid':os.getpid(),'pgid':os.getpgrp(),'selfAbsenceClaimed':False},'markerUnmodifiedTrailingBytes':{'hex':trailer.encode().hex(),'meaning':'Original consumed invoker wrote literal backslash-n after JSON; full bytes preserved, raw_decode used only to observe actor identity. No marker rewrite or retry.'},'sourceDiagnosis':info(F/'source-identity-dependency-diagnosis-r1.json',outputs[F/'source-identity-dependency-diagnosis-r1.json']),'currentHeldMiB':[2720,2304],'resourceRelease':False,'automaticRetry':False,'grantConsumed':'66e9578fc514f4da97bef96a5964dfee1f0e8e8060399b863130dc3786779000','priorQualifiedFailingBaseline0397Preserved':True}
outputs[F/'complete-failure-intake-r1.json']=enc(report)
outputs[F/'ACTUAL_FAILURE.md']=("""# Atomic candidate: actual control-staging failure

The sole authorized job f70ebb ended with exit2 after4.17seconds. The original bootstrap rejected the controller identity before disk admission, control-directory creation, supervisor exec or Native. The candidate's ten methods were not run.

The actual payload contains the correct fifteen files and controller0267. Both original bootstrap and supervisor still pin the prior N5 controllera69. The exact executed allocation comparison has one mismatch: controllerSHA256. This dependent executable identity was not propagated when the accepted sampler changed the controller. All original guards remain intact.

The complete original seven-file GCP execution record and tool terminal result are retained. Bootstrap10718 spawned no children; the original independent remote-closure mechanism observed its PID/PGID absent. Both original GCP SSH children and the launcher are closed in their recorded lifecycle and fresh zero-signal observation. No new Mac query occurred. The current observer does not claim its own absence.

Grant66e957 is consumed. No retry or product pass is claimed, and the current2720/2304 commitment is held until Root disposition. The qualified failing baseline0397 and all historical failures remain unchanged.
""").encode()
authorp=F/'capture-complete-original-failure-r1.py';outputs[authorp]=pathlib.Path(__file__).read_bytes()
F.mkdir(mode=0o700)
for p,b in outputs.items():
 p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 with p.open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert read(p)==b
rows=[info(p,b)for p,b in outputs.items()]
index={'schema':'pinkha.atomic-r5-actual-control-failure-publication/1','parentCommit':'a7ecc4e700d50f191c7b0509314ea7a08013e8c3','rows':rows,'fileCount':len(rows),'totalBytes':sum(x['bytes']for x in rows),'newMacActions':0,'newNativeInvocations':0,'originalJobAlreadyFailed':True}
ip=F/'publication-input-r1.json';ib=enc(index)
with ip.open('xb')as f:f.write(ib);f.flush();os.fsync(f.fileno())
print(json.dumps({'failureIntake':info(F/'complete-failure-intake-r1.json',outputs[F/'complete-failure-intake-r1.json']),'diagnosis':info(F/'source-identity-dependency-diagnosis-r1.json',outputs[F/'source-identity-dependency-diagnosis-r1.json']),'publication':info(ip,ib),'filesIncludingIndex':len(rows)+1,'totalBytesIncludingIndex':index['totalBytes']+len(ib),'soleMismatch':mismatches,'freshGCPLocalClosure':observations,'MacActions':0,'NativeRetries':0}))
