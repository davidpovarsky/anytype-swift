"""Read the separate current NativeUI compiler's original products and evidence.

This reader launches no process and never opens a producer's historical path.
Every producer reference is resolved through the authenticated custody map.
Current Application, compiler and control sources remain separate identities.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path, PurePosixPath
import plistlib
import re
import shlex
import stat
import types

MIB = 1024 ** 2
GIB = 1024 ** 3
TARGET = "PinkhaAnyNativeUITests"
PREFIX = "Tools/PinkhaHostedNativeUI/"
CONTROL_NAMES = {PREFIX + name for name in (
    "run.py", "native_ui_context.py", "native_ui_build.py", "native_ui_build_contract.json")}
# Exact whole producer sources, independently read from their primary Git blobs.
COMPILER_PINS = {'Tools/PinkhaHostedNativeUI/native_ui_build.py': {'bytes': 38917, 'sha256': '8ee92de43c0aed294a0ffdcb7c63a6bcde3a04edd413e59740ab9e6e43053a5f', 'gitBlob': '1ed3cc801c6069aa471be6cda1f7ac8ee622ce21'}, 'Tools/PinkhaHostedNativeUI/native_ui_build_contract.json': {'bytes': 40135, 'sha256': '54d3c817703a1c9c21b3911d2f6a61a4d225d1bc2426e70c5f3e3c79e352f03d', 'gitBlob': '28a7693fa70447ac746c12530a9133ac57c833a3'}, 'Tools/PinkhaHostedNativeUI/native_ui_context.py': {'bytes': 20200, 'sha256': '2ad16461ee2aa61749e0be7b3ed549b0133c1a8857667b1fbf20abe50ceda3d9', 'gitBlob': 'f7b22d8f39546c9a047592ba8ed102702e5fe3e0'}, 'Tools/PinkhaHostedNativeUI/run.py': {'bytes': 18894, 'sha256': 'f04c1a0976783b1913df6cf53e4b9f03e05b623a800a03fb35c4bd085de2144e', 'gitBlob': '11fae5eaa25f68eb9a4ae72eec227e219f7e14c4'}}
ORIGINAL_HELPER = {
    "path": "Tools/PinkhaDualEngineRuntime/hosted_shared_build/native23_build.py",
    "bytes": 31104, "sha256": "9d6d8410507955d340ffc7c6fceb52477965ec8ec380255dce7d936b30fb643d",
    "gitBlob": "86759eea4e6500b79fa726e6d501e3af899d3c78"}
RESOURCE_POLICY = {
    "concurrentGrowthAllowanceBytes": 512 * MIB, "emergencyFloorBytes": 2 * GIB,
    "jobs": 4, "phaseGrowthAllowanceBytes": 512 * MIB, "phaseTimeoutSeconds": 1200}
STATUS = "PASS_ORIGINAL_NATIVE_UI_RUNNER_BUILD_NOT_RUNTIME_ACCEPTANCE"
SCHEMA = "pinkha-hosted-application-native-ui-compiler-v1"
PRODUCT_PREFIX = "native-ui/derived/Build/Products"
APPLICATION_TOOLCHAIN = {'developerDir': '/Applications/Xcode_27.2.app/Contents/Developer', 'xcodeVersion': 'Xcode 27.2\nBuild version 27B52', 'swiftVersion': 'swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n', 'swiftCompilerVersion': 'swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n', 'sdkSelector': 'iphonesimulator'}


def require(value, message):
    if not value:
        raise ValueError(message)


def identity(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def relative(value):
    require(isinstance(value, str) and value and "\\" not in value, "Literal relative path required")
    path = PurePosixPath(value)
    require(not path.is_absolute() and path.as_posix() == value
            and all(part not in ("", ".", "..") for part in value.split("/")),
            "A current NativeUI path escaped its declared root")
    return value


def absolute(value):
    require(isinstance(value, str) and "\\" not in value, "Literal original POSIX path required")
    path = PurePosixPath(value)
    require(path.is_absolute() and path.as_posix() == value
            and all(part not in ("", ".", "..") for part in value.split("/")[1:]),
            "Noncanonical original NativeUI path")
    return path


def ref(value):
    require(isinstance(value, dict) and set(value) == {"path", "bytes", "sha256"}
            and type(value["bytes"]) is int and 0 <= value["bytes"] <= 2 * GIB
            and isinstance(value["sha256"], str)
            and re.fullmatch(r"[0-9a-f]{64}", value["sha256"]),
            "Closed bounded whole original reference required")
    absolute(value["path"])
    return value


def source_identity(value):
    require(isinstance(value, dict) and set(value) == {"commit", "tree"}
            and all(isinstance(value[key], str) and re.fullmatch(r"[0-9a-f]{40}", value[key])
                    for key in ("commit", "tree")), "Exact source commit and tree required")
    return value


def same_ref(actual, expected_path, metadata):
    ref(actual)
    require(actual["path"] == str(expected_path)
            and {key: actual[key] for key in ("bytes", "sha256")} ==
                {key: metadata[key] for key in ("bytes", "sha256")},
            "Original path/content role differs")


def by_path(custody, name):
    name = str(absolute(str(name)))
    row = custody.entries.get(name)
    require(row is not None, "A required literal original was not retained: " + name)
    return {"path": name, "bytes": row["bytes"], "sha256": row["sha256"]}


def frozen_file(fixture, name, pin, current, pulse):
    name = relative(name)
    path = current["base"].physical(Path(fixture) / name)
    raw = current["base"].stable_read(path, pin, pulse, 16 * MIB)
    observed = identity(raw)
    require(all(observed[key] == pin[key] for key in ("bytes", "sha256")),
            "Whole current fixture source differs: " + name)
    if "gitBlob" in pin:
        require(observed["gitBlob"] == pin["gitBlob"], "Primary Git source identity differs: " + name)
    return path, raw


def original_helper(fixture, current, pulse):
    path, raw = frozen_file(fixture, ORIGINAL_HELPER["path"], ORIGINAL_HELPER, current, pulse)
    text = raw.decode("utf-8")
    names = {"require", "sha", "regular", "ref", "source_rows", "original_functions",
             "original_argv", "descriptor_proof"}
    nodes = [n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name in names]
    require(len(nodes) == len(names) and {n.name for n in nodes} == names,
            "Exact original pure compiler evidence functions are required")
    scope = {"Path": Path, "PurePosixPath": PurePosixPath, "hashlib": hashlib, "ast": ast,
             "plistlib": plistlib, "TARGET": TARGET, "__name__": "qualified_native_ui_reader_originals"}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), "exec"), scope)
    proof = [{"name": n.name, "bytes": len(ast.get_source_segment(text, n).encode()),
              "sha256": hashlib.sha256(ast.get_source_segment(text, n).encode()).hexdigest()}
             for n in nodes]
    return types.SimpleNamespace(**scope), proof


def compiled_controls(custody, record, output):
    require(set(COMPILER_PINS) == CONTROL_NAMES, "Reviewed current NativeUI compiler pins are not frozen")
    require(set(record["compilerControls"]) == CONTROL_NAMES
            and record["compilerControlMap"] == record["controlInputsBefore"],
            "Exact complete producer-control roles are mandatory")
    before = custody.json(ref(record["controlInputsBefore"]), 16 * MIB)
    require(before == custody.json(ref(record["controlInputsAfter"]), 16 * MIB),
            "Executed compiler controls or their metadata changed")
    originals = custody.json(ref(record["originalControlSources"]), 16 * MIB)
    require(set(originals) == set(before) and CONTROL_NAMES <= set(before) and len(before) <= 512,
            "Complete executing controls and their retained whole originals are required")
    control_root = absolute(record["helper"]["path"])
    for _ in PurePosixPath(PREFIX + "native_ui_build.py").parts:
        control_root = control_root.parent
    for name, pin in before.items():
        relative(name)
        original = originals[name]
        require(set(original) == {"original", "retained", "gitBlob"}
                and original["gitBlob"] == pin["gitBlob"], "Control source-copy binding differs")
        same_ref(original["original"], control_root / name, pin)
        copied = custody.read(ref(original["retained"]), 16 * MIB)
        require(identity(copied) == {key: pin[key] for key in ("bytes", "sha256", "gitBlob")},
                "Whole retained executing control differs: " + name)
        if name in CONTROL_NAMES:
            require({key: pin[key] for key in ("bytes", "sha256", "gitBlob")} == COMPILER_PINS[name],
                    "Unreviewed NativeUI compiler implementation")
            require(record["compilerControls"][name] == original["original"],
                    "Producer compiler-control reference differs from its actual original")
    for key, name in (("contract", "native_ui_build_contract.json"), ("helper", "native_ui_build.py"),
                      ("owner", "run.py")):
        require(record[key] == record["compilerControls"][PREFIX + name],
                "Producer helper/contract/owner is not the reviewed current controller")
    contract = json.loads(custody.read(record["contract"], 2 * MIB))
    require(contract["schema"] == "pinkha-current-application-native-ui-compiler-contract-v1"
            and contract["resourcePolicy"] == record["resourcePolicy"] == RESOURCE_POLICY
            and contract["target"] == TARGET and len(contract["sourcePathPins"]) == 28
            and len(contract["swiftSources"]) == 2
            and len(contract["declaredOriginalLaunchMethods"]) == 27
            and len(contract["declaredOriginalHistoryMethods"]) == 1
            and contract["declaredOriginalLaunchMethods"][-1] == "testNativeBookmarkCancelCreateEditOpenAndColdReopen"
            and contract["runtimeAdmission"] is False and contract["testsExecuted"] == 0,
            "Current two-source compiler contract or original phase policy differs")
    witnesses = {row["path"]: row for row in contract["sourceReview"]["physicalCurrentSourceWitnesses"]}
    require(len(witnesses) == len(contract["sourceReview"]["physicalCurrentSourceWitnesses"]) == 32,
            "Thirty fixture and two original supervision witnesses are required")
    require(set(record["originalSupervisionInputs"]) == {"originalLifecycle", "originalSupervisor"},
            "Both original supervision roles must be explicit")
    for role in ("originalLifecycle", "originalSupervisor"):
        name = contract[role]["path"]
        expected = witnesses[name]
        require(expected["sha256"] == contract[role]["sha256"]
                and {key: before[name][key] for key in ("bytes", "sha256", "gitBlob")} ==
                    {key: expected[key] for key in ("bytes", "sha256", "gitBlob")}
                and record["originalSupervisionInputs"][role] == originals[name]["original"],
                "The actual executing original supervision control differs")
    application_input = custody.json(ref(record["applicationInputContract"]), 16 * MIB)
    owner_input = application_input["controls"]["owner"]
    actual_name = relative(owner_input["repositoryPath"])
    actual_pin = before[actual_name]
    historical_pin = witnesses[contract["originalLifecycle"]["path"]]
    require({key: actual_pin[key] for key in ("bytes", "sha256", "gitBlob")} ==
                {key: historical_pin[key] for key in ("bytes", "sha256", "gitBlob")}
            and record["actualLifecycleModule"] == originals[actual_name]["original"]
            and owner_input["path"] == record["actualLifecycleModule"]["path"]
            and all(owner_input[key] == actual_pin[key] for key in ("bytes", "sha256", "gitBlob")),
            "The separately retained actual owner must be the exact original73bb body")
    same_ref(record["actualLifecycleModule"], control_root / actual_name, actual_pin)
    return contract, before


def application_join(custody, record, current):
    app = current["receipt"]
    origin = record["applicationOriginals"]
    require(set(origin) == {"receipt", "sourceCommit", "sourceTree", "sdkRevision", "workflowRun",
                            "workflowAttempt", "productsInventory", "productsArchive", "stageCopies", "admissionProof"},
            "Complete explicit Application origin required")
    expected = {"receipt": current["contract"]["app"]["receipt"],
                **{key: app[key] for key in ("sourceCommit", "sourceTree", "sdkRevision", "workflowRun",
                                             "workflowAttempt", "productsInventory", "productsArchive")},
                "stageCopies": current["applicationState"]["stageCopies"]}
    require(all(origin[key] == value for key, value in expected.items()),
            "The NativeUI runner belongs to another Application or SDK origin")
    require(custody.json(ref(origin["receipt"]), 16 * MIB) == app,
            "Literal parent Application receipt was changed")
    proof = custody.json(ref(origin["admissionProof"]), 32 * MIB)
    current_proof = current["proof"]
    require(proof["schema"] == current_proof["schema"]
            and proof["status"] == current_proof["status"]
            and proof["admissionPurpose"] == "native-ui-compiler-input"
            and proof["componentScope"] == {"lanes": [], "laneScope": {},
                                          "methods": 0, "cases": 0}
            and proof["nativeUIProductAdmitted"] is False
            and proof["testsExecutedNow"] == 0 and proof["companionAccepted"] is False,
            "The compiler's parent admission must have the separate zero-method input purpose")
    same_keys = ("appOrigin", "sourceCommit", "sourceTree", "moduleTrees", "sourceMode",
                 "applicationResolution", "stageCopies", "toolchain", "compilerInputs", "nativeAndGenerated",
                 "sdk", "productsInventory", "legacySameJobBuild16Claimed",
                 "legacy9bReceiptClaimed", "historicalMain56Claimed", "sourceAndReceiptJSONRewritten",
                 "fullCThroughFOrT2ThroughT6Accepted")
    require(all(proof[key] == current_proof[key] for key in same_keys),
            "The NativeUI compiler did not admit the same original App products and sources")
    require(current_proof["compilerInputs"]["native"]["requiredSources"] == 64
            and current_proof["compilerInputs"]["ui"]["requiredSources"] == 10,
            "The original complete Application compiler input counts differ")
    original_products = custody.json(ref(record["originalApplicationProductsBefore"]), 64 * MIB)
    require(original_products == custody.json(ref(record["originalApplicationProductsAfter"]), 64 * MIB)
            and set(original_products) == set(current["built"]) == {"app-derived", "ui-derived"},
            "Whole original Application product families were changed or omitted")
    for role, row in original_products.items():
        selected = current["built"][role]
        require(row["entries"] == selected["inventory"]
                and row["originalProductsPath"] == selected["originalProductsPath"]
                and row["descriptorRelativePath"] == selected["descriptorRelativePath"]
                and row["rootMode"] == selected["rootMode"],
                "Original Application product inventory/descriptor/mode differs")
        absolute(row["materializedProductsPath"])
        require(current["owner"].inventory(selected["products"]) == selected["inventory"],
                "Current original Application products changed during NativeUI admission")
    return origin


def original_query(custody, row, output, label, argv, timeout, source_root):
    """Join the original73bb query result and its pre-observation exit."""
    directory = output.parent / "evidence/owned-queries" / label
    command = row["command"]
    require(command == custody.json(by_path(custody, directory / "result.json"))
            and command["argv"] == argv and command["cwd"] == str(source_root)
            and command["timeoutSeconds"] == timeout
            and command["status"] == command["commandStatus"] == "PASS_COMMAND"
            and command["exitCode"] == 0 and not command["cleanupErrors"] and not command["termination"]
            and command["ownedGroupObservationStatus"] == "ABSENT_ESRCH"
            and command["ownedGroupPresentAfterExit"] is False
            and type(command["pid"]) is int and command["pid"] > 1 and command["pgid"] == command["pid"]
            and command["freeBytesBefore"] >= 2 * GIB and command["minimumFreeBytes"] >= 2 * GIB
            and not command.get("spawnError") and not command.get("interruption"),
            "Actual original toolchain query did not pass with its own group positively closed")
    exit_ref = by_path(custody, directory / "process-exit.json")
    require(ref(command["processExitReceipt"]) == exit_ref,
            "The original toolchain process-exit identity differs")
    removed = {"processExitReceipt", "ownedGroupPresentAfterExit", "ownedGroupObservationStatus",
               "ownedGroupObservations"}
    expected_exit = {key: value for key, value in command.items() if key not in removed}
    expected_exit["status"] = "EXIT_RECORDED_PENDING_GROUP_OBSERVATION"
    require(custody.json(exit_ref) == expected_exit,
            "The literal original query exit receipt was rewritten")
    log_ref = by_path(custody, directory / "original.log")
    require(ref(row["log"]) == log_ref
            and command["logBytes"] == log_ref["bytes"]
            and command["logSHA256"] == log_ref["sha256"],
            "The original toolchain query log differs")
    return custody.read(log_ref, 16 * MIB)


def toolchain_join(custody, record, current, output, source_root):
    require(ref(record["toolchain"])["path"] == str(output.parent / "evidence/actual-toolchain.json"),
            "The exact original current compiler toolchain role is required")
    evidence = custody.json(record["toolchain"], 16 * MIB)
    query_argv = {
        "xcode": ["xcodebuild", "-version"], "swift": ["swift", "--version"],
        "sdk": ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-build-version"],
        "swiftc": ["xcrun", "swiftc", "--version"],
        **{"tool-" + name: ["xcrun", "--find", name] for name in ("xcodebuild", "swift", "swiftc")},
        "sdk-path": ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"],
        "sdk-version": ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"],
    }
    require(set(evidence) == set(query_argv) | {"producerSDK", "selectedToolchain", "runtime"},
            "The complete actual compiler and physical toolchain evidence is required")
    raw = {role: original_query(custody, evidence[role], output, "toolchain-" + role,
                               argv, 60, source_root).decode("utf-8") for role, argv in query_argv.items()}
    producer = current["applicationState"]["toolchain"]["observation"]
    selected = evidence["selectedToolchain"]
    require(raw["xcode"].strip() == current["receipt"]["toolchain"]["xcode"] == producer["xcode"] == APPLICATION_TOOLCHAIN["xcodeVersion"]
            and raw["swift"] == raw["swiftc"] == current["receipt"]["toolchain"]["swift"]
                == producer["swift"] == producer["swiftc"] == APPLICATION_TOOLCHAIN["swiftVersion"],
            "The current NativeUI compiler and original Application must both use actual Xcode27.2/Swift6.4.2")
    require(set(selected) == {"schema", "applicationOriginal", "developerDir", "physicalDeveloperDir",
                "parentDeveloperDir", "childDeveloperDir", "tools", "sdk", "xcodeAliasesCreated", "historicalTypecheckRecredited"}
            and selected["schema"] == "pinkha-current-product-toolchain-identity-v1"
            and selected["applicationOriginal"] == current["applicationState"]["toolchain"]["reference"]
                == current["receipt"]["currentToolchain"]
            and selected["developerDir"] == selected["parentDeveloperDir"] == selected["childDeveloperDir"]
                == APPLICATION_TOOLCHAIN["developerDir"]
            and selected["physicalDeveloperDir"] == producer["physicalDeveloperDir"]
            and selected["xcodeAliasesCreated"] is selected["historicalTypecheckRecredited"] is False,
            "Original NativeUI parent/child/physical compiler provenance differs")
    developer, physical = absolute(selected["developerDir"]), absolute(selected["physicalDeveloperDir"])
    suffixes = {"xcodebuild": "usr/bin/xcodebuild", "swift": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swift",
                "swiftc": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc"}
    require(set(selected["tools"]) == set(suffixes), "All three original physical compiler-tool witnesses required")
    metadata_fields = {"st_dev", "st_ino", "st_size", "st_mode", "st_uid", "st_gid", "st_nlink", "st_mtime_ns", "st_ctime_ns"}
    for name, suffix in suffixes.items():
        tool = selected["tools"][name]
        require(set(tool) == {"xcrunPath", "selectedPath", "physicalPath", "metadata"}
                and tool["xcrunPath"] == raw["tool-" + name].strip()
                and tool["selectedPath"] == str(developer / suffix)
                and tool["physicalPath"] == producer["tools"][name]["physicalPath"]
                and absolute(tool["physicalPath"]).is_relative_to(physical),
                "Actual NativeUI selected tool path differs from the App")
        absolute(tool["xcrunPath"])
        metadata = tool["metadata"]
        require(set(metadata) == metadata_fields and all(isinstance(value, str) and re.fullmatch(r"[0-9]+", value)
                for value in metadata.values()) and stat.S_ISREG(int(metadata["st_mode"]))
                and int(metadata["st_mode"]) & 0o111 and int(metadata["st_ino"]) > 0
                and int(metadata["st_size"]) > 0 and int(metadata["st_nlink"]) > 0,
                "Whole original current tool metadata differs")
    sdk = selected["sdk"]
    require(set(sdk) == {"selector", "path", "physicalPath", "version", "buildVersion"}
            and sdk["selector"] == "iphonesimulator" and sdk["path"] == raw["sdk-path"].strip()
            and sdk["version"] == raw["sdk-version"].strip() == producer["sdk"]["version"]
            and sdk["buildVersion"] == raw["sdk"].strip() == producer["sdk"]["buildVersion"]
            and sdk["physicalPath"] == producer["sdk"]["physicalPath"]
            and absolute(sdk["physicalPath"]).is_relative_to(physical),
            "Actual NativeUI SDK physical/version/build identities differ from the App")
    absolute(sdk["path"])
    info = plistlib.loads((current["app"] / "Info.plist").read_bytes())
    require(evidence["producerSDK"] == {key: info[key] for key in ("DTXcodeBuild", "DTSDKName", "DTSDKBuild")}
            and info["DTXcodeBuild"] == "27B52" and info["DTSDKName"] == "iphonesimulator" + sdk["version"]
            and raw["sdk"].strip() == info["DTSDKBuild"],
            "The genuine App and current NativeUI compiler SDK build differ")
    runtime = evidence["runtime"]
    inventory = json.loads(original_query(custody, runtime, output, "runtime-inventory",
                            ["xcrun", "simctl", "list", "--json"], 120, source_root))
    request = custody.json(ref(record["request"]), 16 * MIB)
    plan = request["runtime"]
    selected_runtime = runtime["selected"]
    require(request["toolchain"] == APPLICATION_TOOLCHAIN
            and request["appSource"] == record["compilerSource"]
            and plan["buildBinding"] == "ACTUAL_PRECREATION_ORIGINAL_INVENTORY"
            and selected_runtime["identifier"] == plan["identifier"]
            and selected_runtime["version"] == plan["version"] == "27.0" and selected_runtime["isAvailable"] is True
            and isinstance(selected_runtime["buildversion"], str) and selected_runtime["buildversion"]
            and (plan["build"] is None or plan["build"] == selected_runtime["buildversion"])
            and [row for row in inventory["runtimes"] if row.get("identifier") == plan["identifier"]] == [selected_runtime]
            and runtime["devicesCreated"] == runtime["devicesBooted"] == 0 and runtime["runtimeAccepted"] is False,
            "The original runtime inventory must bind one actual available build without runtime credit")
    return {"original": record["toolchain"], "xcode": raw["xcode"], "swift": raw["swift"],
            "producerSDK": evidence["producerSDK"], "selectedToolchain": selected, "runtime": selected_runtime,
            "originalQueriesClosed": 10, "runtimeAcceptance": False}


def source_join(custody, record, current, fixture, helper, contract, output, pulse):
    before = custody.json(ref(record["sourceBefore"]), 32 * MIB)
    require(before == custody.json(ref(record["sourceAfter"]), 32 * MIB) == current["before"]
            and before["status"] == ""
            and {"commit": before["commit"], "tree": before["tree"]} == record["compilerSource"],
            "The complete committed fixture source census differs from the admitted Application")
    source_rows = helper.source_rows(Path(fixture), contract)
    originals = custody.json(ref(record["sourceInputOriginals"]), 16 * MIB)
    require(set(originals) == set(source_rows) and len(source_rows) == 30,
            "All thirty current compiler fixture-source witnesses must be retained")
    witnesses = {row["path"]: row for row in contract["sourceReview"]["physicalCurrentSourceWitnesses"]}
    supervision = {contract[role]["path"] for role in ("originalLifecycle", "originalSupervisor")}
    require(set(source_rows).isdisjoint(supervision) and set(source_rows) | supervision == set(witnesses)
            and all(source_rows[name] == {key: witnesses[name][key] for key in ("bytes", "sha256")}
                    for name in source_rows), "The thirty fixture and two control roles must remain distinct")
    source_root = absolute(record["compiler"]["cwd"])
    for name, row in source_rows.items():
        pulse("native-ui-source-original:" + name)
        original = originals[name]
        require(set(original) == {"original", "retained"}, "Source copy shape differs")
        same_ref(original["original"], source_root / relative(name), row)
        raw = custody.read(ref(original["retained"]), 16 * MIB)
        _, actual = frozen_file(fixture, name, row, current, pulse)
        require(raw == actual, "Original compiler source copy differs from the current fixture")
        if name in before["files"]:
            require(before["files"][name] == row, "Application source membership differs")
    item = contract["originalProjection"]
    path, raw = frozen_file(fixture, item["path"], source_rows[item["path"]], current, pulse)
    projection = types.ModuleType("qualified_current_native_ui_projection")
    projection.__file__ = str(path)
    exec(compile(raw, str(path), "exec"), projection.__dict__)
    require(projection.PROJECT_NAME == contract["projectName"] and projection.SCHEME_NAME == contract["scheme"]
            and projection.TARGET == TARGET, "Original projection target changed")
    project, transform = projection.project_bytes(
        (Path(fixture) / "NativeApp/AnyNative.xcodeproj/project.pbxproj").read_bytes())
    scheme = projection.scheme_bytes(
        (Path(fixture) / "NativeApp/AnyNative.xcodeproj/xcshareddata/xcschemes/PinkhaAnyNativeApp.xcscheme").read_bytes())
    generated_files = {
        contract["projectName"] + "/project.pbxproj": project,
        contract["projectName"] + "/xcshareddata/xcschemes/" + contract["scheme"] + ".xcscheme": scheme,
        **{"UITests/" + Path(name).name: (Path(fixture) / name).read_bytes()
           for name in contract["swiftSources"]}}
    generated = custody.json(ref(record["generatedInputsBefore"]), 16 * MIB)
    require(generated == custody.json(ref(record["generatedInputsAfter"]), 16 * MIB),
            "Original project/scheme/Swift input inventory changed during compilation")
    directories = set()
    for name in generated_files:
        parent = PurePosixPath(name).parent
        while str(parent) != ".":
            directories.add(str(parent)); parent = parent.parent
    require(set(generated) == set(generated_files) | directories,
            "Generated NativeUI tree has missing or extra members")
    for name, row in generated.items():
        require(type(row["mode"]) is int and not row["mode"] & 0o7000,
                "Invalid generated input mode")
        if name in generated_files:
            data = generated_files[name]
            require(row["kind"] == "file" and {key: row[key] for key in ("bytes", "sha256")} ==
                    {key: identity(data)[key] for key in ("bytes", "sha256")},
                    "Exact original project/scheme/Swift projection differs")
            original = by_path(custody, output / "source" / name)
            require(custody.read(original, 16 * MIB) == data, "Retained generated source copy differs")
        else:
            require(row["kind"] == "directory", "Generated input hierarchy differs")
    proof = custody.json(by_path(custody, output / "evidence/projection.json"), 16 * MIB)
    same_ref(proof["originalGenerator"], source_root / item["path"], source_rows[item["path"]])
    require(proof["exactOriginalProjectProjection"] == transform
            and proof["originalSchemeSHA256"] == projection.SCHEME_SHA
            and proof["generatedSchemeSHA256"] == hashlib.sha256(scheme).hexdigest()
            and proof["sourceFiles"] == contract["swiftSources"]
            and proof["applicationBuildTargets"] == proof["targetDependencies"] == proof["packageReferences"] == 0
            and proof["testsExecuted"] == 0 and proof["runtimeAdmission"] is False,
            "Only the original complete two-source UI-only projection is admitted")
    return source_root, source_rows, generated


def declaration_join(original, actual, source_root, name):
    same_ref(original["source"], source_root / relative(name), actual["source"])
    require(set(original) == set(actual)
            and all(original[key] == actual[key] for key in actual if key != "source"),
            "Exact original declaration evidence differs")


def compiler_join(custody, record, contract, fixture, helper, source_root, output):
    phase = record["compiler"]
    result_ref = by_path(custody, output / "evidence/native23-ui/result.json")
    require(record["compilerResultOriginal"] == result_ref and phase == custody.json(result_ref)
            and phase["status"] == "PASS_BUILD_EXIT_0" and phase["exitCode"] == 0
            and phase["phase"] == "native23-ui" and phase["sourceCommit"] == record["compilerSource"]["commit"]
            and phase["ownedProcessGroup"] == "ABSENT_ESRCH" and not phase["cleanupErrors"]
            and not phase["termination"] and type(phase["pid"]) is int and phase["pid"] > 1
            and phase["pgid"] == phase["pid"] and phase["timeoutSeconds"] == 1200 and phase["jobs"] == 4
            and phase["minimumFreeBytes"] >= 2 * GIB and phase["freeBytesBefore"] >= 3 * GIB
            and phase["environment"] == {"DEVELOPER_DIR": "/Applications/Xcode_27.2.app/Contents/Developer",
                "PINKHA_ANY_NATIVE_ARTIFACT": "verified-unified-v1", "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1": "1"},
            "Original compiler command did not pass within its unchanged ownership/resource scope")
    exit_ref = by_path(custody, output / "evidence/native23-ui/process-exit.json")
    require(exit_ref["sha256"] == phase["processExitReceiptSHA256"], "Original compiler exit reference differs")
    exited = custody.json(exit_ref)
    require(exited == {key: value for key, value in phase.items() if key not in
                      ("ownedProcessGroup", "ownedGroupObservations", "processExitReceiptSHA256")},
            "Literal pre-observation compiler exit was rewritten")
    owned = record["ownedCompilerCustody"]
    require(owned["status"] == "ABSENT_ESRCH" and owned["pid"] == phase["pid"]
            and owned["observation"]["status"] == "ABSENT_ESRCH"
            and owned["observation"]["present"] is False
            and not owned["cleanupErrors"] and not owned["termination"],
            "Original third compiler group is not positively closed")
    argv, declaration = helper.original_argv(Path(fixture), Path(str(output)),
        Path(str(output / "source" / contract["projectName"])),
        types.SimpleNamespace(SCHEME_NAME=contract["scheme"]), contract)
    require(phase["argv"] == argv, "Exact original UI-only compiler argv changed")
    argv_original = custody.json(by_path(custody, output / "evidence/original-argv-declaration.json"))
    declaration_join(argv_original, declaration, source_root, contract["originalUIBuilder"]["path"])
    compiled = custody.json(ref(record["compilerProof"]), 16 * MIB)
    require(record["compilerProof"]["path"] == str(output / "evidence/compiler-inputs.json"),
            "Literal compiler proof role differs")
    log_ref = by_path(custody, output / "evidence/native23-ui/original.log")
    log = custody.read(log_ref, 64 * MIB)
    require(compiled["buildLog"] == log_ref and phase["logBytes"] == len(log)
            and phase["logSHA256"] == hashlib.sha256(log).hexdigest()
            and b"** TEST BUILD SUCCEEDED **" in log,
            "Whole actual compiler log is absent or differs")
    item = contract["originalCompilerProfile"]
    namespace = {"require": require, "Path": Path, "shlex": shlex}
    witness = helper.original_functions(Path(fixture) / item["path"], item["sha256"],
                                        item["extractedFunctions"], namespace)
    declaration_join(compiled["originalCompilerWitness"], witness, source_root, item["path"])
    require(compiled["schema"] == "pinkha-original-native23-swiftc-inputs-v1"
            and compiled["status"] == "PASS_EXACT_TWO_ORIGINAL_SWIFT_COMPILER_INPUTS_NOT_TEST_EXECUTION"
            and compiled["declaredLaunchMethods"] == contract["declaredOriginalLaunchMethods"]
            and compiled["declaredHistoryMethods"] == contract["declaredOriginalHistoryMethods"]
            and compiled["testsExecuted"] == 0 and compiled["runtimeAdmission"] is False
            and compiled["compiledMethodEnumerationExecuted"] is False,
            "Original compiler evidence must not claim runtime or method enumeration")
    expected = {str(output / "source/UITests" / Path(name).name): row
                for name, row in contract["swiftSources"].items()}
    require(compiled["compiledSources"] == expected and compiled["actualCompilerFileLists"],
            "Both complete current Swift sources must be actual compiler inputs")
    seen = set()
    log_local = custody.local(log_ref)
    read_log = types.SimpleNamespace(raw=lambda path, limit: log if path == log_local and len(log) <= limit else
                                    (_ for _ in ()).throw(ValueError("Unexpected compiler log input")),
                                    sha=lambda raw: hashlib.sha256(raw).hexdigest())
    for item in compiled["actualCompilerFileLists"]:
        original = absolute(item["originalPath"])
        require(original.is_relative_to(output / "derived/Build/Intermediates.noindex")
                and str(original) not in seen
                and absolute(item["retained"]["path"]).parent == output / "evidence/original-compiler-file-lists",
                "Retained actual FileList role escaped or is repeated")
        seen.add(str(original))
        data = custody.read(ref(item["retained"]), MIB)
        lines = [line.strip('"') for line in data.decode("utf-8").splitlines() if line]
        require(item["sourcePaths"] == lines and len(lines) == 2 and set(lines) == set(expected)
                and item["compilerInvocations"] ==
                    namespace["compiler_invocations"](read_log, log_local, Path(str(original))),
                "Actual swiftc did not consume precisely the two retained current source copies")
        for name in lines:
            pin = by_path(custody, name)
            require({key: pin[key] for key in ("bytes", "sha256")} == expected[name],
                    "Actual compiled source binding differs")
            custody.read(pin, 16 * MIB)
    return compiled


def products_join(custody, record, binding, current, fixture, helper, contract, source_root, output):
    products = current["base"].physical(binding["productsRoot"], True)
    inventory = custody.json(ref(record["productInventory"]), 32 * MIB)
    require(record["productsRoot"] == str(output / "derived/Build/Products")
            and record["productPrefix"] == binding["productPrefix"] == PRODUCT_PREFIX
            and record["productFamilyCount"] == 1 and record["productCompression"] == "gzip"
            and current["owner"].inventory(products) == inventory
            and stat.S_IMODE(products.stat().st_mode) == record["productsRootMode"],
            "Complete genuine third-compiler product content/modes/links differ")
    members = custody.json(ref(record["productArchiveMembers"]), 32 * MIB)
    require(members["prefix"] == PRODUCT_PREFIX and members["compression"] == "gzip"
            and members["rootMode"] == record["productsRootMode"]
            and members["archive"] == record["productsArchive"] == binding["productsArchive"]
            and members["wholeContentsVerified"] is True
            and members["productFamilyCount"] == 1 and members["applicationProductFamiliesPacked"] == 0,
            "The separate original one-family native product archive differs")
    custody.read(record["productsArchive"], 2 * GIB, keep=False)
    original = custody.json(ref(record["compiledDescriptor"]), 16 * MIB)
    actual = helper.descriptor_proof(Path(fixture), products, contract)
    require(set(original) == set(actual) and original["target"] == actual["target"] == TARGET
            and original["runtimeAppBindingAdded"] is actual["runtimeAppBindingAdded"] is False
            and original["compiledMethodEnumerationExecuted"] is actual["compiledMethodEnumerationExecuted"] is False,
            "Original compiled UI-only descriptor scope differs")
    original_products = output / "derived/Build/Products"
    def join_product(original_ref, actual_ref):
        local = Path(actual_ref["path"])
        require(local.is_relative_to(products), "Verified product escaped its current physical root")
        same_ref(original_ref, original_products / local.relative_to(products).as_posix(), actual_ref)
    join_product(original["descriptor"], actual["descriptor"])
    require(len(original["executables"]) == len(actual["executables"]) == 2,
            "Actual runner and test executable are required")
    for first, second in zip(original["executables"], actual["executables"]):
        join_product(first, second)
    for key in ("testHostPath", "testBundlePath"):
        local = Path(actual[key])
        require(local.is_relative_to(products)
                and original[key] == str(original_products / local.relative_to(products).as_posix()),
                "Original compiled runner/test-bundle role differs")
    declaration_join(original["originalProductPathHelper"], actual["originalProductPathHelper"],
                     source_root, contract["originalDescriptorHelper"]["path"])
    return {"root": str(products), "originalRoot": str(original_products), "inventory": inventory,
            "descriptorRelativePath": Path(actual["descriptor"]["path"]).relative_to(products).as_posix(),
            "descriptor": actual["descriptor"], "rootMode": record["productsRootMode"]}


def admit_current_native_ui(currentNativeUI, admittedApplication, fixtureRoot, pulse):
    """Admit only the complete current third compiler and its unmodified products."""
    binding, current = currentNativeUI, admittedApplication
    require(isinstance(binding, dict)
            and binding["schema"] == "pinkha-current-application-native-ui-product-input-v1"
            and binding["ready"] is True and binding["productPrefix"] == PRODUCT_PREFIX,
            "Current explicit NativeUI product binding required")
    compiler_source = source_identity(binding["compilerSource"])
    control_source = source_identity(binding["controlSource"])
    require(compiler_source == current["contract"]["app"]["source"]
            == {"commit": current["before"]["commit"], "tree": current["before"]["tree"]}
            and current["proof"]["sourceMode"] == "application-v1",
            "NativeUI compiler and the admitted current Application must share the exact source")
    pulse("current-native-ui-original-admission")
    custody = current["base"].Originals(binding, pulse)
    roles = binding["artifactOrigins"]
    require(set(roles) == {"nativeUIEvidence", "nativeUIProducts"}
            and len({str(row["artifactID"]) for row in roles.values()}) == 2,
            "Two distinct original NativeUI artifacts required")
    origins = {name: current["base"].artifact_origin(custody, row, control_source["commit"], allow_failure=False)
               for name, row in roles.items()}
    require(len({(row["runID"], row["attempt"]) for row in origins.values()}) == 1,
            "NativeUI evidence and products came from different runs")
    record = custody.json(ref(binding["receipt"]), 16 * MIB)
    require(record["schema"] == SCHEMA and record["status"] == STATUS
            and record["compilerSource"] == compiler_source and record["controlSource"] == control_source
            and record["workflowSourceCommit"] == control_source["commit"]
            and str(record["workflowRun"]) == origins["nativeUIEvidence"]["runID"]
            and record["workflowAttempt"] == origins["nativeUIEvidence"]["attempt"]
            and record["sourceUnchanged"] is True and record["originalApplicationInputsUnchanged"] is True
            and record["testsExecuted"] == record["applicationBuildTargetsInThisPhase"] ==
                record["nativeLibraryBuildsInThisPhase"] == 0
            and record["runtimeAdmission"] is False and record["releaseArchive"] is False
            and record["testFlightUploaded"] is False and record["bookmarkCombinedAppRuntimeAdmitted"] is False
            and record["legacySameJobBuild16Claimed"] is False
            and not record.get("firstFailure") and not record.get("finalizationErrors"),
            "Current third compiler is incomplete, failed, mismatched or claims unsupported runtime")
    for key in ("productInventory", "productsArchive", "compiledDescriptor", "compilerProof"):
        require(binding[key] == record[key], "Literal original NativeUI role binding differs: " + key)
    require(binding["applicationOriginals"] == record["applicationOriginals"],
            "NativeUI's explicit Application origin was changed")
    output = absolute(binding["receipt"]["path"]).parent.parent
    require(binding["receipt"]["path"] == str(output / "evidence/receipt.json") and output.name == "native-ui",
            "Literal current NativeUI output/evidence layout required")
    contract, controls = compiled_controls(custody, record, output)
    origin = application_join(custody, record, current)
    helper, declarations = original_helper(fixtureRoot, current, pulse)
    source_root, sources, generated = source_join(custody, record, current, fixtureRoot,
                                                  helper, contract, output, pulse)
    toolchain = toolchain_join(custody, record, current, output, source_root)
    compiler = compiler_join(custody, record, contract, fixtureRoot, helper, source_root, output)
    products = products_join(custody, record, binding, current, fixtureRoot, helper, contract, source_root, output)
    pulse("current-native-ui-original-admission-complete")
    return {"schema": "pinkha-current-application-native-ui-compiler-admission-v1",
            "status": "ADMITTED_ORIGINAL_CURRENT_NATIVE_UI_PRODUCTS_NO_RUNTIME_ACCEPTANCE",
            "receipt": binding["receipt"], "compilerSource": compiler_source, "controlSource": control_source,
            "artifactOrigins": origins, "applicationOriginals": origin, "compilerControls": record["compilerControls"],
            "originalPureHelper": ORIGINAL_HELPER, "originalPureDeclarations": declarations,
            "sourceBefore": record["sourceBefore"], "sourceAfter": record["sourceAfter"],
            "sourceWitnesses": len(sources), "originalSupervisionWitnesses": 2, "toolchain": toolchain,
            "producerInputCounts": {"native": 64, "stage1UI": 10, "native23UI": 2},
            "compiledLaunchMethodDeclarations": 27, "compiledHistoryMethodDeclarations": 1,
            "compilerProof": record["compilerProof"], "productInventory": record["productInventory"],
            "compiledDescriptor": record["compiledDescriptor"], "products": products,
            "ownedCompilerGroupClosed": True, "unobservedDescendantClosureClaimed": False,
            "historicalProducerPathsOpened": False, "originalJSONRewritten": False,
            "compiledMethodEnumerationExecuted": False, "testsExecuted": 0, "runtimeAcceptance": False,
            "bookmarkCombinedAppRuntimeAdmitted": False}
