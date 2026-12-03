#!/usr/bin/env python3
"""One explicitly admitted invocation of the pinned original complete simulator producer.

Source-only control entrypoint. It does not materialize source, resolve packages,
select tests, start an SDK, publish, archive, clean, retry or select another slice.
"""
from pathlib import Path
import argparse
import datetime
import fcntl
import hashlib
import importlib
import importlib.util
import json
import math
import os
import platform
import signal
import stat
import sys
import time
import zipfile

sys.dont_write_bytecode = True
PRODUCER_COMMIT = "f466fb5e9544327c8a748e1ddb5336a23cde1412"
NATIVE_COMMIT = "884f17a5450f3d2a384a9572fafb6a0f2a36ad61"
MANIFEST_SHA = "9b78060cf3e5ff4163716e17838fbd6af6d7e03840295f0c5c4016f129ab9e3f"
PROFILE_SHA = "8a4ccc44cecbe0feb25186421b3adcad6785b7ad7dc720a37b580bc5a026c8ba"
SELECTOR = "verified-unified-managed-complete-v1"
BASE = Path("/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor")
ROOT = Path("/Users/m1/builds/notebook-managed-complete-v1-9b78060c-20261202-r3")
INPUT = BASE / "managed-complete-884-producer-input-r5"
OUTPUT = BASE / "managed-complete-884-producer-r5"
GO_CACHE = Path("/Users/m1/caches/anytapy-go1.27.4-build")
MODULE_CACHE = Path("/Users/m1/caches/anytapy-go-mod")
GO = Path("/Users/m1/toolchains/anytapy-go1.27.4/go/bin/go")
DEPENDENCIES = Path("/Users/m1/builds/notebook-managed-source-v1-bb18b8ef-20261201/native-dependencies.tar.gz")
MAX_JSON = 8 * 1024 * 1024
DRAIN_SECONDS = 125
MAX_DISPATCH_SECONDS = 3600
INCREMENT = 4 * (1 << 30)
FLOOR = 4 * (1 << 30)
MEMORY_FORECAST = 2 * (1 << 30)
VERIFICATION_SECONDS = 60
FINAL_RECEIPT_SECONDS = 15


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def deadline_check(deadline):
    require(time.monotonic() < deadline, "absolute-invocation-deadline-exhausted")


def sha(path, deadline=None):
    if deadline is not None:
        deadline_check(deadline)
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            if deadline is not None:
                deadline_check(deadline)
            h.update(block)
    if deadline is not None:
        deadline_check(deadline)
    return h.hexdigest()


def regular(path):
    require(path.is_absolute() and path.resolve() == path and not path.is_symlink()
            and path.is_file(), "canonical-regular-file-required:" + str(path))
    return path.stat()


def read_json(path, limit=MAX_JSON):
    st = regular(path)
    require(st.st_size <= limit, "json-file-bound")
    return json.loads(path.read_bytes())


def verify_pin(pin, deadline=None):
    require(set(pin) == {"path", "bytes", "sha256"} and isinstance(pin["bytes"], int)
            and pin["bytes"] >= 0, "exact-file-pin-required")
    p = Path(pin["path"])
    st = regular(p)
    require(st.st_size == pin["bytes"] and sha(p, deadline) == pin["sha256"],
            "file-pin-mismatch:" + str(p))
    return p


def write_json(path, value):
    data = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    require(len(data) <= MAX_JSON, "terminal-json-receipt-bound")
    temp = path.with_name(path.name + ".writing")
    with os.fdopen(os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, path)
    return {"path": str(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def observed_pin(path, deadline=None):
    st = regular(path)
    return {"path": str(path), "bytes": st.st_size, "sha256": sha(path, deadline)}


def hold_lock(path, create=False):
    require(path.parent.is_dir() and path.parent.resolve() == path.parent
            and path.parent.stat().st_uid == 501, "owned-lock-parent-required")
    flags = os.O_RDWR | os.O_NOFOLLOW
    if create:
        flags |= os.O_CREAT
    fd = os.open(path, flags, 0o600)
    try:
        st = os.fstat(fd)
        require(stat.S_ISREG(st.st_mode) and st.st_uid == 501 and st.st_nlink == 1,
                "owned-regular-lock-required")
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(path.stat().st_ino == st.st_ino and path.stat().st_dev == st.st_dev,
                "lock-path-replaced")
        return fd, {"path": str(path), "device": st.st_dev, "inode": st.st_ino, "uid": st.st_uid}
    except BaseException:
        os.close(fd)
        raise


def verify_lock(fd, witness):
    st = os.fstat(fd)
    current = Path(witness["path"]).lstat()
    require((st.st_dev, st.st_ino, st.st_uid) ==
            (witness["device"], witness["inode"], 501) and
            (current.st_dev, current.st_ino) == (st.st_dev, st.st_ino) and
            stat.S_ISREG(current.st_mode), "held-lock-identity-changed")


def verify_tools(controller, inputs, deadline):
    require(len(inputs["originalProducerFiles"]) == 54, "original-producer-closure-count")
    for relative, pin in inputs["originalProducerFiles"].items():
        p = INPUT / "controller" / relative
        st = regular(p)
        require(p.is_relative_to(INPUT / "controller") and st.st_uid == 501 and
                stat.S_IMODE(st.st_mode) == (int(pin["gitMode"], 8) & 0o777) and
                st.st_size == pin["bytes"] and sha(p, deadline) == pin["sha256"],
                "original-producer-body-or-mode-changed:" + relative)
    require(controller == INPUT / "controller/Tools/ManagedDocuments/ProductNative",
            "exact-original-producer-location-required")


def source_locks(source, inputs, deadline):
    for relative, expected in inputs["nativeLocks"].items():
        require(sha(source / relative, deadline) == expected,
                "native-source-lock-changed:" + relative)
    require(sha(source / "source-manifest.json", deadline) == MANIFEST_SHA,
            "full-source-manifest-changed")


def source_proof(packet, source, manifest):
    # Only the two ORIGINAL native iOS dependency extras may be installed.
    extras = {}
    for name, expected in (
        ("heart/deps/libs/ios-arm64/libtantivy_go.a",
         "598f4d40afa384f5364a234bffd07133a31f80c2bb4228491382fd95ff6e3e0e"),
        ("heart/deps/libs/ios-arm64-sim/libtantivy_go.a",
         "aafce3613a1ec63a0cca3fa2acf08cf56cb5ebefe6dc03a88f5702cdc4981652"),
    ):
        p = source / name
        if p.exists():
            extras[name] = {"sha256": expected, "bytes": regular(p).st_size}
    return packet.verify_source(source, manifest, extras)


def checked_artifact(phase, receipt, deadline):
    require(receipt.get("status") == "EXACT_SOURCE_SINGLE_GO_RUNTIME_APPLE_SLICE_BUILT_NOT_APP_ACCEPTED"
            and receipt.get("profile") == SELECTOR and receipt.get("nativeSourceCommit") == NATIVE_COMMIT
            and receipt.get("sourceManifestSHA256") == MANIFEST_SHA and receipt.get("slice") == "simulator"
            and receipt.get("sourceUnchanged") is True and receipt.get("independentGoRuntimeCount") == 1
            and receipt.get("nativeLibraryBuildInvocations") == 1, "original-native-receipt-not-qualified")
    commands = receipt.get("commands", [])
    require(sum(c.get("name") == "combined-gomobile-bind" for c in commands) == 1 and
            commands and all(c.get("status") == "PASS_EXIT_0" and c.get("exitCode") == 0
                             and c.get("stopReason") is None for c in commands),
            "single-original-producer-command-closure-required")
    require(receipt["suppliedControllerCommit"] == PRODUCER_COMMIT and
            receipt["entrypointSHA256"] == "15515790e3ff93293307bc734d40aa846454a554bb7836d94db609909dae8219"
            and receipt["controllerSHA256"] == "392f159a931f905cb3721190680149a08fb4e357e03d275172df4f6bb3d56951",
            "original-entry-or-engine-receipt-changed")
    require(receipt["heartVersion"] == "pinkha-unified-managed-complete-v1-" + MANIFEST_SHA and
            receipt["anyRuntimeVersion"] == "any v0.6.0-pinkha.unified.managed.complete.1-" + MANIFEST_SHA +
                " (commit " + NATIVE_COMMIT + ", built 2026-12-02)", "complete-full-version-mismatch")
    inventory_path = phase / "framework-files.json"
    require(sha(inventory_path, deadline) == receipt["frameworkInventorySHA256"], "framework-inventory-changed")
    inventory = read_json(inventory_path)
    output = phase / "Lib.xcframework"
    actual = {}
    for p in sorted(output.rglob("*")):
        require(not p.is_symlink(), "original-ios-framework-symlink-refused")
        if p.is_file():
            actual[str(p.relative_to(output))] = {"bytes": p.stat().st_size, "sha256": sha(p, deadline)}
    require(actual == inventory, "actual-framework-files-differ")
    binary = output / "ios-arm64-simulator/Lib.framework/Lib"
    require(sha(binary, deadline) == receipt["binarySHA256"] and
            binary.stat().st_size == receipt["binaryBytes"], "actual-native-binary-differs")
    archive = phase / "Lib.xcframework.zip"
    require(sha(archive, deadline) == receipt["archiveSHA256"] and
            archive.stat().st_size == receipt["archiveBytes"], "actual-native-archive-differs")
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        expected = {"Lib.xcframework/" + k: v for k, v in inventory.items()}
        require(len(infos) == len(expected) and {i.filename for i in infos} == set(expected),
                "native-archive-closed-members-required")
        require(sum(i.file_size for i in infos) <= INCREMENT, "native-archive-expanded-bound")
        for item in infos:
            require(not item.is_dir() and not stat.S_ISLNK(item.external_attr >> 16),
                    "native-archive-member-kind")
            h = hashlib.sha256()
            count = 0
            with z.open(item) as stream:
                for block in iter(lambda: stream.read(1 << 20), b""):
                    deadline_check(deadline)
                    h.update(block)
                    count += len(block)
            require({"bytes": count, "sha256": h.hexdigest()} == expected[item.filename],
                    "native-archive-member-body-or-crc")
    return {"nativeReceipt": observed_pin(phase / "evidence/receipt.json", deadline),
            "frameworkInventory": observed_pin(inventory_path, deadline),
            "binary": observed_pin(binary, deadline), "archive": observed_pin(archive, deadline),
            "closedArchiveMemberCount": len(inventory), "independentGoRuntimeCount": 1,
            "runtimeAcceptance": "NOT_RUN", "UIKitAcceptance": "NOT_RUN",
            "rootArtifactQualification": None}


def verify_prepared_reuse(admission, inputs, controller, deadline):
    """Read-only R4 exception, inside the existing bounded before-source role."""
    reuse = admission.get("preparedReuse")
    contract = inputs["r4PreparedReuse"]
    require(isinstance(reuse, dict) and set(reuse) ==
            {"mode", "proofs", "preparationInventory", "retentionMapping"} and
            reuse["mode"] == "ROOT_REVIEWED_SAME_ROOT_R4_PREPARED_REUSE" and
            reuse["proofs"] == contract["knownProofs"], "exact-r4-prepared-reuse-required")
    proofs = {}
    for name, pin in reuse["proofs"].items():
        proofs[name] = read_json(verify_pin(pin, deadline))
    prior, process = proofs["originalResult"], proofs["originalProcess"]
    after, custody, review = proofs["postFailureSource"], proofs["failureCustody"], proofs["failureReview"]
    require(prior.get("status") == "FAIL_RETAINED_NO_RETRY" and
            prior.get("resourceHandbackEligible") is False and prior.get("sourceUnchanged") is None and
            process.get("exitCode") == -15 and
            process["drain"].get("ownedGroupAndObservedDescendantsGone") is True,
            "original-r4-failure-and-drain-must-stay-facts")
    require(review.get("state") == "ROOT_CONFIRMED_ORIGINAL_RESOURCE_STOP_FAILURE_RETAINED" and
            review["custody"]["index"]["sha256"] == reuse["proofs"]["failureCustody"]["sha256"] and
            review.get("appleArtifactQualified") is False,
            "original-root-r4-failure-review-required")
    require(after.get("state") == "ORIGINAL_FULL_SOURCE_VERIFIED_AFTER_FAILED_PRODUCER" and
            after.get("nativeCommit") == NATIVE_COMMIT and after.get("sourceManifestSHA256") == MANIFEST_SHA and
            after.get("originalSourceBodiesAndLocksUnchanged") is True and
            after.get("originalResult") == reuse["proofs"]["originalResult"] and
            after.get("originalRole") == reuse["proofs"]["originalProcess"] and
            after["sourceProof"].get("sourceFiles") == 5478 and
            after["sourceProof"].get("sourceBytes") == 105966541 and
            after["sourceProof"].get("nativeDependencyFiles") == 2 and
            after.get("originalFailureRewritten") is False and
            after.get("originalResourceHandbackEligible") is False and
            after.get("newProducerAdmitted") is False, "separate-exact-post-failure-source-proof-required")
    for name, leaf in (("retentionMapping", "root-r4-retention-mapping.json"),
                       ("preparationInventory", "r4-preparation-current-inventory-r4.json")):
        require(reuse[name]["path"] == str(INPUT / "reuse-proofs" / leaf),
                "closed-r4-reuse-proof-location:" + name)
        verify_pin(reuse[name], deadline)
    mapping = read_json(Path(reuse["retentionMapping"]["path"]))
    retained = ROOT / "slices/simulator-r4-failed"
    original = ROOT / "slices/simulator"
    require(mapping.get("schema") == "pinkha-r4-prepared-reuse-retention-v1" and
            mapping.get("state") == "ROOT_QUALIFIED_R4_RETENTION_MAPPING" and
            mapping.get("root") == str(ROOT) and mapping.get("originalSlice") == str(original) and
            mapping.get("retainedSlice") == str(retained) and
            mapping.get("nativeCommit") == NATIVE_COMMIT and
            mapping.get("sourceManifestSHA256") == MANIFEST_SHA and
            mapping.get("originalFailureSHA256") == reuse["proofs"]["originalResult"]["sha256"] and
            mapping.get("originalProcessSHA256") == reuse["proofs"]["originalProcess"]["sha256"] and
            mapping.get("sourceAfterSHA256") == reuse["proofs"]["postFailureSource"]["sha256"] and
            mapping.get("custodyIndexSHA256") == reuse["proofs"]["failureCustody"]["sha256"] and
            mapping.get("retainedSliceFullyChargedInRoot") is True and
            mapping.get("originalFailureRewritten") is False and
            mapping.get("nativeArtifactQualified") is False, "separate-root-qualified-r4-retention-required")
    require(not os.path.lexists(original) and retained.is_dir() and retained.resolve() == retained and
            retained.stat().st_uid == 501, "fresh-canonical-slice-and-owned-retained-r4-required")
    children = mapping.get("retainedSliceChildNames")
    require(isinstance(children, list) and 1 <= len(children) <= 16 and
            children == sorted(set(children)) and "evidence" in children and
            all(isinstance(n, str) and n not in (".", "..") and "/" not in n for n in children),
            "bounded-retained-r4-child-inventory-required")
    actual_children = []
    for child in retained.iterdir():
        deadline_check(deadline)
        require(len(actual_children) < 16 and not child.is_symlink() and child.resolve() == child,
                "retained-r4-child-bound-or-link")
        actual_children.append(child.name)
    require(sorted(actual_children) == children, "retained-r4-child-inventory-changed")
    if mapping.get("temporaryDisposition") == "RETAINED_INSIDE_CHARGED_ROOT":
        require((retained / "tmp").is_dir() and mapping.get("temporaryRetirementQualification") is None,
                "retained-r4-tmp-required")
    else:
        require(mapping.get("temporaryDisposition") == "RETIRED_BY_SEPARATE_ROOT_QUALIFIED_ACTION" and
                not os.path.lexists(retained / "tmp"), "explicit-r4-temporary-disposition-required")
        retirement = mapping["temporaryRetirementQualification"]
        require(retirement["path"] == str(INPUT / "reuse-proofs/r4-temporary-retirement-root-review.json"),
                "exact-separate-temporary-retirement-proof-required")
        verify_pin(retirement, deadline)
    require(custody.get("state") == "ACTUAL_FAILED_ORIGINALS_COPIED_BYTE_EXACT" and
            custody.get("originalFailureRetained") is True and len(custody["files"]) == 41,
            "closed-original-r4-custody-required")
    retained_evidence = set()
    for row in custody["files"]:
        deadline_check(deadline)
        old = row["original"]
        member = Path(old["member"])
        require(not member.is_absolute() and ".." not in member.parts and len(member.parts) >= 2,
                "closed-original-r4-member-required")
        p = Path(old["originalPath"])
        if member.parts[0] == "producer-evidence":
            require(p == original / "evidence" / Path(*member.parts[1:]), "original-r4-evidence-path")
            p = retained / "evidence" / Path(*member.parts[1:])
            retained_evidence.add(str(p.relative_to(retained / "evidence")))
        else:
            expected_parent = {"controller": BASE / "managed-complete-884-producer-r4",
                               "intake": BASE / "managed-complete-884-producer-input-r4"}.get(member.parts[0])
            require(expected_parent is not None and p == expected_parent / Path(*member.parts[1:]),
                    "original-r4-controller-or-intake-path")
        st = regular(p)
        require(st.st_uid == old["originalUID"] == 501 and st.st_gid == old["originalGID"] and
                st.st_nlink == 1 and stat.S_IMODE(st.st_mode) == int(old["originalMode"], 8) and
                st.st_size == old["bytes"] and sha(p, deadline) == old["sha256"],
                "retained-original-r4-evidence-changed:" + old["member"])
    actual_evidence = set()
    for p in (retained / "evidence").rglob("*"):
        deadline_check(deadline)
        require(not p.is_symlink() and p.resolve() == p, "retained-r4-evidence-link")
        if p.is_file():
            require(len(actual_evidence) < 30, "retained-r4-evidence-count-bound")
            actual_evidence.add(str(p.relative_to(retained / "evidence")))
    require(actual_evidence == retained_evidence and len(retained_evidence) == 30,
            "complete-retained-r4-evidence-inventory-required")
    inventory = read_json(Path(reuse["preparationInventory"]["path"]))
    require(inventory.get("schema") == "pinkha-r4-prepared-reuse-current-inventory-v1" and
            inventory.get("state") == "ROOT_QUALIFIED_R4_PREPARATION_CURRENT_INVENTORY" and
            inventory.get("uid") == 501 and inventory.get("root") == str(ROOT) and
            inventory.get("producerCommit") == PRODUCER_COMMIT and
            inventory.get("nativeCommit") == NATIVE_COMMIT and
            inventory.get("sourceManifestSHA256") == MANIFEST_SHA and
            inventory.get("sourceAfterSHA256") == reuse["proofs"]["postFailureSource"]["sha256"] and
            inventory.get("retentionMappingSHA256") == reuse["retentionMapping"]["sha256"],
            "root-qualified-current-r4-preparation-required")
    observed = datetime.datetime.fromisoformat(inventory["observedUTC"]).timestamp()
    require(0 <= time.time() - observed <= 900, "fresh-r4-preparation-inventory-required")
    copied = contract["copiedOriginalToolNames"]
    require(len(copied) == len(set(copied)) == 18, "original-prepared-tool-inventory-count")
    expected = {"managed-preparation.json", "workspace/go.work", "workspace/go.work.sum",
                "native-dependencies.tar.gz"} | {"tools/" + n for n in copied + ["go", "gomobile", "gobind"]}
    require(set(inventory["files"]) == expected and len(expected) == 25,
            "exact-current-r4-prepared-file-set")
    for directory, names in ((ROOT / "tools", set(copied) | {"go", "gomobile", "gobind"}),
                             (ROOT / "workspace", {"go.work", "go.work.sum"})):
        require(directory.is_dir() and directory.resolve() == directory and directory.stat().st_uid == 501 and
                {p.name for p in directory.iterdir()} == names, "prepared-directory-membership-changed")
    for relative, pin in inventory["files"].items():
        deadline_check(deadline)
        require(set(pin) == {"path", "bytes", "sha256", "mode", "uid", "gid", "nlink"} and
                pin["path"] == str(ROOT / relative), "closed-current-preparation-file-pin")
        p = verify_pin({k: pin[k] for k in ("path", "bytes", "sha256")}, deadline)
        expected_pin = contract["historicalPreparedFiles"][relative]
        require(all(pin[k] == expected_pin[k] for k in ("path", "bytes", "sha256", "mode", "uid")),
                "prepared-body-or-mode-differs-from-original-r4:" + relative)
        st = p.stat()
        require(st.st_uid == pin["uid"] == 501 and st.st_gid == pin["gid"] and
                st.st_nlink == pin["nlink"] == 1 and stat.S_IMODE(st.st_mode) == pin["mode"] and
                pin["mode"] in (0o600, 0o644, 0o700, 0o755), "owned-prepared-file-metadata-changed:" + relative)
    for name in copied + ["go"]:
        original_name = "runtime_managed_complete_go.py" if name == "go" else name
        wanted = inputs["originalProducerFiles"]["Tools/ManagedDocuments/ProductNative/" + original_name]
        actual = inventory["files"]["tools/" + name]
        require(actual["bytes"] == wanted["bytes"] and actual["sha256"] == wanted["sha256"],
                "original-prepared-tool-body-changed:" + name)
    prepared = read_json(ROOT / "managed-preparation.json")
    require(set(prepared) == {"sourceManifestSHA256", "nativeDependencies", "bindingTools"} and
            prepared["sourceManifestSHA256"] == MANIFEST_SHA and
            set(prepared["bindingTools"]) == {"gomobile", "gobind"} and
            all(prepared["bindingTools"][n] == inventory["files"]["tools/" + n]["sha256"]
                for n in ("gomobile", "gobind")), "original-preparation-and-binding-tool-pins-required")
    expected_work = "go 1.27.4\n\nuse (\n" + "".join("\t" + str(ROOT / "source" / p) + "\n"
        for p in ("any", "sync", "any/.runtime-artifacts/sdk-source", "heart")) + ")\n"
    require((ROOT / "workspace/go.work").read_text() == expected_work and
            inventory["files"]["native-dependencies.tar.gz"]["sha256"] ==
                "a20d84bcffa31bab35909ad0555142ec5b1f54f07c1482fb023675ad81309159",
            "original-absolute-workspace-or-dependency-archive-changed")
    deadline_check(deadline)
    return {"state": "PASS_EXACT_R4_PREPARED_REUSE_INPUTS_ONLY",
            "proofs": reuse["proofs"], "preparationInventory": reuse["preparationInventory"],
            "retentionMapping": reuse["retentionMapping"], "retainedSlice": str(retained),
            "retainedOriginalEvidenceFiles": 41, "retainedSliceEvidenceFiles": 30,
            "preparedFiles": 25, "temporaryDisposition": mapping["temporaryDisposition"],
            "retainedSliceFullyChargedInRoot": True, "originalR4Status": prior["status"],
            "originalR4ResourceHandbackEligible": False, "actualR5ArtifactQualification": None}



def verification_worker(args):
    """Read-only role; the parent owns its absolute timeout and process drain.

    This uses the unchanged original full verifier and the same artifact checker.
    It never calls a materializer main, a compiler, the producer or an SDK.
    """
    require(args.verification_role in ("before-source", "postflight") and
            args.worker_deadline is not None and math.isfinite(args.worker_deadline),
            "closed-verification-worker-role-required")
    require(platform.system() == "Darwin" and platform.machine() == "arm64" and os.getuid() == 501,
            "actual-normal-m1-verification-worker-required")
    admission = read_json(args.admission, 128 * 1024)
    require(sha(args.admission) == args.admission_sha256 and
            admission.get("schema") == "pinkha-managed-complete-producer-admission-v1" and
            admission.get("state") == "ROOT_ADMITTED_SINGLE_INVOCATION",
            "same-root-admission-required-by-verification-worker")
    wall_deadline = datetime.datetime.fromisoformat(admission["reservation"]["deadlineUTC"]).timestamp()
    deadline = min(args.worker_deadline, time.monotonic() + wall_deadline - time.time())
    deadline_check(deadline)
    own = Path(__file__).resolve()
    controller = INPUT / "controller/Tools/ManagedDocuments/ProductNative"
    require(own.parent == controller / "CompleteRunner" and
            sha(own, deadline) == admission["runnerSHA256"] and
            admission["producerCommit"] == PRODUCER_COMMIT and admission["nativeCommit"] == NATIVE_COMMIT
            and admission["sourceManifestSHA256"] == MANIFEST_SHA and admission["profileSHA256"] == PROFILE_SHA,
            "verification-worker-source-identity-changed")
    inputs_path = own.with_name("source-inputs-inventory-r4.json")
    require(sha(inputs_path, deadline) == admission["sourceInputsSHA256"], "worker-input-pin-changed")
    inputs = read_json(inputs_path)
    verify_tools(controller, inputs, deadline)
    source_locks(ROOT / "source", inputs, deadline)
    target = OUTPUT / (args.verification_role + "-verification.json")
    require(OUTPUT.resolve() == OUTPUT and OUTPUT.is_dir() and OUTPUT.stat().st_uid == 501
            and not target.exists(), "fresh-owned-verification-output-required")
    sys.path.insert(0, str(controller))
    packet = importlib.import_module("materialize_managed_complete")
    manifest = packet.load_manifest()
    proof = source_proof(packet, ROOT / "source", manifest)
    deadline_check(deadline)
    value = {"schema": "pinkha-managed-complete-read-only-verification-v1",
             "state": "PASS_FULL_ORIGINAL_VERIFICATION", "role": args.verification_role,
             "sourceManifestSHA256": MANIFEST_SHA, "nativeCommit": NATIVE_COMMIT,
             "sourceProof": proof, "sourceUnchanged": True,
             "producerInvocations": 0, "compilerInvocations": 0, "runtimeInvocations": 0}
    if args.verification_role == "before-source":
        value["preparedReuse"] = verify_prepared_reuse(admission, inputs, controller, deadline)
    if args.verification_role == "postflight":
        receipt = read_json(ROOT / "slices/simulator/evidence/receipt.json")
        value["artifact"] = checked_artifact(ROOT / "slices/simulator", receipt, deadline)
    source_locks(ROOT / "source", inputs, deadline)
    verify_tools(controller, inputs, deadline)
    deadline_check(deadline)
    write_json(target, value)
    deadline_check(deadline)
    print(json.dumps({"role": args.verification_role, "state": value["state"]}))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--admission", type=Path, required=True)
    parser.add_argument("--admission-sha256", required=True)
    parser.add_argument("--verification-role", choices=("before-source", "postflight"))
    parser.add_argument("--worker-deadline", type=float)
    args = parser.parse_args()
    if args.verification_role is not None:
        return verification_worker(args)
    require(args.worker_deadline is None, "worker-deadline-only-for-read-only-role")
    started = time.time()
    started_monotonic = time.monotonic()
    admission = read_json(args.admission, 128 * 1024)
    require(sha(args.admission) == args.admission_sha256, "root-admission-body-changed")
    require(admission.get("schema") == "pinkha-managed-complete-producer-admission-v1" and
            admission.get("state") == "ROOT_ADMITTED_SINGLE_INVOCATION",
            "fresh-explicit-root-admission-required")
    require(platform.system() == "Darwin" and platform.machine() == "arm64" and os.getuid() == 501,
            "actual-normal-m1-apple-silicon-required")
    require(admission["producerCommit"] == PRODUCER_COMMIT and admission["nativeCommit"] == NATIVE_COMMIT
            and admission["sourceManifestSHA256"] == MANIFEST_SHA and admission["profileSHA256"] == PROFILE_SHA
            and admission["slice"] == "simulator", "exact-producer-source-role-required")
    own = Path(__file__).resolve()
    require(sha(own) == admission["runnerSHA256"], "outer-controller-changed")
    inputs_path = own.with_name("source-inputs-inventory-r4.json")
    require(sha(inputs_path) == admission["sourceInputsSHA256"], "control-source-inputs-changed")
    inputs = read_json(inputs_path)
    guard_path = own.with_name("owned_producer_guard.py")
    require(sha(guard_path) == admission["guardSHA256"] == inputs["guardSHA256"], "original-guard-source-changed")
    reservation = admission["reservation"]
    wall_deadline = datetime.datetime.fromisoformat(reservation["deadlineUTC"]).timestamp()
    deadline = started_monotonic + wall_deadline - started
    work_tail_deadline = deadline - FINAL_RECEIPT_SECONDS
    require(isinstance(reservation["dispatchTimeoutSeconds"], int) and
            0 < reservation["dispatchTimeoutSeconds"] <= MAX_DISPATCH_SECONDS and
            0 < wall_deadline - started <= reservation["dispatchTimeoutSeconds"] and
            reservation["drainReserveSeconds"] == DRAIN_SECONDS,
            "admitted-deadline-must-fit-real-dispatch-route")
    require(reservation["incrementalDiskBytes"] == INCREMENT and reservation["systemMarginBytes"] == FLOOR
            and type(reservation["remainingPeerGrowthBytes"]) is int
            and reservation["remainingPeerGrowthBytes"] >= 0
            and reservation["memoryForecastBytes"] == MEMORY_FORECAST,
            "explicit-four-gib-own-four-gib-system-peer-and-memory-proposal-required")
    require(reservation["verificationMaximumSeconds"] == VERIFICATION_SECONDS and
            reservation["finalReceiptReserveSeconds"] == FINAL_RECEIPT_SECONDS,
            "shared-verification-and-final-receipt-budget-required")
    require(type(reservation["maximumOwnedRSSBytes"]) is int
            and reservation["maximumOwnedRSSBytes"] >= MEMORY_FORECAST,
            "separate-root-admitted-aggregate-rss-ceiling-required")
    require(type(admission["goJobs"]) is int and admission["goJobs"] == 1
            and type(reservation["maximumWorkSeconds"]) is int
            and 0 < reservation["maximumWorkSeconds"] <= MAX_DISPATCH_SECONDS - DRAIN_SECONDS,
            "bounded-original-go-jobs-and-work-required")
    require(admission["paths"] == {"input": str(INPUT), "root": str(ROOT), "output": str(OUTPUT),
            "goCache": str(GO_CACHE), "moduleCache": str(MODULE_CACHE)}, "closed-native-path-map-required")
    require(args.admission.resolve().is_relative_to(INPUT), "admission-must-be-owned-input")
    require(not os.path.lexists(OUTPUT) and not os.path.lexists(ROOT / "slices/simulator"),
            "fresh-r5-output-and-separately-qualified-absent-canonical-slice-required")
    for p in (INPUT, ROOT, ROOT / "source", GO_CACHE, MODULE_CACHE):
        require(p.is_dir() and p.resolve() == p and p.stat().st_uid == 501,
                "canonical-owned-input-root-or-cache-required")
    require((ROOT / "managed-preparation.json").is_file() and (ROOT / "tools").is_dir() and
            (ROOT / "workspace").is_dir() and (ROOT / "native-dependencies.tar.gz").is_file(),
            "existing-r4-preparation-required-before-bounded-worker-verification")
    for role in ("currentInventory", "sourceMaterialization", "cacheOwnership", "toolchain"):
        verify_pin(admission["proofs"][role], deadline)
    require(Path(admission["proofs"]["toolchain"]["path"]) == GO, "exact-original-go-executable")
    current = read_json(Path(admission["proofs"]["currentInventory"]["path"]))
    require(current.get("schema") == "pinkha-managed-complete-current-inventory-v1"
            and current.get("uid") == 501 and current.get("hostname") == platform.node()
            and current.get("sourceManifestSHA256") == MANIFEST_SHA
            and current.get("paths") == admission["paths"]
            and current.get("producerRootIdle") is True
            and current.get("remainingPeerGrowthBytes") == reservation["remainingPeerGrowthBytes"],
            "actual-root-inventory-scope-or-owner-mismatch")
    observed = datetime.datetime.fromisoformat(current["observedUTC"]).timestamp()
    require(observed <= started and started - observed <= 900,
            "root-current-inventory-requires-fresh-readback")
    materialization = read_json(Path(admission["proofs"]["sourceMaterialization"]["path"]))
    require(materialization.get("sourceCommit") == NATIVE_COMMIT and
            materialization.get("sourceManifestSHA256") == MANIFEST_SHA
            and materialization.get("appleRuntimeAcceptance") == "NOT_RUN",
            "actual-original-complete-materialization-required")
    cache = read_json(Path(admission["proofs"]["cacheOwnership"]["path"]))
    require(cache.get("state") == "ROOT_RECONCILED_EXCLUSIVE_MUTABLE_CACHE_USE"
            and cache.get("cachePaths") == [str(GO_CACHE), str(MODULE_CACHE)]
            and cache.get("deadlineUTC") == reservation["deadlineUTC"]
            and isinstance(cache.get("coordinationReference"), str) and cache["coordinationReference"],
            "actual-root-cache-ownership-reconciliation-required")
    lock_path = Path(cache["cooperatingOwnerLock"])
    require(lock_path.parent == BASE and lock_path.name == "managed-complete-go-cache.lock",
            "explicit-existing-cooperating-cache-lock-required")
    spec = importlib.util.spec_from_file_location("owned_complete_producer_guard", guard_path)
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    OUTPUT.mkdir(mode=0o700)
    result = {"schema": "pinkha-managed-complete-producer-result-v1",
        "status": "RUNNING", "startedUTC": utc(), "producerInvocations": 0,
        "verificationInvocations": 0, "sharedAbsoluteDeadlineMonotonic": deadline,
        "nativeCommit": NATIVE_COMMIT, "producerCommit": PRODUCER_COMMIT,
        "sourceManifestSHA256": MANIFEST_SHA, "profileSHA256": PROFILE_SHA,
        "admission": observed_pin(args.admission), "runnerSHA256": sha(own),
        "guardSHA256": sha(guard_path), "sourceInputsSHA256": sha(inputs_path),
        "goJobs": admission["goJobs"], "reservation": reservation,
        "memoryForecastIsNotMeasuredPeak": True, "runtimeAcceptance": "NOT_RUN",
        "UIKitAcceptance": "NOT_RUN", "productTestsInvoked": 0, "ownedDrainKnown": True,
        "resourceHandbackEligible": False}
    locks = []
    process = None
    stop = {"signal": None}
    saved = {}
    def receive(sig, frame):
        if stop["signal"] is None:
            stop["signal"] = sig
            signal.alarm(0)
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGALRM):
        saved[sig] = signal.signal(sig, receive)
    def write_result(value):
        write_json(OUTPUT / "result.json", value)
    try:
        write_result(result)
        for p, create in ((ROOT / "producer-simulator.lock", True), (lock_path, False)):
            locks.append(hold_lock(p, create))
        result["heldLocks"] = [w for _, w in locks]
        controller = INPUT / "controller/Tools/ManagedDocuments/ProductNative"
        verify_tools(controller, inputs, deadline)
        require(own.parent == controller / "CompleteRunner", "outer-controller-must-use-closed-producer-packet")
        require(sha(DEPENDENCIES, work_tail_deadline) == "a20d84bcffa31bab35909ad0555142ec5b1f54f07c1482fb023675ad81309159",
                "original-native-dependency-archive-changed")
        budget = guard.OwnedDiskBudget(reservation, OUTPUT,
            [ROOT, INPUT, OUTPUT, GO_CACHE, MODULE_CACHE], [ROOT, INPUT, OUTPUT],
            absolute_deadline=deadline)
        first = budget.observe("initial-whole-allocation", work_tail_deadline)
        result["initialBudget"] = first
        guard.require(first["state"] == "WITHIN_ADMITTED_BOUNDS", "initial-owned-budget-unavailable")
        require(first["freeDiskBytes"] >= FLOOR + reservation["remainingPeerGrowthBytes"] +
                max(0, INCREMENT - first["ownedGrowthBytes"]), "whole-remaining-allocation-does-not-fit")
        environment = {"HOME": "/Users/m1", "PATH": "/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin",
            "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1", "GOPROXY": "off",
            "GOSUMDB": "sum.golang.org", "GONOSUMDB": "", "GOPRIVATE": "",
            "GOTOOLCHAIN": "local", "GIT_OPTIONAL_LOCKS": "0",
            "DEVELOPER_DIR": "/Applications/Xcode.app/Contents/Developer"}
        def fence():
            deadline_check(work_tail_deadline)
            for fd, witness in locks:
                verify_lock(fd, witness)
            source_locks(ROOT / "source", inputs, work_tail_deadline)

        def launch_role(role, command, maximum, reserve):
            result["resourceHandbackEligible"] = False
            process, _, _ = guard.wait_owned_producer(
                command, controller, environment, OUTPUT / (role + ".log"), result, budget,
                maximum, reservation["maximumOwnedRSSBytes"], fence, write_result,
                stop=stop, role=role, absolute_deadline=deadline, work_reserve_seconds=reserve)
            # Always retain process/drain errors first. Log hashing may be
            # unavailable near the deadline and cannot erase that evidence.
            log = OUTPUT / (role + ".log")
            try:
                process["log"] = observed_pin(log, work_tail_deadline) if log.is_file() else None
            except BaseException as error:
                process["logPinUnavailable"] = {"type": type(error).__name__, "message": str(error)[:1200]}
                process["errors"].append({"stage": "log-pin", **process["logPinUnavailable"]})
            process_name = "owned-producer-process.json" if role == "producer" else role + "-process.json"
            proof = write_json(OUTPUT / process_name, process)
            result.setdefault("roleProcessReceipts", {})[role] = proof
            require(process["exitCode"] == 0 and not process["errors"] and not process["timedOut"]
                    and process["controllerSignal"] is None and stop["signal"] is None
                    and process["drain"]["ownedGroupAndObservedDescendantsGone"],
                    "owned-role-failed-or-bounded-drain-unresolved:" + role)
            return process

        def verify_role(role):
            reserve = DRAIN_SECONDS if role == "before-source" else guard.MAX_DRAIN_SECONDS + FINAL_RECEIPT_SECONDS
            worker_deadline = deadline - reserve
            deadline_check(worker_deadline)
            command = ["/opt/homebrew/bin/python3.12", str(own), "--admission", str(args.admission),
                       "--admission-sha256", args.admission_sha256,
                       "--verification-role", role, "--worker-deadline", repr(worker_deadline)]
            launch_role(role, command, VERIFICATION_SECONDS, reserve)
            p = OUTPUT / (role + "-verification.json")
            proof_pin = observed_pin(p, work_tail_deadline)
            value = read_json(p)
            require(value.get("schema") == "pinkha-managed-complete-read-only-verification-v1"
                    and value.get("state") == "PASS_FULL_ORIGINAL_VERIFICATION"
                    and value.get("role") == role and value.get("nativeCommit") == NATIVE_COMMIT
                    and value.get("sourceManifestSHA256") == MANIFEST_SHA
                    and value.get("sourceUnchanged") is True
                    and all(value.get(k) == 0 for k in ("producerInvocations", "compilerInvocations", "runtimeInvocations")),
                    "full-original-verification-worker-proof-required")
            result.setdefault("verificationReceipts", {})[role] = proof_pin
            return value

        before = verify_role("before-source")
        result["sourceBefore"] = before["sourceProof"]
        result["preparedReuse"] = before["preparedReuse"]
        argv = ["/opt/homebrew/bin/python3.12", str(controller / "build_managed_complete_apple.py"),
            "--root", str(ROOT), "--slice", "simulator", "--native-dependencies", str(DEPENDENCIES),
            "--controller-sha", PRODUCER_COMMIT, "--go-jobs", str(admission["goJobs"]),
            "--go-cache", str(GO_CACHE), "--module-cache", str(MODULE_CACHE)]
        result["command"] = argv
        result["environmentPolicy"] = "Closed original local-toolchain/checksum policy; no inherited credentials, configuration, token, or environment dump."
        process = launch_role("producer", argv, reservation["maximumWorkSeconds"], DRAIN_SECONDS)
        postflight = verify_role("postflight")
        result["sourceAfter"] = postflight["sourceProof"]
        result["sourceUnchanged"] = True
        result["artifact"] = postflight["artifact"]
        final = budget.observe("final-source-and-artifact-receipts", work_tail_deadline)
        result["finalBudget"] = final
        require(final["state"] == "WITHIN_ADMITTED_BOUNDS" and stop["signal"] is None,
                "postflight-resource-or-cancellation-refused")
        require(result["producerInvocations"] == 1 and result["verificationInvocations"] == 2
                and set(result["roleProcessReceipts"]) == {"before-source", "producer", "postflight"},
                "one-producer-and-two-read-only-verifications-required")
        result["resourceHandbackEligible"] = True
        result["status"] = "PASS_NATIVE_SLICE_BUILT_NOT_RUNTIME_ACCEPTED"
    except BaseException as error:
        result["status"] = "FAIL_RETAINED_NO_RETRY"
        result["failure"] = {"type": type(error).__name__, "message": str(error)[:1200]}
    finally:
        # Never restart the synchronous original full verifier during cleanup.
        # A failed/expired role retains its source/worker evidence as incomplete.
        if "sourceAfter" not in result:
            result["sourceUnchanged"] = None
            result["sourceAfterAttemptState"] = "NOT_VERIFIED_AFTER_FAILED_OR_INCOMPLETE_ROLE"
        try:
            for path, expected in ((own, admission["runnerSHA256"]),
                                   (guard_path, admission["guardSHA256"]),
                                   (inputs_path, admission["sourceInputsSHA256"])):
                require(sha(path, work_tail_deadline) == expected, "outer-control-source-changed")
            result["controlSourcesUnchanged"] = True
        except BaseException as error:
            result["controlSourcesUnchanged"] = None
            result["status"] = "FAIL_RETAINED_NO_RETRY"
            result["controlSourceFailure"] = {"type": type(error).__name__, "message": str(error)[:1200]}
        result["controllerSignal"] = stop["signal"]
        if stop["signal"] is not None:
            result["status"] = "FAIL_RETAINED_NO_RETRY"
        result["finishedUTC"] = utc()
        result["absoluteDeadlineRespected"] = time.monotonic() <= deadline
        if not result["absoluteDeadlineRespected"]:
            result["status"] = "FAIL_RETAINED_NO_RETRY"
        if result["status"] != "PASS_NATIVE_SLICE_BUILT_NOT_RUNTIME_ACCEPTED":
            result["resourceHandbackEligible"] = False
        try:
            write_result(result)
        except BaseException as error:
            # Do not let a receipt-bound or postflight error erase the terminal
            # failure or assert clean drain. Original producer evidence stays.
            fallback = {"schema": result["schema"], "status": "FAIL_TERMINAL_RECEIPT",
                "finishedUTC": utc(), "producerInvocations": result["producerInvocations"],
                "verificationInvocations": result["verificationInvocations"],
                "ownedDrainKnown": result.get("ownedDrainKnown", False),
                "remainingIdentityUnresolved": not result.get("ownedDrainKnown", False),
                "resourceHandbackEligible": False,
                "errorType": type(error).__name__, "runtimeAcceptance": "NOT_RUN"}
            result["status"] = fallback["status"]
            result["resourceHandbackEligible"] = False
            write_json(OUTPUT / "terminal-failure.json", fallback)
        finally:
            for fd, _ in reversed(locks):
                os.close(fd)
            for sig, handler in saved.items():
                signal.signal(sig, handler)
    print(json.dumps({"status": result["status"], "result": str(OUTPUT / "result.json"),
                      "producerInvocations": result["producerInvocations"],
                      "ownedDrainKnown": result["ownedDrainKnown"]}))
    return 0 if result["status"] == "PASS_NATIVE_SLICE_BUILT_NOT_RUNTIME_ACCEPTED" and stop["signal"] is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
