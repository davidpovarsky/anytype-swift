"""Assemble two separately bound actual e305 slices; no native rebuild or App acceptance."""
from pathlib import Path
import hashlib
import json
import importlib.util
import os
import plistlib
import shutil
import signal
import subprocess
import time
import zipfile
import sys
import stat

MANIFEST = "e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07"
BASE = Path("/Users/m1/development/anytype-d-active-20261125")
INPUT = BASE / "native64-apple-20261128"
CONTROL = Path("/Users/m1/builds/pinkha-native-e305-two-slice-controls-20261129-1")
OUTPUT = Path("/Users/m1/builds/pinkha-native-e305-two-slice-assembly-20261129-1")
SOURCE_MANIFEST = CONTROL / "source-permission-manifest.json"
IDENTITY_HELPER_SHA = "780bf72cf3c3671351261e25f8f7325f1853aea60e4d1e714e86bf925579aa48"
HTTP_QUALIFICATION_SHA = "d50faf7ce50c6c418b8cc55dd7e46d86aa1a9d5783819b0b943e74c3ddb09da0"
HISTORICAL_8AC_DEVICE_REFUSAL = "c33de905244e6f77d94f9491d4930e8aa4b1445547b5c8b9c73ebb812e61f9dc"
LIFECYCLE_SHA = "73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a"
FLOOR = 2 * 1024**3
CONCURRENT = 512 * 1024**2
BINDING = None
PHASES = {}
EVIDENCE = {}
CONTROLLERS = {}
sys.dont_write_bytecode = True

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for data in iter(lambda: stream.read(1024**2), b""):
            h.update(data)
    return h.hexdigest()

def write(path, value):
    with path.open("x") as stream:
        os.chmod(path, 0o600)
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())

def inventory(root):
    out = {}
    for path in sorted(root.rglob("*")):
        require(not path.is_symlink(), "unexpected_framework_symlink")
        if path.is_file():
            out[str(path.relative_to(root))] = {"bytes": path.stat().st_size, "sha256": digest(path)}
    return out

def verify_original_source(root, manifest):
    for relative, expected in manifest["files"].items():
        path = root / relative
        require(path.is_file() and not path.is_symlink() and path.resolve() == path
                and path.stat().st_size == expected["bytes"] and digest(path) == expected["sha256"],
                "original_native_source_changed:" + relative)

def metadata(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and not path.is_symlink(), "physical_regular_original_required")
    return {"device": info.st_dev, "inode": info.st_ino, "uid": info.st_uid, "gid": info.st_gid,
            "mode": stat.S_IMODE(info.st_mode), "bytes": info.st_size, "mtimeNS": info.st_mtime_ns,
            "ctimeNS": info.st_ctime_ns, "nlink": info.st_nlink}

def read_bound(row, body=False):
    require(isinstance(row, dict) and set(row) == {"path", "bytes", "sha256"}, "exact_bound_file_reference_required")
    path = Path(row["path"])
    require(path.is_absolute() and path.resolve() == path, "physical_bound_original_path_required")
    before = metadata(path)
    require(before["bytes"] == row["bytes"], "bound_original_length_changed")
    require(not body or row["bytes"] <= 16 * 1024**2, "bounded_control_body_required")
    h = hashlib.sha256()
    chunks = []
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(descriptor, "rb") as stream:
        for block in iter(lambda: stream.read(1024**2), b""):
            h.update(block)
            if body:
                chunks.append(block)
    require(metadata(path) == before and h.hexdigest() == row["sha256"], "bound_original_identity_or_hash_changed")
    return b"".join(chunks) if body else before

def admit():
    require(len(sys.argv) == 3, "bound_plan_path_and_SHA_required")
    plan_path = Path(sys.argv[1])
    require(plan_path == CONTROL / "run-plan.json", "exact_assembly_plan_path_required")
    raw = read_bound({"path": str(plan_path), "bytes": plan_path.stat().st_size, "sha256": sys.argv[2]}, body=True)
    bound = json.loads(raw)
    require(bound["schema"] == "pinkha.e305.two-slice-assembly-plan/1" and bound["ready"] is True, "inactive_assembly_plan")
    require(bound["controllerSHA256"] == digest(Path(__file__)) and bound["outputRoot"] == str(OUTPUT)
            and bound["controlRoot"] == str(CONTROL), "exact_assembly_controller_and_roots_required")
    require(bound["manifestSHA256"] == MANIFEST and bound["sourceFiles"] == 4930
            and bound["helperSHA256"] == IDENTITY_HELPER_SHA, "exact_current_native_source_identity_required")
    require(bound["nativeBuildsNow"] == 0 and bound["applicationBuildsNow"] == 0 and bound["testsNow"] == 0,
            "assembly_only_scope_required")
    require(set(bound["slices"]) == {"simulator", "device"}
            and all(isinstance(bound["slices"][kind], dict) for kind in ("simulator", "device")),
            "both_actual_current_slices_required")
    require(bound["resource"]["liveFloorBytes"] == FLOOR and bound["resource"]["concurrentReserveBytes"] == CONCURRENT
            and type(bound["resource"]["inputFrameworkBytes"]) is int and bound["resource"]["inputFrameworkBytes"] > 0
            and bound["resource"]["incrementBytes"] == 2 * bound["resource"]["inputFrameworkBytes"] + 256 * 1024**2,
            "actual_two_frameworks_plus_archive_resource_contract_required")
    window = json.loads(read_bound(bound["rootWindow"], body=True))
    require(window["status"] == "ROOT_AUTHORIZED_E305_TWO_SLICE_ASSEMBLY_ONLY"
            and window["actualResourceGrant"] is True and window["outputRoot"] == str(OUTPUT)
            and window["controllerSHA256"] == bound["controllerSHA256"], "exact_root_assembly_window_required")
    now = time.time()
    require(window["issuedAt"] <= now <= window["expiresAt"]
            and 0 < window["expiresAt"] - window["issuedAt"] <= 3600, "bounded_current_assembly_window_required")
    require(sys.platform == "darwin" and os.geteuid() == 501 and os.uname().machine == "arm64", "original_owner_Apple_host_required")
    require(CONTROL.is_dir() and CONTROL.resolve() == CONTROL and CONTROL.stat().st_uid == 501, "physical_owned_controls_required")
    require(shutil.disk_usage(OUTPUT.parent).free >= FLOOR + CONCURRENT + bound["resource"]["incrementBytes"],
            "current_assembly_increment_reserve_and_floor_unavailable")
    for phase, item in bound["slices"].items():
        root = INPUT / ("pinkha-dual-native-v1-e30582913f15-" + phase)
        require(item["root"] == str(root) and root.resolve() == root and root.is_dir(), "exact_current_phase_root_required")
        relative = Path(item["evidenceRelativePath"])
        require(not relative.is_absolute() and relative.parts and ".." not in relative.parts, "exact_relative_evidence_path_required")
        require(item["receipt"]["path"] == str(root / relative / "receipt.json")
                and item["command"]["path"] == str(root / relative / "combined-gomobile-bind.command.json")
                and item["log"]["path"] == str(root / relative / "combined-gomobile-bind.log")
                and item["frameworkInventory"]["path"] == str(root / "framework-files.json")
                and item["archive"]["path"] == str(root / "Lib.xcframework.zip"), "bound_original_phase_paths_required")
        identifier = "ios-arm64-simulator" if phase == "simulator" else "ios-arm64"
        require(item["library"]["path"] == str(root / "Lib.xcframework" / identifier / "Lib.framework/Lib"), "exact_platform_binary_path_required")
    return bound

def verify_collection(phase):
    item = BINDING["slices"][phase]
    bound = item["collection"]
    raw = read_bound(bound["index"], body=True)
    collection = json.loads(raw)
    require(collection["schema"] == bound["schema"] and collection["status"] == "PASS_ORIGINAL_COLLECTION"
            and collection["childrenStarted"] == 0 and collection["sourceAndProductsModified"] is False
            and collection["fileCount"] == bound["fileCount"] == len(collection["sourceFiles"])
            and collection["wholeOriginalBytes"] == bound["wholeOriginalBytes"],
            "complete_actual_original_collection_required")
    require({key: collection["sourceReceipt"][key] for key in ("path", "bytes", "sha256")} == item["receipt"],
            "original_collection_receipt_identity_differs")
    require(collection["archive"] == bound["archive"], "complete_original_archive_reference_differs")
    root = Path(item["root"])
    actual = {}
    for row in collection["sourceFiles"]:
        path = Path(row["path"])
        require(path.is_relative_to(root) or str(path) in bound["externalOriginalPaths"], "unbound_original_collection_path")
        require(str(path) not in actual, "duplicate_original_collection_member")
        fixed = {key: row[key] for key in ("path", "bytes", "sha256")}
        observed = read_bound(fixed)
        require(observed == {key: row[key] for key in observed}, "original_collection_member_metadata_changed")
        actual[str(path)] = dict(fixed, metadata=observed)
    require(sum(row["bytes"] for row in actual.values()) == bound["wholeOriginalBytes"], "complete_original_collection_size_differs")
    product_refs = {row["path"]: row for row in collection["productsRehashed"]}
    require(set(product_refs) == {item["library"]["path"], item["archive"]["path"]}, "exact_original_binary_and_archive_required")
    for fixed in (item["library"], item["archive"]):
        row = product_refs[fixed["path"]]
        require({key: row[key] for key in ("path", "bytes", "sha256")} == fixed, "original_product_reference_differs")
        observed = read_bound(fixed)
        require(observed == {key: row[key] for key in observed}, "original_product_metadata_changed")
    read_bound(bound["archive"])
    return {"indexSHA256": bound["index"]["sha256"], "archiveSHA256": bound["archive"]["sha256"],
            "members": len(actual), "wholeOriginalBytes": bound["wholeOriginalBytes"], "actualOriginals": actual,
            "originalProducts": product_refs}

def resource_check(start_free):
    current = shutil.disk_usage(OUTPUT.parent).free
    require(current >= FLOOR, "assembly_live_2GiB_floor")
    require(start_free - current <= BINDING["resource"]["incrementBytes"] + CONCURRENT, "assembly_shared_increment_exceeded")
    return current

def main():
    global BINDING, PHASES, EVIDENCE, CONTROLLERS
    BINDING = admit()
    PHASES = {phase: ("ios-arm64-simulator" if phase == "simulator" else "ios-arm64",
                     item["receipt"]["sha256"], item["library"]["sha256"]) for phase, item in BINDING["slices"].items()}
    EVIDENCE = {phase: item["evidenceRelativePath"] for phase, item in BINDING["slices"].items()}
    CONTROLLERS = {phase: (item["controllerCommit"], item["controllerSHA256"]) for phase, item in BINDING["slices"].items()}
    require(BASE.resolve() == BASE and INPUT.resolve() == INPUT and not os.path.lexists(OUTPUT), "fresh_owned_output_required")
    manifest_bytes = SOURCE_MANIFEST.read_bytes()
    require(hashlib.sha256(manifest_bytes).hexdigest() == MANIFEST, "original_native_source_manifest_changed")
    manifest = json.loads(manifest_bytes)
    require(len(manifest["files"]) == 4930, "complete_original_native_source_required")
    helper = CONTROL / "runtime_identity.py"
    require(digest(helper) == IDENTITY_HELPER_SHA, "original_runtime_identity_helper_changed")
    specification = importlib.util.spec_from_file_location("qualified_e305_runtime_identity", helper)
    runtime = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(runtime)
    identity = runtime.identity(manifest_bytes, "2026-11-28")
    retained = {phase: verify_collection(phase) for phase in ("simulator", "device")}
    full_input_bytes = 0
    for phase in ("simulator", "device"):
        item = BINDING["slices"][phase]
        rows = json.loads(read_bound(item["frameworkInventory"], body=True))
        full_input_bytes += sum(row["bytes"] for row in rows.values())
    require(full_input_bytes == BINDING["resource"]["inputFrameworkBytes"], "actual_complete_framework_resource_basis_differs")
    start_free = shutil.disk_usage(OUTPUT.parent).free
    require(start_free >= FLOOR + CONCURRENT + BINDING["resource"]["incrementBytes"], "fresh_assembly_resource_admission_failed")
    OUTPUT.mkdir(mode=0o700)
    result = {"status": "FAIL", "sourceManifestSHA256": MANIFEST, "started": time.time(),
              "controllerSHA256": digest(Path(__file__)), "originalRetention": retained,
              "applicationBuilds": 0, "nativeLibraryBuildsNow": 0, "testsExecutedNow": 0,
              "physicalDeviceAcceptance": False, "inputs": {}}
    owner = None
    try:
        helper_path = CONTROL / "lifecycle.py"
        require(digest(helper_path) == LIFECYCLE_SHA, "original_owned_lifecycle_helper_changed")
        owner_spec = importlib.util.spec_from_file_location("current_assembly_original_owned_lifecycle", helper_path)
        owner_module = importlib.util.module_from_spec(owner_spec)
        owner_spec.loader.exec_module(owner_module)
        owner = owner_module.Commands(OUTPUT / "owned-assembly", BASE)
        result["rootWindow"] = BINDING["rootWindow"]
        result["resourceAdmission"] = dict(BINDING["resource"], freeBytes=start_free)
        frameworks = []
        for phase, (identifier, receipt_sha, library_sha) in PHASES.items():
            root = INPUT / ("pinkha-dual-native-v1-e30582913f15-" + phase)
            path = root / EVIDENCE[phase] / "receipt.json"
            require(digest(path) == receipt_sha, "original_slice_receipt_changed")
            proof = json.loads(path.read_text())
            require(proof["status"] == "SOURCE_VERIFIED_SINGLE_GO_RUNTIME_APPLE_SLICE_BUILT_NOT_ACCEPTED"
                    and proof["sourceManifestSHA256"] == MANIFEST and proof["sourceUnchanged"] is True
                    and proof["sourceFilesVerified"] == 4930 and proof["independentGoRuntimeCount"] == 1
                    and proof["allKnownGroupsClosed"] is True and proof["firstFailure"] is None
                    and proof["nativeLibraryBuildInvocations"] == 1 and proof["slicePhase"] == phase
                    and (proof["controllerCommit"], proof["controllerSHA256"]) == CONTROLLERS[phase]
                    and not proof.get("failure") and all(x["exitCode"] == 0 for x in proof["commands"]),
                    "actual_slice_not_qualified")
            command_path = root / EVIDENCE[phase] / "combined-gomobile-bind.command.json"
            command_bytes = command_path.read_bytes()
            bind_rows = [row for row in proof["commands"] if row["name"] == "combined-gomobile-bind"]
            require(len(bind_rows) == 1 and json.loads(command_bytes) == bind_rows[0],
                    "actual_bind_command_must_equal_original_receipt_row")
            runtime_proof = runtime.qualify_slice(
                path.read_bytes(), command_bytes,
                (root / EVIDENCE[phase] / "combined-gomobile-bind.log").read_bytes(),
                manifest_bytes, identity, phase)
            require(proof["runtimeIdentity"] == identity
                    and proof["fullAnyRuntimeVersion"] == identity["anyRuntimeVersion"]
                    and proof["runtimeIdentityHelperSHA256"] == IDENTITY_HELPER_SHA
                    and proof["nativeHTTPQualificationSHA256"] == "b8694dbd2ac3facce43771bdb7f206461d1b95924a5ccb1248114185a394ce1d"
                    and proof["nativeHTTPQualification"]["sourceQualificationSHA256"] == HTTP_QUALIFICATION_SHA,
                    "full_actual_native_identity_and_real_HTTP_qualification_required")
            for original in BINDING["slices"][phase]["priorFailureOriginals"]:
                value = json.loads(read_bound(original, body=True))
                require(value.get("status") != "SOURCE_VERIFIED_SINGLE_GO_RUNTIME_APPLE_SLICE_BUILT_NOT_ACCEPTED",
                        "prior_failed_native_original_must_remain_literal")
            verify_original_source(root / "source", manifest)
            for command in proof["commands"]:
                require(digest(root / EVIDENCE[phase] / (command["name"] + ".log")) == command["logSHA256"],
                        "original_slice_command_log_changed")
            require(digest(root / "framework-files.json") == proof["frameworkInventorySHA256"],
                    "original_framework_inventory_changed")
            expected = json.loads((root / "framework-files.json").read_text())
            require(inventory(root / "Lib.xcframework") == expected, "actual_framework_bytes_changed")
            framework = root / "Lib.xcframework" / identifier / "Lib.framework"
            require(digest(framework / "Lib") == library_sha, "exact_native_binary_required")
            require(proof["heartRuntimeVersion"] == "pinkha-dual-runtime-v1-" + MANIFEST
                    and proof["anyRuntimeVersion"] == "v0.5.0-pinkha.dual.1-" + MANIFEST,
                    "coherent_runtime_versions_required")
            result["inputs"][phase] = {"root": str(root), "originalReceiptSHA256": receipt_sha,
                "binarySHA256": library_sha, "binaryBytes": (framework / "Lib").stat().st_size,
                "frameworkFiles": inventory(framework), "runtimeIdentityQualification": runtime_proof}
            frameworks.append(framework)
        argv = ["/usr/bin/xcodebuild", "-create-xcframework"]
        for framework in frameworks:
            argv.extend(["-framework", str(framework)])
        argv.extend(["-output", str(OUTPUT / "Lib.xcframework")])
        resource_check(start_free)
        original_log, command = owner.run(argv, "create-xcframework", timeout=180)
        with (OUTPUT / "create-xcframework.log").open("xb") as stream:
            stream.write(original_log.read_bytes())
        write(OUTPUT / "create-xcframework.result.json", command)
        require(command["exitCode"] == 0 and command["ownedGroupObservationStatus"] == "ABSENT_ESRCH", "actual_assembly_tool_failed")
        resource_check(start_free)
        info = plistlib.loads((OUTPUT / "Lib.xcframework/Info.plist").read_bytes())
        rows = {x["LibraryIdentifier"]: x for x in info["AvailableLibraries"]}
        require(set(rows) == {x[0] for x in PHASES.values()}, "exact_two_platform_slices_required")
        for phase, (identifier, _, _) in PHASES.items():
            row = rows[identifier]
            require(row["LibraryPath"] == "Lib.framework" and row["SupportedArchitectures"] == ["arm64"]
                    and row["SupportedPlatform"] == "ios"
                    and row.get("SupportedPlatformVariant", "device") == phase, "output_platform_changed")
            require(inventory(OUTPUT / "Lib.xcframework" / identifier / "Lib.framework") == result["inputs"][phase]["frameworkFiles"],
                    "assembled_framework_changed")
        files = inventory(OUTPUT / "Lib.xcframework")
        write(OUTPUT / "framework-files.json", files)
        archive = OUTPUT / "Lib.xcframework.zip"
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=5) as zipped:
            for relative in files:
                path = OUTPUT / "Lib.xcframework" / relative
                zipped.write(path, str(path.relative_to(OUTPUT)))
        for phase, (identifier, receipt_sha, _) in PHASES.items():
            verify_original_source(INPUT / ("pinkha-dual-native-v1-e30582913f15-" + phase) / "source", manifest)
            require(digest(INPUT / ("pinkha-dual-native-v1-e30582913f15-" + phase) / EVIDENCE[phase] / "receipt.json") == receipt_sha
                    and inventory(INPUT / ("pinkha-dual-native-v1-e30582913f15-" + phase) / "Lib.xcframework" / identifier / "Lib.framework")
                        == result["inputs"][phase]["frameworkFiles"], "original_input_changed_after_assembly")
        retained_after = {phase: verify_collection(phase) for phase in ("simulator", "device")}
        require(retained_after == retained, "complete_original_collection_changed_after_assembly")
        for phase in ("simulator", "device"):
            for original in BINDING["slices"][phase]["priorFailureOriginals"]:
                read_bound(original)
        result["originalRetentionAfter"] = retained_after
        result["resourceFreeAfter"] = resource_check(start_free)
        result.update(status="PASS_ASSEMBLED_TWO_QUALIFIED_SLICES_NOT_APP_ACCEPTANCE",
                      inputFrameworksUnchangedAfter=True,
                      archiveSHA256=digest(archive), archiveBytes=archive.stat().st_size,
                      frameworkInventorySHA256=digest(OUTPUT / "framework-files.json"),
                      heartRuntimeVersion="pinkha-dual-runtime-v1-" + MANIFEST,
                      anyRuntimeVersion="v0.5.0-pinkha.dual.1-" + MANIFEST,
                      fullAnyRuntimeVersion=identity["anyRuntimeVersion"], runtimeIdentity=identity)
    except BaseException as error:
        result["failure"] = {"type": type(error).__name__, "reason": str(error)}
        raise
    finally:
        result["finished"] = time.time()
        result["boundPlanSHA256"] = sys.argv[2]
        result["allKnownGroupsClosed"] = owner is not None and set(owner.groups) <= owner.absent_groups
        result["ownedGroups"] = list(owner.groups) if owner is not None else []
        result["latchedAbsentGroups"] = sorted(owner.absent_groups) if owner is not None else []
        result["freeBytesAfter"] = shutil.disk_usage("/System/Volumes/Data").free
        write(OUTPUT / "receipt.json", result)
        print(json.dumps({k: result.get(k) for k in ("status", "archiveSHA256", "archiveBytes", "failure")}))

if __name__ == "__main__":
    main()
