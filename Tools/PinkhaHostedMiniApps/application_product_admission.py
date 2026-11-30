#!/usr/bin/env python3
"""Explicit full Application input admission for the existing hosted receivers.

This module reads authenticated originals through the unchanged custody owner.
It never resolves packages, installs an SDK, builds a product or rewrites a
producer receipt. The original product, native, compiler and journey validators
remain responsible for their existing scopes.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import PurePosixPath
import re
import stat
import types

MIB = 1024 ** 2
GIB = 1024 ** 3
STATUS = "PASS_HOSTED_ORIGINAL_APPLICATION_AND_COMPLETE_UI_BUILD_NOT_ACCEPTANCE"
CALLER = (87363, "e11d86e69b302acbe798190ae9437e9cdf3aeaaa4721681ed1898673c0d9d6b8",
          "6dfcc96ff0ceeb2650a96f664fd60695f04e81c9")
GENERATED_INPUT_READER = (83768, "9c18eeb54afc0c24023c803ac2f4269560685dedc7798d66f0c212e7ec3d28fc",
                          "ff2a763cb5380af894a8e3543e4a09522388c17e")
APPLICATION_TOOLCHAIN = {'developerDir': '/Applications/Xcode_27.2.app/Contents/Developer', 'xcodeVersion': 'Xcode 27.2\nBuild version 27B52', 'swiftVersion': 'swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n', 'swiftCompilerVersion': 'swift-driver version: 1.168.6 Apple Swift version 6.4.2 (swiftlang-6.4.2.1.9 clang-2100.4.1.1)\nTarget: arm64-apple-macosx27.0.0\n', 'sdkSelector': 'iphonesimulator'}
HELPER = (51709, "f005662be106c377b2c28df25854b45469fb52226b04b4ea9339d905c315cf74",
          "d82f216013eabf51c275fa38e5ecde51e914f0c3")
STAGE_CUSTODY_SHA = "ccbe7947e1361590693f242a3d2b9fed5ba0e77b589f153bdb3502389591b7aa"
OWNER = (65775, "f09004eb5e06fa6ea3672df73abf743d0fbfd406efffefc2bfef35161a27e8a1",
         "9304b4047b93cbe1333b0ca68d6d5f29ff4d3d04")
MONITOR = (31012, "e8a62df954b35390ae2aa7923280e9d9c8d8667c4e48f7649cb5d89147bcc7e2",
           "28abb17f585261d6f3a46c894ed588755e4d0d8f")
STAGES = ("before", "after-resolve", "after-app", "after-ui")
COMPILE_STAGES = STAGES[1:]
OWNER_LABELS = ("original-application-install",) + tuple("original-application-check-" + s for s in STAGES)
LOCK_PATH = "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"


def require(value, message):
    if not value:
        raise ValueError(message)


def whole(raw, expected):
    observed = (len(raw), hashlib.sha256(raw).hexdigest(),
                hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest())
    require(observed == expected, "Whole authenticated Application source differs")
    return raw


def source_module(custody, reference, expected, name):
    raw = whole(custody.read(reference, 2 * MIB), expected)
    module = types.ModuleType(name)
    module.__file__ = str(custody.local(reference))
    # Execute exactly the already authenticated bytes under a non-main name.
    # Only the original pure admission API is called; Session is never created.
    exec(compile(raw, module.__file__, "exec"), module.__dict__)
    return module


def actual_application_toolchain(custody, contract, receipt, base):
    """Join literal 27.2 identity originals; do not recredit the old typecheck."""
    app = contract["app"]
    root, source = app["originalEvidenceRoot"], app["originalSourceRoot"]
    reference = receipt["currentToolchain"]
    require(set(reference) == {"path", "bytes", "sha256"}
            and reference["path"] == root + "/application-toolchain.json"
            and type(reference["bytes"]) is int and 0 < reference["bytes"] <= 65536,
            "Literal current Application toolchain original required")
    observed = custody.json(reference, 65536)
    require(set(observed) == {"schema", "status", "sourceCommit", "workflowRun", "workflowAttempt",
                "developerDir", "physicalDeveloperDir", "parentDeveloperDir", "childDeveloperDir",
                "xcode", "swift", "swiftc", "tools", "physicalToolsInSelectedDeveloper", "sdk", "commands",
                "compilerInvocations", "generationInvocations", "sourceModified", "xcodeAliasesCreated",
                "globalSelectionChanged", "historical27_0AcceptanceRecredited"}
            and observed["schema"] == "pinkha-actual-application-toolchain-v1"
            and observed["status"] == "PASS_ACTUAL_SELECTED_TOOLCHAIN_NOT_COMPILATION"
            and observed["sourceCommit"] == receipt["sourceCommit"]
            and observed["workflowRun"] == receipt["workflowRun"]
            and observed["workflowAttempt"] == receipt["workflowAttempt"]
            and observed["developerDir"] == observed["parentDeveloperDir"] == observed["childDeveloperDir"]
                == APPLICATION_TOOLCHAIN["developerDir"]
            and observed["xcode"] == receipt["toolchain"]["xcode"] == APPLICATION_TOOLCHAIN["xcodeVersion"]
            and observed["swift"] == observed["swiftc"] == receipt["toolchain"]["swift"]
                == APPLICATION_TOOLCHAIN["swiftVersion"] == APPLICATION_TOOLCHAIN["swiftCompilerVersion"]
            and observed["physicalToolsInSelectedDeveloper"] is True
            and type(observed["compilerInvocations"]) is int and observed["compilerInvocations"] == 0
            and type(observed["generationInvocations"]) is int and observed["generationInvocations"] == 0
            and all(observed[key] is False for key in ("sourceModified", "xcodeAliasesCreated",
                "globalSelectionChanged", "historical27_0AcceptanceRecredited")),
            "Exact independently observed Application 27.2 compiler provenance differs")
    selected = PurePosixPath(base["original_path"](observed["developerDir"]))
    physical = PurePosixPath(base["original_path"](observed["physicalDeveloperDir"]))
    tool_suffixes = {"xcodebuild": "usr/bin/xcodebuild",
                    "swift": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swift",
                    "swiftc": "Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc"}
    query_argv = {
        "xcode-version": ["xcodebuild", "-version"],
        "xcode-sdks": ["xcodebuild", "-showsdks"],
        "swift-version": ["swift", "--version"],
        "swiftc-version": ["xcrun", "swiftc", "--version"],
        **{"selected-tool-" + name: ["xcrun", "--find", name] for name in tool_suffixes},
        "selected-simulator-sdk-path": ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-path"],
        "selected-simulator-sdk-version": ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"],
        "selected-simulator-sdk-build": ["xcrun", "--sdk", "iphonesimulator", "--show-sdk-build-version"],
    }
    require(set(observed["commands"]) == set(query_argv), "All ten original identity queries are required")
    initial_fields = ("name", "argv", "cwd", "sourceCommit", "pid", "pgid", "startedAt", "timeoutSeconds",
                      "overallRemainingSecondsAtAdmission", "admissionFreeBytes", "phaseAllowanceBytes", "environment")
    output = {}
    for name, argv in query_argv.items():
        originals = observed["commands"][name]
        require(set(originals) == {"command", "result", "processExit", "log"},
                "Every identity query must retain its four whole original files")
        directory = root + "/commands/" + name
        for role, filename in (("command", "command.json"), ("result", "result.json"),
                               ("processExit", "process-exit.json"), ("log", "original.log")):
            pin = originals[role]
            require(set(pin) == {"path", "bytes", "sha256"} and pin["path"] == directory + "/" + filename
                    and type(pin["bytes"]) is int and 0 <= pin["bytes"] <= 65536,
                    "Original identity file path or bounded body differs")
        row = base["command"](custody, receipt, name, root, exact=argv)
        require(row == custody.json(originals["result"], 65536)
                and row["sourceCommit"] == receipt["sourceCommit"] and row["cwd"] == source
                and row["timeoutSeconds"] == 60 and row["phaseAllowanceBytes"] == 64 * MIB
                and row["termination"] == []
                and row["environment"] == {"DEVELOPER_DIR": str(selected),
                    "PINKHA_ANY_NATIVE_ARTIFACT": "verified-unified-v1", "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1": "1"},
                "Original identity command scope, source, environment or closure differs")
        require(custody.json(originals["command"], 65536) == {key: row[key] for key in initial_fields}
                and custody.json(originals["processExit"], 65536) == {
                    key: value for key, value in row.items()
                    if key not in ("logBytes", "logSHA256", "processExitReceiptSHA256")},
                "The complete original command or terminal record was rewritten")
        raw = custody.read(originals["log"], 65536)
        require(len(raw) == row["logBytes"] and base["digest"](raw) == row["logSHA256"]
                and originals["processExit"]["sha256"] == row["processExitReceiptSHA256"],
                "Whole original identity logs or terminal receipt differ")
        output[name] = raw.decode("utf-8")
    require(output["xcode-version"].strip() == observed["xcode"]
            and output["swift-version"] == observed["swift"]
            and output["swiftc-version"] == observed["swiftc"],
            "Reported compiler versions differ from the literal original query outputs")
    metadata_fields = {"st_dev", "st_ino", "st_size", "st_mode", "st_uid", "st_gid", "st_nlink",
                       "st_mtime_ns", "st_ctime_ns"}
    require(set(observed["tools"]) == set(tool_suffixes), "All three selected physical tools are required")
    for name, suffix in tool_suffixes.items():
        tool = observed["tools"][name]
        require(set(tool) == {"xcrunPath", "selectedPath", "physicalPath", "metadata"}
                and tool["xcrunPath"] == output["selected-tool-" + name].strip()
                and tool["selectedPath"] == str(selected / suffix),
                "Reported selected tool differs from its original xcrun result")
        base["original_path"](tool["xcrunPath"])
        actual = PurePosixPath(base["original_path"](tool["physicalPath"]))
        metadata = tool["metadata"]
        require(actual.is_relative_to(physical) and actual != physical
                and set(metadata) == metadata_fields
                and all(isinstance(value, str) and re.fullmatch(r"[0-9]+", value) for value in metadata.values())
                and stat.S_ISREG(int(metadata["st_mode"])) and int(metadata["st_mode"]) & 0o111
                and int(metadata["st_ino"]) > 0 and int(metadata["st_size"]) > 0 and int(metadata["st_nlink"]) > 0,
                "Original observed physical tool metadata is incomplete or outside selected Xcode")
    sdk = observed["sdk"]
    require(set(sdk) == {"selector", "path", "physicalPath", "version", "buildVersion", "physicalPathInSelectedDeveloper"}
            and sdk["selector"] == APPLICATION_TOOLCHAIN["sdkSelector"]
            and sdk["physicalPathInSelectedDeveloper"] is True
            and sdk["path"] == output["selected-simulator-sdk-path"].strip()
            and sdk["version"] == output["selected-simulator-sdk-version"].strip()
            and sdk["buildVersion"] == output["selected-simulator-sdk-build"].strip()
            and re.fullmatch(r"27(?:\.[0-9]+){1,2}", sdk["version"])
            and re.fullmatch(r"[A-Za-z0-9.]{1,128}", sdk["buildVersion"]),
            "Actual original simulator SDK version/build/path evidence differs")
    base["original_path"](sdk["path"])
    sdk_physical = PurePosixPath(base["original_path"](sdk["physicalPath"]))
    require(sdk_physical.is_relative_to(physical) and sdk_physical != physical
            and sdk_physical.name in ("iPhoneSimulator.sdk", "iPhoneSimulator" + sdk["version"] + ".sdk")
            and re.search(r"(?m)\s-sdk\s+iphonesimulator" + re.escape(sdk["version"]) + r"\s*$", output["xcode-sdks"]),
            "Original physical SDK is outside selected Xcode or absent from its actual SDK listing")
    return {"reference": reference, "observation": observed}


def begin(custody, contract, receipt, pulse, base):
    app = contract["app"]
    binding = app["application"]
    require(app.get("sourceMode") == receipt.get("sourceMode") == "application-v1"
            and receipt.get("status") == STATUS and receipt.get("controllerSHA256") == CALLER[1]
            and receipt.get("legacy1025ScopeClaimed") is False
            and receipt.get("historicalMain56Claimed") is False
            and receipt.get("testsExecuted") == 0 and receipt.get("runtimeAcceptance") is False
            and receipt.get("physicalDeviceAcceptance") is False
            and receipt.get("sourceUnchanged") is False
            and receipt.get("sourceFilesOtherThanResolvedLockUnchanged") is True
            and receipt.get("effectiveCompilerInputsUnchanged") is True,
            "A complete original Application build is required without legacy or runtime credit")
    whole(custody.read(app["builderSource"], 2 * MIB), CALLER)
    whole(custody.read(app["inputReaderSource"], 2 * MIB), GENERATED_INPUT_READER)
    require(app["builderSource"]["repositoryPath"] == "Tools/PinkhaHostedAcceptance/build_application.py"
            and app["builderSource"]["sha256"] == CALLER[1]
            and app["applicationInputsSource"]["repositoryPath"] == "Tools/PinkhaHostedAcceptance/application_inputs.py"
            and app["applicationInputsSource"]["sha256"] == HELPER[1]
            and app["inputReaderSource"]["repositoryPath"] == "Tools/PinkhaHostedAcceptance/application_current_inputs.py"
            and app["inputReaderSource"]["sha256"] == GENERATED_INPUT_READER[1]
            and receipt["workflowFile"]["path"] == app["originalSourceRoot"] + "/.github/workflows/pinkha-application-build.yml"
            and receipt["workflowJob"] == "current-app",
            "Exact Application producer, separate generation-provenance reader and workflow required")
    helper = source_module(custody, app["applicationInputsSource"], HELPER,
                           "qualified_original_application_inputs")
    specification_raw = custody.read(binding["inputSpecification"], 4 * MIB)
    contract_raw = custody.read(binding["sourceContract"], 4 * MIB)
    specification, source_contract = helper.decode(specification_raw), helper.decode(contract_raw)
    require(specification.get("schema") == "pinkha-hosted-application-inputs-v1"
            and specification.get("ready") is True and specification.get("sourceMode") == "application-v1"
            and source_contract.get("schema") == "pinkha-hanlin-original-application-source-v1"
            and source_contract.get("ready") is True
            and source_contract.get("revision") == specification.get("sdkSourceCommit") == receipt["sdkRevision"]
                == contract["sdk"]["applicationRevision"]
            and re.fullmatch(r"[0-9a-f]{40}", receipt["sdkRevision"] or "")
            and source_contract.get("destination") == "Dependencies/Hanlin"
            and source_contract.get("packageName") == "HanlinSDK",
            "The actual activated Application source and input specification are unbound")
    require(specification.get("installationBudgetSeconds") == 1800
            and specification.get("checkBudgetSeconds") == 300
            and specification.get("installationAllowanceBytes") == 5 * GIB
            and specification.get("checkAllowanceBytes") == 512 * MIB
            and specification.get("runtimeAcceptance") is False,
            "Original installer/check bounds differ")
    approved, local = specification.get("approvedPins"), specification.get("expectedLocalPackages")
    require(isinstance(approved, dict) and 0 < len(approved) <= 128
            and len(approved) == specification.get("expectedRemoteIdentities")
            and isinstance(local, dict) and 0 < len(local) <= 128
            and list(local.values()).count("Dependencies/Hanlin") == 1
            and all(not helper.relative(path).startswith("Dependencies/Hanlin/") for path in local.values()),
            "Root-qualified complete actual remote/local Application graph is mandatory")
    require(specification["normalGeneration"]["status"] == "ROOT_QUALIFIED_AND_COMMITTED"
            and specification["normalGeneration"]["sourceCommit"] == receipt["sdkRevision"]
            and specification["normalGeneration"]["installerProfileClaimed"] is False
            and isinstance(specification.get("nativeCatalog"), dict)
            and set(specification["nativeCatalog"]) == {"bytes", "sha256", "gitBlob"}
            and specification.get("expectedApplicationSourceCount") == 533,
            "Genuine committed generation and qualified native catalog remain mandatory")
    helper.full_pin(contract_raw, specification["sourceContract"])
    expected_controls = {**specification["sourceControls"], **specification["consumerManifests"],
        helper.OWNER_PATH: specification["owner"], helper.MONITOR_PATH: specification["monitor"]}
    require(set(specification["consumerManifests"]) == {
        "Anytype.xcodeproj/project.pbxproj", "Modules/PinkhaAnyNative/Package.swift",
        "Modules/PinkhaAnyHanlin/Package.swift", "Modules/PinkhaAnyUI/Package.swift", "Modules/Logger/Package.swift"}
        and set(binding["sourceWitnesses"]) == set(expected_controls) | {helper.CONTRACT_PATH, helper.INPUT_PATH},
        "Complete original consumer, owner, monitor and importer source witnesses required")
    for name, ref in binding["sourceWitnesses"].items():
        require(ref["repositoryPath"] == name and ref["sourceCommit"] == receipt["sourceCommit"]
                and ref["path"] == app["originalSourceRoot"] + "/" + helper.relative(name),
                "An Application primary witness is not the actual compiled checkout")
        raw = custody.read(ref, 4 * MIB)
        if name == helper.CONTRACT_PATH:
            require(raw == contract_raw, "Compiled Application source contract differs")
        elif name == helper.INPUT_PATH:
            require(raw == specification_raw, "Compiled Application input specification differs")
        else:
            helper.full_pin(raw, expected_controls[name])
    whole(custody.read(binding["sourceWitnesses"][helper.OWNER_PATH]), OWNER)
    whole(custody.read(binding["sourceWitnesses"][helper.MONITOR_PATH]), MONITOR)
    copied = base["load_control"](contract["controls"]["sourceAdmissions"]["applicationStageCustody"],
        STAGE_CUSTODY_SHA, "qualified_application_stage_custody", pulse)
    copies = copied.admit_application_stage_copies(receipt, app,
                                                  lambda ref: custody.read(ref, 64 * MIB))
    joined = helper.admit_application_product_inputs(receipt,
        lambda ref: custody.read(ref, 64 * MIB), specification_raw, contract_raw)
    require(joined["status"] == "PASS_APPLICATION_INPUT_JOIN_ONLY"
            and joined["fullProductAdmissionPerformed"] is False,
            "The original Application-specific validator did not complete")
    materialization = custody.json(receipt["currentApplicationMaterialization"], 64 * MIB)
    for stage, value in {"installed": materialization["installed"], **materialization["checks"]}.items():
        metadata = custody.json(value["originals"]["metadata"], 64 * MIB)
        physical = custody.json(value["physicalSource"], 64 * MIB)
        catalog = physical["inventory"]["docs/native-artifacts.json"]
        require(metadata["applicationSourceCount"] == specification["expectedApplicationSourceCount"]
                and catalog["kind"] == "file"
                and {key: catalog[key] for key in ("bytes", "sha256")} ==
                    {key: specification["nativeCatalog"][key] for key in ("bytes", "sha256")},
                "Actual installed Application source count or native catalog differs at " + stage)
    generation(custody, receipt, app, specification, materialization, base)
    toolchain = actual_application_toolchain(custody, contract, receipt, base)
    return {"helper": helper, "specification": specification, "sourceContract": source_contract,
            "materialization": materialization, "inputJoin": joined, "stageCopies": copies, "toolchain": toolchain}


def generation(custody, receipt, app, specification, materialization, base):
    selected = specification["normalGeneration"]
    ref = materialization["normalGenerationOriginal"]
    raw = custody.read(ref, 64 * MIB)
    expected = selected["originalReceipt"]
    whole(raw, (expected["bytes"], expected["sha256"], expected["gitBlob"]))
    original = json.loads(raw)
    require(original["schema"] == "hanlin-h6-hosted-original-generation-actual-v1"
            and original["status"] == "PASS_ORIGINAL_H6_HOSTED_GENERATION_AND_ACTUAL_METADATA_ONLY"
            and original["sourceCommit"] == selected["generationSourceCommit"]
            and original["sourceTree"] == selected["generationSourceTree"]
            and original["generatorInvocations"] == 1 and original["allOriginalGroupsClosed"] is True
            and original["cleanupErrors"] == [] and original["testsRun"] == original["productBuilds"] == 0
            and original["runtimeAcceptance"] is False,
            "The original generation outcome must retain its own literal source and scope")
    detail = original["originalGenerator"]
    actual = detail["command"]
    require(actual["status"] == "PASS_COMMAND" and actual["exitCode"] == 0
            and actual["ownedGroupObservationStatus"] == "ABSENT_ESRCH"
            and actual["witnessedDescendantClosure"]["closed"] is True
            and detail["originalLoopExpectedCalls"] == 19 and detail["originalLoopWorkers"] == 2
            and detail["printedReceipt"]["targets"] == 121 and len(detail["printedReceipt"]["products"]) == 52,
            "Whole original normal-profile generation/closure differs")
    adopted = selected["committedOutputs"]
    names = ("Package.swift", "docs/agent-sdk/unified-package-manifest.json")
    require(set(adopted) == set(names), "Both genuine full-profile outputs are required")
    for index, name in enumerate(names):
        command = base["command"](custody, receipt, "application-committed-output-" + str(index),
                                  app["originalEvidenceRoot"])
        require(command["argv"] == ["git", "--no-replace-objects", "-C", app["originalRunRoot"] + "/canonical-hanlin.git",
                                    "show", receipt["sdkRevision"] + ":" + name],
                "Original committed generator-output source command differs")
        path = app["originalEvidenceRoot"] + "/application-originals/committed-full-profile-" + str(index) + ".original"
        pin = adopted[name]
        whole(custody.read({"path": path, "bytes": pin["bytes"], "sha256": pin["sha256"]}),
              (pin["bytes"], pin["sha256"], pin["gitBlob"]))
        require(command["logBytes"] == pin["bytes"] and command["logSHA256"] == pin["sha256"],
                "Actual fetched committed output log differs")
    require(adopted[names[0]]["sha256"] == original["actualGeneratedPackage"]["sha256"]
            and adopted[names[1]]["sha256"] == detail["storedMetadataOriginal"]["sha256"],
            "Selected committed full outputs differ from the genuine generator result")
    selected_catalog = specification["nativeCatalog"]
    command = base["command"](custody, receipt, "application-committed-native-catalog",
                              app["originalEvidenceRoot"], exact=["git", "--no-replace-objects", "-C",
        app["originalRunRoot"] + "/canonical-hanlin.git", "show", receipt["sdkRevision"] + ":docs/native-artifacts.json"])
    path = app["originalEvidenceRoot"] + "/application-originals/committed-native-catalog.original.json"
    raw = whole(custody.read({"path": path, "bytes": selected_catalog["bytes"], "sha256": selected_catalog["sha256"]}),
                (selected_catalog["bytes"], selected_catalog["sha256"], selected_catalog["gitBlob"]))
    require(json.loads(raw)["state"] == "published" and command["logBytes"] == len(raw)
            and command["logSHA256"] == selected_catalog["sha256"],
            "The actual installed native catalog must be the original committed published catalog")


def original_commands(custody, receipt, app, state, base):
    root, source = app["originalEvidenceRoot"], app["originalSourceRoot"]
    labels = [row["name"] for row in receipt["commands"]]
    require(len(labels) == len(set(labels)) and 0 < len(labels) <= 1024,
            "Complete bounded unique Application command set required")
    materialization = state["materialization"]
    refs = {"original-application-install": materialization["originalCommand"]}
    refs.update({"original-application-check-" + stage:
                 materialization["checks"][stage]["originalCommand"] for stage in STAGES})
    require(set(refs) == set(OWNER_LABELS) and set(OWNER_LABELS) <= set(labels),
            "Original installer plus all four original checks are required")
    summaries = {}
    interpreter = None
    for label in labels:
        summary = next(row for row in receipt["commands"] if row["name"] == label)
        if label not in OWNER_LABELS:
            require("ownerSchema" not in summary, "Unknown original-owner command cannot use the Xcode record route")
            row = base["command"](custody, receipt, label, root)
            require(row["sourceCommit"] == receipt["sourceCommit"] and row["cwd"] == source,
                    "Actual outer command source identity differs")
            continue
        record = refs[label]
        directory = root + "/application-owned/" + label
        require(summary["ownerSchema"] == "original-73bb-Commands.run"
                and summary["originalResult"] == record["result"]
                and record["result"]["path"] == directory + "/result.json",
                "Literal original-owner summary/result binding differs")
        row = custody.json(record["result"])
        require(row["status"] == summary["status"] == row["commandStatus"] == "PASS_COMMAND"
                and row["exitCode"] == 0 and row["cwd"] == source
                and row["pid"] == row["pgid"] > 1 and row["cleanupErrors"] == row["termination"] == []
                and row["ownedGroupObservationStatus"] == "ABSENT_ESRCH"
                and row["ownedGroupPresentAfterExit"] is False
                and row["witnessedDescendantObservationRequested"] is True
                and row["witnessedDescendantClosure"]["closed"] is True
                and row["witnessedDescendantClosure"]["failures"] == [],
                "Original installer/check process or descendant closure did not succeed")
        maximum = 1800 if label == OWNER_LABELS[0] else 300
        allowance = 5 * GIB if label == OWNER_LABELS[0] else 512 * MIB
        require(0 < row["timeoutSeconds"] <= maximum and summary["phaseAllowanceBytes"] == allowance,
                "Original installer/check timeout or resource allowance differs")
        argv = row["argv"]
        require(isinstance(argv, list) and argv and isinstance(argv[0], str)
                and PurePosixPath(argv[0]).is_absolute() and PurePosixPath(argv[0]).name.startswith("python"),
                "Actual original Python interpreter is required")
        interpreter = argv[0] if interpreter is None else interpreter
        require(argv[0] == interpreter, "Original installer/check interpreter changed")
        expected = [interpreter, source + "/Tools/Hanlin/prepare_sdk.py", "--mode", "application-v1"]
        if label == OWNER_LABELS[0]:
            expected += ["--source", app["originalRunRoot"] + "/canonical-hanlin.git",
                "--application-contract", source + "/Tools/Hanlin/application-source.json",
                "--application-cache", app["originalRunRoot"] + "/application-native-cache"]
        else:
            expected += ["--check", "--application-contract", source + "/Tools/Hanlin/application-source.json"]
        require(argv == expected, "Literal original Application installer/check argv differs")
        for key, suffix in (("log", "/original.log"), ("processExit", "/process-exit.json"),
                            ("descendantTrace", "/descendants.original.jsonl"),
                            ("descendantClosure", "/witnessed-descendant-closure.json")):
            require(record[key]["path"] == directory + suffix, "Original owner file escaped its exact command role")
        raw = custody.read(record["log"], 64 * MIB)
        require(len(raw) == row["logBytes"] and base["digest"](raw) == row["logSHA256"],
                "Whole original installer/check log differs")
        exit_result = custody.json(record["processExit"])
        require(row["processExitReceipt"] == record["processExit"]
                and exit_result["status"] == "EXIT_RECORDED_PENDING_GROUP_OBSERVATION"
                and all(exit_result[key] == row[key] for key in
                        ("argv", "cwd", "pid", "pgid", "exitCode", "commandStatus", "timeoutSeconds",
                         "startedAt", "finishedAt", "logBytes", "logSHA256", "cleanupErrors", "termination")),
                "Original pre-observation exit receipt was changed or normalized")
        custody.read(record["descendantTrace"], 64 * MIB)
        require(custody.json(record["descendantClosure"]) == row["witnessedDescendantClosure"],
                "Literal original separate descendant closure differs")
        summaries[label] = {"original": record, "ownerSchema": summary["ownerSchema"],
                            "status": row["status"], "argv": argv}
    state["originalOwnedCommands"] = summaries


def sources_and_graph(custody, contract, receipt, state, base):
    app, spec = contract["app"], state["specification"]
    root, source = app["originalEvidenceRoot"], app["originalSourceRoot"]
    before_raw = custody.read(receipt["sourceBefore"], 32 * MIB)
    resolve_raw = custody.read(receipt["sourceAfterResolve"], 32 * MIB)
    require(resolve_raw == custody.read(receipt["sourceAfter"], 32 * MIB)
            == custody.read(receipt["intermediateSourceSnapshots"]["afterApp"], 32 * MIB)
            and receipt["intermediateSourceSnapshots"]["afterResolve"] == receipt["sourceAfterResolve"],
            "All original effective App/UI compiler source snapshots must remain equal")
    before, effective = json.loads(before_raw), json.loads(resolve_raw)
    require(before["commit"] == effective["commit"] == receipt["sourceCommit"] == app["source"]["commit"]
            and before["tree"] == effective["tree"] == receipt["sourceTree"] == app["source"]["tree"]
            and before["status"] == "" and effective["status"] == " M " + LOCK_PATH + "\n"
            and set(before["files"]) == set(effective["files"]) and len(before["files"]) > 1000
            and sorted(name for name in before["files"] if before["files"][name] != effective["files"][name]) == [LOCK_PATH],
            "Only the genuine complete resolver lock may differ from the clean source")
    for name, expected in base["REQUIRED_MOUNTED_SOURCES"].items():
        require(effective["files"].get(name, {}).get("sha256") == expected,
                "The actual original journey source was not compiled: " + name)
    for name, expected in spec["consumerManifests"].items():
        require(effective["files"][name] == {key: expected[key] for key in ("bytes", "sha256")},
                "The actual compiled consumer package/project input differs")
    resolution = custody.json(receipt["applicationResolution"], 64 * MIB)
    require(resolution["sourceBefore"] == receipt["sourceBefore"]
            and resolution["sourceAfterResolve"] == receipt["sourceAfterResolve"]
            and resolution["sourceAfter"] == receipt["sourceAfter"]
            and resolution["changedSourcePaths"] == [LOCK_PATH]
            and resolution["sourceFilesOtherThanLockUnchanged"] is True,
            "Genuine full Application resolution did not retain the actual compiler source join")
    generated = custody.read(resolution["generatedLock"], 4 * MIB)
    _, pins = state["helper"].graph_rows(generated, spec["approvedPins"])
    require(base["digest"](generated) == receipt["lockSHA256"] == effective["files"][LOCK_PATH]["sha256"]
            and len(generated) == effective["files"][LOCK_PATH]["bytes"],
            "Actual full resolver output differs from the effective compiler input")
    derived = app["originalRunRoot"] + "/app-derived"
    resolver = base["command"](custody, receipt, "resolve-original-application-graph", root, exact=[
        "xcodebuild", "-resolvePackageDependencies", "-project", source + "/Anytype.xcodeproj",
        "-scheme", "Anytype", "-clonedSourcePackagesDirPath", derived + "/SourcePackages"])
    require(resolution["resolverCommand"]["path"] == root + "/commands/resolve-original-application-graph/result.json"
            and resolver["logSHA256"] == resolution["resolverLog"]["sha256"],
            "The original full Application resolver command/log differs")
    checkout_summary = {}
    for stage in COMPILE_STAGES:
        proof = custody.json(resolution["checkoutProofs"][stage], 64 * MIB)
        workspace = json.loads(custody.read(proof["workspaceStateOriginal"], 64 * MIB))
        dependencies = workspace.get("object", {}).get("dependencies")
        require(isinstance(dependencies, list), "Whole original actual Xcode workspace dependencies are absent")
        found, local, used = {}, {}, set()
        for index, dependency in enumerate(dependencies):
            package = dependency.get("packageRef", {})
            name = package.get("identity")
            if name not in pins:
                location = package.get("location")
                require(isinstance(location, str) and location.startswith(source + "/")
                        and package.get("kind") in ("fileSystem", "localSourceControl") and name not in local,
                        "Unexpected remote or duplicate local Application identity")
                path = base["relative"](location[len(source) + 1:])
                require(not path.startswith("Dependencies/Hanlin/"), "Nested duplicate Hanlin package identity")
                local[name] = path
                continue
            require(name not in found and package.get("location") in spec["approvedPins"][name]["locations"]
                    and package.get("kind") == pins[name]["kind"], "Duplicate or relocated Application remote")
            subpath = dependency.get("subpath")
            require(isinstance(subpath, str) and subpath not in ("", ".", "..")
                    and PurePosixPath(subpath).name == subpath, "Original remote checkout subpath differs")
            actual_path = derived + "/SourcePackages/checkouts/" + subpath
            row = proof["checkouts"][name]
            revision = pins[name]["state"]["revision"]
            require(row == {"path": actual_path, "revision": revision, "packageRef": package}
                    and dependency.get("state", {}).get("checkoutState", {}).get("revision") == revision,
                    "Actual workspace state and complete remote checkout proof differ")
            prefix = ["git", "-c", "core.fsmonitor=false", "-c", "core.trustctime=true",
                      "--no-replace-objects", "-C", actual_path]
            label = "application-" + stage + "-" + str(index)
            head = base["command"](custody, receipt, label + "-head", root, exact=prefix + ["rev-parse", "HEAD"])
            head_log = {"path": root + "/commands/" + label + "-head/original.log",
                        "bytes": head["logBytes"], "sha256": head["logSHA256"]}
            require(custody.read(head_log).decode().strip() == revision, "Actual original checkout HEAD log differs")
            clean = base["command"](custody, receipt, label + "-status", root,
                                     exact=prefix + ["status", "--porcelain=v1", "--untracked-files=all"])
            require(clean["logBytes"] == 0 and clean["logSHA256"] == base["digest"](b""),
                    "Actual original dependency checkout was not clean")
            found[name], used = row, used | {label}
        require(found == proof["checkouts"] and set(found) == set(pins)
                and local == proof["localPackages"] == spec["expectedLocalPackages"],
                "Complete actual remote/local Application workspace graph differs")
        checkout_summary[stage] = {"checkouts": len(used), "locals": len(local),
            "originalProof": resolution["checkoutProofs"][stage],
            "workspaceStateOriginal": proof["workspaceStateOriginal"],
            "actualResolvedLockOriginal": proof["actualResolvedLockOriginal"],
            "liveOriginsUsedAsMetadataOnly": True}
    return before, effective, {"sourceMode": "application-v1", "historicalMain56Claimed": False,
        "originalSeed": resolution["originalSeed"], "authoredInputSeed": resolution["authoredInputSeed"],
        "generatedLock": resolution["generatedLock"], "remoteIdentities": len(pins),
        "checkouts": checkout_summary, "genuineResolverInvocations": 1,
        "onlyEffectiveSourceDelta": LOCK_PATH, "sixCopiedOriginals": state["stageCopies"]}


def sdk_inputs(custody, contract, receipt, state, base):
    # The historical imported map remains the companion comparison authority;
    # it is explicitly not asserted to be the Application's installed SDK.
    reference = contract["sdk"]["originalPhysicalMap"]
    raw = custody.read(reference)
    require(base["digest"](raw) == base["SDK_MAP_SHA"]
            and base["git_blob"](raw) == "39a3f7a0cd314a45e3e85d617052da751cee4d3d",
            "The original companion-side imported map differs")
    imported = json.loads(raw)
    require(imported["revision"] == base["SDK_COMMIT"] and imported["markerSHA256"] == base["SDK_MARKER"]
            and imported["files"] == len(imported["fileSHA256"]) == 1025
            and imported["logicalBytes"] == 42061885,
            "Historical companion comparison map membership differs")
    return imported, {"sourceMode": "application-v1", "revision": receipt["sdkRevision"],
        "originalInputJoin": state["inputJoin"], "materialization": receipt["currentApplicationMaterialization"],
        "originalOwnedCommands": state["originalOwnedCommands"],
        "applicationSourceContract": contract["app"]["application"]["sourceContract"],
        "legacy1025ScopeClaimed": False, "companionComparisonOriginal": reference,
        "fullProductAdmissionPerformedByThisInputJoin": False, "runtimeAcceptance": False}


def compatibility_application_source(custody, contract, receipt, proof):
    """Admit only the original SDK and the two explicitly reviewed one-path successors."""
    original = proof["sourceBases"]["applicationSDK"]
    selected = receipt["sdkRevision"]
    reference = contract.get("sourceCompatibilityInstallerFollower")
    native_reference = contract.get("sourceCompatibilityNativePreparationFollower")
    if selected == original:
        require(reference is None and native_reference is None,
                "An unused source follower cannot change the original SDK scope")
        return {"originalSDK": original, "selectedSDK": selected, "installerOnlyFollower": None,
                "nativePreparationFollower": None}
    installer_selected = "31e2b2e15ed7498cf9555235290abed8d5cb616f"
    require(selected in (installer_selected, "9e35545895e5da16fc7f8e961ee6d42cc75e2140")
            and isinstance(reference, dict),
            "A different Application SDK requires its own exact reviewed compatibility proof")
    raw = whole(custody.read(reference, MIB),
        (4243, "a22299831dc434250398f6fe8fa296ab2ae3e8e343887ed909c7bb800402c51e",
         "77e9e45e7e0b09559f9ba3ff3a02806325086e8e"))
    follower = json.loads(raw)
    require(follower["schema"] == "hanlin-cross-app-installer-only-source-follower-v1"
            and follower["status"] == "PASS_SOURCE_SCOPED_INSTALLER_ONLY_FOLLOWER"
            and follower["applicationSDK"] == {"originalCommit": original,
                "originalTree": "4236363959c793bb3c3693d1495b5c3aa17c0eeb",
                "commit": installer_selected, "tree": "8676e2e6629a29be658ae6a2667eb297e41f8ffc", "parents": [original]}
            and follower["originalCompatibility"] == {"bytes": 62855,
                "sha256": "e01b115d9df21ef7f91d60635fbcb7ad455ec1bf65c7a15b268564a9b9e8ebd1",
                "gitBlob": "664373089cd693ddd1cdb871544235b565c55d57"}
            and follower["allowedScopes"] == proof["allowedScopes"]
            and follower["disallowedClaims"] == proof["disallowedClaims"]
            and follower["companion"] == {"commit": proof["companionControlCandidate"]["sourceCommit"],
                "productSourceCommit": proof["sourceBases"]["companionProductSource"]}
            and all(value is None for value in follower["runtime"].values()),
            "Exact original compatibility and one-parent source-only follower required")
    changes = follower["changes"]
    require(len(changes) == 1 and changes[0]["path"] == "Scripts/SDK/install.py"
            and changes[0]["mode"] == "100755"
            and changes[0]["before"]["gitBlob"] == "fc238f8e2f161d3ec75a31012f6de837785edf42"
            and changes[0]["after"]["gitBlob"] == "d5997a4d4476c1374471df4c7659db61db1c95e0"
            and changes[0]["selectedExistingSource"] == "Scripts/ProductSplit/extension_inventory.py"
            and changes[0]["selectedExistingSourceGit"] == "c9d999f03373778da87bf19f28df5ca5428f2426"
            and changes[0]["wholeForwardReverse"] == "PASS"
            and all(follower["preserved"][key] == 0 for key in
                    ("changedCompiledOrRuntimeRows", "changedPublicProtocolRows", "changedManifestRows", "changedSDKTestRows")),
            "Only the authenticated existing-source installer selector is admitted")
    native_lineage = None
    if selected == installer_selected:
        require(native_reference is None, "An unused native-preparation follower is not admitted")
    else:
        require(isinstance(native_reference, dict)
                and isinstance(contract.get("sourceCompatibilityCompanionFollower"), dict),
                "The exact native-preparation and companion diagnostic followers must both be retained")
        native = json.loads(whole(custody.read(native_reference, MIB),
            (5031, "4a2abd80a70230b8089bca7243ae8bb79d6b2b8e585fcdabdc9d3bae1aa10da3",
             "f1d9d64a5e88d1ca553f03bf5b3b576881913157")))
        require(native["schema"] == "hanlin-cross-app-native-source-batch-follower-v1"
                and native["status"] == "PASS_SOURCE_SCOPED_NATIVE_INSTALLER_FOLLOWER"
                and native["applicationSDK"] == {"originalCommit": installer_selected,
                    "originalTree": "8676e2e6629a29be658ae6a2667eb297e41f8ffc",
                    "commit": selected, "tree": "72a88a9a39b3d17939a0c264fcfc7cf44fb032bb",
                    "parents": [installer_selected]}
                and native["originalCompatibility"] == follower["originalCompatibility"]
                and native["declaredMembership"]["gitBlob"] == "d99d8b0ca43a77e68db1cff338bfc774883c1fbd"
                and native["exactPredecessorFollowers"] == {
                    "SDKInstaller": "77e9e45e7e0b09559f9ba3ff3a02806325086e8e",
                    "companionDiagnostic": "899449bff40ea54336d6f1251d7524c5c7af52b5"}
                and native["companion"] == {**contract["companion"]["source"],
                    "productSourceCommit": proof["sourceBases"]["companionProductSource"]}
                and native["allowedScopes"] == proof["allowedScopes"]
                and native["disallowedClaims"] == proof["disallowedClaims"],
                "The exact one-parent native-source follower has another source or scope")
        changes = native["changes"]
        require(len(changes) == 1 and changes[0]["path"] == "Scripts/SDK/native_artifacts.py"
                and changes[0]["mode"] == "100755"
                and changes[0]["before"] == {"gitBlob": "22f7dd65008f82310aff83d623d51065906cb7f5",
                    "bytes": 51056, "sha256": "7077bb4a58244fd9655af78a91b10faf889521a4a30c1584734a7d8c1c809065"}
                and changes[0]["after"] == {"gitBlob": "a76e16ea0f318955da8ba92416b93384dfa19be3",
                    "bytes": 53764, "sha256": "a6b7fde371e7268b2ce38d88a926c6715ca63ff8560099489eaeaf09c7f23164"}
                and changes[0]["classification"] == "EXACT_NATIVE_SOURCE_OBJECT_TRANSPORT_ONLY"
                and native["preserved"]["receiverJoinRows"] == 18
                and native["preserved"]["pairedPhysicalRows"] == 16
                and native["preserved"]["companionPrimaryOnlyRows"] == 2
                and all(native["preserved"][key] == 0 for key in
                    ("changedCompiledOrRuntimeRows", "changedPublicProtocolRows", "changedManifestRows", "changedSDKTestRows"))
                and native["runtime"]["sourceOnly"] is True
                and all(value is None for key, value in native["runtime"].items() if key != "sourceOnly"),
                "The native-source follower cannot replace source rows, product evidence or runtime acceptance")
        native_lineage = {"reference": native_reference, "source": native["applicationSDK"],
            "repositoryPath": changes[0]["path"], "mode": changes[0]["mode"],
            "selectedSource": changes[0]["after"], "originalSource": changes[0]["before"],
            "actualInstalledGraphProductRuntimeConferred": False}
    return {"originalSDK": original, "selectedSDK": selected, "installerOnlyFollower": reference,
            "installerFollowerSDK": installer_selected, "nativePreparationFollower": native_lineage,
            "genericDescendantAcceptance": False, "compiledRowException": False}


def compatibility_companion_source(custody, contract, proof):
    """Keep the failed39a source and exact19a diagnostic sibling distinct."""
    original = proof["companionControlCandidate"]
    selected = contract["companion"]["source"]
    reference = contract.get("sourceCompatibilityCompanionFollower")
    if selected == {"commit": original["sourceCommit"], "tree": original["sourceTree"]}:
        require(reference is None, "An unused companion source follower is not admitted")
        return original, None
    require(selected == {"commit": "19a2914573ae281f2cb41510abd78e4543d63734",
                "tree": "3b9d810aa94619e679911d0cf54eee212a8d1ec5"} and isinstance(reference, dict),
            "A different companion requires its own exact reviewed compatibility proof")
    follower = json.loads(whole(custody.read(reference, MIB),
        (9878, "237d06883df462071aa12d6566145a16f8a311632ed994fe39bd0fc96bc479dc",
         "899449bff40ea54336d6f1251d7524c5c7af52b5")))
    source = follower["companion"]
    require(follower["schema"] == "hanlin-cross-app-companion-diagnostic-source-follower-v1"
            and follower["status"] == "PASS_SOURCE_SCOPED_DIAGNOSTIC_ONLY_FOLLOWER"
            and source == {"previousCommit": original["sourceCommit"], "previousTree": original["sourceTree"],
                **selected, "parents": [original["soleParent"]],
                "productSourceCommit": proof["sourceBases"]["companionProductSource"],
                "relationship": "EXACT_SIBLINGS_OF_4F_NOT_ANCESTRY_WAIVER"}
            and follower["originalCompatibility"]["gitBlob"] == "664373089cd693ddd1cdb871544235b565c55d57"
            and follower["installerFollower"]["gitBlob"] == "77e9e45e7e0b09559f9ba3ff3a02806325086e8e"
            and follower["declaredMembership"]["gitBlob"] == "d99d8b0ca43a77e68db1cff338bfc774883c1fbd"
            and follower["allowedScopes"] == proof["allowedScopes"]
            and follower["disallowedClaims"] == proof["disallowedClaims"]
            and follower["preserved"]["receiverJoinRows"] == 18
            and follower["preserved"]["pairedPhysicalRows"] == 16
            and follower["preserved"]["companionPrimaryOnlyWitnesses"] == 2
            and all(follower["preserved"][key] == 0 for key in
                ("changedCompiledOrRuntimeRows", "changedPublicProtocolRows", "changedManifestRows", "changedSDKTestRows"))
            and follower["runtime"]["product"] is follower["runtime"]["crossAppAcceptance"] is None
            and follower["runtime"]["actualNewDiagnosticResult"] is None
            and follower["runtime"]["original39aOverall"] == "FAIL"
            and follower["runtime"]["original39aPairedWitnessedClosure"] is False,
            "Diagnostic source classification cannot become product, closure or runtime acceptance")
    replacements = {
        "Scripts/ProductSplit/sdk_mini_composition.py": (153911,
            "a6abe65d6e2a65c61deb998aa090a0e8558ae064d891d3180a7e836e118c0183",
            "eadeaec40d2cb23f772896ed3cae910ddda4cb34"),
        "Scripts/ProductSplit/sdk_mini_composition_inputs.json": (1509228,
            "afa230da11b2d66ac1ca27a720ff7eba01146a2c7e8225ef3c9e479213c5997e",
            "9d8e1c56f712136cb626d5de8293782f52eb106f"),
        "Scripts/Runtime/current_preparation_reuse.py": (76042,
            "60c43d0165228b71a93809f0a9d0904a31d5f8951f61ee4336c53c3fbe5902c9",
            "80614bbe5ec2f03caef946360f2ce96468f5b8dc"),
    }
    diagnostic = follower["processDiagnosticDifference"]
    require(diagnostic == follower["processDiagnosticCorrection"]["runner"]
            and diagnostic["path"] == "Scripts/ProductSplit/run_paired_acceptance.py"
            and diagnostic["mode"] == "100644"
            and diagnostic["before"] == {"bytes": 123158,
                "sha256": "d13dd6305374a9bfa585d5eaabdbee6ab48c64a4dee708d1b233a83b70dded95",
                "gitBlob": "cc704a7cee2302a15ef3b0b00824dddceec9fdf2"}
            and diagnostic["after"] == {"bytes": 128139,
                "sha256": "e8f80814d5894a9075b4830d0727cdc133fdee9b84cc38e52e3ff8364f72c0c7",
                "gitBlob": "cf55338be9916c667c51536e63f0079bff65f730"},
            "Only the exact diagnostic-only paired runner source is admitted")
    original_rows = {row["path"]: row for row in original["sourcePaths"]}
    changes = {row["path"]: row for row in follower["selectedChanges"]}
    require(len(original_rows) == 7 and len(changes) == len(follower["selectedChanges"]) == 4
            and set(changes) == set(replacements) | {diagnostic["path"]}
            and diagnostic["path"] not in original_rows,
            "The exact three control replacements and separate diagnostic row are required")
    rows = []
    for row in original["sourcePaths"]:
        name = row["path"]
        if name in replacements:
            size, sha256, git = replacements[name]
            change = changes[name]
            require(change["mode"] == row["mode"] == "100644"
                    and change["beforeGitBlob"] == row["identity"]["gitBlob"]
                    and change["afterGitBlob"] == git
                    and change["classification"] == "EXACT_CONTROL_SOURCE_AND_RECEIPT_BINDING",
                    "A companion control change lacks its exact before/after source identity")
            rows.append({**row, "identity": {"bytes": size, "sha256": sha256, "gitBlob": git}})
        else:
            rows.append(row)
    change = changes[diagnostic["path"]]
    require(change["mode"] == diagnostic["mode"]
            and change["beforeGitBlob"] == diagnostic["before"]["gitBlob"]
            and change["afterGitBlob"] == diagnostic["after"]["gitBlob"]
            and change["classification"] == "DIAGNOSTIC_ONLY_PROCESS_OBSERVATION",
            "The paired diagnostic source cannot become a general control-path exception")
    rows.append({"path": diagnostic["path"], "mode": diagnostic["mode"], "change": "M",
                 "identity": diagnostic["after"]})
    active = follower["activeSpecification"]
    require(active["gitBlob"] == replacements["Scripts/ProductSplit/sdk_mini_composition_inputs.json"][2]
            and active["approvedInactiveGitBlob"] == "5476de6318efcba9ac05be82e2819e3165809373"
            and active["onlyActivationDifference"] == {"path": "/ready", "before": False, "after": True},
            "The new companion specification must retain its original one-Boolean activation")
    candidate = {"sourceCommit": selected["commit"], "sourceTree": selected["tree"],
        "soleParent": original["soleParent"], "sourcePaths": rows,
        "changedProductionPaths": [], "changedTestMethods": [], "runtimeResult": None}
    lineage = {"reference": reference, "source": source, "selectedControlPaths": len(rows),
        "processDiagnosticDifference": diagnostic,
        "originalFailure": follower["processDiagnosticCorrection"]["originalFailure"],
        "genericDescendantAcceptance": False, "oldFailurePromoted": False,
        "productOrRuntimeAcceptanceConferred": False}
    return candidate, lineage


def source_compatibility(custody, contract, receipt, state, producer, base):
    """Join the finite original cross-app boundary, without declaring SDK equality."""
    reference = contract["sourceCompatibilityProof"]
    raw = whole(custody.read(reference, 2 * MIB),
        (62855, "e01b115d9df21ef7f91d60635fbcb7ad455ec1bf65c7a15b268564a9b9e8ebd1",
         "664373089cd693ddd1cdb871544235b565c55d57"))
    proof = json.loads(raw)
    allowed = ["MINIAPPS_BRIDGE_SCHEMA_V1", "MINIAPP_AUTHORING_TRANSFER_ORIGINAL",
               "UNCHANGED_NATIVESCRIPT_AND_SCRIPTWIDGET_INTERFACES", "ORIGINAL_REMOTE_COMPACT_AGENT_CONFIGURATION"]
    excluded = ["FULL_1025_SOURCE_EQUALITY", "IDENTICAL_COMPILED_SDK_OR_ABI", "APPLICATION_LOCAL_LLM_EXECUTION",
        "APPLICATION_AGENT_PRESET_OR_AGENTSESSION_BEHAVIOR", "GENUINE_APPLICATION_DEPENDENCY_RESOLUTION",
        "COMPANION_BUILD_OR_CROSS_APP_RUNTIME_ACCEPTANCE"]
    source = proof["sourceBases"]
    candidate, companion_source = compatibility_companion_source(custody, contract, proof)
    companion = contract["companion"]
    application_source = compatibility_application_source(custody, contract, receipt, proof)
    native_follower = application_source["nativePreparationFollower"]
    if native_follower is not None:
        require(state["sourceContract"]["bootstrap"][native_follower["repositoryPath"]]
                == native_follower["selectedSource"],
                "The actual Application source contract did not select the exact native-preparation follower")
    require(proof["schema"] == "hanlin-cross-app-source-compatibility-v1"
            and proof["status"] == "PASS_SOURCE_SCOPED_CROSS_APP_COMPATIBILITY"
            and proof["allowedScopes"] == allowed and proof["disallowedClaims"] == excluded
            and application_source["selectedSDK"] == receipt["sdkRevision"] == state["sourceContract"]["revision"]
            and source["companionProductSource"] == producer["binding"]["source"]["companionPredecessor"]["commit"]
            and source["historicalPackagesV1Import"] == base["SDK_COMMIT"]
            and candidate["sourceCommit"] == companion["source"]["commit"]
            and candidate["sourceTree"] == companion["source"]["tree"]
            and candidate["soleParent"] == source["companionProductSource"]
            and candidate["changedProductionPaths"] == candidate["changedTestMethods"] == []
            and candidate["runtimeResult"] is None,
            "The scoped source proof does not bind these two independently admitted products")
    require(producer["proof"]["focusedAcceptance"]["status"] == "REUSED_VERIFIED_UNMODIFIED_FIVE_PASS"
            and proof["requiredProductAdmission"]["companion"] is None
            and proof["requiredProductAdmission"]["application"] is None
            and proof["requiredProductAdmission"]["pairedRuntime"] is None
            and all(value is False for value in proof["execution"].values()),
            "A source compatibility proof cannot become either product or runtime receipt")
    before, after = producer["sourceBefore"], producer["sourceAfter"]
    for selected in candidate["sourcePaths"]:
        expected = {**selected["identity"], "mode": selected["mode"]}
        for snapshot in (before, after):
            require({key: snapshot["rows"][selected["path"]][key]
                     for key in ("bytes", "sha256", "gitBlob", "mode")} == expected,
                    "Actual companion control source differs from the scoped source proof")
    join = proof["receiverJoin"]
    require(join["schema"] == "hanlin-cross-app-source-rows-v1"
            and join["applicationDestination"] == "Dependencies/Hanlin"
            and join["noAbsentPhysicalRowInference"] is True and len(join["rows"]) == 18,
            "Complete finite original boundary-row selection required")
    only_source = {name: row for name, row in join["rows"].items()
                   if row["companionEvidence"] != "PAIRED_SOURCE_BEFORE_AFTER_ROW"}
    require(set(contract["compatibilityPrimarySources"]) == set(only_source),
            "Both explicitly source-only companion witnesses must be bound")
    materialization = state["materialization"]
    stages = {"installed": materialization["installed"], **materialization["checks"]}
    physical = {stage: custody.json(row["physicalSource"], 64 * MIB) for stage, row in stages.items()}
    installed_paths = {stage: custody.json(row["originals"]["installation"], 64 * MIB)["sourcePaths"]
                       for stage, row in stages.items()}
    physical_companion, declared_source_only, application_rows = [], [], []
    for name, selected in join["rows"].items():
        require(selected["applicationTrackedSourceKey"] == selected["companionSourceKey"] == name
                and selected["applicationInstalledRelativePath"] == "Dependencies/Hanlin/" + name
                and selected["applicationPhysicalMode"] == int(selected["application"]["mode"], 8) & 0o777,
                "Original installed-path/Git-mode mapping differs")
        expected = selected["application"]
        for stage, observed in physical.items():
            require(any(name == path or name.startswith(path + "/") for path in installed_paths[stage]),
                    "Actual selected13 sourcePaths omitted a required boundary file: " + name)
            tracked, inventory = observed["trackedSourceJoin"][name], observed["inventory"][name]
            require(tracked["gitBefore"]["gitBlob"] == tracked["physicalGitBlob"] == expected["gitBlob"]
                    and tracked["gitBefore"]["mode"] == expected["mode"]
                    and tracked["bytes"] == inventory["bytes"] == expected["bytes"]
                    and tracked["sha256"] == inventory["sha256"] == expected["sha256"]
                    and tracked["mode"] == inventory["mode"] == selected["applicationPhysicalMode"]
                    and inventory["kind"] == "file",
                    "Actual installed Application boundary source differs at " + stage + ": " + name)
        application_rows.append(name)
        if selected["companionEvidence"] == "PAIRED_SOURCE_BEFORE_AFTER_ROW":
            for snapshot in (before, after):
                require({key: snapshot["rows"][name][key] for key in ("bytes", "sha256", "gitBlob", "mode")}
                        == selected["companion"], "Actual paired boundary source differs: " + name)
            physical_companion.append(name)
        else:
            require(selected["companionEvidence"] in
                    ("PRIMARY_SOURCE_ONLY_NO_PAIRED_PHYSICAL_ROW", "APPLICATION_ONLY_PUBLISHER_SOURCE")
                    and selected["companionCompilerCustodyClaimed"] is False
                    and name not in before["rows"] and name not in after["rows"],
                    "A source-only declaration cannot substitute a missing compiler snapshot")
            witness = contract["compatibilityPrimarySources"][name]
            expected = selected["companion"]
            require(witness["repositoryPath"] == name
                    and witness["sourceCommit"] == source["companionProductSource"],
                    "Primary source-only witness has another origin")
            whole(custody.read(witness, 2 * MIB), (expected["bytes"], expected["sha256"], expected["gitBlob"]))
            declared_source_only.append({"path": name, "role": selected["companionEvidence"],
                                         "reference": witness, "pairedCompilerCustodyClaimed": False})
    require(len(physical_companion) == 16 and len(declared_source_only) == 2,
            "The frozen physical/source-only split changed")
    return {"schema": "pinkha-actual-application-companion-source-boundary-v1",
        "status": "ADMITTED_SCOPED_SOURCE_BOUNDARY_RUNTIME_NOT_RUN", "proof": reference,
        "applicationSDK": receipt["sdkRevision"], "companionSource": companion["source"],
        "applicationSourceLineage": application_source, "companionSourceLineage": companion_source,
        "allowedScopes": allowed, "disallowedClaims": excluded,
        "applicationInstalledRows": application_rows, "applicationOriginalStages": sorted(physical),
        "companionPhysicalRows": physical_companion, "companionSourceOnlyRows": declared_source_only,
        "consumedDifferences": [name for name, row in join["rows"].items() if row["application"] != row["companion"]],
        "globalSDKEqualityClaimed": False, "identicalCompiledABIClaimed": False,
        "eitherProductAdmissionReplaced": False, "runtimeAcceptance": False}
