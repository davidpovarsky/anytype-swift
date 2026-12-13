#!/usr/bin/env python3
"""Compose App174 or one Stage1 admission from actual current V3 evidence.

This binds existing records. It does not build, clone Products, launch a device,
verify a signature or claim admission/acceptance. The original consumer repeats
its full producer, physical source/dependency, Products and signature checks.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import types

sys.dont_write_bytecode = True
APP = "a8fed5eafe7cf4095d087ed4ef913debdba51c3f"
UI = "c34cde781f0d0d548450fb801d646d6d2bfc7c94"
SDK = "58a3ade7353cc083263124730e246560eeb14daa"
API_PATH = "Tools/PinkhaV3UIAcceptance/current_ui.py"
API_SHA = "b7c415ecc61179f45837444db31e3e8eba6e309e134deb3b3488738a39a40c88"
CAPTURE_PATH = "Tools/PinkhaV3UIAcceptance/capture_dependencies.py"
CAPTURE_SHA = "911ffb8b7148be19b3897a329249703a5b634de96c033928dde37f1bd2370cde"
PLAN_SHA = "1aa04bbc6bab60a862011559bd857cebade360d8577141d459962d5695466f71"
SOURCE_TRANSITION_SHA256 = '902582278d2f10a1901cd14a66ce1bad8829ac891ef1ab73f9691313313b7d18'
DEVELOPER = "/Applications/Xcode_27.2.app/Contents/Developer"
CONFIGS = {
    "app174": ("iphone", "en", "light"),
    "iphone-en-light": ("iphone", "en", "light"),
    "iphone-he-dark": ("iphone", "he", "dark"),
    "ipad-en-light": ("ipad", "en", "light"),
    "ipad-he-dark": ("ipad", "he", "dark"),
}
ROW_FILES = {
    "process": "process.json", "result": "RESULT.json", "log": "xcodebuild.log",
    "sourceBefore": "source-inventory-before.json", "sourceAfter": "source-inventory-after.json",
    "productInventory": "product-inventory.json", "producerCode": "producer.py",
    "environment": "build-environment.json",
}


def load_api(path):
    if not path.is_absolute() or path.resolve() != path or not path.is_file():
        raise ValueError("Unaliased absolute current API required")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != API_SHA:
        raise ValueError("Exact c34cde current API required")
    module = types.ModuleType("pinkha_v3_dispatch_current_api")
    module.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), module.__dict__)
    module.require_current_python()
    return module


def pin(api, path):
    api.require(path.is_absolute() and path.resolve() == path,
                "Unaliased absolute record required: " + str(path))
    raw = api.raw(path)
    return {"path": str(path), "bytes": len(raw), "sha256": api.sha(raw)}


def read_input(api, path, expected):
    api.require(isinstance(expected, str) and re.fullmatch(r"[0-9a-f]{64}", expected),
                "Explicit immutable input SHA256 required")
    ref = pin(api, path)
    api.require(ref["sha256"] == expected, "Input changed: " + str(path))
    return api.decode(api.pinned(ref)), ref


def runtime_device(api, inventory, identifier, family):
    runtimes = [row for row in inventory.get("runtimes", [])
                if row.get("identifier") == api.RUNTIME]
    devices = [row for row in inventory.get("devicetypes", [])
               if row.get("identifier") == identifier]
    api.require(len(runtimes) == len(devices) == 1
                and runtimes[0].get("isAvailable") is True
                and runtimes[0].get("version") == api.OS_VERSION
                and runtimes[0].get("buildversion") == api.OS_BUILD,
                "Actual original runtime and selected device type required")
    name = devices[0].get("name", "")
    observed = "iphone" if name.startswith("iPhone") else "ipad" if name.startswith("iPad") else None
    api.require(observed == family, "Observed device type belongs to another family")
    supported = {item["identifier"] if isinstance(item, dict) else item
                 for item in runtimes[0].get("supportedDeviceTypes", [])}
    api.require(not supported or identifier in supported, "Runtime does not support selected device type")
    return {"runtime": runtimes[0], "deviceType": devices[0]}


def validate_row(api, row, source, commit, kind):
    for key in ROW_FILES:
        api.pinned(row[key])
    process, result = (api.decode(api.pinned(row[key])) for key in ("process", "result"))
    actual = api.validate_terminal_build(process, result, commit=commit, kind=kind)
    api.validate_build_provenance(row, process, commit, DEVELOPER)
    api.require(b"** TEST BUILD SUCCEEDED **" in api.pinned(row["log"]),
                "Successful original BFT stdout required")
    api.require(result.get("sourceInventoryMatched") is True
                and result.get("sourceInventoryBeforeSHA") == row["sourceBefore"]["sha256"]
                and result.get("sourceInventoryAfterSHA") == row["sourceAfter"]["sha256"],
                "Actual BFT does not bind unchanged source inventories")
    if kind == "app":
        api.require(Path(actual["project"]) == source / "Anytype.xcodeproj"
                    and result.get("ownedCompilerReturnComplete") is True
                    and result.get("ownedCompilerObservations") == [[], []]
                    and result.get("closureReadErrors") == []
                    and result.get("a2uiOriginalInputsUnchanged") is True,
                    "Original App build and physical return required")
    else:
        api.require(process.get("appSource") == result.get("appSource") == APP
                    and result.get("status") == "PASS_UI_BUILD_ONLY"
                    and result.get("productInventorySHA256") == row["productInventory"]["sha256"],
                    "Actual current UI producer/Products binding required")
    relative = Path(row["descriptorRelativePath"])
    api.require(len(relative.parts) == 1 and relative.suffix == ".xctestrun",
                "Actual Products-root descriptor name required")
    descriptor = Path(actual["derivedData"]) / "Build/Products" / relative
    api.require(str(descriptor) in result["xctestrun"]
                and pin(api, descriptor)["sha256"] == row["descriptorSHA256"],
                "Descriptor differs from this actual build")
    return process, result, actual


def load_source_transition(api):
    path = Path(__file__).resolve().with_name("sdk_source_transition.py")
    value = api.raw(path)
    api.require(api.sha(value) == SOURCE_TRANSITION_SHA256,
                "Exact a8fed source-transition controller required")
    module = types.ModuleType("pinkha_a8fed_source_transition")
    module.__file__ = str(path)
    exec(compile(value, str(path), "exec"), module.__dict__)
    return module


def bind(args):
    api = load_api(args.api)
    source, output = args.source_root, args.root
    api.require(source.is_absolute() and source.resolve() == source and source.is_dir(),
                "Actual unaliased App source required")
    api.require(api.git(source, "rev-parse", "HEAD").decode().strip() == APP
                and not api.git(source, "status", "--porcelain", "--untracked-files=no").strip(),
                "Actual App must remain clean a8fed")
    api.require(api.raw(args.api) == api.git(source, "show", UI + ":" + API_PATH)
                and api.sha(api.git(source, "show", UI + ":" + CAPTURE_PATH)) == CAPTURE_SHA,
                "Original current API/dependency capture source differs")
    pairing = api.validate_ui_pairing(source, APP, source, UI)
    creation, creation_ref = read_input(api, args.app_row_creation, args.app_row_creation_sha256)
    api.require(creation.get("schema") == "pinkha-v3-current-consumer-app-row-creation-v1"
                and creation.get("status") == "ROW_CREATED_NOT_ADMITTED"
                and creation.get("sourceCommit") == APP and creation.get("uiSourceCommit") == UI
                and creation.get("capturePhase") == "AFTER_ACTUAL_BFT_RETURN",
                "Actual current post-BFT Products row creation required")
    app_row = api.decode(api.pinned(creation["row"]))
    app_process, app_result, app_actual = validate_row(api, app_row, source, APP, "app")
    api.require(args.bft_root.is_absolute() and args.bft_root.resolve() == args.bft_root,
                "Actual unaliased App BFT root required")
    for key in ROW_FILES.keys() - {"productInventory"}:
        api.require(Path(app_row[key]["path"]) == args.bft_root / ROW_FILES[key],
                    "App row belongs to another BFT root: " + key)
    source_transition = load_source_transition(api).validate(
        api, source, args.bft_root, app_process, app_result)
    api.require(creation.get("sdkQualificationBinding") == source_transition["qualification"]
                and creation.get("currentSourceQualification") == source_transition,
                "Current App row must bind this exact SDK consumer transition")

    capture, capture_ref = read_input(api, args.dependency_capture, args.dependency_capture_sha256)
    api.require(capture.get("schema") == "pinkha-v3-dependency-input-observation-v1"
                and capture.get("source") == APP
                and capture.get("sdkCheckPerformed") is False and capture.get("nativeTestsRun") == 0
                and set(capture.get("pins", {})) == {
                    "sdk-inventory", "sdk-receipt", "heart-inventory", "heart-receipt"}
                and type(capture.get("capturedAt")) in (int, float)
                and type(app_result.get("finished")) in (int, float)
                and app_result["finished"] <= capture["capturedAt"] <= time.time(),
                "Actual original dependency observation after BFT required")
    dependencies, proof = {}, {}
    for kind in ("sdk", "heart"):
        fresh = api.decode(api.pinned(capture["pins"][kind + "-inventory"]))
        receipt_ref = capture["pins"][kind + "-receipt"]
        api.pinned(receipt_ref)
        before = pin(api, args.bft_root / (kind + "-inventory-before.json"))
        after = pin(api, args.bft_root / (kind + "-inventory-after.json"))
        api.require(isinstance(fresh, dict) and fresh
                    and api.decode(api.pinned(before)) == api.decode(api.pinned(after)) == fresh,
                    "Fresh dependency observation differs from actual BFT: " + kind)
        dependencies[kind] = {"before": before, "after": after, "receipt": copy.deepcopy(receipt_ref)}
        proof[kind] = {"beforeSHA256": before["sha256"], "afterSHA256": after["sha256"],
                       "originalReceiptSHA256": receipt_ref["sha256"]}
    producer_binding = api.bind_dependency_producer(proof, app_result)
    inventory, runtime_ref = read_input(api, args.runtime_inventory, args.runtime_inventory_sha256)
    limits, limits_ref = read_input(api, args.resource_limits, args.resource_limits_sha256)
    limits = api.validate_limits(limits)
    family, language, appearance = CONFIGS[args.configuration]
    runtime = runtime_device(api, inventory, args.device_type, family)
    admission = {
        "sourceRoot": str(source), "sourceCommit": APP,
        "executionEnvironment": "SentinelX-owned-Mac", "producerKind": "PINKHA_SHIRA_V3",
        "buildConfiguration": "Debug-Anytype",
        "toolchain": {"developerDirectory": DEVELOPER, "xcodeVersion": "27.2"},
        "appLanguage": language, "appearance": appearance, "deviceFamily": family,
        "deviceType": args.device_type, "resourceLimits": limits, "dependencies": dependencies,
        "currentSourceQualification": source_transition,
    }
    ui_row, ui_actual, plan_ref = None, None, None
    if args.configuration == "app174":
        api.require(args.ui_build_root is None and args.ui_descriptor is None and args.app_plan is not None,
                    "App174 requires its exact plan and no UI producer")
        plan, plan_ref = read_input(api, args.app_plan, PLAN_SHA)
        api.require(plan.get("source") == APP and plan.get("total") == 174,
                    "Original App174 plan source/count differs")
        admission.update(schema="pinkha-v3-existing-app-units-admission-v1", apiCommit=UI,
                         apiSHA256=API_SHA, planSHA256=PLAN_SHA,
                         groups=["app71", "home88", "settings5", "creation10"], build=app_row)
    else:
        api.require(args.ui_build_root is not None and args.ui_descriptor is not None and args.app_plan is None,
                    "Stage1 requires its actual current UI build/descriptor and no App174 plan")
        ui_row = {key: pin(api, args.ui_build_root / name) for key, name in ROW_FILES.items()}
        ui_row.update(descriptorRelativePath=args.ui_descriptor.name,
                      descriptorSHA256=pin(api, args.ui_descriptor)["sha256"])
        _, _, ui_actual = validate_row(api, ui_row, source, UI, "ui")
        api.require(args.ui_descriptor == Path(ui_actual["derivedData"]) / "Build/Products" / args.ui_descriptor.name,
                    "Selected UI descriptor is outside its actual producer")
        admission.update(schema="pinkha-combined-host-acceptance-admission-v1", uiSourceCommit=UI,
                         methods=list(api.EDITOR_METHODS), builds={"app": app_row, "ui": ui_row})
    api.require(output.is_absolute() and output.parent.resolve() == output.parent
                and output.parent.is_dir() and not output.exists()
                and not output.is_relative_to(source)
                and not output.is_relative_to(args.bft_root)
                and (args.ui_build_root is None or not output.is_relative_to(args.ui_build_root))
                and not output.is_relative_to(Path(app_actual["derivedData"]))
                and (ui_actual is None or not output.is_relative_to(Path(ui_actual["derivedData"]))),
                "Fresh private output root outside source and build products required")
    observed_refs = [creation_ref, creation["row"], creation["sdkQualificationBinding"],
                     capture_ref, runtime_ref, limits_ref]
    observed_refs.extend(source_transition["inputs"])
    if plan_ref:
        observed_refs.append(plan_ref)
    for row in [app_row] + ([ui_row] if ui_row else []):
        observed_refs.extend(value for value in row.values() if isinstance(value, dict))
    observed_refs.extend(capture["pins"].values())
    for row in dependencies.values():
        observed_refs.extend(row.values())
    for ref in observed_refs:
        api.pinned(ref)
    api.require(api.git(source, "rev-parse", "HEAD").decode().strip() == APP
                and not api.git(source, "status", "--porcelain", "--untracked-files=no").strip(),
                "App source changed during admission composition")
    output.mkdir(mode=0o700)
    api.write(output / "admission.json", admission)
    receipt = {
        "schema": "pinkha-v3-current-admission-composition-v1",
        "status": "COMPOSED_NOT_ADMITTED", "configuration": args.configuration,
        "currentSourceQualification": source_transition,
        "admission": pin(api, output / "admission.json"), "sourcePairing": pairing,
        "inputs": observed_refs, "dependencyProducerBinding": producer_binding,
        "runtimeObservation": runtime, "runtimeReobservedByConsumerRequired": True,
        "controller": pin(api, Path(__file__).resolve()), "currentAPI": pin(api, args.api),
        "originalDependencyCaptureSource": {"commit": UI, "path": CAPTURE_PATH, "sha256": CAPTURE_SHA},
        "physicalSourceDependencyProductAdmission": "NOT_RUN", "signatureVerification": "NOT_RUN",
        "testExecution": "NOT_RUN", "simulatorActions": [], "appBuilds": 0, "uiBuilds": 0,
        "releaseAccepted": False, "fullMatrixAccepted": False,
    }
    api.write(output / "COMPOSITION.json", receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("api", "source-root", "bft-root", "app-row-creation", "dependency-capture",
                 "runtime-inventory", "resource-limits", "root"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("app-row-creation", "dependency-capture", "runtime-inventory", "resource-limits"):
        parser.add_argument("--" + name + "-sha256", required=True)
    parser.add_argument("--configuration", choices=sorted(CONFIGS), required=True)
    parser.add_argument("--device-type", required=True)
    parser.add_argument("--ui-build-root", type=Path)
    parser.add_argument("--ui-descriptor", type=Path)
    parser.add_argument("--app-plan", type=Path)
    result = bind(parser.parse_args())
    print(json.dumps({key: result[key] for key in ("status", "configuration", "admission", "testExecution")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
