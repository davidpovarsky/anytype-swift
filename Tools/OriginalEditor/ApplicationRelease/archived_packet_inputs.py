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
