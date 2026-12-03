#!/usr/bin/env python3
"""Build one explicit experimental Heart+Any Apple slice from exact source.

This produces compiler/provenance evidence, not app acceptance or a release.
All source, checksum and generated-module guards remain fail-closed.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import shutil
import signal
import struct
import subprocess
import sys
import time
import zipfile

sys.dont_write_bytecode = True
import materialize_assets as source_packet
import module_graph
from runtime_go import NATIVE_LIBRARIES

GO = Path("/Users/m1/toolchains/anytapy-go1.27.4/go/bin/go")
DEPENDENCY_CONTROLLER_SHA = "0c817669ad5c5868d3ad81ce9e8e19d5b308591a1763781b6ed3960cefb1811d"
DEPENDENCY_ARCHIVE_SHA = "a20d84bcffa31bab35909ad0555142ec5b1f54f07c1482fb023675ad81309159"
ADMISSION_MARGIN = 2 * 1024**3
EMERGENCY_FREE = 2 * 1024**3
ESTIMATED_PHASE_ADDITIONAL = 5 * 1024**3 // 2
SOURCE_COMMIT = "fe2c7b8f8260df70af170dd1842938dda761e444"

def require(ok, reason):
    source_packet.require(ok, reason)

def inventory(root):
    result = {}
    for p in sorted(root.rglob("*")):
        require(not p.is_symlink(), "artifact_symlink")
        if p.is_file():
            result[str(p.relative_to(root))] = {"bytes": p.stat().st_size, "sha256": source_packet.digest(p)}
    return result

def extra_libraries(source):
    return {name: {"sha256": sha, "bytes": (source / name).stat().st_size}
            for name, sha in NATIVE_LIBRARIES.items()}

def raw_macho_versions(path, variant):
    """Read every Mach-O member of the generated Go archive, without extraction."""
    data = path.read_bytes()
    # Xcode 27 can wrap a single arm64 ar archive in a universal container.
    # Inspect its one complete slice, then check every member as before.
    if data[:4] in (bytes.fromhex("cafebabe"), bytes.fromhex("cafebabf")):
        wide = data[:4] == bytes.fromhex("cafebabf")
        fmt = ">IIQQII" if wide else ">IIIII"
        require(len(data) >= 8 + struct.calcsize(fmt) and struct.unpack_from(">I", data, 4)[0] == 1,
                "exactly_one_universal_slice_required")
        cpu, subtype, start, size, alignment, *reserved = struct.unpack_from(fmt, data, 8)
        require(cpu == 0x0100000c and subtype == 0 and alignment <= 30 and not any(reserved)
                and start >= 8 + struct.calcsize(fmt) and start % (1 << alignment) == 0
                and size > 0 and start + size == len(data), "invalid_universal_arm64_archive")
        data = data[start:]
    require(data[:8] == b"!<arch>\n", "go_static_archive_required")
    offset, rows = 8, []
    while offset < len(data):
        header = data[offset:offset + 60]
        require(len(header) == 60 and header[58:60] == b"\x60\n", "invalid_ar_header")
        size = int(header[48:58].strip())
        name = header[:16].decode("ascii").strip()
        body = data[offset + 60:offset + 60 + size]
        require(len(body) == size, "truncated_ar_member")
        if name.startswith("#1/"):
            length = int(name[3:])
            name, body = body[:length].rstrip(b"\0").decode("utf-8"), body[length:]
        if body[:4] == b"\xcf\xfa\xed\xfe":
            require(len(body) >= 32, "truncated_macho")
            _, cpu, _, _, ncmds, sizeofcmds, _, _ = struct.unpack_from("<8I", body)
            require(cpu == 0x0100000C, "unexpected_go_archive_architecture")
            cursor, build = 32, []
            for _ in range(ncmds):
                command, length = struct.unpack_from("<2I", body, cursor)
                require(length >= 8 and cursor + length <= 32 + sizeofcmds <= len(body), "invalid_macho_commands")
                if command == 0x32:
                    platform_id, minimum, sdk, _ = struct.unpack_from("<4I", body, cursor + 8)
                    build.append((platform_id, minimum, sdk))
                cursor += length
            expected_platform = 7 if variant == "simulator" else 2
            require(len(build) == 1 and build[0][0] == expected_platform
                    and build[0][1] == (18 << 16 | 4 << 8), "go_archive_deployment_target_changed:" + name)
            rows.append({"member": name, "platform": build[0][0], "minimum": "18.4", "sdkEncoded": build[0][2]})
        offset += 60 + size + size % 2
    require(offset == len(data) and rows, "empty_or_truncated_go_archive")
    return rows

def swift_probe(path):
    path.write_text(
        "import Foundation\nimport Lib\n"
        "func checkManagedGeneratedEntries() throws {\n"
        "  let version: String = Lib.MobileVersion()\n"
        "  let result = Lib.MobileStartBoundWithResult(\"\", \"\", \"\", \"\", \"\", \"\", \"\")\n"
        "  if let result { let _: Int32 = result.code; let _: String = result.address;"
        " let _: String = result.message; let _: String = result.networkID }\n"
        "  var error: NSError?\n  let _: Bool = Lib.MobileStop(&error)\n  Lib.MobileStopNow()\n"
        "  let capture: Data? = Lib.ServicePinkhaCaptureLoadedAccountSource(\"\", \"\", \"\", \"\", \"\", &error)\n"
        "  let _: Bool = Lib.ServicePinkhaCancelLoadedAccountSourceCapture(\"\", \"\")\n"
        "  let _: Bool = Lib.ServicePinkhaValidateLoadedAccountSourceCapture(\"\", \"\", \"\", &error)\n"
        "  let _: Bool = Lib.ServicePinkhaReleaseLoadedAccountSourceCapture(\"\", \"\")\n"
        "  let _ = Lib.ServicePinkhaTorahAuthorizedOperationRead\n"
        "  let _ = Lib.ServicePinkhaSemanticAnchorCapture\n"
        "  _ = version; _ = capture\n}\n")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--slice", choices=("simulator", "device"), required=True)
    parser.add_argument("--native-dependencies", type=Path, required=True)
    parser.add_argument("--controller-sha", required=True)
    parser.add_argument("--go-jobs", type=int, default=2)
    parser.add_argument("--go-cache", type=Path, default=Path("/Users/m1/caches/anytapy-go1.27.4-build"))
    parser.add_argument("--module-cache", type=Path, default=Path("/Users/m1/caches/anytapy-go-mod"))
    parser.add_argument("--resume-built-slice", action="store_true",
                        help="Finish checks on the identified retained universal-arm64 build.")
    args = parser.parse_args()
    require(platform.system() == "Darwin" and platform.machine() == "arm64", "actual_apple_silicon_required")
    root, controller = args.root, Path(__file__).resolve().parent
    require(root.is_dir() and root.resolve() == root and root.parent == Path("/Users/m1/builds")
            and root.name.startswith("notebook-managed-unified-"), "fresh_owned_managed_build_root_required")
    require(re.fullmatch(r"[0-9a-f]{40}", args.controller_sha), "exact_controller_commit_required")
    require(1 <= args.go_jobs <= (os.cpu_count() or 1), "bounded_go_parallelism_required")
    for cache in (args.go_cache, args.module_cache):
        require(cache.is_absolute() and cache.resolve() == cache and cache.is_relative_to(Path("/Users/m1")),
                "owned_existing_cache_path_required")
    original_phase = root / "slices" / args.slice
    phase = original_phase.with_name(args.slice + "-verification") if args.resume_built_slice else original_phase
    require(not phase.exists(), "fresh_slice_required_preserve_previous_attempt")
    phase.mkdir(mode=0o700, parents=True)
    evidence = phase / "evidence"
    evidence.mkdir(mode=0o700)
    source = root / "source"
    manifest = source_packet.load_manifest()
    require(manifest["sourceAuthority"]["aggregateGitCommit"] == SOURCE_COMMIT, "native_snapshot_changed")
    receipt = {"status": "FAIL", "profile": "verified-unified-managed-v1",
               "sourceManifestSHA256": source_packet.MANIFEST_SHA,
               "nativeSourceCommit": SOURCE_COMMIT, "slice": args.slice,
               "suppliedControllerCommit": args.controller_sha,
               "controllerSHA256": source_packet.digest(Path(__file__)),
               "commands": [], "runtimeAcceptance": "NOT_RUN", "productAcceptance": "NOT_RUN",
               "sourceUnchanged": None}
    def run(argv, name, cwd=None, environment=None, timeout=300):
        command = [str(v) for v in argv]
        log = evidence / (name + ".log")
        require(not log.exists(), "command_receipt_replay:" + name)
        item = {"name": name, "argv": command, "cwd": str(cwd or root), "started": time.time()}
        receipt["commands"].append(item)
        with log.open("xb") as stream:
            process = subprocess.Popen(command, cwd=cwd or root, env=environment, stdout=stream,
                                       stderr=subprocess.STDOUT, start_new_session=True)
            reason = None
            while process.poll() is None:
                if time.time() - item["started"] > timeout:
                    reason = "command_timeout"
                elif shutil.disk_usage(root).free < EMERGENCY_FREE:
                    reason = "owned_build_emergency_disk_stop"
                if reason:
                    os.killpg(process.pid, signal.SIGTERM)
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        os.killpg(process.pid, signal.SIGKILL)
                        process.wait()
                    break
                time.sleep(1)
        item.update(exitCode=process.returncode, elapsedSeconds=time.time() - item["started"],
                    logSHA256=source_packet.digest(log), stopReason=reason,
                    status="PASS_EXIT_0" if process.returncode == 0 and reason is None else "FAIL")
        source_packet.write_json(evidence / (name + ".command.json"), item)
        require(item["status"] == "PASS_EXIT_0", "actual_command_failed:" + name)
        return log
    def finish(output, env, bindings, heart_version, any_version):
        info = plistlib.loads((output / "Info.plist").read_bytes())
        libraries = info["AvailableLibraries"]
        require(len(libraries) == 1, "one_requested_slice_required")
        library = libraries[0]
        require(library["SupportedArchitectures"] == ["arm64"] and library["SupportedPlatform"] == "ios"
                and library.get("SupportedPlatformVariant", "device") == args.slice,
                "requested_slice_metadata_changed")
        framework = output / library["LibraryIdentifier"] / library["LibraryPath"]
        binary = framework / "Lib"
        receipt["rawGoArchiveSHA256"] = source_packet.digest(binary)
        receipt["rawGoMachOMembers"] = raw_macho_versions(binary, args.slice)
        tantivy = "ios-arm64-sim" if args.slice == "simulator" else "ios-arm64"
        packed = phase / "Lib-with-tantivy.a"
        run(["xcrun", "libtool", "-static", "-o", packed, binary,
             source / "heart/deps/libs" / tantivy / "libtantivy_go.a"], "tantivy-repack", environment=env, timeout=180)
        shutil.copyfile(packed, binary)
        symbols_log = run(["xcrun", "nm", "--no-llvm-bc", "-gU", binary], "combined-symbols", environment=env, timeout=180)
        symbols = symbols_log.read_text()
        for required in ("ServicePinkhaCaptureLoadedAccountSource", "ServicePinkhaCancelLoadedAccountSourceCapture",
                         "ServicePinkhaValidateLoadedAccountSourceCapture", "ServicePinkhaReleaseLoadedAccountSourceCapture",
                         "ServicePinkhaTorahAuthorizedOperationRead", "ServicePinkhaSemanticAnchorCapture",
                         "MobileStartBoundWithResult", "MobileStopNow", "MobileVersion"):
            require("_" + required in symbols, "combined_export_missing:" + required)
        for required in ("_crosscall2", "__cgo_wait_runtime_init_done"):
            require(sum(bool(line.split()) and line.split()[-1] == required for line in symbols.splitlines()) == 1,
                    "duplicate_or_missing_go_runtime:" + required)
        probe = phase / "generated-entry.swift"
        swift_probe(probe)
        sdk_name = "iphonesimulator" if args.slice == "simulator" else "iphoneos"
        sdk = run(["xcrun", "--sdk", sdk_name, "--show-sdk-path"], "sdk-path", timeout=30).read_text().strip()
        run(["xcrun", "swiftc", "-typecheck", "-target", "arm64-apple-ios27.0" +
             ("-simulator" if args.slice == "simulator" else ""), "-sdk", sdk,
             "-F", output / library["LibraryIdentifier"], "-module-cache-path", phase / "swift-module-cache", probe],
            "generated-swift-entry-typecheck", environment=env, timeout=180)
        framework_files = inventory(output)
        source_packet.write_json(phase / "framework-files.json", framework_files)
        archive = phase / "Lib.xcframework.zip"
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=5) as zipped:
            for name in framework_files:
                zipped.write(output / name, "Lib.xcframework/" + name)
        receipt.update(status="EXACT_SOURCE_SINGLE_GO_RUNTIME_APPLE_SLICE_BUILT_NOT_APP_ACCEPTED",
                       heartVersion=heart_version, anyVersion=any_version,
                       anyRuntimeVersion="any " + any_version + " (commit " + SOURCE_COMMIT +
                           ", built " + manifest["runtimeBuildDate"] + ")",
                       independentGoRuntimeCount=1, nativeLibraryBuildInvocations=1,
                       linkerBindings=bindings, binarySHA256=source_packet.digest(binary),
                       binaryBytes=binary.stat().st_size,
                       frameworkInventorySHA256=source_packet.digest(phase / "framework-files.json"),
                       archiveSHA256=source_packet.digest(archive), archiveBytes=archive.stat().st_size)
    try:
        receipt["freeBytesBefore"] = shutil.disk_usage(root).free
        receipt["phaseBudget"] = {"estimatedAdditionalBytes": ESTIMATED_PHASE_ADDITIONAL, "admissionMarginBytes": ADMISSION_MARGIN, "emergencyFreeBytes": EMERGENCY_FREE}
        require(receipt["freeBytesBefore"] >= ESTIMATED_PHASE_ADDITIONAL + ADMISSION_MARGIN,
                "combined_slice_disk_budget_unavailable")
        heart_version = "pinkha-unified-managed-v1-" + source_packet.MANIFEST_SHA
        any_version = "v0.5.0-pinkha.unified.managed.1-" + source_packet.MANIFEST_SHA
        bindings = {
            "github.com/anyproto/anytype-heart/util/vcs.GitSummary": heart_version,
            "github.com/anyproto/anytype-heart/util/vcs.GitCommit": SOURCE_COMMIT,
            "github.com/anyproto/any/internal/version.Version": any_version,
            "github.com/anyproto/any/internal/version.Commit": SOURCE_COMMIT,
            "github.com/anyproto/any/internal/version.BuildDate": manifest["runtimeBuildDate"],
        }
        flags = " ".join("-X " + k + "=" + v for k, v in bindings.items())
        if args.resume_built_slice:
            prior_path = original_phase / "evidence/receipt.json"
            previous = json.loads(prior_path.read_bytes())
            require(previous.get("status") == "FAIL" and previous.get("slice") == args.slice
                    and previous.get("sourceUnchanged") is True
                    and previous.get("nativeSourceCommit") == SOURCE_COMMIT
                    and previous.get("sourceManifestSHA256") == source_packet.MANIFEST_SHA
                    and previous.get("suppliedControllerCommit") == "a1076ca71809806d6f7982ae4ac8cc35ca221416"
                    and previous.get("controllerSHA256") == "b429cf6a224bbd6a0d29e873e57a8f43b5542650eabd44e8cc7a77bf6c90d575"
                    and previous.get("failure", {}).get("message") == "go_static_archive_required",
                    "incompatible_prior_slice")
            bind = next(item for item in previous["commands"] if item["name"] == "combined-gomobile-bind")
            require(bind["exitCode"] == 0 and bind["status"] == "PASS_EXIT_0" and bind["stopReason"] is None
                    and bind["logSHA256"] == source_packet.digest(original_phase / "evidence/combined-gomobile-bind.log"),
                    "successful_original_bind_required")
            extras = extra_libraries(source)
            receipt["sourceBefore"] = source_packet.verify_source(source, manifest, extras)
            require(receipt["sourceBefore"] == previous["sourceAfterBind"] and
                    source_packet.digest(root / "native-dependencies.tar.gz") == DEPENDENCY_ARCHIVE_SHA,
                    "original_source_or_pinned_native_dependencies_changed")
            output = phase / "Lib.xcframework"
            original = original_phase / "Lib.xcframework"
            info = plistlib.loads((original / "Info.plist").read_bytes())
            libs = info["AvailableLibraries"]
            require(len(libs) == 1, "one_requested_slice_required")
            lib = libs[0]
            require(lib["LibraryIdentifier"] == ("ios-arm64-simulator" if args.slice == "simulator" else "ios-arm64")
                    and lib["LibraryPath"] == "Lib.framework", "unexpected_framework_path")
            require(source_packet.digest(original / lib["LibraryIdentifier"] / "Lib.framework/Lib")
                    == previous["rawGoArchiveSHA256"], "retained_raw_binary_changed")
            source_inventory = inventory(original)
            shutil.copytree(original, output)
            require(inventory(output) == source_inventory, "copied_framework_changed")
            for name in ("goVersion", "xcodeVersion", "checksumPolicy", "moduleGraph", "actualModuleGraphSHA256"):
                receipt[name] = previous[name]
            receipt["reusedOriginalBuildReceiptSHA256"] = source_packet.digest(prior_path)
            receipt["reusedOriginalBuildController"] = previous["suppliedControllerCommit"]
            finish(output, {**os.environ, "DEVELOPER_DIR": "/Applications/Xcode.app/Contents/Developer"},
                   bindings, heart_version, any_version)
            receipt["nativeLibraryBuildInvocations"] = 0
            return
        prepared = root / "managed-preparation.json"
        extras = extra_libraries(source) if prepared.exists() else {}
        receipt["sourceBefore"] = source_packet.verify_source(source, manifest, extras)
        receipt["goVersion"] = run([GO, "version"], "go-version", timeout=30).read_text().strip()
        require(receipt["goVersion"] == "go version go1.27.4 darwin/arm64", "exact_go_toolchain_required")
        receipt["xcodeVersion"] = run(["xcodebuild", "-version"], "xcode-version", timeout=30).read_text().strip()
        require(receipt["xcodeVersion"].startswith("Xcode 27."), "xcode_27_required")
        tools, workspace = root / "tools", root / "workspace"
        tool_files = ("materialize_source.py", "materialize_assets.py", "assets-profile.json", "module_graph.py", "source-manifest.json",
                      "qualified-mvs.json", "qualified-workspace.sum")
        if prepared.exists():
            prior = json.loads(prepared.read_bytes())
            require(prior["sourceManifestSHA256"] == source_packet.MANIFEST_SHA, "prepared_source_changed")
            for name in tool_files:
                require(source_packet.digest(tools / name) == source_packet.digest(controller / name),
                        "prepared_controller_file_changed:" + name)
            require(source_packet.digest(tools / "go") == source_packet.digest(controller / "runtime_go.py"),
                    "prepared_generated_launcher_changed")
            receipt["nativeDependencies"] = prior["nativeDependencies"]
        else:
            tools.mkdir(mode=0o700)
            workspace.mkdir(mode=0o700)
            for name in tool_files:
                shutil.copyfile(controller / name, tools / name)
            shutil.copyfile(controller / "runtime_go.py", tools / "go")
            (tools / "go").chmod(0o755)
            native_paths = [source / p for p in module_graph.NATIVE_PREFIXES.values()]
            (workspace / "go.work").write_text("go 1.27.4\n\nuse (\n" +
                "".join("\t" + str(p) + "\n" for p in native_paths) + ")\n")
            shutil.copyfile(controller / "qualified-workspace.sum", workspace / "go.work.sum")
        expected_work = "go 1.27.4\n\nuse (\n" + "".join(
            "\t" + str(source / p) + "\n" for p in module_graph.NATIVE_PREFIXES.values()) + ")\n"
        require((workspace / "go.work").read_text() == expected_work, "owned_workspace_changed")
        (phase / "tmp").mkdir(mode=0o700)
        env = {**os.environ, "GOROOT": str(GO.parent.parent), "GOTOOLCHAIN": "local",
               "CGO_ENABLED": "1", "GOWORK": str(workspace / "go.work"), "GOBIN": str(tools),
               "TMPDIR": str(phase / "tmp"), "GOTMPDIR": str(phase / "tmp"),
               "GOPATH": str(root / "go-state"), "GOCACHE": str(args.go_cache),
               "GOMODCACHE": str(args.module_cache), "GOFLAGS": "-mod=readonly -p=" + str(args.go_jobs),
               "GOMAXPROCS": str(args.go_jobs), "GOMEMLIMIT": "2GiB",
               "PINKHA_MANAGED_REAL_GO": str(GO), "PINKHA_MANAGED_SOURCE": str(source),
               "PINKHA_MANAGED_BUILD": str(root), "PINKHA_MANAGED_PHASE": str(phase),
               "DEVELOPER_DIR": "/Applications/Xcode.app/Contents/Developer",
               "PATH": str(tools) + ":" + str(GO.parent) + ":" + os.environ.get("PATH", "")}
        checksum_policy = run([GO, "env", "GOSUMDB", "GONOSUMDB", "GOPRIVATE"], "checksum-policy", source, env, 30).read_text().splitlines()
        require(checksum_policy and checksum_policy[0] not in ("", "off"), "go_checksum_verification_required")
        receipt["checksumPolicy"] = checksum_policy
        if not prepared.exists():
            dependency_controller = controller.parents[1] / "PinkhaDualEngineRuntime/native_dependencies.py"
            require(source_packet.digest(dependency_controller) == DEPENDENCY_CONTROLLER_SHA,
                    "native_dependency_controller_changed")
            require(source_packet.digest(args.native_dependencies) == DEPENDENCY_ARCHIVE_SHA,
                    "retained_native_dependency_archive_changed")
            shutil.copyfile(args.native_dependencies, root / "native-dependencies.tar.gz")
            spec = importlib.util.spec_from_file_location("managed_pinned_dependencies", dependency_controller)
            dependencies = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(dependencies)
            extras, receipt["nativeDependencies"] = dependencies.prepare(root, source, run, env)
        else:
            require(source_packet.digest(root / "native-dependencies.tar.gz") == DEPENDENCY_ARCHIVE_SHA,
                    "prepared_dependency_archive_changed")
        receipt["sourceWithDependencies"] = source_packet.verify_source(source, manifest, extra_libraries(source))
        graph_log = run([GO, "list", "-m", "-json", "all"], "module-graph", source, env, 300)
        receipt["moduleGraph"] = module_graph.qualify(tools / "qualified-mvs.json", graph_log.read_text(),
                                                     source, tools / "qualified-workspace.sum")
        receipt["actualModuleGraphSHA256"] = source_packet.digest(graph_log)
        if not prepared.exists():
            run([GO, "install", "golang.org/x/mobile/cmd/gomobile", "golang.org/x/mobile/cmd/gobind"],
                "install-bind-tools", source, env, 600)
            run([tools / "gomobile", "init"], "gomobile-init", source, env, 300)
            tool_pins = {name: source_packet.digest(tools / name) for name in ("gomobile", "gobind")}
            source_packet.write_json(prepared, {"sourceManifestSHA256": source_packet.MANIFEST_SHA,
                "nativeDependencies": receipt["nativeDependencies"], "bindingTools": tool_pins})
        else:
            for name, sha in prior["bindingTools"].items():
                require(source_packet.digest(tools / name) == sha, "binding_tool_changed:" + name)
        receipt["sourceBeforeBind"] = source_packet.verify_source(source, manifest, extra_libraries(source))
        output = phase / "Lib.xcframework"
        target = "iossimulator/arm64" if args.slice == "simulator" else "ios/arm64"
        run([tools / "gomobile", "bind", "-tags", " ".join(manifest["tags"]), "-ldflags", flags,
             "-target=" + target, "-iosversion=" + manifest["deploymentTarget"], "-o", output,
             *manifest["packages"]], "combined-gomobile-bind", source, env, 3600)
        receipt["sourceAfterBind"] = source_packet.verify_source(source, manifest, extra_libraries(source))
        finish(output, env, bindings, heart_version, any_version)
    except BaseException as error:
        receipt["failure"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        final_source_error = None
        try:
            final_extras = {name: {"sha256": sha, "bytes": (source / name).stat().st_size}
                            for name, sha in NATIVE_LIBRARIES.items() if (source / name).is_file()}
            receipt["sourceAfterAttempt"] = source_packet.verify_source(source, manifest, final_extras)
            receipt["sourceUnchanged"] = True
        except BaseException as error:
            receipt["sourceUnchanged"] = None
            receipt["status"] = "FAIL"
            receipt["sourceVerificationFailure"] = {"type": type(error).__name__, "message": str(error)}
            if "failure" not in receipt:
                receipt["failure"] = receipt["sourceVerificationFailure"]
                final_source_error = error
        receipt["freeBytesAfter"] = shutil.disk_usage(root).free
        source_packet.write_json(evidence / "receipt.json", receipt)
        print(json.dumps({key: receipt.get(key) for key in
            ("status", "sourceManifestSHA256", "slice", "archiveSHA256", "sourceUnchanged", "failure")}, sort_keys=True))
        if final_source_error is not None:
            raise final_source_error

if __name__ == "__main__":
    main()
