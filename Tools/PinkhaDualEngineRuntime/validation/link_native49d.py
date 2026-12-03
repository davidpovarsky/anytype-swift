#!/usr/bin/env python3
"""Link existing qualified Native49d products with the original Swift entries.

This is an ABI acceptance probe, not a native producer or application build.
It never executes the original empty-input entry. Runtime3, generated protobuf
Invocation acceptance, product behavior and physical devices remain separate.
"""
import argparse
import datetime
import hashlib
import json
import os
import signal
from pathlib import Path
import subprocess
import time

ENTRY_SHA = "e9969518beb10ee304b19649fa36d54fdc22eb38f4d85a721ecf0196ce47438e"
BRIDGE_SHA = "a10c42ed1ad21521b47ef45a4d1773fb1f62e0e1863918b2b92a616eae94d90e"
PROBE_SHA = "238e064b5fb703a25ac45e74f2fdf28f23b1e655736ea93c3b825630fedd894c"
LIBRARIES = {
    "simulator": ("ios-arm64-simulator", "iPhoneSimulator",
                  "arm64-apple-ios18.4-simulator",
                  "579a45cb5334cdc51c36a1937edff7bbdd55ee422d056e28badc16ca6dae3624"),
    "device": ("ios-arm64", "iPhoneOS", "arm64-apple-ios18.4",
               "63813d1951fd74877be89f61d4ab6e71b66abf4d6cab2147b14a0deacf4f4dc3"),
}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--developer-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--platform", action="append", choices=list(LIBRARIES))
    parser.add_argument("--configuration", action="append", choices=["Debug", "Release"])
    parser.add_argument("--timeout-seconds", type=int, default=300)
    args = parser.parse_args()
    if not 30 <= args.timeout_seconds <= 600:
        parser.error("timeout must be 30...600 seconds")
    workspace = args.workspace.resolve(strict=True)
    developer = args.developer_dir.resolve(strict=True)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    entry = workspace / "generated-entry.swift"
    bridge = workspace / "source/Modules/ProtobufMessages/Sources/PinkhaAnyEmbeddedBridge.swift"
    probe = workspace / "native49d_link_probe.swift"
    products = workspace / "source/Dependencies/Middleware/Lib.xcframework"
    compiler = developer / "Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc"
    receipt = {
        "schemaVersion": 1,
        "status": "RUNNING",
        "startedAtUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "scope": "Original native Swift entry plus production bridge ABI link only",
        "nativeSourceManifestSHA256": "49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35",
        "originalProducerRun": 46315551122,
        "developerDirectory": str(developer),
        "runtime3": "NOT_RUN",
        "generatedProtobufInvocation": "NOT_RUN",
        "applicationAcceptance": "NOT_RUN",
        "physicalDevice": "NOT_RUN",
        "commands": [],
    }
    def save():
        (output / "result.json").write_text(json.dumps(receipt, indent=2) + "\n")
    save()
    try:
        for path, expected in [(entry, ENTRY_SHA), (bridge, BRIDGE_SHA), (probe, PROBE_SHA)]:
            actual = digest(path)
            if actual != expected:
                raise ValueError("Source witness mismatch: " + str(path))
        platforms = args.platform or list(LIBRARIES)
        configurations = args.configuration or ["Debug", "Release"]
        receipt["inputSHA256"] = {
            "originalGeneratedEntry": ENTRY_SHA, "productionBridge": BRIDGE_SHA,
            "probe": PROBE_SHA,
        }
        environment = dict(os.environ)
        environment["DEVELOPER_DIR"] = str(developer)
        environment["PATH"] = str(compiler.parent) + ":" + str(developer / "usr/bin") + ":" + environment.get("PATH", "")
        toolchain = subprocess.run([str(compiler), "--version"], text=True,
                                   capture_output=True, timeout=30, check=True)
        receipt["swiftVersion"] = toolchain.stdout.strip()
        for platform in platforms:
            slice_name, sdk_name, target, expected = LIBRARIES[platform]
            framework_parent = products / slice_name
            library = framework_parent / "Lib.framework/Lib"
            if digest(library) != expected:
                raise ValueError("Native49d product mismatch: " + str(library))
            sdk = (developer / "Platforms" / (sdk_name + ".platform") /
                   "Developer/SDKs" / (sdk_name + ".sdk")).resolve(strict=True)
            for configuration in configurations:
                name = platform + "-" + configuration
                binary = output / name
                log = output / (name + ".log")
                command = [
                    str(compiler), "-parse-as-library", "-emit-executable",
                    "-D", "PINKHA_DUAL_ENGINE_RUNTIME", "-module-name", "PinkhaNative49dLinkProbe",
                    "-target", target, "-sdk", str(sdk), "-F", str(framework_parent),
                    "-framework", "Lib", "-framework", "Foundation",
                    "-framework", "Security", "-framework", "SystemConfiguration",
                    "-lc++", "-lresolv", "-module-cache-path", str(output / "module-cache"),
                ]
                command += ["-Onone", "-g"] if configuration == "Debug" else ["-O"]
                command += [str(entry), str(bridge), str(probe), "-o", str(binary)]
                row = {"platform": platform, "configuration": configuration, "status": "RUNNING",
                       "command": command, "nativeLibrarySHA256": expected}
                receipt["commands"].append(row)
                save()
                started = time.monotonic()
                with log.open("w") as stream:
                    process = subprocess.Popen(command, env=environment, stdout=stream,
                                               stderr=subprocess.STDOUT, start_new_session=True)
                    row["pid"] = process.pid
                    save()
                    try:
                        exit_code = process.wait(timeout=args.timeout_seconds)
                    except subprocess.TimeoutExpired:
                        try:
                            os.killpg(process.pid, signal.SIGTERM)
                        except ProcessLookupError:
                            pass
                        try:
                            process.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            try:
                                os.killpg(process.pid, signal.SIGKILL)
                            except ProcessLookupError:
                                pass
                            process.wait(timeout=5)
                        raise
                row["elapsedSeconds"] = time.monotonic() - started
                row["exitCode"] = exit_code
                row["status"] = "PASS" if exit_code == 0 else "FAIL"
                if exit_code == 0:
                    row["binarySHA256"] = digest(binary)
                    row["binaryBytes"] = binary.stat().st_size
                save()
        receipt["status"] = "PASS_ABI_LINK_ONLY" if all(
            row["status"] == "PASS" for row in receipt["commands"]) else "FAIL"
    except Exception as error:
        receipt["status"] = "BLOCKED" if isinstance(error, (subprocess.TimeoutExpired, FileNotFoundError)) else "FAIL"
        if receipt["commands"] and receipt["commands"][-1]["status"] == "RUNNING":
            receipt["commands"][-1]["status"] = receipt["status"]
            receipt["commands"][-1]["errorType"] = type(error).__name__
        receipt["errorType"] = type(error).__name__
        receipt["error"] = str(error)
    finally:
        receipt["finishedAtUTC"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        save()
    print(json.dumps({"status": receipt["status"], "receipt": str(output / "result.json")}))
    return 0 if receipt["status"] == "PASS_ABI_LINK_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
