"""Closed inverse review of original Release and ownership controls."""
import hashlib,json,subprocess
from pathlib import Path
PREFIX="Tools/OriginalEditor/ApplicationRelease/"
BASE="f34d0ffecf613c1219ac5bab00ae2bde2ca03507"
def require(value,message):
    if not value:raise ValueError(message)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def reconstruct(raw,row):
    require(digest(raw)==row["current_sha256"],"Release control differs from review")
    text=raw.decode()
    for edit in reversed(row["edits"]):
        require(text.count(edit["after"])==edit["count"],"Release control inverse is ambiguous")
        text=text.replace(edit["after"],edit["before"])
    require(digest(text.encode())==row["original_sha256"],"Original Release assertion was changed")
    return text.encode()
def verify(root):
    root=Path(root).resolve(strict=True)
    record=json.loads((root/PREFIX/"CONTROL_ADAPTATION.json").read_bytes())
    require(record["schema"]=="otzaria.original-editor-application-release-controls/1"
            and record["controller_base"]==BASE and record["sdk_source"]==BASE
            and record["runtime_assertions_removed"] is False
            and record["public_production_declarations"]==276 and record["debug_declarations_required_absent"]==22,
            "Unreviewed original Release control cohort")
    result={}
    for relative,row in record["files"].items():
        path=root/relative
        require(path.is_file() and not path.is_symlink() and path.resolve()==path,"Missing or aliased Release control")
        original=reconstruct(path.read_bytes(),row)
        committed=subprocess.check_output(["git","--no-replace-objects","-C",str(root),"show",row["original_source"]+":"+row["original_path"]])
        require(original==committed,"Original committed Release control identity differs")
        result[relative]={"current_sha256":digest(path.read_bytes()),"original_sha256":digest(original),"exact_inverse":True}
    return {"status":"PASS_ORIGINAL_RELEASE_CONTROL_INVERSES","controls":result,"new_editor_acceptance":False}
