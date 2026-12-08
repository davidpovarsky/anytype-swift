import ast,datetime,hashlib,json,pathlib,re,sys,os,stat
P=pathlib.Path
B=P('/mnt/development/projects/evidence/pinkha-next-255b921a')
PRIOR=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing'
N=B/'root-bookmark-candidate-r6-live-allocation-integration-r1'
R=B/'root-bookmark-live-allocation-fix-r1/source-r1'
AUTHOR=N/'prepare-original-bookmark-candidate-r6-source-r1.py'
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

assert N.resolve()==N and N.stat().st_uid==0
assert {p.name for p in N.iterdir()}=={AUTHOR.name,'SOURCE_OWNERSHIP_R1.json','source-claim-and-original-sdk-handoff-delivery-r1.private.json'}
claim=json.loads((N/'SOURCE_OWNERSHIP_R1.json').read_bytes())
assert sha((N/'SOURCE_OWNERSHIP_R1.json').read_bytes())=='a0034594b482cb6e167c072a370406d1e3280eacdb37ff4643a652cb2d8e444e'
assert claim['sourceAuthor']=='agent-47d24eb4e77347f6a89ad79ed46edd17' and claim['newNativeAllocated'] is False
origin_author=PRIOR/'create-original-bookmark15-candidate-nested-framing-controls-r5-r1.py'
assert sha(origin_author.read_bytes())=='0cc18c68d2876ea87651c0594ba637c8c3d403a9217386dbe8c416b7e8c639da'
assert funcs(origin_author.read_text())==funcs(AUTHOR.read_text()) and len(funcs(AUTHOR.read_text()))==9
delivery_path=PRIOR/'SOURCE_DELIVERY.json'
delivery=json.loads(delivery_path.read_bytes())
assert sha(delivery_path.read_bytes())=='17fea1102e364d59bfd1d156f602b580447517bb79a687801ed20e9b3f11822d'
frozen_path=PRIOR/'complete-original-bookmark15-candidate-r5-source-freeze-r1.json'
frozen=json.loads(frozen_path.read_bytes())
assert sha(frozen_path.read_bytes())=='b20c027d00b2f2d771fc7dc9cb11338b002c951464b10ea075b3d084df658cd8'
role=B/'current-native-role-dispositions-20261208-0724-r1/root-current-role-floor-shared18-native-after-bookmark-failure-r1.json'
assert sha(role.read_bytes())=='6a41cb0b93087ebe38811588af3291355a02a9a4851e4f2966a908290321b266'
roles=json.loads(role.read_bytes())
assert roles['rolesMiB']['engine']['source']==[64,256] and roles['rolesMiB']['engine']['native']==[0,0]
assert roles['rolesMiB']['root']['source']==[256,256] and roles['rolesMiB']['root']['native']==[0,0]
assert roles['rolesMiB']['pdf']['combined']==[2720,2304]
failure=B/'root-bookmark-r5-candidate-failure-independent-review-r1/root-complete-original-candidate15-r5-failure-disposition-r1.json'
assert sha(failure.read_bytes())=='bf950df18e916a6d7fc742649c6b0bc1fcf9536ea8a8f5a38cfbfc05476f82b5'
helper=R/'run_original_revision_bookmarks.py'
assert sha(helper.read_bytes())=='2564ec02bfe500e8e515beac9a29810071152ff3ab91877c032e0f3c1565c7c2'
peer=B/'engine-original-bookmark-live-allocation-source-peer-r1/independent-original-allocation-source-review-r1.json'
assert sha(peer.read_bytes())=='8ae5b63da3fbc1928a5ae3310e042980f8858f6951005dbb63e303c81f72ab0c'
assert json.loads(peer.read_bytes())['actionableSourceDefects']==[]
controls=R/'original-allocation-filesystem-controls-r1.json'
assert sha(controls.read_bytes())=='701b4e3dd38131a0c6ba98d6a2a9750f06e0a4a15287f21ed2423286575f64fa'
pub=R/'independent-peer-public-readback-r1.json'
assert sha(pub.read_bytes())=='30fbb6a2ea52bfb7489a517336ad03f73a539fc80de8a1365a9051f9710f2743'
protected_map={x['path']:x for x in frozen['outputs']}
for p in [delivery_path,frozen_path,origin_author,role,failure,helper,peer,controls,pub,N/'SOURCE_OWNERSHIP_R1.json']:
 protected_map[str(p)]=meta(p)
for x in protected_map.values():
 p=P(x['path']);assert p.is_file() and not p.is_symlink() and p.resolve()==p
 actual=meta(p)
 assert actual['bytes']==x['bytes'] and actual['sha256']==x['sha256'],str(p)
protected=[meta(P(x)) for x in sorted(protected_map)]
old_d=PRIOR/'candidate';old_o=old_d/'outer';d=N/'candidate';od=d/'outer'
assert not d.exists() and not od.exists()
scope_old='candidate-r5';scope_new='candidate-r6'
old_native=(old_d/'run_original_revision_bookmarks.py').read_text()
assert sha(old_native.encode())=='b55291a793ce3b60de1307eea8b7ed07d45b8eeca1691009624f2ce623fbf36c'
helper_text=helper.read_text()
before_functions=funcs(old_native);helper_functions=funcs(helper_text)
assert set(before_functions)==set(helper_functions) and len(helper_functions)==36
assert {k for k in before_functions if before_functions[k]!=helper_functions[k]}=={'allocated_owned_bytes'}
assert swapfn(helper_text,'allocated_owned_bytes',before_functions['allocated_owned_bytes'])==old_native
native=change(helper_text,scope_old,scope_new,3)
assert native.replace(scope_new,scope_old)==helper_text
controller_sha=sha(native.encode())
old_spec_raw=(old_d/'native-spec.json').read_text();old_spec=json.loads(old_spec_raw)
assert sha(old_spec_raw.encode())=='61af97cb4f0242b4ba1349d0b7a32c1416398c51de4132bc2e79efdf66bae2e8'
old_manifest_raw=(old_d/'inputs/original-component.json').read_text();old_manifest=json.loads(old_manifest_raw)
assert sha(old_manifest_raw.encode())=='667ca43fecbedb611aa811e0207af6a6a951efe259752ee72bb4eb56a296abd7'
old_runner=next(x for x in old_manifest['files'] if x['relative']=='run-final.py')
assert old_runner['sha256']==sha(old_native.encode()) and old_runner['bytes']==53741
manifest=json.loads(old_manifest_raw.replace(scope_old,scope_new))
runner=next(x for x in manifest['files'] if x['relative']=='run-final.py')
runner.update(bytes=len(native.encode()),sha256=controller_sha,sha=git(native.encode()))
assert manifest['files'][:-1]==old_manifest['files'][:-1]
component_bytes=sum(x['bytes'] for x in manifest['files'])
assert component_bytes==82759 and component_bytes-old_spec['sourceBytes']==1919
manifest_raw=js(manifest)
old_outer={name:(old_o/name).read_text() for name in ['remote_supervisor.py','control_bootstrap.py','read_native_closure.py','cancel_native.py','gcp_launcher.template.py','root-allocation.template.json','launch-spec.template.json']}
assert sha(old_outer['remote_supervisor.py'].encode())=='f4205d70a544feea10d38c3c7693ca7ad26f0933b0a12237982b2183628c9991'
supervisor=change(old_outer['remote_supervisor.py'],scope_old,scope_new,3)
supervisor=change(supervisor,old_spec['controllerSHA256'],controller_sha,1)
supervisor=change(supervisor,'v["sourceInputBytes"]==80840','v["sourceInputBytes"]=='+str(component_bytes),1)
bootstrap=change(old_outer['control_bootstrap.py'],scope_old,scope_new)
bootstrap=change(bootstrap,old_spec['controllerSHA256'],controller_sha,1)
closure=change(old_outer['read_native_closure.py'],scope_old,scope_new)
cancel=change(old_outer['cancel_native.py'],scope_old,scope_new)
plan={d/'run_original_revision_bookmarks.py':native.encode(),d/'inputs/original-component.json':manifest_raw.encode()}
input_rows=[];unchanged_inputs=[];input_origins={}
for row in old_spec['inputs']:
 source=old_d/'inputs'/row['path'];raw=source.read_bytes()
 assert len(raw)==row['bytes'] and sha(raw)==row['sha256'],row['path']
 new=dict(row)
 if row['path']=='original-component.json':
  new.update(bytes=len(manifest_raw.encode()),sha256=sha(manifest_raw.encode()));newraw=manifest_raw.encode()
 elif row['path']=='original-blobs/'+old_runner['sha']:
  assert raw==old_native.encode()
  new.update(path='original-blobs/'+runner['sha'],bytes=len(native.encode()),sha256=controller_sha);newraw=native.encode()
 else:
  newraw=raw;unchanged_inputs.append({'old':meta(source),'relative':row['path']})
 target=d/'inputs'/new['path'];plan[target]=newraw;input_rows.append(new);input_origins[str(target)]=meta(source)
assert len(input_rows)==23 and len(unchanged_inputs)==21
spec=json.loads(old_spec_raw.replace(scope_old,scope_new))
spec.update(controllerSHA256=controller_sha,componentManifestSHA256=sha(manifest_raw.encode()),inputs=input_rows,sourceBytes=component_bytes,currentRoleAuthority=meta(role))
for p in spec['peers']:
 disk,memory=roles['rolesMiB'][p['label']]['combined']
 p.update(diskBytes=disk*1024**2,memoryBytes=memory*1024**2)
assert [(p['diskBytes']//1024**2,p['memoryBytes']//1024**2) for p in spec['peers']]==[(256,256),(64,256),(2720,2304)]
assert spec['sourceOnlyNativeAuthorized'] is False and spec['status']=='SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT' and spec['native']=='NOT_RUN'
assert spec['source']==old_spec['source']=='fb46c3e00019fd2f12e93a264f46d4a9c0b4bcb4'
assert spec['baselineDisposition']==old_spec['baselineDisposition']
assert spec['sourceDiskBytes']==64*1024**2 and spec['sourceMemoryBytes']==256*1024**2
assert spec['nativeDiskBytes']==2560*1024**2 and spec['nativeMemoryBytes']==2048*1024**2
assert spec['timeoutsSeconds']==old_spec['timeoutsSeconds']=={'cleanup':120,'native':180,'work':900}
spec_raw=js(spec);spec_sha=sha(spec_raw.encode());supervisor_sha=sha(supervisor.encode())
plan[d/'native-spec.json']=spec_raw.encode()
for name,body in [('remote_supervisor.py',supervisor),('control_bootstrap.py',bootstrap),('read_native_closure.py',closure),('cancel_native.py',cancel)]:
 plan[od/name]=body.encode()
plan[od/'native-spec.json']=spec_raw.encode()
old_launch=json.loads(old_outer['launch-spec.template.json'])
old_role=old_spec['currentRoleAuthority']
launcher=change(old_outer['gcp_launcher.template.py'],scope_old,scope_new)
launcher=change(launcher,str(PRIOR),str(N))
launcher=change(launcher,str(PRIOR.relative_to(B)),str(N.relative_to(B)))
for a,b in [
 (old_spec['controllerSHA256'],controller_sha),(sha(old_spec_raw.encode()),spec_sha),
 (sha(old_outer['remote_supervisor.py'].encode()),supervisor_sha),
 (sha(old_outer['control_bootstrap.py'].encode()),sha(bootstrap.encode())),
 (sha(old_outer['read_native_closure.py'].encode()),sha(closure.encode())),
 (sha(old_outer['cancel_native.py'].encode()),sha(cancel.encode())),
 (old_role['path'],str(role)),(old_role['sha256'],sha(role.read_bytes()))]:
 launcher=change(launcher,a,b)
allocation=json.loads(old_outer['root-allocation.template.json'].replace(scope_old,scope_new))
allocation.update(controllerSHA256=controller_sha,specSHA256=spec_sha,supervisorSHA256=supervisor_sha)
assert allocation['authorized'] is False and allocation['rootAuthorizationReference']=='UNBOUND_ROOT_NATIVE_GRANT_SHA256'
allocation_raw=js(allocation);plan[od/'root-allocation.template.json']=allocation_raw.encode()
launch=json.loads(old_outer['launch-spec.template.json'].replace(scope_old,scope_new).replace(str(PRIOR),str(N)))
launch.update(controllerSHA256=controller_sha,nativeSpecSHA256=spec_sha,supervisorSHA256=supervisor_sha,
 bootstrapSHA256=sha(bootstrap.encode()),cancelReaderSHA256=sha(cancel.encode()),closureReaderSHA256=sha(closure.encode()))
launch['reviewInputs']['current-held-peer-envelopes']={'path':str(role),'sha256':sha(role.read_bytes())}
review_node=next(n for n in ast.parse(launcher).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='expected_reviews' for t in n.targets))
review_text=ast.get_source_segment(launcher,review_node.value)
assert ast.literal_eval(review_node.value)==launch['reviewInputs']
assert len(launch['reviewInputs'])==6
for label,p in [('original-candidate-r5-failure',failure),('original-allocation-helper-source-peer',peer),('original-allocation-helper-filesystem-controls',controls),('original-allocation-helper-peer-public-readback',pub)]:
 launch['reviewInputs'][label]={'path':str(p),'sha256':sha(p.read_bytes())}
launcher=change(launcher,review_text,json.dumps(launch['reviewInputs'],sort_keys=True,separators=(',',':')),1)
plan[od/'gcp_launcher.template.py']=launcher.encode();launch['launcherSHA256']=sha(launcher.encode())
assert len(launch['reviewInputs'])==10
assert launch['reviewInputs']['controller']['sha256']=='UNBOUND_ROOT_CONTROLLER_SOURCE_REVIEW_SHA256'
assert launch['reviewInputs']['outer']['sha256']=='UNBOUND_ROOT_OUTER_SOURCE_REVIEW_SHA256'
assert launch['allocationSHA256']=='UNBOUND_ROOT_ALLOCATION_SHA256' and launch['rootAuthorizationReference']=='UNBOUND_ROOT_NATIVE_GRANT_SHA256'
assert launch['agent_id']==allocation['agent_id']==claim['originalRuntimeOperator']
launch_raw=js(launch);plan[od/'launch-spec.template.json']=launch_raw.encode()
route=old_o/'existing-ubuntu-mac1-route-r3.json'
assert sha(route.read_bytes())=='5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4'
plan[od/route.name]=route.read_bytes()
assert len(plan)==34 and sum(len(x) for x in plan.values())<1024**2
groups=[]
pairs=[('native',old_native,native,{'allocated_owned_bytes','validate_controls'}),
 ('supervisor',old_outer['remote_supervisor.py'],supervisor,{'reconcile'}),
 ('bootstrap',old_outer['control_bootstrap.py'],bootstrap,set()),
 ('closure',old_outer['read_native_closure.py'],closure,set()),
 ('cancel',old_outer['cancel_native.py'],cancel,set()),
 ('launcher',old_outer['gcp_launcher.template.py'],launcher,set())]
for label,before,after,allowed in pairs:
 left,right=funcs(before),funcs(after);assert set(left)==set(right)
 actual={k for k in left if left[k]!=right[k]};assert actual==allowed,(label,actual)
 if label=='native':
  assert right['allocated_owned_bytes']==helper_functions['allocated_owned_bytes']
  assert after.replace(scope_new,scope_old)==helper_text
 if label=='supervisor':
  assert right['reconcile'].replace('v["sourceInputBytes"]==82759','v["sourceInputBytes"]==80840')==left['reconcile']
 groups.append({'group':label,'count':len(left),'changedOnly':sorted(actual),'unchanged':sorted(set(left)-actual),
 'bodies':{k:{'beforeSHA256':sha(left[k].encode()),'afterSHA256':sha(right[k].encode())} for k in left}})
assert [x['count'] for x in groups]==[36,12,5,5,0,18]
for label,value in [('CONTROLLER_SHA',controller_sha),('NATIVE_SPEC_SHA',spec_sha),('SUPERVISOR_SHA',supervisor_sha),('BOOTSTRAP_SHA',sha(bootstrap.encode())),('CANCEL_SHA',sha(cancel.encode())),('SNAPSHOT_SHA',sha(closure.encode()))]:
 node=next(n for n in ast.parse(launcher).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==label for t in n.targets))
 assert ast.literal_eval(node.value)==value,label
for p,raw in plan.items():
 assert not os.path.lexists(p)
 if p.suffix=='.py':ast.parse(raw.decode(),filename=str(p),feature_version=(3,9))
 if p.suffix=='.json':json.loads(raw)
 if p.suffix=='.py' and '/inputs/original-route/' not in str(p):
  for old_own_scope in (old_spec['work'],old_spec['control'],old_spec['attempt']):
   assert old_own_scope not in raw.decode(),(str(p),old_own_scope)
fixture=next(x for x in manifest['files'] if x['relative'].startswith('Tests/'))
fixture_raw=plan[d/'inputs/original-blobs'/fixture['sha']].decode()
methods=re.findall(r'^\s*func\s+(test\w+)\s*\(',fixture_raw,re.M)
assert len(methods)==15 and len(set(methods))==15 and fixture['sha256']=='e0534d54b4df839cbbdaa00e79d7b2c1f3e1387cc58f9c5dcca07a8f960f4f2f'
assert manifest['nativeCommand']==[s.replace(scope_old,scope_new) for s in old_manifest['nativeCommand']]
assert manifest['nativeDeadlineSeconds']==180 and manifest['originalMethods']==12 and manifest['newMethods']==3
assert '24*MIB' in supervisor and '1115' in supervisor and 'START+1025' in supervisor
assert 'OWN_DISK, OWN_MEMORY = 2560*MIB, 2048*MIB' in native
assert not (od/'root-allocation.json').exists() and not (od/'launch-spec.json').exists()
payload_bytes=sum(x['bytes'] for x in input_rows)+len(native.encode())+len(supervisor.encode())+len(spec_raw.encode())+len(allocation_raw.encode())
assert payload_bytes<1024**2
outputs=[put(p,b) for p,b in plan.items()]
defs=[
(d/'run_original_revision_bookmarks.py',old_native,native,meta(old_d/'run_original_revision_bookmarks.py')),
(od/'remote_supervisor.py',old_outer['remote_supervisor.py'],supervisor,meta(old_o/'remote_supervisor.py')),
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
chains=[inverse(p,before,after,origin) for p,before,after,origin in defs]
assert len(chains)==12
for x in protected:assert meta(P(x['path']))==x
private=[{**meta(d/'inputs'/x['path']),'reason':'Unchanged full original canonical foreign proofs; GCP/Mac only, excluded from publication.'} for x in input_rows if x['path'].startswith('canonical-phase-proof-inputs/')]
assert len(private)==3 and sum(x['bytes'] for x in private)==48810
proof={'schema':'root-original-bookmark-candidate-r6-source-freeze/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
'sourceAuthor':claim['sourceAuthor'],'sourceAuthorRun':claim['sourceAuthorRun'],'originalRuntimeOperator':claim['originalRuntimeOperator'],
'status':'SOURCE_ONLY_NATIVE_NOT_AUTHORIZED','priorDelivery':meta(delivery_path),'priorFullSourceFreeze':meta(frozen_path),
'currentRoleAuthority':meta(role),'sourceOwnership':meta(N/'SOURCE_OWNERSHIP_R1.json'),
'fixedHelperSourceCommit':'6a934c1232a861e1bf43efafe99924f692b403e4','fixedHelperPeerCommit':'e90079d512914ebc308aedb38fcee55484022359',
'helper':meta(helper),'helperPeer':meta(peer),'retainedActualSourceControls':meta(controls),'priorCandidateFailure':meta(failure),
'author':meta(AUTHOR),'originalSourceAuthor':meta(origin_author),'nineAuthorHelpersByteExact':True,
'protectedBeforeAndAfter':protected,'protectedCount':len(protected),'outputs':outputs,'wholeForwardReverseChains':chains,'chainCount':12,'functionGroups':groups,
'wholeComponentFiles':5,'componentSourceBytes':component_bytes,'priorComponentSourceBytes':80840,'helperDeltaBytes':1919,
'originalFourProductFixtureManifestInputsUnchanged':manifest['files'][:-1],'componentManifest':meta(d/'inputs/original-component.json'),
'originalInputs':23,'unchangedCopiedInputs':unchanged_inputs,'immutableInputCount':21,'inputOrigins':input_origins,
'fixtureMethods':methods,'fixtureMethodCount':15,'fixtureSHA256':fixture['sha256'],'nativeCommand':manifest['nativeCommand'],
'nativeDeadlineSeconds':180,'bootstrapPayloadFiles':27,'bootstrapPayloadBytesWithInertAllocation':payload_bytes,'launcherReviewInputs':10,
'completePriorFailureAndHelperProofsBoundInOriginalGenericReviewInputs':True,'supervisorMemoryLimitBytes':24*1024**2,
'noMacActions':True,'NativeInvocations':0,'newRuntimeControlInvocations':0,'actualAllocationAndLaunchPathsAbsent':True,
'originalOperatorIdentityInert':True,'candidateNativeAllocatedMiB':[0,0],'proposedNativeMiB':[2560,2048],
'futureGrantMustRebindCurrentRoleAndPeers':True,'currentPDFNativeStillHeld':True,'privateInputs':private,
'limits':'Original Native candidate R5 remains0tests/-15 and false acceptance; no retry performed. R6 consumes only reviewed original helper plus phase/data literals. Original full raw archive/live reread limitations remain. Source-only placeholders and candidateAuthorized profile marker grant nothing.'}
fm=put(N/'complete-original-bookmark-candidate-r6-source-freeze-r1.json',js(proof))
diff=''.join(''.join(__import__('difflib').unified_diff(a.splitlines(keepends=True),b.splitlines(keepends=True),fromfile=o['path'],tofile=str(p))) for p,a,b,o in defs)
dm=put(N/'original-bookmark-candidate-r6-source.diff',diff)
safe=[x for x in outputs if x['path'] not in {p['path'] for p in private}]
entry={'schema':'root-original-bookmark-candidate-r6-source-entry/1','status':proof['status'],'freeze':fm,'diff':dm,'author':meta(AUTHOR),'ownership':meta(N/'SOURCE_OWNERSHIP_R1.json'),
'safeOutputs':safe,'privateOriginalInputReferences':private,'candidate':{'controller':meta(d/'run_original_revision_bookmarks.py'),'spec':meta(d/'native-spec.json'),'supervisor':meta(od/'remote_supervisor.py'),'launcherTemplate':meta(od/'gcp_launcher.template.py'),'allocationTemplate':meta(od/'root-allocation.template.json'),'launchTemplate':meta(od/'launch-spec.template.json')},
'currentRole':meta(role),'reviewPathsExpected':[str(N/'root-controller-source-review-r1.json'),str(N/'root-whole-outer-source-review-r1.json')],'actualNative':'NOT_RUN','newAllocation':False,'futureOperatorHandoffRequired':True,'sourceAuthor':claim['sourceAuthor']}
em=put(N/'SOURCE_ENTRY_R6.json',js(entry))
print(json.dumps({'entry':em,'freeze':fm,'diff':dm,'outputs':len(outputs),'protected':len(protected),'chains':len(chains),'componentBytes':component_bytes,'privateBytes':48810,'candidate':entry['candidate'],'Native':0}))
