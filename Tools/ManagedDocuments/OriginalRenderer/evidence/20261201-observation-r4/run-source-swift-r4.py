#!/usr/bin/env python3
"""Qualify the awaited observer and its one affected original stream case."""
from pathlib import Path
import fcntl
import hashlib
import importlib.util
import json
import zipfile
from datetime import datetime, timezone
ROOT = Path("/Users/m1/builds/pro02-unified-documents-sdk-20261201")
EVIDENCE = Path("/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor/source-swift-r4")
SOURCE = "bb97828fb1cbafee91562cfbb891f0872fc37d55"
R1_SHA = "0790a48f3eeb5915fd4c22a0dce57a9ac8a50df1a5e69cc252c61826e45cb7f2"
R3_RESULT_SHA = "d8ffde144786ea79b7f57310302b54efd6c2baa8032f085bdce172346b5fabfc"
PATHS = ["Modules/UnifiedDocumentsSDK/Sources/UnifiedDocumentsSDK/NativeDocumentObservation.swift",
         "Modules/UnifiedDocumentsSDK/Tests/UnifiedDocumentsSDKTests/NativeDocumentObservationTests.swift"]

def main():
    old = ROOT / "run-source-swift-r1.py"
    assert hashlib.sha256(old.read_bytes()).hexdigest() == R1_SHA
    spec = importlib.util.spec_from_file_location("exact_r1", old)
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    previous = EVIDENCE.parent / "source-swift-r3" / "result.json"
    assert hashlib.sha256(previous.read_bytes()).hexdigest() == R3_RESULT_SHA
    assert json.loads(previous.read_text())["status"] == "PASS"
    lock = open(ROOT / "pro02-source-component.lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    EVIDENCE.mkdir(mode=0o700, exist_ok=False)
    runner.EVIDENCE = EVIDENCE
    result = {"schema":"pro02-sdk-awaited-observation/v1","sourceCommit":SOURCE,
              "upstreamCommit":"1ceac293e7d31ff7275a869426038bb1bf43978a",
              "status":"RUNNING","phase":"materialize",
              "startedUTC":datetime.now(timezone.utc).isoformat(),
              "nativeBuildInvocations":0,"nativeRuntimeInvocations":0,
              "newTests":1,"affectedOldTests":1,"unaffectedOldTestsExecuted":0,
              "runnerSHA256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        data = json.loads((ROOT / "observation-source-payload.json").read_text())
        assert sorted(data) == sorted(PATHS)
        for path, item in data.items():
            target = ROOT / path
            if target.is_symlink() or not target.resolve().is_relative_to(ROOT.resolve()):
                raise RuntimeError("Source path escapes workspace")
            actual = hashlib.sha256(target.read_bytes()).hexdigest() if target.exists() else None
            if actual != item["beforeSHA256"]:
                raise RuntimeError("Unexpected prior input: " + path)
            if hashlib.sha256(item["content"].encode()).hexdigest() != item["sha256"]:
                raise RuntimeError("Incoming source digest mismatch")
        with zipfile.ZipFile(EVIDENCE / "previous-source.zip", "x", compression=zipfile.ZIP_DEFLATED) as backup:
            for path, item in data.items():
                target = ROOT / path
                if target.exists(): backup.write(target, path)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(item["content"])
        inputs = {path:{key:value for key,value in item.items() if key != "content"} for path,item in data.items()}
        result["changedFiles"] = inputs
        runner.write_json(EVIDENCE / "input.json", {"sourceCommit":SOURCE,"changedFiles":inputs})
        result["before"] = runner.resources()
        result["phase"] = "sdk-awaited-observation"
        runner.write_json(EVIDENCE / "result.json", result)
        result["outcome"] = runner.run_phase("sdk-awaited-observation", "Modules/UnifiedDocumentsSDK",
          "NativeDocumentObservationTests/testAwaitedObservationDrainsNativeReadAndCallbackAndPropagatesRetirement|"
          "UnifiedDocumentsSDKTests/testNativeObservationRefreshesOnMetadataChangeAndEndsWhenAccessIsRevoked", 2)
        result["status"] = result["outcome"]["status"]
    except Exception as error:
        result["status"]="FAILED";result["failureType"]=type(error).__name__;result["failure"]=str(error)[:1800]
    finally:
        result["finishedUTC"]=datetime.now(timezone.utc).isoformat()
        result["after"]=runner.resources()
        runner.write_json(EVIDENCE / "result.json",result)
        lock.close()
if __name__=="__main__": main()
