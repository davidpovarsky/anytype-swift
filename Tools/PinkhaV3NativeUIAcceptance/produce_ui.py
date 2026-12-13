#!/usr/bin/env python3
"""Build the declared NativeLaunch and History UI runner, never the App or SDK."""
from pathlib import Path
import argparse
import os
import platform
import signal
import subprocess
import sys
import time
sys.dont_write_bytecode = True
import native_ui as native
current = native.current


def owned_groups(groups):
    observed = subprocess.check_output(["ps", "-axo", "pid=,pgid=,command="], text=True, timeout=15)
    rows = []
    for line in observed.splitlines():
        fields = line.strip().split(None, 2)
        if len(fields) == 3 and int(fields[1]) in groups:
            rows.append({"pid": int(fields[0]), "pgid": int(fields[1]), "command": fields[2]})
    return rows


def produce(args):
    current.require(platform.system() == "Darwin" and platform.machine() == "arm64", "actual Apple Silicon Mac required")
    source, root = args.source_root, args.root
    current.require(source.is_absolute() and source.resolve() == source, "unaliased App source required")
    current.require(root.is_absolute() and root.parent.resolve() == root.parent and not root.exists(), "fresh producer root required")
    pairing = native.assert_adapter(source, args.app_source, args.ui_source)
    limits_raw = current.raw(args.resource_limits)
    limits = current.validate_limits(current.decode(limits_raw))
    current.require(type(args.jobs) is int and 0 < args.jobs <= 4, "at most original four compiler jobs required")
    root.mkdir(mode=0o700)
    current.write(root / "source-pairing.json", pairing)
    current.write_bytes(root / "resource-limits.json", limits_raw)
    current.write_bytes(root / "producer.py", current.raw(Path(__file__).resolve()))
    current.write_bytes(root / "controller.py", current.raw(Path(native.__file__).resolve()))
    current.write_bytes(root / "current_ui.py", current.raw(Path(current.__file__).resolve()))
    shared, _, hooks, projection, _ = native.original_apis(source, args.app_source, root / "originals")
    before = native.prepare_copy(source, args.app_source, args.ui_source, root / "source-copy", projection, shared.inventory)
    current.write(root / "source-inventory-before.json", before)
    toolchain = current.validate_toolchain({"developerDirectory": str(args.developer_dir), "xcodeVersion": args.xcode_version})
    commands = current.current_commands(shared.Commands, root / "commands", source, limits, str(args.developer_dir))
    commands.environment.update(PYTHONDONTWRITEBYTECODE="1", PINKHA_ANY_NATIVE_ARTIFACT="verified-unified-v1",
                                PINKHA_NATIVE_T2_AUTHORIZED_READ_V1="1")
    current.write(root / "build-environment.json", {
        "schema": "pinkha-v3-build-environment-v1", "source": args.ui_source,
        "capturedAt": time.time(), "capturePhase": "BEFORE_POPEN",
        "values": {key: commands.environment[key] for key in (
            "DEVELOPER_DIR", "PINKHA_ANY_NATIVE_ARTIFACT", "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1")},
    })
    argv = ["xcodebuild", "build-for-testing", "-project", before["generatedProject"],
            "-scheme", projection.SCHEME_NAME, "-configuration", "Debug",
            "-destination", "generic/platform=iOS Simulator", "-derivedDataPath", str(root / "DerivedData"),
            "-resultBundlePath", str(root / "UI.xcresult"), "-jobs", str(args.jobs),
            "ARCHS=arm64", "ONLY_ACTIVE_ARCH=YES", "ENABLE_TESTABILITY=YES", "SWIFT_OPTIMIZATION_LEVEL=-Onone",
            "CODE_SIGN_IDENTITY=-", "CODE_SIGNING_ALLOWED=YES", "CODE_SIGNING_REQUIRED=YES", "PROVISIONING_PROFILE_SPECIFIER="]
    started = time.time()
    result = {"source": args.ui_source, "appSource": args.app_source, "exit": None, "stopReason": None,
              "status": "FAIL_NATIVE_UI_BUILD", "acceptance": "NOT_RUN", "appBuilds": 0, "nativeLibraryBuilds": 0,
              "uiBuilds": 0, "appExists": False, "xctestrun": [], "groupObservations": [],
              "headUnchanged": False, "trackedClean": False, "sourceInventoryMatched": False,
              "freeBefore": current.shutil.disk_usage(root).free, "originalMethodCounts": before["originalMethodCounts"]}
    errors = []
    previous = {number: signal.getsignal(number) for number in (signal.SIGTERM, signal.SIGINT)}
    def interrupted(number, _frame):
        raise KeyboardInterrupt("owned native UI producer interrupted: " + str(number))
    def attempt(phase, action):
        try:
            return action()
        except BaseException as error:
            errors.append({"phase": phase, **shared.error(error)})
    for number in previous:
        signal.signal(number, interrupted)
    try:
        current.write(root / "toolchain.json", current.observe_toolchain(commands, toolchain))
        commands.run(argv, "native-ui-bft", limits["maximumElapsedSeconds"], checked=False)
    except BaseException as error:
        result["stopReason"] = shared.error(error)
    finally:
        def collect_process():
            directory = root / "commands/native-ui-bft"
            if not (directory / "started.json").is_file():
                return
            observed = current.decode(current.raw(directory / "started.json"))
            current.write(root / "process.json", {
                "pid": observed["pid"], "pgid": observed["pgid"], "started": observed["startedAt"],
                "source": args.ui_source, "appSource": args.app_source, "command": observed["argv"],
                "producerCodeSHA256": current.digest(root / "producer.py"),
                "environmentSHA256": current.digest(root / "build-environment.json"),
                "originalStartedReceipt": native.pin(directory / "started.json"),
                "processSummaryCapturedAt": time.time(),
            })
            result["uiBuilds"] = 1
            if (directory / "result.json").is_file():
                terminal = current.decode(current.raw(directory / "result.json"))
                result["exit"] = terminal["exitCode"]
                result["stopReason"] = result["stopReason"] or terminal.get("interruption")
                result["commandStatus"] = terminal["status"]
            current.write_bytes(root / "xcodebuild.log", current.raw(directory / "original.log"))
        attempt("actual-process-ledger", collect_process)
        for group in commands.groups:
            if group not in commands.absent_groups:
                attempt("owned-group-stop", lambda group=group: commands.stop(group) if commands.present(group) else None)
        def source_after():
            after = native.capture_copy(root / "source-copy", shared.inventory)
            current.write(root / "source-inventory-after.json", after)
            result.update(sourceInventoryBeforeSHA=current.digest(root / "source-inventory-before.json"),
                          sourceInventoryAfterSHA=current.digest(root / "source-inventory-after.json"),
                          sourceInventoryMatched=before["inventory"] == after["inventory"],
                          sourceInventoryFiles=len(after["inventory"]))
            result["headUnchanged"] = current.git(source, "rev-parse", "HEAD").decode().strip() == args.app_source
            result["trackedClean"] = not current.git(source, "status", "--porcelain", "--untracked-files=no").strip()
        attempt("source-after", source_after)
        for observation in range(2):
            found = attempt("owned-group-observation", lambda: owned_groups(set(commands.groups)))
            result["groupObservations"].append(found)
            if observation == 0:
                time.sleep(0.25)
        def products_after():
            products = root / "DerivedData/Build/Products"
            result["appExists"] = (products / "Debug-iphonesimulator/PinkhaAnyNativeUITests-Runner.app").is_dir()
            result["xctestrun"] = [str(path) for path in sorted(products.glob("*.xctestrun"))]
            if products.is_dir():
                current.write(root / "product-inventory.json", shared.inventory(products))
                result["productInventorySHA256"] = current.digest(root / "product-inventory.json")
        attempt("products-after", products_after)
        result.update(seconds=time.time() - started, freeAfter=current.shutil.disk_usage(root).free, cleanupErrors=errors)
        if (not errors and result["exit"] == 0 and result["stopReason"] is None and result["headUnchanged"]
                and result["trackedClean"] and result["sourceInventoryMatched"] and result["groupObservations"] == [[], []]
                and result["appExists"] and len(result["xctestrun"]) == 1):
            result["status"] = "PASS_NATIVE_UI_BUILD_ONLY"
        try:
            current.write(root / "RESULT.json", result)
        finally:
            for number, handler in previous.items():
                signal.signal(number, handler)
    print(current.json.dumps({"status": result["status"], "source": args.ui_source, "root": str(root), "acceptance": "NOT_RUN"}))
    return 0 if result["status"] == "PASS_NATIVE_UI_BUILD_ONLY" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--app-source", required=True)
    parser.add_argument("--ui-source", required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--resource-limits", type=Path, required=True)
    parser.add_argument("--jobs", type=int, required=True)
    parser.add_argument("--developer-dir", type=Path, required=True)
    parser.add_argument("--xcode-version", required=True)
    return produce(parser.parse_args())


if __name__ == "__main__":
    sys.exit(main())
