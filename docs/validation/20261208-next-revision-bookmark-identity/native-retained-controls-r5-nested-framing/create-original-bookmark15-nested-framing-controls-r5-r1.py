import ast,datetime,hashlib,json,pathlib,re,sys,os,stat
P=pathlib.Path
B=P('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'engine-revision-bookmark-identity-preclaim-r1'
OLD=E/'native-retained-controls-r1'
PRIOR=E/'native-retained-controls-r3-anonymous-compact'
N=E/'native-retained-controls-r5-nested-framing'
R=B/'root-supervisor-receipt-allocation-source-r5'
AUTHOR=N/'create-original-bookmark15-nested-framing-controls-r5-r1.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def git(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def meta(p):
 b=p.read_bytes();return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlobSHA':git(b)}
def put(p,b):
 if isinstance(b,str):b=b.encode()
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 p.chmod(0o644);assert p.read_bytes()==b
 return meta(p)
def js(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,indent=2)+'\n'
def funcs(s):
 ls=s.splitlines(keepends=True)
 return {n.name:''.join(ls[n.lineno-1:n.end_lineno]) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)}
def change(s,a,b,count=None):
 got=s.count(a);assert got>0,(a[:100],got)
 if count is not None:assert got==count,(a[:100],got,count)
 return s.replace(a,b)
def swapfn(s,name,value):
 before=funcs(s)[name];assert s.count(before)==1
 return s.replace(before,value.rstrip('\n')+'\n',1)
def inverse(p,before,after,origin):
 assert before!=after
 result={'origin':origin,'target':meta(p),'beforeSHA256':sha(before.encode()),'afterSHA256':sha(after.encode()),
  'operations':[{'index':0,'offset':0,'before':before,'after':after}]}
 assert before.replace(result['operations'][0]['before'],result['operations'][0]['after'],1)==after
 assert after.replace(result['operations'][0]['after'],result['operations'][0]['before'],1)==before
 return result

assert N.is_dir() and N.resolve()==N and N.stat().st_uid==0
assert {p.name for p in N.iterdir()}=={AUTHOR.name,'private-fresh-source-ownership-intake-r5.json','complete-original-root-r5-source-public-readback-r1.json'}
original_author=E/'create-original-retained-bookmark15-controls-r1.py'
assert sha(original_author.read_bytes())=='f717eb6f144e4b4ffde959fb71be90247af1cbf5b184efabcd875fbc81d382cb'
original_helpers=funcs(original_author.read_text())
current_helpers=funcs(AUTHOR.read_text())
helper_names=['sha','git','meta','put','js','funcs','change','swapfn','inverse']
assert {k:original_helpers[k] for k in helper_names}=={k:current_helpers[k] for k in helper_names}
role=B/'current-native-role-dispositions-20261208-0724-r1/root-current-source-only-role-floor-after-bookmark-r3-callout-candidate-r1.json'
assert sha(role.read_bytes())=='f97c625809d973d9781a3a81f3d746fc1459a5955cb9b66b3b918b5fe235c21e'
roles=json.loads(role.read_bytes())
assert roles['rolesMiB']['engine']['source']==[64,256] and roles['rolesMiB']['engine']['native']==[0,0]
assert roles['rolesMiB']['pdf']['combined']==[160,256]
root_producer=R/'run_original_revision_bookmarks.receipt-nested-framing-r1.py'
root_supervisor=R/'remote_supervisor.receipt-nested-framing-r1.py'
assert sha(root_producer.read_bytes())=='f470e41c124a15e8a4df6d5ee010b4034ad665615b9d6e13d3196048948a107f'
assert sha(root_supervisor.read_bytes())=='9ba38ed68b790d56149d214a639f562db46e68371035a2f66066f432dfe74ab6'
proof_paths=[
 R/'complete-whole-original-runtime-inverse-r5-r1.json',
 R/'SOURCE_ENTRY_R5.json',
 R/'complete-fixed-public-source-readback-r5-r1.json',
 B/'pdf-root-r5-receipt-memory-source-peer-r1/independent-original-r5-nested-receipt-source-review-r1.json',
 R/'mac-function-control-r1/safe-complete-original-r5-mac-function-outcome-r1.json',
 R/'complete-fixed-public-peer-and-function-outcome-readback-r5-r1.json',
 N/'complete-original-root-r5-source-public-readback-r1.json']
for p,h in zip(proof_paths[:-1],[
 '58abad7a5bcb9452ee31934b7aa73ebb9859a93ed5bad5461ebbb8fd9dfb8e36',
 'f4a78a8a1420b8e9c378547c22d7e91488c4524e54fb73e310a9bd09ca739270',
 '421d06c71ded38cc617ea073189accd57d58bf3734d61e8a181233b4501410cc',
 'd27bea630309f5d73608c1393d4a93d2240f260e2c094fa48778243f48dd14ae',
 '618c3e10aa0c6a3a0d10f1775e0ab673c953a5adb5bbf2dbf34e1bc59d32d153',
 '7f238ffb5a2bc9f9c436bcf531f2b0bb9d5889c7354e88b436674f5ffe65de74']):
 assert sha(p.read_bytes())==h,str(p)
protected_paths=sorted({p for p in OLD.rglob('*') if p.is_file()}|{p for p in PRIOR.rglob('*') if p.is_file()}|
 {original_author,root_producer,root_supervisor,role,*proof_paths})
assert all(p.is_file() and not p.is_symlink() and p.resolve()==p for p in protected_paths)
protected=[meta(p) for p in protected_paths]
d=N/'baseline';od=d/'outer'
assert not d.exists() and not od.exists()
old_d=OLD/'baseline';old_o=old_d/'outer'
old_spec_raw=(old_d/'native-spec.json').read_text()
old_spec=json.loads(old_spec_raw)
assert sha(old_spec_raw.encode())=='2de8260c7f5adb383ef9f5a427d6f0603819dca014965c9204a3d42671f54009'
old_native=(old_d/'run_original_revision_bookmarks.py').read_text()
assert sha(old_native.encode())=='408fd37dbf8e386e66a2bf0e73c67c94684d7b2d75164c293eca963b70ff3781'
old_manifest_raw=(old_d/'inputs/original-component.json').read_text()
old_manifest=json.loads(old_manifest_raw)
assert len(old_manifest['files'])==5 and old_manifest['methods']==15
old_runner=next(x for x in old_manifest['files'] if x['relative']=='run-baseline.py')
assert old_runner['sha256']==sha(old_native.encode()) and old_runner['bytes']==52988
old_outer={name:(old_o/name).read_text() for name in ['remote_supervisor.py','control_bootstrap.py','read_native_closure.py','cancel_native.py','gcp_launcher.template.py','root-allocation.template.json','launch-spec.template.json']}
for name,h in {
 'remote_supervisor.py':'42648cfba6a2c65e0dac620f74b4d8c9e8d3b0710c9fe532cab0faabab294519',
 'control_bootstrap.py':'30adee1b8b34e7a39911f9f67545f000ddf09528222e6353bde62d6cedf319b2',
 'read_native_closure.py':'67952e679566c9bdbcd0950eb9011817499d1f62bc15aaaf08e357b4ab62498c',
 'cancel_native.py':'d920163c3b4caca4a5e0a1684431bc71ffc3ec8ae854ef933ec5b9f84136e213',
 'gcp_launcher.template.py':'b9ec77160d49d01deea607e378b1a9e84046f2f8bf50e030e7d44e87d10a7528',
 'root-allocation.template.json':'2024211f1710ea167667902f0df483145d22aab701052bd49badb0c0a0d68505',
 'launch-spec.template.json':'d47385075c541c4120da613a6c70ec7f6ddfd662c2670bba48f537c4c2b82dc1'}.items():
 assert sha(old_outer[name].encode())==h,name
scope_old='baseline-r1';scope_new='baseline-r5'
native=change(root_producer.read_text(),scope_old,scope_new,3)
assert len(native.encode())==53736
controller_sha=sha(native.encode())
manifest=json.loads(old_manifest_raw.replace(scope_old,scope_new))
runner=next(x for x in manifest['files'] if x['relative']=='run-baseline.py')
runner.update(bytes=len(native.encode()),sha256=controller_sha,sha=git(native.encode()))
assert manifest['files'][:-1]==old_manifest['files'][:-1]
component_bytes=sum(x['bytes'] for x in manifest['files'])
assert len(manifest['files'])==5 and component_bytes==sum(x['bytes'] for x in old_manifest['files'][:-1])+len(native.encode())
assert component_bytes-old_spec['sourceBytes']==len(native.encode())-len(old_native.encode())
manifest_raw=js(manifest)
supervisor=change(root_supervisor.read_text(),scope_old,scope_new,3)
supervisor=change(supervisor,old_spec['controllerSHA256'],controller_sha,1)
supervisor=change(supervisor,'v["sourceInputBytes"]==79977','v["sourceInputBytes"]=='+str(component_bytes),1)
bootstrap=old_outer['control_bootstrap.py'].replace(scope_old,scope_new)
bootstrap=change(bootstrap,old_spec['controllerSHA256'],controller_sha,1)
closure=old_outer['read_native_closure.py'].replace(scope_old,scope_new)
cancel=old_outer['cancel_native.py'].replace(scope_old,scope_new)
plan={d/'run_original_revision_bookmarks.py':native.encode(),d/'inputs/original-component.json':manifest_raw.encode()}
input_rows=[];unchanged_inputs=[];input_origins={}
for row in old_spec['inputs']:
 source=old_d/'inputs'/row['path'];raw=source.read_bytes()
 assert len(raw)==row['bytes'] and sha(raw)==row['sha256'],row['path']
 new=dict(row)
 if row['path']=='original-component.json':new.update(bytes=len(manifest_raw.encode()),sha256=sha(manifest_raw.encode()));newraw=manifest_raw.encode()
 elif row['path']=='original-blobs/'+old_runner['sha']:
  assert raw==old_native.encode()
  new.update(path='original-blobs/'+runner['sha'],bytes=len(native.encode()),sha256=controller_sha);newraw=native.encode()
 else:
  newraw=raw;unchanged_inputs.append({'old':meta(source),'relative':row['path']})
 target=d/'inputs'/new['path'];plan[target]=newraw;input_rows.append(new);input_origins[str(target)]=meta(source)
assert len(input_rows)==23 and len(unchanged_inputs)==21
spec=json.loads(old_spec_raw.replace(scope_old,scope_new))
spec.update(controllerSHA256=controller_sha,componentManifestSHA256=sha(manifest_raw.encode()),
 inputs=input_rows,sourceBytes=component_bytes,currentRoleAuthority=meta(role))
for peer in spec['peers']:
 role_name={'root':'root','research':'research','atomic':'pdf'}[peer['label']]
 disk,memory=roles['rolesMiB'][role_name]['combined']
 peer.update(label=role_name,diskBytes=disk*1024**2,memoryBytes=memory*1024**2)
assert [p['label'] for p in spec['peers']]==['root','research','pdf']
assert spec['cohort']=='baseline' and spec['methods']==15 and spec['baselineDisposition'] is None
assert spec['sourceOnlyNativeAuthorized'] is False and spec['native']=='NOT_RUN'
assert spec['source']=='83eac610282470663ef9ae493070ee4576f07d49' and spec['sourceDiskBytes']==64*1024**2 and spec['sourceMemoryBytes']==256*1024**2
assert spec['nativeDiskBytes']==2560*1024**2 and spec['nativeMemoryBytes']==2048*1024**2
assert spec['timeoutsSeconds']=={'cleanup':120,'native':180,'work':900}
spec_raw=js(spec);spec_sha=sha(spec_raw.encode());supervisor_sha=sha(supervisor.encode())
plan[d/'native-spec.json']=spec_raw.encode()
for name,body in [('remote_supervisor.py',supervisor),('control_bootstrap.py',bootstrap),('read_native_closure.py',closure),('cancel_native.py',cancel)]:
 plan[od/name]=body.encode()
plan[od/'native-spec.json']=spec_raw.encode()
old_launch=json.loads(old_outer['launch-spec.template.json'])
old_role=old_spec['currentRoleAuthority']
launcher=old_outer['gcp_launcher.template.py'].replace(scope_old,scope_new)
launcher=change(launcher,str(OLD),str(N))
launcher=change(launcher,str(OLD.relative_to(B)),str(N.relative_to(B)))
for a,b in [
 (old_spec['controllerSHA256'],controller_sha),(sha(old_spec_raw.encode()),spec_sha),
 (sha(old_outer['remote_supervisor.py'].encode()),supervisor_sha),
 (sha(old_outer['control_bootstrap.py'].encode()),sha(bootstrap.encode())),
 (sha(old_outer['read_native_closure.py'].encode()),sha(closure.encode())),
 (sha(old_outer['cancel_native.py'].encode()),sha(cancel.encode())),
 (old_role['path'],str(role)),(old_role['sha256'],sha(role.read_bytes()))]:
 launcher=change(launcher,a,b)
plan[od/'gcp_launcher.template.py']=launcher.encode()
allocation=json.loads(old_outer['root-allocation.template.json'].replace(scope_old,scope_new))
allocation.update(controllerSHA256=controller_sha,specSHA256=spec_sha,supervisorSHA256=supervisor_sha)
assert allocation['authorized'] is False and allocation['candidateAuthorized'] is False and allocation['baselineDisposition'] is None
allocation_raw=js(allocation);plan[od/'root-allocation.template.json']=allocation_raw.encode()
launch=json.loads(old_outer['launch-spec.template.json'].replace(scope_old,scope_new).replace(str(OLD),str(N)))
launch.update(controllerSHA256=controller_sha,nativeSpecSHA256=spec_sha,supervisorSHA256=supervisor_sha,
 bootstrapSHA256=sha(bootstrap.encode()),cancelReaderSHA256=sha(cancel.encode()),closureReaderSHA256=sha(closure.encode()),
 launcherSHA256=sha(launcher.encode()))
launch['reviewInputs']['current-held-peer-envelopes']={'path':str(role),'sha256':sha(role.read_bytes())}
assert launch['candidateAuthorized'] is False and launch['allocationSHA256']=='UNBOUND_ROOT_ALLOCATION_SHA256'
assert launch['rootAuthorizationReference']=='UNBOUND_ROOT_NATIVE_GRANT_SHA256'
assert launch['reviewInputs']['controller']['sha256']=='UNBOUND_ROOT_CONTROLLER_SOURCE_REVIEW_SHA256'
assert launch['reviewInputs']['outer']['sha256']=='UNBOUND_ROOT_OUTER_SOURCE_REVIEW_SHA256'
assert len(launch['reviewInputs'])==5
launch_raw=js(launch);plan[od/'launch-spec.template.json']=launch_raw.encode()
route=old_o/'existing-ubuntu-mac1-route-r3.json'
assert sha(route.read_bytes())=='5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4'
plan[od/route.name]=route.read_bytes()
assert len(plan)==34 and sum(len(x) for x in plan.values())<1024**2
assert not (od/'root-allocation.json').exists() and not (od/'launch-spec.json').exists()
expected_review_node=next(n for n in ast.parse(launcher).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='expected_reviews' for t in n.targets))
assert ast.literal_eval(expected_review_node.value)==launch['reviewInputs']
for label,value in [('CONTROLLER_SHA',controller_sha),('NATIVE_SPEC_SHA',spec_sha),('SUPERVISOR_SHA',supervisor_sha),('BOOTSTRAP_SHA',sha(bootstrap.encode())),('CANCEL_SHA',sha(cancel.encode())),('SNAPSHOT_SHA',sha(closure.encode()))]:
 node=next(n for n in ast.parse(launcher).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==label for t in n.targets))
 assert ast.literal_eval(node.value)==value,label
groups=[]
pairs=[('native',root_producer.read_text(),native,{'validate_controls'}),
 ('supervisor',root_supervisor.read_text(),supervisor,{'reconcile'}),
 ('bootstrap',old_outer['control_bootstrap.py'],bootstrap,set()),
 ('closure',old_outer['read_native_closure.py'],closure,set()),
 ('cancel',old_outer['cancel_native.py'],cancel,set()),
 ('launcher',old_outer['gcp_launcher.template.py'],launcher,set())]
for label,before,after,allowed in pairs:
 left,right=funcs(before),funcs(after);assert set(left)==set(right),label
 actual={n for n in left if left[n]!=right[n]};assert actual==allowed,(label,actual,allowed)
 if label=='native':assert right['validate_controls'].replace(scope_new,scope_old)==left['validate_controls']
 if label=='supervisor':assert right['reconcile'].replace('v["sourceInputBytes"]=='+str(component_bytes),'v["sourceInputBytes"]==79977')==left['reconcile']
 groups.append({'group':label,'count':len(left),'exactUnchanged':sorted(set(left)-actual),'changedOnly':sorted(actual),
  'functionBodies':{n:{'beforeSHA256':sha(left[n].encode()),'afterSHA256':sha(right[n].encode())} for n in left}})
assert [x['count'] for x in groups]==[36,12,5,5,0,18]
old_reconcile=funcs(root_supervisor.read_text())['reconcile'];new_reconcile=funcs(supervisor)['reconcile']
before_byte_literal='v["sourceInputBytes"]==79977'
after_byte_literal='v["sourceInputBytes"]=='+str(component_bytes)
byte_offset=old_reconcile.index(before_byte_literal)
assert old_reconcile.count(before_byte_literal)==1 and new_reconcile.count(after_byte_literal)==1
assert old_reconcile[:byte_offset]+after_byte_literal+old_reconcile[byte_offset+len(before_byte_literal):]==new_reconcile
assert new_reconcile[:byte_offset]+before_byte_literal+new_reconcile[byte_offset+len(after_byte_literal):]==old_reconcile
source_byte_binding={'scope':'Only the exact sourceInputBytes equality inside original reconcile',
 'operation':{'index':0,'offsetInWholeReconcile':byte_offset,'before':before_byte_literal,'after':after_byte_literal},
 'beforeWholeReconcileSHA256':sha(old_reconcile.encode()),'afterWholeReconcileSHA256':sha(new_reconcile.encode()),
 'computedFromAllFiveActualInputs':manifest['files'],'actualSum':component_bytes,
 'actualRunnerBytes':len(native.encode()),'actualRunnerSHA256':controller_sha,
 'wholeFunctionForwardAndReverseVerified':True,'allOtherPredicatesAnd24MiBUnchanged':True}
for p,raw in plan.items():
 if p.suffix=='.py':ast.parse(raw.decode(),filename=str(p))
 if p.name.endswith('.json'):json.loads(raw)
 if p.suffix=='.py' and '/inputs/original-route/' not in str(p):
  for old_own_scope in (old_spec['work'],old_spec['control'],old_spec['attempt']):
   assert old_own_scope not in raw.decode(),(str(p),old_own_scope)
assert all('native-retained-controls-r1' not in b.decode() for p,b in plan.items() if p==od/'gcp_launcher.template.py')
fixture=next(x for x in manifest['files'] if x['relative'].startswith('Tests/'))
fixture_raw=plan[d/'inputs/original-blobs'/fixture['sha']].decode()
method_names=re.findall(r'^\s*func\s+(test\w+)\s*\(',fixture_raw,re.M)
assert len(method_names)==15 and len(set(method_names))==15
assert sha(fixture_raw.encode())=='e0534d54b4df839cbbdaa00e79d7b2c1f3e1387cc58f9c5dcca07a8f960f4f2f'
assert manifest['nativeCommand']==[s.replace(scope_old,scope_new) for s in old_manifest['nativeCommand']]
assert manifest['nativeDeadlineSeconds']==180 and manifest['originalMethods']==12 and manifest['newMethods']==3
assert '24*MIB' in supervisor and '1115' in supervisor and 'START+1025' in supervisor
assert 'OWN_DISK, OWN_MEMORY = 2560*MIB, 2048*MIB' in native
assert funcs(native)['put']==funcs(root_producer.read_text())['put'] and funcs(native)['save']==funcs(root_producer.read_text())['save']
payload_bytes=sum(row['bytes'] for row in input_rows)+len(native.encode())+len(supervisor.encode())+len(spec_raw.encode())+len(allocation_raw.encode())
assert payload_bytes<1024**2
outputs=[]
for p,raw in plan.items():outputs.append(put(p,raw))
chain_defs=[
(d/'run_original_revision_bookmarks.py',root_producer.read_text(),native,meta(root_producer)),
(od/'remote_supervisor.py',root_supervisor.read_text(),supervisor,meta(root_supervisor)),
(od/'control_bootstrap.py',old_outer['control_bootstrap.py'],bootstrap,meta(old_o/'control_bootstrap.py')),
(od/'read_native_closure.py',old_outer['read_native_closure.py'],closure,meta(old_o/'read_native_closure.py')),
(od/'cancel_native.py',old_outer['cancel_native.py'],cancel,meta(old_o/'cancel_native.py')),
(d/'inputs/original-component.json',old_manifest_raw,manifest_raw,meta(old_d/'inputs/original-component.json')),
(d/'inputs/original-blobs'/runner['sha'],old_native,native,meta(old_d/'inputs/original-blobs'/old_runner['sha'])),
(d/'native-spec.json',old_spec_raw,spec_raw,meta(old_d/'native-spec.json')),
(od/'native-spec.json',old_spec_raw,spec_raw,meta(old_o/'native-spec.json')),
(od/'gcp_launcher.template.py',old_outer['gcp_launcher.template.py'],launcher,meta(old_o/'gcp_launcher.template.py')),
(od/'root-allocation.template.json',old_outer['root-allocation.template.json'],allocation_raw,meta(old_o/'root-allocation.template.json')),
(od/'launch-spec.template.json',old_outer['launch-spec.template.json'],launch_raw,meta(old_o/'launch-spec.template.json'))]
chains=[inverse(p,before,after,origin) for p,before,after,origin in chain_defs]
assert len(chains)==12
for c in chains:
 v=P(c['origin']['path']).read_text()
 for op in c['operations']:
  assert v[op['offset']:op['offset']+len(op['before'])]==op['before']
  v=v[:op['offset']]+op['after']+v[op['offset']+len(op['before']):]
 assert v==P(c['target']['path']).read_text()
 for op in reversed(c['operations']):
  assert v[op['offset']:op['offset']+len(op['after'])]==op['after']
  v=v[:op['offset']]+op['before']+v[op['offset']+len(op['after']):]
 assert sha(v.encode())==c['beforeSHA256']
for row in protected:assert meta(P(row['path']))==row
assert not (od/'root-allocation.json').exists() and not (od/'launch-spec.json').exists()
private_inputs=[{**meta(d/'inputs'/x['path']),'reason':'Original canonical foreign lease proof body remains private; full bytes copied and verified without filtering.'}
 for x in input_rows if x['path'].startswith('canonical-phase-proof-inputs/')]
assert len(private_inputs)==3 and sum(x['bytes'] for x in private_inputs)==48810
proof={'schema':'pinkha-original-bookmark-r5-whole-source-freeze/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'agent_id':'agent-e5f3e53795564c35a8d9e0db3f7368b4','run':'chat-3c33b21eeb3f4aae90058dc1f3074308','conversation_id':'conv-255b921ab603498188a57fe1ea49dfdb',
 'status':'SOURCE_ONLY_FULL_ORIGINAL_INTEGRATION_FROZEN_NATIVE_NOT_AUTHORIZED','currentRoleAuthority':meta(role),
 'sourceOwnership':'Original Bookmark Engine scope; consume Root47d24 frozen serializer/supervisor pair. No original source or historical runtime mutation.',
 'fixedRootSourceCommit':'4915ad9a45800cdd8287f77e30184507744170af','fixedRootEvidenceCommit':'3792433dde66d57f9f3ba2bacd84413c48e595c8','publicationParent':'eb4935bf84550c066f7a01750638493c78d60981',
 'rootSource':[meta(root_producer),meta(root_supervisor)],'sourceAndFunctionOnlyEvidence':[meta(p) for p in proof_paths],
 'author':meta(AUTHOR),'priorSourceAuthor':meta(PRIOR/'create-original-bookmark15-anonymous-compact-controls-r3-r2.py'),'priorSourceAuthorDiagnostic':meta(PRIOR/'source-author-preparation-diagnostic-r1.json'),'originalAuthor':meta(original_author),'nineAuthorHelpersExact':helper_names,
 'protectedBeforeAndAfter':protected,'protectedCount':len(protected),'outputs':outputs,
 'wholeForwardReverseChains':chains,'chainCount':12,'functionGroups':groups,
 'originalInputCount':23,'immutableInputCount':21,'immutableInputs':unchanged_inputs,'inputOrigins':input_origins,
 'componentFiles':5,'componentSourceBytes':component_bytes,'previousComponentSourceBytes':79977,
 'derivedInstrumentationByteIncrease':component_bytes-old_spec['sourceBytes'],'strictDerivedSourceByteBinding':source_byte_binding,'originalFourComponentRowsUnchanged':manifest['files'][:-1],
 'fixtureMethodCount':15,'fixtureMethods':method_names,'originalMethods':12,'newMethods':3,
 'fixtureSHA256':fixture['sha256'],'nativeCommand':manifest['nativeCommand'],'nativeDeadlineSeconds':180,
 'bootstrapPayloadFiles':27,'bootstrapPayloadBytesWithInertAllocation':payload_bytes,'launcherFixedInputs':26,
 'sourceDiskMiB':64,'sourceMemoryMiB':256,'nativeAllocatedMiB':[0,0],'proposedNativeMiB':[2560,2048],
 'supervisorMemoryMiB':24,'fullSupervisorMemoryQualified':False,'actualNative':'NOT_RUN','candidateAuthorized':False,
 'rootSourceReviews':'UNBOUND','actualRootAllocationPathAbsent':True,'actualLaunchSpecPathAbsent':True,
 'MacActions':0,'NativeInvocations':0,'newControlSuitesExecuted':0,'parserReplays':0,
 'privateInputs':private_inputs,'historicalBaseline':'Original R1 13PASS/2FAIL/8events and30.21875MiB plus R3 13PASS/2FAIL/8events and24.859375MiB wrapper failures retained. No historical replay or baseline qualification claim.',
 'combinedMacFunctionOnly':'Root R5 actual21.859375MiB on exact complete original values; does not qualify full supervisor or Native.',
 'publicationClassification':'Full safe source/inverse/hash references only. Private canonical bodies and fresh ownership intake excluded.'}
fm=put(N/'complete-original-bookmark15-r5-source-freeze-r1.json',js(proof))
diff=''.join(''.join(__import__('difflib').unified_diff(before.splitlines(keepends=True),after.splitlines(keepends=True),fromfile=origin['path'],tofile=str(p))) for p,before,after,origin in chain_defs)
dm=put(N/'original-bookmark15-r5-source.diff',diff)
safe_outputs=[x for x in outputs if x['path'] not in {p['path'] for p in private_inputs}]
delivery={'schema':'pinkha-original-bookmark-r5-source-delivery/1','status':proof['status'],'rootSource':proof['rootSource'],
 'freeze':fm,'diff':dm,'safeOutputs':safe_outputs,'privateOriginalInputReferences':private_inputs,'author':meta(AUTHOR),
 'baseline':{'controller':meta(d/'run_original_revision_bookmarks.py'),'spec':meta(d/'native-spec.json'),'supervisor':meta(od/'remote_supervisor.py'),'launcherTemplate':meta(od/'gcp_launcher.template.py'),'allocationTemplate':meta(od/'root-allocation.template.json'),'launchTemplate':meta(od/'launch-spec.template.json')},
 'reviewPathsExpected':[str(N/'root-controller-source-review-r1.json'),str(N/'root-whole-outer-source-review-r1.json')],
 'sourceOnlyCurrentRole':meta(role),'baselineNativeAllocated':False,'candidatePrepared':False,'candidateNativeAllocated':False,
 'scope':'Only existing original baseline15 acceptance integration. Root controls remain immutable; no alternative runner.',
 'baselineRootGrantNeeded':True,'actualAllocationPathsAbsent':True}
delm=put(N/'SOURCE_DELIVERY.json',js(delivery))
readme="""# Original Bookmark15 baseline R5 source integration

This source-only successor consumes the exact Root nested-framing producer and supervisor published at 4915ad9a45800cdd8287f77e30184507744170af. Root's later safe peer and function outcome are published at 3792433dde66d57f9f3ba2bacd84413c48e595c8. The original component, XCTest fixture, retained-child lifecycle, admission, archive, identity and closure guards remain intact. No Native grant, source stage, Mac query or dispatch occurred.

The only runtime behavior changes are the already reviewed complete-receipt nested JSON whitespace framing and its standard JSONDecoder consumer. Every value and independent mutable container is retained. Current scope changes are fresh baseline-r5 paths and attempts, exact dependent digests, the actual source-only role record and current PDF peer label, and sourceInputBytes computed from all five actual input bodies after binding. The four Swift/manifest inputs and all 15 genuine methods remain exact. No assertion, timeout, 24 MiB memory limit or lifecycle guard is weakened.

This baseline uses the original xcrun swift test command, jobs 2, 180-second Native deadline and full PinkhaRevisionBookmarksTests filter. The fixed 23 inputs and 27-file payload are retained; all 13 historical route files remain historical evidence. Prior consumed baselines, their 13 PASS / 2 FAIL / 8 events and 30.21875 MiB / 24.859375 MiB wrapper failures remain immutable.

Root's actual 21.859375 MiB complete-value Mac function control is function-only evidence. Complete supervisor memory acceptance and this fresh Native phase remain UNQUALIFIED / NOT_RUN. The current role records Engine source 64 MiB disk / 256 MiB RAM and no Native allocation. Source review, actual allocation and launch inputs remain false/UNBOUND or absent. A later exact Root phase grant and unchanged live capacity/ownership gates are required. No candidate controls are prepared.

All 12 whole-file forward/reverse chains, 34 new complete bodies, 21 identical inputs, original function bodies and protected R1/R3 history are mechanically checked. The original nine author helpers are byte-exact. Root's 83 existing GCP controls are reused as prior evidence; no extra suite or Native test was run here.

Three complete original canonical proof JSON bodies remain private GCP/Mac-only. They are copied locally without filtering and referenced publicly by exact size/hash. Private ownership observations, raw foreign leases, runtime wires and archives are excluded from publication. Every published safe source body is read back in full.
"""
rm=put(N/'README.md',readme)
print(json.dumps({'freeze':fm,'diff':dm,'delivery':delm,'readme':rm,'protected':len(protected),'outputs':len(outputs),'chains':len(chains),'componentBytes':component_bytes,'runtime':delivery['baseline'],'safeOutputCount':len(safe_outputs),'privateInputBytes':48810,'Native':0},sort_keys=True))
