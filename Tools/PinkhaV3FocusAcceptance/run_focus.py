#!/usr/bin/env python3
"""Run exact current focus23/39 through original current App/lifecycle gates.

The source-bound original22/34 contract remains unchanged. This explicit current
scope uses the actual a8fed App producer, a new owned iPad and the original full
focus-suite enumeration/result/argument predicates and300/600-second allowances.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import platform
import plistlib
import signal
import sys
import time
import uuid

sys.dont_write_bytecode = True
import current_focus as focus


def execute(args):
    api = focus.load_api(args.api)
    require = api.require
    require(platform.system() == "Darwin" and platform.machine() == "arm64",
            "Actual Apple Silicon Mac required")
    base_raw = api.raw(args.base_admission)
    require(api.sha(base_raw) == args.base_admission_sha256, "Original base App admission changed")
    base = api.decode(base_raw)
    require(base.get("schema") == "pinkha-v3-existing-app-units-admission-v1"
            and base.get("sourceCommit") == focus.APP and base.get("apiCommit") == focus.UI
            and base.get("apiSHA256") == focus.API_SHA
            and base.get("producerKind") == "PINKHA_SHIRA_V3"
            and base.get("executionEnvironment") == "SentinelX-owned-Mac"
            and base.get("buildConfiguration") == "Debug-Anytype",
            "Actual current a8fed App admission required")
    source, root = Path(base["sourceRoot"]), args.root
    require(source.is_absolute() and source.resolve() == source
            and api.git(source, "rev-parse", "HEAD").decode().strip() == focus.APP
            and not api.git(source, "status", "--porcelain", "--untracked-files=no").strip(),
            "Current clean physical a8fed App source required")
    tool_proof = focus.verify_tools(api, source, args.tool_commit)
    scope = focus.load_scope()
    limits_raw = api.raw(args.resource_limits)
    require(api.sha(limits_raw) == args.resource_limits_sha256, "Actual resource-limit input changed")
    limits = api.validate_limits(api.decode(limits_raw))
    require(root.is_absolute() and root.parent.resolve() == root.parent
            and root.parent.is_dir() and not root.exists() and not root.is_relative_to(source),
            "Fresh private execution root outside App source required")
    row = base["build"]
    process, terminal = (api.decode(api.pinned(row[key])) for key in ("process", "result"))
    actual_build = api.validate_terminal_build(process, terminal, commit=focus.APP, kind="app")
    require(not root.is_relative_to(Path(actual_build["derivedData"])),
            "Focus evidence must not modify retained build Products")
    transition = focus.load_source_transition(api).validate(
        api, source, Path(row["process"]["path"]).parent, process, terminal)
    require(base.get("currentSourceQualification") == transition,
            "Current focus admission must retain the actual a8fed SDK consumer transition")
    admission = {name: copy.deepcopy(base[name]) for name in
                 ("sourceRoot", "sourceCommit", "producerKind", "executionEnvironment",
                  "buildConfiguration", "toolchain", "dependencies", "build", "currentSourceQualification")}
    admission.update(schema="pinkha-v3-current-focus-admission-v1", profile=scope["profile"],
                     toolCommit=args.tool_commit, sourceMapSHA256=focus.MAP_SHA,
                     resourceLimits=limits, deviceFamily="ipad", deviceType=args.device_type,
                     appLanguage="en", appearance=args.appearance,
                     baseAdmission={"path": str(args.base_admission), "bytes": len(base_raw), "sha256": api.sha(base_raw)})
    root.mkdir(mode=0o700)
    evidence = root / "evidence"
    api.write_bytes(evidence / "base-admission.json", base_raw)
    api.write(evidence / "admission.json", admission)
    api.write_bytes(evidence / "resource-limits.json", limits_raw)
    api.write(evidence / "tool-source.json", tool_proof)
    shared, helpers, hooks, _startup, _generator = api.original_apis(source, focus.APP, root / "originals")
    toolchain = api.validate_toolchain(admission["toolchain"])
    commands = api.current_commands(shared.Commands, root / "commands", source, limits,
                                    toolchain["developerDirectory"])
    result = {
        "schema": "pinkha-v3-current-focus-execution-v1", "status": "FAIL", "profile": scope["profile"],
        "sourceCommit": focus.APP, "sourceMapSHA256": focus.MAP_SHA,
        "expectedMethods": 23, "expectedArgumentCases": 39,
        "currentSourceQualification": transition,
        "historical22x34Modified": False, "appBuilds": 0, "uiBuilds": 0,
        "releaseAccepted": False, "fullMatrixAccepted": False, "physicalDevice": "NOT_RUN",
    }
    built, consumer, source_inputs = {}, None, {}
    directory = evidence / "lanes/focus23"
    previous = {number: signal.getsignal(number) for number in (signal.SIGTERM, signal.SIGINT)}
    def interrupted(number, _frame):
        raise KeyboardInterrupt("owned focus controller interrupted: " + str(number))
    for number in previous:
        signal.signal(number, interrupted)
    try:
        require(terminal.get("a2uiOriginalInputsUnchanged") is True
                and terminal.get("ownedCompilerReturnComplete") is True
                and terminal.get("ownedCompilerObservations") == [[], []]
                and terminal.get("closureReadErrors") == [], "Original App input/physical return required")
        result["actualToolchain"] = api.observe_toolchain(commands, toolchain)
        result["dependencies"] = api.validate_dependency_files(admission, source, helpers)
        result["dependencyProducerBinding"] = api.bind_dependency_producer(result["dependencies"], terminal)
        def read_original(relative):
            raw = api.tracked_bytes(source, focus.APP, relative)
            source_inputs[relative] = raw
            api.write_bytes(root / "focus-originals" / relative, raw)
            return raw
        selected = focus.create_profile(scope, read_original)
        contract = focus.current_contract(scope, selected, read_original(scope["source"]["path"]))
        binding_proof = focus.bind_original_focus_hooks(hooks, read_original(focus.HOST_PATH), selected)
        api.write(evidence / "current-focus-source.json", {
            "contract": contract, "originalSources": selected.original_sources, "binding": binding_proof,
        })
        built["app"] = api.admit_build(row, kind="app", source=source, commit=focus.APP,
                                      shared=shared, commands=commands, root=root)
        app = built["app"]["products"] / "Debug-Anytype-iphonesimulator/Anytype.app"
        require(plistlib.loads(api.raw(app / "Info.plist"))["CFBundleIdentifier"] == api.BUNDLE,
                "Original App bundle identity differs")
        commands.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(app)],
                     "verify-original-app", 120)
        result["originalSDKCheck"] = api.check_original_sdk(commands, source)
        log, _ = commands.run(["xcrun", "simctl", "list", "--json"], "actual-simulator-inventory", 60)
        inventory = api.decode(api.raw(log))
        runtimes = [value for value in inventory["runtimes"] if value.get("identifier") == api.RUNTIME]
        devices = [value for value in inventory["devicetypes"] if value.get("identifier") == args.device_type]
        require(len(runtimes) == len(devices) == 1 and runtimes[0].get("isAvailable") is True
                and runtimes[0].get("version") == api.OS_VERSION
                and runtimes[0].get("buildversion") == api.OS_BUILD
                and devices[0].get("name", "").startswith("iPad"),
                "Original available iOS27.0/build24A434 iPad scope required")
        supported = {value["identifier"] if isinstance(value, dict) else value
                     for value in runtimes[0].get("supportedDeviceTypes", [])}
        require(not supported or args.device_type in supported, "Unsupported actual runtime/device pairing")
        result["actualConfiguration"] = {"runtime": runtimes[0], "device": devices[0]}
        binding = {"sourceSHA": focus.APP, "runID": str(time.time_ns() // 1000),
                   "runAttempt": "1", "nonce": uuid.uuid4().hex}
        result["binding"], result["bindingIdentityKind"] = binding, "unique local receipt identity; not a GitHub Actions run ID"
        consumer = hooks["OriginalConsumerHooks"]()
        consumer.root, consumer.source, consumer.admission = root, source, admission
        consumer.commands, consumer.built, consumer.app = commands, built, app
        consumer.binding, consumer.helpers = binding, helpers
        consumer.carriers = helpers["run_ui27"].code_carriers(app)
        consumer.devices, consumer.invoked_devices, consumer.current = [], set(), None
        directory.mkdir(parents=True, mode=0o700)
        udid, _ = consumer.create("focus23", directory, editor=False)
        methods = [identifier.removeprefix(api.NATIVE + "/") for identifier in contract["compiled_identifiers"]]
        outcome, _ = consumer.stage(directory, "current-focus23", udid, methods, {},
                                    target=api.NATIVE, allowance=300, host_contract=contract)
        cases = outcome["actualHostCases"]
        require(outcome.get("status") == "PASS" and cases["actual_method_count"] == 23
                and cases["declared_case_count"] == 39, "Current named/argument execution incomplete")
        for relative, raw in source_inputs.items():
            require(api.tracked_bytes(source, focus.APP, relative) == raw,
                    "Focus source changed during execution: " + relative)
        focus.verify_tools(api, source, args.tool_commit)
        require(api.raw(args.base_admission) == base_raw and api.raw(args.resource_limits) == limits_raw,
                "Dispatch inputs changed during execution")
        result.update(status="PASS_CURRENT_FOCUS23_39", actual=outcome,
                      passedMethodCount=23, passedArgumentCaseCount=39)
    except BaseException as error:
        result["firstFailure"] = shared.error(error)
    finally:
        errors = []
        if consumer:
            for udid in consumer.devices:
                try:
                    result["retainedPrivateWitnesses"] = consumer.preserve(udid, directory, "focus23")
                except BaseException as error:
                    errors.append({"phase": "preserve", **shared.error(error)})
                try:
                    commands.run(["xcrun", "simctl", "shutdown", udid], "focus23-final-shutdown", 60, capacity=False)
                except BaseException as error:
                    errors.append({"phase": "owned-shutdown", **shared.error(error)})
        for group in commands.groups:
            try:
                if group not in commands.absent_groups and commands.present(group):
                    commands.stop(group)
            except BaseException as error:
                errors.append({"phase": "owned-process-group", "group": group, **shared.error(error)})
        try:
            result["ownedGroups"] = hooks["observe_owned_groups"](commands)
        except BaseException as error:
            result["ownedGroups"] = {"status": "FAIL", **shared.error(error)}
            errors.append({"phase": "owned-group-observation", **shared.error(error)})
        for kind, value in built.items():
            try:
                shared.product_integrity(value)
            except BaseException as error:
                errors.append({"phase": kind + "-products", **shared.error(error)})
        if errors or result["ownedGroups"]["status"] != "PASS":
            result["status"] = "FAIL"
        result["cleanupErrors"], result["finishedAt"] = errors, time.time()
        try:
            api.write(evidence / "RESULT.json", result)
        finally:
            for number, handler in previous.items():
                signal.signal(number, handler)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-admission", type=Path, required=True)
    parser.add_argument("--base-admission-sha256", required=True)
    parser.add_argument("--api", type=Path, required=True)
    parser.add_argument("--tool-commit", required=True)
    parser.add_argument("--device-type", required=True)
    parser.add_argument("--appearance", choices=("light", "dark"), required=True)
    parser.add_argument("--resource-limits", type=Path, required=True)
    parser.add_argument("--resource-limits-sha256", required=True)
    parser.add_argument("--root", type=Path, required=True)
    result = execute(parser.parse_args())
    print(json.dumps({key: result.get(key) for key in
                      ("status", "profile", "passedMethodCount", "passedArgumentCaseCount", "firstFailure", "cleanupErrors")}))
    return 0 if result["status"] == "PASS_CURRENT_FOCUS23_39" else 1


if __name__ == "__main__":
    raise SystemExit(main())
