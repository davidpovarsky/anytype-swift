#!/usr/bin/env python3
"""Current admission for the original NativeApp runner and explicit added scopes.

The original project generator, descriptor binder, enumeration and result parser
are loaded unchanged from the admitted App. General custody/resource/source
checks come from the separate V3 Stage1 adapter. Historical mains are not run.
"""
from pathlib import Path
import ast
import copy
import hashlib
import json
import os
import plistlib
import re
import stat
import sys
import time
import types

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "PinkhaV3UIAcceptance"))
import current_ui as current

TARGET = "PinkhaAnyNativeUITests"
BASE = "c34cde781f0d0d548450fb801d646d6d2bfc7c94"
APP_SOURCE = "a8fed5eafe7cf4095d087ed4ef913debdba51c3f"
SDK_BINDER_SOURCE = "c4d0dd3cf46d639d5fb5752c47f4271fa807c58c"
SDK_BINDER_PATH = "Tools/PinkhaV3FootnoteAcceptance/a8fed/sdk_source_transition.py"
SDK_BINDER_SHA256 = "902582278d2f10a1901cd14a66ce1bad8829ac891ef1ab73f9691313313b7d18"
PREFIX = "Tools/PinkhaV3NativeUIAcceptance/"
INPUTS = (
    "NativeApp/AnyNative.xcodeproj/project.pbxproj",
    "NativeApp/AnyNative.xcodeproj/xcshareddata/xcschemes/PinkhaAnyNativeApp.xcscheme",
    "NativeApp/UITests/NativeLaunchTests.swift",
    "NativeApp/UITests/NativeHistoryTests.swift",
)
HISTORICAL_PROJECT = {
    "source": "e540cd7e01b497f1b3173ae2e68b43ade0b00b6f",
    "gitBlob": "71dd1da326eeadbbd49b217eee94c073d56b7560",
    "sha256": "7282befe3104df28a3e0f5feef05a018bc515c68cf443307de65dbe977e33532",
}
SOURCE_PINS = {
    INPUTS[0]: "cc85388245bab917f0fecf4fa9be2a1001be390d11e0ea1959fed8515483e0be",
    INPUTS[1]: "f208c605b78e849e18defc7c759f3588dc9ab9b3f3bdd7502257c605da9db308",
    INPUTS[2]: "0a1072e809afbd6ac560930447ff36fc040507f950cb55ba8d67ca4e9fedd4d2",
    INPUTS[3]: "2772d790979de88a3b622f17453a91ca792114292016f01e31386de7f4f614ca",
}
ORIGINAL_PINS = {
    "Tools/AnyEnginePort/native_ui_transition_project.py": "3c666726a42f9e42b481f82e45d90362079c0c0ff062192e4b5c3461ea1f02ec",
    "Tools/PinkhaDualEngineRuntime/run_prebuilt_native_ui.py": "44d78ead1e0fc37e444187360844a77c079e552f80fa1c47a9e8f14a259d7fde",
    "Tools/AnyEnginePort/native_ui_transition_contract.py": "42d56e2193643fde5ae6f329b63a123fee89a2ef22d858e3bea8aeb94cd0d3d5",
    "Tools/AnyEnginePort/verify_native_test_execution.py": "af126a59d47fec07b0d465c0077c812fb5f52cfcadf71a2da22cebb969e21b91",
}
# Deliberately one original selector per invocation. Other methods are compiled
# intact but need their own existing companion/accessibility/standalone admission.
SELECTORS = {
    "hanlin-consent": "NativeLaunchTests/testCreateEditHanlinConsentBackgroundAndColdReopen",
    "hanlin-selected-context": "NativeLaunchTests/testHanlinSelectedContextAndSeparateCreateConsentSurviveColdReopen",
}
ALLOWANCE = 600  # Original unified Hanlin invocation budget.
PROVIDER_SOURCE_ROOT = "Tools/AnyEngineValidation/HanlinProviderFixture"
PROVIDER_SOURCE_PINS = {
    PROVIDER_SOURCE_ROOT + "/fixture.py": "d0ca3d250d2dba3555b8cc65c48d0ffc8d95ae9b015b9da30e094f3bbb1e0d81",
    PROVIDER_SOURCE_ROOT + "/protocol.py": "7f43edc55926c177c68e86a515b98cd7ddd0d90d090c43bc3cebf61ecadc6476",
}
ACTIVITY_SOURCE_ENV = "PINKHA_ACTIVITY_ORIGINAL_FIXTURE_ROOT"
ACTIVITY_STAGES = {
    "hanlin-local-activity-completion": "completion",
    "hanlin-local-activity-cancel": "cancel",
}
CATALOG_SOURCE_SHA256 = "df347aeac21f516a183a7bbaeb94e60b0c8e4b6c138dff4d1b264eb561552adb"

# Explicit successor test source; App/product code and original fixture inputs
# remain at the separately admitted frozen App commit.
CANDIDATE_LAUNCH_SHA256 = "7c47ad6f3d85b6678451d08a91b330fa7ddea4e63a778107390bb32b5d03385e"
CANDIDATE_SELECTORS = {
    "hanlin-original-settings": "NativeLaunchTests/testHanlinCatalogSettingsStayInsideOriginalAnySettings",
    "hanlin-local-activity-completion": "NativeLaunchTests/testHanlinActualHeldStreamStripThenCompletion",
    "hanlin-local-activity-cancel": "NativeLaunchTests/testHanlinActualHeldStreamStripThenOriginalStop",
}


def reviewed_selectors():
    return {**SELECTORS, **CANDIDATE_SELECTORS}


def qualify_native_source(original, candidate):
    current.require(current.sha(original) == SOURCE_PINS[INPUTS[2]], "original NativeLaunch baseline differs")
    current.require(current.sha(candidate) == CANDIDATE_LAUNCH_SHA256, "unreviewed NativeLaunch successor")
    first = b"    private func configureHanlinThroughNormalFields("
    next_method = b"    private func hanlinComposerInput("
    current.require(original.count(first) == original.count(next_method) == 1, "one original catalog preparation seam required")
    start, finish = original.index(first), original.index(next_method)
    begin = b"// BEGIN_HANLIN_ACTUAL_HELD_STREAM_UI_V3\n"
    end = b"// END_HANLIN_ACTUAL_HELD_STREAM_UI_V3\n\n"
    current.require(candidate.count(begin) == candidate.count(end) == 1, "one explicit held-stream scope block required")
    a, b = candidate.index(begin), candidate.index(end) + len(end)
    current.require(a < b, "held-stream block ordering differs")
    catalog = candidate[:a] + candidate[b:]
    current.require(current.sha(catalog) == CATALOG_SOURCE_SHA256,
                    "the 29 prior Native methods/catalog/fixture code must remain byte-exact")
    restored = catalog
    blocks = [{"name": "HANLIN_ACTUAL_HELD_STREAM_UI_V3", "bytes": b - a, "sha256": current.sha(candidate[a:b])}]
    for key, replacement in (
        ("HANLIN_ORIGINAL_SETTINGS_UI_V3", b""),
        ("ORIGINAL_HANLIN_CATALOG_UI_V3", original[start:finish]),
    ):
        begin = ("    // BEGIN_" + key + "\n").encode()
        end = ("    // END_" + key + "\n\n").encode()
        current.require(restored.count(begin) == restored.count(end) == 1, "one reviewed Native UI source block required")
        a, b = restored.index(begin), restored.index(end) + len(end)
        current.require(a < b, "Native UI source block ordering differs")
        blocks.append({"name": key, "bytes": b - a, "sha256": current.sha(restored[a:b])})
        restored = restored[:a] + replacement + restored[b:]
    current.require(restored == original, "NativeLaunch changed outside the reviewed catalog helper and added Settings scope")
    original_methods = re.findall(rb"func (test[A-Za-z0-9_]+)[(]", original)
    candidate_methods = re.findall(rb"func (test[A-Za-z0-9_]+)[(]", candidate)
    extra = [value.split("/")[1].encode() for value in CANDIDATE_SELECTORS.values()]
    current.require(len(original_methods) == len(set(original_methods)) == 28
                    and len(candidate_methods) == len(set(candidate_methods)) == 31
                    and set(candidate_methods) == set(original_methods) | set(extra),
                    "all 28 original Native methods, prior Settings method and two separate activity scopes required")
    return {"originalSHA256": current.sha(original), "candidateSHA256": current.sha(candidate),
            "reviewedBlocks": blocks, "originalMethodBodiesUnchanged": 28, "additionalMethods": 3,
            "priorCatalogSourceSHA256": current.sha(catalog), "priorNativeMethodBodiesUnchanged": 29,
            "originalFixturesAndAssertionsUnchanged": True, "replacedPreparationHelpers": 1,
            "compiledNativeLaunchMethods": 31, "activeStripAcceptance": "TWO_ADDITIONAL_SCOPES_NOT_RUN"}



def pin(path):
    value = current.raw(path)
    return {"path": str(path), "bytes": len(value), "sha256": current.sha(value)}


def assert_adapter(source, app_commit, tool_commit):
    python_runtime = current.require_current_python()
    current.require(app_commit == APP_SOURCE, "the explicit a8fed App pairing is required")
    current.require(current.git(source, "rev-parse", "HEAD").decode().strip() == app_commit
                    and not current.git(source, "status", "--porcelain", "--untracked-files=no").strip(),
                    "clean compiled App checkout must remain frozen")
    current.validate_ui_pairing(source, app_commit, source, BASE)
    current.git(source, "merge-base", "--is-ancestor", BASE, tool_commit)
    changed = current.git(source, "diff", "--name-only", BASE, tool_commit).decode().splitlines()
    current.require(all(name == INPUTS[2] or name.startswith((PREFIX, "docs/validation/20261213-v3-native-ui/")) for name in changed),
                    "NativeApp adapter branch changed another owner's source")
    current.require(current.raw(Path(current.__file__).resolve()) == current.git(
        source, "show", BASE + ":Tools/PinkhaV3UIAcceptance/current_ui.py"),
        "general V3 guards differ from the explicit c34cde78 source")
    for name in ("native_ui.py", "produce_ui.py", "run_ui.py", "prepare_admission.py", "activity_fixture.py", "sdk_source_transition.py", "original-native-project.pbxproj"):
        current.require(current.raw(Path(__file__).resolve().with_name(name)) == current.git(
            source, "show", tool_commit + ":" + PREFIX + name), "adapter code differs: " + name)
    native_scope = None
    for name, expected in {**SOURCE_PINS, **ORIGINAL_PINS, **PROVIDER_SOURCE_PINS}.items():
        value = current.tracked_bytes(source, app_commit, name)
        current.require(current.sha(value) == expected, "original compiled App input changed: " + name)
        tool_value = current.git(source, "show", tool_commit + ":" + name)
        if name == INPUTS[2]:
            native_scope = qualify_native_source(value, tool_value)
        else:
            current.require(value == tool_value, "original NativeApp input changed: " + name)
    return {"appSource": app_commit, "adapterSource": tool_commit, "generalGuardSource": BASE,
            "pythonRuntime": python_runtime, "nativeUISourceScope": native_scope,
            "changedPaths": changed, "nativeSourceChanged": True, "applicationSourceChanged": False}


def bind_current_sdk_source(source, app_row):
    """Use the published current-source proof without relabeling the installer."""
    value = current.raw(Path(__file__).resolve().with_name("sdk_source_transition.py"))
    current.require(current.sha(value) == SDK_BINDER_SHA256 and value == current.git(
        source, "show", SDK_BINDER_SOURCE + ":" + SDK_BINDER_PATH),
        "the exact published a8fed SDK source binder is required")
    binder = types.ModuleType("original_a8fed_sdk_source_transition")
    exec(compile(value, SDK_BINDER_SOURCE + ":" + SDK_BINDER_PATH, "exec"), binder.__dict__)
    process = current.decode(current.pinned(app_row["process"]))
    terminal = current.decode(current.pinned(app_row["result"]))
    current.validate_terminal_build(process, terminal, commit=APP_SOURCE, kind="app")
    return binder.validate(current, source, Path(app_row["result"]["path"]).parent, process, terminal)


def original_apis(source, commit, output):
    shared, helpers, hooks, _, _ = current.original_apis(source, commit, output / "general")
    saved = {}
    def read(name):
        value = current.tracked_bytes(source, commit, name)
        current.require(current.sha(value) == ORIGINAL_PINS[name], "original native helper changed")
        current.write_bytes(output / name, value)
        saved[name] = {"bytes": len(value), "sha256": current.sha(value)}
        return value.decode()
    projection = types.ModuleType("original_native_ui_projection")
    exec(compile(read("Tools/AnyEnginePort/native_ui_transition_project.py"),
                 "original-native-projection", "exec"), projection.__dict__)
    namespace = dict(Path=Path, copy=copy, plistlib=plistlib, TARGET=TARGET, require=current.require)
    current.extract(read("Tools/PinkhaDualEngineRuntime/run_prebuilt_native_ui.py"),
                    ["bind"], namespace, "original-native-descriptor-binder")
    current.extract(read("Tools/AnyEnginePort/native_ui_transition_contract.py"),
                    ["enumerated_identifiers"],
                    namespace := dict(namespace, host=types.SimpleNamespace(require=current.require)),
                    "original-native-enumeration")
    current.extract(read("Tools/AnyEnginePort/verify_native_test_execution.py"),
                    ["test_cases"], namespace, "original-native-result-parser")
    current.write(output / "native-declaration-provenance.json", {
        "source": commit, "files": saved, "historicalMainExecuted": False,
        "originalDeclarations": ["project_bytes", "scheme_bytes", "bind", "enumerated_identifiers", "test_cases"],
    })
    return shared, helpers, hooks, projection, namespace


def project_projection(projection, historical, current_project, scheme):
    """Prove the current runner equals the original reversible projection.

    The only difference among the 18 selected source objects is the project
    packageReferences field. The original generator removes that entire field.
    No original hash constant is reassigned and no generated object is patched.
    """
    current.require(current.sha(historical) == HISTORICAL_PROJECT["sha256"]
                    and hashlib.sha1(b"blob " + str(len(historical)).encode() + b"\0" + historical).hexdigest()
                    == HISTORICAL_PROJECT["gitBlob"], "exact historical project provenance required")
    current.require(current.sha(current_project) == SOURCE_PINS[INPUTS[0]], "unreviewed current native project")
    historical_text, historical_objects = projection.objects(historical)
    text, selected = current_project.decode(), {}
    for match in re.finditer(r"(?m)^  ([A-F0-9]{24}) = \{", text):
        end = projection.brace_end(text, text.index("{", match.start()))
        current.require(text[end:end + 1] == ";" and match[1] not in selected, "malformed current project object")
        selected[match[1]] = text[match.start():end + 1]
    current.require(set(projection.OBJECTS) <= selected.keys(), "current original UI object missing")
    evidence = []
    for identifier in projection.OBJECTS:
        before, after = historical_objects[identifier], selected[identifier]
        if identifier == projection.PROJECT_ID:
            pattern = r"packageReferences = \([^;]*\);"
            left, right = re.findall(pattern, before), re.findall(pattern, after)
            current.require(len(left) == len(right) == 1, "one removed packageReferences field required")
            current.require(before.replace(left[0], "packageReferences = ();", 1)
                            == after.replace(right[0], "packageReferences = ();", 1),
                            "current project changed a selected UI property")
            evidence.append({"object": identifier, "removedHistoricalField": left[0], "removedCurrentField": right[0]})
        else:
            current.require(before == after, "current selected UI object changed: " + identifier)
    # Header/root trailer are part of the project and must also be identical.
    def envelope(value):
        start = value.index("{", value.index("objects = {"))
        end = projection.brace_end(value, start)
        return value[:start + 1], value[end - 1:]
    current.require(envelope(historical_text) == envelope(text), "current project envelope changed")
    generated, original_proof = projection.project_bytes(historical)
    projected_scheme = projection.scheme_bytes(scheme)
    return generated, projected_scheme, {
        "historicalProject": HISTORICAL_PROJECT, "currentProjectSHA256": current.sha(current_project),
        "selectedObjects": len(projection.OBJECTS), "currentSelectedObjectDifference": evidence,
        "selectedObjectsAfterOriginalRemovalEqual": True, "originalProjection": original_proof,
        "generatedProjectEdited": False, "historicalValidatorChanged": False,
    }


def prepare_copy(source, app_commit, tool_commit, destination, projection, inventory):
    current.require(destination.is_absolute() and destination.parent.resolve() == destination.parent
                    and not destination.exists(), "fresh private native UI source required")
    values = {name: current.tracked_bytes(source, app_commit, name) for name in INPUTS}
    for name, value in values.items():
        current.require(current.sha(value) == SOURCE_PINS[name], "exact NativeApp test source required")
    candidate = current.git(source, "show", tool_commit + ":" + INPUTS[2])
    native_scope = qualify_native_source(values[INPUTS[2]], candidate)
    values[INPUTS[2]] = candidate
    historical = current.raw(Path(__file__).resolve().with_name("original-native-project.pbxproj"))
    project, scheme, proof = project_projection(projection, historical, values[INPUTS[0]], values[INPUTS[1]])
    files = {
        projection.PROJECT_NAME + "/project.pbxproj": project,
        projection.PROJECT_NAME + "/xcshareddata/xcschemes/" + projection.SCHEME_NAME + ".xcscheme": scheme,
        "UITests/NativeLaunchTests.swift": values[INPUTS[2]],
        "UITests/NativeHistoryTests.swift": values[INPUTS[3]],
    }
    destination.mkdir(mode=0o700)
    for name, value in files.items():
        current.write_bytes(destination / name, value)
    project_root = destination / projection.PROJECT_NAME
    for name in current.XCODE_WORKSPACE_DIRECTORIES:
        (project_root / name).mkdir(mode=0o700)
    value = capture_copy(destination, inventory)
    value.update(source=tool_commit, appSource=app_commit, generatedProject=str(project_root), projection=proof,
                 originalMethodCounts={"NativeLaunchTests": 28, "NativeHistoryTests": 1},
                 compiledMethodCounts={"NativeLaunchTests": 31, "NativeHistoryTests": 1},
                 nativeUISourceScope=native_scope,
                 applicationBuilds=0, nativeLibraryBuilds=0, changedOriginalAssertions=0)
    return value


def capture_copy(destination, inventory):
    return {"schema": "pinkha-v3-native-ui-source-v1", "inventory": inventory(destination)}


def validate_ui_terminal(process, result, commit):
    current.require(process.get("source") == result.get("source") == commit, "native UI producer source differs")
    current.require(type(process.get("pid")) is int and process["pid"] > 0
                    and process.get("pgid") == process["pid"], "owned native UI producer group required")
    current.require(type(result.get("exit")) is int and result["exit"] == 0 and result.get("stopReason") is None
                    and result.get("status") == "PASS_NATIVE_UI_BUILD_ONLY", "native UI producer failed")
    current.require(result.get("headUnchanged") is True and result.get("trackedClean") is True
                    and result.get("groupObservations") == [[], []]
                    and result.get("sourceInventoryMatched") is True and result.get("appExists") is True,
                    "native UI producer source or custody failed")
    current.require(result.get("appBuilds") == result.get("nativeLibraryBuilds") == 0
                    and result.get("uiBuilds") == 1 and result.get("acceptance") == "NOT_RUN",
                    "UI producer may not build or accept the application")
    argv = process.get("command")
    current.require(isinstance(argv, list) and all(isinstance(x, str) for x in argv)
                    and argv[:2] == ["xcodebuild", "build-for-testing"], "original native UI BFT argv required")
    def argument(name):
        current.require(argv.count(name) == 1 and argv.index(name) + 1 < len(argv), "one original build argument required")
        return argv[argv.index(name) + 1]
    expected = ["xcodebuild", "build-for-testing", "-project", argument("-project"),
                "-scheme", "PinkhaAnyNativeTransitionUI", "-configuration", "Debug",
                "-destination", "generic/platform=iOS Simulator", "-derivedDataPath", argument("-derivedDataPath"),
                "-resultBundlePath", argument("-resultBundlePath"), "-jobs", argument("-jobs"),
                "ARCHS=arm64", "ONLY_ACTIVE_ARCH=YES", "ENABLE_TESTABILITY=YES", "SWIFT_OPTIMIZATION_LEVEL=-Onone",
                "CODE_SIGN_IDENTITY=-", "CODE_SIGNING_ALLOWED=YES", "CODE_SIGNING_REQUIRED=YES", "PROVISIONING_PROFILE_SPECIFIER="]
    current.require(argv == expected and argument("-jobs").isdigit() and 0 < int(argument("-jobs")) <= 4,
                    "native UI original argv/settings changed")
    current.require(isinstance(result.get("xctestrun"), list) and len(result["xctestrun"]) == 1,
                    "one actual native UI descriptor required")
    return {"project": argument("-project"), "derivedData": argument("-derivedDataPath"),
            "resultBundle": argument("-resultBundlePath"), "argv": argv}


def admit_ui(row, source, app_commit, tool_commit, shared, projection, commands, root):
    process_raw, result_raw, log = (current.pinned(row[k]) for k in ("process", "result", "log"))
    process, result = current.decode(process_raw), current.decode(result_raw)
    observed = validate_ui_terminal(process, result, tool_commit)
    current.require(process.get("appSource") == result.get("appSource") == app_commit,
                    "UI producer targets another compiled App source")
    provenance = current.validate_build_provenance(row, process, tool_commit, commands.environment["DEVELOPER_DIR"])
    current.require(b"** TEST BUILD SUCCEEDED **" in log, "native UI successful BFT stdout missing")
    before_raw, after_raw = (current.pinned(row[key]) for key in ("sourceBefore", "sourceAfter"))
    before, after = current.decode(before_raw), current.decode(after_raw)
    current.require(result.get("sourceInventoryBeforeSHA") == current.sha(before_raw)
                    and result.get("sourceInventoryAfterSHA") == current.sha(after_raw)
                    and before["inventory"] == after["inventory"], "native UI producer input binding differs")
    generated = Path(before["generatedProject"])
    current.require(str(generated) == observed["project"] and generated.name == projection.PROJECT_NAME
                    and generated.resolve() == generated, "native UI used an unadmitted source copy")
    replay = prepare_copy(source, app_commit, tool_commit, root / "native-source-replay", projection, shared.inventory)
    current.require(before["source"] == tool_commit and before["appSource"] == app_commit
                    and before["inventory"] == replay["inventory"] == shared.inventory(generated.parent)
                    and before["projection"] == replay["projection"], "current native source/projection differs")
    derived = Path(observed["derivedData"])
    current.require(derived.is_absolute() and derived.resolve() == derived
                    and Path(observed["resultBundle"]).is_dir(), "actual native UI build paths absent")
    products = derived / "Build/Products"
    manifest_raw = current.pinned(row["productInventory"])
    manifest = current.decode(manifest_raw)
    current.require(result.get("productInventorySHA256") == current.sha(manifest_raw)
                    and shared.inventory(products) == manifest, "native UI Products differ from producer")
    destination = root / "native-ui-products"
    old_mask = os.umask(0)
    try:
        commands.run(["cp", "-cR", str(products), str(destination)], "clone-native-ui-products", 180)
    finally:
        os.umask(old_mask)
    current.require(shared.inventory(destination) == manifest, "native UI product clone differs")
    relative = Path(row["descriptorRelativePath"])
    current.require(len(relative.parts) == 1 and relative.suffix == ".xctestrun"
                    and result["xctestrun"] == [str(products / relative)], "actual native UI descriptor differs")
    descriptor = destination / relative
    current.require(current.digest(descriptor) == row["descriptorSHA256"], "native UI descriptor bytes differ")
    current.write(root / "evidence/native-ui-producer-proof.json", {
        "processSHA256": current.sha(process_raw), "resultSHA256": current.sha(result_raw),
        "logSHA256": current.sha(log), "productInventorySHA256": current.sha(manifest_raw),
        "producerProvenance": provenance, "projectionReplayedExactly": True, "actualBuild": observed,
    })
    return {"products": destination, "originalProducts": products, "inventory": manifest, "copies": {},
            "descriptor": descriptor}


def qualify_result(summary, tree, selector, udid, original_test_cases):
    counts = {name: summary.get(name) for name in ("totalTestCount", "passedTests", "failedTests", "skippedTests")}
    current.require(all(type(x) is int for x in counts.values())
                    and counts == {"totalTestCount": 1, "passedTests": 1, "failedTests": 0, "skippedTests": 0},
                    "one original method must pass without failure or skip")
    cases = original_test_cases(tree)
    current.require(len(cases) == 1 and next(iter(cases.values())) == "Passed"
                    and re.fullmatch(r"(?:" + re.escape(TARGET) + r"/)?" + re.escape(selector) + r"(?:\(\))?", next(iter(cases))) is not None,
                    "actual XCTest result selected another method")
    devices = summary.get("devicesAndConfigurations")
    current.require(isinstance(devices, list) and len(devices) == 1, "one actual test destination required")
    device = devices[0].get("device", {})
    current.require(str(device.get("deviceId", "")).upper() == udid.upper()
                    and device.get("architecture") == "arm64"
                    and device.get("platform") == "iOS Simulator"
                    and device.get("osVersion") == current.OS_VERSION
                    and device.get("osBuildNumber") == current.OS_BUILD,
                    "actual XCTest destination or runtime differs")
    return {"counts": counts, "cases": cases, "device": device}



def run_fixture_command(commands, source, stage, arguments, label, timeout, **options):
    """Keep timing-entrypoint source context out of XCTest/App environments."""
    current.require(stage == "hanlin-selected-context" or stage in ACTIVITY_STAGES,
                    "this stage has no owned provider fixture")
    current.require(ACTIVITY_SOURCE_ENV not in commands.environment,
                    "activity source context was already injected")
    original_root = source / PROVIDER_SOURCE_ROOT
    if stage in ACTIVITY_STAGES:
        fixture = Path(__file__).resolve().with_name("activity_fixture.py")
        commands.environment[ACTIVITY_SOURCE_ENV] = str(original_root)
    else:
        fixture = original_root / "fixture.py"
    try:
        return commands.run([sys.executable, "-B", str(fixture), *arguments], label, timeout, **options)
    finally:
        if stage in ACTIVITY_STAGES:
            commands.environment.pop(ACTIVITY_SOURCE_ENV, None)


def attach_fixture_budget(commands, config_path, config, fixture, limit):
    """Add the original detached fixture's witnessed RSS to existing V3 guards.

    The fixture's own stop command retains all signaling/custody authority. This
    adapter only observes the exact recorded PID/birth/group, never reacquires a
    retired identity and never adds that detached group to generic signal lists.
    """
    witness = current.decode(current.raw(config_path.parent / "child-process.json", 4096))
    current.require(set(witness) == {"schemaVersion", "runID", "pid", "configPath", "entrypointPath", "entrypointSHA256", "processBirth"}
                    and witness["schemaVersion"] == 1 and witness["runID"] == config["runID"]
                    and type(witness["pid"]) is int and witness["pid"] == config["pid"] > 0
                    and witness["configPath"] == str(config_path.resolve())
                    and witness["entrypointPath"] == str(fixture.resolve())
                    and witness["entrypointSHA256"] == current.digest(fixture), "original fixture child witness differs")
    original_capacity, retired = commands.capacity, False
    def capacity():
        nonlocal retired
        original_capacity()
        current.require(not retired, "original fixture identity is retired")
        observed = current.subprocess.run(
            ["ps", "-p", str(witness["pid"]), "-o", "lstart=", "-o", "rss=", "-o", "pgid="],
            capture_output=True, text=True, timeout=3)
        fields = observed.stdout.strip().split()
        if (observed.returncode != 0 or len(fields) != 7 or " ".join(fields[:5]) != witness["processBirth"]
                or not fields[5].isdigit() or not fields[6].isdigit() or int(fields[6]) != witness["pid"]):
            retired = True
            raise ValueError("original fixture process identity disappeared or changed")
        live = set(commands.groups) - commands.absent_groups
        current.require(current.owned_rss(live) + int(fields[5]) * 1024 <= limit,
                        "combined owned commands and original fixture RSS limit")
    commands.capacity = capacity
    commands.capacity()
    return {"pid": witness["pid"], "processBirth": witness["processBirth"],
            "originalChildWitnessSHA256": current.digest(config_path.parent / "child-process.json"),
            "genericSignalAuthority": False, "originalFixtureStopRetained": True}
