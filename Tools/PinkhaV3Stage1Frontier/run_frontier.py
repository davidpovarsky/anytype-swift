#!/usr/bin/env python3
"""Run one current Stage1 frontier lane through the original real Apple gates."""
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
import frontier
import inspector


def execute(args):
    api = frontier.load_api(args.api)
    require = api.require
    require(platform.system() == "Darwin" and platform.machine() == "arm64",
            "Actual Apple Silicon Mac required")
    base_raw = api.raw(args.base_admission)
    require(api.sha(base_raw) == args.base_admission_sha256, "Actual base admission bytes changed")
    base = api.decode(base_raw)
    require(base.get("schema") == "pinkha-combined-host-acceptance-admission-v1"
            and base.get("producerKind") == "PINKHA_SHIRA_V3"
            and base.get("executionEnvironment") == "SentinelX-owned-Mac"
            and base.get("sourceCommit") == frontier.APP and base.get("uiSourceCommit") == frontier.UI
            and base.get("buildConfiguration") == "Debug-Anytype",
            "Current a8fed/c34 App and UI producer admission required")
    scope = frontier.load_scope()
    inspector_lane = args.lane in inspector.LANES
    selected = inspector.select(scope, args.lane) if inspector_lane else frontier.select(scope, args.lane)
    require(inspector_lane == (args.current49d_originals is not None),
            "Only Inspector lanes require their exact original current49d native inputs")
    require(base.get("appLanguage") in ({"en", "he"} if args.lane == "editor-remainder" else {"en"})
            and base.get("appearance") in {"light", "dark"}
            and base.get("deviceFamily") in {"iphone", "ipad"},
            "Exact actual language/appearance/device scope required")
    source, root = Path(base["sourceRoot"]), args.root
    require(source.is_absolute() and source.resolve() == source
            and api.git(source, "rev-parse", "HEAD").decode().strip() == frontier.APP
            and not api.git(source, "status", "--porcelain", "--untracked-files=no").strip(),
            "Clean actual current App source required")
    tools = frontier.verify_tools(api, source, args.tool_commit)
    tools["inspectorExtension"] = inspector.verify_tool(api, source, args.tool_commit)
    limits_raw = api.raw(args.resource_limits)
    require(api.sha(limits_raw) == args.resource_limits_sha256, "Actual resource budget bytes changed")
    limits = api.validate_limits(api.decode(limits_raw))
    actual = {}
    for kind, commit in (("app", frontier.APP), ("ui", frontier.UI)):
        row = base["builds"][kind]
        actual[kind] = api.validate_terminal_build(api.decode(api.pinned(row["process"])),
            api.decode(api.pinned(row["result"])), commit=commit, kind=kind)
    row = base["builds"]["app"]
    transition = frontier.load_transition(api).validate(api, source, Path(row["process"]["path"]).parent,
        api.decode(api.pinned(row["process"])), api.decode(api.pinned(row["result"])))
    require(base.get("currentSourceQualification") == transition,
            "Current consumer SDK qualification must remain bound to its original producer")
    require(root.is_absolute() and root.parent.is_dir() and root.parent.resolve() == root.parent
            and not root.exists() and not root.is_relative_to(source)
            and all(not root.is_relative_to(Path(value["derivedData"])) for value in actual.values()),
            "Fresh private execution root outside source/Products required")
    admission = copy.deepcopy(base)
    admission.update(methods=selected["selectors"], lane=args.lane,
        frontierProfile=scope["profile"], frontierToolCommit=args.tool_commit,
        frontierSourceMapSHA256=frontier.MAP_SHA, resourceLimits=limits,
        baseAdmission={"path": str(args.base_admission), "bytes": len(base_raw), "sha256": api.sha(base_raw)})
    admission_raw = (json.dumps(admission, indent=2, sort_keys=True) + "\n").encode()
    root.mkdir(mode=0o700)
    evidence = root / "evidence"
    api.write_bytes(evidence / "admission.json", admission_raw)
    api.write_bytes(evidence / "base-admission.json", base_raw)
    api.write_bytes(evidence / "resource-limits.json", limits_raw)
    api.write(evidence / "tool-source.json", tools)
    shared, helpers, hooks, startup, generator = api.original_apis(source, frontier.APP, root / "originals")
    toolchain = api.validate_toolchain(admission["toolchain"])
    commands = api.current_commands(shared.Commands, root / "commands", source, limits,
                                    toolchain["developerDirectory"])
    result = {"schema": "pinkha-v3-current-stage1-frontier-execution-v1", "status": "FAIL",
        "sourceCommit": frontier.APP, "uiSourceCommit": frontier.UI, "lane": args.lane,
        "selectedMethods": selected["selectors"], "expectedMethodCount": len(selected["selectors"]),
        "currentSourceQualification": transition, "sourceMapSHA256": frontier.MAP_SHA,
        "appBuilds": 0, "uiBuilds": 0, "releaseAccepted": False, "fullMatrixAccepted": False,
        "physicalDevice": "NOT_RUN", "visualReview": "PENDING", "historicalIntakeModified": False}
    built, consumer, runtime_binding = {}, None, None
    directory = evidence / "lanes" / args.lane
    previous_signals = {s: signal.getsignal(s) for s in (signal.SIGINT, signal.SIGTERM)}
    def interrupted(number, _frame):
        raise KeyboardInterrupt("owned frontier controller interrupted: " + str(number))
    for number in previous_signals:
        signal.signal(number, interrupted)
    try:
        result["actualToolchain"] = api.observe_toolchain(commands, toolchain)
        result["sourceScope"] = frontier.verify_sources(api, source, scope)
        result["dependencies"] = api.validate_dependency_files(admission, source, helpers)
        result["dependencyProducerBinding"] = api.bind_dependency_producer(
            result["dependencies"], api.decode(api.pinned(admission["builds"]["app"]["result"])))
        for kind, commit in (("app", frontier.APP), ("ui", frontier.UI)):
            built[kind] = api.admit_build(admission["builds"][kind], kind=kind, source=source,
                                         commit=commit, shared=shared, commands=commands, root=root)
        result["uiCopy"] = api.validate_ui_copy(admission["builds"]["ui"], source, frontier.APP, frontier.UI,
            root / "ui-source-replay", generator, shared.inventory)
        require(Path(result["uiCopy"]["generatedProject"]) == Path(actual["ui"]["project"]),
                "UI producer did not compile the verified whole current copy")
        app = built["app"]["products"] / "Debug-Anytype-iphonesimulator/Anytype.app"
        runner = built["ui"]["products"] / "Debug-Anytype-iphonesimulator/PinkhaStage1AcceptanceUITests-Runner.app"
        require(plistlib.loads(api.raw(app / "Info.plist"))["CFBundleIdentifier"] == api.BUNDLE
                and plistlib.loads(api.raw(runner / "Info.plist"))["CFBundleIdentifier"] ==
                    "com.gloiiire.PinkhaStage1AcceptanceUITests.xctrunner", "Actual App/runner bundle differs")
        for kind, selector in (("app", api.NATIVE + "/" + selected["preparation"] + "()"),
                               ("ui", api.UI + "/" + selected["selectors"][0])):
            _, proof = shared.bind_descriptor(built[kind], app, selector, {})
            api.write(evidence / (kind + "-original-descriptor-preflight.json"), proof)
        for kind, bundle in (("app", app), ("ui", runner)):
            commands.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(bundle)],
                         "verify-" + kind + "-signature", 120)
        result["installedSDKCheck"] = api.check_original_sdk(commands, source)
        log, _ = commands.run(["xcrun", "simctl", "list", "--json"], "actual-simulator-inventory", 60)
        inventory = api.decode(api.raw(log))
        runtimes = [r for r in inventory["runtimes"] if r.get("identifier") == api.RUNTIME]
        devices = [d for d in inventory["devicetypes"] if d.get("identifier") == admission["deviceType"]]
        require(len(runtimes) == len(devices) == 1 and runtimes[0].get("isAvailable") is True
                and runtimes[0].get("version") == api.OS_VERSION and runtimes[0].get("buildversion") == api.OS_BUILD,
                "Exact original iOS27.0/24A434 runtime required")
        family = "iphone" if devices[0]["name"].startswith("iPhone") else "ipad" if devices[0]["name"].startswith("iPad") else None
        require(family == admission["deviceFamily"], "Actual device family differs")
        supported = {d["identifier"] if isinstance(d, dict) else d for d in runtimes[0].get("supportedDeviceTypes", [])}
        require(not supported or admission["deviceType"] in supported, "Actual device is unsupported by runtime")
        result["actualConfiguration"] = {"runtime": runtimes[0], "device": devices[0]}
        read, original_pins = frontier.original_reader(api, source, scope, root / "frontier-originals")
        wave = frontier.original_wave(read)
        selected = inspector.validate_lane(scope, args.lane, wave) if inspector_lane else frontier.validate_lane(scope, args.lane, wave)
        helpers["run_wave15_acceptance"] = wave
        startup_profile = frontier.authoring_startup(startup, read(frontier.STARTUP), wave) if selected["startupLane"] == "authoring" else startup
        preservation = frontier.original_preservation(read) if args.lane == "properties-set" else None
        canonical = frontier.canonical_environment(read, api) if args.lane == "canonical-properties" else None
        api.write(evidence / "frontier-original-declarations.json", original_pins)
        binding = {"sourceSHA": frontier.APP, "runID": str(time.time_ns() // 1000),
                   "runAttempt": "1", "nonce": uuid.uuid4().hex}
        result["binding"] = binding
        result["bindingIdentityKind"] = "unique local receipt identity, not a GitHub Actions run ID"
        consumer = hooks["OriginalConsumerHooks"]()
        consumer.root, consumer.source, consumer.admission = root, source, admission
        consumer.commands, consumer.built, consumer.app = commands, built, app
        consumer.binding, consumer.helpers = binding, helpers
        consumer.devices, consumer.invoked_devices, consumer.current = [], set(), None
        consumer.carriers = helpers["run_ui27"].code_carriers(app)
        for name in ("raw", "sha", "decode", "digest", "write", "write_bytes"):
            setattr(shared, name, getattr(api, name))
        consumer.shared_module = shared
        observers, live = None, None
        if inspector_lane:
            runtime_binding = inspector.bind_runtime(api, consumer, args.current49d_originals, result["dependencies"])
            result["inspectorRuntimeInputs"] = runtime_binding
            result["additionalInspectorScope"] = tools["inspectorExtension"]
            observers = inspector.original_observers(api, consumer, read)
        directory.mkdir(parents=True, mode=0o700)
        lane = selected["startupLane"]
        udid, language = consumer.create(lane, directory, editor=lane == "editor")
        commands.run(["xcrun", "simctl", "install", udid, str(runner)], args.lane + "-install-ui-runner", 120)
        environment = wave.preparation_environment(lane, binding["sourceSHA"], binding["runID"], binding["runAttempt"])
        bound = None
        if preservation:
            bound = preservation.binding(binding["sourceSHA"], binding["runID"], binding["runAttempt"])
            environment.update(preservation.binding_environment(bound))
            environment["PINKHA_PREPARE_TYPE_PRESERVATION"] = "1"
        prep, prep_path = consumer.stage(directory, "preparation", udid,
                                         [selected["preparation"] + "()"], environment)
        fixture_raw, container = consumer.read_private(udid, Path("Library/Application Support") / selected["fixture"],
                                                       directory / "private", args.lane + "-fixture", 65536)
        fixture = api.decode(fixture_raw)
        environment = wave.fixture_environment(lane, fixture, admission["appLanguage"],
                                                language["device_language"] if language else None)
        environment.update(PINKHA_UI27_APP_LANGUAGE=admission["appLanguage"],
                           PINKHA_UI27_SELECTION_SCOPE="WAVE15_ACCEPTANCE")
        if lane == "authoring":
            require(container.is_dir() and container.resolve(strict=True) == container,
                    "Original observed disposable app container required")
            environment["PINKHA_AUTHORING_APP_DATA_CONTAINER"] = str(container)
        console = None
        if canonical:
            additions, console = canonical(consumer, lane, directory, prep, prep_path, fixture)
            environment.update(additions)
        if observers:
            commands.capacity()
            live = observers.prelaunch(consumer, lane, directory, udid)
            result["inspectorPrelaunch"] = live
            environment["PINKHA_UI27_EXPECTED_APP_PID"] = str(live["pid"])
        frozen = preservation.freeze(container, directory / "private", bound, fixture, udid) if preservation else None
        environment = startup_profile.startup_environment(
            lane=lane, fixture_raw=fixture_raw, ui_environment=environment,
            preparation_raw=api.raw(prep_path / "result.json"), invocation_raw=api.raw(prep_path / "invocation.json"),
            admission_raw=admission_raw, owned_simulator_raw=api.raw(directory / "owned-simulator.json"),
            binding=binding, udid=udid, token=uuid.uuid4().hex,
            code_carriers_sha256=consumer.carriers["sha256"], canonical_console_raw=console)
        api.write(directory / "startup-controller-binding.json", api.decode(environment["PINKHA_UI27_STARTUP_BINDING_JSON"]))
        wave.source_methods(source, selected["selectors"])
        ui, ui_path = consumer.stage(directory, "ui", udid, selected["selectors"], environment, target=api.UI)
        result.update(preparation=prep, ui=ui, fixtureSHA256=api.sha(fixture_raw))
        if observers:
            commands.capacity()
            result["originalInspectorProcessContinuity"] = observers.continuity(
                consumer, lane, ui_path, live, selected["selectors"])
        if preservation:
            preservation.require_ui_passed(ui, selected["selectors"])
            current = consumer.container(udid, "data", "properties-set-postflight-container")
            preservation.verify_frozen(frozen, current)
            consumer.installed(udid, "properties-set-pre-postflight")
            commands.capacity()
            installation = preservation.install_for_postflight(frozen, app, consumer.carriers["sha256"],
                directory / "private", helpers["run_ui27"].code_carriers)
            commands.capacity()
            post, _ = consumer.stage(directory, "postflight", udid, [preservation.METHOD + "()"],
                                      preservation.environment(frozen, installation))
            native, current = consumer.read_private(udid,
                Path("Library/Application Support") / ("pinkha-type-preservation-result-" + bound["nonce"] + ".json"),
                directory / "postflight/private", "properties-set-native-readback")
            result["postflight"] = post
            result["nativePreservation"] = preservation.validate_result(
                frozen, installation, preservation.decode(native), post, current)
        result["status"] = "PASS_SELECTED_CURRENT_STAGE1_FRONTIER_FUNCTIONAL_METHODS"
    except BaseException as error:
        result["firstFailure"] = shared.error(error)
    finally:
        errors = []
        if consumer:
            for udid in consumer.devices:
                try:
                    result["retainedPrivateWitnesses"] = consumer.preserve(udid, directory, args.lane)
                except BaseException as error:
                    errors.append({"phase": "preserve", **shared.error(error)})
                try:
                    commands.run(["xcrun", "simctl", "shutdown", udid], args.lane + "-final-shutdown", 60, capacity=False)
                except BaseException as error:
                    errors.append({"phase": "owned-shutdown", **shared.error(error)})
        for group in commands.groups:
            try:
                if group not in commands.absent_groups and commands.present(group):
                    commands.stop(group)
            except BaseException as error:
                errors.append({"phase": "owned-process-stop", "pgid": group, **shared.error(error)})
        result["ownedGroups"] = hooks["observe_owned_groups"](commands)
        for kind, value in built.items():
            try:
                shared.product_integrity(value)
            except BaseException as error:
                errors.append({"phase": kind + "-products", **shared.error(error)})
        try:
            require(api.raw(args.base_admission) == base_raw, "Base producer admission changed during execution")
            require(api.git(source, "rev-parse", "HEAD").decode().strip() == frontier.APP
                    and not api.git(source, "status", "--porcelain", "--untracked-files=no").strip(),
                    "App source changed during execution")
            for ref in transition["inputs"]:
                api.pinned(ref)
            if runtime_binding:
                for ref in runtime_binding["inputs"]:
                    api.pinned(ref)
        except BaseException as error:
            errors.append({"phase": "current-inputs", **shared.error(error)})
        if errors or result["ownedGroups"]["status"] != "PASS":
            result["status"] = "FAIL"
        result["cleanupErrors"] = errors
        result["finishedAt"] = time.time()
        api.write(evidence / "RESULT.json", result)
        for number, previous in previous_signals.items():
            signal.signal(number, previous)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", type=Path, required=True)
    parser.add_argument("--tool-commit", required=True)
    parser.add_argument("--base-admission", type=Path, required=True)
    parser.add_argument("--base-admission-sha256", required=True)
    parser.add_argument("--lane", choices=frontier.CORE_LANES + inspector.LANES, required=True)
    parser.add_argument("--current49d-originals", type=Path)
    parser.add_argument("--resource-limits", type=Path, required=True)
    parser.add_argument("--resource-limits-sha256", required=True)
    parser.add_argument("--root", type=Path, required=True)
    result = execute(parser.parse_args())
    print(json.dumps({key: result[key] for key in ("status", "lane", "selectedMethods", "fullMatrixAccepted")}))
    return 0 if result["status"].startswith("PASS_SELECTED_") else 1


if __name__ == "__main__":
    raise SystemExit(main())
