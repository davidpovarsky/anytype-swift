#!/usr/bin/env python3
"""Replay one exact retained consumer for diagnosis; never qualify an SDK.

The failed producer, source, archive and original acceptance functions remain
pinned. A late result is retained separately and cannot turn the 30-second
original launch failure into a pass.
"""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import importlib
import json
import os
import plistlib
import re
import shutil
import signal
import stat
import subprocess
import sys
import tarfile
import threading
import time
import traceback
import uuid
import zipfile

SOURCE = "65bc46aa427e2b82852205678425ee80911728ec"
METADATA = "9c85221f57fd35b34ed1480d8e2a49475ef7f63ecba621eede8e89ce1d9731a7"
ARCHIVE = "66ff27b964d14ff03c95e2f1da269a330536d68f39a133233ef0965a8f15c5ab"
BUNDLE = "org.otzaria.acceptance.original-editor"
APP = "OriginalEditorConsumer.app"


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, value):
    Path(path).write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def owned_member(root, name):
    part = PurePosixPath(name)
    require(not part.is_absolute() and ".." not in part.parts and "\\" not in name,
            "Unsafe archive member")
    result = root.joinpath(*part.parts)
    require(result.resolve().is_relative_to(root.resolve()), "Archive escaped its root")
    return result


def original_tools(root):
    metadata = root / "inputs/original-replay-input-metadata.tar"
    require(sha(metadata) == METADATA, "Original metadata transport differs")
    payload = root / "payload"
    if not payload.exists():
        payload.mkdir()
        with tarfile.open(metadata, "r") as archive:
            seen = set()
            for item in archive:
                require(item.isfile() and item.name.casefold() not in seen,
                        "Metadata contains a non-file or duplicate")
                seen.add(item.name.casefold())
                target = owned_member(payload, item.name)
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as output:
                    shutil.copyfileobj(archive.extractfile(item), output)
    manifest = json.loads((payload / "SOURCE.json").read_bytes())
    require(manifest["source_sha"] == SOURCE, "Original verifier source differs")
    for name, digest in manifest["original_git_blob_files"].items():
        require(sha(payload / "source" / name) == digest, "Original verifier bytes changed")
    sys.path.insert(0, str(payload / "source/Tools/OriginalEditor"))
    acceptance = importlib.import_module("run_hosted_framework_acceptance")
    products = importlib.import_module("framework_products")
    install = importlib.import_module("hosted_consumer_install")
    return acceptance.command, products.inventory, products.verify_observation, install


def metadata_inputs(root):
    inputs = root / "payload/inputs"
    proof = json.loads((inputs / "consumer-app-retention.json").read_bytes())
    require(proof["framework_producer"]["source_sha"] == SOURCE
            and proof["framework_producer"]["run_id"] == 46344236369
            and proof["consumer_producer"]["control_sha"] == SOURCE
            and proof["runtime_qualified"] is False
            and proof["restore_as_original_sdk_allowed"] is False,
            "Retained consumer producer or scope differs")
    require(proof["archive_sha256"] == ARCHIVE
            and sha(root / "inputs/consumer-app.zip") == ARCHIVE,
            "Exact signed consumer transport differs")
    inventory_path = inputs / "consumer-app-inventory.json"
    require(sha(inventory_path) == proof["consumer_inventory_sha256"],
            "Original consumer inventory differs")
    return proof, json.loads(inventory_path.read_bytes())


def capacity(root, phase, incremental, os_margin=1024**3):
    available = shutil.disk_usage(root).free
    value = {"phase": phase, "free_bytes": available,
             "estimated_incremental_bytes": incremental, "os_margin_bytes": os_margin}
    require(available > incremental + os_margin, "Phase does not fit: " + json.dumps(value))
    return value


def prepare(root):
    command, inventory, _, _ = original_tools(root)
    proof, expected = metadata_inputs(root)
    out = root / "prepare"
    out.mkdir(exist_ok=False)
    report = {"scope": "EXACT_SIGNED_CONSUMER_DIAGNOSTIC_ONLY", "sdk_qualified": False,
              "source_sha": SOURCE, "controller_sha256": sha(__file__), "status": "STARTED"}
    write(out / "RESULT.json", report)
    try:
        report["capacity"] = capacity(root, "UNPACK_AND_VERIFY",
                                      proof["consumer_bytes"] + 64 * 1024**2)
        work = out / "product"
        work.mkdir()
        with zipfile.ZipFile(root / "inputs/consumer-app.zip") as archive:
            names = set()
            for item in archive.infolist():
                require(item.filename.casefold() not in names, "Case-colliding app path")
                names.add(item.filename.casefold())
                part = PurePosixPath(item.filename)
                require(part.parts and part.parts[0] == APP, "Unexpected consumer archive root")
                kind = stat.S_IFMT(item.external_attr >> 16)
                require(kind in (0, stat.S_IFREG, stat.S_IFDIR), "Aliased consumer member")
                target = owned_member(work, item.filename)
                if item.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(item) as source, target.open("xb") as output:
                        shutil.copyfileobj(source, output)
        app = work / APP
        for relative, mode in proof["directories"].items():
            os.chmod(app / relative, mode)
        for relative, mode in proof["file_modes"].items():
            os.chmod(app / relative, mode)
        require(inventory(app) == expected, "Actual restored app differs from original inventory")
        info = plistlib.loads((app / "Info.plist").read_bytes())
        require(info["CFBundleIdentifier"] == BUNDLE, "Original consumer bundle differs")
        command(["codesign", "--verify", "--strict", str(app)], root, out, "exact-signature", 30)
        command(["xcrun", "--sdk", "iphonesimulator", "--show-sdk-version"], root, out, "sdk", 15)
        command(["xcodebuild", "-version"], root, out, "xcode", 15)
        report.update(status="EXACT_SIGNED_CONSUMER_PREPARED_NOT_RUNTIME_QUALIFIED",
                      app=str(app), consumer_files=len(expected),
                      consumer_bytes=proof["consumer_bytes"],
                      inventory_sha256=proof["consumer_inventory_sha256"])
    except BaseException as error:
        report.update(status="FAIL", error=type(error).__name__ + ": " + str(error))
        (out / "failure.log").write_text(traceback.format_exc())
        raise
    finally:
        report["free_after"] = shutil.disk_usage(root).free
        write(out / "RESULT.json", report)
        print(json.dumps(report), flush=True)


def observe_paths(output, streams, stop, events):
    previous = {}
    while not stop.wait(0.25):
        for name, path in [("resource", output), *streams.items()]:
            try:
                info = path.stat()
                state = (info.st_size, info.st_mtime_ns)
                if state != previous.get(name):
                    events.append({"observed_unix": time.time(), "path_role": name,
                                   "bytes": info.st_size, "mtime_ns": info.st_mtime_ns})
                    previous[name] = state
            except FileNotFoundError:
                pass


def run(root, runtime, device_type):
    command, inventory, verify_observation, install = original_tools(root)
    proof, expected = metadata_inputs(root)
    prepared = json.loads((root / "prepare/RESULT.json").read_bytes())
    app = root / "prepare/product" / APP
    require(prepared["status"] == "EXACT_SIGNED_CONSUMER_PREPARED_NOT_RUNTIME_QUALIFIED"
            and inventory(app) == expected, "Prepared signed consumer changed")
    out = root / "runtime"
    out.mkdir(exist_ok=False)
    report = {"scope": "LOCAL_DIAGNOSTIC_REPLAY_OF_FAILED_ORIGINAL_PRODUCER",
              "source_sha": SOURCE, "failed_run_id": 46344236369, "sdk_qualified": False,
              "restore_as_original_sdk_allowed": False, "controller_sha256": sha(__file__),
              "original_launch_timeout_seconds": 30, "status": "STARTED",
              "resource_observations": [], "failures": []}
    udid = None
    try:
        report["capacity"] = capacity(root, "OWNED_SIMULATOR_INSTALL_AND_LAUNCH",
                                      proof["consumer_bytes"] + 1024**3 + 128 * 1024**2)
        existing = json.loads(command(["xcrun", "simctl", "list", "devices", "-j"],
                                     root, out, "before-devices", 15))
        old_ids = {d["udid"] for devices in existing["devices"].values() for d in devices}
        name = "Maktabah-SDK65-Diagnostic-" + uuid.uuid4().hex[:10]
        udid = command(["xcrun", "simctl", "create", name, device_type, runtime],
                       root, out, "create-owned-simulator", 30).strip()
        require(re.fullmatch(r"[A-F0-9-]{36}", udid) and udid not in old_ids,
                "Expected a newly created owned simulator")
        report.update(udid=udid, device_name=name, runtime=runtime, device_type=device_type)
        write(out / "RESULT.json", report)
        install.boot_owned_consumer_simulator(root, out, udid, command)
        install.install_signed_consumer(root, out, app, udid, command)
        installed = Path(command(["xcrun", "simctl", "get_app_container", udid, BUNDLE, "app"],
                                 root, out, "installed-app", 30).strip())
        data = Path(command(["xcrun", "simctl", "get_app_container", udid, BUNDLE, "data"],
                            root, out, "installed-data", 30).strip())
        require(udid in installed.parts and udid in data.parts, "Container ownership differs")
        oracle = json.loads((root / "payload/inputs/independent-original-resource-oracles.json").read_bytes())
        for language in ("en", "he"):
            label = "consumer-" + language
            nonce = str(uuid.uuid4()).upper()
            output = data / "Documents" / ("original-editor-" + nonce + ".json")
            require(not output.exists(), "Stale nonce result")
            streams = {key: out / (label + "-application." + key + ".log")
                       for key in ("stdout", "stderr")}
            for path in streams.values():
                with path.open("xb"):
                    pass
            args = ["xcrun", "simctl", "launch",
                    "--stdout=" + str(streams["stdout"]), "--stderr=" + str(streams["stderr"]),
                    "--terminate-running-process", udid, BUNDLE,
                    "--original-editor-nonce", nonce, "-AppleLanguages", "(" + language + ")",
                    "-AppleLocale", "he_IL" if language == "he" else "en_US"]
            events, stop = [], threading.Event()
            observer = threading.Thread(target=observe_paths, args=(output, streams, stop, events),
                                        daemon=True)
            observer.start()
            original_failure = None
            try:
                try:
                    command(args, root, out, label + "-launch", 30)
                except Exception as error:
                    original_failure = type(error).__name__ + ": " + str(error)
                    report["failures"].append({"phase": label + "-launch", "error": original_failure})
                    # This observation cannot replace the original terminal error.
                    pattern = re.escape(str(installed / "OriginalEditorConsumer"))
                    processes = subprocess.run(["pgrep", "-f", pattern], capture_output=True,
                                               text=True, timeout=5)
                    (out / (label + "-exact-processes.log")).write_text(processes.stdout)
                    pids = [int(p) for p in processes.stdout.splitlines() if p.isdigit()]
                    if len(pids) == 1:
                        try:
                            command(["sample", str(pids[0]), "3", "-file",
                                     str(out / (label + "-after-failure.sample.txt"))],
                                    root, out, label + "-after-failure-sample", 15)
                        except Exception as sample_error:
                            report["failures"].append({"phase": label + "-diagnostic-sample",
                                                       "error": str(sample_error)})
                deadline = time.monotonic() + (90 if original_failure else 20)
                while not output.exists() and time.monotonic() < deadline:
                    time.sleep(0.25)
                row = {"language": language, "nonce": nonce,
                       "original_launch_failed": original_failure is not None,
                       "acceptance_credit": False}
                if output.is_file() and not output.is_symlink() and 0 < output.stat().st_size <= 65536:
                    raw = output.read_bytes()
                    (out / (label + "-resource.json")).write_bytes(raw)
                    row["original_resource_verifier"] = verify_observation(
                        json.loads(raw), nonce, language, installed, oracle)
                    row["status"] = ("LATE_ORIGINAL_RESOURCE_OBSERVATION_DIAGNOSTIC_ONLY"
                                     if original_failure else "ORIGINAL_RESOURCE_OBSERVATION_DIAGNOSTIC_ONLY")
                else:
                    row["status"] = "NO_BOUNDED_ORIGINAL_RESOURCE_RESULT"
                report["resource_observations"].append(row)
            finally:
                stop.set()
                observer.join(timeout=3)
                write(out / (label + "-timeline.json"), events)
                write(out / "RESULT.json", report)
            try:
                command(["xcrun", "simctl", "terminate", udid, BUNDLE],
                        root, out, label + "-terminate", 30)
            except Exception as error:
                report["failures"].append({"phase": label + "-terminate", "error": str(error)})
            if report["resource_observations"][-1]["status"] == "NO_BOUNDED_ORIGINAL_RESOURCE_RESULT":
                break
        predicate = 'process == "OriginalEditorConsumer" OR process == "SpringBoard" OR process == "runningboardd" OR process == "launchd_sim"'
        try:
            command(["xcrun", "simctl", "spawn", udid, "log", "show", "--style", "json",
                     "--last", "5m", "--predicate", predicate],
                    root, out, "owned-simulator-launch-events", 30)
        except Exception as error:
            report["failures"].append({"phase": "diagnostic-os-log", "error": str(error)})
        report["status"] = "DIAGNOSTIC_COMPLETE_ORIGINAL_FAILURES_PRESERVED"
    except BaseException as error:
        report.update(status="FAIL", error=type(error).__name__ + ": " + str(error))
        (out / "failure.log").write_text(traceback.format_exc())
        raise
    finally:
        if udid:
            try:
                command(["xcrun", "simctl", "shutdown", udid], root, out, "shutdown-owned", 30)
                report["owned_simulator_shutdown"] = True
            except Exception as error:
                report["owned_simulator_shutdown_error"] = str(error)
        report["free_after"] = shutil.disk_usage(root).free
        write(out / "RESULT.json", report)
        print(json.dumps(report), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("prepare", "run"))
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--runtime")
    parser.add_argument("--device-type")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    require(json.loads((root / "OWNER.json").read_bytes())["source"] == SOURCE,
            "Wrong diagnostic workspace owner")
    if args.phase == "prepare":
        prepare(root)
    else:
        require(args.runtime and args.device_type, "An observed runtime/device type is required")
        run(root, args.runtime, args.device_type)
