import ast,datetime,difflib,hashlib,json,os,stat,subprocess,re,base64
from pathlib import Path
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'atomic-storage-release-preclaim';N=A/'native-acceptance-source-r6-protoc-extraction-candidate';O=A/'native-outer-r6-protoc-extraction-candidate';D=O/'candidate'
GRANT='66e9578fc514f4da97bef96a5964dfee1f0e8e8060399b863130dc3786779000'
original_author=A/'native-outer-r3-current-engine-identity/create-root-review-binding-r1.py'
author_bytes=original_author.read_bytes()
assert len(author_bytes)==43985 and hashlib.sha256(author_bytes).hexdigest()=='7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb'
names={'sha','blob','ident','read','info','encoded','transform','functions','reviews'}
tree=ast.parse(author_bytes);defs=[x for x in tree.body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)) and x.name in names]
assert len(defs)==9
exec(compile(ast.Module(body=defs,type_ignores=[]),str(original_author),'exec'),globals())
grantp=D/'root-one-original-atomic-candidate10-grant-r5.json'
grantb=read(grantp);assert len(grantb)==10055 and sha(grantb)==GRANT
g=json.loads(grantb)
assert g['ownerAgent']=='agent-8af61d3d52e94198b2d2a0e250635bbb' and g['ownerRun']=='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
assert g['maximumInvocations']==1 and g['automaticRetry'] is False and g['candidateAuthorized'] is True
assert g['resourcesMiB']['ownNewTotal']==[2720,2304] and g['resourcesMiB']['ownSource']==[160,256] and g['resourcesMiB']['ownNative']==[2560,2048]
assert g['authorized'] is True and g['status']=='ONE_ORIGINAL_CANDIDATE_ATTEMPT_AUTHORIZED_SUBJECT_TO_FRESH_ORIGINAL_ADMISSION'
assert g['attempt']=='candidate-r5-pcm-tmp-20261208-f4487ab8' and g['source']=='e1d56f2a1474cb486e1acd475670470fe6b7be5a'
assert g['runtime']['SentinelSeconds']==2700 and g['runtime']['outerSeconds']==2640
assert g['runtime']['supervisorMaximumRSSBytes']==48*1024**2
binding_reviewp=O/'root-current-role-binding-source-review-r1.json';binding_reviewb=read(binding_reviewp)
assert len(binding_reviewb)==7441 and sha(binding_reviewb)=='ca60df4e4195ae369f2c031630e9869ed7c98b61f1f17c891e79f487a620fb5d'
assert json.loads(binding_reviewb)['accepted'] is True
heldp=Path(g['currentRoleFloor']['path']);heldb=read(heldp)
assert len(heldb)==2454 and sha(heldb)=='53257ff49ea0f1e320da5e7c6873192e8a9c3cff94f099e6e97498ae9794489e'
held=json.loads(heldb);assert {x['role']:(x['diskMiB'],x['memoryMiB'])for x in held['roles']}=={'root':(256,256),'engine':(64,256),'research':(2624,2304),'atomic':(2720,2304)}
authorp=D/'create-original-actual-allocation-r6.py';authorb=read(__file__)
assert not os.path.lexists(authorp)

assert not os.path.lexists(g['runtime']['gcpExecutionDirectory'])
for name in ['root-allocation.json','launch-spec.json','actual-control-payload-r6.json','one-use-invocation-intent-r6.json','actual-allocation-binding-r6.json','actual-dispatch-publication-input-r6.json','one-use-dispatch-start-r6.json','actual-sentinel-one-use-invoker-r6.py','current-held-role-floor-with-atomic-candidate-r5-r1.json']:
 assert not os.path.lexists(D/name),name
at=D/'root-allocation.current-role-r1.template.json';lt=D/'launch-spec.current-role-r1.template.json'
ab=read(at);lb=read(lt)
assert sha(ab)=='9fa11a185065efad667ad12a197af69129d3403f611d6d4ed91549c9ddf28a32'
assert sha(lb)=='a53da27632a0eb552ae360d97f98c1230b2864f4e37df33a11b06523e6c45951'
allocation_raw,ai=transform(at,ab,[('"authorized": false','"authorized": true',1),('"rootAuthorizationReference": null','"rootAuthorizationReference": "'+GRANT+'"',1)])
allocation=json.loads(allocation_raw)
spec_raw,li=transform(lt,lb,[('"allocationSHA256": "9fa11a185065efad667ad12a197af69129d3403f611d6d4ed91549c9ddf28a32"','"allocationSHA256": "'+sha(allocation_raw)+'"',1),('"nativeAllocation": false','"nativeAllocation": true',1),('"rootAuthorizationReference": null','"rootAuthorizationReference": "'+GRANT+'"',1),('"status": "SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION"','"status": "ROOT_ALLOCATED_ONE_ORIGINAL_CANDIDATE"',1)])
spec=json.loads(spec_raw)
assert {k for k in allocation if allocation[k]!=json.loads(ab)[k]}=={'authorized','rootAuthorizationReference'}
assert {k for k in spec if spec[k]!=json.loads(lb)[k]}=={'allocationSHA256','nativeAllocation','rootAuthorizationReference','status'}
assert allocation['candidateAuthorized'] is spec['candidateAuthorized'] is True
assert spec['allocationGCPPath']==str(D/'root-allocation.json')
assert spec['sourceDiskBytes']==160*1024**2 and spec['sourceMemoryBytes']==256*1024**2
assert spec['nativeDiskBytes']==2560*1024**2 and spec['nativeMemoryBytes']==2048*1024**2
launcher_path=D/'gcp_launcher.current-role-r1.py';launcher=read(launcher_path)
assert len(launcher)==26460 and sha(launcher)=='023cadd6f94b296ec3323ec23d6c8a4325dc54cab6d1639a9e1ceec096f2e2fc'
nativep=D/'native-spec.current-role-r1.json';native_spec_raw=read(nativep)
assert len(native_spec_raw)==10353 and sha(native_spec_raw)=='aac51595e8c1548ed7d01802c94f077c36f8dc4f06e5f5793a29874590e8f6aa'
native_spec=json.loads(native_spec_raw)
assert native_spec_raw==read(N/'candidate/native-spec.current-role-r1.json')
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
outputs={'root-allocation.json':allocation_raw,'launch-spec.json':spec_raw,'actual-control-payload-r6.json':payload_raw,'one-use-invocation-intent-r6.json':encoded(intent),'current-held-role-floor-with-atomic-candidate-r5-r1.json':heldb}
protected=[info(at),info(lt),info(launcher_path),info(nativep),info(N/'candidate/native-spec.current-role-r1.json'),info(N/'candidate/run_original_anytypecore_baseline.py')]
for p in ['remote_supervisor.py','control_bootstrap.py','cancel_native.py','read_native_closure.py','existing-ubuntu-mac1-route-r3.json']:
 protected.append(info(D/p))
proof={'schema':'pinkha.atomic-r6-actual-candidate-allocation-two-original-byte-inverses/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'grant':info(grantp),'allocationInverse':ai,'launchInverse':li,'exactSemanticChanges':{'allocation':['authorized','rootAuthorizationReference'],'launch':['allocationSHA256','nativeAllocation','rootAuthorizationReference','status']},
 'originalAuthor':info(original_author),'actualAllocationAuthor':info(authorp,authorb),'nineOriginalPureAuthorFunctionsUnchanged':sorted(names),'currentRoleBindingAcceptance':info(binding_reviewp),'currentNativeRoleCommitment':info(heldp),
 'payloadConstructionExactOriginalSource':{'source':info(launcher_path),'sha256':sha(construction.encode()),'bytes':len(construction.encode()),'sideEffects':'Only original plain-file reads, hash checks, dictionary and base64 construction; no launcher or remote invocation'},
 'fresh15PayloadInputs':payload_rows,'payloadBytes':len(payload_raw),'payloadSHA256':sha(payload_raw),
 'allNineReviewsExact':spec['reviewInputs'],'protectedExactBeforeAfter':protected,
 'outputs':[info(D/k,v) for k,v in outputs.items()],'NativeInvocations':0,'MacActions':0,'candidateAuthorized':True,'maximumInvocations':1,'automaticRetry':False,
 'actualBaselineQualificationRetained':'0397f5efc93336faeeccd2662d4c5401a7045a3f5ced52fdd09b07acc94af549','original48MiBSupervisorLimitAndAll12FunctionsUnchanged':True}
outputs['actual-allocation-binding-r6.json']=encoded(proof)
for name,data in outputs.items():
 with (D/name).open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
for row in protected:
 assert info(Path(row['path']))==row
with authorp.open('xb') as f:f.write(authorb);f.flush();os.fsync(f.fileno())
publication=[info(grantp),info(binding_reviewp),info(authorp)]+[info(D/k) for k in outputs]
manifest={'schema':'pinkha.atomic-r6-actual-candidate-dispatch-publication-input/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent':'e09351a6909c17ce63e095883de06dad7cac0e59','rows':publication,'completeBodies':len(publication),'totalBytes':sum(x['bytes'] for x in publication),'NativeInvocations':0}
with (D/'actual-dispatch-publication-input-r6.json').open('xb') as f:f.write(encoded(manifest));f.flush();os.fsync(f.fileno())
print(json.dumps({'outputs':[info(D/k) for k in outputs],'publication':info(D/'actual-dispatch-publication-input-r6.json'),'rows':publication,'payloadFiles':len(payload_rows),'nativeInvocation':False,'runtimeUnchanged':True}))
