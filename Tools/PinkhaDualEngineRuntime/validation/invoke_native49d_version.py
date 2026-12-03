#!/usr/bin/env python3
"""Run an original generated Heart version invocation using completed runtime products."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import time

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(data)
    return h.hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--developer-dir", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace.resolve()
    developer = args.developer_dir.resolve()
    output = root / "generated-invocation-r1"
    output.mkdir(exist_ok=False)
    receipt = {
        "scope": "Original generated AppGetVersion through Invocation and native Heart",
        "status": "RUNNING",
        "startedAtUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "commands": [],
        "runtime3": json.loads((root / "runtime3-r1.json").read_text()),
    }
    result = output / "result.json"
    def save():
        result.write_text(json.dumps(receipt, indent=2) + "\n")
    env = dict(os.environ, DEVELOPER_DIR=str(developer))
    env.pop("SDKROOT", None)
    def run(command, name, timeout=120):
        started = time.monotonic()
        path = output / (name + ".log")
        with path.open("w") as log:
            child = subprocess.Popen([str(item) for item in command], env=env,
                                     stdout=log, stderr=subprocess.STDOUT,
                                     start_new_session=True)
            row = {"command": [str(item) for item in command], "pid": child.pid,
                   "log": path.name}
            receipt["commands"].append(row)
            save()
            try:
                row["exitCode"] = child.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                row["timedOut"] = True
                os.killpg(child.pid, signal.SIGTERM)
                try:
                    row["exitCode"] = child.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    row["exitCode"] = child.wait(timeout=15)
            row["seconds"] = time.monotonic() - started
            row["logSHA256"] = sha(path)
            save()
        if row.get("timedOut") or row["exitCode"] != 0:
            raise RuntimeError(name + " did not succeed")
        return path.read_text()
    try:
        if receipt["runtime3"]["status"] == "RUNNING":
            raise RuntimeError("Original Runtime3 must finish before this acceptance")
        owner = json.loads((root / "owned-simulator.json").read_text())
        assert owner["owner"] == "pinkha-final01-native"
        receipt["simulator"] = owner
        source = root / "native49d_generated_invocation_probe.swift"
        assert sha(source) == "8f7b60f02361f4119bf4e02452906393b82f8e657cee3e8e7b10240a1e7df308"
        products = root / "runtime-derived-data/Build/Products/Debug-iphonesimulator"
        frameworks = products / "PackageFrameworks"
        framework = frameworks / "ProtobufMessages.framework/ProtobufMessages"
        native = root / "source/Dependencies/Middleware/Lib.xcframework/ios-arm64-simulator/Lib.framework/Lib"
        assert framework.is_file()
        assert sha(native) == "579a45cb5334cdc51c36a1937edff7bbdd55ee422d056e28badc16ca6dae3624"
        receipt["inputSHA256"] = {
            "probe": sha(source), "ProtobufMessages": sha(framework),
            "nativeLibrary": sha(native),
            "resolvedDependencies": sha(root / "source/Modules/PinkhaAnyRuntime/Package.resolved"),
        }
        tools = developer / "Toolchains/XcodeDefault.xctoolchain/usr/bin"
        executable = output / "original-generated-invocation"
        run([tools / "swiftc", "-parse-as-library", "-emit-executable",
             "-target", "arm64-apple-ios18.4-simulator",
             "-sdk", developer / "Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator.sdk",
             "-I", products, "-F", frameworks, "-F", products,
             "-framework", "ProtobufMessages", "-Xlinker", "-rpath", "-Xlinker", frameworks,
             "-module-cache-path", output / "module-cache", "-Onone", "-v",
             source, "-o", executable], "compile")
        receipt["binarySHA256"] = sha(executable)
        symbols = run([tools / "nm", "-gU", executable], "defined-symbols", 30)
        forbidden = {"_MobileVersion", "_crosscall2", "__cgo_topofstack"}
        present = {line.split()[-1] for line in symbols.splitlines() if line.split()} & forbidden
        receipt["duplicateNativeRuntimeSymbols"] = sorted(present)
        if present:
            raise RuntimeError("Consumer unexpectedly defines a second native runtime")
        dependencies = run([tools / "otool", "-L", executable], "dynamic-dependencies", 30)
        if "ProtobufMessages.framework/ProtobufMessages" not in dependencies:
            raise RuntimeError("Consumer did not link the original ProtobufMessages product")
        stdout = run([developer / "usr/bin/simctl", "spawn", owner["udid"], executable],
                     "execute")
        rows = []
        for line in stdout.splitlines():
            try:
                value = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(value, dict) and value.get("case") == "originalGeneratedAppGetVersionAndUnifiedIdentity":
                rows.append(value)
        if len(rows) != 1 or rows[0].get("status") != "PASS":
            raise RuntimeError("Actual generated invocation identity did not pass")
        receipt["observedResult"] = rows[0]
        receipt["status"] = "PASS_GENERATED_VERSION_INVOCATION_ONLY"
    except Exception as error:
        receipt["status"] = "FAILED"
        receipt["error"] = repr(error)
        raise
    finally:
        receipt["finishedAtUTC"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        save()

if __name__ == "__main__":
    main()
