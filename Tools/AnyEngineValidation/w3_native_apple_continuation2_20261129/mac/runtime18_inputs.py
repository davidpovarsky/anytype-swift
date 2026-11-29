#!/usr/bin/env python3
"""Exact native64 production materialization; original Runtime18/C13 evidence stays historical. No child execution."""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import stat
import tarfile
import time
import runtime18_physical_inputs as physical
import native_resource_budget

MANIFEST_SHA = "e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07"
OVERLAY_SHA = "38028c6869f6654989dd0033d7311241b29571928efcccca9f6231a64c5d6bf1"
BASE_MANIFEST_SHA = "8ac407e75a4bfb42c359a2f72b3822c44990caedf2351d00d78315de5c96a04b"
BASE_ARCHIVE_SHA = "c70592e4ae160cbb5cb8eda3cb1caed08f727476a5c9fac7c207593cd9315830"
DEPENDENCY_ARCHIVE_SHA = "a20d84bcffa31bab35909ad0555142ec5b1f54f07c1482fb023675ad81309159"
PARENT = Path("/Users/m1/development/anytype-d-active-20261125/native64-apple-20261128")
OLD = physical.RETAINED_ROOT
FLOOR = 2 * 1024**3
HERE = Path(__file__).resolve().parent
CONTROL_PINS = {'owned73bb.py': '73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a', 'runtime_identity.py': '780bf72cf3c3671351261e25f8f7325f1853aea60e4d1e714e86bf925579aa48', 'native_dependencies.py': '0c817669ad5c5868d3ad81ce9e8e19d5b308591a1763781b6ed3960cefb1811d', 'native_gateway.py': 'c7d990cce6fce6d279006be9cda6230975c45009da42e940c3984e10887baff0', 'native_http_qualification.py': 'a986b28899cacdd8b2868b1bf2e1cc80ef1b92ce15940acb6389f4723a279751', 'runtime_go.py': '80342e9a2465d8b4b31dc233079a6e2b82dc193f8e39f546eeafb309d199bd4f', 'module-metadata-hydration.json': '2860bd4ec7d8326a901569345969f3702a6528d65b057b98383de7525b0b091e'}
EVIDENCE_PINS = {'c13-completion.json': 'a2af96b5caafba77bdfa6aee7f39b3584651f6f17106092d0421a9735426e87d', 'c13-original-fail.json': '2a453fd5aa39caddbbded6056be7b94eab5978fc3d12391b5caca4a73d38443b', 'runtime-compiled-source-inputs.json': '3552d6f65350c1eba2e9763c7f9a9daa64ada0335f64020ad585fff4a0e286e4', 'runtime-source-manifest.json': '12277084b55ab7ff17f865711e15cb3580fca253eb51ec114c0fb707f24a56b9', 'runtime18.json': 'f832753c0d365e984ed7f53ad6f4e3b20b125562b1871e0d7c5d5c54794fdfe2'}

CONTROL_PINS.update({'runtime18_physical_inputs.py': '8016fddd33a1bfc939fed3337ae513b315c53af011ddb9df984f523f7907c1f5', 'retained-physical-inputs.json': '249bb458e89fdf0bdd7da9644f4f3dad73e69a2f19666de3dd7c4525adb130ba', 'historical11619/device/framework-files.json': 'f099bea7d08d996ff9ae7392c00fe639027f87d8d4666b58d732a646ed500b40', 'historical11619/device/receipt.json': 'f71d7d1108e427d79790c4e3bb99cd7667b7d62397cabe1ac53e0a7fd48c9f33', 'historical11619/index.json': 'e125573985585c49a4f648518f4a05d7eb72b1b71d9318040dddcba735d18ef7', 'historical11619/original-assembly.json': 'a27b5f2f955d85b31157d7aedf7733e7d32e0acdac59920c0bd142ed304484bd', 'historical11619/simulator/framework-files.json': '7b6a247429e71c2522dfb6f8565997df804b38ebff19976ea130a2092307a294', 'historical11619/simulator/receipt.json': 'aa9320f43659d56fe7f366ad6a77943a296f0fe55e545ff2e6516dafbde91e49'})

CONTROL_PINS.update({'native64-source/qualification-overlay.json': '6ad8cada64bd43860a78af234fd4bd2c53180293f3c45d9bfe6beff849562d61', 'native64-source/qualification-manifest.json': '48e16843bf6318afdfa1ae44b2a4ae86858c3e33596e8ae056e9ec6d54476f4c', 'native64-source/native-production-source.json': 'bd57710a631eaa201572b408f2e378f4c3136a104c7906b2a33ad008a3d06805', 'native64-source/native-qualification-source.json': '9170a3c1e61d68241aa72019c327751703323d2003da90c1f47e1aa67ebb9ac9', 'native64-source/sdk-production-source.json': '8896376521f890f91caee0698942bf0d343e8cfa4d84fe8e00c829cd8171d39d', 'native64-source/sdk-qualification-source.json': 'e82e95ddb4bc66303e5d0be3183dc4ad55bc8d4b1dc654116c164546254aad5c', 'native64-source/test-selection64.json': 'e58943629c5c6524e9b4ebe1a0b418842b1a87a4b8d9ebc81dfecafc7aaa1c07'})
QUALIFICATION_MANIFEST_SHA = '48e16843bf6318afdfa1ae44b2a4ae86858c3e33596e8ae056e9ec6d54476f4c'
NATIVE_ADMISSION_FREE_BYTES = 24 * 1024**3
CONTROL_PINS["native_resource_budget.py"] = "3d8a7d47ee0c162a4dccbcfdf8757170ce2d1edf2eb2c1c98d2346935d82725c"
CONTROL_PINS["native_closed_preparation.py"] = "50a85d2e0338d715416b36bf12efbfe525345662dfd3a9b98b28374aa59f06dc"
CONTROL_PINS["closed-preparation-inputs.json"] = "4617c11283e407722293be58690f2d3b6819c881d280dd7b1c53d301a020a98d"
CONTROL_PINS["closed-preparation-products.original.json"] = "f6e4233f4a398ecd303737ac4049f9aa190579a4111230ba8edf0a10a17fa48b"

def require(ok, why):
    if not ok:
        raise ValueError(why)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def identity(path):
    s = path.lstat()
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, stat.S_IMODE(s.st_mode))

def read(path, expected=None, maximum=2 * 1024**2):
    path = Path(path)
    require(path.resolve() == path and stat.S_ISREG(path.lstat().st_mode),
            "physical_regular_input_required:" + str(path))
    before = identity(path)
    require(before[2] <= maximum, "finite_input_exceeded:" + str(path))
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        s = os.fstat(stream.fileno())
        require((s.st_dev, s.st_ino) == before[:2], "input_replaced_before_open")
        data = stream.read(maximum + 1)
    require(identity(path) == before and len(data) == before[2], "input_changed_during_read")
    require(expected is None or sha(data) == expected, "input_hash_changed:" + str(path))
    return data

def write(path, data, mode=0o600):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(path.parent.resolve() == path.parent, "physical_output_parent_required")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, "wb") as stream:
        os.fchmod(stream.fileno(), mode)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    require(read(path, sha(data), max(1, len(data))) == data, "output_readback_changed")

def write_json(path, value):
    write(path, (json.dumps(value, sort_keys=True, indent=2) + "\n").encode())

def controls():
    for name, expected in CONTROL_PINS.items():
        read(HERE / name, expected)
    manifest_raw = read(HERE / "source-runtime18-manifest.json", MANIFEST_SHA)
    manifest = json.loads(manifest_raw)
    delta = json.loads(read(HERE / "source-overlay.json", OVERLAY_SHA))
    old = json.loads(read(HERE / "source-permission-manifest.original.json", BASE_MANIFEST_SHA))
    require(len(manifest["files"]) == 4930 and len(old["files"]) == 4868
            and delta["newManifestSHA256"] == MANIFEST_SHA
            and delta["baseManifestSHA256"] == BASE_MANIFEST_SHA
            and len(delta["files"]) == 93 and len(delta["anyModes"]) == 1656,
            "exact_complete_native_source_composition_required")
    unaffected = {k: v for k, v in old["files"].items() if not k.startswith("any/")}
    require(len(unaffected) == 3274
            and all(manifest["files"][k] == v for k, v in unaffected.items()),
            "original_non_any_source_changed")
    production_any = json.loads(read(HERE / "native64-source/native-production-source.json",
        CONTROL_PINS["native64-source/native-production-source.json"]))
    production_sdk = json.loads(read(HERE / "native64-source/sdk-production-source.json",
        CONTROL_PINS["native64-source/sdk-production-source.json"]))
    qualification = json.loads(read(HERE / "native64-source/qualification-manifest.json",
        QUALIFICATION_MANIFEST_SHA))
    qualification_overlay = json.loads(read(HERE / "native64-source/qualification-overlay.json",
        CONTROL_PINS["native64-source/qualification-overlay.json"]))
    qualification_any = json.loads(read(HERE / "native64-source/native-qualification-source.json",
        CONTROL_PINS["native64-source/native-qualification-source.json"]))
    qualification_sdk = json.loads(read(HERE / "native64-source/sdk-qualification-source.json",
        CONTROL_PINS["native64-source/sdk-qualification-source.json"]))
    any_prefix, sdk_prefix = "any/", "any/.runtime-artifacts/sdk-source/"
    require(production_any["files"] == {k[len(any_prefix):]: v for k, v in manifest["files"].items()
                if k.startswith(any_prefix)}
            and production_any["modes"] == {k[len(any_prefix):]: v for k, v in delta["anyModes"].items()}
            and set(delta["anyModes"]) == {k for k in manifest["files"] if k.startswith(any_prefix)}
            and len(production_any["files"]) == len(production_any["modes"]) == 1656
            and production_sdk["files"] == {k[len(sdk_prefix):]: v for k, v in manifest["files"].items()
                if k.startswith(sdk_prefix)}
            and production_sdk["modes"] == {k[len(sdk_prefix):]: v for k, v in delta["anyModes"].items()
                if k.startswith(sdk_prefix)}
            and len(production_sdk["files"]) == len(production_sdk["modes"]) == 761,
            "exact_production_any_sdk_full_bytes_and_modes_required")
    require(len(qualification["files"]) == 4944
            and all(qualification["files"].get(k) == v for k, v in manifest["files"].items())
            and len(set(qualification["files"]) - set(manifest["files"])) == 14
            and all(k.endswith("_test.go") for k in set(qualification["files"]) - set(manifest["files"]))
            and qualification_overlay["newManifestSHA256"] == QUALIFICATION_MANIFEST_SHA
            and len(qualification_overlay["files"]) == 107
            and set(qualification_overlay["anyModes"]) == {k for k in qualification["files"] if k.startswith(any_prefix)}
            and qualification_any["files"] == {k[len(any_prefix):]: v for k, v in qualification["files"].items()
                if k.startswith(any_prefix)}
            and qualification_any["modes"] == {k[len(any_prefix):]: v for k, v in qualification_overlay["anyModes"].items()}
            and len(qualification_any["files"]) == len(qualification_any["modes"]) == 1670
            and qualification_sdk["files"] == {k[len(sdk_prefix):]: v for k, v in qualification["files"].items()
                if k.startswith(sdk_prefix)}
            and qualification_sdk["modes"] == {k[len(sdk_prefix):]: v for k, v in qualification_overlay["anyModes"].items()
                if k.startswith(sdk_prefix)}
            and len(qualification_sdk["files"]) == len(qualification_sdk["modes"]) == 766,
            "exact_qualification_only_ten_test_sources_required")
    for name, expected in EVIDENCE_PINS.items():
        read(HERE / "retained-runtime-evidence" / name, expected)
    runtime = json.loads(read(HERE / "retained-runtime-evidence/runtime18.json",
                             EVIDENCE_PINS["runtime18.json"]))
    require(runtime["status"] == "PASS_RUNTIME_STATE18_AND_ONE_C13_RUNTIME_NATIVE_PRODUCT"
            and runtime["sourceFiles"] == 1638 and runtime["sdkSourceFiles"] == 750
            and runtime["allOwnedGroupsPositivelyAbsent"] is True
            and len(runtime["processes"]) == 6
            and all(p["exitCode"] == 0 and p["processGroupAbsent"] is True
                    and not p["signals"] and not p["cleanupErrors"] for p in runtime["processes"]),
            "retained_actual_runtime18_evidence_changed")
    require(runtime["retainedC13"]["completionSHA256"] == EVIDENCE_PINS["c13-completion.json"]
            and runtime["retainedC13"]["originalFailureSHA256"] == EVIDENCE_PINS["c13-original-fail.json"],
            "retained_c13_original_join_changed")
    return manifest_raw, manifest, delta, old

def admit(plan_path, plan_sha, phase, root, controller_path, controller_commit=None):
    require(platform.system() == "Darwin" and platform.machine() == "arm64" and os.getuid() == 501,
            "actual_owner_apple_silicon_host_required")
    plan = json.loads(read(plan_path, plan_sha, 64 * 1024))
    require(plan["schema"] == "pinkha-runtime18-apple-phase-v1" and plan["ready"] is True
            and plan["phase"] == phase and plan["sourceManifestSHA256"] == MANIFEST_SHA
            and plan["sourceOverlaySHA256"] == OVERLAY_SHA and plan["targetRoot"] == str(root)
            and plan["applicationBuilds"] == 0 and plan["runtimeAcceptance"] is False,
            "exact_authorized_native_phase_required")
    require(phase in ("materialize-simulator", "materialize-device", "simulator", "device"),
            "fixed_native_phase_required")
    kind = phase.removeprefix("materialize-")
    require(root == PARENT / ("pinkha-dual-native-v1-" + MANIFEST_SHA[:12] + "-" + kind),
            "fixed_owned_native_namespace_required")
    read(controller_path, plan["controllerSHA256"], 128 * 1024)
    ref = plan["rootWindow"]
    window = json.loads(read(ref["path"], ref["sha256"], 64 * 1024))
    require(window["status"] == "AUTHORIZED_RUNTIME18_C13_NATIVE_PHASE"
            and window["phase"] == phase and window["targetRoot"] == str(root)
            and window["sourceManifestSHA256"] == MANIFEST_SHA
            and window["controllerSHA256"] == plan["controllerSHA256"]
            and window["maxInvocations"] == 1 and window["runtimeAcceptance"] is False
            and window["applicationBuilds"] == 0,
            "finite_original_root_phase_window_required")
    require(plan["sourceQualificationManifestSHA256"] == QUALIFICATION_MANIFEST_SHA
            and window["sourceQualificationManifestSHA256"] == QUALIFICATION_MANIFEST_SHA
            and plan["sourceCounts"] == window["sourceCounts"] == {
                "productionFull": 4930, "productionAny": 1656, "productionSDK": 761,
                "qualificationFull": 4944, "qualificationAny": 1670, "qualificationSDK": 766},
            "exact_native64_production_and_qualification_source_contract_required")
    if phase == "simulator" and "simulatorResourcePolicy" in plan:
        native_resource_budget.validate_policy(plan, window, root)
    elif phase in ("simulator", "device"):
        require(plan["minimumFreeBytesBeforeNative"] == window["minimumFreeBytesBeforeNative"]
                == NATIVE_ADMISSION_FREE_BYTES, "original_root24GiB_native_admission_required")
    if controller_commit is not None:
        require(plan["controllerCommit"] == controller_commit, "controller_publication_differs")
    controls()
    return plan, window

def file_hash(path, expected, deadline):
    require(time.monotonic() < deadline, "source_phase_deadline")
    path = Path(path)
    require(path.resolve() == path and stat.S_ISREG(path.lstat().st_mode), "physical_input_required")
    before = identity(path)
    value = hashlib.sha256()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        s = os.fstat(stream.fileno())
        require((s.st_dev, s.st_ino) == before[:2], "input_open_identity_changed")
        while True:
            require(time.monotonic() < deadline, "source_phase_deadline")
            data = stream.read(1024**2)
            if not data:
                break
            value.update(data)
    require(identity(path) == before and value.hexdigest() == expected, "input_hash_changed")
    return before

def verify_modes(source, modes):
    for name, mode in modes.items():
        path = source / name
        require(path.resolve() == path and stat.S_ISREG(path.lstat().st_mode)
                and stat.S_IMODE(path.lstat().st_mode) == mode,
                "materialized_source_mode_changed:" + name)

def verify_materialization(root, plan, manifest):
    ref = plan["materializationReceipt"]
    require(ref["path"] == str(root / "materialization.json"), "exact_materialization_receipt_required")
    receipt = json.loads(read(ref["path"], ref["sha256"], 2 * 1024**2))
    require(receipt["status"] == "SOURCE_MATERIALIZED_NOT_BUILT"
            and receipt["sourceManifestSHA256"] == MANIFEST_SHA
            and receipt["sourceOverlaySHA256"] == OVERLAY_SHA
            and receipt["baseArchiveSHA256"] == BASE_ARCHIVE_SHA
            and receipt["sourceFiles"] == 4930 and receipt["childrenStarted"] == 0
            and set(receipt["sourceModes"]) == set(manifest["files"]),
            "complete_actual_source_materialization_required")
    read(root / "source/source-manifest.json", MANIFEST_SHA)
    verify_modes(root / "source", receipt["sourceModes"])
    return receipt

def materialize(plan_path, plan_sha):
    first = json.loads(read(plan_path, plan_sha, 64 * 1024))
    root, phase = Path(first["targetRoot"]), first["phase"]
    plan, window = admit(plan_path, plan_sha, phase, root, Path(__file__))
    require(phase in ("materialize-simulator", "materialize-device"), "materialize_phase_only")
    require(not root.exists() and not root.is_symlink(), "fresh_materialization_root_required")
    deadline = time.monotonic() + 120
    manifest_raw, manifest, delta, old = controls()
    physical.spec()
    archive, dependency = OLD / "native-source.tar.gz", OLD / "native-dependencies.tar.gz"
    archive_before = file_hash(archive, BASE_ARCHIVE_SHA, deadline)
    dependency_before = file_hash(dependency, DEPENDENCY_ARCHIVE_SHA, deadline)
    required = sum(v["bytes"] for v in manifest["files"].values()) + dependency_before[2] + 32 * 1024**2
    require(shutil.disk_usage(PARENT.parent).free >= FLOOR + required,
            "materialization_measured_allocation_unavailable")
    PARENT.mkdir(mode=0o700, exist_ok=True)
    require(PARENT.resolve() == PARENT and PARENT.stat().st_uid == 501
            and stat.S_IMODE(PARENT.stat().st_mode) == 0o700, "private_native_parent_required")
    root.mkdir(mode=0o700)
    source = root / "source"
    source.mkdir(mode=0o700)
    result = {"status": "FAIL", "sourceManifestSHA256": MANIFEST_SHA,
              "sourceOverlaySHA256": OVERLAY_SHA, "baseArchiveSHA256": BASE_ARCHIVE_SHA,
              "childrenStarted": 0, "nativeBuilds": 0, "applicationBuilds": 0,
              "runtimeAcceptance": False, "sourceFiles": 0, "sourceModes": {},
              "firstFailure": None, "secondaryErrors": [], "rootWindowSHA256": plan["rootWindow"]["sha256"]}
    try:
        seen = set()
        fd = os.open(archive, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as incoming:
            s = os.fstat(incoming.fileno())
            require((s.st_dev, s.st_ino) == archive_before[:2], "archive_replaced_after_hash")
            with tarfile.open(fileobj=incoming, mode="r:gz") as tar:
                for item in tar:
                    require(time.monotonic() < deadline and shutil.disk_usage(root).free >= FLOOR,
                            "source_deadline_or_original_floor")
                    name = item.name
                    require(item.isfile() and name not in seen and not name.startswith("/")
                            and "\\" not in name and "\0" not in name
                            and all(x not in ("", ".", "..") for x in name.split("/"))
                            and name in set(old["files"]) | {"source-manifest.json"},
                            "exact_original_archive_member_required")
                    seen.add(name)
                    if name == "source-manifest.json":
                        require(item.size < 2 * 1024**2, "bounded_original_manifest_required")
                        raw = tar.extractfile(item).read(item.size + 1)
                        require(len(raw) == item.size and sha(raw) == BASE_MANIFEST_SHA,
                                "original_archive_manifest_changed")
                        continue
                    expected = old["files"][name]
                    require(item.size == expected["bytes"], "original_archive_member_size_changed")
                    raw = tar.extractfile(item).read(item.size + 1)
                    require(len(raw) == item.size and sha(raw) == expected["sha256"],
                            "original_archive_source_changed:" + name)
                    mode = item.mode & 0o777
                    if name in delta["files"]:
                        row = delta["files"][name]
                        require(row["before"] == expected, "overlay_preimage_differs")
                        raw, mode = base64.b64decode(row["base64"], validate=True), row["mode"]
                    elif name in delta["anyModes"]:
                        mode = delta["anyModes"][name]
                    require(len(raw) == manifest["files"][name]["bytes"]
                            and sha(raw) == manifest["files"][name]["sha256"],
                            "composed_source_changed:" + name)
                    write(source / name, raw, mode)
                    result["sourceModes"][name] = mode
        require(identity(archive) == archive_before
                and seen == set(old["files"]) | {"source-manifest.json"}, "base_archive_incomplete_or_changed")
        for name, row in delta["files"].items():
            if row["before"] is not None:
                continue
            require(time.monotonic() < deadline and shutil.disk_usage(root).free >= FLOOR,
                    "source_deadline_or_original_floor")
            require(name not in old["files"], "additive_source_collision")
            raw = base64.b64decode(row["base64"], validate=True)
            require(len(raw) == row["bytes"] and sha(raw) == row["sha256"], "additive_source_changed")
            write(source / name, raw, row["mode"])
            result["sourceModes"][name] = row["mode"]
        write(source / "source-manifest.json", manifest_raw)
        require(set(result["sourceModes"]) == set(manifest["files"]), "complete_source_set_required")
        target = root / "native-dependencies.tar.gz"
        fd = os.open(dependency, os.O_RDONLY | os.O_NOFOLLOW)
        out = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "rb") as src, os.fdopen(out, "wb") as dst:
            s = os.fstat(src.fileno())
            require((s.st_dev, s.st_ino) == dependency_before[:2], "dependency_replaced_after_hash")
            while True:
                require(time.monotonic() < deadline and shutil.disk_usage(root).free >= FLOOR,
                        "source_deadline_or_original_floor")
                data = src.read(1024**2)
                if not data:
                    break
                dst.write(data)
            dst.flush()
            os.fsync(dst.fileno())
        require(identity(dependency) == dependency_before, "retained_dependency_changed")
        file_hash(target, DEPENDENCY_ARCHIVE_SHA, deadline)
        import native_http_qualification
        http = root / "native-http-originals"
        http.mkdir(mode=0o700)
        for name, row in native_http_qualification.FILES.items():
            data = read(OLD / "native-http-originals" / name, row["sha256"], row["bytes"])
            require(len(data) == row["bytes"], "retained_http_original_size_changed")
            write(http / name, data)
        verify_modes(source, result["sourceModes"])
        require(time.monotonic() < deadline and shutil.disk_usage(root).free >= FLOOR,
                "source_terminal_deadline_or_floor")
        result.update(status="SOURCE_MATERIALIZED_NOT_BUILT", sourceFiles=4930,
                      dependencyArchiveSHA256=DEPENDENCY_ARCHIVE_SHA,
                      dependencyArchiveBytes=dependency_before[2], requiredAdditionalBytes=required,
                      freeBytesAfter=shutil.disk_usage(root).free)
    except BaseException as exc:
        result["firstFailure"] = {"type": type(exc).__name__, "message": str(exc)}
        raise
    finally:
        try:
            write_json(root / "materialization.json", result)
        except BaseException as exc:
            record = {"type": type(exc).__name__, "message": str(exc)}
            result["status"] = "FAIL"
            if result["firstFailure"] is None:
                result["firstFailure"] = record
            else:
                result["secondaryErrors"].append(record)
            raise
        finally:
            print(json.dumps({k: result.get(k) for k in ("status", "sourceManifestSHA256",
                  "sourceFiles", "childrenStarted", "runtimeAcceptance", "firstFailure", "secondaryErrors")}), flush=True)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--admission", type=Path, required=True)
    p.add_argument("--admission-sha", required=True)
    args = p.parse_args()
    materialize(args.admission, args.admission_sha)

if __name__ == "__main__":
    main()
