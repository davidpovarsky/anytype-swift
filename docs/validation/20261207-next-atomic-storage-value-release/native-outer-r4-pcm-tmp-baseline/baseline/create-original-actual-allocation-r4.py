import ast,datetime,difflib,hashlib,json,os,stat,subprocess,re,base64
from pathlib import Path
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
A=B/'atomic-storage-release-preclaim';N=A/'native-acceptance-source-r4-pcm-tmp-baseline';O=A/'native-outer-r4-pcm-tmp-baseline';D=O/'baseline'
GRANT='26f71a5f22ad07c4c48ae89cdc0b313aca3209e9e6fe3a513e167cf17d3b8aab'
original_author=A/'native-outer-r3-current-engine-identity/create-root-review-binding-r1.py'
author_bytes=original_author.read_bytes()
assert len(author_bytes)==43985 and hashlib.sha256(author_bytes).hexdigest()=='7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb'
names={'sha','blob','ident','read','info','encoded','transform','functions','reviews'}
tree=ast.parse(author_bytes);defs=[x for x in tree.body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)) and x.name in names]
assert len(defs)==9
exec(compile(ast.Module(body=defs,type_ignores=[]),str(original_author),'exec'),globals())
grantp=D/'root-one-original-atomic-baseline10-grant-r4.json'
grantb=read(grantp);assert len(grantb)==12697 and sha(grantb)==GRANT
g=json.loads(grantb)
assert g['ownerAgent']=='agent-8af61d3d52e94198b2d2a0e250635bbb' and g['ownerRun']=='chat-f4487ab8e6b34c8dabbdda5d676e76ed'
assert g['maximumInvocations']==1 and g['automaticRetry'] is False and g['candidateAuthorized'] is False
assert g['resourcesMiB']['ownNewTotal']==[2720,2304]
assert not os.path.lexists(g['runtime']['gcpExecutionDirectory'])
for name in ['root-allocation.json','launch-spec.json','actual-control-payload-r4.json','one-use-invocation-intent-r4.json','actual-allocation-binding-r4.json','actual-dispatch-publication-input-r4.json','one-use-dispatch-start-r4.json','actual-sentinel-one-use-invoker-r4.py']:
 assert not os.path.lexists(D/name),name
at=D/'root-allocation.review-bound.template.json';lt=D/'launch-spec.review-bound.template.json'
ab=read(at);lb=read(lt)
assert sha(ab)=='4048274c7d75110f6728ad29802bf91a6c46955ed2cfcec7e91702f735d22e43'
assert sha(lb)=='dfe92ed170900f55fd7fbb8c1678d55a7958eb697dd494f31a40b6a81772cf9f'
allocation_raw,ai=transform(at,ab,[('"authorized": false','"authorized": true',1),('"rootAuthorizationReference": null','"rootAuthorizationReference": "'+GRANT+'"',1)])
allocation=json.loads(allocation_raw)
spec_raw,li=transform(lt,lb,[('"allocationSHA256": "4048274c7d75110f6728ad29802bf91a6c46955ed2cfcec7e91702f735d22e43"','"allocationSHA256": "'+sha(allocation_raw)+'"',1),('"nativeAllocation": false','"nativeAllocation": true',1),('"rootAuthorizationReference": null','"rootAuthorizationReference": "'+GRANT+'"',1),('"status": "SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION"','"status": "ROOT_ALLOCATED_ONE_ORIGINAL_BASELINE"',1)])
spec=json.loads(spec_raw)
assert {k for k in allocation if allocation[k]!=json.loads(ab)[k]}=={'authorized','rootAuthorizationReference'}
assert {k for k in spec if spec[k]!=json.loads(lb)[k]}=={'allocationSHA256','nativeAllocation','rootAuthorizationReference','status'}
assert allocation['candidateAuthorized'] is spec['candidateAuthorized'] is False
assert spec['allocationGCPPath']==str(D/'root-allocation.json')
assert spec['sourceDiskBytes']==160*1024**2 and spec['sourceMemoryBytes']==256*1024**2
assert spec['nativeDiskBytes']==2560*1024**2 and spec['nativeMemoryBytes']==2048*1024**2
launcher_path=D/'gcp_launcher.review-bound.py';launcher=read(launcher_path)
assert len(launcher)==26087 and sha(launcher)=='4adbc0560cab4380778ffa0222b6e03ffbe06abd89442a6ec0f1ee62bb597bb6'
nativep=D/'native-spec.review-bound.json';native_spec_raw=read(nativep)
assert len(native_spec_raw)==9965 and sha(native_spec_raw)=='ae65e483a970ca5fb9d0b5e4b125f4669bf591689399b4c55b4b5ca4853a62fa'
native_spec=json.loads(native_spec_raw)
assert native_spec_raw==read(N/'baseline/native-spec.review-bound.json')
CONTROLLER_SHA=g['runtime']['controllerSHA256'];NATIVE_SPEC_SHA=sha(native_spec_raw);SUPERVISOR_SHA=spec['supervisorSHA256'];MIB=1024**2
SOURCE_ROOT=N/'baseline';TRANSPORT_ROOT=D
AGENT=spec['agent_id'];CONVERSATION=spec['conversation_id'];RUN=spec['run'];SOURCE=spec['source']
source_text=launcher.decode()
pure=[x for x in ast.parse(source_text).body if isinstance(x,ast.FunctionDef) and x.name in {'plain','digest'}]
assert len(pure)==2
exec(compile(ast.Module(body=pure,type_ignores=[]),str(launcher_path),'exec'),globals())
start=source_text.index('fixed_inputs={')
end=source_text.index('\nparent=BASE/',start)
construction=source_text[start:end]
assert 'subprocess' not in construction and 'mkdir' not in construction and 'open(' not in construction
exec(compile(construction,'<exact-original-pure-14-file-payload-construction>','exec'),globals())
assert len(payload_files)==14 and len(payload_raw)<=2*MIB
payload_rows=[]
for name,row in payload_files.items():
 path=D/'root-allocation.json' if name=='root-allocation.json' else fixed_inputs[name][0]
 body=base64.b64decode(row['base64'],validate=True)
 assert len(body)==row['bytes'] and sha(body)==row['sha256']
 payload_rows.append({**info(path,body),'payloadPath':name})
for name,item in spec['reviewInputs'].items():
 assert sha(read(Path(item['path'])))==item['sha256'],name
assert len(spec['reviewInputs'])==8
intent={
 'schema':'pinkha.atomic-storage-one-authorized-native-invocation-intent/1',
 'agent_id':AGENT,'run':RUN,'conversation_id':CONVERSATION,'source':SOURCE,'attempt':spec['attempt'],
 'argv':['/usr/bin/python3',str(launcher_path),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256',sha(spec_raw),'--expected-launcher-sha256',sha(launcher)],
 'automaticRetry':False,'candidateAuthorized':False,'maximumInvocations':1,'liveAdmissionRequired':True,
 'gcpExecutionDirectory':spec['gcpExecutionDirectory'],'grantSHA256':GRANT,'heldNativeDiskMiB':2560,'heldNativeMemoryMiB':2048,
 'sourceDiskMiB':160,'sourceMemoryMiB':256,'ownTotalDiskMiB':2720,'ownTotalMemoryMiB':2304,
 'historicalFailuresAndPhysicalEvidenceProtected':True,'rootEndedCore12DispositionReference':'bce47555684979f020fa2fd9c185310a37c03023381e8667dcaed37171f592cf',
 'foreignPlannedScopeNotice':'All exact Root26f planned foreign notices remain retained; original current canonical/disk/memory guards decide admission. No old idle/free inference.',
 'status':'PREPARED_NO_NATIVE_SUBMISSION'}
outputs={'root-allocation.json':allocation_raw,'launch-spec.json':spec_raw,'actual-control-payload-r4.json':payload_raw,'one-use-invocation-intent-r4.json':encoded(intent)}
protected=[info(at),info(lt),info(launcher_path),info(nativep),info(N/'baseline/native-spec.review-bound.json'),info(N/'baseline/run_original_anytypecore_baseline.py')]
for p in ['remote_supervisor.py','control_bootstrap.py','cancel_native.py','read_native_closure.py','existing-ubuntu-mac1-route-r3.json']:
 protected.append(info(D/p))
proof={'schema':'pinkha.atomic-r4-actual-allocation-two-original-byte-inverses/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'grant':info(grantp),'allocationInverse':ai,'launchInverse':li,'exactSemanticChanges':{'allocation':['authorized','rootAuthorizationReference'],'launch':['allocationSHA256','nativeAllocation','rootAuthorizationReference','status']},
 'originalAuthor':info(original_author),'nineOriginalPureAuthorFunctionsUnchanged':sorted(names),
 'payloadConstructionExactOriginalSource':{'source':info(launcher_path),'sha256':sha(construction.encode()),'bytes':len(construction.encode()),'sideEffects':'Only original plain-file reads, hash checks, dictionary and base64 construction; no launcher or remote invocation'},
 'fresh14PayloadInputs':payload_rows,'payloadBytes':len(payload_raw),'payloadSHA256':sha(payload_raw),
 'allEightReviewsExact':spec['reviewInputs'],'protectedExactBeforeAfter':protected,
 'outputs':[info(D/k,v) for k,v in outputs.items()],'NativeInvocations':0,'MacActions':0,'candidateAuthorized':False,'maximumInvocations':1,'automaticRetry':False,
 'priorToolDiagnostics':['Read-only GCP source lookup returned MCP -32603 once; no command execution claimed.','Second oversized source-output lookup was clipped/incomplete JSON; bounded exact reads recovered complete launcher and intent; no whole-output custody claimed.']}
outputs['actual-allocation-binding-r4.json']=encoded(proof)
for name,data in outputs.items():
 with (D/name).open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
for row in protected:
 assert info(Path(row['path']))==row
publication=[info(grantp),info(O/'root-current-mechanical-binding-read-r4.json')]+[info(D/k) for k in outputs]
manifest={'schema':'pinkha.atomic-r4-actual-dispatch-publication-input/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent':'d725de0ae6d29822f07447ce8edb95ebdbbbb3a7','rows':publication,'completeBodies':len(publication),'totalBytes':sum(x['bytes'] for x in publication),'NativeInvocations':0}
with (D/'actual-dispatch-publication-input-r4.json').open('xb') as f:f.write(encoded(manifest));f.flush();os.fsync(f.fileno())
print(json.dumps({'outputs':[info(D/k) for k in outputs],'publication':info(D/'actual-dispatch-publication-input-r4.json'),'rows':publication,'payloadFiles':len(payload_rows),'nativeInvocation':False,'runtimeUnchanged':True}))
