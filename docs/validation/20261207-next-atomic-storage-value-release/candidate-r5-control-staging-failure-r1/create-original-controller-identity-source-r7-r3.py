import ast,base64,datetime,difflib,hashlib,json,os,stat,subprocess
from pathlib import Path
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a");A=B/"atomic-storage-release-preclaim"
P=A/"native-acceptance-source-r6-protoc-extraction-candidate";U=A/"native-outer-r6-protoc-extraction-candidate"
N=A/"native-acceptance-source-r7-controller-identity-candidate";O=A/"native-outer-r7-controller-identity-candidate"
F=A/"candidate-r5-control-staging-failure-r1";S=N/"candidate";T=O/"candidate"
ORIGINAL=A/"native-outer-r3-current-engine-identity/create-root-review-binding-r1.py"
original=ORIGINAL.read_bytes();assert len(original)==43985 and hashlib.sha256(original).hexdigest()=="7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb"
names={"sha","blob","ident","read","info","encoded","transform","functions","reviews"}
defs=[n for n in ast.parse(original).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in names];assert len(defs)==9
exec(compile(ast.Module(body=defs,type_ignores=[]),str(ORIGINAL),"exec"),globals())
original_functions=functions(original);assert set(original_functions)==names
authorp=F/"create-original-controller-identity-source-r7-r3.py";authorb=read(__file__)
assert not os.path.lexists(authorp)
with authorp.open("xb")as h:h.write(authorb);h.flush();os.fsync(h.fileno())
assert not os.path.lexists(N) and not os.path.lexists(O)
rolep=B/"current-native-role-dispositions-20261208-0724-r1/root-current-source-role-floor-after-heading-and-atomic-r5-r1.json"
roleb=read(rolep);assert len(roleb)==2010 and sha(roleb)=="a0ed502d753ea37f3de187699375c9ae027e36b339ea9aad9dc0c6dfa40a5502"
role=json.loads(roleb);assert role["rolesMiB"]=={"Atomic":{"disk":160,"memory":256},"Engine":{"disk":64,"memory":256},"Research":{"disk":64,"memory":256},"Root":{"disk":256,"memory":256}}
assert role["currentNativeAllocations"]==[] and role["noOwnershipTransfer"] and role["noPhysicalDeletion"]
dispositionp=Path(role["authority"]["path"]);dispositionb=read(dispositionp)
assert len(dispositionb)==6373 and sha(dispositionb)=="aa9cc8cea17d6e16421ce174705419c67c3ac759c5e76f965e5286ae1e71c396"
baselinep=A/"candidate-baseline-disposition-proposal-r1/root-accepted-qualified-failing-baseline-disposition-r1.json";baselineb=read(baselinep)
assert len(baselineb)==12850 and sha(baselineb)=="0397f5efc93336faeeccd2662d4c5401a7045a3f5ced52fdd09b07acc94af549"
baseline=json.loads(baselineb);assert baseline["accepted"] and baseline["baselineQualifiedForComparison"] and baseline["qualifiedMethodCount"]==10
assert baseline["actualNativeExit"]==65 and not baseline["nativeAcceptance"] and not baseline["candidateNativeAuthorized"]
ownershipp=F/"fresh-source-succession-ownership-read-r1.json";ownershipb=read(ownershipp)
assert len(ownershipb)==3536 and sha(ownershipb)=="73504e8f17b17ab76426b9f5fd19e8eff13e84a271dde6db4e73023705ba7955"
ownership=json.loads(ownershipb);assert ownership["GCPExactScopeProcessMatches"]==[] and all(x["absent"]for x in ownership["proposedSourceNamespaceAbsence"])
freeze_p=P/"whole-source-inverse-and-control-freeze-r1.json";freeze_b=read(freeze_p)
assert len(freeze_b)==267127 and sha(freeze_b)=="893fcd5ae48bfc453c0e7b41a1ecfbac05b51f7ca2762e92f415a1f105bfe2b6"
freeze=json.loads(freeze_b);assert len(freeze["allFrozenControls"])==22
binding_p=U/"current-role-binding-r1.json";binding_b=read(binding_p)
assert len(binding_b)==179020 and sha(binding_b)=="3c98360f4a87153a4f51ce10aa84e3f545f69ec8a2fcc4a6f9188711667bfa0b"
priorbinding=json.loads(binding_b);assert len(priorbinding["allProtectedBeforeAfterExact"])==382
fail_indexp=F/"publication-input-r1.json";fail_indexb=read(fail_indexp);assert sha(fail_indexb)=="818f85aa609bcbddfb8e4914b5db6a9232a60fa79757dd677dbf81988aec7916"
fail_rows=json.loads(fail_indexb)["rows"]
protected={}
for row in priorbinding["allProtectedBeforeAfterExact"]+freeze["allFrozenControls"]+fail_rows:
 p=Path(row["path"]);b=read(p);assert len(b)==row["bytes"] and sha(b)==row["sha256"],str(p)
 if "gitBlobSHA" in row:assert blob(b)==row["gitBlobSHA"],str(p)
 if "gitBlob" in row:assert blob(b)==row["gitBlob"],str(p)
 protected[str(p)]=info(p,b)
for p in [ORIGINAL,authorp,rolep,dispositionp,baselinep,ownershipp,freeze_p,binding_p,fail_indexp,F/"complete-public-failure-readback-r1.json",U/"current-role-public-full-readback-r1.json",U/"root-current-role-binding-source-review-r1.json",U/"candidate/root-one-original-atomic-candidate10-grant-r5.json"]:
 protected[str(p)]=info(p)
prior_authorp=F/"create-original-controller-identity-source-r7.py"
prior_authorb=read(prior_authorp)
diagnosticp=F/"source-author-r7-reverse-filename-context-diagnostic.json"
diagnosticb=encoded(json.loads("{\"ok\":false,\"interpreter\":\"python3\",\"sudo\":true,\"cwd\":null,\"cleanup\":true,\"command\":[\"sudo\",\"python3\",\"/var/lib/sentinelx/uploads/.sentinelx_uploads/script_job_6016bc89ac824c27813e54e969a59532/script.py\"],\"output\":\"Traceback (most recent call last):\\n  File \\\"/var/lib/sentinelx/uploads/.sentinelx_uploads/script_job_6016bc89ac824c27813e54e969a59532/script.py\\\", line 129, in <module>\\n    launcher,launcherchain=transform(old_launcherp,old_launcher,launcher_ops)\\n                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\\n  File \\\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r3-current-engine-identity/create-root-review-binding-r1.py\\\", line 41, in transform\\n    assert back.count(r['new'].encode())==r['occurrences']\\n           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\\nAssertionError\",\"duration\":1.34,\"returncode\":1,\"hub_request_id\":\"hreq_58936b1ab699450c\"}"))
assert read(diagnosticp)==diagnosticb
protected[str(prior_authorp)]=info(prior_authorp,prior_authorb)
protected[str(diagnosticp)]=info(diagnosticp,diagnosticb)
prior_author2p=F/"create-original-controller-identity-source-r7-r2.py";prior_author2b=read(prior_author2p)
diagnostic2p=F/"source-author-r7-complete-closure-namespace-diagnostic.json"
diagnostic2b=encoded(json.loads("{\"ok\":false,\"interpreter\":\"python3\",\"sudo\":true,\"cwd\":null,\"cleanup\":true,\"command\":[\"sudo\",\"python3\",\"/var/lib/sentinelx/uploads/.sentinelx_uploads/script_job_d63cb3234b5947d785aeec73df4d63f2/script.py\"],\"output\":\"Traceback (most recent call last):\\n  File \\\"/var/lib/sentinelx/uploads/.sentinelx_uploads/script_job_d63cb3234b5947d785aeec73df4d63f2/script.py\\\", line 201, in <module>\\n    assert forbidden.encode()not in body,(\\\"stale executable current identity\\\",forbidden)\\n           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\\nAssertionError: ('stale executable current identity', 'candidate-r5-pcm-tmp-20261208-f4487ab8')\",\"duration\":1.55,\"returncode\":1,\"hub_request_id\":\"hreq_355b3facfeda428e\"}"))
assert not os.path.lexists(diagnostic2p)
with diagnostic2p.open("xb")as h:h.write(diagnostic2b);h.flush();os.fsync(h.fileno())
protected[str(prior_author2p)]=info(prior_author2p,prior_author2b);protected[str(diagnostic2p)]=info(diagnostic2p,diagnostic2b)
# All source/runtime and grant parents are read, never executed or overwritten.
old_attempt="candidate-r5-pcm-tmp-20261208-f4487ab8";attempt="candidate-r6-controller-identity-20261208-f4487ab8"
old_work="/Users/m1/builds/pinkha-next-atomic-storage-candidate-r5-pcm-tmp-255b921a-f4487ab8"
work="/Users/m1/builds/pinkha-next-atomic-storage-candidate-r6-controller-identity-255b921a-f4487ab8"
old_root="/Users/m1/builds/pinkha-next-atomic-storage-controls-r5-pcm-tmp-255b921a-f4487ab8"
root="/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8"
old_leaf="native-candidate-r5-pcm-tmp";leaf="native-candidate-r6-controller-identity"
old_control=old_root+"/"+old_leaf;control=root+"/"+leaf
execution=B/"atomic-storage-native-execution"/attempt;assert not os.path.lexists(execution)
ancestry={os.getpid()};cur=os.getppid()
while cur>1 and cur not in ancestry:
 ancestry.add(cur)
 try:cur=int(Path("/proc/"+str(cur)+"/stat").read_text().split(") ",1)[1].split()[1])
 except (OSError,ValueError,IndexError):break
ps=subprocess.run(["ps","-eo","pid=,ppid=,args="],capture_output=True,text=True,timeout=5,check=True).stdout
matching=[]
for line in ps.splitlines():
 z=line.strip().split(None,2)
 if len(z)==3 and int(z[0])not in ancestry and any(str(p)in z[2]for p in [P,U,N,O,execution]):matching.append({"pid":int(z[0]),"args":z[2]})
assert not matching,matching
ownership.update(prewriteAtUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),prewriteExactGCPMatches=matching,AsanaTask="1221258535194862",AsanaFreshReadModifiedUTC="2026-12-08T07:31:41.057Z",OwnAsanaFailureUpdateAcknowledged=True,GitParent="2fdfa95ebc1fa53f9bd7107c019ea66e19142410",currentNativeGrant=None,MacNamespaceAbsenceNotObserved=True)
old_controllerp=P/"candidate/run_original_anytypecore_baseline.py";old_controller=read(old_controllerp)
assert len(old_controller)==85561 and sha(old_controller)=="0267fe79e81af8a2e57c801faf817591edeb315ef49fcfb8d360482e2510ea26"
controller,controllerchain=transform(old_controllerp,old_controller,[(json.dumps(old_work),json.dumps(work),1),(json.dumps(old_control),json.dumps(control),1),(json.dumps(old_attempt),json.dumps(attempt),1)])
f0=functions(old_controller);f1=functions(controller);assert len(f0)==len(f1)==44 and set(f0)==set(f1)
assert {k for k in f0 if f0[k]!=f1[k]}=={"validate_controls"}
assert f1["validate_controls"]==f0["validate_controls"].replace(json.dumps(old_control).encode(),json.dumps(control).encode()).replace(json.dumps(old_attempt).encode(),json.dumps(attempt).encode())
assert f1["allocated_owned_bytes"]==f0["allocated_owned_bytes"] and f1["accepted_baseline_prerequisite"]==f0["accepted_baseline_prerequisite"]
samplerp=P/"allocated_owned_bytes.protoc-extraction-r1.py";sampler=read(samplerp)
assert len(sampler)==12143 and sha(sampler)=="0180a49267ae5768ded92982783f2713d9c9d8436f2e6bcef096043d65cb614d"
assert f1["allocated_owned_bytes"]+b"\n"==sampler;protected[str(samplerp)]=info(samplerp,sampler)
old_bootstrapp=U/"candidate/control_bootstrap.py";old_bootstrap=read(old_bootstrapp)
old_supervisorp=U/"candidate/remote_supervisor.py";old_supervisor=read(old_supervisorp)
assert sha(old_bootstrap)=="b12fb565e686d748aa4bbc892a2cd3754e55cb0663343a8ccd2af24024de415b"
assert sha(old_supervisor)=="d811d3ad195c25096c36a030a6e1209dfb852279376e80b876954d6ba9dcd328"
stale="a69bf1947c553e972c092739ceb571f20a8d0c0a6e54b4abdf5d69f3fb49e3bd"
bootstrap,bootstrapchain=transform(old_bootstrapp,old_bootstrap,[(json.dumps(old_root),json.dumps(root),1),(json.dumps(old_work),json.dumps(work),1),(json.dumps(stale),json.dumps(sha(controller)),1),(json.dumps(old_attempt),json.dumps(attempt),1),(json.dumps(old_leaf),json.dumps(leaf),1)])
supervisor,supervisorchain=transform(old_supervisorp,old_supervisor,[(json.dumps(old_root),json.dumps(root),1),(json.dumps(old_work),json.dumps(work),1),(json.dumps(stale),json.dumps(sha(controller)),1),(json.dumps(old_attempt),json.dumps(attempt),1),(json.dumps(old_leaf),json.dumps(leaf),1)])
assert len(functions(bootstrap))==5 and functions(bootstrap)==functions(old_bootstrap)
assert len(functions(supervisor))==12 and functions(supervisor)==functions(old_supervisor)
assert supervisor.count(b"48*MIB")==old_supervisor.count(b"48*MIB")==3
old_cancelp=U/"candidate/cancel_native.py";old_cancel=read(old_cancelp)
old_closurep=U/"candidate/read_native_closure.py";old_closure=read(old_closurep)
assert len(old_cancel)==2802 and sha(old_cancel)=="176155b4c0c13d00f3f77b5568d83677b02d08257dbf0130e48ec76f33a57ecb"
assert len(old_closure)==10566 and sha(old_closure)=="b4c6b4756d9045535cc9e5acf20aaeff0d42df8d56b3eb758045cc773f9d595c"
cancel,cancelchain=transform(old_cancelp,old_cancel,[(json.dumps(old_root),json.dumps(root),1),(json.dumps(old_leaf),json.dumps(leaf),1),(json.dumps(old_attempt),json.dumps(attempt),1)])
closure,closurechain=transform(old_closurep,old_closure,[(json.dumps(old_work),json.dumps(work),1),(json.dumps(old_control),json.dumps(control),1),(json.dumps(old_attempt),json.dumps(attempt),1)])
assert functions(cancel)==functions(old_cancel)=={} and len(functions(closure))==5 and functions(closure)==functions(old_closure)
old_specp=P/"candidate/native-spec.current-role-r1.json";old_spec=read(old_specp);ns0=json.loads(old_spec)
assert len(old_spec)==10353 and sha(old_spec)=="aac51595e8c1548ed7d01802c94f077c36f8dc4f06e5f5793a29874590e8f6aa"
assert read(U/"candidate/native-spec.current-role-r1.json")==old_spec
peerrows=json.loads(json.dumps(ns0["peers"]))
rolemap={"agent-47d24eb4e77347f6a89ad79ed46edd17":"Root","agent-e5f3e53795564c35a8d9e0db3f7368b4":"Engine","agent-30674a23edc04dc3b3771c6d255c64dd":"Research"}
for row in peerrows:
 q=role["rolesMiB"][rolemap[row["agent_id"]]]
 row["diskBytes"]=q["disk"]*1024**2;row["memoryBytes"]=q["memory"]*1024**2
 row["note"]="Exact current Root a0ed502d source-role authority after explicit ended-runtime forecast disposition aa9cc8ce. Physical bytes, owners and leases remain protected; original live canonical/unknown/foreign/OS and separate Native-allocation gates remain unchanged."
binding=json.loads(json.dumps(ns0["executionBinding"]))
binding["currentPeerEvidence"]=[{"agent_id":r["agent_id"],"path":str(rolep),"bytes":len(roleb),"sha256":sha(roleb)}for r in peerrows]
assert binding["state"]=="BOUND_FOR_SEPARATE_ROOT_ALLOCATION" and binding["sourceOnly"]is True
native_updates={"attempt":attempt,"control":control,"controllerSHA256":sha(controller),"executionBinding":binding,"peers":peerrows,"work":work}
native_ops=[]
for key,value in native_updates.items():
 before=json.dumps(key)+": "+json.dumps(ns0[key],sort_keys=True,indent=2).replace("\n","\n  ")
 after=json.dumps(key)+": "+json.dumps(value,sort_keys=True,indent=2).replace("\n","\n  ")
 native_ops.append((before,after,1))
native,nativechain=transform(old_specp,old_spec,native_ops);ns1=json.loads(native)
assert ns1=={**ns0,**native_updates}
assert ns1["baselinePrerequisite"]==ns0["baselinePrerequisite"] and ns1["inputs"]==ns0["inputs"] and all(x is None for x in ns1["sourceReview"].values())
old_launcherp=U/"candidate/gcp_launcher.current-role-r1.py";old_launcher=read(old_launcherp)
assert len(old_launcher)==26460 and sha(old_launcher)=="023cadd6f94b296ec3323ec23d6c8a4325dc54cab6d1639a9e1ceec096f2e2fc"
rv0=reviews(old_launcher);rv=json.loads(json.dumps(rv0))
assert len(rv)==9
rv["controller"]={"path":str(S/"root-controller-source-review-r1.json"),"sha256":None}
rv["whole-new-outer-review"]={"path":str(T/"root-whole-outer-source-review-r1.json"),"sha256":None}
for k in rv:
 if k not in ("controller","whole-new-outer-review"):assert rv[k]==rv0[k]
old_text=old_launcher.decode();assigns={}
for n in ast.parse(old_text).body:
 if isinstance(n,ast.Assign):
  for target in n.targets:
   if isinstance(target,ast.Name):assigns[target.id]=n
launcher_ops=[]
for key,value in [("CONTROLLER_SHA",sha(controller)),("NATIVE_SPEC_SHA",sha(native)),("SUPERVISOR_SHA",sha(supervisor)),("BOOTSTRAP_SHA",sha(bootstrap)),("CANCEL_SHA",sha(cancel)),("SNAPSHOT_SHA",sha(closure))]:
 before=ast.get_source_segment(old_text,assigns[key]);launcher_ops.append((before,key+"="+json.dumps(value),1))
for key,parent,child in [("TRANSPORT_ROOT",U/"candidate",T),("SOURCE_ROOT",P/"candidate",S)]:
 before=ast.get_source_segment(old_text,assigns[key]);oldliteral=str(parent.relative_to(B));newliteral=str(child.relative_to(B));assert before.count(oldliteral)==1
 launcher_ops.append((before,before.replace(oldliteral,newliteral),1))
before=ast.get_source_segment(old_text,assigns["expected_reviews"]);launcher_ops.append((before,"expected_reviews="+repr(rv),1))
launcher_ops.extend([(json.dumps(old_root),json.dumps(root),1),(json.dumps(old_work),json.dumps(work),1),(json.dumps(old_attempt),json.dumps(attempt),1),(json.dumps("/"+old_leaf),json.dumps("/"+leaf),1)])
launcher_ops.extend([('native_spec_raw=plain(TRANSPORT_ROOT/"native-spec.current-role-r1.json",MIB)','native_spec_raw=plain(TRANSPORT_ROOT/"native-spec.json",MIB)',1),('"native-spec.json":(TRANSPORT_ROOT/"native-spec.current-role-r1.json",NATIVE_SPEC_SHA)','"native-spec.json":(TRANSPORT_ROOT/"native-spec.json",NATIVE_SPEC_SHA)',1)])
launcher,launcherchain=transform(old_launcherp,old_launcher,launcher_ops)
assert len(functions(launcher))==18 and functions(launcher)==functions(old_launcher)
assert reviews(launcher)==rv
old_allocp=U/"candidate/root-allocation.current-role-r1.template.json";old_alloc=read(old_allocp);a0=json.loads(old_alloc)
assert len(old_alloc)==1228 and sha(old_alloc)=="9fa11a185065efad667ad12a197af69129d3403f611d6d4ed91549c9ddf28a32"
allocation_updates={"attempt":attempt,"controllerSHA256":sha(controller),"specSHA256":sha(native),"supervisorSHA256":sha(supervisor),"rootSourceReviewSHA256":None}
allocation_ops=[]
for key,value in allocation_updates.items():
 allocation_ops.append((json.dumps(key)+": "+json.dumps(a0[key],sort_keys=True,indent=2).replace("\n","\n  "),json.dumps(key)+": "+json.dumps(value,sort_keys=True,indent=2).replace("\n","\n  "),1))
allocation,allocationchain=transform(old_allocp,old_alloc,allocation_ops);a1=json.loads(allocation)
assert a1=={**a0,**allocation_updates} and a1["authorized"]is False and a1["rootAuthorizationReference"]is None and a1["candidateAuthorized"]is True
old_launchp=U/"candidate/launch-spec.current-role-r1.template.json";old_launch=read(old_launchp);l0=json.loads(old_launch)
assert len(old_launch)==8326 and sha(old_launch)=="a53da27632a0eb552ae360d97f98c1230b2864f4e37df33a11b06523e6c45951"
launch_updates={"cancelReaderSHA256":sha(cancel),"closureReaderSHA256":sha(closure),"attempt":attempt,"allocationGCPPath":str(T/"root-allocation.json"),"allocationSHA256":sha(allocation),"bootstrapSHA256":sha(bootstrap),"control":control,"controllerSHA256":sha(controller),"executionBinding":binding,"gcpExecutionDirectory":str(execution),"launcherSHA256":sha(launcher),"nativeSpecSHA256":sha(native),"peers":peerrows,"reviewInputs":rv,"rootSourceReviewSHA256":None,"supervisorSHA256":sha(supervisor),"workspace":work}
launch_ops=[]
for key,value in launch_updates.items():
 launch_ops.append((json.dumps(key)+": "+json.dumps(l0[key],sort_keys=True,indent=2).replace("\n","\n  "),json.dumps(key)+": "+json.dumps(value,sort_keys=True,indent=2).replace("\n","\n  "),1))
launch,launchchain=transform(old_launchp,old_launch,launch_ops);l1=json.loads(launch)
assert l1=={**l0,**launch_updates} and l1["nativeAllocation"]is False and l1["rootAuthorizationReference"]is None and l1["candidateAuthorized"]is True
changed={
 str(P/"candidate/run_original_anytypecore_baseline.py"):(old_controllerp,controller,controllerchain),
 str(P/"candidate/native-spec.json"):(old_specp,native,nativechain),
 str(U/"candidate/native-spec.json"):(U/"candidate/native-spec.current-role-r1.json",native,nativechain),
 str(U/"candidate/remote_supervisor.py"):(old_supervisorp,supervisor,supervisorchain),
 str(U/"candidate/control_bootstrap.py"):(old_bootstrapp,bootstrap,bootstrapchain),
 str(U/"candidate/gcp_launcher.py"):(old_launcherp,launcher,launcherchain),
 str(U/"candidate/root-allocation.template.json"):(old_allocp,allocation,allocationchain),
 str(U/"candidate/launch-spec.template.json"):(old_launchp,launch,launchchain),
 str(U/"candidate/cancel_native.py"):(old_cancelp,cancel,cancelchain),
 str(U/"candidate/read_native_closure.py"):(old_closurep,closure,closurechain)}
outputs={};chains=[];diffs=[]
for row in freeze["allFrozenControls"]:
 old=Path(row["path"]);assert old.is_relative_to(P)or old.is_relative_to(U)
 child=N/old.relative_to(P)if old.is_relative_to(P)else O/old.relative_to(U)
 if str(old)in changed:
  parent,body,chain=changed[str(old)];pb=read(parent);chain=json.loads(json.dumps(chain));chain["parent"]=info(parent,pb)
 else:
  parent=old;pb=read(parent);body,chain=transform(parent,pb,[])
 protected[str(parent)]=info(parent,pb)
 chain.update(childPath=str(child),childGitBlobSHA=blob(body));outputs[child]=body;chains.append(chain)
 if body!=pb:
  diffp=Path(str(child)+".diff");outputs[diffp]="".join(difflib.unified_diff(pb.decode().splitlines(True),body.decode().splitlines(True),fromfile=str(parent),tofile=str(child))).encode();diffs.append(str(diffp))
assert len(chains)==22 and len(diffs)==10
# Cross-check every current executable consumer against complete actual child bodies.
constants={}
for label,body in [("controller",controller),("bootstrap",bootstrap),("supervisor",supervisor),("launcher",launcher)]:
 values={}
 for n in ast.parse(body).body:
  if isinstance(n,ast.Assign)and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
   try:values[n.targets[0].id]=ast.literal_eval(n.value)
   except (ValueError,TypeError):pass
 constants[label]=values
assert constants["bootstrap"]["CONTROL_SHA"]==constants["supervisor"]["CONTROLLER_SHA"]==constants["launcher"]["CONTROLLER_SHA"]==sha(controller)
assert constants["launcher"]["NATIVE_SPEC_SHA"]==sha(native)==a1["specSHA256"]==l1["nativeSpecSHA256"]
assert constants["launcher"]["SUPERVISOR_SHA"]==sha(supervisor)==a1["supervisorSHA256"]==l1["supervisorSHA256"]
assert constants["launcher"]["BOOTSTRAP_SHA"]==sha(bootstrap)==l1["bootstrapSHA256"]
assert sha(launcher)==l1["launcherSHA256"] and sha(allocation)==l1["allocationSHA256"]
assert ns1["controllerSHA256"]==a1["controllerSHA256"]==l1["controllerSHA256"]==sha(controller)
assert ns1["attempt"]==a1["attempt"]==l1["attempt"]==attempt
assert ns1["control"]==l1["control"]==control and ns1["work"]==l1["workspace"]==work
assert ns1["peers"]==l1["peers"]==peerrows and ns1["executionBinding"]==l1["executionBinding"]==binding
assert ns1["baselinePrerequisite"]==l1["baselinePrerequisite"] and ns1["baselinePrerequisite"]["sha256"]==sha(baselineb)==a1["baselineDispositionSHA256"]
assert a1["rootSourceReviewSHA256"]is l1["rootSourceReviewSHA256"]is rv["controller"]["sha256"]is rv["whole-new-outer-review"]["sha256"]is None
for body in [controller,bootstrap,supervisor,launcher,native,allocation,launch,outputs[T/"cancel_native.py"],outputs[T/"read_native_closure.py"]]:
 for forbidden in [stale,sha(old_controller),sha(old_bootstrap),sha(old_supervisor),sha(old_cancel),sha(old_closure),old_attempt,old_work,old_root]:
  assert forbidden.encode()not in body,("stale executable current identity",forbidden)
assert constants["launcher"]["CANCEL_SHA"]==sha(outputs[T/"cancel_native.py"])==l1["cancelReaderSHA256"] and constants["launcher"]["SNAPSHOT_SHA"]==sha(outputs[T/"read_native_closure.py"])==l1["closureReaderSHA256"]
# Exercise the existing bootstrap allocation identity expression as pure source data.
# Do not execute any runtime function, authority predicate, compiler or Mac command.
payload_fixed={"run_original_anytypecore_baseline.py":controller,"native-spec.json":native,"remote_supervisor.py":supervisor}
assert len(ns1["inputs"])==11
for item in ns1["inputs"]:
 b=outputs[S/"inputs"/item["path"]];assert len(b)==item["bytes"]and sha(b)==item["sha256"]
 payload_fixed["inputs/"+item["path"]]=b
payload_fixed["root-allocation.json"]=allocation;assert len(payload_fixed)==15 and all(len(b)<=1024**2 for b in payload_fixed.values())
payload={"schema":"pinkha.atomic-storage-native-control-payload/1","agent_id":constants["bootstrap"]["AGENT"],"conversation_id":constants["bootstrap"]["CONVERSATION"],"run":constants["bootstrap"]["RUN"],"source":constants["bootstrap"]["SOURCE"],"attempt":attempt,"files":{name:{"bytes":len(b),"sha256":sha(b),"base64":base64.b64encode(b).decode()}for name,b in payload_fixed.items()}}
payload_raw=(json.dumps(payload,sort_keys=True)+"\n").encode();assert len(payload_raw)<=2*1024**2
cfg={**l1,"agent":payload["agent_id"],"conversation":payload["conversation_id"],"run":payload["run"],"allocationRecord":a1,"allocationRaw":allocation.decode(),"payloadSHA256":sha(payload_raw),"fileIdentities":{k:{"bytes":len(v),"sha256":sha(v)}for k,v in payload_fixed.items()}}
expression=[n for n in ast.walk(ast.parse(bootstrap))if isinstance(n,ast.For)and ast.unparse(n.target)=="(key, expected_value)"]
assert len(expression)==1 and isinstance(expression[0].iter.func.value,ast.Dict)
env={**constants["bootstrap"],"CFG":cfg,"obj":payload,"MIB":1024**2}
expected=eval(compile(ast.Expression(expression[0].iter.func.value),"original-bootstrap-identity-dict-only","eval"),{"__builtins__":{}},env)
assert all(a1[k]==v for k,v in expected.items())
assert len(expected)==15
pureidentity={"schema":"pinkha.atomic-r7-full-executable-identity-dependencies/1","currentControllerSHA256":sha(controller),"bootstrapCONTROL_SHA":constants["bootstrap"]["CONTROL_SHA"],"supervisorCONTROLLER_SHA":constants["supervisor"]["CONTROLLER_SHA"],"launcherCONTROLLER_SHA":constants["launcher"]["CONTROLLER_SHA"],"allFifteenOriginalBootstrapAllocationIdentityFields":expected,"allFifteenEqualSourceAllocation":True,"payload15Files":[{"path":k,"bytes":len(v),"sha256":sha(v)}for k,v in payload_fixed.items()],"payloadBytes":len(payload_raw),"payloadSHA256":sha(payload_raw),"sourcePayloadNotDispatched":True,"currentOriginalAuthorityLeavesRemainUnbound":True,"currentRoleAuthority":info(rolep,roleb),"allStaleCurrentExecutableDigestsAndNamespacesAbsent":True,"runtimeFunctionsExecuted":0}
pkg=json.loads(outputs[S/"inputs/original-package-inputs.json"]);fixture=pkg["newIdenticalFixture"]["content"].encode()
assert len(fixture)==27334 and sha(fixture)=="a95fa6ba97b995b37886c1f3f21af439f0e587ea5c220937fa5b4471a65c5946"
assert len(ns1["expectedCases"])==10 and ns1["expectedCases"]==ns0["expectedCases"]
assert ns1["timeoutsSeconds"]==ns0["timeoutsSeconds"] and ns1["dependencies"]==ns0["dependencies"] and ns1["originalPackage"]==ns0["originalPackage"]
outer_functions={}
for name,count in [("gcp_launcher.py",18),("remote_supervisor.py",12),("control_bootstrap.py",5),("read_native_closure.py",5),("cancel_native.py",0)]:
 parent=old_launcherp if name=="gcp_launcher.py"else U/"candidate"/name
 before=functions(read(parent));after=functions(outputs[T/name]);assert len(before)==len(after)==count and before==after
 outer_functions[name]={"count":count,"allWholeFunctionBodiesUnchanged":True,"functions":{k:sha(v)for k,v in before.items()},"parent":info(parent),"child":info(T/name,outputs[T/name])}
for p,row in protected.items():assert info(p)==row,("protected_changed",p)
control_rows=[info(Path(c["childPath"]),outputs[Path(c["childPath"])])for c in chains]
memo={"schema":"pinkha.worker-record-of-root-source-continuation/1","authorityKind":"Existing collaboration Root instruction, not a new Native grant","recordedBy":"agent-8af61d3d52e94198b2d2a0e250635bbb","run":"chat-f4487ab8e6b34c8dabbdda5d676e76ed","text":"Root /root source continuation received 2026-12-08: Confirmed your concrete diagnosis: original bootstrap and supervisor retain the N5 controller digest, so the consumed candidate failed before Native. Continue the narrow repair in BOTH original consumers, all dependent digests and a fresh one-use namespace; preserve original function bodies/guards, 10 real methods, baseline0397 and failed attempt. Publish the full literal inverse/source/readback. No replay of f70. Root later explicitly authorized binding exact a0ed roles and preserved consumed failure, ordinary source preparation only. This is this worker's verbatim coordination record, not a newly issued Root grant.","NativeAuthorized":False,"MacActionAuthorized":False,"currentRootRoleAuthority":info(rolep,roleb),"consumedFailedJob":"job_f70ebb6e757c","failureIntake":info(F/"complete-failure-intake-r1.json"),"failurePublicReadback":info(F/"complete-public-failure-readback-r1.json")}
profile={"cohort":"candidate","attempt":attempt,"source":ns1["source"],"baselineSource":baseline["source"],"work":work,"control":control,"gcpExecutionDirectory":str(execution),"controller":info(S/"run_original_anytypecore_baseline.py",controller),"nativeSpec":info(S/"native-spec.json",native),"bootstrap":info(T/"control_bootstrap.py",bootstrap),"supervisor":info(T/"remote_supervisor.py",supervisor),"launcher":info(T/"gcp_launcher.py",launcher),"allocationTemplate":info(T/"root-allocation.template.json",allocation),"launchTemplate":info(T/"launch-spec.template.json",launch),"actualNativeAuthorized":False,"sourceExecutionBinding":binding,"currentRootControllerReview":None,"currentRootOuterReview":None,"qualifiedFailedBaseline":info(baselinep,baselineb)}
proof={"schema":"pinkha.original-atomic-candidate-r7-current-controller-identity-source-freeze/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"SOURCE_IMPLEMENTED_CURRENT_EXECUTABLE_IDENTITIES_MATCH_REVIEW_AND_NATIVE_UNBOUND","agent":"agent-8af61d3d52e94198b2d2a0e250635bbb","run":"chat-f4487ab8e6b34c8dabbdda5d676e76ed","task":"1221258535194862","parentCommit":"2fdfa95ebc1fa53f9bd7107c019ea66e19142410","sourceAuthority":memo,"completeNamespaceDiagnostic":{"priorAuthor":info(prior_author2p),"diagnostic":info(diagnostic2p),"meaning":"Complete executable stale-namespace check detected the original cancel/closure module-level path and attempt literals before runtime output. Each original module now maps exactly three literals; all zero/five helpers and guard logic remain exact."},"authorOnlyDiagnostic":{"priorAuthor":info(prior_authorp),"diagnostic":info(diagnosticp),"meaning":"Original inverse uniqueness caught an ambiguous filename token before any R7 runtime output; two exact original assignment/entry contexts preserve intended bytes and original runtime functions."},"parentFreeze":info(freeze_p),"actualParentCurrentBinding":info(binding_p),"actualFailedAttemptPreserved":info(F/"complete-failure-intake-r1.json"),"actualBothHostClosurePreserved":True,"currentRootRole":info(rolep,roleb),"endedForecastDisposition":info(dispositionp,dispositionb),"nativeFunctions":{k:{"beforeSHA256":sha(f0[k]),"afterSHA256":sha(f1[k]),"unchanged":f0[k]==f1[k]}for k in f0},"native43OtherFunctionsByteExact":True,"validateControlsOnlyTwoOwnNamespaceLiterals":True,"unchangedSampler":info(samplerp,sampler),"unchangedBaselinePrerequisiteSHA256":sha(f1["accepted_baseline_prerequisite"]),"outerFunctions":outer_functions,"allOriginal18Launcher12Supervisor5Bootstrap5ClosureFunctionsExact":True,"original9AuthorFunctions":{k:sha(v)for k,v in original_functions.items()},"originalAuthor":info(ORIGINAL),"wholeSourceInverses":chains,"fullInverseCount":22,"changedCurrentControlCount":10,"allFrozenControls":control_rows,"frozenControlCount":22,"frozenControlBytes":sum(r["bytes"]for r in control_rows),"protectedOriginals":list(protected.values()),"protectedOriginalCount":len(protected),"allProtectedBeforeAfterExact":True,"fullExecutableIdentityConsistency":pureidentity,"all11OriginalInputsExact":True,"allSixHistoricalAndProductReviewsAndActualBaselineExact":True,"originalPackage":freeze["originalPackage"],"wrapperAllowance":freeze["wrapperAllowance"],"48MiBAllThreeSitesAndOriginalHighWaterEnforcementUnchanged":True,"freshOwnership":ownership,"profile":profile,"currentPeerFields":peerrows,"currentAtomicMiB":[160,256],"futureNativeMiB":[2560,2048],"futureCombinedMiB":[2720,2304],"candidateInertMarkerTrueIsNotAuthorization":True,"actualAllocationFalse":True,"noCurrentNativeGrant":True,"nativeInvocationCount":0,"MacActions":0,"newProbeRuns":0,"noPhysicalOrOwnershipRelease":True}
outputs[N/"allocated_owned_bytes.protoc-extraction-r1.py"]=sampler
outputs[N/"current-root-role-authority.json"]=roleb
outputs[N/"root-ended-runtime-forecast-disposition.json"]=dispositionb
outputs[N/"fresh-source-ownership-r1.json"]=encoded(ownership)
outputs[N/"source-continuation-authority-record-r1.json"]=encoded(memo)
outputs[N/"full-executable-identity-dependency-proof-r1.json"]=encoded(pureidentity)
outputs[N/"whole-source-inverse-and-control-freeze-r1.json"]=encoded(proof)
plan={"schema":"pinkha.original-atomic-candidate-r7-controller-identity-source-plan/1","status":proof["status"],"profile":profile,"freeze":info(N/"whole-source-inverse-and-control-freeze-r1.json",outputs[N/"whole-source-inverse-and-control-freeze-r1.json"]),"identityProof":info(N/"full-executable-identity-dependency-proof-r1.json",outputs[N/"full-executable-identity-dependency-proof-r1.json"]),"sourceOnly":True,"NativeOrMacAuthority":False,"currentMiB":[160,256],"original69Files10Methods3Pins1028And80AppPinsUnchanged":True,"currentTwoReviewLeavesUnbound":True,"next":"Normal full publication/readback, then exact Root current source review bindings and a separate one-use Native grant. Never replay consumed f70."}
outputs[N/"PLAN.json"]=encoded(plan);outputs[O/"PLAN.json"]=encoded(plan)
outputs[N/"SOURCE_R7.md"]=("""# Original Atomic candidate: complete controller identity propagation

The previous sole candidate job f70ebb failed before Native because the original bootstrap and supervisor still pinned the prior N5 controller digest. The original assertion prevented any control-directory creation or Native dispatch. Its entire failure and both-host closure remain preserved.

This successor changes only the two consumer controller constants, the fresh own attempt/work/control/source namespaces, the current Root role data and strictly dependent identities. All 43 other native functions are byte-exact; validate_controls changes only its two original own path/attempt literals. The original 18 launcher, 12 supervisor, five bootstrap and five closure functions are unchanged. The cancel module retains its complete logic while its three own namespace literals follow the fresh attempt; the closure module also changes only three top-level namespace literals. The accepted sampler0180 and all original package sources, ten fixture methods, pins and baseline0397 remain unchanged.

A complete dependency check now reads the actual derived controller, bootstrap, supervisor, launcher, specs and allocation template bodies. The original bootstrap allocation-identity dictionary is evaluated as source data and all fifteen fields match. The fifteen source payload bodies are rehashed; no runtime or authority predicate is executed. The 48MiB supervisor threshold, all three enforcement/reporting sites, high-water measurement and original timing/canonical capacity guards are unchanged.

Root a0ed502d declares only source forecasts: Root256/256, Engine64/256, Research64/256 and Atomic160/256. These numbers follow explicit ended-runtime disposition aa9cc8ce; physical caches, leases, failed evidence and ownership remain unchanged.

All22 whole-byte inverses and the protected originals are retained. Current Root source review leaves and actual Native authorization remain unbound. No Mac or Native invocation occurred, and the consumed attempt cannot be replayed.
""").encode()
for p in [N,O]:assert not os.path.lexists(p)
for p in outputs:assert p.is_relative_to(N)or p.is_relative_to(O);assert not os.path.lexists(p)
for p,b in outputs.items():
 p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 with p.open("xb")as h:h.write(b);h.flush();os.fsync(h.fileno())
 p.chmod(0o644);assert read(p)==b
for p,row in protected.items():assert info(p)==row,("protected_changed_final",p)
publication={**outputs,authorp:authorb,prior_authorp:prior_authorb,diagnosticp:diagnosticb,prior_author2p:prior_author2b,diagnostic2p:diagnostic2b,F/"complete-public-failure-readback-r1.json":read(F/"complete-public-failure-readback-r1.json"),ownershipp:ownershipb}
rows=[info(p,b)for p,b in publication.items()]
index={"schema":"pinkha.atomic-candidate-r7-original-source-publication-input/1","parentCommit":"2fdfa95ebc1fa53f9bd7107c019ea66e19142410","rows":rows,"fileCount":len(rows),"totalBytes":sum(x["bytes"]for x in rows),"NativeOrMacAuthority":False,"allConsumedR5AndR6SourcesPreserved":True}
indexp=N/"publication-input-r1.json"
with indexp.open("xb")as h:h.write(encoded(index));h.flush();os.fsync(h.fileno())
print(json.dumps({"freeze":info(N/"whole-source-inverse-and-control-freeze-r1.json"),"identityProof":info(N/"full-executable-identity-dependency-proof-r1.json"),"publication":info(indexp),"filesIncludingIndex":len(rows)+1,"bytesIncludingIndex":index["totalBytes"]+len(read(indexp)),"profile":profile,"all22Inverses":True,"protectedFiles":len(protected),"originalHelperCounts":[43,18,12,5,5],"NativeActions":0,"MacActions":0},ensure_ascii=False))
