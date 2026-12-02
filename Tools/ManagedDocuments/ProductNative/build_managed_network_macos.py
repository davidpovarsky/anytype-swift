#!/usr/bin/env python3
"""Build the explicit managed-network source as an arm64 macOS headless slice.

The proven iOS controller is retained unchanged. This controller differs only
where the original gomobile macOS target, Darwin Tantivy input, conventional
versioned framework layout and deployment evidence require a platform boundary.
It does not produce an AppKit port of the original UIKit editor.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import shutil
import signal
import stat
import struct
import subprocess
import sys
import time
import zipfile

sys.dont_write_bytecode = True
import materialize_managed_network as source_packet
import module_graph
import build_pro02_apple as original_controller
import build_managed_network_apple as network_controller
from runtime_managed_network_macos_go import NATIVE_LIBRARIES

GO = original_controller.GO
SOURCE_COMMIT = "2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb"
STRUCTURAL_CONTROLLER_SHA256 = "51af92ec00921548f9bf2a2077c94040de0f116a1f90d9dea483ae7814294de3"
IOS_CONTROLLER_SHA256 = "1be0725cc2bb6506177892a40fb6be8d3d0800d0376009a3c39150e7439db7c8"
DARWIN_ORIGINAL_SHA256 = "506128732fae00d9b66ea11262b9e99bf5376a3ae4eaafae2a54770362d680fa"
DARWIN_RELEASE_SHA256 = "f0e4fa9bdca31da3b115db4fbe6689c5d6cab771be8f9468e5309c818b3f8add"
DARWIN_NATIVE_SHA256 = "30c4bc974615e03575c2d1f796ff594f2d0a0f7dd21e5b97ffbd836c99c31788"
MACOS_DEPLOYMENT = "14.0"
ADDITIONAL_BUDGET = 3 * 1024**3
EMERGENCY_FREE = 2 * 1024**3
require = source_packet.require

def extra_libraries(source):
    return {name: {"sha256": sha, "bytes": (source / name).stat().st_size}
            for name, sha in NATIVE_LIBRARIES.items() if (source / name).is_file()}

def raw_macho_versions(path):
    """Validate every original arm64 archive member as a macOS object."""
    data = path.read_bytes()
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
    require(data[:8] == b"!<arch>\n", "native_static_archive_required")
    offset, rows = 8, []
    while offset < len(data):
        header = data[offset:offset + 60]
        require(len(header) == 60 and header[58:60] == b"`\n", "invalid_ar_header")
        size = int(header[48:58].strip())
        name = header[:16].decode("ascii").strip()
        body = data[offset + 60:offset + 60 + size]
        require(len(body) == size, "truncated_ar_member")
        if name.startswith("#1/"):
            length = int(name[3:])
            require(length <= len(body), "truncated_ar_extended_name")
            name, body = body[:length].rstrip(b"\0").decode("utf-8"), body[length:]
        if name not in ("__.SYMDEF", "__.SYMDEF SORTED", "__.SYMDEF_64", "__.SYMDEF_64 SORTED", "/", "//"):
            require(body[:4] == b"\xcf\xfa\xed\xfe" and len(body) >= 32, "native_macho_member_required:" + name)
            _, cpu, _, _, ncmds, sizeofcmds, _, _ = struct.unpack_from("<8I", body)
            require(cpu == 0x0100000c, "unexpected_native_architecture")
            cursor, build = 32, []
            for _ in range(ncmds):
                command, length = struct.unpack_from("<2I", body, cursor)
                require(length >= 8 and cursor + length <= 32 + sizeofcmds <= len(body), "invalid_macho_commands")
                if command == 0x32:
                    platform_id, minimum, sdk, _ = struct.unpack_from("<4I", body, cursor + 8)
                    build.append((platform_id, minimum, sdk))
                cursor += length
            require(len(build) == 1 and build[0][0] == 1
                    and (11 << 16) <= build[0][1] <= (14 << 16), "macos_14_compatible_member_required:" + name)
            minimum = build[0][1]
            rows.append({"member": name, "platform": 1,
                         "minimum": ".".join(map(str, (minimum >> 16, minimum >> 8 & 255, minimum & 255))),
                         "sdkEncoded": build[0][2]})
        offset += 60 + size + size % 2
    require(offset == len(data) and rows, "empty_or_truncated_native_archive")
    return rows

def framework_inventory(output, framework):
    """Permit only the five original versioned framework aliases, in place."""
    prefix = str(framework.relative_to(output)) + "/"
    allowed = {prefix + name: target for name, target in {
        "Versions/Current": "A",
        "Resources": "Versions/Current/Resources",
        "Headers": "Versions/Current/Headers",
        "Modules": "Versions/Current/Modules",
        "Lib": "Versions/Current/Lib",
    }.items()}
    result, observed = {}, {}
    for path in sorted(output.rglob("*")):
        name = str(path.relative_to(output))
        if path.is_symlink():
            target = os.readlink(path)
            require(allowed.get(name) == target and not Path(target).is_absolute()
                    and path.resolve().is_relative_to(framework / "Versions/A"), "foreign_framework_alias:" + name)
            observed[name] = target
            result[name] = {"kind": "symlink", "target": target}
        elif path.is_file():
            require(stat.S_ISREG(path.stat().st_mode) and path.resolve().is_relative_to(output), "foreign_framework_file")
            result[name] = {"kind": "file", "bytes": path.stat().st_size, "sha256": source_packet.digest(path)}
        else:
            require(path.is_dir() and path.resolve().is_relative_to(output), "unsupported_framework_entry")
    require(observed == allowed, "original_five_framework_aliases_required")
    return result

def main(*, packet=source_packet, source_commit=SOURCE_COMMIT,
         profile_name="verified-unified-managed-network-v1",
         build_root_prefix="notebook-managed-network-v1-",
         heart_version_prefix="pinkha-unified-managed-network-v1-",
         any_version_prefix="v0.5.0-pinkha.unified.managed.network.1-",
         runtime_wrapper="runtime_managed_network_macos_go.py", extra_tool_files=(), entrypoint=None):
    # Explicit source identity only; original producer/default entry stays intact.
    source_packet, SOURCE_COMMIT = packet, source_commit
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--darwin-native-library", type=Path, required=True)
    parser.add_argument("--darwin-original-library", type=Path, required=True)
    parser.add_argument("--darwin-release-archive", type=Path, required=True)
    parser.add_argument("--controller-sha", required=True)
    parser.add_argument("--go-jobs", type=int, default=2)
    parser.add_argument("--go-cache", type=Path, default=Path("/Users/m1/caches/anytapy-go1.27.4-build"))
    parser.add_argument("--module-cache", type=Path, default=Path("/Users/m1/caches/anytapy-go-mod"))
    args = parser.parse_args()
    require(platform.system() == "Darwin" and platform.machine() == "arm64", "actual_apple_silicon_required")
    root, controller = args.root, Path(__file__).resolve().parent
    selected_entrypoint = Path(__file__ if entrypoint is None else entrypoint).resolve(strict=True)
    require(selected_entrypoint.parent == controller, "owned_source_entrypoint_required")
    require(source_packet.digest(controller / "build_managed_structural_macos.py") == STRUCTURAL_CONTROLLER_SHA256,
            "retained_structural_controller_changed")
    require(root.is_dir() and root.resolve() == root and root.parent == Path("/Users/m1/builds")
            and root.name.startswith(build_root_prefix), "fresh_owned_managed_build_root_required")
    require(source_packet.digest(controller / "build_pro02_apple.py") == IOS_CONTROLLER_SHA256,
            "retained_ios_controller_changed")
    require(re.fullmatch(r"[0-9a-f]{40}", args.controller_sha), "exact_controller_commit_required")
    require(1 <= args.go_jobs <= 2, "bounded_go_parallelism_required")
    for cache in (args.go_cache, args.module_cache):
        require(cache.is_absolute() and cache.resolve() == cache and cache.is_relative_to(Path("/Users/m1")),
                "owned_existing_cache_path_required")
    phase = root / "slices/macos"
    require(not phase.exists() and not (root / "tools").exists(), "fresh_macos_attempt_required")
    phase.mkdir(mode=0o700, parents=True)
    evidence = phase / "evidence"
    evidence.mkdir(mode=0o700)
    source = root / "source"
    manifest = source_packet.load_manifest()
    require(manifest["sourceAuthority"]["aggregateGitCommit"] == SOURCE_COMMIT, "native_snapshot_changed")
    receipt = {"status": "FAIL", "profile": profile_name, "slice": "macos-arm64",
               "sourceManifestSHA256": source_packet.MANIFEST_SHA, "nativeSourceCommit": SOURCE_COMMIT,
               "suppliedControllerCommit": args.controller_sha, "controllerSHA256": source_packet.digest(Path(__file__)),
               "entrypointSHA256": source_packet.digest(selected_entrypoint),
               "retainedIOSControllerSHA256": IOS_CONTROLLER_SHA256, "commands": [],
               "deploymentTarget": MACOS_DEPLOYMENT, "runtimeAcceptance": "NOT_RUN",
               "productAcceptance": "NOT_RUN", "nativeEditorMacOSSupport": "NOT_IMPLEMENTED_UIKIT_EDITOR",
               "sourceUnchanged": None}
    def run(argv, name, cwd=None, environment=None, timeout=300):
        command = [str(value) for value in argv]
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
                    try: process.wait(timeout=10)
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
    try:
        receipt["freeBytesBefore"] = shutil.disk_usage(root).free
        require(receipt["freeBytesBefore"] >= ADDITIONAL_BUDGET + EMERGENCY_FREE, "macos_slice_disk_budget_unavailable")
        receipt["sourceBefore"] = source_packet.verify_source(source, manifest)
        receipt["goVersion"] = run([GO, "version"], "go-version", timeout=30).read_text().strip()
        require(receipt["goVersion"] == "go version go1.27.4 darwin/arm64", "exact_go_toolchain_required")
        receipt["xcodeVersion"] = run(["xcodebuild", "-version"], "xcode-version", timeout=30).read_text().strip()
        require(receipt["xcodeVersion"].startswith("Xcode 27."), "xcode_27_required")
        for path, expected in ((args.darwin_native_library, DARWIN_NATIVE_SHA256),
                               (args.darwin_original_library, DARWIN_ORIGINAL_SHA256),
                               (args.darwin_release_archive, DARWIN_RELEASE_SHA256)):
            require(path.resolve() == path and path.is_file() and source_packet.digest(path) == expected,
                    "exact_retained_darwin_dependency_required:" + str(path))
        original_symbols = run(["xcrun", "nm", "--no-llvm-bc", "-g", "-j", args.darwin_original_library],
                               "original-darwin-symbols", timeout=180)
        native_symbols = run(["xcrun", "nm", "--no-llvm-bc", "-g", "-j", args.darwin_native_library],
                             "native-darwin-symbols", timeout=180)
        require(original_symbols.read_bytes() == native_symbols.read_bytes(), "darwin_dependency_symbols_changed")
        receipt["darwinDependency"] = {"releaseArchiveSHA256": DARWIN_RELEASE_SHA256,
            "originalLibrarySHA256": DARWIN_ORIGINAL_SHA256, "nativeLibrarySHA256": DARWIN_NATIVE_SHA256,
            "exactExportedSymbolSequencePreserved": True,
            "symbolsSHA256": source_packet.digest(native_symbols),
            "nativeMachOMembers": raw_macho_versions(args.darwin_native_library)}
        target = source / "heart/deps/libs/darwin-arm64/libtantivy_go.a"
        require(not target.exists(), "fresh_darwin_dependency_required")
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        shutil.copyfile(args.darwin_native_library, target)
        target.chmod(0o600)
        receipt["sourceWithDependencies"] = source_packet.verify_source(source, manifest, extra_libraries(source))
        tools, workspace = root / "tools", root / "workspace"
        tools.mkdir(mode=0o700); workspace.mkdir(mode=0o700)
        for name in ("materialize_source.py", "materialize_assets.py", "assets-profile.json", "module_graph.py",
                     "source-manifest.json", "qualified-mvs.json", "qualified-workspace.sum",
                     "materialize_pro02.py", "pro02-profile.json",
                     "materialize_source_binding.py", "source-binding-profile.json",
                      "materialize_managed_structural.py", "managed-structural-profile.json",
                      "materialize_managed_network.py", "managed-network-profile.json") + tuple(extra_tool_files):
            shutil.copyfile(controller / name, tools / name)
        shutil.copyfile(controller / runtime_wrapper, tools / "go")
        (tools / "go").chmod(0o755)
        native_paths = [source / name for name in module_graph.NATIVE_PREFIXES.values()]
        (workspace / "go.work").write_text("go 1.27.4\n\nuse (\n" +
            "".join("\t" + str(path) + "\n" for path in native_paths) + ")\n")
        shutil.copyfile(controller / "qualified-workspace.sum", workspace / "go.work.sum")
        (phase / "tmp").mkdir(mode=0o700)
        env = {**os.environ, "GOROOT": str(GO.parent.parent), "GOTOOLCHAIN": "local",
               "CGO_ENABLED": "1", "GOWORK": str(workspace / "go.work"), "GOBIN": str(tools),
               "TMPDIR": str(phase / "tmp"), "GOTMPDIR": str(phase / "tmp"),
               "GOPATH": str(root / "go-state"), "GOCACHE": str(args.go_cache), "GOMODCACHE": str(args.module_cache),
               "GOFLAGS": "-mod=readonly -p=" + str(args.go_jobs), "GOMAXPROCS": str(args.go_jobs), "GOMEMLIMIT": "2GiB",
               "PINKHA_MANAGED_REAL_GO": str(GO), "PINKHA_MANAGED_SOURCE": str(source),
               "PINKHA_MANAGED_BUILD": str(root), "PINKHA_MANAGED_PHASE": str(phase),
               "MACOSX_DEPLOYMENT_TARGET": MACOS_DEPLOYMENT,
               "DEVELOPER_DIR": "/Applications/Xcode.app/Contents/Developer",
               "PATH": str(tools) + ":" + str(GO.parent) + ":" + os.environ.get("PATH", "")}
        checksum = run([GO, "env", "GOSUMDB", "GONOSUMDB", "GOPRIVATE"], "checksum-policy", source, env, 30).read_text().splitlines()
        require(checksum and checksum[0] not in ("", "off"), "go_checksum_verification_required")
        receipt["checksumPolicy"] = checksum
        graph = run([GO, "list", "-m", "-json", "all"], "module-graph", source, env, 300)
        receipt["moduleGraph"] = module_graph.qualify(tools / "qualified-mvs.json", graph.read_text(),
                                                     source, tools / "qualified-workspace.sum")
        run([GO, "install", "golang.org/x/mobile/cmd/gomobile", "golang.org/x/mobile/cmd/gobind"],
            "install-bind-tools", source, env, 600)
        run([tools / "gomobile", "init"], "gomobile-init", source, env, 300)
        heart_version = heart_version_prefix + source_packet.MANIFEST_SHA
        any_version = any_version_prefix + source_packet.MANIFEST_SHA
        bindings = {"github.com/anyproto/anytype-heart/util/vcs.GitSummary": heart_version,
                    "github.com/anyproto/anytype-heart/util/vcs.GitCommit": SOURCE_COMMIT,
                    "github.com/anyproto/any/internal/version.Version": any_version,
                    "github.com/anyproto/any/internal/version.Commit": SOURCE_COMMIT,
                    "github.com/anyproto/any/internal/version.BuildDate": manifest["runtimeBuildDate"]}
        flags = " ".join("-X " + key + "=" + value for key, value in bindings.items())
        receipt["sourceBeforeBind"] = source_packet.verify_source(source, manifest, extra_libraries(source))
        output = phase / "Lib.xcframework"
        run([tools / "gomobile", "bind", "-tags", " ".join(manifest["tags"]), "-ldflags", flags,
             "-target=macos/arm64", "-o", output, *manifest["packages"]],
            "combined-gomobile-bind", source, env, 3600)
        receipt["sourceAfterBind"] = source_packet.verify_source(source, manifest, extra_libraries(source))
        libraries = plistlib.loads((output / "Info.plist").read_bytes())["AvailableLibraries"]
        require(len(libraries) == 1 and libraries[0]["SupportedPlatform"] == "macos"
                and libraries[0]["SupportedArchitectures"] == ["arm64"]
                and "SupportedPlatformVariant" not in libraries[0], "actual_single_macos_slice_required")
        library = libraries[0]
        framework = output / library["LibraryIdentifier"] / library["LibraryPath"]
        require(framework.resolve() == framework and framework.is_relative_to(output), "owned_versioned_framework_required")
        binary = framework / "Versions/A/Lib"
        receipt["rawGoArchiveSHA256"] = source_packet.digest(binary)
        receipt["rawGoMachOMembers"] = raw_macho_versions(binary)
        packed = phase / "Lib-with-tantivy.a"
        run(["xcrun", "libtool", "-static", "-o", packed, binary, target], "tantivy-repack", environment=env, timeout=180)
        shutil.copyfile(packed, binary)
        receipt["packedMachOMemberCount"] = len(raw_macho_versions(binary))
        symbols = run(["xcrun", "nm", "--no-llvm-bc", "-gU", binary], "combined-symbols", environment=env, timeout=180).read_text()
        for required in ("ServicePinkhaCaptureLoadedAccountSource", "ServicePinkhaCancelLoadedAccountSourceCapture",
                         "ServicePinkhaValidateLoadedAccountSourceCapture", "ServicePinkhaReleaseLoadedAccountSourceCapture",
                         "ServicePinkhaTorahAuthorizedOperationRead", "ServicePinkhaSemanticAnchorCapture",
                         "MobileStartBoundWithResult", "MobileStartBoundWithManagedReadPolicy", "MobileStopNow", "MobileVersion"):
            require("_" + required in symbols, "combined_export_missing:" + required)
        for required in ("_crosscall2", "__cgo_wait_runtime_init_done"):
            require(sum(bool(line.split()) and line.split()[-1] == required for line in symbols.splitlines()) == 1,
                    "duplicate_or_missing_go_runtime:" + required)
        probe = phase / "generated-entry.swift"
        network_controller.swift_probe(probe)
        sdk = run(["xcrun", "--sdk", "macosx", "--show-sdk-path"], "sdk-path", timeout=30).read_text().strip()
        run(["xcrun", "swiftc", "-typecheck", "-target", "arm64-apple-macosx" + MACOS_DEPLOYMENT, "-sdk", sdk,
             "-F", output / library["LibraryIdentifier"], "-module-cache-path", phase / "swift-module-cache", probe],
            "generated-swift-entry-typecheck", environment=env, timeout=180)
        files = framework_inventory(output, framework)
        source_packet.write_json(phase / "framework-files.json", files)
        archive = phase / "Lib.xcframework.zip"
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=5) as zipped:
            for name, info in files.items():
                entry = "Lib.xcframework/" + name
                if info["kind"] == "symlink":
                    item = zipfile.ZipInfo(entry)
                    item.create_system = 3
                    item.external_attr = (stat.S_IFLNK | 0o777) << 16
                    zipped.writestr(item, info["target"])
                else:
                    zipped.write(output / name, entry)
        receipt.update(status="EXACT_SOURCE_SINGLE_GO_RUNTIME_MACOS_SLICE_BUILT_NOT_APP_ACCEPTED",
            heartVersion=heart_version, anyVersion=any_version,
            anyRuntimeVersion="any " + any_version + " (commit " + SOURCE_COMMIT +
                ", built " + manifest["runtimeBuildDate"] + ")",
            independentGoRuntimeCount=1, nativeLibraryBuildInvocations=1, linkerBindings=bindings,
            binarySHA256=source_packet.digest(binary), binaryBytes=binary.stat().st_size,
            frameworkInventorySHA256=source_packet.digest(phase / "framework-files.json"),
            archiveSHA256=source_packet.digest(archive), archiveBytes=archive.stat().st_size)
    except BaseException as error:
        receipt["failure"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        final_error = None
        try:
            receipt["sourceAfterAttempt"] = source_packet.verify_source(source, manifest, extra_libraries(source))
            receipt["sourceUnchanged"] = True
        except BaseException as error:
            receipt["sourceUnchanged"] = None; receipt["status"] = "FAIL"
            receipt["sourceVerificationFailure"] = {"type": type(error).__name__, "message": str(error)}
            if "failure" not in receipt:
                receipt["failure"] = receipt["sourceVerificationFailure"]; final_error = error
        receipt["freeBytesAfter"] = shutil.disk_usage(root).free
        source_packet.write_json(evidence / "receipt.json", receipt)
        print(json.dumps({key: receipt.get(key) for key in
            ("status", "sourceManifestSHA256", "slice", "archiveSHA256", "sourceUnchanged", "failure")}, sort_keys=True))
        if final_error is not None: raise final_error

if __name__ == "__main__":
    main()
