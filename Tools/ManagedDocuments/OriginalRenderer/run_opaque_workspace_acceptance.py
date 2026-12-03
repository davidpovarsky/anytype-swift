#!/usr/bin/env python3
"""Qualify only the new opaque workspace identity case after exact Source8."""
from pathlib import Path
import fcntl
import hashlib
import importlib.util
import json
import os
import zipfile
from datetime import datetime, timezone

ROOT = Path("/Users/m1/builds/pro02-unified-documents-sdk-20261201")
EVIDENCE = Path("/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor/source-swift-r3")
SOURCE = "247c9dd79b6a66c93f0c7d512319dcec1a046312"
R1_SHA = "0790a48f3eeb5915fd4c22a0dce57a9ac8a50df1a5e69cc252c61826e45cb7f2"
R2_RESULT_SHA = "9faf3bfd0610a101f78d4977964e2f551ddde0eaa3d5a5df3281310ac38ceadc"
PATHS = ["Modules/UnifiedDocumentsSDK/Sources/UnifiedDocumentsSDK/DocumentContract.swift",
         "Modules/UnifiedDocumentsSDK/Tests/UnifiedDocumentsSDKPublicAPITests/UnifiedDocumentScopeTests.swift"]

def main():
    old = ROOT / "run-source-swift-r1.py"
    assert hashlib.sha256(old.read_bytes()).hexdigest() == R1_SHA
    spec = importlib.util.spec_from_file_location("exact_r1", old)
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    previous = EVIDENCE.parent / "source-swift-r2" / "result.json"
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == R2_RESULT_SHA
    assert json.loads(previous.read_text())["status"] == "PASS"
    lock = open(ROOT / "pro02-source-component.lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    EVIDENCE.mkdir(mode=0o700, exist_ok=False)
    runner.EVIDENCE = EVIDENCE
    result = {"schema":"pro02-source-swift-opaque-workspace/v1", "sourceCommit":SOURCE,
              "upstreamCommit":"4cd9e68390b32ca54a789289f258d568be1e53ef",
              "status":"RUNNING", "phase":"verify-materialize",
              "startedUTC":datetime.now(timezone.utc).isoformat(),
              "nativeBuildInvocations":0, "nativeRuntimeInvocations":0,
              "earlierEightTestsExecuted":0,
              "runnerSHA256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        manifest = json.loads((ROOT / "source.json").read_text())
        assert manifest["sourceCommit"] == "842131109b43bcdeb14027a7355a13dc44de681c"
        data = json.loads((ROOT / "scope-source-payload.json").read_text())
        assert data["sourceCommit"] == SOURCE and sorted(data["files"]) == sorted(PATHS)
        allowed_locks = {"Modules/PinkhaAnyEngine/Package.resolved",
                         "Modules/PinkhaAnyHost/Package.resolved",
                         "Modules/UnifiedDocumentsSDK/Package.resolved"}
        for relative, item in manifest["files"].items():
            actual = hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
            if actual != item["sha256"] and relative not in allowed_locks:
                raise RuntimeError("Unexpected preexisting source delta: " + relative)
        installed = {}
        with zipfile.ZipFile(EVIDENCE / "previous-source.zip", "x", compression=zipfile.ZIP_DEFLATED) as backup:
            for relative in PATHS:
                target = ROOT / relative
                if target.is_symlink() or not target.resolve().is_relative_to(ROOT.resolve()):
                    raise RuntimeError("Source target escapes workspace")
                old_data = target.read_bytes() if target.exists() else None
                if relative not in manifest["files"] and old_data is not None:
                    raise RuntimeError("New test source already exists")
                if old_data is not None:
                    backup.writestr(relative, old_data)
                new_data = data["files"][relative].encode("utf-8")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(new_data)
                installed[relative] = {"bytes":len(new_data), "sha256":hashlib.sha256(new_data).hexdigest(),
                    "previousSHA256":hashlib.sha256(old_data).hexdigest() if old_data is not None else None}
        result["changedFiles"] = installed
        runner.write_json(EVIDENCE / "input.json", {"sourceCommit":SOURCE,"baseSource":manifest,"changedFiles":installed})
        result["before"] = runner.resources()
        result["phase"] = "sdk-opaque-workspace"
        runner.write_json(EVIDENCE / "result.json", result)
        outcome = runner.run_phase("sdk-opaque-workspace", "Modules/UnifiedDocumentsSDK",
            "UnifiedDocumentScopeTests/testOpaqueWorkspacePreservesExactUTF8ThroughScopeHashingAndSourceIdentityAdmission", 1)
        result["outcome"] = outcome
        result["status"] = outcome["status"]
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
