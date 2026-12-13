"""Current Inspector prerequisites over the original six UI methods.

The historical Frontier map, runtime profiles and native receipts stay unchanged.
The runtime identity here is reconstructed from original raw producer inputs and
joined to an already admitted App's real source/Heart captures. It is not a new
native invocation or a claim that this proof was captured before that build.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import plistlib
import re
import types
from datetime import datetime, timezone

import frontier

LANES = ("inspector", "inspector-search")
PROFILE = "a8fed-uic34-original-inspector-current49d-v1"
RUNTIME = "Tools/PinkhaDualEngineRuntime/runtime_identity.py"
MANIFEST = "Tools/AnyEngineValidation/w3_current_heart_native_hosted_20261129/inputs/current-manifest.json"
BRIDGE = "Modules/ProtobufMessages/Sources/PinkhaAnyEmbeddedBridge.swift"
HEART_HELPER = "Tools/PinkhaNativeDerived/build_custom_heart.py"
SOURCE_PINS = {
    RUNTIME: (10849, "780bf72cf3c3671351261e25f8f7325f1853aea60e4d1e714e86bf925579aa48"),
    MANIFEST: (890148, "49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35"),
    BRIDGE: (4497, "e9be88f6ebdb075c3e855c7a4f3fb6bbd147a541e10edd1bda504938f7ac4105"),
    HEART_HELPER: (12945, "0ebbe2f6227418eac2c532b0058290158319ba9f786baaf445de444887e8c669"),
}
RECOVERY_PIN = (2283, "7642cfa1e657ec92d6d932957424732278e3a15dd094067d7b8eca639d131322")
EMPTY_LOG = (0, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")
SLICE_PINS = {
    "device": {
        "receipt": (48254, "08d314a1b609c4c82add77618786b506661665c47913cafddbdf6ce70fa9bd55"),
        "command": (4015, "2dd726f6b4be48807a34ea86f579f137b99b56a9448fe9ee73d04b07b6dbee11"),
        "log": EMPTY_LOG,
    },
    "simulator": {
        "receipt": (48621, "c657764c20fc1957add41eb439f8c9e517c16d79e03cc4424156a905b038dc47"),
        "command": (4043, "6ddfd3557db6643dc8a1f056315a3ea5e91e9f108e991ae006ac8948aa016794"),
        "log": EMPTY_LOG,
    },
}
METHODS = {
    "inspector": ["testObjectAddPropertyButtonAndPickerSearch", "testDocumentSourceSearchPresentation",
                  "testSourceChipOpensAndClosesInspector", "testDocumentSourceSearchEmptyAndClear",
                  "testInspectorShowsIndexedRelatedDocument"],
    "inspector-search": ["testInspectorEmbeddedSearchOpenReturnAndDocumentLink"],
}


def select(scope, lane):
    frontier.require(lane in LANES, "Exact original Inspector lane required")
    selectors = ["AnytypeComprehensiveAcceptanceUITests/" + name for name in METHODS[lane]]
    all_selectors = {"AnytypeComprehensiveAcceptanceUITests/" + name
                     for names in METHODS.values() for name in names}
    retained = {name for name, row in scope["routes"].items() if row.get("lane") == "inspector"}
    frontier.require(len(all_selectors) == 6 and retained == all_selectors,
                     "The separate Inspector scope must cover all six retained declarations")
    return {"startupLane": lane, "suite": "AnytypeComprehensiveAcceptanceUITests",
            "preparation": "SimulatorAcceptancePreparationTests/prepareRealUIFixture",
            "preparationEnvironment": {"PINKHA_SIMULATOR_ACCEPTANCE_PREPARATION": "1",
                                       "PINKHA_SIMULATOR_UI_DISPOSABLE": "1"},
            "fixture": "pinkha-simulator-ui27-fixture.json", "selectors": selectors,
            "supportedAppLanguages": ["en"], "nativePostflight": None, "status": "NOT_RUN"}


def validate_lane(scope, lane, wave):
    selected = select(scope, lane)
    original = wave.LANES[lane]
    frontier.require(selected["selectors"] == [original["suite"] + "/" + n for n in original["methods"]]
                     and selected["preparation"] == original["preparation"]
                     and selected["preparationEnvironment"] == original["preparation_environment"]
                     and selected["fixture"] == original["fixture"],
                     "Current Inspector must keep every original method, preparation and fixture")
    return selected


def verify_tool(api, source, commit):
    path = Path(__file__)
    raw = api.raw(path)
    api.require(raw == api.git(source, "show", commit + ":" + frontier.PREFIX + "inspector.py"),
                "Inspector execution differs from its immutable tool source")
    return {"profile": PROFILE, "bytes": len(raw), "sha256": api.sha(raw),
            "baseSourceMapSHA256": frontier.MAP_SHA, "originalMethods": METHODS,
            "additionalMethodCount": 6, "sourceBinding": [frontier.APP, frontier.UI]}


def original_source(api, source, path, output):
    raw = api.tracked_bytes(source, frontier.APP, path)
    api.require((len(raw), api.sha(raw)) == SOURCE_PINS[path], "Original runtime helper/input changed: " + path)
    api.write_bytes(output / path, raw)
    return raw


def read_original_slices(api, root):
    api.require(root is not None and root.is_absolute() and root.is_dir() and root.resolve() == root,
                "Actual unaliased recovered original native-input directory required")
    refs = []
    def read(path, expected):
        api.require(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root),
                    "Recovered original input is absent or aliased")
        raw = api.raw(path)
        api.require((len(raw), api.sha(raw)) == expected, "Original current49d bytes changed: " + str(path))
        refs.append({"path": str(path), "bytes": len(raw), "sha256": api.sha(raw)})
        return raw
    recovery = api.decode(read(root / "CANONICAL-READBACK.json", RECOVERY_PIN))
    api.require(recovery.get("nativeExecuted") is False and recovery.get("appAcceptance") is False,
                "Original recovery must not be represented as runtime acceptance")
    names = {"receipt": "receipt.original.json", "command": "bind.command.original.json", "log": "bind.original.log"}
    slices = {}
    for kind, expected in SLICE_PINS.items():
        values = {name: read(root / "originals" / ("native-" + kind) / filename, expected[name])
                  for name, filename in names.items()}
        slices[kind] = dict(values, expectedReceiptSHA256=expected["receipt"][1],
                           expectedCommandSHA256=expected["command"][1])
    return slices, refs


def validate_compiled_identity_inputs(api, admission, producer_proof, before, after, result, proof):
    """Join to the complete source check already performed by original admit_build."""
    require = api.require
    row = admission["builds"]["app"]
    require(producer_proof["processSHA256"] == row["process"]["sha256"]
            and producer_proof["resultSHA256"] == row["result"]["sha256"]
            and producer_proof["terminalCode"] == 0
            and producer_proof["source"]["commit"] == frontier.APP,
            "Actual admitted App producer proof required before Inspector runtime qualification")
    require(result["source"] == frontier.APP and result.get("exit") == 0 and result.get("stopReason") is None
            and result["sourceInventoryMatched"] is True
            and result["sourceInventoryBeforeSHA"] == row["sourceBefore"]["sha256"]
            and result["sourceInventoryAfterSHA"] == row["sourceAfter"]["sha256"],
            "Actual App producer did not bind these complete source captures")
    entries = before["entries"]
    require(before["schema"] == after["schema"] == "pinkha-v3-tracked-source-inventory-v1"
            and before["source"] == after["source"] == frontier.APP
            and entries == after["entries"] and before["bytes"] == after["bytes"]
            and before["count"] == after["count"] == len(entries) == len({r["path"] for r in entries})
                == producer_proof["source"]["managedFiles"] == result["sourceInventoryFiles"]
            and api.sha(json.dumps(entries, sort_keys=True).encode()) == producer_proof["source"]["entriesSHA256"],
            "Original complete source admission and actual compile boundaries differ")
    captured = {r["path"]: r for r in entries}
    for path in (RUNTIME, MANIFEST, BRIDGE):
        require(path in captured and (captured[path]["size"], captured[path]["sha256"]) == SOURCE_PINS[path],
                "Actual App producer did not capture the exact current runtime identity input: " + path)
    heart_row = admission["dependencies"]["heart"]
    heart_before, heart_after = (api.decode(api.pinned(heart_row[name])) for name in ("before", "after"))
    require(heart_before == heart_after and heart_before, "Actual compiled Heart inputs changed")
    for kind, identifier in (("device", "ios-arm64"), ("simulator", "ios-arm64-simulator")):
        native = proof["slices"][kind]
        require(heart_before.get(identifier + "/Lib.framework/Lib") ==
                {"bytes": native["binaryBytes"], "sha256": native["binarySHA256"]},
                "Actual App compiler input differs from the original qualified native slice")


def bind_runtime(api, consumer, original_root, dependency_proof):
    source, admission = consumer.source, consumer.admission
    output = consumer.root / "evidence/inspector-runtime"
    originals = output / "original-sources"
    module = types.ModuleType("pinkha_v3_original_current49d_runtime_identity")
    module.__file__ = str(originals / RUNTIME)
    exec(compile(original_source(api, source, RUNTIME, originals), module.__file__, "exec"), module.__dict__)
    manifest = original_source(api, source, MANIFEST, originals)
    bridge = original_source(api, source, BRIDGE, originals)
    slices, refs = read_original_slices(api, original_root)
    proof = module.qualify_application(manifest, "2026-11-28", bridge, slices)
    api.require(proof["status"] == "PASS_EXACT_CONSUMER_AND_ORIGINAL_LINKER_IDENTITIES_NOT_RUNTIME_ACCEPTANCE"
                and proof["nativeVersionExecutedByThisCheck"] is False and proof["applicationAcceptanceClaimed"] is False,
                "Original exact identity check must not claim native execution or App acceptance")
    row = admission["builds"]["app"]
    before, after, result = (api.decode(api.pinned(row[name])) for name in ("sourceBefore", "sourceAfter", "result"))
    producer_path = consumer.root / "evidence/app-producer-proof.json"
    producer_raw = api.raw(producer_path)
    producer_proof = api.decode(producer_raw)
    validate_compiled_identity_inputs(api, admission, producer_proof, before, after, result, proof)
    dependency_binding = api.bind_dependency_producer(dependency_proof, result)
    proof_raw = (json.dumps(proof, indent=2, sort_keys=True) + "\n").encode()
    api.write_bytes(output / "original-runtime-identity-result.json", proof_raw)
    runtime = {"identity": proof["identity"], "consumer": proof["consumer"],
               "producerRuntimeProofSHA256": api.sha(proof_raw), "nativeRuntimeExecutedByThisCheck": False}
    consumer.source_admission = {"commit": frontier.APP, "runtimeIdentity": runtime,
                                  "sourceStateSHA256": row["sourceBefore"]["sha256"]}
    consumer.shared_module.MANIFEST = SOURCE_PINS[MANIFEST][1]
    consumer.shared_module.VERSION = proof["identity"]["heartVersion"]
    refs += [row[key] for key in ("process", "result", "sourceBefore", "sourceAfter")]
    refs += list(admission["dependencies"]["heart"].values())
    binding = {"status": "PASS_ORIGINAL_CURRENT49D_IDENTITY_JOINED_TO_ADMITTED_APP_INPUTS_NOT_RUNTIME",
               "source": frontier.APP, "identity": runtime, "inputs": refs,
               "producerProof": {"path": str(producer_path), "bytes": len(producer_raw), "sha256": api.sha(producer_raw)},
               "dependencyProducerBinding": dependency_binding,
               "identityProofCapturedAfterBuildAdmission": True, "historicalBuildReceiptsModified": False,
               "nativeVersionExecuted": False, "liveRuntimeObserved": False}
    api.write(output / "current-producer-input-binding.json", binding)
    return binding


def original_observers(api, consumer, read):
    """Load unchanged process/code/AX predicates with recorded, bounded read commands."""
    counter = 0
    def check_output(argv, *, text, timeout):
        nonlocal counter
        api.require(text is True and isinstance(timeout, (int, float)) and 0 < timeout <= 30
                    and ((len(argv) == 8 and argv[:3] == ["ps", "-ww", "-p"])
                         or (len(argv) == 6 and argv[:3] == ["ps", "-ww", "-p"])
                         or (len(argv) == 6 and argv[:3] == ["xcrun", "simctl", "get_app_container"])),
                    "Only original bounded Inspector process/container reads are supported")
        counter += 1
        log, _ = consumer.command(argv, "inspector-original-query-" + str(counter), timeout)
        return api.raw(log, 16384).decode("utf-8")
    ns = dict(Path=Path, hashlib=hashlib, json=json, plistlib=plistlib, re=re,
              subprocess=types.SimpleNamespace(check_output=check_output))
    helper = original_source(api, consumer.source, HEART_HELPER, consumer.root / "inspector-originals")
    frontier.declarations(helper, ["digest", "contains"], ns, "original-heart-byte-readers")
    frontier.declarations(read(frontier.UI27), ["write", "read_process_identity", "code_carriers",
        "mapped_app_code", "verify_ui_process_continuity", "installed_runtime_source"], ns,
        "original-inspector-process-code-and-AX-validators")
    consumer.helpers["run_ui27"] = types.SimpleNamespace(**{**vars(consumer.helpers["run_ui27"]), **ns})
    hooks = dict(Path=Path, re=re, datetime=datetime, timezone=timezone, require=api.require)
    frontier.declarations(read(frontier.TORAH), ["_combined_runtime_source", "_prelaunch_inspector", "_continuity"],
                          hooks, "original-combined-inspector-prelaunch-and-continuity")
    return types.SimpleNamespace(prelaunch=hooks["_prelaunch_inspector"], continuity=hooks["_continuity"])
