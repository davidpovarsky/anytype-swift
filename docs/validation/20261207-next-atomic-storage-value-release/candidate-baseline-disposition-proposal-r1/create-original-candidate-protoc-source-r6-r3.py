import ast,datetime,difflib,hashlib,json,os,stat,subprocess,re
from pathlib import Path
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a");A=B/"atomic-storage-release-preclaim"
P5=A/"native-acceptance-source-r5-pcm-tmp-candidate";U5=A/"native-outer-r5-pcm-tmp-candidate"
N=A/"native-acceptance-source-r6-protoc-extraction-candidate";O=A/"native-outer-r6-protoc-extraction-candidate"
D=A/"candidate-baseline-disposition-proposal-r1";S=N/"candidate";T=O/"candidate"
ORIGINAL=A/"native-outer-r3-current-engine-identity/create-root-review-binding-r1.py"
original_bytes=ORIGINAL.read_bytes()
assert len(original_bytes)==43985 and hashlib.sha256(original_bytes).hexdigest()=="7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb"
helper_names={"sha","blob","ident","read","info","encoded","transform","functions","reviews"}
defs=[n for n in ast.parse(original_bytes).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in helper_names]
assert len(defs)==9
exec(compile(ast.Module(body=defs,type_ignores=[]),str(ORIGINAL),"exec"),globals())
original_helper_functions=functions(original_bytes);assert set(original_helper_functions)==helper_names
intake=json.loads("{\"atUTC\":\"2026-12-08T06:46:35.588337+00:00\",\"heartbeats\":[{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-f4487ab8e6b34c8dabbdda5d676e76ed.json\",\"sha256\":\"220fb24837dd135f34a9b943dbc8a47a6a92ed7a09167a47373ca1b0fa28faf4\",\"body\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-f4487ab8e6b34c8dabbdda5d676e76ed\",\"state\":\"working\",\"stage\":\"Atomic full custody and witness qualification public; candidate gate preparation\",\"evidence\":\"53792110:56files/4225351B exact,c050 readback;536b22witnesses/10methods. Baseline3PASS7FAIL/exit65,wrapper31.625/24MiBFAIL retained. Closure315918. Current160/256; candidateNativefalse.\",\"at\":1796711762,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-8af61d3d52e94198b2d2a0e250635bbb\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO / PDF R2\",\"first_at\":1796683685}},{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-3c33b21eeb3f4aae90058dc1f3074308.json\",\"sha256\":\"e297ccce9765e1301a92740f7d64d9b710b77f5978de2765bab8affcc03d3963\",\"body\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-3c33b21eeb3f4aae90058dc1f3074308\",\"state\":\"working\",\"stage\":\"Core40 ONE candidate-r5 GRANTED6b8376; exact original binding/publication then dispatch; current2624/2304\",\"evidence\":\"Root f149 current immediately: Engine2624/2304, Research2624/2304, Atomic160/256, Root256/256. Reviewsbe725/da9b, sourcecaa06/e59d full30. Actualallocation/intent/execution freshabsent06:40; original live guards authoritative. No job yet; no retry/cleanup.\",\"at\":1796712161,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-e5f3e53795564c35a8d9e0db3f7368b4\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO\",\"first_at\":1796683698}},{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-b7578f4c020e43849da5337f9fd906ab.json\",\"sha256\":\"078aeafb2d8e1b160cddc90b948af604f9ae9155135d2e2b8f9b0b1d8bd63f8d\",\"body\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-b7578f4c020e43849da5337f9fd906ab\",\"state\":\"working\",\"stage\":\"Heading R5 source and stage published; final grants UNBOUND\",\"evidence\":\"R4 actor1240 PASS20052/bb00. R5 c34/42f, stage3f862/44a65, transport5e08/066605 public40f4; full10 bodies2357058B exact/d9df. Native0; no Mac action. Research2624/2304+GCP256/512 held. Await new Root Engine2624/2304 authority before binding; Atomic160/256. No replay/release.\",\"at\":1796711862,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-30674a23edc04dc3b3771c6d255c64dd\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"Pinkha Research Workspace\",\"first_at\":1796504342}},{\"path\":\"/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-244d5457ef784b1384cfaa7e4fc4d880.json\",\"sha256\":\"e78285d96b013e5ed01f06bc70c59a53a627a1edb5fec0a21de99f4c6f85d473\",\"body\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-244d5457ef784b1384cfaa7e4fc4d880\",\"state\":\"working\",\"stage\":\"Core40R5 one-use grant6b837; HeadingR5 stage86a8; Atomic qualified failed baseline0397 and exact sampler consumption\",\"evidence\":\"Core sourcebe725/da9 accepted ONE6b837 binding; currentf149 Root256/256 Engine2624/2304 Research2624/2304 Atomic160/256. Heading35+18payload exact stage86a8; Atomic22witness/10methods0397 failedbaseline, acf125 source0180. NEXT117 SENT06:33:07; next06:58:07.\",\"at\":1796712332,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-47d24eb4e77347f6a89ad79ed46edd17\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO\",\"first_at\":1796504269}}],\"matchingSourceOrExecutionProcesses\":[],\"newGCPPaths\":[{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-acceptance-source-r6-protoc-extraction-candidate\",\"lexists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r6-protoc-extraction-candidate\",\"lexists\":false},{\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-native-execution/candidate-r5-pcm-tmp-20261208-f4487ab8\",\"lexists\":false}],\"noMacObservation\":true,\"Asana\":{\"task\":\"1221258535194862\",\"modified_at\":\"2026-12-08T06:35:19.482Z\",\"completed\":false},\"Git\":{\"ref\":\"refs/heads/codex/chatgpt-wave15-next-atomic-storage-value-release-20261207\",\"node_id\":\"REF_kwDOTOG_cdoASnJlZnMvaGVhZHMvY29kZXgvY2hhdGdwdC13YXZlMTUtbmV4dC1hdG9taWMtc3RvcmFnZS12YWx1ZS1yZWxlYXNlLTIwMjYxMjA3\",\"url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/git/refs/heads/codex/chatgpt-wave15-next-atomic-storage-value-release-20261207\",\"object\":{\"sha\":\"33e803276c1904a674e01948eb836267f2ff1ef8\",\"type\":\"commit\",\"url\":\"https://api.github.com/repos/davidpovarsky/anytype-swift/git/commits/33e803276c1904a674e01948eb836267f2ff1ef8\"}}}")
assert intake["Git"]["object"]["sha"]=="33e803276c1904a674e01948eb836267f2ff1ef8"
assert intake["matchingSourceOrExecutionProcesses"]==[] and all(not x["lexists"] for x in intake["newGCPPaths"])
grantp=D/"root-original-engine-sampler-consumption-source-authority-r1.json";grantb=read(grantp)
assert len(grantb)==4786 and sha(grantb)=="acf125ce749e616f0eff9b8eed9065e8ca8cc22ef99df3be6c0abc3afa33689e"
grant=json.loads(grantb);assert grant["sourceOnlyAuthorized"] and not grant["NativeAuthorized"] and not grant["newMacActionAuthorized"]
assert grant["agent"]=="agent-8af61d3d52e94198b2d2a0e250635bbb" and grant["run"]=="chat-f4487ab8e6b34c8dabbdda5d676e76ed"
assert grant["currentAtomicMiB"]==[160,256]
baselinep=Path(grant["actualBaselineDisposition"]["path"]);baselineb=read(baselinep)
assert len(baselineb)==12850 and sha(baselineb)=="0397f5efc93336faeeccd2662d4c5401a7045a3f5ced52fdd09b07acc94af549"
baseline=json.loads(baselineb);assert baseline["accepted"] and baseline["baselineQualifiedForComparison"] and baseline["qualifiedMethodCount"]==10
assert baseline["source"]=="523cfc1622fa9b7ea749fb4b95b0f8f6d614e771" and baseline["cohort"]=="baseline"
assert not baseline["baselineNativePass"] and not baseline["nativeAcceptance"] and not baseline["candidateNativeAuthorized"]
assert baseline["actualNativeExit"]==65 and baseline["wrapperBudgetFailure"]["wrapperMemoryBudgetExceeded"]
heldp=Path(grant["currentHeldAuthority"]["path"]);heldb=read(heldp)
assert len(heldb)==2913 and sha(heldb)=="f1496663a2f37a8c9663c38c59e948ad466279cb36dfb6297527f610f5235a03"
held=json.loads(heldb);roles={x["agent"]:x for x in held["roles"]}
expected_roles={"agent-47d24eb4e77347f6a89ad79ed46edd17":(256,256),"agent-e5f3e53795564c35a8d9e0db3f7368b4":(2624,2304),"agent-30674a23edc04dc3b3771c6d255c64dd":(2624,2304),"agent-8af61d3d52e94198b2d2a0e250635bbb":(160,256)}
assert {k:(v["diskMiB"],v["memoryMiB"]) for k,v in roles.items()}==expected_roles
fp=P5/"whole-source-inverse-and-control-freeze-r1.json";fb=read(fp)
assert len(fb)==251815 and sha(fb)=="354ff6b0f4157241374d1d810ebe5b2512a5c89645e9f5686934704879c411d6"
freeze=json.loads(fb);assert len(freeze["protectedOriginals"])==310 and len(freeze["allFrozenControls"])==21
protected={}
for row in freeze["protectedOriginals"]+freeze["allFrozenControls"]:
 p=Path(row["path"]);b=read(p);assert len(b)==row["bytes"] and sha(b)==row["sha256"],str(p)
 if "gitBlob" in row:assert blob(b)==row["gitBlob"],str(p)
 if "gitBlobSHA" in row:assert blob(b)==row["gitBlobSHA"],str(p)
 protected[str(p)]=info(p,b)
for p in [ORIGINAL,fp,grantp,baselinep,heldp,D/"exact-existing-engine-to-atomic-sampler-mapping-r1.json",P5/"candidate/root-controller-source-review-r1.json",U5/"candidate/root-whole-outer-source-review-r1.json"]:
 protected[str(p)]=info(p)
corep=Path(grant["acceptedOriginalEngineFunction"]["path"]);coreb=read(corep)
assert len(coreb)==12155 and sha(coreb)=="e7844429694391b08945c7b30ca91c7a96ee506068a93c05e3ee4b08aececc86"
mapped,mp=transform(corep,coreb,[
 ('"original-native40"','"original-native10"',1),
 ('".anytypecore-cohort40-owner.json"','".atomic-storage-owner.json"',2)])
assert len(mapped)==12143 and sha(mapped)=="0180a49267ae5768ded92982783f2713d9c9d8436f2e6bcef096043d65cb614d"
for item in [grant["acceptedOriginalEngineFunction"],grant["acceptedOriginalEngineRootReview"],grant["actual39GCPControlOutcomes"],grant["mappingProof"]]:
 p=Path(item["path"]);b=read(p);assert len(b)==item["bytes"] and sha(b)==item["sha256"];protected[str(p)]=info(p,b)
assert not os.path.lexists(N) and not os.path.lexists(O)
authorp=D/"create-original-candidate-protoc-source-r6-r3.py";authorb=read(__file__)
assert not os.path.lexists(authorp)
with authorp.open("xb") as f:f.write(authorb);f.flush();os.fsync(f.fileno())
protected[str(authorp)]=info(authorp)
prior_authorp=D/"create-original-candidate-protoc-source-r6.py";protected[str(prior_authorp)]=info(prior_authorp)
diagnosticp=D/"source-author-r1-literal-assumption-diagnostic.json"
diagnosticb=encoded(json.loads("{\"ok\":false,\"interpreter\":\"python3\",\"sudo\":true,\"cwd\":null,\"cleanup\":true,\"command\":[\"sudo\",\"python3\",\"/var/lib/sentinelx/uploads/.sentinelx_uploads/script_job_605cfc259cb547c3896ca1df6eee488a/script.py\"],\"output\":\"Traceback (most recent call last):\\n  File \\\"/var/lib/sentinelx/uploads/.sentinelx_uploads/script_job_605cfc259cb547c3896ca1df6eee488a/script.py\\\", line 124, in <module>\\n    before=ast.get_source_segment(old_text,assigns[key]);assert before.count(str(oldroot))==1\\n                                                                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\\nAssertionError\",\"duration\":1.21,\"returncode\":1,\"hub_request_id\":\"hreq_ee7d356c8a254b78\"}"))
assert read(diagnosticp)==diagnosticb
protected[str(diagnosticp)]=info(diagnosticp)
prior_author2p=D/"create-original-candidate-protoc-source-r6-r2.py";protected[str(prior_author2p)]=info(prior_author2p)
diagnostic2p=D/"source-author-r2-cancel-function-count-diagnostic.json"
diagnostic2b=encoded(json.loads("{\"ok\":false,\"interpreter\":\"python3\",\"sudo\":true,\"cwd\":null,\"cleanup\":true,\"command\":[\"sudo\",\"python3\",\"/var/lib/sentinelx/uploads/.sentinelx_uploads/script_job_658d0564723d4761a78426d5853fd32d/script.py\"],\"output\":\"Traceback (most recent call last):\\n  File \\\"/var/lib/sentinelx/uploads/.sentinelx_uploads/script_job_658d0564723d4761a78426d5853fd32d/script.py\\\", line 194, in <module>\\n    assert len(oldfs)==len(newfs)==count and oldfs==newfs,(name,len(oldfs),count)\\n           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\\nAssertionError: ('cancel_native.py', 0, 5)\",\"duration\":1.01,\"returncode\":1,\"hub_request_id\":\"hreq_1b1c27bb39f74c00\"}"))
with diagnostic2p.open("xb") as f:f.write(diagnostic2b);f.flush();os.fsync(f.fileno())
protected[str(diagnostic2p)]=info(diagnostic2p)
# No generated controller, launcher, compiler, probe, SSH or Mac code is invoked.
ancestry={os.getpid()};cur=os.getppid()
while cur>1 and cur not in ancestry:
 ancestry.add(cur)
 try:cur=int(Path("/proc/"+str(cur)+"/stat").read_text().split(") ",1)[1].split()[1])
 except (OSError,ValueError,IndexError):break
ps=subprocess.run(["ps","-eo","pid=,ppid=,args="],capture_output=True,text=True,check=True,timeout=5).stdout
matching=[]
for line in ps.splitlines():
 z=line.strip().split(None,2)
 if len(z)==3 and int(z[0]) not in ancestry and any(str(p) in z[2] for p in [P5,U5,N,O]):matching.append({"pid":int(z[0]),"args":z[2]})
assert not matching,matching
intake.update(prewriteAtUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),prewriteMatchingProcesses=matching)
outputs={};chains=[];changes={}
oldcontrollerp=P5/"candidate/run_original_anytypecore_baseline.py";oldcontroller=read(oldcontrollerp)
assert len(oldcontroller)==80011 and sha(oldcontroller)=="a69bf1947c553e972c092739ceb571f20a8d0c0a6e54b4abdf5d69f3fb49e3bd"
f0=functions(oldcontroller);fm=functions(mapped);assert len(f0)==44 and set(fm)=={"allocated_owned_bytes"}
assert fm["allocated_owned_bytes"]+b"\n"==mapped
controller,controller_chain=transform(oldcontrollerp,oldcontroller,[(f0["allocated_owned_bytes"].decode(),fm["allocated_owned_bytes"].decode(),1)])
f1=functions(controller);assert set(f1)==set(f0)
assert {k for k in f0 if f0[k]!=f1[k]}=={"allocated_owned_bytes"}
assert f1["accepted_baseline_prerequisite"]==f0["accepted_baseline_prerequisite"] and f1["validate_controls"]==f0["validate_controls"]
assert f1["allocated_owned_bytes"]+b"\n"==mapped
# The original unused Mac N5 attempt/work/control namespaces are deliberately
# retained; a fresh GCP source successor does not alter native validation logic.
oldspecp=P5/"candidate/native-spec.json";oldspec=read(oldspecp);assert sha(oldspec)=="275f8d49da484c68726bc63f9704431f71d12212d5c0b76d9713387aa46cf41f"
assert read(U5/"candidate/native-spec.json")==oldspec
ns0=json.loads(oldspec);assert ns0["executionBinding"] is None and ns0["baselinePrerequisite"] is None
peerrows=json.loads(json.dumps(ns0["peers"]))
for row in peerrows:
 role=roles[row["agent_id"]]
 row["diskBytes"]=role["diskMiB"]*1024**2;row["memoryBytes"]=role["memoryMiB"]*1024**2
 row["note"]="Exact current Root f1496663 held-role envelope; source preparation only. Original live canonical capacity/unknown/foreign/OS guards and separate one-use Native allocation remain required."
assert all((x["diskBytes"],x["memoryBytes"])==(y["diskBytes"],y["memoryBytes"]) for x,y in zip(peerrows,ns0["peers"]))
binding={"actualNativeAuthority":"SEPARATE_ROOT_GRANT_REQUIRED","currentPeerEvidence":[{"agent_id":row["agent_id"],"bytes":len(heldb),"path":str(heldp),"sha256":sha(heldb)} for row in peerrows],"qualifiedRootHEAD":"83eac610282470663ef9ae493070ee4576f07d49","resourceRelease":False,"sourceOnly":True,"state":"BOUND_FOR_SEPARATE_ROOT_ALLOCATION"}
reference={"source":baseline["source"],"cohort":"baseline","qualifiedMethodCount":10,"sha256":sha(baselineb),"bytes":len(baselineb)}
input0=ns0["inputs"][-1];assert input0=={"bytes":None,"mode":"100644","path":"accepted-baseline-disposition.json","sha256":None}
input1={**input0,"bytes":len(baselineb),"sha256":sha(baselineb)}
native_ops=[
 ('"controllerSHA256": '+json.dumps(sha(oldcontroller)),'"controllerSHA256": '+json.dumps(sha(controller)),1),
 ('"baselinePrerequisite": null','"baselinePrerequisite": '+json.dumps(reference,sort_keys=True,indent=2).replace("\n","\n  "),1),
 ('"executionBinding": null','"executionBinding": '+json.dumps(binding,sort_keys=True,indent=2).replace("\n","\n  "),1),
 (json.dumps(input0,sort_keys=True,indent=2).replace("\n","\n    "),json.dumps(input1,sort_keys=True,indent=2).replace("\n","\n    "),1),
 ('"peers": '+json.dumps(ns0["peers"],sort_keys=True,indent=2).replace("\n","\n  "),'"peers": '+json.dumps(peerrows,sort_keys=True,indent=2).replace("\n","\n  "),1)]
native,native_chain=transform(oldspecp,oldspec,native_ops)
ns1=json.loads(native);ns_expected=json.loads(oldspec);ns_expected.update(controllerSHA256=sha(controller),baselinePrerequisite=reference,executionBinding=binding,peers=peerrows);ns_expected["inputs"][-1]=input1
assert ns1==ns_expected and ns1["sourceReview"]==ns0["sourceReview"] and all(v is None for v in ns1["sourceReview"].values())
assert ns1["source"]=="e1d56f2a1474cb486e1acd475670470fe6b7be5a" and ns1["sourceDiskBytes"]==160*1024**2 and ns1["sourceMemoryBytes"]==256*1024**2
# Preserve all six historical/product reviews and bind only the real baseline.
oldlauncherp=U5/"candidate/gcp_launcher.py";oldlauncher=read(oldlauncherp);assert sha(oldlauncher)=="3daa9ec2b55a21b3c3643dd77c0f2455bd6acfd06ce8fa4b7f7cee6e7ca44cc3"
rv0=reviews(oldlauncher);rv=json.loads(json.dumps(rv0));assert len(rv)==9
rv["controller"]={"path":str(S/"root-controller-source-review-r1.json"),"sha256":None}
rv["whole-new-outer-review"]={"path":str(T/"root-whole-outer-source-review-r1.json"),"sha256":None}
rv["actual-baseline-disposition"]={"path":str(baselinep),"sha256":sha(baselineb)}
for label in rv:
 if label not in ["controller","whole-new-outer-review","actual-baseline-disposition"]:assert rv[label]==rv0[label]
old_text=oldlauncher.decode();tree=ast.parse(old_text);assigns={}
for n in tree.body:
 if isinstance(n,ast.Assign):
  for target in n.targets:
   if isinstance(target,ast.Name):assigns[target.id]=n
launcher_ops=[]
for key,newval in [("CONTROLLER_SHA",sha(controller)),("NATIVE_SPEC_SHA",sha(native))]:
 n=assigns[key];before=ast.get_source_segment(old_text,n);assert isinstance(n.value,ast.Constant)
 launcher_ops.append((before,key+"="+json.dumps(newval),1))
for key,oldroot,newroot in [("SOURCE_ROOT",P5/"candidate",S),("TRANSPORT_ROOT",U5/"candidate",T)]:
 before=ast.get_source_segment(old_text,assigns[key]);old_literal=str(oldroot.relative_to(B));new_literal=str(newroot.relative_to(B))
 assert before.count(old_literal)==1
 launcher_ops.append((before,before.replace(old_literal,new_literal),1))
before=ast.get_source_segment(old_text,assigns["expected_reviews"])
launcher_ops.append((before,"expected_reviews="+repr(rv),1))
launcher,launcher_chain=transform(oldlauncherp,oldlauncher,launcher_ops)
assert reviews(launcher)==rv and len(functions(launcher))==18 and functions(launcher)==functions(oldlauncher)
# Allocation remains a source template with actual authorization false.
oldallocp=U5/"candidate/root-allocation.template.json";oldalloc=read(oldallocp);a0=json.loads(oldalloc)
allocation,allocation_chain=transform(oldallocp,oldalloc,[
 ('"controllerSHA256": '+json.dumps(sha(oldcontroller)),'"controllerSHA256": '+json.dumps(sha(controller)),1),
 ('"specSHA256": '+json.dumps(sha(oldspec)),'"specSHA256": '+json.dumps(sha(native)),1),
 ('"baselineDispositionSHA256": null','"baselineDispositionSHA256": '+json.dumps(sha(baselineb)),1),
 ('"baselineActualMethods": null','"baselineActualMethods": 10',1)])
a1=json.loads(allocation);ae=json.loads(oldalloc);ae.update(controllerSHA256=sha(controller),specSHA256=sha(native),baselineDispositionSHA256=sha(baselineb),baselineActualMethods=10)
assert a1==ae and a1["authorized"] is False and a1["rootAuthorizationReference"] is None and a1["rootSourceReviewSHA256"] is None and a1["candidateAuthorized"] is True
# Original launch descriptor, actual grant still UNBOUND.
oldlaunchp=U5/"candidate/launch-spec.template.json";oldlaunch=read(oldlaunchp);l0=json.loads(oldlaunch)
assert l0["reviewInputs"]==rv0
launch_ops=[
 ('"allocationGCPPath": '+json.dumps(str(U5/"candidate/root-allocation.json")),'"allocationGCPPath": '+json.dumps(str(T/"root-allocation.json")),1),
 ('"allocationSHA256": '+json.dumps(sha(oldalloc)),'"allocationSHA256": '+json.dumps(sha(allocation)),1),
 ('"controllerSHA256": '+json.dumps(sha(oldcontroller)),'"controllerSHA256": '+json.dumps(sha(controller)),1),
 ('"nativeSpecSHA256": '+json.dumps(sha(oldspec)),'"nativeSpecSHA256": '+json.dumps(sha(native)),1),
 ('"launcherSHA256": '+json.dumps(sha(oldlauncher)),'"launcherSHA256": '+json.dumps(sha(launcher)),1),
 ('"baselinePrerequisite": null','"baselinePrerequisite": '+json.dumps(reference,sort_keys=True,indent=2).replace("\n","\n  "),1),
 ('"executionBinding": null','"executionBinding": '+json.dumps(binding,sort_keys=True,indent=2).replace("\n","\n  "),1),
 ('"peers": '+json.dumps(l0["peers"],sort_keys=True,indent=2).replace("\n","\n  "),'"peers": '+json.dumps(peerrows,sort_keys=True,indent=2).replace("\n","\n  "),1),
 ('"reviewInputs": '+json.dumps(rv0,sort_keys=True,indent=2).replace("\n","\n  "),'"reviewInputs": '+json.dumps(rv,sort_keys=True,indent=2).replace("\n","\n  "),1)]
launch,launch_chain=transform(oldlaunchp,oldlaunch,launch_ops)
l1=json.loads(launch);le=json.loads(oldlaunch);le.update(allocationGCPPath=str(T/"root-allocation.json"),allocationSHA256=sha(allocation),controllerSHA256=sha(controller),nativeSpecSHA256=sha(native),launcherSHA256=sha(launcher),baselinePrerequisite=reference,executionBinding=binding,peers=peerrows,reviewInputs=rv)
assert l1==le and l1["nativeAllocation"] is False and l1["rootAuthorizationReference"] is None and l1["candidateAuthorized"] is True and l1["automaticRetry"] is False
assert not os.path.lexists(l1["gcpExecutionDirectory"])
# Copy every original retained control exactly unless one of the six explicit
# derived control bodies above; the new eleventh input is actual Root disposition.
changed={
 str(P5/"candidate/run_original_anytypecore_baseline.py"):(controller,controller_chain),
 str(P5/"candidate/native-spec.json"):(native,native_chain),
 str(U5/"candidate/native-spec.json"):(native,native_chain),
 str(U5/"candidate/gcp_launcher.py"):(launcher,launcher_chain),
 str(U5/"candidate/root-allocation.template.json"):(allocation,allocation_chain),
 str(U5/"candidate/launch-spec.template.json"):(launch,launch_chain)}
for row in freeze["allFrozenControls"]:
 parent=Path(row["path"]);pb=read(parent)
 assert parent.is_relative_to(P5) or parent.is_relative_to(U5)
 child=N/parent.relative_to(P5) if parent.is_relative_to(P5) else O/parent.relative_to(U5)
 if str(parent) in changed:
  cb,chain=changed[str(parent)]
  chain=json.loads(json.dumps(chain));chain["parent"]=info(parent,pb)
 else:
  cb,chain=transform(parent,pb,[])
 chain.update(childPath=str(child),childGitBlobSHA=blob(cb))
 outputs[child]=cb;chains.append(chain)
 if cb!=pb:
  changes[str(parent)]=str(child)
  outputs[Path(str(child)+".diff")]="".join(difflib.unified_diff(pb.decode().splitlines(True),cb.decode().splitlines(True),fromfile=str(parent),tofile=str(child))).encode()
bb,bc=transform(baselinep,baselineb,[])
bc.update(childPath=str(S/"inputs/accepted-baseline-disposition.json"),childGitBlobSHA=blob(bb))
outputs[S/"inputs/accepted-baseline-disposition.json"]=bb;chains.append(bc)
assert len(chains)==22 and len(changes)==6
native_funcs={k:{"beforeSHA256":sha(f0[k]),"afterSHA256":sha(f1[k]),"unchanged":f0[k]==f1[k]} for k in f0}
assert sum(x["unchanged"] for x in native_funcs.values())==43
outer_funcs={}
for name,count in [("remote_supervisor.py",12),("control_bootstrap.py",5),("cancel_native.py",0),("read_native_closure.py",5),("gcp_launcher.py",18)]:
 old=read(U5/"candidate"/name);new=outputs[T/name];oldfs=functions(old);newfs=functions(new)
 assert len(oldfs)==len(newfs)==count and oldfs==newfs,(name,len(oldfs),count)
 outer_funcs[name]={"count":count,"allWholeFunctionBodiesUnchanged":True,"functions":{k:sha(v) for k,v in oldfs.items()},"wholeFileUnchanged":old==new}
assert outputs[T/"remote_supervisor.py"]==read(U5/"candidate/remote_supervisor.py")
assert sha(outputs[T/"remote_supervisor.py"])=="d811d3ad195c25096c36a030a6e1209dfb852279376e80b876954d6ba9dcd328"
input_rows=[x for x in ns1["inputs"]];assert len(input_rows)==11
for item in input_rows:
 body=outputs[S/"inputs"/item["path"]];assert len(body)==item["bytes"] and sha(body)==item["sha256"]
pkg=json.loads(outputs[S/"inputs/original-package-inputs.json"])
fixture=pkg["newIdenticalFixture"]["content"].encode();assert len(fixture)==27334 and sha(fixture)=="a95fa6ba97b995b37886c1f3f21af439f0e587ea5c220937fa5b4471a65c5946"
assert len(ns1["expectedCases"])==10 and len(set(ns1["expectedCases"]))==10
assert ns1["timeoutsSeconds"]==ns0["timeoutsSeconds"] and ns1["dependencies"]==ns0["dependencies"] and ns1["originalPackage"]==ns0["originalPackage"]
# Pure original payload membership, without dispatching or invoking runtime.
payload_inputs={"run_original_anytypecore_baseline.py":controller,"native-spec.json":native,"remote_supervisor.py":outputs[T/"remote_supervisor.py"]}
payload_inputs.update({"inputs/"+row["path"]:outputs[S/"inputs"/row["path"]] for row in ns1["inputs"]})
assert len(payload_inputs)==14 and sum(len(x) for x in payload_inputs.values())+len(allocation)<1024**2
for p,row in protected.items():assert info(p)==row,("protected_changed",p)
control_rows=[info(Path(c["childPath"]),outputs[Path(c["childPath"])]) for c in chains]
profile={"cohort":"candidate","source":ns1["source"],"baselineSource":baseline["source"],"attempt":ns1["attempt"],"work":ns1["work"],"control":ns1["control"],"gcpExecutionDirectory":l1["gcpExecutionDirectory"],"unchangedUnusedOriginalN5RuntimeNamespaces":True,"controller":info(S/"run_original_anytypecore_baseline.py",controller),"nativeSpec":info(S/"native-spec.json",native),"launcher":info(T/"gcp_launcher.py",launcher),"allocationTemplate":info(T/"root-allocation.template.json",allocation),"launchTemplate":info(T/"launch-spec.template.json",launch),"baselinePrerequisite":reference,"sourceExecutionBinding":binding,"actualNativeAuthorized":False,"currentRootControllerReview":None,"currentRootOuterReview":None}
proof={"schema":"pinkha.original-atomic-candidate-r6-protoc-consumption-source-freeze/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"SOURCE_IMPLEMENTED_BASELINE_BOUND_CURRENT_REVIEWS_AND_NATIVE_UNBOUND","agent":grant["agent"],"run":grant["run"],"conversation":grant["conversation"],"task":grant["task"],"parentCommit":"33e803276c1904a674e01948eb836267f2ff1ef8","sourceAuthority":info(grantp),"parentFreeze":info(fp),"acceptedFailedBaseline":info(baselinep),"currentHeldEnvelope":info(heldp),"originalEngineOwnership":grant["originalEngineAuthor"],"mappedOriginalSampler":{"parent":info(corep),"child":info(N/"allocated_owned_bytes.protoc-extraction-r1.py",mapped),"fullInverse":mp,"actual39Controls":grant["actual39GCPControlOutcomes"],"RootOriginalSamplerAcceptance":grant["acceptedOriginalEngineRootReview"],"newControlsRun":0},"nativeFunctions":native_funcs,"all43OtherNativeFunctionsByteExact":True,"unchangedOriginalBaselinePrerequisiteSHA256":sha(f1["accepted_baseline_prerequisite"]),"outerFunctions":outer_funcs,"wholeSourceInverses":chains,"fullInverseCount":22,"allFrozenControls":control_rows,"frozenControlCount":22,"frozenControlBytes":sum(x["bytes"] for x in control_rows),"protectedOriginals":list(protected.values()),"protectedOriginalCount":len(protected),"allProtectedBeforeAfterExact":True,"originalNineAuthorHelpers":{k:sha(v) for k,v in original_helper_functions.items()},"originalAuthor":info(ORIGINAL),"freshOwnership":intake,"profile":profile,"currentPeerFields":peerrows,"threePeerRowsBindSameCompleteRootRoleAuthority":True,"allSixHistoricalAndProductReviewDescriptorsUnchanged":True,"newActualBaselineReviewIsExactRootIssuedBody":True,"nativeSourceReviewNullFieldsUntouched":True,"currentTwoReviewLeavesUnbound":True,"sourceOnlyAllocationFalse":True,"candidateInertMarkerTrueIsNotAuthorization":True,"originalPackage":freeze["originalPackage"],"wrapperAllowance":freeze["wrapperAllowance"],"wrapper48MiBAllThreeSitesAndAll12FunctionsUnchanged":True,"baselineNativeAndWrapperFailuresPreserved":True,"runtimeInvocationCount":0,"MacActions":0,"newNativeAllocation":False,"newProbeRuns":0,"authorOnlyDiagnostic":{"proof":info(diagnosticp),"priorAuthor":info(prior_authorp),"meaning":"Absolute-path assumption in author stopped before any successor runtime output; original BASE-relative source paths were read and only the intended exact literal mapping was corrected."},"secondAuthorOnlyDiagnostic":{"proof":info(diagnostic2p),"priorAuthor":info(prior_author2p),"meaning":"Original cancel_native.py is an unchanged 2802-byte module with zero functions, as accepted R5 freeze already records; only author bookkeeping count corrected from5 to0 before any successor runtime output."},"ownCurrentMiB":[160,256],"resourceRelease":False}
outputs[N/"allocated_owned_bytes.protoc-extraction-r1.py"]=mapped
outputs[N/"current-root-held-peer-envelope.json"]=heldb
outputs[N/"fresh-source-ownership-r1.json"]=encoded(intake)
outputs[N/"whole-source-inverse-and-control-freeze-r1.json"]=encoded(proof)
plan={"schema":"pinkha.original-atomic-candidate-r6-protoc-consumption-source-plan/1","atUTC":proof["atUTC"],"status":proof["status"],"sourceOnly":True,"NativeOrMacAuthority":False,"profile":profile,"sourceAuthority":info(grantp),"acceptedFailedBaseline":info(baselinep),"currentPeerFields":peerrows,"currentAtomicMiB":[160,256],"freeze":info(N/"whole-source-inverse-and-control-freeze-r1.json",outputs[N/"whole-source-inverse-and-control-freeze-r1.json"]),"originalSourceAnd10FixtureUnchanged":True,"existing39OutcomesReusedWithoutRerun":True,"wrapperAllowanceBytes":48*1024**2,"originalUnusedMacNamespacesRetainedFor43UnchangedFunctions":True,"unboundGates":["Current Root complete source review leaves","Exact one-use current Native allocation","Original fresh live capacity/ownership and unused namespace admission"],"requiredNext":"Normal full publication/readback, then Root focused source acceptance and separate exact candidate Native allocation. No automatic dispatch."}
outputs[N/"PLAN.json"]=encoded(plan);outputs[O/"PLAN.json"]=encoded(plan)
outputs[N/"SOURCE_R6.md"]=("""# Original Atomic candidate: accepted resolver sampler consumption\n\nThis fresh GCP source successor consumes Engine's original accepted protoc extraction sampler with only the native40-to-native10 label and Atomic owner filename mappings. All 43 other native functions, the original baseline prerequisite, all 18 launcher helpers and the full supervisor/bootstrap/closure helpers are byte-exact. The original unused N5 Mac attempt/work/control names remain unchanged so that no native validation function is rewritten.\n\nThe exact Root-issued qualified FAILED baseline disposition is now the eleventh original input. Baseline3PASS/7FAIL/exit65 and wrapper31.625MiB/24MiBFAIL are preserved. Current role fields bind Rootf149 (Root256/256, Engine2624/2304, Research2624/2304); this worker remains source160/256. These rows share one complete authoritative Root role record and do not impersonate independent peer observations.\n\nAll22 original-to-new whole-byte chains and the protected originals are frozen. The original69files, ten fixtures, three pins/1028 dependencies and80 App pins remain unchanged. The already accepted48MiB supervisor limit and enforcement are unchanged. Existing39 original Engine outcomes are reused only under the proven exact mapping; zero new probe or runtime invocations occurred.\n\nActual authorization remains false. The two current Root review leaves remain unbound, as does a separate one-use Native grant. No Mac, compiler, archive, cache or lease action was performed.\n""").encode()
for p in [N,O]:assert not os.path.lexists(p)
for p in outputs:assert p.is_relative_to(N) or p.is_relative_to(O);assert not os.path.lexists(p)
for p,b in outputs.items():
 p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 p.chmod(0o644);assert read(p)==b
for p,row in protected.items():assert info(p)==row,("final_protected_changed",p)
publish={**outputs,authorp:authorb,prior_authorp:read(prior_authorp),diagnosticp:diagnosticb,prior_author2p:read(prior_author2p),diagnostic2p:diagnostic2b,grantp:grantb,baselinep:baselineb,D/"complete-gate-docs-public-readback-r1.json":read(D/"complete-gate-docs-public-readback-r1.json")}
rows=[info(p,b) for p,b in publish.items()]
index={"schema":"pinkha.atomic-candidate-r6-original-source-publication-input/1","parentCommit":"33e803276c1904a674e01948eb836267f2ff1ef8","rows":rows,"fileCount":len(rows),"totalBytes":sum(x["bytes"] for x in rows),"NativeOrMacAuthority":False,"allN5O5OriginalsPreserved":True}
indexp=N/"publication-input-r1.json"
with indexp.open("xb") as f:f.write(encoded(index));f.flush();os.fsync(f.fileno())
print(json.dumps({"proof":info(N/"whole-source-inverse-and-control-freeze-r1.json"),"publication":info(indexp),"filesIncludingIndex":len(rows)+1,"bytesIncludingIndex":index["totalBytes"]+len(read(indexp)),"controller":profile["controller"],"nativeSpec":profile["nativeSpec"],"launcher":profile["launcher"],"all43OtherFunctionsExact":True,"all22Chains":True,"protectedFiles":len(protected),"actualBaselineBound":True,"currentReviewLeavesUnbound":True,"NativeOrMacActions":0},ensure_ascii=False))
