#!/usr/bin/env python3
"""Build only the exact current Stage1 runner with the original UI project generator.

The App remains a separate, already-authorized producer. This command never builds
Anytype, creates a simulator, rewrites a historical receipt or accepts a UI test.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import platform
import signal
import subprocess
import sys
import time
sys.dont_write_bytecode = True
import current_ui as current


def file_pin(path):
    value = current.raw(path)
    return {"path": str(path), "bytes": len(value), "sha256": current.sha(value)}


def own_groups(groups):
    text = subprocess.check_output(
        ["ps", "-axo", "pid=,pgid=,command="], text=True, timeout=15
    )
    rows = []
    for line in text.splitlines():
        fields = line.strip().split(None, 2)
        if len(fields) == 3 and int(fields[1]) in groups:
            rows.append({"pid": int(fields[0]), "pgid": int(fields[1]), "command": fields[2]})
    return rows


def produce(args):
    current.require(platform.system() == "Darwin" and platform.machine() == "arm64",
                    "actual Apple Silicon Mac required for UI BFT")
    source, root = args.source_root, args.root
    current.require(source.is_absolute() and source.resolve() == source,
                    "unaliased actual App source root required")
    current.require(root.is_absolute() and root.parent.resolve() == root.parent and not root.exists(),
                    "fresh UI producer root required")
    current.require(current.git(source, "rev-parse", "HEAD").decode().strip() == args.app_source
                    and not current.git(source, "status", "--porcelain", "--untracked-files=no").strip(),
                    "App checkout must remain its clean compiled source")
    current.require(current.raw(Path(__file__).resolve()) == current.git(
        source, "show", args.ui_source + ":Tools/PinkhaV3UIAcceptance/produce_ui.py"),
        "UI producer differs from its admitted source")
    current.require(current.raw(Path(current.__file__).resolve()) == current.git(
        source, "show", args.ui_source + ":Tools/PinkhaV3UIAcceptance/current_ui.py"),
        "UI producer controller module differs from admitted source")
    current.validate_ui_pairing(source, args.app_source, source, args.ui_source)
    limits_raw = current.raw(args.resource_limits)
    limits = current.validate_limits(current.decode(limits_raw))
    current.require(type(args.jobs) is int and 0 < args.jobs <= 8, "explicit bounded UI compiler jobs required")
    root.mkdir(mode=0o700)
    current.write_bytes(root / "resource-limits.json", limits_raw)
    current.write_bytes(root / "producer.py", current.raw(Path(__file__).resolve()))
    current.write_bytes(root / "controller.py", current.raw(Path(current.__file__).resolve()))
    shared, _, hooks, _, generator = current.original_apis(
        source, args.app_source, root / "originals"
    )
    before = current.prepare_ui_copy(source, args.app_source, args.ui_source,
                                     root / "source-copy", generator, shared.inventory)
    current.write(root / "source-inventory-before.json", before)
    toolchain = {"developerDirectory": str(args.developer_dir), "xcodeVersion": args.xcode_version}
    current.validate_toolchain(toolchain)
    commands = current.current_commands(shared.Commands, root / "commands", source, limits,
                                         str(args.developer_dir))
    commands.environment.update(PINKHA_ANY_NATIVE_ARTIFACT="verified-unified-v1",
                                PINKHA_NATIVE_T2_AUTHORIZED_READ_V1="1")
    environment = {
        "schema": "pinkha-v3-build-environment-v1", "source": args.ui_source,
        "capturedAt": time.time(), "capturePhase": "BEFORE_POPEN",
        "values": {name: commands.environment[name] for name in (
            "DEVELOPER_DIR", "PINKHA_ANY_NATIVE_ARTIFACT", "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1"
        )},
    }
    current.write(root / "build-environment.json", environment)
    argv = [
        "xcodebuild", "build-for-testing", "-project", before["generatedProject"],
        "-scheme", "PinkhaPrebuiltUI", "-configuration", "Debug-Anytype",
        "-destination", "generic/platform=iOS Simulator", "-derivedDataPath", str(root / "DerivedData"),
        "-resultBundlePath", str(root / "UI.xcresult"), "-jobs", str(args.jobs),
        "OTHER_SWIFT_FLAGS=$(inherited) " + " ".join("-D " + value for value in current.FLAGS),
        "ENABLE_TESTABILITY=YES", "ONLY_ACTIVE_ARCH=YES", "ARCHS=arm64",
        "SWIFT_OPTIMIZATION_LEVEL=-Onone", "CODE_SIGN_IDENTITY=-",
        "CODE_SIGNING_ALLOWED=YES", "CODE_SIGNING_REQUIRED=YES", "PROVISIONING_PROFILE_SPECIFIER=",
    ]
    initial_free = current.shutil.disk_usage(root).free
    started = time.time()
    result = {
        "source": args.ui_source, "appSource": args.app_source, "exit": None,
        "stopReason": None, "seconds": 0, "freeBefore": initial_free,
        "appExists": False, "xctestrun": [], "groupObservations": [],
        "headUnchanged": False, "trackedClean": False,
        "acceptance": "NOT_RUN", "appBuilds": 0, "uiBuilds": 0,
    }
    old_signals = {number: signal.getsignal(number) for number in (signal.SIGTERM, signal.SIGINT)}
    def interrupt(number, _frame):
        raise KeyboardInterrupt("owned UI producer interrupted: " + str(number))
    for number in old_signals:
        signal.signal(number, interrupt)
    try:
        actual_toolchain = current.observe_toolchain(commands, toolchain)
        current.write(root / "toolchain.json", actual_toolchain)
        log, actual = commands.run(argv, "ui-bft", limits["maximumElapsedSeconds"], checked=False)
        original_started = current.decode(current.raw(root / "commands/ui-bft/started.json"))
        process = {
            "pid": actual["pid"], "pgid": actual["pgid"], "started": original_started["startedAt"],
            "source": args.ui_source, "appSource": args.app_source, "command": actual["argv"],
            "estimateNewGiB": limits["maximumNewDiskBytes"] / 1024**3,
            "osMarginGiB": limits["minimumFreeDiskBytes"] / 1024**3,
            "secondsLimit": limits["maximumElapsedSeconds"], "freeBefore": actual["freeBytesBefore"],
            "producerCodeSHA256": current.digest(root / "producer.py"),
            "environmentSHA256": current.digest(root / "build-environment.json"),
            "originalStartedReceipt": file_pin(root / "commands/ui-bft/started.json"),
            "processSummaryCapturedAt": time.time(),
        }
        current.write(root / "process.json", process)
        current.write_bytes(root / "xcodebuild.log", current.raw(log))
        result.update(exit=actual["exitCode"], stopReason=actual.get("interruption"),
                      uiBuilds=1, commandStatus=actual["status"])
    except BaseException as error:
        result.update(stopReason=shared.error(error))
    finally:
        for group in commands.groups:
            if group not in commands.absent_groups and commands.present(group):
                commands.stop(group)
        try:
            after = current.capture_ui_copy(source, args.app_source, args.ui_source,
                                             root / "source-copy", shared.inventory)
            current.write(root / "source-inventory-after.json", after)
            result["sourceInventoryBeforeSHA"] = current.digest(root / "source-inventory-before.json")
            result["sourceInventoryAfterSHA"] = current.digest(root / "source-inventory-after.json")
            result["sourceInventoryMatched"] = all(before[key] == after[key] for key in (
                "copiedFiles", "generatedProject", "generatedProjectInventory"
            ))
            result["sourceInventoryFiles"] = len(after["copiedFiles"])
        except BaseException as error:
            result["sourceCaptureError"] = shared.error(error)
        result["headUnchanged"] = current.git(source, "rev-parse", "HEAD").decode().strip() == args.app_source
        result["trackedClean"] = not current.git(source, "status", "--porcelain", "--untracked-files=no").strip()
        result["groupObservations"].append(own_groups(set(commands.groups)))
        time.sleep(0.25)
        result["groupObservations"].append(own_groups(set(commands.groups)))
        products = root / "DerivedData/Build/Products"
        runner = products / "Debug-Anytype-iphonesimulator/PinkhaStage1AcceptanceUITests-Runner.app"
        result["appExists"] = runner.is_dir()
        result["xctestrun"] = [str(path) for path in sorted(products.glob("*.xctestrun"))]
        if products.is_dir():
            current.write(root / "product-inventory.json", shared.inventory(products))
            result["productInventorySHA256"] = current.digest(root / "product-inventory.json")
        result.update(seconds=time.time() - started, freeAfter=current.shutil.disk_usage(root).free)
        result["status"] = "PASS_UI_BUILD_ONLY" if (
            result["exit"] == 0 and result["stopReason"] is None
            and result.get("sourceInventoryMatched") is True
            and result["headUnchanged"] and result["trackedClean"]
            and result["groupObservations"] == [[], []]
            and result["appExists"] and result["xctestrun"]
        ) else "FAIL_UI_BUILD"
        current.write(root / "RESULT.json", result)
        for number, previous in old_signals.items():
            signal.signal(number, previous)
    print(json.dumps({"status": result["status"], "source": args.ui_source,
                      "root": str(root), "acceptance": "NOT_RUN"}))
    return 0 if result["status"] == "PASS_UI_BUILD_ONLY" else 1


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
