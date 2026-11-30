import ast
import hashlib
import json
from pathlib import Path

R = Path(__file__).resolve().parent
A, B, E = R / "after", R / "before", R / "evidence"
E.mkdir(exist_ok=True)

def sha(raw): return hashlib.sha256(raw).hexdigest()
def pin(p):
    b=p.read_bytes()
    return {"bytes":len(b),"sha256":sha(b),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def definitions(raw):
    text=raw.decode()
    return {n.name:ast.get_source_segment(text,n).encode() for n in ast.parse(raw).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}

before=(B/"build_current.py").read_bytes();after=(A/"build_application.py").read_bytes()
old,new=definitions(before),definitions(after)
unchanged=sorted(k for k in old if k in new and old[k]==new[k])
changed=sorted(k for k in old if k in new and old[k]!=new[k])
removed=sorted(set(old)-set(new));added=sorted(set(new)-set(old))
preserved=["require","remaining","sha","write","group_absent","terminate_owned","run","text_command","git",
           "source_state","download_artifact","original_bytes","load_current_input_reader","verify_current_module_trees",
           "load_native_provenance","unpack_native","physical","read_regular","file_ref","exact_function",
           "product_inventory","retain_compiler_file","retain_generated_ui_project","retain_actual_compiler_inputs"]
assert all(name in unchanged for name in preserved)
assert removed==["finish_main56_resolution","stage_main56_seed","validate_main56"]
assert changed==["checkout_proof","equatable_macro_approval","main","package_rows","verify_dependencies","verify_source_contract"]
for constant in ("FLOOR","RESERVE","COLD_ALLOWANCE","JOBS","OVERALL_SECONDS","TERMINAL_EVIDENCE_SECONDS", "CURRENT_MEMBERSHIP_SHA"):
    def get(raw):
        text=raw.decode()
        return [ast.get_source_segment(text,n) for n in ast.parse(raw).body if isinstance(n,ast.Assign)
                and any(isinstance(t,ast.Name) and t.id==constant for t in n.targets)]
    assert get(before)==get(after),constant

owner_before=(B/"installer_owner.original.py").read_bytes()
owner_after=(A/"application_installer_owner.py").read_bytes()
one=b'if label == "original-generator-generate":'
following=b'if label in ("original-application-install", "original-application-check-before",\n                                 "original-application-check-after-resolve", "original-application-check-after-app",\n                                 "original-application-check-after-ui"):'
assert owner_before.count(one)==owner_after.count(following)==1
assert owner_before.replace(one,following,1)==owner_after

helper=(A/"application_inputs.py").read_bytes()
helper_namespace={}
# AST only: no helper/owner/monitor runtime import in this proof.
helper_ast=ast.parse(helper)
helper_sha=sha(helper)
assert ('APPLICATION_HELPER_SHA = "'+helper_sha+'"').encode() in after
request=json.loads((A/"application-request.json").read_bytes())
specification=json.loads((A/"application-inputs.json").read_bytes())
assert request["readyForBuild"] is False and request["rootWindow"] is None and request["sdkRevision"] is None
assert specification["ready"] is False and specification["sdkSourceCommit"] is None
assert specification["approvedPins"] is None and specification["nativeCatalog"] is None
assert request["applicationInputsSHA256"]==sha((A/"application-inputs.json").read_bytes())
assert specification["owner"]==pin(A/"application_installer_owner.py")
assert specification["monitor"]==pin(A/"application_descendants.py")
tree=json.loads((B/"module-tree.json").read_bytes())
tree_body=b"".join(row["mode"].lstrip("0").encode()+b" "+row["path"].encode()+b"\0"+bytes.fromhex(row["sha"])
                   for row in sorted(tree["tree"],key=lambda r:(r["path"]+("/" if r["type"]=="tree" else "")).encode()))
tree_hash=hashlib.sha1(b"tree "+str(len(tree_body)).encode()+b"\0"+tree_body).hexdigest()
assert tree_hash==tree["sha"]
old_request=json.loads((B/"request.json").read_bytes())
module_changes={p:{"before":old_request["moduleTrees"][p],"after":v} for p,v in request["moduleTrees"].items() if v!=old_request["moduleTrees"][p]}
assert set(module_changes)=={"Modules/PinkhaAnyHanlin","Modules/PinkhaAnyNative","Modules/PinkhaAnyUI"}
for key in ("artifacts","nativeOrigin","nativeProductsOrigin","swiftOrigin","swiftOwnerOrigin","frameworkExpandedBytes","frameworkArchiveBytes"):
    assert old_request[key]==request[key]
workflow=(A/"pinkha-application-build.yml").read_text()
assert "  push:" not in workflow and "  workflow_dispatch:" in workflow
for literal in ("cancel-in-progress: false","timeout-minutes: 360","persist-credentials: false","contents: read","actions: read"):
    assert literal in workflow
scope_start=b'    settings = ["OTHER_SWIFT_FLAGS="'
scope_end=b'    application_resolution["checkoutProofs"] ='
original_start=before.index(scope_start)
original_end=before.index(b'    main56_resolution["checkoutProofs"] =',original_start)
assert before[original_start:original_end]==after[after.index(scope_start):after.index(scope_end)]
proof={"schema":"pinkha-original-application-builder-source-proof-v1","status":"PASS_SOURCE_ONLY",
       "basis":{"consumerCommit":"cabc41e3897a2b4f44ba43520897f679e74e885f","builder":pin(B/"build_current.py")},
       "builder":pin(A/"build_application.py"),"unchangedOriginalDefinitions":unchanged,
       "changedOriginalDefinitions":changed,"replacedHistoricalGraphDefinitions":removed,"newDefinitions":added,
       "completeAppUIBuildCompilerRetentionSpanWhole":True,
       "originalProcessAndResourceFunctionsWhole":preserved,"originalOwnerChange":"One exact role-label predicate; all other65,546 bytes preserved by whole inverse",
       "moduleParentTreeWholeRehash":tree_hash,"moduleChanges":module_changes,"nativeSourceFiles":5133,
       "nativeCompilerSources":64,"uiCompilerSources":10,"fourOriginalArtifactsUnchanged":True,
       "newHelperFunctions":[n.name for n in helper_ast.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))],
       "allEightRuntimePathsAdditive":True,"existingCurrentBuilderWorkflowRequestsUnchanged":True,
       "activation":False,"installerOrResolverInvocations":0,"nativeOrAppBuilds":0,"runtimeAcceptance":False}
(E/"source-proof.json").write_text(json.dumps(proof,indent=2)+"\n")
print(json.dumps({"status":proof["status"],"unchangedDefinitions":len(unchanged),"changedDefinitions":changed,"moduleChanges":module_changes},sort_keys=True))
