#!/usr/bin/env python3
"""One exact-source public macOS SDK probe, reusing the original native binary."""
from pathlib import Path
import argparse
import fcntl
import hashlib
import json
import os
import plistlib
import shutil
import signal
import subprocess
import time
from datetime import datetime, timezone

SOURCE_COMMIT = "4b2ca0797d093ea88e681384fd8e13be8a5d737a"
NATIVE_SOURCE = "d5279d963e2ae43d554956981fd7e484e19bdfe4"
NATIVE_SHA256 = "b0bc60736eae08f4885ac39d948e572f4e9ee8ad081136e3d77f5fd5789b9083"
NATIVE_BINARY = "macos-arm64/Lib.framework/Versions/A/Lib"
ALLOWED_LINKS = {
    "macos-arm64/Lib.framework/Resources": "Versions/Current/Resources",
    "macos-arm64/Lib.framework/Headers": "Versions/Current/Headers",
    "macos-arm64/Lib.framework/Lib": "Versions/Current/Lib",
    "macos-arm64/Lib.framework/Modules": "Versions/Current/Modules",
    "macos-arm64/Lib.framework/Versions/Current": "A",
}


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(4 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def private_json(path, value):
    tmp = path.with_name(path.name + ".tmp")
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")
    os.replace(tmp, path)


def command(command, timeout=15):
    return subprocess.check_output(command, text=True, stderr=subprocess.STDOUT,
                                   timeout=timeout).strip()


def resources():
    result = {"utc": datetime.now(timezone.utc).isoformat(), "load": os.getloadavg()}
    for key, argv in {
        "disk": ["/bin/df", "-k", "/System/Volumes/Data"],
        "swap": ["/usr/sbin/sysctl", "vm.swapusage"],
        "memoryPressure": ["/usr/bin/memory_pressure", "-Q"],
    }.items():
        try:
            result[key] = command(argv, timeout=5)
        except Exception as error:
            result[key] = type(error).__name__
    return result


def verify_framework(root):
    if root.is_symlink():
        raise RuntimeError("Framework root must be an owned directory")
    info = plistlib.loads((root / "Info.plist").read_bytes())
    libraries = info.get("AvailableLibraries", [])
    if len(libraries) != 1 or libraries[0].get("LibraryIdentifier") != "macos-arm64" \
            or libraries[0].get("SupportedPlatform") != "macos" \
            or libraries[0].get("SupportedArchitectures") != ["arm64"] \
            or libraries[0].get("BinaryPath") != "Lib.framework/Versions/A/Lib":
        raise RuntimeError("Unexpected native platform closure")
    links = {str(p.relative_to(root)): os.readlink(p)
             for p in root.rglob("*") if p.is_symlink()}
    if links != ALLOWED_LINKS:
        raise RuntimeError("Unexpected generated framework symlink")
    for path in root.rglob("*"):
        if path.is_symlink() and not path.resolve().is_relative_to(root.resolve()):
            raise RuntimeError("Framework link escapes the product")
    binary = root / NATIVE_BINARY
    if not binary.is_file() or binary.is_symlink() or sha256(binary) != NATIVE_SHA256:
        raise RuntimeError("Native binary hash mismatch")
    return {"binarySHA256": NATIVE_SHA256, "bytes": binary.stat().st_size,
            "platform": "macos-arm64", "nativeSource": NATIVE_SOURCE,
            "symlinks": links}


def run_child(argv, environment, log_path, timeout, samples_path):
    descriptor = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as log:
        start = time.monotonic()
        child = subprocess.Popen(argv, env=environment, stdout=log,
                                 stderr=subprocess.STDOUT, start_new_session=True)
        sample_descriptor = os.open(samples_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(sample_descriptor, "w") as samples:
            next_sample = 0.0
            while child.poll() is None:
                elapsed = time.monotonic() - start
                if elapsed >= timeout:
                    # This group was created here for this exact owned child.
                    os.killpg(child.pid, signal.SIGTERM)
                    try:
                        child.wait(timeout=20)
                    except subprocess.TimeoutExpired:
                        os.killpg(child.pid, signal.SIGKILL)
                        child.wait(timeout=10)
                    return {"exitCode": child.returncode, "timeout": True,
                            "seconds": time.monotonic() - start, "pid": child.pid}
                if elapsed >= next_sample:
                    snapshot = resources()
                    snapshot["ownedChildPID"] = child.pid
                    snapshot["elapsedSeconds"] = elapsed
                    samples.write(json.dumps(snapshot) + "\n")
                    samples.flush()
                    next_sample = elapsed + 20
                time.sleep(1)
        return {"exitCode": child.returncode, "timeout": False,
                "seconds": time.monotonic() - start, "pid": child.pid}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--native-framework", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--jobs", type=int, required=True)
    arguments = parser.parse_args()
    source = arguments.source.resolve()
    evidence = arguments.evidence.absolute()
    if source != Path("/Users/m1/builds/pro02-macos-sdk-native-20261201") \
            or not evidence.is_relative_to(Path("/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor")) \
            or arguments.jobs < 1:
        raise RuntimeError("Unexpected owned probe scope")
    evidence.mkdir(mode=0o700, exist_ok=False)
    lock_path = evidence.parent / "macos-sdk-original-probe.lock"
    lock = os.fdopen(os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o600), "w")
    fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    result = {
        "schema": "pro02-original-macos-sdk-probe/v1",
        "sourceCommit": SOURCE_COMMIT, "nativeSource": NATIVE_SOURCE,
        "nativeBinarySHA256": NATIVE_SHA256,
        "nativeBuildInvocations": 0, "oneOriginalRuntimePerProcess": True,
        "status": "RUNNING", "phase": "preflight",
        "jobs": arguments.jobs, "startedUTC": datetime.now(timezone.utc).isoformat(),
        "uiAcceptance": "NOT_RUN_NO_MACOS_UI_PORT",
        "deploymentFloor": "macOS14-manifest-not-minimum-OS-runtime-acceptance",
    }
    try:
        if command(["/usr/bin/git", "-C", str(source), "rev-parse", "HEAD"]) != SOURCE_COMMIT:
            raise RuntimeError("Source commit changed")
        if command(["/usr/bin/git", "-C", str(source), "status", "--porcelain"]):
            raise RuntimeError("Consumer worktree is not clean")
        result["preflight"] = resources()
        available = shutil.disk_usage("/System/Volumes/Data").free
        result["freeBytesBefore"] = available
        # Observed package graph plus framework copy needs under 6 GiB. Keep a
        # small job-specific OS margin; neither raw load nor an idle target gates it.
        result["estimatedIncrementalBytes"] = 6 << 30
        result["jobSpecificMarginBytes"] = 2 << 30
        if available < result["estimatedIncrementalBytes"] + result["jobSpecificMarginBytes"]:
            raise RuntimeError("Insufficient space for this incremental probe")
        result["swift"] = command(["/usr/bin/xcrun", "swift", "--version"])
        result["xcode"] = command(["/usr/bin/xcodebuild", "-version"])
        result["framework"] = verify_framework(arguments.native_framework)
        target = source / "Dependencies/ManagedMiddleware/Lib.xcframework"
        if target.exists():
            verify_framework(target)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            staging = target.with_name("Lib.xcframework.pro02-macos-staging")
            if staging.exists() or staging.is_symlink():
                raise RuntimeError("Inspect earlier framework staging before reuse")
            shutil.copytree(arguments.native_framework, staging, symlinks=True)
            verify_framework(staging)
            os.replace(staging, target)
        result["installedFramework"] = verify_framework(target)
        environment = os.environ.copy()
        environment["PINKHA_ANY_NATIVE_ARTIFACT"] = "verified-unified-managed-v1"
        package = source / "Tools/ManagedDocuments/MacOSNativeAcceptance"
        scratch = package / ".build-macos-original"
        argv = ["/usr/bin/xcrun", "swift", "build", "--package-path", str(package),
                "--scratch-path", str(scratch), "--configuration", "debug",
                "--jobs", str(arguments.jobs), "--product", "unified-documents-macos-native"]
        result["phase"] = "compile"
        result["compileCommand"] = argv
        private_json(evidence / "input.json", result)
        private_json(evidence / "result.json", result)
        build = run_child(argv, environment, evidence / "compile.log", 1800,
                          evidence / "compile-resources.jsonl")
        result["compile"] = build
        result["compileLogSHA256"] = sha256(evidence / "compile.log")
        if build["exitCode"] != 0:
            result["status"] = "COMPILE_FAILED"
            return
        bins = subprocess.check_output(
            ["/usr/bin/xcrun", "swift", "build", "--package-path", str(package),
             "--scratch-path", str(scratch), "--configuration", "debug", "--show-bin-path"],
            env=environment, text=True, timeout=30).strip()
        executable = Path(bins) / "unified-documents-macos-native"
        if not executable.is_file() or not executable.resolve().is_relative_to(scratch.resolve()):
            raise RuntimeError("Expected owned executable missing")
        result["executableSHA256"] = sha256(executable)
        result["phase"] = "native-runtime"
        private_json(evidence / "result.json", result)
        native = run_child([str(executable), str(evidence / "acceptance.json")], environment,
                           evidence / "native.log", 300, evidence / "native-resources.jsonl")
        result["native"] = native
        result["nativeLogSHA256"] = sha256(evidence / "native.log")
        acceptance = evidence / "acceptance.json"
        if acceptance.exists():
            value = json.loads(acceptance.read_text())
            result["acceptanceSHA256"] = sha256(acceptance)
            result["checks"] = value.get("checks", [])
            result["status"] = "PASS" if native["exitCode"] == 0 and value.get("status") == "PASS" else "NATIVE_FAILED"
        else:
            result["status"] = "NATIVE_FAILED_NO_RECEIPT"
        result["sourceDirtyAfter"] = command(
            ["/usr/bin/git", "-C", str(source), "status", "--porcelain"])
    except Exception as error:
        result["status"] = "FAILED"
        result["failureType"] = type(error).__name__
        # Only this runner's static messages and process status enter the receipt.
        result["failure"] = str(error)[:1500]
    finally:
        result["finishedUTC"] = datetime.now(timezone.utc).isoformat()
        result["resourcesAfter"] = resources()
        result["freeBytesAfter"] = shutil.disk_usage("/System/Volumes/Data").free
        private_json(evidence / "result.json", result)
        lock.close()


if __name__ == "__main__":
    main()
