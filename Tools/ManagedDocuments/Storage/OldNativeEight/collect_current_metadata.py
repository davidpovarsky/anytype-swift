#!/usr/bin/env python3
"""Read-only exact-eight old native artifact metadata and handle observation.

Source-only preparation. No deletion, rename, restore, upload, build or admission.
Only the fresh private output directory is created when root later invokes it.
"""
from pathlib import Path
import argparse
import base64
import ctypes
import datetime
import fcntl
import hashlib
import json
import os
import platform
import re
import shutil
import signal
import stat
import struct
import subprocess
import sys
import time

sys.dont_write_bytecode = True
SPEC_SHA256 = "f19c06c0c034ac2edaee24743df5b6b9d7b95bd0a545434150c302e594758c17"
BASE = Path("/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor")
OUTPUT = BASE / "old-native-eight-current-inventory-r2"
MAINTENANCE_LOCK = Path("/Users/m1/caches/.scaleway-cache-maintenance.lock")
TOTAL_SECONDS = 60
FINAL_SECONDS = 10
MAX_JSON = 4 * 1024 * 1024
MAX_XATTR_BYTES = 512 * 1024
STOP = {"signal": None}


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def budget(deadline):
    require(STOP["signal"] is None, "observation-cancelled")
    require(time.monotonic() < deadline, "observation-deadline-exhausted")


def digest(path, deadline):
    h = hashlib.sha256()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        for b in iter(lambda: stream.read(1 << 20), b""):
            budget(deadline)
            h.update(b)
    budget(deadline)
    return h.hexdigest()


def birthtime_ns(path):
    # Installed sys/attr.h: bitmapcount5, ATTR_CMN_CRTIME0x200, FSOPT_NOFOLLOW1.
    # getattrlist packs its length word and timespec on four-byte boundaries.
    library = ctypes.CDLL('/usr/lib/libSystem.B.dylib', use_errno=True)
    getattrs = library.getattrlist
    getattrs.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p,
                        ctypes.c_size_t, ctypes.c_ulong]
    getattrs.restype = ctypes.c_int
    attributes = ctypes.create_string_buffer(struct.pack('=HHIIIII', 5, 0, 0x200, 0, 0, 0, 0))
    result = ctypes.create_string_buffer(20)
    rc = getattrs(os.fsencode(path), attributes, result, 20, 1)
    assert rc == 0, ('creation timespec unavailable', ctypes.get_errno())
    assert struct.unpack_from('=I', result.raw, 0)[0] == 20
    seconds, nanoseconds = struct.unpack_from('=qq', result.raw, 4)
    assert 0 <= nanoseconds < 1000000000
    return seconds * 1000000000 + nanoseconds


def identity(s):
    return (s.st_dev, s.st_ino, s.st_uid, s.st_gid, s.st_mode, s.st_nlink,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_flags)


def read_xattrs(path, deadline, xattr_budget):
    # Exact installed Darwin sys/xattr.h: ssize_t, position uint32, NOFOLLOW 1.
    # This is a read-only libc API; Python os xattr functions are absent here.
    library = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
    listing = library.listxattr
    listing.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
    listing.restype = ctypes.c_ssize_t
    reading = library.getxattr
    reading.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p,
                        ctypes.c_size_t, ctypes.c_uint32, ctypes.c_int]
    reading.restype = ctypes.c_ssize_t
    encoded = os.fsencode(path)
    budget(deadline)
    size = listing(encoded, None, 0, 1)
    require(0 <= size <= 32 * 128, "xattr-name-list-unavailable-or-bound:" + str(ctypes.get_errno()))
    if size == 0:
        budget(deadline)
        return {}
    names_buffer = ctypes.create_string_buffer(size)
    budget(deadline)
    got = listing(encoded, names_buffer, size, 1)
    require(got == size, "xattr-name-list-changed-or-unavailable:" + str(ctypes.get_errno()))
    raw = names_buffer.raw
    require(raw.endswith(b"\0"), "xattr-name-list-terminator")
    names = raw[:-1].split(b"\0")
    require(len(names) <= 32 and len(set(names)) == len(names) and
            all(0 < len(name) <= 127 for name in names), "xattr-name-count-or-length")
    attrs = {}
    for name in sorted(names):
        budget(deadline)
        value_size = reading(encoded, name, None, 0, 0, 1)
        require(0 <= value_size <= 65536, "xattr-value-unavailable-or-bound:" + str(ctypes.get_errno()))
        xattr_budget["bytes"] += value_size
        require(xattr_budget["bytes"] <= MAX_XATTR_BYTES, "xattr-total-byte-bound")
        value_buffer = ctypes.create_string_buffer(max(1, value_size))
        budget(deadline)
        value_got = reading(encoded, name, value_buffer, value_size, 0, 1)
        require(value_got == value_size, "xattr-value-changed-or-unavailable:" + str(ctypes.get_errno()))
        value = value_buffer.raw[:value_size]
        attrs[os.fsdecode(name)] = {"nameBytesBase64": base64.b64encode(name).decode("ascii"),
                                   "bytes": len(value), "sha256": hashlib.sha256(value).hexdigest(),
                                   "base64": base64.b64encode(value).decode("ascii")}
    budget(deadline)
    return attrs


def node(path, expected, deadline, xattr_budget):
    budget(deadline)
    before = path.lstat()
    kind = "symlink" if stat.S_ISLNK(before.st_mode) else "directory" if stat.S_ISDIR(before.st_mode) else "file" if stat.S_ISREG(before.st_mode) else "unsupported"
    require(kind == expected["kind"] and before.st_uid == 501, "node-kind-or-owner:" + str(path))
    require(kind == "directory" or before.st_nlink == 1, "independent-file-or-link-required:" + str(path))
    require(kind == "symlink" or path.resolve() == path, "canonical-node-required:" + str(path))
    content_hash, target = None, None
    if kind == "file":
        content_hash = digest(path, deadline)
    elif kind == "symlink":
        target = os.readlink(path)
        content_hash = hashlib.sha256(os.fsencode(target)).hexdigest()
    if kind != "directory":
        require(before.st_size == expected["bytes"] and content_hash == expected["sha256"],
                "original-member-size-or-hash-changed:" + str(path))
        expected_mode = expected.get("observedMode") if kind == "symlink" else expected.get("mode")
        if expected_mode is not None:
            require(stat.S_IMODE(before.st_mode) == expected_mode, "current-member-mode-changed:" + str(path))
        if kind == "symlink":
            require(before.st_gid == expected["observedGID"], "current-link-group-changed:" + str(path))
        require(target == expected.get("target"), "original-relative-link-changed:" + str(path))
    attrs = read_xattrs(path, deadline, xattr_budget)
    birth = birthtime_ns(path)
    after = path.lstat()
    require(identity(before) == identity(after), "node-changed-during-observation:" + str(path))
    return {"path": str(path), "kind": kind, "device": before.st_dev, "inode": before.st_ino,
            "uid": before.st_uid, "gid": before.st_gid, "mode": stat.S_IMODE(before.st_mode),
            "archiveSerializedMode": expected.get("mode"),
            "nlink": before.st_nlink, "bytes": before.st_size, "allocatedBytes": before.st_blocks * 512,
            "mtimeNS": before.st_mtime_ns, "ctimeNS": before.st_ctime_ns, "birthtimeNS": birth,
            "atimeBeforeReadNS": before.st_atime_ns, "flags": before.st_flags,
            "sha256": content_hash, "linkTarget": target, "xattrs": attrs,
            "identity": list(identity(before))}


def members(root, expected, deadline):
    require(root.resolve() == root and not root.is_symlink() and root.is_dir(),
            "canonical-framework-directory-required")
    found = {"."}
    pending = [root]
    while pending:
        budget(deadline)
        directory = pending.pop()
        for entry in os.scandir(directory):
            budget(deadline)
            path = Path(entry.path)
            relative = str(path.relative_to(root))
            require(relative not in found and len(found) < 32 and relative in expected,
                    "extra-or-excess-framework-member:" + relative)
            found.add(relative)
            if entry.is_dir(follow_symlinks=False):
                pending.append(path)
    require(found == set(expected), "missing-framework-member")
    return sorted(found)


def command(argv, deadline, maximum=8):
    budget(deadline)
    seconds = min(maximum, deadline - time.monotonic())
    require(seconds > 0, "command-time-unavailable")
    began = time.monotonic()
    result = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            timeout=seconds, check=False,
                            env={"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C",
                                 "HOME": "/Users/m1"})
    require(len(result.stdout) <= 128 * 1024 and len(result.stderr) <= 16 * 1024,
            "metadata-command-output-bound")
    row = {"argv": argv, "exitCode": result.returncode, "seconds": time.monotonic() - began,
           "stdoutBase64": base64.b64encode(result.stdout).decode("ascii"),
           "stderrBase64": base64.b64encode(result.stderr).decode("ascii"),
           "stdoutSHA256": hashlib.sha256(result.stdout).hexdigest(),
           "stderrSHA256": hashlib.sha256(result.stderr).hexdigest()}
    budget(deadline)
    return result, row


def write_result(value):
    payload = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    require(len(payload) <= MAX_JSON, "inventory-json-bound")
    tmp = OUTPUT / "inventory.json.writing"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, OUTPUT / "inventory.json")
    return {"path": str(OUTPUT / "inventory.json"), "bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observe-exact-eight", action="store_true", required=True)
    parser.parse_args()
    started = time.monotonic()
    deadline, work_deadline = started + TOTAL_SECONDS, started + TOTAL_SECONDS - FINAL_SECONDS
    require(platform.system() == "Darwin" and platform.machine() == "arm64" and
            os.getuid() == os.geteuid() == 501 and sys.flags.optimize == 0,
            "normal-m1-original-darwin-required")
    own = Path(__file__).resolve()
    spec_path = own.with_name("source-spec.json")
    require(spec_path.is_file() and not spec_path.is_symlink() and spec_path.stat().st_size <= 256 * 1024,
            "bounded-exact-source-spec-required")
    raw = spec_path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SPEC_SHA256, "source-spec-hash-mismatch")
    spec = json.loads(raw)
    require(spec["schema"] == "pro02-exact-eight-old-native-observation-source-v1" and
            len(spec["candidates"]) == 4 and spec["expectedPathCount"] == 8 and spec["expectedNodeCount"] == 80,
            "exact-eight-source-scope-required")
    require(BASE.is_dir() and BASE.resolve() == BASE and BASE.stat().st_uid == 501 and
            not os.path.lexists(OUTPUT), "fresh-private-evidence-path-required")
    budget(work_deadline)
    OUTPUT.mkdir(mode=0o700)
    saved = {}
    def receive(signum, frame):
        if STOP["signal"] is None:
            STOP["signal"] = signum
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGALRM):
        saved[sig] = signal.signal(sig, receive)
    fd = None
    result = {"schema": "pro02-exact-eight-old-native-current-metadata-v1", "state": "RUNNING",
              "startedUTC": utc(), "collectorSHA256": hashlib.sha256(own.read_bytes()).hexdigest(),
              "sourceSpecSHA256": SPEC_SHA256, "uid": os.getuid(), "hostname": platform.node(),
              "candidates": [], "protectedParentDependencyArchives": [], "commands": [],
              "currentMacOwnerReleaseQualified": False, "currentReferenceOrRetentionQualified": False,
              "metadataRecoveryQualified": False, "retirementAuthorized": False,
              "handleVisibility": "Normal-m1 lsof over all 80 exact nodes; no global process or lease release inferred.",
              "deletedPaths": [], "renamedPaths": [], "uploadedObjects": [],
              "compilerInvocations": 0, "runtimeInvocations": 0,
              "freeBytesBefore": shutil.disk_usage(BASE).free}
    snapshots = []
    try:
        lock_stat = MAINTENANCE_LOCK.lstat()
        require(stat.S_ISREG(lock_stat.st_mode) and lock_stat.st_uid == 501 and lock_stat.st_nlink == 1,
                "existing-owned-maintenance-lock-required")
        fd = os.open(MAINTENANCE_LOCK, os.O_RDONLY | os.O_NOFOLLOW)
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        require((os.fstat(fd).st_dev, os.fstat(fd).st_ino) == (lock_stat.st_dev, lock_stat.st_ino),
                "maintenance-lock-identity-changed")
        result["maintenanceLock"] = {"path": str(MAINTENANCE_LOCK), "mode": "SH",
                                     "device": lock_stat.st_dev, "inode": lock_stat.st_ino}
        xattrs = {"bytes": 0}
        for candidate in spec["candidates"]:
            archive, framework = Path(candidate["archive"]["path"]), Path(candidate["framework"]["path"])
            require(archive.parent == framework.parent and archive.name == "Lib.xcframework.zip" and
                    framework.name == "Lib.xcframework", "closed-sibling-candidate-paths")
            row = {"role": candidate["role"], "archive": node(archive, {**candidate["archive"], "kind": "file", "target": None}, work_deadline, xattrs),
                   "frameworkRoot": str(framework), "frameworkEntries": {}}
            result["candidates"].append(row)
            snapshots.append(row["archive"])
            for relative in members(framework, candidate["framework"]["entries"], work_deadline):
                path = framework if relative == "." else framework / relative
                item = node(path, candidate["framework"]["entries"][relative], work_deadline, xattrs)
                if item["kind"] == "symlink":
                    require(not Path(item["linkTarget"]).is_absolute() and path.resolve().is_relative_to(framework),
                            "original-link-must-resolve-inside-framework")
                row["frameworkEntries"][relative] = item
                snapshots.append(item)
            parent_archive = framework.parents[2] / "native-dependencies.tar.gz"
            protected = {"path": str(parent_archive), "exists": os.path.lexists(parent_archive)}
            if protected["exists"]:
                st = parent_archive.lstat()
                require(stat.S_ISREG(st.st_mode) and st.st_uid == 501 and st.st_nlink == 1 and
                        parent_archive.resolve() == parent_archive, "protected-archive-identity-unavailable")
                protected.update(bytes=st.st_size, sha256=digest(parent_archive, work_deadline),
                                 device=st.st_dev, inode=st.st_ino, mode=stat.S_IMODE(st.st_mode),
                                 uid=st.st_uid, gid=st.st_gid, nlink=st.st_nlink,
                                 mtimeNS=st.st_mtime_ns, ctimeNS=st.st_ctime_ns)
                require(identity(parent_archive.lstat()) == identity(st), "protected-archive-changed")
            result["protectedParentDependencyArchives"].append(protected)
        require(len(snapshots) == 80, "exact-current-node-count")
        result["observedNodeCount"] = len(snapshots)
        result["xattrValueBytes"] = xattrs["bytes"]
        paths = [r["path"] for r in snapshots]
        acl, acl_row = command(["/bin/ls", "-ldne", "--", *paths], work_deadline)
        result["commands"].append(acl_row)
        require(acl.returncode == 0 and not acl.stderr, "complete-acl-observation-unavailable")
        result["aclEntryLines"] = sum(bool(re.match(rb"^\s*[0-9]+:", line)) for line in acl.stdout.splitlines())
        opened, open_row = command(["/usr/sbin/lsof", "-nP", "-Fpcfn", "--", *paths], work_deadline)
        result["commands"].append(open_row)
        result["noObservedHandles"] = opened.returncode == 1 and not opened.stdout and not opened.stderr
        require(result["noObservedHandles"], "target-handles-observed-or-handle-census-incomplete")
        for candidate in spec["candidates"]:
            members(Path(candidate["framework"]["path"]), candidate["framework"]["entries"], work_deadline)
        for row in snapshots:
            budget(work_deadline)
            require(list(identity(Path(row["path"]).lstat())) == row["identity"],
                    "current-node-identity-changed-before-finalization")
        now = MAINTENANCE_LOCK.lstat()
        require((now.st_dev, now.st_ino) == (lock_stat.st_dev, lock_stat.st_ino),
                "maintenance-lock-path-replaced")
        result["allOriginalFileLinkBodiesMatched"] = True
        result["allOriginalRegularFileModesMatched"] = True
        result["allCurrentSymlinkModesMatched"] = True
        result["symlinkArchiveModesAreSerializationOnly"] = True
        result["allEightCurrentMembershipsMatched"] = True
        result["state"] = "PASS_CURRENT_METADATA_AND_NO_OBSERVED_HANDLES_ONLY"
    except BaseException as error:
        result["state"] = "FAIL_RETAINED_OBSERVATION_ONLY"
        result["failure"] = {"type": type(error).__name__, "message": str(error)[:1000]}
    finally:
        if fd is not None:
            os.close(fd)
        result["finishedUTC"] = utc()
        result["seconds"] = time.monotonic() - started
        result["freeBytesAfter"] = shutil.disk_usage(BASE).free
        result["observedNetFreeDeltaBytes"] = result["freeBytesAfter"] - result["freeBytesBefore"]
        result["reclaimedBytes"] = None
        result["controllerSignal"] = STOP["signal"]
        if STOP["signal"] is not None or time.monotonic() > deadline:
            result["state"] = "FAIL_RETAINED_OBSERVATION_ONLY"
        pin = write_result(result)
        if STOP["signal"] is not None and result["state"].startswith("PASS_"):
            result["state"] = "FAIL_RETAINED_OBSERVATION_ONLY"
            result["controllerSignal"] = STOP["signal"]
            pin = write_result(result)
        for sig, handler in saved.items():
            signal.signal(sig, handler)
    print(json.dumps({"state": result["state"], "result": pin,
                      "observedNodeCount": result.get("observedNodeCount"),
                      "retirementAuthorized": False}))
    return 0 if result["state"] == "PASS_CURRENT_METADATA_AND_NO_OBSERVED_HANDLES_ONLY" and STOP["signal"] is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
