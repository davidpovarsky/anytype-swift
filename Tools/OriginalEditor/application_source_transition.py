"""Closed source composition for the original editor's SDK50b application route.

Historical source validators execute on their real clean be910/c8 checkouts.
Only the original PBX dependency wiring, PinkhaKit revision and actual resolved
lock may differ in the product inputs. No SDK or runtime acceptance is created.
"""
from __future__ import annotations
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

BASE = "be91054a401c4d70d1d31a81730c8dfbd281ab0d"
BRANCH = "otz/original-editor-application50b-82e3b3e5"
SDK = "50b69740252c519d46a46ec0e766b17cf25c8064"
KIT = "fc4b0aca347e6ad9f9172231b3f06d0fba184fea"
PROJECT = "Anytype.xcodeproj/project.pbxproj"
PACKAGE = "Modules/PinkhaKit/Package.swift"
LOCK = "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
HERE = Path(__file__).resolve().parent
STATE = HERE / "ApplicationSDK50b/source-transition.json"
COMPOSITION = HERE / "ApplicationSDK50b/project-composition.json"
ROOT = HERE.parents[1]
PRODUCTS = ("Anytype/Sources", "Anytype/Resources", "Modules", "OriginalEditorFramework", "Dependencies/Middleware")

def require(value, message):
    if not value:
        raise ValueError(message)

def git(root, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(root), *args], timeout=120).decode().strip()

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def record(raw):
    return {"bytes": len(raw), "sha256": digest(raw),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def physical(root, relative, committed=True):
    path = Path(root) / relative
    require(path.is_file() and not path.is_symlink() and path.resolve() == path,
            "Missing or aliased application source input: " + relative)
    raw = path.read_bytes()
    if committed:
        require(record(raw)["git_blob"] == git(root, "rev-parse", "HEAD:" + relative),
                "Application source working bytes differ from Git: " + relative)
    return raw

def baseline():
    value = os.environ.get("OTZARIA_APPLICATION_REVIEW_BASELINE")
    require(value, "The actual clean original be910 review checkout is required")
    base = Path(value)
    require(base.is_absolute() and base.resolve() == base and base != ROOT
            and git(base, "rev-parse", "HEAD") == BASE
            and not git(base, "diff", "--name-only", "HEAD"),
            "The real original review checkout differs")
    return base

def state():
    value = json.loads(physical(ROOT, STATE.relative_to(ROOT).as_posix()))
    require(value.get("schema") == "otzaria.original-editor-application-sdk50b-source/1"
            and value.get("status") == "ACTUAL_RESOLVER_SOURCE_COHORT_PINNED"
            and value.get("base_source") == BASE and value.get("hanlin_source") == SDK
            and value.get("torahkit_source") == KIT
            and value.get("native_acceptance") is False
            and value.get("editor_acceptance") is False
            and value.get("application_acceptance") is False,
            "The explicit application source cohort is unresolved or overstates acceptance")
    require(git(ROOT, "branch", "--show-current") == BRANCH,
            "The application source route requires its owned branch")
    return value

def profile(legacy):
    value = state()
    result = copy.deepcopy(legacy)
    lock = json.loads(physical(ROOT, LOCK))
    require(record(physical(ROOT, LOCK)) == value["resolved_lock"]
            and lock == value["resolved_lock_contents"]
            and len(lock["pins"]) == value["package_pin_count"]
            and len({p["identity"] for p in lock["pins"]}) == len(lock["pins"]),
            "Actual resolved package closure differs from its explicit source review")
    pins = {p["identity"].lower(): p for p in lock["pins"]}
    require(pins["torahinspectorkit"]["state"] == {"revision": KIT},
            "The actual original TorahKit pin differs")
    result["package_pin_count"] = len(lock["pins"])
    result["package_resolved_blob"] = value["resolved_lock"]["git_blob"]
    result["candidate_project_sha256"] = value["project"]["sha256"]
    result["application_sdk50b_source_cohort"] = value
    return result

def verify_application_project(root, raw, original, current_profile):
    import hosted_framework_profile as historical
    from pbx_source import loads
    root = Path(root).resolve()
    require(root == ROOT, "Wrong application project owner")
    base = baseline()
    legacy = historical.read_manifest()
    old = physical(base, PROJECT)
    original_proof = historical.verify_project(old, original, legacy)
    observed = json.loads(physical(ROOT, COMPOSITION.relative_to(ROOT).as_posix()))
    require(observed["baseSource"] == BASE and observed["sdkSource"] == SDK
            and observed["SDKModified"] is False
            and digest(old) == observed["originalProjectSHA256"]
            and digest(raw) == observed["candidateProjectSHA256"]
            == current_profile["candidate_project_sha256"],
            "Original application project composition bytes differ")
    left, right = loads(old.decode()), loads(raw.decode())
    require({k:v for k,v in left.items() if k!="objects"}
            == {k:v for k,v in right.items() if k!="objects"},
            "Project envelope changed")
    a, z = left["objects"], right["objects"]
    actual_changed = {key: {"before": a[key], "after": z[key]}
                      for key in a.keys() & z.keys() if a[key] != z[key]}
    require(actual_changed == observed["changedObjects"]
            and sorted(set(a)-set(z)) == sorted(observed["removedObjects"])
            and not set(z)-set(a), "Project dependency composition includes an unreviewed object change")
    preserved = {"PBXSourcesBuildPhase", "PBXResourcesBuildPhase",
                 "PBXFileSystemSynchronizedBuildFileExceptionSet"}
    require(all(z.get(key) == item for key,item in a.items() if item.get("isa") in preserved),
            "Original source/resource/compiler membership changed")
    sdk_root_id = "656317E261FEB6E8F0B504E0"
    require(z[sdk_root_id] == {"isa":"XCLocalSwiftPackageReference","relativePath":"Dependencies/Hanlin"},
            "Original application SDK local root differs")
    native_target = z["83B785D0C457FE3CCBAB196E"]
    sdk_products = [z[key]["productName"] for key in native_target["packageProductDependencies"]
                    if z[key].get("package") == sdk_root_id]
    require(sdk_products.count("HanlinApplication") == 1
            and "HanlinPersistenceAdapters" not in sdk_products
            and set(sdk_products) <= set(json.loads((ROOT/"Tools/Hanlin/application-sdk50b.lock.json").read_bytes())["products"]),
            "Framework does not bind the real selected SDK products exactly once")
    # HanlinApplication owns AI_Hanlin, whose original manifest dependency owns
    # HanlinPersistenceAdapters. The module is not replaced or duplicated.
    return {**original_proof, "application_sdk50b_dependency_composition": observed,
            "original_historical_project_proof": original_proof,
            "current_framework_sdk_products": sdk_products,
            "source_resource_membership_preserved": True,
            "native_acceptance": False}

def observe(root, current_profile):
    import hosted_framework_profile as historical
    from hosted_shared_torah_source import observe as original_shared_observe
    root = Path(root).resolve()
    require(root == ROOT and not git(root, "diff", "--name-only", "HEAD"),
            "Application source observation requires the exact clean source")
    base = baseline()
    original_profile = historical.read_manifest()
    generated, assistant, historical_transition = original_shared_observe(base, original_profile)
    value = state()
    subprocess.run(["git","--no-replace-objects","-C",str(root),"merge-base","--is-ancestor",BASE,"HEAD"],
                   check=True,timeout=120)
    # Preserve every original product input except the reviewed single
    # PinkhaKit package revision; no generated/native implementation changes.
    package_before, package_after = physical(base, PACKAGE), physical(root, PACKAGE)
    old_kit = b"414e0d3e95d53509381d233a23fcdd28ef24167a"
    require(package_before.count(old_kit) == 1
            and package_after == package_before.replace(old_kit, KIT.encode(), 1)
            and record(package_after) == value["pinkha_package"],
            "PinkhaKit changes beyond the single reviewed canonical revision")
    product_delta = git(root,"diff","--name-status",BASE,"HEAD","--",*PRODUCTS).splitlines()
    require(product_delta == ["M\t"+PACKAGE],
            "Original application, facade, generated or native implementation changed")
    for name, expected in value["owned_changed_inputs"].items():
        require(record(physical(root,name)) == expected, "Reviewed integration input changed: "+name)
    require(set(value["owned_changed_inputs"]) == {PROJECT, PACKAGE, LOCK},
            "Application product source transition differs")
    current_trees = {name:git(root,"rev-parse","HEAD:"+name) for name in PRODUCTS}
    previous_trees = {name:git(base,"rev-parse","HEAD:"+name) for name in PRODUCTS}
    require(generated["composed_product_trees"] == previous_trees
            and all(current_trees[name] == previous_trees[name] for name in PRODUCTS if name!="Modules"),
            "Original historical source chain does not close on the actual producer inputs")
    sys.path.insert(0,str(ROOT/"Tools/Hanlin"))
    from application_hanlin_input import verify
    sdk = verify(ROOT/"Dependencies/Hanlin")
    require(sdk["revision"] == SDK and sdk["applicationSDK"]["mode"] == "application-v1"
            and sdk["applicationSDK"]["completePhysicalInventoryEntries"] == 27532,
            "Original installed application SDK differs")
    transition = {"schema":value["schema"], "base_source":BASE,
                  "current_source":git(root,"rev-parse","HEAD"),
                  "source_manifest_sha256":digest(STATE.read_bytes()),
                  "original_product_trees":previous_trees,"current_product_trees":current_trees,
                  "hanlin_source":SDK,"torahkit_source":KIT,
                  "resolved_lock":value["resolved_lock"],
                  "native_abi_input_changes":0,"generated_source_changes":0,
                  "native_acceptance":False,"application_acceptance":False}
    generated = {**generated, "historical_composed_product_trees":generated["composed_product_trees"],
                 "composed_product_trees":current_trees,"application_sdk50b_source_adoption":transition}
    assistant = {"schema":"anytype.original-application-sdk50b-source/1",
                 "historical_assistant_source_observation":assistant,
                 "current_source":transition["current_source"],"hanlin_source":SDK,
                 "application_sdk":sdk["applicationSDK"],"nativeInputs":sdk["nativeInputs"],
                 "application_source_adoption":transition,
                 "compiled_or_live_acceptance":"NOT_GRANTED_BY_SOURCE_REVIEW"}
    return generated,assistant,historical_transition
