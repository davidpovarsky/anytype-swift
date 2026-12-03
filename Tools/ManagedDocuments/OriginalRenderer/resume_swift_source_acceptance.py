#!/usr/bin/env python3
"""Resume only Host5/SDK2 after the original manifest's exact resolver pin."""
from pathlib import Path
import fcntl
import hashlib
import importlib.util
import json
import os
import signal
import subprocess
import time
from datetime import datetime, timezone

ROOT = Path("/Users/m1/builds/pro02-unified-documents-sdk-20261201")
EVIDENCE = Path("/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor/source-swift-r2")
PREVIOUS_RUNNER_SHA = "0790a48f3eeb5915fd4c22a0dce57a9ac8a50df1a5e69cc252c61826e45cb7f2"


def resolve(package):
    args = ["/usr/bin/xcrun", "swift", "package", "--package-path", str(ROOT / package),
            "--scratch-path", str(ROOT / ".build-sdk"), "resolve"]
    lockfile = ROOT / package / "Package.resolved"
    before = hashlib.sha256(lockfile.read_bytes()).hexdigest() if lockfile.exists() else None
    logpath = EVIDENCE / (Path(package).name + "-resolve.log")
    started = time.monotonic()
    with open(os.open(logpath, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as log:
        child = subprocess.Popen(args, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                 stdin=subprocess.DEVNULL, start_new_session=True)
        try:
            code = child.wait(timeout=300)
        except subprocess.TimeoutExpired:
            os.killpg(child.pid, signal.SIGTERM)
            try:
                child.wait(timeout=20)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait(timeout=10)
            code = child.returncode
    result = {"command": args, "exitCode": code, "seconds": time.monotonic() - started,
              "logSHA256": hashlib.sha256(logpath.read_bytes()).hexdigest(), "beforeSHA256": before}
    if lockfile.exists():
        result["afterSHA256"] = hashlib.sha256(lockfile.read_bytes()).hexdigest()
        result["pins"] = json.loads(lockfile.read_text()).get("pins", [])
    return result


def main():
    old = ROOT / "run-source-swift-r1.py"
    assert hashlib.sha256(old.read_bytes()).hexdigest() == PREVIOUS_RUNNER_SHA
    spec = importlib.util.spec_from_file_location("exact_r1", old)
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    EVIDENCE.mkdir(mode=0o700, exist_ok=False)
    runner.EVIDENCE = EVIDENCE
    lock = open(ROOT / "pro02-source-component.lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    result = {"schema": "pro02-source-swift-components-r2/v1",
              "sourceCommit": runner.SOURCE, "status": "RUNNING", "phase": "verify",
              "startedUTC": datetime.now(timezone.utc).isoformat(),
              "nativeBuildInvocations": 0, "nativeRuntimeInvocations": 0,
              "engineRoute": "REUSED_SOURCE_SWIFT_R1_ONE_PASS",
              "reason": "Standalone Host resolved file retained an older TorahInspector revision; original manifest requires 6da2de8f.",
              "runnerSHA256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        manifest = json.loads((ROOT / "source.json").read_text())
        assert manifest["sourceCommit"] == runner.SOURCE
        derived = []
        for relative, item in manifest["files"].items():
            actual = hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
            if actual != item["sha256"]:
                if relative not in ["Modules/PinkhaAnyEngine/Package.resolved",
                                     "Modules/PinkhaAnyHost/Package.resolved",
                                     "Modules/UnifiedDocumentsSDK/Package.resolved"]:
                    raise RuntimeError("Unexpected source delta: " + relative)
                derived.append({"path": relative, "originalSHA256": item["sha256"], "actualSHA256": actual})
        result["derivedResolverInputs"] = derived
        result["before"] = runner.resources()
        result["resolutions"] = {}
        for package in ["Modules/PinkhaAnyHost", "Modules/UnifiedDocumentsSDK"]:
            result["phase"] = "resolve-" + Path(package).name
            runner.write_json(EVIDENCE / "result.json", result)
            outcome = resolve(package)
            result["resolutions"][package] = outcome
            if outcome["exitCode"] != 0:
                result["status"] = "RESOLUTION_FAILED"
                return
        phases = [
            ("host-source-contract", "Modules/PinkhaAnyHost", "ManagedSourceContractTests", 5),
            ("sdk-source-queue", "Modules/UnifiedDocumentsSDK",
             "ManagedDocumentsOfflineQueueTests/testTargetedDrainAndReconciliationNeverDispatchAnotherDocumentsCapturedIntent|"
             "ManagedDocumentsOfflineQueueTests/testSourceIdentityQueueUsesOriginalJournalNetworkAcrossColdOpenAndLostAcknowledgement", 2)
        ]
        result["phases"] = {}
        for name, package, selector, count in phases:
            result["phase"] = name
            runner.write_json(EVIDENCE / "result.json", result)
            outcome = runner.run_phase(name, package, selector, count)
            result["phases"][name] = outcome
            if outcome["status"] != "PASS":
                result["status"] = "FAILED"
                return
        result["status"] = "PASS"
        result["sdkCompilation"] = "PASS_WITH_TWO_NEW_QUEUE_TESTS"
    except Exception as error:
        result["status"] = "FAILED"
        result["failureType"] = type(error).__name__
        result["failure"] = str(error)[:1800]
    finally:
        result["finishedUTC"] = datetime.now(timezone.utc).isoformat()
        result["after"] = runner.resources()
        runner.write_json(EVIDENCE / "result.json", result)
        lock.close()


if __name__ == "__main__":
    main()
