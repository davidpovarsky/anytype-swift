#!/usr/bin/env python3
"""Qualify only the new source/queue component gates on an exact source archive."""
from pathlib import Path
import fcntl
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import tarfile
import time
import zipfile
from datetime import datetime, timezone

WORKSPACE = Path("/Users/m1/builds/pro02-unified-documents-sdk-20261201")
EVIDENCE = Path("/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor/source-swift-r1")
SOURCE = "842131109b43bcdeb14027a7355a13dc44de681c"
ARCHIVE_SHA = "7cf0414dbd8e922a0cf2e60c4b932160157420a01cf20a176adf00dbf39811ef"
ROOTS = ["Modules/PinkhaAnyEngine", "Modules/PinkhaAnyHost",
         "Modules/PinkhaAnyIntegration", "Modules/PinkhaKit", "Modules/UnifiedDocumentsSDK"]
JOBS = 4


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")
    path.chmod(0o600)


def resources():
    result = {"utc": datetime.now(timezone.utc).isoformat(), "loadDiagnosticOnly": os.getloadavg()}
    for name, args in {
        "disk": ["/bin/df", "-k", "/System/Volumes/Data"],
        "swap": ["/usr/sbin/sysctl", "vm.swapusage"],
        "memory": ["/usr/bin/memory_pressure", "-Q"]
    }.items():
        try:
            result[name] = subprocess.check_output(args, text=True, timeout=5).strip()
        except Exception as error:
            result[name] = type(error).__name__
    return result


def run_phase(name, package, selector, expected):
    command = ["/usr/bin/xcrun", "swift", "test", "--package-path", str(WORKSPACE / package),
               "--scratch-path", str(WORKSPACE / ".build-sdk"), "--jobs", str(JOBS),
               "--skip-update", "--filter", selector]
    # Preserve the existing package's actual lock when one was already resolved.
    if (WORKSPACE / package / "Package.resolved").exists():
        command.insert(-2, "--force-resolved-versions")
    before = resources()
    log_path = EVIDENCE / (name + ".log")
    started = time.monotonic()
    with open(os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as log:
        child = subprocess.Popen(command, cwd=WORKSPACE, stdout=log, stderr=subprocess.STDOUT,
                                 stdin=subprocess.DEVNULL, start_new_session=True)
        deadline = started + 1200
        snapshots = []
        while child.poll() is None:
            if time.monotonic() > deadline:
                os.killpg(child.pid, signal.SIGTERM)
                try:
                    child.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    child.wait(timeout=10)
                break
            snapshots.append(resources())
            time.sleep(10)
    text = log_path.read_text(errors="replace")
    passed = sorted(set(re.findall(r"Test Case '([^']+)' passed", text)))
    failed = sorted(set(re.findall(r"Test Case '([^']+)' failed", text)))
    outcome = {
        "command": command, "pid": child.pid, "exitCode": child.returncode,
        "seconds": time.monotonic() - started, "expectedCount": expected,
        "passed": passed, "failed": failed, "logSHA256": sha(log_path.read_bytes()),
        "preflight": before, "resources": snapshots,
        "status": "PASS" if child.returncode == 0 and len(passed) == expected and not failed else "FAILED"
    }
    resolved = WORKSPACE / package / "Package.resolved"
    if resolved.exists():
        data = resolved.read_bytes()
        (EVIDENCE / (name + "-Package.resolved")).write_bytes(data)
        outcome["resolvedSHA256"] = sha(data)
    write_json(EVIDENCE / (name + ".json"), outcome)
    return outcome


def main():
    EVIDENCE.mkdir(mode=0o700, parents=True, exist_ok=False)
    lock = open(WORKSPACE / "pro02-source-component.lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    result = {
        "schema": "pro02-source-swift-components/v1", "sourceCommit": SOURCE,
        "sourceContract": "a5b2b2e200089a594670aba6e9b009b2864ead36",
        "sourceTests": "e709d4d8eae1b028cc21bbc0c2242c2a3b6fb35a",
        "targetedQueue": "fc23328172ab601eac0f2ce838c980044d1a46bf",
        "sourceQueue": "4e34b07468762484d9bb4e3a62df56501d0ae727",
        "nativeBuildInvocations": 0, "nativeRuntimeInvocations": 0,
        "oldTestMethodsExecuted": 0, "status": "RUNNING", "phase": "materialize",
        "jobs": JOBS, "startedUTC": datetime.now(timezone.utc).isoformat(),
        "runnerSHA256": sha(Path(__file__).read_bytes()), "preflight": resources()
    }
    try:
        if shutil.disk_usage("/System/Volumes/Data").free < 6 * (1 << 30):
            raise RuntimeError("Insufficient space for this incremental component gate")
        archive = WORKSPACE / "source-842131109b.tar.gz"
        manifest = json.loads((WORKSPACE / "source.json").read_text())
        if manifest["sourceCommit"] != SOURCE or manifest["roots"] != ROOTS or sha(archive.read_bytes()) != ARCHIVE_SHA:
            raise RuntimeError("Exact source archive mismatch")
        expected = manifest["files"]
        for root in ROOTS:
            for file in (WORKSPACE / root).rglob("*.swift"):
                relative = str(file.relative_to(WORKSPACE))
                if not any(part.startswith(".build") or part == ".swiftpm" for part in file.parts):
                    if relative not in expected:
                        raise RuntimeError("Unexpected source requires inspection: " + relative)
        old = {}
        with tarfile.open(archive) as source, zipfile.ZipFile(
                EVIDENCE / "prior-changed-source.zip", "x", compression=zipfile.ZIP_DEFLATED) as backup:
            for entry in source:
                if entry.isdir():
                    continue
                if not entry.isfile() or entry.name not in expected or ".." in Path(entry.name).parts:
                    raise RuntimeError("Unexpected source archive entry")
                data = source.extractfile(entry).read()
                if sha(data) != expected[entry.name]["sha256"]:
                    raise RuntimeError("Source entry digest mismatch")
                target = WORKSPACE / entry.name
                if target.is_symlink() or not target.resolve().is_relative_to(WORKSPACE.resolve()):
                    raise RuntimeError("Source path escapes workspace")
                if target.exists():
                    before = target.read_bytes()
                    old[entry.name] = sha(before)
                    if before == data:
                        continue
                    backup.writestr(entry.name, before)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
        for relative, item in expected.items():
            if sha((WORKSPACE / relative).read_bytes()) != item["sha256"]:
                raise RuntimeError("Installed source digest mismatch")
        write_json(EVIDENCE / "source.json", manifest)
        write_json(EVIDENCE / "previous-source.json", old)
        result["swift"] = subprocess.check_output(["/usr/bin/xcrun", "swift", "--version"], text=True, timeout=10).strip()
        result["sourceArchiveSHA256"] = ARCHIVE_SHA
        result["sourceFiles"] = len(expected)
        phases = [
            ("engine-source-route", "Modules/PinkhaAnyEngine", "ManagedSourceRouteTests", 1),
            ("host-source-contract", "Modules/PinkhaAnyHost", "ManagedSourceContractTests", 5),
            ("sdk-source-queue", "Modules/UnifiedDocumentsSDK",
             "ManagedDocumentsOfflineQueueTests/testTargetedDrainAndReconciliationNeverDispatchAnotherDocumentsCapturedIntent|"
             "ManagedDocumentsOfflineQueueTests/testSourceIdentityQueueUsesOriginalJournalNetworkAcrossColdOpenAndLostAcknowledgement", 2)
        ]
        result["phases"] = {}
        for name, package, selector, expected_count in phases:
            result["phase"] = name
            write_json(EVIDENCE / "result.json", result)
            outcome = run_phase(name, package, selector, expected_count)
            result["phases"][name] = outcome
            if outcome["status"] != "PASS":
                result["status"] = "FAILED"
                return
        result["status"] = "PASS"
        result["sdkCompilation"] = "PASS_WITH_THE_TWO_NEW_QUEUE_TESTS"
    except Exception as error:
        result["status"] = "FAILED"
        result["failureType"] = type(error).__name__
        result["failure"] = str(error)[:1800]
    finally:
        result["finishedUTC"] = datetime.now(timezone.utc).isoformat()
        result["after"] = resources()
        write_json(EVIDENCE / "result.json", result)
        lock.close()


if __name__ == "__main__":
    main()
