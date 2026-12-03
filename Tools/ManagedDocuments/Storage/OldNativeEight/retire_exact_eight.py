#!/usr/bin/env python3
"""Exact-eight old native retirement; source proposal, never self-admitting."""
from pathlib import Path
import argparse
import datetime
import fcntl
import hashlib
import importlib.util
import json
import os
import platform
import shutil
import signal
import stat
import sys
import time

sys.dont_write_bytecode = True
BASE = Path("/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor")
INPUT = BASE / "old-native-eight-retirement-input-r1"
OUTPUT = BASE / "old-native-eight-retirement-r1"
COLLECTOR_SHA256 = "2ec1467444473607d1a49dfa6ab5123a1fd6b14ccfb294201e5472c9dfef8883"
SPEC_SHA256 = "f19c06c0c034ac2edaee24743df5b6b9d7b95bd0a545434150c302e594758c17"
NATIVE_QUALIFICATION_SHA256 = "8dfc77cc479435d813cec6e9becc1d67ed64399ff240fad2c439bee5aa6ccd52"
GOOGLE_RESTORE_SHA256 = "5acd16889c96278efc25fad48c64e8e56d026d48bf5d49c019032acaa47b3a89"
MAX_SECONDS = 60
FINAL_SECONDS = 10
MAX_JSON = 4 * 1024 * 1024
STOP = {"signal": None}


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def check(deadline):
    require(STOP["signal"] is None and time.monotonic() < deadline,
            "retirement-cancelled-or-work-deadline")


def read_pinned(ref, deadline, fixed_hash=None):
    check(deadline)
    require(isinstance(ref, dict) and isinstance(ref.get("file"), str), "pinned-proof-required")
    p = INPUT / ref["file"]
    require(p.parent == INPUT and p.name == ref["file"] and p.resolve() == p and
            not p.is_symlink(), "proof-must-be-one-private-input-leaf")
    s = p.lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_uid == 501 and s.st_nlink == 1 and
            0 < s.st_size <= MAX_JSON and s.st_size == ref["bytes"], "bounded-owned-proof-required")
    b = p.read_bytes()
    h = hashlib.sha256(b).hexdigest()
    require(h == ref["sha256"] and (fixed_hash is None or h == fixed_hash),
            "proof-hash-mismatch:" + p.name)
    require((p.stat().st_dev, p.stat().st_ino, p.stat().st_size, p.stat().st_mtime_ns,
             p.stat().st_ctime_ns) == (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns),
            "proof-changed:" + p.name)
    check(deadline)
    return json.loads(b)


def save(name, value):
    b = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    require(len(b) <= MAX_JSON, "receipt-byte-bound")
    target = OUTPUT / name
    tmp = target.with_name(target.name + ".writing")
    fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(b)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, target)
    dfd = os.open(OUTPUT, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)
    return {"path": str(target), "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def no_retention_marker(path):
    for parent in (path, *path.parents):
        if parent == Path("/Users/m1"):
            break
        for name in (".storage-pin", ".storage-keep", ".storage-active"):
            require(not os.path.lexists(parent / name), "original-retention-marker-present")


def verify_recovery(admission, spec, deadline):
    native = read_pinned(admission["nativeQualification"], deadline, NATIVE_QUALIFICATION_SHA256)
    restored = read_pinned(admission["googleRestore"], deadline, GOOGLE_RESTORE_SHA256)
    current = read_pinned(admission["currentObservation"], deadline)
    metadata = read_pinned(admission["currentMetadataRecovery"], deadline)
    require(native["state"] == "QUALIFIED_ENCRYPTED_CUSTODY_AND_GOOGLE_RESTORE_ONLY" and
            native["nativeArchiveCount"] == 4 and native["nativeMemberCount"] == 50 and
            native["retirementAuthorized"] is False, "original-native-custody-required")
    require(restored["state"] == "PASS_EXACT_FOUR_FRAMEWORK_GOOGLE_RESTORE_ONLY" and
            restored["totalMembers"] == 50 and restored["allRecoveredFilesLinksModesSizesHashesMatched"] is True,
            "actual-original-google-restore-required")
    require(current["state"] == "PASS_CURRENT_METADATA_AND_NO_OBSERVED_HANDLES_ONLY" and
            current["collectorSHA256"] == COLLECTOR_SHA256 and current["sourceSpecSHA256"] == SPEC_SHA256 and
            current["observedNodeCount"] == 80 and current["noObservedHandles"] is True and
            current["retirementAuthorized"] is False, "complete-current-observation-required")
    require(metadata["schema"] == "pro02-exact-eight-current-metadata-recovery-v1" and
            metadata["state"] == "QUALIFIED_ENCRYPTED_METADATA_PUT_GET_AND_RESTORE" and
            metadata["inventorySHA256"] == admission["currentObservation"]["sha256"] and
            metadata["restoredInventorySHA256"] == admission["currentObservation"]["sha256"] and
            metadata["currentMetadataRestorationQualified"] is True and
            metadata["actualSymlinkMode"] == "0755", "qualified-current-metadata-recovery-required")
    put, get = metadata["putReceipt"], metadata["getReceipt"]
    require(put["status"] == "VERIFIED_OFFLOAD_OK" and get["status"] == "VERIFIED_RESTORE_OK" and
            put["remote"] == get["remote"] == metadata["encryptedRemote"] and
            put["sha256"] == get["sha256"] == metadata["archiveSHA256"] and
            put["bytes"] == get["bytes"] == metadata["archiveBytes"] and
            metadata["encryptedRemote"].startswith("dev_archive_crypt:evidence/PRO02/"),
            "actual-current-metadata-put-get-join-required")
    darwin = read_pinned(metadata["darwinRestore"], deadline)
    require(darwin["schema"] == "pro02-exact-eight-darwin-rolling-restore-result-v1" and
            darwin["state"] == "PASS_ALL_FOUR_ROLES_AND_CURRENT_METADATA_RESTORED" and
            darwin["inventorySHA256"] == admission["currentObservation"]["sha256"] and
            darwin["all80NodeMappingsMatched"] is True and darwin["originalInputsUnchanged"] is True and
            darwin["ownedTemporaryRootsDrained"] is True and
            darwin["actualProcessExitCode"] == 0 and
            0 < darwin["maxRollingAllocatedBytes"] <= 512 * 1024 * 1024,
            "actual-darwin-rolling-restore-required")
    expected = {c["role"]: c for c in spec["candidates"]}
    require(set(darwin["roles"]) == set(expected), "four-actual-darwin-role-results-required")
    require(set(expected) == {c["role"] for c in native["nativeArchives"]} ==
            {c["role"] for c in current["candidates"]}, "four-role-custody-mismatch")
    for item in native["nativeArchives"]:
        c = expected[item["role"]]
        p, g = item["originalPutProof"], item["originalGetProof"]
        require(p["status"] == "VERIFIED_OFFLOAD_OK" and g["status"] == "VERIFIED_RESTORE_OK" and
                p["remote"] == g["remote"] == item["encryptedRemote"] and
                p["sha256"] == g["sha256"] == c["archive"]["sha256"] and
                p["bytes"] == g["bytes"] == c["archive"]["bytes"], "original-native-put-get-mismatch")
    return native, current, metadata


def same_current(got, before):
    # Reads may update atime. Every retirement-relevant recorded field stays exact.
    ignored = {"atimeBeforeReadNS"}
    return {k: v for k, v in got.items() if k not in ignored} == {
        k: v for k, v in before.items() if k not in ignored}


def verify_targets(module, spec, observation, deadline, commands):
    old = {r["role"]: r for r in observation["candidates"]}
    snapshots, roots = [], []
    attrs = {"bytes": 0}
    for c in spec["candidates"]:
        archive, framework = Path(c["archive"]["path"]), Path(c["framework"]["path"])
        no_retention_marker(framework)
        no_retention_marker(archive)
        require(old[c["role"]]["frameworkRoot"] == str(framework), "framework-observation-path-mismatch")
        archive_row = module.node(archive, {**c["archive"], "kind": "file", "target": None}, deadline, attrs)
        require(same_current(archive_row, old[c["role"]]["archive"]), "archive-current-metadata-changed")
        snapshots.append(archive_row)
        for rel in module.members(framework, c["framework"]["entries"], deadline):
            path = framework if rel == "." else framework / rel
            row = module.node(path, c["framework"]["entries"][rel], deadline, attrs)
            require(same_current(row, old[c["role"]]["frameworkEntries"][rel]),
                    "framework-current-metadata-changed")
            snapshots.append(row)
        roots.append(framework)
    require(len(snapshots) == 80, "exact80-snapshot-required")
    paths = [r["path"] for r in snapshots]
    acl, acl_row = module.command(["/bin/ls", "-ldne", "--", *paths], deadline)
    commands.append(acl_row)
    old_acl = next(r for r in observation["commands"] if r["argv"][0] == "/bin/ls")
    require(acl.returncode == 0 and not acl.stderr and acl_row["stdoutSHA256"] == old_acl["stdoutSHA256"],
            "complete-current-acl-mismatch")
    opened, open_row = module.command(["/usr/sbin/lsof", "-nP", "-Fpcfn", "--", *paths], deadline)
    commands.append(open_row)
    require(opened.returncode == 1 and not opened.stdout and not opened.stderr,
            "active-handle-or-incomplete-current-handle-observation")
    for c in spec["candidates"]:
        module.members(Path(c["framework"]["path"]), c["framework"]["entries"], deadline)
    for row in snapshots:
        check(deadline)
        require(list(module.identity(Path(row["path"]).lstat())) == row["identity"],
                "target-changed-after-full-verification")
    return snapshots, roots


def unlink_one(module, row, deadline):
    check(deadline)
    path = Path(row["path"])
    parent = path.parent
    require(parent.resolve() == parent and not parent.is_symlink(), "canonical-parent-required")
    fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        observed = os.stat(path.name, dir_fd=fd, follow_symlinks=False)
        require(list(module.identity(observed)) == row["identity"],
                "leaf-identity-changed-immediately-before-unlink")
        os.unlink(path.name, dir_fd=fd)
        require(not os.path.lexists(path), "leaf-not-removed")
        os.fsync(fd)
    finally:
        os.close(fd)


def rmdir_one(module, row, deadline):
    check(deadline)
    path = Path(row["path"])
    require(path.parent.resolve() == path.parent and not path.parent.is_symlink(),
            "canonical-directory-parent-required")
    parent_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        now = os.stat(path.name, dir_fd=parent_fd, follow_symlinks=False)
        require(stat.S_ISDIR(now.st_mode) and (now.st_dev, now.st_ino, now.st_uid, now.st_gid,
                stat.S_IMODE(now.st_mode), now.st_flags) ==
                (row["device"], row["inode"], row["uid"], row["gid"], row["mode"], row["flags"]),
                "directory-identity-changed")
        require(module.birthtime_ns(path) == row["birthtimeNS"], "directory-birthtime-changed")
        # Only empty, exact inventoried directories can retire; no recursive delete.
        os.rmdir(path.name, dir_fd=parent_fd)
        require(not os.path.lexists(path), "directory-not-removed")
        os.fsync(parent_fd)
    finally:
        os.close(parent_fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply-exact-eight", action="store_true", required=True)
    parser.add_argument("--admission-sha256", required=True)
    args = parser.parse_args()
    started = time.monotonic()
    deadline = started + MAX_SECONDS
    work = deadline - FINAL_SECONDS
    require(platform.system() == "Darwin" and platform.machine() == "arm64" and
            os.getuid() == os.geteuid() == 501 and sys.flags.optimize == 0, "normal-original-m1-required")
    require(INPUT.is_dir() and INPUT.resolve() == INPUT and INPUT.stat().st_uid == 501 and
            stat.S_IMODE(INPUT.stat().st_mode) == 0o700, "private-original-input-required")
    require(BASE.resolve() == BASE and BASE.is_dir() and BASE.stat().st_uid == 501 and
            not os.path.lexists(OUTPUT), "fresh-exclusive-output-required")
    own = Path(__file__).resolve()
    admission_path = INPUT / "admission.json"
    admission = read_pinned({"file": "admission.json", "bytes": admission_path.stat().st_size,
                             "sha256": args.admission_sha256}, work)
    require(admission["schema"] == "pro02-exact-eight-old-native-retirement-admission-v1" and
            admission["decision"] == "ADMIT_EXACT_EIGHT_ONLY" and
            admission["controllerSHA256"] == hashlib.sha256(own.read_bytes()).hexdigest() and
            admission["collectorSHA256"] == COLLECTOR_SHA256 and admission["sourceSpecSHA256"] == SPEC_SHA256,
            "exact-root-admission-required")
    expiry_clock = time.monotonic()
    now = datetime.datetime.now(datetime.timezone.utc)
    issued = datetime.datetime.fromisoformat(admission["issuedUTC"])
    expires = datetime.datetime.fromisoformat(admission["expiresUTC"])
    require(issued.tzinfo is not None and expires.tzinfo is not None and
            0 <= (now - issued).total_seconds() <= 300 and now < expires and
            0 < (expires - issued).total_seconds() <= 600, "fresh-finite-root-release-required")
    deadline = min(deadline, expiry_clock + (expires - now).total_seconds())
    work = deadline - FINAL_SECONDS
    require(time.monotonic() < work, "release-expiry-insufficient-final-receipt-reserve")
    require(admission["ownerReleased"] is True and admission["retentionApproved"] is True and
            admission["noActiveLeaseOrWriter"] is True and admission["boundedCurrentReferencesReviewed"] is True and
            admission["retentionProtected"] is True, "actual-owner-reference-retention-release-required")
    require(len(admission["ownerTerminalProofs"]) == 4 and
            len({ref["role"] for ref in admission["ownerTerminalProofs"]}) == 4,
            "four-distinct-owner-proof-inputs-required")
    for ref in admission["ownerTerminalProofs"]:
        read_pinned(ref, work)
    review = read_pinned(admission["rootReview"], work)
    require(review["schema"] == "pro02-exact-eight-owner-retention-root-qualification-v1" and
            review["state"] == "QUALIFIED_EXACT_EIGHT_OWNER_REFERENCE_RETENTION_RELEASE" and
            review["sourceSpecSHA256"] == SPEC_SHA256 and
            review["collectorSHA256"] == COLLECTOR_SHA256 and
            review["controllerSHA256"] == admission["controllerSHA256"] and
            review["currentObservationSHA256"] == admission["currentObservation"]["sha256"] and
            review["currentMetadataRecoverySHA256"] == admission["currentMetadataRecovery"]["sha256"] and
            review["ownerTerminalProofSHA256"] ==
                {ref["role"]: ref["sha256"] for ref in admission["ownerTerminalProofs"]} and
            review["exactPaths"] == admission["exactPaths"], "exact-qualified-root-proof-join-required")
    helper = INPUT / "collect_current_metadata.py"
    spec_path = INPUT / "source-spec.json"
    require(hashlib.sha256(helper.read_bytes()).hexdigest() == COLLECTOR_SHA256 and
            hashlib.sha256(spec_path.read_bytes()).hexdigest() == SPEC_SHA256, "exact-read-only-helper-required")
    loader = importlib.util.spec_from_file_location("pro02_old_eight_read_only", helper)
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    module.STOP = STOP
    spec = json.loads(spec_path.read_bytes())
    native, observation, metadata = verify_recovery(admission, spec, work)
    require({ref["role"]: ref["sourceCommit"] for ref in admission["ownerTerminalProofs"]} ==
            {c["role"]: c["sourceCommit"] for c in spec["candidates"]}, "owner-source-role-mismatch")
    expected8 = sorted([c[k]["path"] for c in spec["candidates"] for k in ("archive", "framework")])
    require(sorted(admission["exactPaths"]) == expected8 and len(set(admission["exactPaths"])) == 8,
            "only-original-eight-can-be-admitted")
    OUTPUT.mkdir(mode=0o700)
    handlers = {}
    def receive(signum, frame):
        if STOP["signal"] is None:
            STOP["signal"] = signum
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGALRM):
        handlers[sig] = signal.signal(sig, receive)
    result = {"schema": "pro02-exact-eight-retirement-result-v1", "state": "RUNNING",
              "startedUTC": utc(), "admissionSHA256": args.admission_sha256,
              "controllerSHA256": hashlib.sha256(own.read_bytes()).hexdigest(),
              "sourceSpecSHA256": SPEC_SHA256, "commands": [], "deletedNodes": [],
              "retirementMap": None, "pendingNode": None, "freeBytesBefore": shutil.disk_usage(BASE).free,
              "physicalReclaimBytes": None, "optionalIntermediatePathsRetired": [],
              "currentSourceCacheProductChanges": 0, "archiveUploads": 0, "compilerInvocations": 0}
    lock_fd = None
    try:
        lock = module.MAINTENANCE_LOCK
        ls = lock.lstat()
        require(stat.S_ISREG(ls.st_mode) and ls.st_uid == 501 and ls.st_nlink == 1, "original-lock-required")
        lock_fd = os.open(lock, os.O_RDONLY | os.O_NOFOLLOW)
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require((os.fstat(lock_fd).st_dev, os.fstat(lock_fd).st_ino) == (ls.st_dev, ls.st_ino),
                "original-lock-replaced")
        result["maintenanceLock"] = {"path": str(lock), "mode": "EX", "device": ls.st_dev, "inode": ls.st_ino}
        snapshots, roots = verify_targets(module, spec, observation, work, result["commands"])
        protected = []
        for old in observation["protectedParentDependencyArchives"]:
            p = Path(old["path"])
            require(os.path.lexists(p) == old["exists"], "protected-parent-archive-presence-changed")
            if old["exists"]:
                s = p.lstat()
                require((s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns) ==
                        (old["device"], old["inode"], old["bytes"], old["mtimeNS"], old["ctimeNS"]) and
                        module.digest(p, work) == old["sha256"], "protected-parent-archive-changed")
                protected.append((p, module.identity(s), old["sha256"]))
        mapping = {"schema": "pro02-exact-eight-durable-recovery-map-v1", "state": "ALL_TARGETS_VERIFIED_BEFORE_FIRST_UNLINK",
                   "admissionSHA256": args.admission_sha256, "currentObservation": admission["currentObservation"],
                   "metadataRecovery": admission["currentMetadataRecovery"], "nativeQualification": admission["nativeQualification"],
                   "nativeRecovery": native["eightCandidateMacPaths"], "exact80Nodes": snapshots,
                   "retentionProtected": spec["retentionProtected"], "physicalReclaimClaim": None}
        result["retirementMap"] = save("retirement-map.json", mapping)
        save("result.json", result)
        files = [r for r in snapshots if r["kind"] != "directory"]
        directories = sorted((r for r in snapshots if r["kind"] == "directory"),
                             key=lambda r: len(Path(r["path"]).parts), reverse=True)
        for row in [*files, *directories]:
            check(work)
            result["pendingNode"] = {"path": row["path"], "device": row["device"], "inode": row["inode"],
                                     "kind": row["kind"], "intentUTC": utc()}
            save("result.json", result)
            if row["kind"] == "directory":
                rmdir_one(module, row, work)
            else:
                unlink_one(module, row, work)
            result["deletedNodes"].append(result["pendingNode"])
            result["pendingNode"] = None
            save("result.json", result)
        require(len(result["deletedNodes"]) == 80 and all(not os.path.lexists(p) for p in expected8),
                "exact-eight-retirement-incomplete")
        for p, before, h in protected:
            check(work)
            require(module.identity(p.lstat()) == before and module.digest(p, work) == h,
                    "protected-parent-archive-changed-after-retirement")
        result["state"] = "PASS_EXACT_EIGHT_RETIRED_WITH_QUALIFIED_RECOVERY"
    except BaseException as error:
        result["state"] = "FAIL_RETAINED_PARTIAL_RETIREMENT_NO_AUTOMATIC_RETRY"
        result["failure"] = {"type": type(error).__name__, "message": str(error)[:1000]}
    finally:
        if lock_fd is not None:
            os.close(lock_fd)
        result["finishedUTC"] = utc()
        result["seconds"] = time.monotonic() - started
        result["freeBytesAfter"] = shutil.disk_usage(BASE).free
        result["observedFilesystemFreeDeltaBytes"] = result["freeBytesAfter"] - result["freeBytesBefore"]
        result["controllerSignal"] = STOP["signal"]
        if STOP["signal"] is not None or time.monotonic() >= deadline:
            result["state"] = "FAIL_RETAINED_PARTIAL_RETIREMENT_NO_AUTOMATIC_RETRY"
        pin = save("result.json", result)
        if STOP["signal"] is not None and result["state"].startswith("PASS_"):
            result["state"] = "FAIL_RETAINED_PARTIAL_RETIREMENT_NO_AUTOMATIC_RETRY"
            result["controllerSignal"] = STOP["signal"]
            pin = save("result.json", result)
        for sig, handler in handlers.items():
            signal.signal(sig, handler)
    print(json.dumps({"state": result["state"], "result": pin, "deletedNodes": len(result["deletedNodes"]),
                      "observedFilesystemFreeDeltaBytes": result["observedFilesystemFreeDeltaBytes"],
                      "physicalReclaimBytes": None}))
    return 0 if result["state"].startswith("PASS_") and STOP["signal"] is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
