#!/usr/bin/env python3
"""Create a current App build row from actual closed a8fed BFT evidence.

This only captures an input row for original admit_build. It never builds,
clones Products, verifies signatures, creates a simulator or executes tests.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import platform
import sys
import time
import types

sys.dont_write_bytecode = True
APP_COMMIT = "a8fed5eafe7cf4095d087ed4ef913debdba51c3f"
UI_COMMIT = "c34cde781f0d0d548450fb801d646d6d2bfc7c94"
API_SHA256 = "b7c415ecc61179f45837444db31e3e8eba6e309e134deb3b3488738a39a40c88"
SDK_COMMIT = "58a3ade7353cc083263124730e246560eeb14daa"
SOURCE_TRANSITION_SHA256 = '902582278d2f10a1901cd14a66ce1bad8829ac891ef1ab73f9691313313b7d18'
DEVELOPER = "/Applications/Xcode_27.2.app/Contents/Developer"
INPUTS = {
    "process": "process.json",
    "result": "RESULT.json",
    "log": "xcodebuild.log",
    "sourceBefore": "source-inventory-before.json",
    "sourceAfter": "source-inventory-after.json",
    "producerCode": "producer.py",
    "environment": "build-environment.json",
}


def load_api(path):
    if not path.is_absolute() or path.resolve() != path or not path.is_file():
        raise ValueError("Unaliased actual current UI API path required")
    value = path.read_bytes()
    if hashlib.sha256(value).hexdigest() != API_SHA256:
        raise ValueError("Current c34cde API bytes differ")
    api = types.ModuleType("pinkha_c34cde_row_api")
    api.__file__ = str(path)
    exec(compile(value, str(path), "exec"), api.__dict__)
    api.require_current_python()
    return api


def load_source_transition(api):
    path = Path(__file__).resolve().with_name("sdk_source_transition.py")
    value = api.raw(path)
    api.require(api.sha(value) == SOURCE_TRANSITION_SHA256,
                "Exact a8fed source-transition controller required")
    module = types.ModuleType("pinkha_a8fed_source_transition")
    module.__file__ = str(path)
    exec(compile(value, str(path), "exec"), module.__dict__)
    return module


def create(args):
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise ValueError("Actual Apple Silicon Mac required for Products capture")
    api = load_api(args.api)
    require = api.require
    source, bft, root = args.source_root, args.bft_root, args.root
    for path in (source, bft):
        require(path.is_absolute() and path.resolve() == path and path.is_dir(),
                "Unaliased actual source/BFT directory required")
    require(root.is_absolute() and root.parent.resolve() == root.parent
            and root.parent.is_dir() and not root.exists(), "Fresh private output root required")
    require(not root.is_relative_to(source), "Row output must not modify the App source")
    require(api.git(source, "rev-parse", "HEAD").decode().strip() == APP_COMMIT
            and not api.git(source, "status", "--porcelain", "--untracked-files=no").strip(),
            "The actual compiled App checkout must remain clean a8fed")
    require(api.raw(args.api) == api.git(
        source, "show", UI_COMMIT + ":Tools/PinkhaV3UIAcceptance/current_ui.py"),
        "Current API does not match the admitted c34cde Git object")
    pairing = api.validate_ui_pairing(source, APP_COMMIT, source, UI_COMMIT)

    captured = {key: api.raw(bft / name) for key, name in INPUTS.items()}
    row = {key: {"path": str(bft / INPUTS[key]), "bytes": len(value),
                 "sha256": api.sha(value)} for key, value in captured.items()}
    process, terminal = api.decode(captured["process"]), api.decode(captured["result"])
    actual = api.validate_terminal_build(process, terminal, commit=APP_COMMIT, kind="app")
    provenance = api.validate_build_provenance(row, process, APP_COMMIT, DEVELOPER)
    require(b"** TEST BUILD SUCCEEDED **" in captured["log"], "Actual successful BFT stdout required")
    require(terminal.get("ownedCompilerReturnComplete") is True
            and terminal.get("ownedCompilerObservations") == [[], []]
            and terminal.get("closureReadErrors") == [], "Final current BFT physical return required")
    require(terminal.get("sourceInventoryMatched") is True
            and terminal.get("sdkInventoryMatched") is True
            and terminal.get("heartInventoryMatched") is True
            and terminal.get("dependencyInventoryError") is None
            and terminal.get("a2uiOriginalInputsUnchanged") is True,
            "All final producer input captures must be unchanged")
    require(terminal.get("sourceInventoryBeforeSHA") == row["sourceBefore"]["sha256"]
            and terminal.get("sourceInventoryAfterSHA") == row["sourceAfter"]["sha256"],
            "Final current BFT does not bind these managed input captures")

    source_transition = load_source_transition(api).validate(api, source, bft, process, terminal)
    qualification_pin = source_transition["qualification"]

    derived = Path(actual["derivedData"])
    require(derived.is_absolute() and derived.resolve() == derived and derived.is_dir(),
            "Actual unaliased DerivedData required")
    require(Path(actual["project"]) == source / "Anytype.xcodeproj"
            and Path(actual["resultBundle"]).is_dir(), "Actual App project/result bundle differs")
    if "managedProducer" in actual:
        require(actual["managedProducer"]["workspace"] == str(source),
                "Managed BFT used another App source")
    require(not root.is_relative_to(derived), "Output must not modify the retained build Products")
    products = derived / "Build/Products"
    descriptor = args.descriptor
    require(products.is_dir() and descriptor.is_absolute() and descriptor.resolve() == descriptor
            and descriptor.parent == products and descriptor.suffix == ".xctestrun"
            and str(descriptor) in terminal["xctestrun"],
            "Descriptor must be an actual Products-root file emitted by current BFT")
    descriptor_raw = api.raw(descriptor)
    require((products / "Debug-Anytype-iphonesimulator/Anytype.app").is_dir(),
            "Actual App product absent")
    captured_at = time.time()
    require(type(terminal.get("finished")) in (int, float)
            and terminal["finished"] <= captured_at, "Post-build capture time required")

    root.mkdir(mode=0o700)
    shared, _, _, _, _ = api.original_apis(source, APP_COMMIT, root / "originals")
    inventory = shared.inventory(products)
    require(bool(inventory), "Actual Products inventory is empty")
    inventory_path = root / "product-inventory.json"
    api.write(inventory_path, inventory)
    inventory_raw = api.raw(inventory_path)
    row.update(
        productInventory={"path": str(inventory_path), "bytes": len(inventory_raw),
                          "sha256": api.sha(inventory_raw)},
        descriptorRelativePath=descriptor.name,
        descriptorSHA256=api.sha(descriptor_raw),
    )

    # Do not attach an earlier read if any actual receipt changed during capture.
    for pin in [*row.values(), *source_transition["inputs"]]:
        if isinstance(pin, dict):
            api.pinned(pin)
    require(api.raw(descriptor) == descriptor_raw, "Produced descriptor changed during capture")
    require(api.git(source, "rev-parse", "HEAD").decode().strip() == APP_COMMIT
            and not api.git(source, "status", "--porcelain", "--untracked-files=no").strip(),
            "App source changed while preparing its row")
    row_path = root / "app-build-row.json"
    api.write(row_path, row)
    row_raw = api.raw(row_path)
    result = {
        "schema": "pinkha-v3-current-consumer-app-row-creation-v1",
        "status": "ROW_CREATED_NOT_ADMITTED",
        "sourceCommit": APP_COMMIT,
        "uiSourceCommit": UI_COMMIT,
        "capturedAt": captured_at,
        "capturePhase": "AFTER_ACTUAL_BFT_RETURN",
        "row": {"path": str(row_path), "bytes": len(row_raw), "sha256": api.sha(row_raw)},
        "sourcePairing": pairing,
        "producerProvenance": provenance,
        "sdkQualificationBinding": qualification_pin,
        "currentSourceQualification": source_transition,
        "productInventoryAPI": "original shared.inventory",
        "originalProductAdmission": "NOT_RUN",
        "signatureVerification": "NOT_RUN",
        "appTestExecution": "NOT_RUN",
        "uiTestExecution": "NOT_RUN",
        "simulatorActions": [],
        "appBuilds": 0,
        "uiBuilds": 0,
        "releaseAccepted": False,
        "fullMatrixAccepted": False,
    }
    api.write(root / "ROW_CREATION.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--bft-root", type=Path, required=True)
    parser.add_argument("--descriptor", type=Path, required=True)
    parser.add_argument("--api", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    result = create(parser.parse_args())
    print(json.dumps({key: result[key] for key in
                      ("status", "sourceCommit", "uiSourceCommit", "row",
                       "originalProductAdmission", "appTestExecution", "uiTestExecution")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
