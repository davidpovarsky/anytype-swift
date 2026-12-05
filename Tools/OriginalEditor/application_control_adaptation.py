"""Verify that local provenance adapters preserve every original assertion."""
from __future__ import annotations
import hashlib,json,subprocess
from pathlib import Path
BASE="be91054a401c4d70d1d31a81730c8dfbd281ab0d"
BRANCH="otz/original-editor-application50b-82e3b3e5"
MANIFEST="Tools/OriginalEditor/ApplicationSDK50b/CONTROL_ADAPTATION.json"
def require(ok,message):
    if not ok: raise ValueError(message)
def digest(raw): return hashlib.sha256(raw).hexdigest()
def invert(adapted, row):
    require(digest(adapted)==row["adapted_sha256"],"Local adapter changed after review")
    text=adapted.decode()
    for edit in reversed(row["edits"]):
        require(text.count(edit["after"])==1,"Ambiguous local adapter inverse")
        text=text.replace(edit["after"],edit["before"],1)
    original=text.encode()
    require(digest(original)==row["original_sha256"],"An original assertion changed")
    return original
def verify(root):
    root=Path(root).resolve(strict=True)
    raw=(root/MANIFEST).read_bytes(); value=json.loads(raw)
    require(value["schema"]=="otzaria.original-application-sdk-local-control-adaptation/1"
            and value["original_base"]==BASE and value["branch"]==BRANCH
            and value["original_runtime_assertions_removed"] is False
            and value["native_product_changes"] is False,"Invalid local producer adaptation scope")
    require(len(value["files"])==4,"Incomplete local control adapter set")
    actual={}
    for target,row in value["files"].items():
        require(target.startswith("Tools/OriginalEditor/") and row["original_path"].startswith("Tools/OriginalEditor/")
                and ".." not in Path(target).parts and ".." not in Path(row["original_path"]).parts,"Invalid control path")
        adapted=root/target; old=root/row["original_path"]
        require(adapted.is_file() and old.is_file() and not adapted.is_symlink() and not old.is_symlink(),"Aliased producer control")
        original=invert(adapted.read_bytes(),row)
        canonical=subprocess.check_output(["git","--no-replace-objects","-C",str(root),"show",BASE+":"+row["original_path"]])
        require(original==old.read_bytes()==canonical,"Historical control implementation differs")
        actual[target]={"original_path":row["original_path"],"original_sha256":digest(original),
                        "adapted_sha256":digest(adapted.read_bytes()),"exact_inverse":True}
    return {"schema":value["schema"],"status":"PASS_EXACT_ORIGINAL_CONTROL_INVERSE",
            "original_base":BASE,"manifest_sha256":digest(raw),"controls":actual,
            "original_runtime_assertions_removed":False}
