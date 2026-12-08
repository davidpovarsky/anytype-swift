"""Transport the unchanged qualified Debug native evidence into Release."""
import hashlib,json,shutil
from pathlib import Path
from release_contract import require,digest
SCHEMA="otzaria.original-archived-native-application-input/1"
def retained_archived_roles(args, receipt):
    root=Path(args.root).resolve(strict=True)
    state=json.loads((root/"Tools/OriginalEditor/ApplicationSDK50b/source-transition.json").read_bytes())
    before=json.loads(Path(args.abi_source_before).read_bytes())
    component_path=Path(args.archived_component)
    verification_path=Path(args.archived_verification)
    for path in (component_path,verification_path):
        require(path.is_file() and not path.is_symlink() and path.resolve()==path,
                "Missing or aliased actual Debug archived-native packet input")
    component=json.loads(component_path.read_bytes())
    observation=json.loads(verification_path.read_bytes())
    require(digest(component_path)==state["original_native_component"]["sha256"]
            and component["status"]=="PASS_ORIGINAL_ARCHIVED_NATIVE_COMPONENT_ONLY"
            and component["native_source"]=="04e0ab2c916542597a40f3a84669cee7fc44d529"
            and component["native_run_id"]=="46259857756",
            "Historical native component receipt was changed or relabelled")
    require(observation["schema"]=="otzaria.archived-native-application-verification/1"
            and observation["status"]=="CURRENT_ORIGINAL_ARCHIVED_NATIVE_VERIFIER_PASS"
            and observation["returncode"]==0
            and observation["producer_source_sha"]==before["head_sha"]==receipt["source_sha"]
            and observation["source_observation_sha256"]==digest(args.abi_source_before)
            and observation["abi_sha256"]==args.abi_sha256==digest(args.abi_receipt)
            and observation["component_sha256"]==digest(component_path)
            and observation["observed_heart"]==receipt["heart"]
            and observation["source_unchanged"] is True
            and observation["new_native_tests"]==0
            and observation["new_sdk_or_ui_credit"] is False,
            "Actual Debug archived-native verification differs")
    abi=json.loads(Path(args.abi_receipt).read_bytes())
    require(abi["schema"]==SCHEMA
            and abi["consumer_source_sha"]==before["head_sha"]
            and abi["consumer_execution_sha256"]==before["execution_identity"]["local_execution_sha256"]
            and abi["native_component"]==component,
            "Original Debug owner/native component binding differs")
    roles={}
    for role,path in (("abi_archived_component",component_path),("abi_archived_verification",verification_path)):
        target=Path(args.evidence)/(role+".json")
        require(not target.exists() and target.is_relative_to(root/"build"),
                "Archived-native Release transport must be fresh and owned")
        expected=digest(path);shutil.copyfile(path,target)
        require(digest(path)==digest(target)==expected,"Archived-native transport bytes changed")
        roles[role]=target
    return roles


def debug_control_binding(path,expected_sha256,before):
    """Carry the admitted Debug control and its real Debug owner into Release."""
    path=Path(path)
    require(path.is_file() and not path.is_symlink() and digest(path)==expected_sha256,
            "Actual admitted Debug qualification bytes differ")
    q=json.loads(path.read_bytes())
    identity=q.get("execution_identity",{})
    observation=q.get("execution_control")
    require(q.get("status")=="ACTUAL_ORIGINAL_FRAMEWORK_EXTERNAL_IMPORT_LINK_RESOURCES_PASS"
            and q.get("phase")=="COMPLETE"
            and q.get("source_sha")==before["head_sha"]=="917570b6e00a86235f62261ea31e4f0277f0a42d"
            and identity==before["execution_identity"],
            "External Debug control does not belong to the admitted Debug owner")
    require(isinstance(observation,dict)
            and observation.get("schema")=="otzaria.original-editor.local-split-host/1"
            and observation.get("source_sha")==q["source_sha"]
            and q.get("control_sha")==observation.get("controller",{}).get("sha")
            and bool(q.get("control_sha"))
            and observation.get("actual_runtime_assertions_removed") is False
            and observation.get("native_abi_verifiers_changed") is False,
            "Missing or inconsistent actual external Debug control observation")
    require(str(q.get("run_id"))==str(before["run_id"])
            and str(q.get("run_attempt"))==str(before["run_attempt"])=="1",
            "Debug control transport cannot substitute a Release execution")
    result = {"source_sha":q["source_sha"],"run_id":str(before["run_id"]),"run_attempt":"1",
            "local_execution_sha256":identity["local_execution_sha256"],
            "observation":observation}
    from application_split_admission import verify_release_debug_split
    verify_release_debug_split(q, before)
    from application_postbuild_input import qualified_postbuild_proof
    postbuild = qualified_postbuild_proof(q)
    if postbuild is not None:
        result["postbuild_execution"] = postbuild
    if "runtime_execution" in q:
        from application_fresh_runtime_input import qualified_runtime_proof
        result["runtime_execution"] = qualified_runtime_proof(q)
    return result
