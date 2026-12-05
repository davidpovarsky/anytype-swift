"""Exact application source/SDK identity used by original ownership gates."""
import hashlib,json,subprocess
from pathlib import Path
SOURCE="f34d0ffecf613c1219ac5bab00ae2bde2ca03507"
SDK="50b69740252c519d46a46ec0e766b17cf25c8064"
SWIFT_AI="abf0921c6e89e6521cc2b510ff11016b45a0ef08"
STATE_SHA="05c79cd454d7c3cc516e4aef53014d7ca40284f23bf5c049beb3e299163306ca"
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
            and snapshot["applicationSDK"]["sourceContractSHA256"]=="982407501c642641a5cba81903634694d1f31854dd586821ff944af3d39d0e01"
            and snapshot["applicationSDK"]["completePhysicalInventoryEntries"]==27532
            and snapshot["applicationSDK"]["newNativeOrEditorAcceptance"] is False,
            "Compiled original application SDK source does not match its checked input")
    return {"revision":SDK,"swiftAISDKRevision":SWIFT_AI}
