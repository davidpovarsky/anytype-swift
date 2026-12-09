import ast, datetime, hashlib, json, pathlib, resource
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
D=B/"native-capacity-evidence-r3"
W=D/"native112-current-forecast-r4-template"
OWN="agent-0db136745c644c7385a477fb533ca4a9"
ROOT="agent-47d24eb4e77347f6a89ad79ed46edd17"
NOW=datetime.datetime.now(datetime.timezone.utc).isoformat()
def binding(p):
 b=p.read_bytes()
 return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def checked(p,sha,size):
 b=p.read_bytes();assert len(b)==size and hashlib.sha256(b).hexdigest()==sha,(str(p),len(b));return b
def assign(s,name):
 a=[n for n in ast.parse(s).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
 assert len(a)==1,(name,len(a));return a[0]
def functions(s):
 lines=s.splitlines(keepends=True);nodes=[n for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
 assert len({n.name for n in nodes})==len(nodes)
 return {n.name:"".join(lines[n.lineno-1:n.end_lineno]) for n in nodes}
assert not W.exists()
op=D/"proposal/run-research-study-core112-mac1-cold-memory-alias-r3.py"
original=checked(op,"1596ceef6a721635fd11d537629f260565bb912fe2e4cd6738c2ae76296e8a1c",142769).decode()
ap=D/"CURRENT_MAC1_PHASE_AUTHORITY_R4.json"
authority=json.loads(checked(ap,"e7325ef0e8534063f2fe4c838356c234e8adb54cef75fe31e0ba2a5752fda698",8177))
foreign=authority["currentForeignForecasts"];assert len(foreign)==9 and len({r["agent_id"] for r in foreign})==9
rv=B/"root-exact-vreader63774-forecast-disposition-r1/ROOT_EXACT_PHASE_DISPOSITION_R1.json"
root_vreader=checked(rv,"7e0e594e6c9ea8bc117731dd8b7ea042fe838ae6420f77e3d38f3a744651a562",2373)
root_alias=D/"proposal/ROOT_SOURCE_REVIEW_R3.json"
checked(root_alias,"fc54ee182ef017382e9b824a87575f97dc2a97cd9177485134399dbf9f05b5d2",4732)
worker_vreader=D/"EXACT_VREADER_63774_BFT_PACK_PHASE_DISPOSITION_R1.json"
checked(worker_vreader,"4de449b811e95422dae7a55611d4ec984f149fceca4ffbeddca071a93fc549ac",10741)
node=assign(original,"announced");assert isinstance(node.value,ast.List) and len(node.value.elts)==4
old_literal=ast.get_source_segment(original,node.value);assert old_literal.endswith("\n]") and original.count(old_literal)==1
extra=[]
for f in foreign:
 assert type(f["disk"]) is int and type(f["memory"]) is int and f["disk"]>=0 and f["memory"]>=0
 row={"owner":f["owner"]+"; processes4 is a Root diagnostic planning count only, not owner-issued or an admission gate","disk":f["disk"],"memory":f["memory"],"processes":4}
 extra.append(repr(row)[:-1]+', "matches":peer_matches('+repr(f["agent_id"])+')}')
new_literal=old_literal[:-2]+",\n "+",\n ".join(extra)+"\n]"
candidate=original.replace(old_literal,new_literal)
assert candidate.count(new_literal)==1 and candidate.replace(new_literal,old_literal)==original
offset=original.index(old_literal)
assert original[:offset]+new_literal+original[offset+len(old_literal):]==candidate
assert candidate[:offset]+old_literal+candidate[offset+len(new_literal):]==original
old_tree=ast.parse(original);new_tree=ast.parse(candidate)
assert len(old_tree.body)==len(new_tree.body)
old_funcs=functions(original);new_funcs=functions(candidate)
expected_functions=["save_progress","exception_hook","run","output","direct_pids","observed_native_state","native_state","manifest","configs","save_storage_lease","observe_owned_closure","record_owned_closure","close_storage_lease","launch_owned","interrupt_owned","amount","known_exclusive_device_only","lease_growth","lease_memory","peer_matches","terminate_own","cold_checked_file","cold_private_directory","cold_source_snapshot","cold_materialize_original_package","cold_initialize_resource_reader","cold_allocated_snapshot","cold_budget","cold_wait_owned","cold_owned_query","cold_git","cold_dependency_snapshot","cold_bundle_copy_budget","dep_manifest"]
assert list(old_funcs)==list(new_funcs)==expected_functions and len(new_funcs)==34 and old_funcs==new_funcs
changed_ast=[]
for i,(a,b) in enumerate(zip(old_tree.body,new_tree.body)):
 if ast.dump(a,include_attributes=False)!=ast.dump(b,include_attributes=False):changed_ast.append(i)
assert len(changed_ast)==1 and ast.dump(old_tree.body[changed_ast[0]],include_attributes=False)==ast.dump(node,include_attributes=False)
new_node=assign(candidate,"announced")
assert len(new_node.value.elts)==13
for a,b in zip(node.value.elts,new_node.value.elts[:4]):
 assert ast.dump(a,include_attributes=False)==ast.dump(b,include_attributes=False)
 assert ast.get_source_segment(original,a)==ast.get_source_segment(candidate,b)
for f,n in zip(foreign,new_node.value.elts[4:]):
 values={ast.literal_eval(k):v for k,v in zip(n.keys,n.values)}
 assert ast.literal_eval(values["disk"])==f["disk"] and ast.literal_eval(values["memory"])==f["memory"]
 assert ast.literal_eval(values["processes"])==4
 call=values["matches"];assert isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and call.func.id=="peer_matches"
 assert len(call.args)==1 and ast.literal_eval(call.args[0])==f["agent_id"]
for name in ["COLD_GRANT_SHA256","SOURCE_STAGE_BINDINGS","COLD_PHASE_SECONDS","COLD_RESOLVE_SECONDS","COLD_TEST_SECONDS","COLD_DISK","COLD_BUILD_DISK_STOP","COLD_MEMORY","memoryKeys","diskKeys","requiredBytes","requiredMemory","diagnosticProcessForecast"]:
 assert ast.get_source_segment(original,assign(original,name))==ast.get_source_segment(candidate,assign(candidate,name)),name
assert ast.literal_eval(assign(candidate,"COLD_GRANT_SHA256").value)=="UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_NATIVE_GRANT"
source_bindings=ast.literal_eval(assign(candidate,"SOURCE_STAGE_BINDINGS").value)
assert source_bindings["freeze"]["bytes"]==source_bindings["freeze"]["sha256"]==source_bindings["receipt"]["bytes"]==source_bindings["receipt"]["sha256"]==source_bindings["closure"]["bytes"]==source_bindings["closure"]["sha256"]=="UNBOUND"
assert source_bindings["children"]==source_bindings["observations"]==source_bindings["closureChildrenField"]=="UNBOUND"
native_own=ast.literal_eval(next(v for k,v in zip(node.value.elts[0].keys,node.value.elts[0].values) if ast.literal_eval(k)=="disk"))
native_own_memory=ast.literal_eval(next(v for k,v in zip(node.value.elts[0].keys,node.value.elts[0].values) if ast.literal_eval(k)=="memory"))
assert native_own==native_own_memory==256*1024**2
assert authority["nativeRootOngoingSourceMiB"]==[256,256] and authority["proposedNativeMiB"]==[2560,2048] and authority["NativeAllocated"] is False
protected=[binding(p) for p in [op,ap,rv,root_alias,worker_vreader]]
W.mkdir()
cp=W/"run-research-study-core112-mac1-cold-current-forecasts-r4.py";cp.write_text(candidate)
for src,name in [(ap,"CURRENT_MAC1_PHASE_AUTHORITY_R4.json"),(rv,"ROOT_EXACT_VREADER_PHASE_DISPOSITION_R1.json"),(worker_vreader,"EXACT_VREADER_63774_BFT_PACK_PHASE_DISPOSITION_R1.json")]:
 (W/name).write_bytes(src.read_bytes())
proof={
 "schema":"pinkha-original-native112-current-forecasts-whole-inverse/4","atUTC":NOW,"preparer":OWN,"operator":ROOT,
 "original":binding(op),"candidate":binding(cp),
 "singleReplacement":{"offset":offset,"old":old_literal,"new":new_literal,"occurrences":1,"wholeForwardEqual":True,"wholeInverseEqual":True},
 "all34OriginalFunctionsByteExact":True,"originalFunctionNames":expected_functions,"originalFourPinkhaRowsByteExact":True,
 "allOtherASTNodesAndTextExact":True,"onlyChangedASTNode":"announced value: append nine foreign rows to four original Pinkha rows",
 "sourceStageBindingsAndNativeGrantRemainUnbound":True,"sourceStageBindingRequirement":"Historical placeholder paths are preserved byte exact. Root must bind the complete ACTUAL fresh R3 source receipt/freeze/independent closure, with exact paths/bytes/hashes and numeric scope. This proposal is not a source success, grant, binding or old-receipt fallback.",
 "currentPhaseAuthority":binding(ap),"rootVReaderScopedQualification":binding(rv),"rootAliasIndependentReview":binding(root_alias),
 "originalMatchingAndFormulaBehavior":"peer_matches remains restricted to this Pinkha conversation. Foreign announced rows are fully additional to canonical leases except any exact original matches. No lease filter or max-difference formula changed; possible conservative double reservation is retained.",
 "addedDiagnosticProcesses":{"perForeignRow":4,"rows":9,"additional":36,"ownerIssued":False,"admissionGate":False,"explanation":"Explicit Root diagnostic planning counts only. Actual OS/process limits and no-process-admission policy remain byte exact."},
 "originalLimits":{"source":"8f9a623294a98d8f1779e1c0ba721e0eebd84651","inputs":313,"packageInputs":306,"appGrammarInputs":7,"contracts":26,"nativeTests":112,"NativeDiskMiB":2560,"NativeMemoryMiB":2048,"activeLogicalANDAllocatedDiskMiB":2048,"OSDiskMiB":4096,"OSMemoryMiB":1536,"phaseSeconds":1200,"resolveSeconds":180,"testSeconds":600,"separateOriginalOuterSeconds":[1500,1530]},
 "RootContinuingSourceMiB":[256,256],"teamContinuingSourceMiB":[544,1024],"NativeIsAdditionalNotAllocated":True,
 "allProtectedOriginalsUnchanged":True,"protectedOriginals":protected,
 "actual":"GCP source author, AST and whole-file conservation checks only. No controller, Swift, Apple build, source stage or Native execution.",
 "MacCommands":0,"NativeInvocations":0,"SwiftCommands":0,"maxRSSKiB":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
 "verdict":"UNBOUND_ORIGINAL_NATIVE112_FORECAST_SUCCESSOR_PENDING_ROOT_INDEPENDENT_REVIEW_FRESH_SOURCE_AND_NATIVE_GRANT"}
assert proof["maxRSSKiB"]<=128*1024
pp=W/"WHOLE_ORIGINAL_NATIVE112_FORECAST_INVERSE_R4.json";pp.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+"\n")
entry={"schema":"pinkha-original-native112-current-forecasts-review-entry/4","atUTC":NOW,"preparer":OWN,"operator":ROOT,
 "controller":binding(cp),"wholeInverse":binding(pp),"currentPhaseAuthority":binding(ap),"rootVReaderQualification":binding(rv),"rootAliasIndependentReview":binding(root_alias),
 "unchangedFunctions":34,"sourceStageBindings":"UNBOUND","NativeGrant":"UNBOUND","RootContinuingSourceMiB":[256,256],"NativeAdditionalMiB":[2560,2048],
 "rootBindingRequired":"Actual fresh source stage and terminal must succeed first. Resolve current foreign commitments, bind original paths/hashes/grant once, and keep every original live admission and runtime guard. No execution is authorized by this source entry.",
 "MacCommands":0,"NativeInvocations":0,"qualification":proof["verdict"]}
ep=W/"NATIVE112_CURRENT_FORECAST_ENTRY_R4.json";ep.write_text(json.dumps(entry,ensure_ascii=False,indent=2)+"\n")
(W/"README.md").write_text("""# Original Native112 current-forecast source proposal

This is an UNBOUND source successor to the independently cleared Native RAM-alias controller1596. One whole-file replacement appends nine foreign forecast rows to the four original Pinkha rows. All 34 original functions, every other AST node and every other byte are unchanged.

Root's ongoing source256/256 MiB remains explicitly separate from the proposed original Native2560/2048 MiB. The original active logical AND allocated 2 GiB limit, 4 GiB disk OS floor, 1.5 GiB memory OS margin, 1200/180/600 deadlines, full 313 source inputs, 26 contracts and 112 tests are preserved. All original lease classification, process ownership, unknown-reservation handling and max-difference accounting remain intact. No new Native allocation exists.

The current authority includes the new Cloud full Apple/Core5.25 GiB phase with a separately labeled Root-only4 GiB RAM planning cushion; this is not the already-closed locale phase and not an owner-issued RAM budget. LorvexRoot's new128/512 MiB Mac1 transport is retained. Only exact closed VReader BFT/pack future forecasts retire after complete original evidence and Root review; current128/256 MiB metadata stays. New Mac2 phases are separate.

Foreign process counts4 are explicit conservative Root diagnostic planning values, not measured or owner-issued counts and not admission gates. The original matching loop remains unchanged, including conservative possible double reservation against another conversation's canonical lease.

The native grant and source-stage bindings remain UNBOUND. Original historical placeholder paths are intentionally unchanged to keep this source change confined to the announced literal. Root must later bind the actual fresh source receipt, freeze and independent closure paths/bytes/hashes, and a separate one-use Native grant. This source proposal cannot use an old failed source receipt or authorize execution. Root alone operates the actual controls.

Only GCP source-author, AST and whole-file inverse checks ran. No controller, Mac read, Swift command, build or Native test ran for this proposal.
""")
assert [binding(pathlib.Path(v["path"])) for v in protected]==protected
print(json.dumps({"entry":binding(ep),"controller":binding(cp),"wholeInverse":binding(pp),"unchangedFunctions":34,"onlyReplacement":"announced peer literal","allOriginalFourRowsExact":True,"allOtherASTExact":True,"maxRSSKiB":proof["maxRSSKiB"],"MacCommands":0,"NativeInvocations":0}))
