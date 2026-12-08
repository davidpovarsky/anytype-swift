"""Exact application source/SDK identity used by original ownership gates."""
import hashlib,json,subprocess
from pathlib import Path
SOURCE="917570b6e00a86235f62261ea31e4f0277f0a42d"
SDK="284b54803ab9708526cb19afcd5b89f36b72b141"
SWIFT_AI="abf0921c6e89e6521cc2b510ff11016b45a0ef08"
STATE_SHA="cf306bb8b7012114e0994e9bd52c2a1ecd86dc3972f7d18e17a47a34e0cc010c"
def require(value,message):
    if not value:raise ValueError(message)
def expected_source(root,snapshot):
    root=Path(root).resolve(strict=True)
    require(subprocess.check_output(["git","--no-replace-objects","-C",str(root),"rev-parse","HEAD"],text=True).strip()==SOURCE,
            "Current editor producer differs from the explicit application cohort")
    state=root/"Tools/OriginalEditor/ApplicationSDK50b/source-transition.json"
    require(state.is_file() and not state.is_symlink()
            and hashlib.sha256(state.read_bytes()).hexdigest()==STATE_SHA,
            "Current editor application source review differs")
    record=json.loads(state.read_bytes())
    pins={x["identity"]:x for x in record["resolved_lock_contents"]["pins"]}
    require(record["hanlin_source"]==SDK and pins["swift-ai-sdk"]["state"]["revision"]==SWIFT_AI
            and snapshot["revision"]==SDK and snapshot["applicationSDK"]["mode"]=="application-v1"
            and snapshot["applicationSDK"]["sourceContractSHA256"]=="c5fed3fce2c0f3b5c2beda6aade8bac7eb53d0d88b99673be374d94e28834220"
            and snapshot["applicationSDK"]["completePhysicalInventoryEntries"]==27539
            and snapshot["applicationSDK"]["newNativeOrEditorAcceptance"] is False,
            "Compiled original application SDK source does not match its checked input")
    return {"revision":SDK,"swiftAISDKRevision":SWIFT_AI}
