#!/usr/bin/env python3
"""Execute one declared Hanlin NativeApp scope against actual V3 products.

Original methods retain their original HTTPS fixture. The two separately named
activity methods use a bounded timing subclass over the same pinned fixture and
six-round protocol. All use original TLS/authentication, private runner-only
credentials and PID/birth/port stop ownership. No App flag is introduced.
"""
from pathlib import Path
import argparse
import os
import platform
import plistlib
import signal
import ssl
import sys
import time
import uuid
sys.dont_write_bytecode = True
import native_ui as native
current = native.current


def execute(admission, admission_raw, root, admission_only=False):
    current.require(platform.system() == "Darwin" and platform.machine() == "arm64", "actual Apple Silicon Mac required")
    current.require(admission.get("schema") == "pinkha-v3-native-ui-admission-v1"
                    and admission.get("executionEnvironment") == "SentinelX-owned-Mac"
                    and admission.get("producerKind") == "PINKHA_SHIRA_V3"
                    and admission.get("buildConfiguration") == "Debug-Anytype", "current NativeApp admission required")
    stage = admission.get("stage")
    current.require(stage in native.reviewed_selectors(), "one reviewed original Hanlin selector required")
    current.require(admission.get("deviceType") == "com.apple.CoreSimulator.SimDeviceType.iPad-Pro-13-inch-M5-12GB"
                    and admission.get("deviceFamily") == "ipad" and admission.get("appLanguage") == "he"
                    and admission.get("appearance") in {"light", "dark"}, "explicit original native iPad/Hebrew scope required")
    source = Path(admission["sourceRoot"])
    commit, tool_commit = admission["sourceCommit"], admission["uiSourceCommit"]
    current.require(source.is_absolute() and source.resolve() == source, "unaliased frozen App source required")
    pairing = native.assert_adapter(source, commit, tool_commit)
    current.require(root.is_absolute() and root.parent.resolve() == root.parent and not root.exists(), "fresh native execution root required")
    root.mkdir(mode=0o700)
    evidence = root / "evidence"
    current.write_bytes(evidence / "admission.json", admission_raw)
    shared, helpers, hooks, projection, original = native.original_apis(source, commit, root / "originals")
    toolchain = current.validate_toolchain(admission["toolchain"])
    commands = current.current_commands(shared.Commands, root / "commands", source, admission["resourceLimits"], toolchain["developerDirectory"])
    commands.environment["PYTHONDONTWRITEBYTECODE"] = "1"
    result = {"status": "FAIL", "sourceCommit": commit, "uiSourceCommit": tool_commit, "stage": stage,
              "appBuilds": 0, "uiBuilds": 0, "sdkBuilds": 0, "fullMatrixAccepted": False, "releaseAccepted": False,
              "activeOnlyStripAccepted": False, "originalAISettingsAccepted": False,
              "localActivityCompletionAccepted": False, "localActivityCancellationAccepted": False,
              "applicationFixtureOverrides": False, "historicalIntakeModified": False,
              "testCommandIssued": False, "testsExecuted": 0, "pairing": pairing}
    built, consumer, fixture_config, fixture_environment, udid = {}, None, None, {}, None
    errors = []
    previous = {number: signal.getsignal(number) for number in (signal.SIGTERM, signal.SIGINT)}
    def interrupted(number, _frame):
        raise KeyboardInterrupt("owned NativeApp acceptance interrupted: " + str(number))
    def attempt(phase, action):
        try:
            return action()
        except BaseException as error:
            errors.append({"phase": phase, **shared.error(error)})
    for number in previous:
        signal.signal(number, interrupted)
    try:
        # Failed/missing BFT cannot be made acceptable by a new receipt or clone.
        app_row, ui_row = admission["builds"]["app"], admission["builds"]["ui"]
        current.validate_terminal_build(current.decode(current.pinned(app_row["process"])),
                                        current.decode(current.pinned(app_row["result"])), commit=commit, kind="app")
        native.validate_ui_terminal(current.decode(current.pinned(ui_row["process"])),
                                    current.decode(current.pinned(ui_row["result"])), tool_commit)
        result["currentSDKSourceBinding"] = native.bind_current_sdk_source(source, app_row)
        result["actualToolchain"] = current.observe_toolchain(commands, toolchain)
        result["dependencies"] = current.validate_dependency_files(admission, source, helpers)
        result["dependencyProducerBinding"] = current.bind_dependency_producer(
            result["dependencies"], current.decode(current.pinned(app_row["result"])))
        built["app"] = current.admit_build(app_row, kind="app", source=source, commit=commit,
                                           shared=shared, commands=commands, root=root)
        app_process = current.decode(current.pinned(app_row["process"]))
        app_observed = current.validate_terminal_build(app_process, current.decode(current.pinned(app_row["result"])), commit=commit, kind="app")
        built["app"]["originalProducts"] = Path(app_observed["derivedData"]) / "Build/Products"
        built["ui"] = native.admit_ui(ui_row, source, commit, tool_commit, shared, projection, commands, root)
        app = built["app"]["products"] / "Debug-Anytype-iphonesimulator/Anytype.app"
        runner = built["ui"]["products"] / "Debug-iphonesimulator/PinkhaAnyNativeUITests-Runner.app"
        current.require(plistlib.loads(current.raw(app / "Info.plist"))["CFBundleIdentifier"] == current.BUNDLE
                        and plistlib.loads(current.raw(runner / "Info.plist"))["CFBundleIdentifier"] == "io.pinkha.anynative.uitests.xctrunner",
                        "actual original App/NativeApp runner identities differ")
        for label, bundle in (("app", app), ("native-ui", runner)):
            commands.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", str(bundle)], "verify-" + label + "-signature", 120)
        result["installedSDKCheck"] = current.check_original_sdk(commands, source)
        log, _ = commands.run(["xcrun", "simctl", "list", "--json"], "actual-simulator-inventory", 60)
        observed = current.decode(current.raw(log))
        runtimes = [r for r in observed["runtimes"] if r.get("identifier") == current.RUNTIME]
        devices = [d for d in observed["devicetypes"] if d.get("identifier") == admission["deviceType"]]
        current.require(len(runtimes) == len(devices) == 1 and runtimes[0].get("isAvailable") is True
                        and runtimes[0].get("version") == current.OS_VERSION
                        and runtimes[0].get("buildversion") == current.OS_BUILD, "original iOS27.0/24A434 runtime unavailable")
        result["actualConfiguration"] = {"runtime": runtimes[0], "device": devices[0]}
        if admission_only:
            result["status"] = "PASS_CURRENT_NATIVE_PRODUCTS_NOT_ACCEPTANCE"
        else:
            directory = evidence / "native"
            directory.mkdir(mode=0o700)
            consumer = hooks["OriginalConsumerHooks"]()
            consumer.root, consumer.source, consumer.admission = root, source, admission
            consumer.commands, consumer.built, consumer.app, consumer.helpers = commands, built, app, helpers
            consumer.binding = {"sourceSHA": commit, "runID": str(time.time_ns() // 1000), "runAttempt": "1", "nonce": uuid.uuid4().hex}
            consumer.carriers = helpers["run_ui27"].code_carriers(app)
            consumer.devices, consumer.invoked_devices, consumer.current = [], set(), None
            # The unchanged NativeLaunch helper requires an existing original
            # Heart account before it can reach original Settings. Prepare it
            # through the original compiled App method, with its own actual
            # enumeration, xcresult and private receipt. No engine preference or
            # NativeLaunch fixture is injected by this preparation.
            udid, language = consumer.create("native", directory, editor=True)
            preparation, preparation_path = consumer.stage(
                directory, "heart-preparation", udid, [current.PREPARATION + "()"], {})
            fixture_raw, _ = consumer.read_private(
                udid, Path("Library/Application Support") / current.FIXTURE,
                directory / "private-preparation", "native-heart-fixture", 65536)
            helpers["run_wave15_acceptance"].fixture_environment(
                "editor", current.decode(fixture_raw), admission["appLanguage"], language["device_language"])
            result["originalHeartPreparation"] = {
                "selector": current.NATIVE + "/" + current.PREPARATION,
                "resultSHA256": current.digest(preparation_path / "result.json"),
                "fixtureSHA256": current.sha(fixture_raw), "fixtureBytes": len(fixture_raw),
                "status": preparation["status"], "enginePreferenceInjected": False,
                "nativeLaunchFixtureReplaced": False,
            }
            commands.run(["xcrun", "simctl", "install", udid, str(runner)], "install-native-ui-runner", 120)
            log, _ = commands.run(["xcrun", "simctl", "getenv", udid, "SIMULATOR_ROOT"], "actual-runtime-root", 30)
            runtime_root = Path(current.raw(log, 4096).decode().strip())
            current.require(runtime_root.is_absolute() and runtime_root.resolve() == runtime_root and runtime_root.is_dir(),
                            "actual simulator runtime root required")
            selector = native.reviewed_selectors()[stage]
            template = current.raw(built["ui"]["descriptor"])
            configured, binding = original["bind"](plistlib.loads(template), built["ui"]["products"], app, selector, runtime_root)
            descriptor = directory / "Selected.xctestrun"
            current.write_bytes(descriptor, plistlib.dumps(configured, sort_keys=False))
            binding.update(originalSHA256=current.sha(template), selectedSHA256=current.digest(descriptor),
                           sourceCommit=commit, uiSourceCommit=tool_commit)
            current.write(directory / "descriptor-binding.json", binding)
            fixture = source / native.PROVIDER_SOURCE_ROOT / "fixture.py"
            if stage in native.ACTIVITY_STAGES:
                fixture = Path(native.__file__).resolve().with_name("activity_fixture.py")
            if stage == "hanlin-selected-context" or stage in native.ACTIVITY_STAGES:
                # The original source inventory has already bound the fixture and
                # its protocol. Keys remain in 0700 private-provider, not evidence.
                private = root / "private-provider"
                fixture_config = private / "private-config.json"
                native.run_fixture_command(commands, source, stage,
                    ["start", "--private-dir", str(private), "--safe-result", str(evidence / "provider-start.json")],
                    "start-owned-provider", 90)
                conf = current.decode(current.raw(fixture_config))
                ca = private / "root-ca.pem"
                current.require(current.sha(ssl.PEM_cert_to_DER_cert(current.raw(ca).decode())) == conf["rootCAFingerprintSHA256"],
                                "original provider CA differs")
                fixture_environment = conf["testRunnerEnvironment"]
                keys = {"TEST_RUNNER_PINKHA_HANLIN_FIXTURE_" + suffix for suffix in ("URL", "MODEL", "KEY", "CONTROL_URL", "CONTROL_TOKEN")}
                current.require(set(fixture_environment) == keys and all(isinstance(v, str) and v for v in fixture_environment.values()),
                                "exact original runner-only fixture configuration required")
                current.require(not any(key in commands.environment for key in keys), "fixture environment was already injected")
                result["originalFixtureResourceBinding"] = native.attach_fixture_budget(
                    commands, fixture_config, conf, fixture, admission["resourceLimits"]["maximumOwnedProcessRSSBytes"])
                commands.run(["xcrun", "simctl", "keychain", udid, "add-root-cert", str(ca)], "owned-simulator-provider-trust", 60)
                current.write(evidence / "provider-environment-binding.json", {
                    "originalFixtureSHA256": current.digest(source / native.PROVIDER_SOURCE_ROOT / "fixture.py"),
                    "originalProtocolSHA256": current.digest(source / native.PROVIDER_SOURCE_ROOT / "protocol.py"),
                    "actualEntrypointSHA256": current.digest(fixture),
                    "timingScope": native.ACTIVITY_STAGES.get(stage),
                    "activityContextPassedToXCTest": False,
                    "rootCAFingerprintSHA256": conf["rootCAFingerprintSHA256"],
                    "keys": sorted(keys), "privateValuesLogged": False, "applicationEnvironmentModified": False,
                    "ownedSimulator": udid,
                })
            plan = ["xcodebuild", "test-without-building", "-xctestrun", str(descriptor),
                    "-destination", "platform=iOS Simulator,id=" + udid, "-parallel-testing-enabled", "NO",
                    "-test-timeouts-enabled", "YES", "-default-test-execution-time-allowance", str(native.ALLOWANCE),
                    "-maximum-test-execution-time-allowance", str(native.ALLOWANCE),
                    "-only-testing:" + native.TARGET + "/" + selector, "-collect-test-diagnostics", "never",
                    "ARCHS=arm64", "ONLY_ACTIVE_ARCH=YES", "CODE_SIGN_IDENTITY=-", "CODE_SIGNING_ALLOWED=YES", "CODE_SIGNING_REQUIRED=YES"]
            enumeration = directory / "enumeration.json"
            current.require(native.ACTIVITY_SOURCE_ENV not in commands.environment,
                            "provider-only source context must not reach XCTest")
            commands.environment.update(fixture_environment)
            try:
                commands.run(plan + ["-enumerate-tests", "-test-enumeration-style", "flat", "-test-enumeration-format", "json",
                                     "-test-enumeration-output-path", str(enumeration)], "native-enumerate", 360)
                label, enabled, disabled = original["enumerated_identifiers"](current.decode(current.raw(enumeration)))
                current.require(enabled == {native.TARGET + "/" + selector + "()"}, "exact original compiled method not selected")
                current.require(current.digest(descriptor) == binding["selectedSHA256"], "descriptor changed after enumeration")
                current.write(directory / "enumeration-proof.json", {"plan": label, "enabled": sorted(enabled), "disabled": sorted(disabled)})
                consumer.invoked_devices.add(udid)
                result["testCommandIssued"], result["testsExecuted"] = True, None
                _, actual = commands.run(plan + ["-resultBundlePath", str(directory / "Original.xcresult")],
                                         "native-execute", native.ALLOWANCE + 300, checked=False)
                result["testCommand"] = actual
                current.require(actual["status"] == "PASS_COMMAND" and actual["exitCode"] == 0,
                                "actual original NativeApp method failed")
            finally:
                for key in fixture_environment:
                    commands.environment.pop(key, None)
            if fixture_config is not None:
                verification = ("verify-activity-" + native.ACTIVITY_STAGES[stage]
                                if stage in native.ACTIVITY_STAGES else "verify")
                native.run_fixture_command(commands, source, stage,
                    [verification, "--private-config", str(fixture_config),
                     "--safe-result", str(evidence / "provider-contract.json")], "verify-owned-provider", 60)
                result["providerAcceptance"] = {
                    "command": verification, "result": native.pin(evidence / "provider-contract.json"),
                    "originalSixRoundAcceptance": stage != "hanlin-local-activity-cancel",
                    "cancellationIsSeparateScope": stage == "hanlin-local-activity-cancel",
                }
                if stage in native.ACTIVITY_STAGES:
                    result["providerAcceptance"]["originalRawResult"] = native.pin(evidence / "provider-contract.original.json")
            result["executionCommandPassed"] = True
    except BaseException as error:
        result["firstFailure"] = shared.error(error)
    finally:
        # Parse actual xcresult even on failure. No stdout/synthetic count can
        # turn a missing, incomplete, skipped or wrong-method result into PASS.
        def actual_result():
            directory = evidence / "native"
            bundle = directory / "Original.xcresult"
            if not bundle.is_dir():
                return
            values = {}
            for kind in ("summary", "tests"):
                log, _ = commands.run(["xcrun", "xcresulttool", "get", "test-results", kind,
                                        "--path", str(bundle), "--format", "json"], "native-result-" + kind, 120, capacity=False)
                values[kind] = current.decode(current.raw(log))
                current.write(directory / (kind + ".json"), values[kind])
            result["observedCounts"] = {key: values["summary"].get(key) for key in (
                "totalTestCount", "passedTests", "failedTests", "skippedTests")}
            result["testsExecuted"] = result["observedCounts"]["totalTestCount"]
            result["originalResult"] = native.qualify_result(values["summary"], values["tests"], native.reviewed_selectors()[stage], udid,
                                                              original["test_cases"])
        attempt("actual-original-result", actual_result)
        if fixture_config is not None and fixture_config.is_file():
            attempt("original-provider-stop", lambda: native.run_fixture_command(
                commands, source, stage, ["stop", "--private-config", str(fixture_config)],
                "stop-owned-provider", 60, capacity=False))
        if consumer:
            for device in consumer.devices:
                def retain(device=device):
                    result["retainedPrivateWitnesses"] = consumer.preserve(device, evidence / "native", "native")
                attempt("retain-native-witnesses", retain)
                attempt("owned-simulator-shutdown", lambda device=device: commands.run(
                    ["xcrun", "simctl", "shutdown", device], "native-final-shutdown", 60, capacity=False))
                def confirm_shutdown(device=device):
                    log, _ = commands.run(["xcrun", "simctl", "list", "devices", "--json"], "native-shutdown-readback", 30, capacity=False)
                    devices = [row for rows in current.decode(current.raw(log))["devices"].values() for row in rows
                               if row["udid"].upper() == device.upper()]
                    current.require(len(devices) == 1 and devices[0]["state"] == "Shutdown", "owned native simulator is not shut down")
                    result["ownedSimulator"] = {"udid": device, "state": "Shutdown", "nativeAccountDataRetained": True}
                attempt("owned-shutdown-readback", confirm_shutdown)
        for group in commands.groups:
            if group not in commands.absent_groups:
                attempt("owned-process-stop", lambda group=group: commands.stop(group) if commands.present(group) else None)
        result["ownedGroups"] = attempt("owned-groups", lambda: hooks["observe_owned_groups"](commands))
        for kind, product in built.items():
            attempt(kind + "-clone-integrity", lambda product=product: shared.product_integrity(product))
            attempt(kind + "-original-integrity", lambda product=product: current.require(
                shared.inventory(product["originalProducts"]) == product["inventory"], "original producer Products changed"))
        attempt("frozen-App-after", lambda: native.assert_adapter(source, commit, tool_commit))
        attempt("dependency-after", lambda: current.require(
            current.validate_dependency_files(admission, source, helpers) == result.get("dependencies"), "SDK/Heart changed during native acceptance"))
        if "currentSDKSourceBinding" in result:
            attempt("current-sdk-source-binding-after", lambda: current.require(
                native.bind_current_sdk_source(source, admission["builds"]["app"])
                == result["currentSDKSourceBinding"], "current SDK source proof changed during native acceptance"))
        result["cleanupErrors"], result["finishedAt"] = errors, time.time()
        if errors or result.get("firstFailure") or not result.get("ownedGroups") or result["ownedGroups"]["status"] != "PASS":
            result["status"] = "FAIL"
        elif not admission_only and result.get("executionCommandPassed") is True and result.get("originalResult"):
            if stage == "hanlin-original-settings":
                result["status"] = "PASS_ADDITIONAL_ORIGINAL_SETTINGS_UI_SCOPE"
                result["originalAISettingsAccepted"] = True
                result["originalAISettingsScope"] = "Any root Settings: one Models/Providers row each, original panels/dismissal, idle strip absent; no mounted-editor or active-run claim"
            elif stage in native.ACTIVITY_STAGES:
                result["status"] = "PASS_ONE_REAL_LOCAL_ACTIVITY_UI_SCOPE"
                result["localActivityCompletionAccepted"] = stage == "hanlin-local-activity-completion"
                result["localActivityCancellationAccepted"] = stage == "hanlin-local-activity-cancel"
                result["localActivityScope"] = {
                    "mode": native.ACTIVITY_STAGES[stage], "actualHeldStreamAndVisibleGeometry": True,
                    "idleAndDrainedStripAbsent": True, "originalStopUsed": stage == "hanlin-local-activity-cancel",
                    "originalSixRoundProtocolAccepted": stage == "hanlin-local-activity-completion",
                    "externalBridgeLeaseTested": False, "otherActivityScopeStillRequired": True,
                }
                # A single invocation never claims both scopes, external lease
                # behavior, all appearances or complete P0/release acceptance.
            else:
                result["status"] = "PASS_ONE_ORIGINAL_NATIVE_HANLIN_METHOD"
        try:
            current.write(evidence / "RESULT.json", result)
        finally:
            for number, handler in previous.items():
                signal.signal(number, handler)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--admission", type=Path, required=True)
    parser.add_argument("--admission-sha256", required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--admission-only", action="store_true")
    args = parser.parse_args()
    value = current.raw(args.admission)
    current.require(current.sha(value) == args.admission_sha256, "admission bytes changed")
    result = execute(current.decode(value), value, args.root, args.admission_only)
    print(current.json.dumps({key: result[key] for key in ("status", "stage", "sourceCommit", "uiSourceCommit", "testsExecuted", "fullMatrixAccepted")}))
    return 0 if result["status"].startswith("PASS_") else 1


if __name__ == "__main__":
    sys.exit(main())
