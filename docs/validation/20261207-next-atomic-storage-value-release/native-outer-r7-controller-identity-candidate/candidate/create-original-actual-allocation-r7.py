import ast,datetime,difflib,hashlib,json,os,stat,subprocess,re,base64
from pathlib import Path
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'atomic-storage-release-preclaim';N=A/'native-acceptance-source-r7-controller-identity-candidate';O=A/'native-outer-r7-controller-identity-candidate';D=O/'candidate'
EXACT_CONTEXT={"grantSHA256":"a95745a1bb2258119be70cff7e2e39a4bf8816b0a21c2632893d78544d2338d2","grantFilename":"root-one-original-atomic-candidate10-grant-r6.json","grantBytes":19669,"currentRoleFloor":{"bytes":2112,"path":"/mnt/development/projects/evidence/pinkha-next-255b921a/current-native-role-dispositions-20261208-0724-r1/root-current-held-role-floor-with-atomic-candidate-r6-r1.json","sha256":"e435fa5d80e40bc2132bffec7fa849a527b54dd5ba4acd93e01e51213149e602"},"publicationParent":"1b795d62543e1b781806001cf53c8b52a44f61fe"}
GRANT=EXACT_CONTEXT['grantSHA256']
original_author=A/'native-outer-r3-current-engine-identity/create-root-review-binding-r1.py'
author_bytes=original_author.read_bytes()
assert len(author_bytes)==43985 and hashlib.sha256(author_bytes).hexdigest()=='7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb'
names={'sha','blob','ident','read','info','encoded','transform','functions','reviews'}
tree=ast.parse(author_bytes);defs=[x for x in tree.body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)) and x.name in names]
assert len(defs)==9
exec(compile(ast.Module(body=defs,type_ignores=[]),str(original_author),'exec'),globals())
grantp=D/EXACT_CONTEXT['grantFilename']
grantb=read(grantp);assert len(grantb)==EXACT_CONTEXT['grantBytes'] and sha(grantb)==GRANT
g=json.loads(grantb)
assert g['ownerAgent']=='agent-8af61d3d52e94198b2d2a0e250635bbb' and g['ownerRun']=='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
assert g['maximumInvocations']==1 and g['automaticRetry'] is False and g['candidateAuthorized'] is True
assert g['resourcesMiB']['ownNewTotal']==[2720,2304] and g['resourcesMiB']['ownSource']==[160,256] and g['resourcesMiB']['ownNative']==[2560,2048]
assert g['authorized'] is True and g['status']=='ONE_ORIGINAL_CANDIDATE_ATTEMPT_AUTHORIZED_SUBJECT_TO_FRESH_ORIGINAL_ADMISSION'
assert g['attempt']=='candidate-r6-controller-identity-20261208-f4487ab8' and g['source']=='e1d56f2a1474cb486e1acd475670470fe6b7be5a'
assert g['runtime']['SentinelSeconds']==2700 and g['runtime']['outerSeconds']==2640
assert g['runtime']['supervisorMaximumRSSBytes']==48*1024**2
binding_reviewp=O/'root-review-binding-r7.json';binding_reviewb=read(binding_reviewp)
assert len(binding_reviewb)==192574 and sha(binding_reviewb)=='e0e00759af9a3755acc0ca1fe53a2cf59ea2b4e3b4a25bda7f7cd5755a97a11f'
assert json.loads(binding_reviewb)['fullOriginal15FieldIdentityCheckAfterReviewBinding']['allFieldsMatchAfterCurrentRootSourceReviewBinding'] is True
heldp=Path(EXACT_CONTEXT['currentRoleFloor']['path']);heldb=read(heldp)
assert len(heldb)==EXACT_CONTEXT['currentRoleFloor']['bytes'] and sha(heldb)==EXACT_CONTEXT['currentRoleFloor']['sha256']
held=json.loads(heldb)
assert g['currentRoleFloor']==EXACT_CONTEXT['currentRoleFloor']
assert held['schema']=='pinkha.root-current-held-role-floor/1'
assert held['totalDiskMiB']==3104 and held['totalMemoryMiB']==3072
assert {r['role']:[r['diskMiB'],r['memoryMiB']]for r in held['roles']}=={'root':[256,256],'engine':[64,256],'research':[64,256],'atomic':[2720,2304]}
assert held['sourceRolesMiB']['atomic']==[160,256]
assert len(held['nativeAllocations'])==1 and held['nativeAllocations'][0]['attempt']==g['attempt']
assert held['nativeAllocations'][0]['diskMiB']==2560 and held['nativeAllocations'][0]['memoryMiB']==2048
assert held['nativeAllocations'][0]['maximumInvocations']==1 and held['nativeAllocations'][0]['actualDispatchAcknowledged'] is False
assert held['physicalBytesFreed']==0 and held['foreignOwnershipReleased'] is False
assert held['previousRoleFloor']['sha256']=='a0ed502d753ea37f3de187699375c9ae027e36b339ea9aad9dc0c6dfa40a5502'
authorp=D/'create-original-actual-allocation-r7.py';authorb=read(__file__)
assert not os.path.lexists(authorp)

assert not os.path.lexists(g['runtime']['gcpExecutionDirectory'])
for name in ['root-allocation.json','launch-spec.json','actual-control-payload-r7.json','one-use-invocation-intent-r7.json','actual-allocation-binding-r7.json','actual-dispatch-publication-input-r7.json','one-use-dispatch-start-r7.json','actual-sentinel-one-use-invoker-r7.py','current-held-role-floor-with-atomic-candidate-r6-r1.json']:
 assert not os.path.lexists(D/name),name
at=D/'root-allocation.review-bound.template.json';lt=D/'launch-spec.review-bound.template.json'
ab=read(at);lb=read(lt)
assert sha(ab)=='045d2d44abd0708c08be89dd814924ab8db42c0c726258280033c508d5e88520'
assert sha(lb)=='85c0d9a1f9990484bdfb2f8c67c93d58ff0c0bafbc94e06d4c2cc956099e7d4a'
allocation_raw,ai=transform(at,ab,[('"authorized": false','"authorized": true',1),('"rootAuthorizationReference": null','"rootAuthorizationReference": "'+GRANT+'"',1)])
allocation=json.loads(allocation_raw)
spec_raw,li=transform(lt,lb,[('"allocationSHA256": "045d2d44abd0708c08be89dd814924ab8db42c0c726258280033c508d5e88520"','"allocationSHA256": "'+sha(allocation_raw)+'"',1),('"nativeAllocation": false','"nativeAllocation": true',1),('"rootAuthorizationReference": null','"rootAuthorizationReference": "'+GRANT+'"',1),('"status": "SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION"','"status": "ROOT_ALLOCATED_ONE_ORIGINAL_CANDIDATE"',1)])
spec=json.loads(spec_raw)
assert {k for k in allocation if allocation[k]!=json.loads(ab)[k]}=={'authorized','rootAuthorizationReference'}
assert {k for k in spec if spec[k]!=json.loads(lb)[k]}=={'allocationSHA256','nativeAllocation','rootAuthorizationReference','status'}
assert allocation['candidateAuthorized'] is spec['candidateAuthorized'] is True
assert spec['allocationGCPPath']==str(D/'root-allocation.json')
assert spec['sourceDiskBytes']==160*1024**2 and spec['sourceMemoryBytes']==256*1024**2
assert spec['nativeDiskBytes']==2560*1024**2 and spec['nativeMemoryBytes']==2048*1024**2
launcher_path=D/'gcp_launcher.review-bound.py';launcher=read(launcher_path)
assert len(launcher)==26484 and sha(launcher)=='4a705a85268b5297c04806df87188b7d121a75a24b074b79e32d1fbe7e79f5c7'
nativep=D/'native-spec.json';native_spec_raw=read(nativep)
assert len(native_spec_raw)==10614 and sha(native_spec_raw)=='3cb14a66c63708eafbd926c83e2199684772a9a143867ee290dc9bf8b55b6e0e'
native_spec=json.loads(native_spec_raw)
assert native_spec_raw==read(N/'candidate/native-spec.json')
CONTROLLER_SHA=g['runtime']['controllerSHA256'];NATIVE_SPEC_SHA=sha(native_spec_raw);SUPERVISOR_SHA=spec['supervisorSHA256'];MIB=1024**2
SOURCE_ROOT=N/'candidate';TRANSPORT_ROOT=D
AGENT=spec['agent_id'];CONVERSATION=spec['conversation_id'];RUN=spec['run'];SOURCE=spec['source']
source_text=launcher.decode()
pure=[x for x in ast.parse(source_text).body if isinstance(x,ast.FunctionDef) and x.name in {'plain','digest'}]
assert len(pure)==2
exec(compile(ast.Module(body=pure,type_ignores=[]),str(launcher_path),'exec'),globals())
start=source_text.index('fixed_inputs={')
end=source_text.index('\nparent=BASE/',start)
construction=source_text[start:end]
assert 'subprocess' not in construction and 'mkdir' not in construction and 'open(' not in construction
exec(compile(construction,'<exact-original-pure-15-file-payload-construction>','exec'),globals())
assert len(payload_files)==15 and len(payload_raw)<=2*MIB
assert sum(x['bytes']for x in payload_files.values())<=MIB
assert payload_files['native-spec.json']['sha256']==NATIVE_SPEC_SHA and payload_files['inputs/accepted-baseline-disposition.json']['sha256']=='0397f5efc93336faeeccd2662d4c5401a7045a3f5ced52fdd09b07acc94af549'
payload_rows=[]
for name,row in payload_files.items():
 path=D/'root-allocation.json' if name=='root-allocation.json' else fixed_inputs[name][0]
 body=base64.b64decode(row['base64'],validate=True)
 assert len(body)==row['bytes'] and sha(body)==row['sha256']
 payload_rows.append({**info(path,body),'payloadPath':name})
for name,item in spec['reviewInputs'].items():
 assert sha(read(Path(item['path'])))==item['sha256'],name
assert len(spec['reviewInputs'])==9
# Repeat the exact original fifteen-field identity comparison after actual grant binding.
bootstrap_raw=read(D/'control_bootstrap.py');supervisor_raw=read(D/'remote_supervisor.py')
controller_raw=read(N/'candidate/run_original_anytypecore_baseline.py')
assert sha(controller_raw)=='c360d78d3b958bda9d36c5257fd76d6606b236959380b3c460ecfabbcb2a029f'
assert sha(bootstrap_raw)=='6010d4f1e7f47a8896e08a849b3cc9dbb2afc39eefedd1d80fe0c78c67052960'
assert sha(supervisor_raw)=='60244c3cb451d324d2947d3cb288b15f735eca38be3c93ce869bfee2250c876e'
constant_rows={}
for label,body in [('bootstrap',bootstrap_raw),('supervisor',supervisor_raw),('launcher',launcher)]:
 values={}
 for node in ast.parse(body).body:
  if isinstance(node,ast.Assign)and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
   try:values[node.targets[0].id]=ast.literal_eval(node.value)
   except (ValueError,TypeError):pass
 constant_rows[label]=values
assert constant_rows['bootstrap']['CONTROL_SHA']==constant_rows['supervisor']['CONTROLLER_SHA']==constant_rows['launcher']['CONTROLLER_SHA']==sha(controller_raw)==CONTROLLER_SHA
assert constant_rows['launcher']['NATIVE_SPEC_SHA']==sha(native_spec_raw)==spec['nativeSpecSHA256']==allocation['specSHA256']
assert constant_rows['launcher']['SUPERVISOR_SHA']==sha(supervisor_raw)==spec['supervisorSHA256']==allocation['supervisorSHA256']
assert constant_rows['launcher']['BOOTSTRAP_SHA']==sha(bootstrap_raw)==spec['bootstrapSHA256']
assert constant_rows['launcher']['CANCEL_SHA']==sha(read(D/'cancel_native.py'))==spec['cancelReaderSHA256']
assert constant_rows['launcher']['SNAPSHOT_SHA']==sha(read(D/'read_native_closure.py'))==spec['closureReaderSHA256']
assert spec['launcherSHA256']==sha(launcher) and spec['allocationSHA256']==sha(allocation_raw)
CFG={**spec,'agent':AGENT,'conversation':CONVERSATION,'run':RUN,'allocationRecord':allocation,'allocationRaw':allocation_raw.decode(),'payloadSHA256':sha(payload_raw),'fileIdentities':{k:{'bytes':v['bytes'],'sha256':v['sha256']}for k,v in payload_files.items()}}
allocation_loop=[node for node in ast.walk(ast.parse(bootstrap_raw))if isinstance(node,ast.For)and ast.unparse(node.target)=='(key, expected_value)']
assert len(allocation_loop)==1 and isinstance(allocation_loop[0].iter.func.value,ast.Dict)
expected_identity=eval(compile(ast.Expression(allocation_loop[0].iter.func.value),'original-bootstrap-allocation-identity-dictionary-after-actual-grant','eval'),{'__builtins__':{}},{**constant_rows['bootstrap'],'CFG':CFG,'obj':payload,'MIB':MIB})
assert len(expected_identity)==15 and all(allocation[k]==v for k,v in expected_identity.items())
assert expected_identity['rootAuthorizationReference']==GRANT and expected_identity['rootSourceReviewSHA256']=='8d5c793a0cde784ed13a39e9090bff2c93e02205c4bdf6325c6e47295206e6aa'
identity_proof={'exactOriginal15FieldDictionary':expected_identity,'allFieldsMatchAfterActualRootGrantBinding':True,'allCurrentExecutableConsumerIdentitiesExact':True,'actualAuthorityFields':{'authorized':allocation['authorized'],'candidateAuthorized':allocation['candidateAuthorized'],'nativeAllocation':spec['nativeAllocation'],'grantSHA256':GRANT},'pureSourceExpressionOnly':True,'remoteRuntimeFunctionsExecuted':0}

intent={
 'schema':'pinkha.atomic-storage-one-authorized-native-invocation-intent/1',
 'agent_id':AGENT,'run':RUN,'conversation_id':CONVERSATION,'source':SOURCE,'attempt':spec['attempt'],
 'argv':['/usr/bin/python3',str(launcher_path),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256',sha(spec_raw),'--expected-launcher-sha256',sha(launcher)],
 'automaticRetry':False,'candidateAuthorized':True,'maximumInvocations':1,'liveAdmissionRequired':True,
 'gcpExecutionDirectory':spec['gcpExecutionDirectory'],'grantSHA256':GRANT,'heldNativeDiskMiB':2560,'heldNativeMemoryMiB':2048,
 'sourceDiskMiB':160,'sourceMemoryMiB':256,'ownTotalDiskMiB':2720,'ownTotalMemoryMiB':2304,
 'historicalFailuresAndPhysicalEvidenceProtected':True,'qualifiedActualFailedBaselineSHA256':'0397f5efc93336faeeccd2662d4c5401a7045a3f5ced52fdd09b07acc94af549',
 'foreignPlannedScopeNotice':'All current exact Root candidate allocation role floors and foreign notices remain retained; original canonical/disk/memory/namespace gates decide admission. No historical idle/free inference.',
 'status':'PREPARED_NO_NATIVE_SUBMISSION'}
outputs={'root-allocation.json':allocation_raw,'launch-spec.json':spec_raw,'actual-control-payload-r7.json':payload_raw,'one-use-invocation-intent-r7.json':encoded(intent),'current-held-role-floor-with-atomic-candidate-r6-r1.json':heldb}
protected=[info(at),info(lt),info(launcher_path),info(nativep),info(N/'candidate/native-spec.json'),info(N/'candidate/run_original_anytypecore_baseline.py')]
for p in ['remote_supervisor.py','control_bootstrap.py','cancel_native.py','read_native_closure.py','existing-ubuntu-mac1-route-r3.json']:
 protected.append(info(D/p))
proof={'schema':'pinkha.atomic-r7-actual-candidate-allocation-two-original-byte-inverses/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'grant':info(grantp),'allocationInverse':ai,'launchInverse':li,'exactSemanticChanges':{'allocation':['authorized','rootAuthorizationReference'],'launch':['allocationSHA256','nativeAllocation','rootAuthorizationReference','status']},
 'originalAuthor':info(original_author),'actualAllocationAuthor':info(authorp,authorb),'nineOriginalPureAuthorFunctionsUnchanged':sorted(names),'acceptedOriginalReviewBinding':info(binding_reviewp),'currentNativeRoleCommitment':info(heldp),
 'payloadConstructionExactOriginalSource':{'source':info(launcher_path),'sha256':sha(construction.encode()),'bytes':len(construction.encode()),'sideEffects':'Only original plain-file reads, hash checks, dictionary and base64 construction; no launcher or remote invocation'},
 'completeOriginal15FieldIdentityCheckAfterActualGrant':identity_proof,
 'fresh15PayloadInputs':payload_rows,'payloadBytes':len(payload_raw),'payloadSHA256':sha(payload_raw),
 'allNineReviewsExact':spec['reviewInputs'],'protectedExactBeforeAfter':protected,
 'outputs':[info(D/k,v) for k,v in outputs.items()],'NativeInvocations':0,'MacActions':0,'candidateAuthorized':True,'maximumInvocations':1,'automaticRetry':False,
 'actualBaselineQualificationRetained':'0397f5efc93336faeeccd2662d4c5401a7045a3f5ced52fdd09b07acc94af549','original48MiBSupervisorLimitAndAll12FunctionsUnchanged':True}
outputs['actual-allocation-binding-r7.json']=encoded(proof)
for name,data in outputs.items():
 with (D/name).open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
for row in protected:
 assert info(Path(row['path']))==row
with authorp.open('xb') as f:f.write(authorb);f.flush();os.fsync(f.fileno())
publication=[info(grantp),info(O/'root-review-binding-readback-only-leaf-delivery-r7.json'),info(authorp)]+[info(D/k) for k in outputs]
manifest={'schema':'pinkha.atomic-r7-actual-candidate-dispatch-publication-input/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent':EXACT_CONTEXT['publicationParent'],'rows':publication,'completeBodies':len(publication),'totalBytes':sum(x['bytes'] for x in publication),'NativeInvocations':0}
with (D/'actual-dispatch-publication-input-r7.json').open('xb') as f:f.write(encoded(manifest));f.flush();os.fsync(f.fileno())
print(json.dumps({'outputs':[info(D/k) for k in outputs],'publication':info(D/'actual-dispatch-publication-input-r7.json'),'rows':publication,'payloadFiles':len(payload_rows),'nativeInvocation':False,'runtimeUnchanged':True}))
