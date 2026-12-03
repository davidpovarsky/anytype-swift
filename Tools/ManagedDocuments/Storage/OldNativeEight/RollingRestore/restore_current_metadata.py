#!/usr/bin/env python3
"""Restore the closed old-native eight-path snapshot in four fresh rolling roles.

This control never removes or changes an original input. Only a fully verified
fresh role may be removed. Actual terminal qualification and original retirement
are separate root decisions. No controller retry or archive upload is provided.
"""
from pathlib import Path
import argparse
import base64
import ctypes
import datetime
import fcntl
import hashlib
import importlib.util
import io
import json
import os
import platform
import re
import shutil
import signal
import stat
import struct
import sys
import time
import zipfile

sys.dont_write_bytecode = True
BASE = Path("/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor")
INPUT = BASE / "old-native-eight-rolling-restore-input-r1"
OUTPUT = BASE / "old-native-eight-rolling-restore-r1"
ROLLING = OUTPUT / "rolling"
COLLECTOR_SHA256 = "2ec1467444473607d1a49dfa6ab5123a1fd6b14ccfb294201e5472c9dfef8883"
SPEC_SHA256 = "f19c06c0c034ac2edaee24743df5b6b9d7b95bd0a545434150c302e594758c17"
INVENTORY_SHA256 = "36d995729cc3805a847e125341d511a5f54ba9231f6170598fd111e668233f60"
COMPANION_SHA256 = "85e5f871a89dced4b0ad7c9554504cccd9c5497e3fa4da9e06b4e2c6dd307b13"
CONTENT_SHA256 = "434fdbdae962907961b23d71188dd2e399abffea97d77076bc72a70043648489"
NATIVE_QUALIFICATION_SHA256 = "8dfc77cc479435d813cec6e9becc1d67ed64399ff240fad2c439bee5aa6ccd52"
GOOGLE_RESTORE_SHA256 = "5acd16889c96278efc25fad48c64e8e56d026d48bf5d49c019032acaa47b3a89"
COMPANION_REMOTE = "dev_archive_crypt:evidence/PRO02/current-darwin-metadata-20261203-r1-36d99572/pro02-eight-current-darwin-metadata.zip"
TOTAL_SECONDS = 180
FINAL_SECONDS = 20
ROLE_SECONDS = 40
PAYLOAD_CAP = 512 * 1024 * 1024
EVIDENCE_CAP = 16 * 1024 * 1024
OS_FLOOR = 4 * 1024 * 1024 * 1024
MAX_JSON = 4 * 1024 * 1024
STOP = {"signal": None}
CREATED = {}
ORIGINAL_PATHS = set()
WORK_DEADLINE = None
HELPER = None


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def budget(deadline=None):
    limit = WORK_DEADLINE if deadline is None else min(WORK_DEADLINE, deadline)
    require(STOP["signal"] is None and time.monotonic() < limit, "restore-cancelled-or-deadline")


def read_ref(ref, deadline, expected_sha=None):
    budget(deadline)
    require(isinstance(ref, dict) and isinstance(ref.get("file"), str), "exact-proof-reference-required")
    path = INPUT / ref["file"]
    require(path.parent == INPUT and path.name == ref["file"] and path.resolve() == path,
            "one-canonical-private-input-leaf-required")
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_uid == 501 and before.st_nlink == 1 and
            type(ref["bytes"]) is int and 0 < ref["bytes"] <= MAX_JSON and before.st_size == ref["bytes"],
            "bounded-owned-proof-file-required")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        require((os.fstat(stream.fileno()).st_dev, os.fstat(stream.fileno()).st_ino) ==
                (before.st_dev, before.st_ino), "proof-open-identity-changed")
        body = stream.read(MAX_JSON + 1)
    after = path.lstat()
    require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) ==
            (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns),
            "proof-changed-during-read")
    digest = hashlib.sha256(body).hexdigest()
    require(len(body) == ref["bytes"] and digest == ref["sha256"] and
            (expected_sha is None or digest == expected_sha), "proof-hash-or-size-mismatch")
    budget(deadline)
    return body


def save(name, value):
    require(Path(name).name == name and name.endswith(".json"), "one-evidence-leaf-required")
    body = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    require(len(body) <= MAX_JSON, "bounded-receipt-required")
    path = OUTPUT / name
    temporary = OUTPUT / (name + ".writing")
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(body)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)
    return {"path": str(path), "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def own_identity(path):
    before = path.lstat()
    require(str(path) not in ORIGINAL_PATHS and path != ROLLING and ROLLING in path.parents and
            path in CREATED and (before.st_dev, before.st_ino) == CREATED[path] and
            before.st_uid == 501 and before.st_gid == 20 and before.st_flags == 0,
            "only-exact-fresh-owned-node-may-change")
    parent = path.parent
    while parent != OUTPUT:
        s = parent.lstat()
        require(parent in CREATED and (s.st_dev, s.st_ino) == CREATED[parent] and
                stat.S_ISDIR(s.st_mode) and s.st_uid == 501 and s.st_gid == 20,
                "fresh-owned-parent-changed")
        parent = parent.parent
    return before


def remember(path):
    require(path not in CREATED and str(path) not in ORIGINAL_PATHS and
            (path == ROLLING or ROLLING in path.parents), "fresh-node-only")
    s = path.lstat()
    require(s.st_uid == 501 and s.st_gid == 20 and s.st_flags == 0 and
            (stat.S_ISDIR(s.st_mode) or s.st_nlink == 1), "fresh-owner-flags-or-hardlink-mismatch")
    CREATED[path] = (s.st_dev, s.st_ino)


def resource_sample(result, peer_bytes, deadline):
    budget(deadline)
    payload = evidence = 0
    pending = [OUTPUT]
    count = 0
    while pending:
        budget(deadline)
        path = pending.pop()
        s = path.lstat()
        count += 1
        require(count <= 128 and s.st_uid == 501, "owned-resource-membership-bound")
        if path == ROLLING or ROLLING in path.parents:
            require(path in CREATED and (s.st_dev, s.st_ino) == CREATED[path], "unowned-rolling-resource")
            payload += s.st_blocks * 512
        else:
            evidence += s.st_blocks * 512
        if stat.S_ISDIR(s.st_mode):
            pending.extend(Path(e.path) for e in os.scandir(path))
    free = shutil.disk_usage(BASE).free
    required = OS_FLOOR + peer_bytes + max(0, PAYLOAD_CAP - payload) + max(0, EVIDENCE_CAP - evidence)
    result["maxRollingAllocatedBytes"] = max(result["maxRollingAllocatedBytes"], payload)
    result["maxEvidenceAllocatedBytes"] = max(result["maxEvidenceAllocatedBytes"], evidence)
    result["lastResources"] = {"atUTC": utc(), "payloadAllocatedBytes": payload,
                               "evidenceAllocatedBytes": evidence, "freeBytes": free,
                               "requiredFreeBytes": required, "peerRemainingGrowthBytes": peer_bytes}
    require(payload <= PAYLOAD_CAP and evidence <= EVIDENCE_CAP and free >= required,
            "rolling-payload-evidence-or-free-capacity-refusal")
    budget(deadline)


def require_empty_acl(command_row, rows):
    require(command_row["exitCode"] == 0 and not base64.b64decode(command_row["stderrBase64"], validate=True),
            "raw-acl-command-refused")
    raw = base64.b64decode(command_row["stdoutBase64"], validate=True)
    require(hashlib.sha256(raw).hexdigest() == command_row["stdoutSHA256"], "raw-acl-output-hash-mismatch")
    lines = raw.decode("utf-8", "strict").splitlines()
    require(len(lines) == len(rows) and not any(re.match(r"\s*\d+:", line) for line in lines),
            "actual-acl-entry-or-row-count-mismatch")
    expected = {}
    for row in rows:
        tail = row["path"] + (" -> " + row["linkTarget"] if row["kind"] == "symlink" else "")
        expected[tail] = row
    require(len(expected) == len(rows), "unique-acl-node-paths-required")
    seen = set()
    bits = {"file": stat.S_IFREG, "directory": stat.S_IFDIR, "symlink": stat.S_IFLNK}
    for line in lines:
        fields = line.split(None, 8)
        require(len(fields) == 9 and fields[8] in expected and fields[8] not in seen,
                "unmatched-raw-acl-node")
        row = expected[fields[8]]
        require(fields[0] == stat.filemode(bits[row["kind"]] | row["mode"]) and
                [int(fields[i]) for i in (1, 2, 3, 4)] ==
                [row["nlink"], row["uid"], row["gid"], row["bytes"]], "raw-acl-metadata-mismatch")
        seen.add(fields[8])
    require(seen == set(expected), "incomplete-raw-acl-readback")


def rows_for(current):
    return [current["archive"], *current["frameworkEntries"].values()]


def verify_inputs(admission, deadline):
    inventory_bytes = read_ref(admission["currentObservation"], deadline, INVENTORY_SHA256)
    inventory = json.loads(inventory_bytes)
    archive = read_ref(admission["metadataArchive"], deadline, COMPANION_SHA256)
    require(len(archive) == 44674, "exact-current-metadata-archive-required")
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        infos = z.infolist()
        require(len(infos) == len({i.filename for i in infos}) == 16 and
                sum(i.file_size for i in infos) == 240928 and z.testzip() is None,
                "exact-companion-members-and-crc-required")
        require(z.read("originals/r2-inventory.json") == inventory_bytes, "recovered-inventory-not-original")
        content_bytes = z.read("content-proof.json")
        spec_bytes = z.read("source/source-spec.json")
        native_bytes = z.read("recovery/encrypted-custody-qualification.json")
        require(hashlib.sha256(content_bytes).hexdigest() == CONTENT_SHA256 and
                hashlib.sha256(spec_bytes).hexdigest() == SPEC_SHA256 and
                hashlib.sha256(native_bytes).hexdigest() == NATIVE_QUALIFICATION_SHA256 and
                hashlib.sha256(z.read("source/collect_current_metadata.py")).hexdigest() == COLLECTOR_SHA256,
                "original-companion-source-and-custody-required")
    content, spec, native = json.loads(content_bytes), json.loads(spec_bytes), json.loads(native_bytes)
    put = json.loads(read_ref(admission["metadataPutReceipt"], deadline))
    get = json.loads(read_ref(admission["metadataGetReceipt"], deadline))
    require(put["status"] == "VERIFIED_OFFLOAD_OK" and get["status"] == "VERIFIED_RESTORE_OK" and
            put["remote"] == get["remote"] == COMPANION_REMOTE and
            put["sha256"] == get["sha256"] == COMPANION_SHA256 and put["bytes"] == get["bytes"] == 44674,
            "actual-current-metadata-encrypted-put-get-required")
    restored = json.loads(read_ref(admission["googleRestore"], deadline, GOOGLE_RESTORE_SHA256))
    require(restored["state"] == "PASS_EXACT_FOUR_FRAMEWORK_GOOGLE_RESTORE_ONLY" and
            restored["totalMembers"] == 50 and restored["allRecoveredFilesLinksModesSizesHashesMatched"] is True and
            native["state"] == "QUALIFIED_ENCRYPTED_CUSTODY_AND_GOOGLE_RESTORE_ONLY" and
            native["nativeArchiveCount"] == 4 and native["nativeMemberCount"] == 50,
            "original-closed-native-custody-and-google-restore-required")
    require(inventory["state"] == "PASS_CURRENT_METADATA_AND_NO_OBSERVED_HANDLES_ONLY" and
            inventory["collectorSHA256"] == COLLECTOR_SHA256 and inventory["sourceSpecSHA256"] == SPEC_SHA256 and
            inventory["observedNodeCount"] == 80 and inventory["noObservedHandles"] is True and
            inventory["retirementAuthorized"] is False, "actual-r2-current-observation-required")
    current = {c["role"]: c for c in inventory["candidates"]}
    expected = {c["role"]: c for c in spec["candidates"]}
    require(len(current) == len(expected) == 4 and set(current) == set(expected) ==
            {c["role"] for c in native["nativeArchives"]} == {c["role"] for c in content["roles"]},
            "exact-four-role-join-required")
    for item in native["nativeArchives"]:
        c = expected[item["role"]]
        p, g = item["originalPutProof"], item["originalGetProof"]
        require(p["status"] == "VERIFIED_OFFLOAD_OK" and g["status"] == "VERIFIED_RESTORE_OK" and
                p["remote"] == g["remote"] == item["encryptedRemote"] and
                p["sha256"] == g["sha256"] == c["archive"]["sha256"] and
                p["bytes"] == g["bytes"] == c["archive"]["bytes"], "original-native-put-get-mismatch")
    all_rows = [r for c in current.values() for r in rows_for(c)]
    require(len(all_rows) == len({r["path"] for r in all_rows}) == 80, "exact80-current-nodes-required")
    require({k: sum(r["kind"] == k for r in all_rows) for k in ("file", "directory", "symlink")} ==
            {"file": 44, "directory": 26, "symlink": 10}, "exact-current-kind-counts-required")
    for row in all_rows:
        require(row["uid"] == 501 and row["gid"] == 20 and row["flags"] == 0 and row["xattrs"] == {} and
                row["mode"] == (0o644 if row["kind"] == "file" else 0o755) and
                (row["kind"] == "directory" or row["nlink"] == 1) and
                all(type(row[k]) is int and row[k] >= 0 for k in ("birthtimeNS", "mtimeNS", "atimeBeforeReadNS")),
                "only-actual-empty-attrs-acl-known-metadata-supported")
    acl = [c for c in inventory["commands"] if c["argv"][:3] == ["/bin/ls", "-ldne", "--"]]
    require(len(acl) == 1 and set(acl[0]["argv"][3:]) == {r["path"] for r in all_rows}, "complete-original-raw-acl-required")
    require_empty_acl(acl[0], all_rows)
    ORIGINAL_PATHS.update(r["path"] for r in all_rows)
    return spec, inventory, native


def verify_originals(spec, inventory, deadline, commands):
    old = {c["role"]: c for c in inventory["candidates"]}
    rows, attrs = [], {"bytes": 0}
    for candidate in spec["candidates"]:
        c = old[candidate["role"]]
        root = Path(candidate["framework"]["path"])
        require(str(root) == c["frameworkRoot"], "original-framework-path-changed")
        got = HELPER.node(Path(candidate["archive"]["path"]),
                          {**candidate["archive"], "kind": "file", "target": None}, deadline, attrs)
        pairs = [(got, c["archive"])]
        for rel in HELPER.members(root, candidate["framework"]["entries"], deadline):
            path = root if rel == "." else root / rel
            pairs.append((HELPER.node(path, candidate["framework"]["entries"][rel], deadline, attrs),
                          c["frameworkEntries"][rel]))
        for got, before in pairs:
            require({k: v for k, v in got.items() if k != "atimeBeforeReadNS"} ==
                    {k: v for k, v in before.items() if k != "atimeBeforeReadNS"},
                    "original-current-body-or-metadata-changed")
            rows.append(got)
    require(len(rows) == 80 and attrs["bytes"] == 0, "complete-original-body-observation-required")
    _, acl = HELPER.command(["/bin/ls", "-ldne", "--", *[r["path"] for r in rows]], deadline)
    commands.append(acl)
    require_empty_acl(acl, rows)
    opened, handles = HELPER.command(["/usr/sbin/lsof", "-nP", "-Fpcfn", "--", *[r["path"] for r in rows]], deadline)
    commands.append(handles)
    require(opened.returncode == 1 and not opened.stdout and not opened.stderr, "original-handle-observation-refused")
    for candidate in spec["candidates"]:
        HELPER.members(Path(candidate["framework"]["path"]), candidate["framework"]["entries"], deadline)
    for row in rows:
        budget(deadline)
        require(list(HELPER.identity(Path(row["path"]).lstat())) == row["identity"], "original-postread-identity-changed")
    return rows


def write_stream(stream, path, expected, result, peer_bytes, deadline):
    budget(deadline)
    require(path.parent.resolve() == path.parent and path.parent in CREATED and not os.path.lexists(path),
            "exclusive-fresh-body-destination-required")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    remember(path)
    digest, total, sampled = hashlib.sha256(), 0, 0
    with os.fdopen(fd, "wb") as output:
        while True:
            budget(deadline)
            body = stream.read(1 << 20)
            if not body:
                break
            total += len(body)
            require(total <= expected["bytes"], "original-payload-expanded-bound")
            output.write(body)
            digest.update(body)
            if total - sampled >= 8 * 1024 * 1024:
                output.flush()
                resource_sample(result, peer_bytes, deadline)
                sampled = total
        output.flush()
        os.fsync(output.fileno())
        os.fchmod(output.fileno(), expected["mode"])
    require(total == expected["bytes"] and digest.hexdigest() == expected["sha256"], "restored-stream-size-or-hash-mismatch")
    own_identity(path)
    resource_sample(result, peer_bytes, deadline)


def birthtime_ns(path):
    return HELPER.birthtime_ns(path)


def restore_temporary_birthtime_ns(path, value):
    # Original mac_storage.py 612cb6b3 setbirth uses the same 16-byte timespec.
    # setattrlist omits getattrlist's leading length word; only CRTIME is set.
    budget()
    own_identity(path)
    require(path in CREATED and str(path) not in ORIGINAL_PATHS, "only exact fresh restore nodes")
    assert type(value) is int and value >= 0
    seconds, nanoseconds = divmod(value, 1000000000)
    library = ctypes.CDLL('/usr/lib/libSystem.B.dylib', use_errno=True)
    setattrs = library.setattrlist
    setattrs.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p,
                        ctypes.c_size_t, ctypes.c_ulong]
    setattrs.restype = ctypes.c_int
    attributes = ctypes.create_string_buffer(struct.pack('=HHIIIII', 5, 0, 0x200, 0, 0, 0, 0), 24)
    timespec = ctypes.create_string_buffer(struct.pack('=qq', seconds, nanoseconds), 16)
    rc = setattrs(os.fsencode(path), attributes, timespec, 16, 1)
    assert rc == 0, ('temporary creation timespec restore refused', ctypes.get_errno())
    budget()
    assert birthtime_ns(path) == value, 'temporary creation timespec readback mismatch'


def restore_times(mapping, deadline):
    for path, original in mapping:
        budget(deadline)
        own_identity(path)
        os.utime(path, ns=(original["atimeBeforeReadNS"], original["mtimeNS"]), follow_symlinks=False)
        restore_temporary_birthtime_ns(path, original["birthtimeNS"])
        own_identity(path)


def final_metadata(mapping, deadline):
    verified = []
    for path, original in mapping:
        budget(deadline)
        s = own_identity(path)
        attrs = HELPER.read_xattrs(path, deadline, {"bytes": 0})
        birth = birthtime_ns(path)
        after = path.lstat()
        require(HELPER.identity(s) == HELPER.identity(after) and
                s.st_atime_ns == after.st_atime_ns == original["atimeBeforeReadNS"] and
                s.st_mtime_ns == original["mtimeNS"] and birth == original["birthtimeNS"] and
                s.st_uid == original["uid"] and s.st_gid == original["gid"] and
                stat.S_IMODE(s.st_mode) == original["mode"] and s.st_flags == original["flags"] and
                s.st_nlink == original["nlink"] and attrs == original["xattrs"] == {},
                "restored-current-metadata-exact-readback-failed")
        if original["kind"] != "directory":
            require(s.st_size == original["bytes"], "restored-body-size-changed-after-readback")
        verified.append({"originalPath": original["path"], "restoredPath": str(path),
                         "kind": original["kind"], "device": s.st_dev, "inode": s.st_ino,
                         "uid": s.st_uid, "gid": s.st_gid, "mode": stat.S_IMODE(s.st_mode),
                         "nlink": s.st_nlink, "flags": s.st_flags, "bytes": s.st_size,
                         "atimeNS": s.st_atime_ns, "mtimeNS": s.st_mtime_ns,
                         "birthtimeNS": birth, "ctimeNS": s.st_ctime_ns,
                         "xattrs": attrs, "aclEntries": 0, "sourceSHA256": original["sha256"],
                         "sourceLinkTarget": original["linkTarget"], "currentMetadataMatched": True,
                         "newInodeCtimeAllocationAndDirectorySizeAreNotSourceIdentity": True})
    return verified


def cleanup_verified_role(root, mapping, proof, deadline):
    require(proof["allRoleNodesVerified"] is True and proof["verifiedNodeCount"] == len(mapping),
            "no-cleanup-before-complete-role-proof")
    expected = {root, *[p for p, _ in mapping]}
    found, pending = set(), [root]
    while pending:
        budget(deadline)
        path = pending.pop()
        s = own_identity(path)
        found.add(path)
        require(path in expected, "unexpected-fresh-role-member")
        if stat.S_ISDIR(s.st_mode):
            pending.extend(Path(e.path) for e in os.scandir(path))
    require(found == expected, "fresh-role-membership-changed-before-cleanup")
    for path in sorted(expected, key=lambda p: len(p.parts), reverse=True):
        budget(deadline)
        s = own_identity(path)
        if stat.S_ISDIR(s.st_mode):
            path.rmdir()
        else:
            path.unlink()
        del CREATED[path]
    require(not os.path.lexists(root), "verified-owned-role-cleanup-incomplete")


def restore_role(candidate, current, result, peer_bytes, deadline):
    budget(deadline)
    role = candidate["role"]
    root = ROLLING / role
    require(not os.path.lexists(root) and not list(ROLLING.iterdir()), "one-fresh-rolling-role-only")
    root.mkdir(mode=0o700)
    remember(root)
    archive_path, framework = root / "Lib.xcframework.zip", root / "Lib.xcframework"
    source = Path(candidate["archive"]["path"])
    before = source.lstat()
    fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        require(HELPER.identity(os.fstat(stream.fileno())) == HELPER.identity(before), "original-archive-open-race")
        write_stream(stream, archive_path, current["archive"], result, peer_bytes, deadline)
    require(HELPER.identity(source.lstat()) == HELPER.identity(before), "original-archive-changed-during-copy")
    entries = candidate["framework"]["entries"]
    for rel, row in sorted(entries.items(), key=lambda item: (len(Path(item[0]).parts), item[0])):
        budget(deadline)
        if row["kind"] != "directory":
            continue
        path = framework if rel == "." else framework / rel
        require(path.parent in CREATED and path.parent.resolve() == path.parent, "new-directory-parent-required")
        path.mkdir(mode=0o700)
        remember(path)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY)
        try:
            require((os.fstat(fd).st_dev, os.fstat(fd).st_ino) == CREATED[path], "new-directory-open-race")
            os.fchmod(fd, current["frameworkEntries"][rel]["mode"])
        finally:
            os.close(fd)
    expected_members = {"Lib.xcframework/" + rel: row for rel, row in entries.items() if row["kind"] != "directory"}
    with zipfile.ZipFile(archive_path) as z:
        infos = z.infolist()
        require(len(infos) == len({i.filename for i in infos}) == len(expected_members) and
                {i.filename for i in infos} == set(expected_members), "closed-original-zip-members-required")
        for info in infos:
            budget(deadline)
            row = expected_members[info.filename]
            raw_mode = info.external_attr >> 16
            require(info.file_size == row["bytes"] and not info.is_dir() and
                    not (info.flag_bits & 1) and stat.S_IMODE(raw_mode) == row["mode"] and
                    (stat.S_ISLNK(raw_mode) if row["kind"] == "symlink" else stat.S_ISREG(raw_mode)),
                    "original-archive-entry-mode-size-or-kind-mismatch")
        for info in infos:
            row = expected_members[info.filename]
            if row["kind"] != "file":
                continue
            path = root / info.filename
            with z.open(info, "r") as stream:
                write_stream(stream, path, current["frameworkEntries"][str(path.relative_to(framework))],
                             result, peer_bytes, deadline)
        for info in infos:
            row = expected_members[info.filename]
            if row["kind"] != "symlink":
                continue
            budget(deadline)
            body = z.read(info)
            require(len(body) == row["bytes"] <= 256 and hashlib.sha256(body).hexdigest() == row["sha256"] and
                    os.fsdecode(body) == row["target"] and not Path(row["target"]).is_absolute(),
                    "original-relative-link-payload-mismatch")
            path = root / info.filename
            require(path.parent in CREATED and path.parent.resolve() == path.parent and not os.path.lexists(path),
                    "exclusive-fresh-link-destination-required")
            os.symlink(row["target"], path)
            remember(path)
            os.lchmod(path, current["frameworkEntries"][str(path.relative_to(framework))]["mode"])
            require(path.resolve().is_relative_to(framework), "restored-link-escapes-closed-framework")
    mapping = [(archive_path, current["archive"])] + [
        (framework if rel == "." else framework / rel, row) for rel, row in current["frameworkEntries"].items()]
    resource_sample(result, peer_bytes, deadline)
    HELPER.members(framework, entries, deadline)
    got, attrs = [], {"bytes": 0}
    for path, row in mapping:
        expected = ({**candidate["archive"], "kind": "file", "mode": row["mode"], "target": None}
                    if path == archive_path else entries[str(path.relative_to(framework))])
        got.append(HELPER.node(path, expected, deadline, attrs))
    require(attrs["bytes"] == 0 and all(r["uid"] == 501 and r["gid"] == 20 and
            r["flags"] == 0 and r["xattrs"] == {} for r in got), "restored-security-metadata-not-empty")
    _, acl = HELPER.command(["/bin/ls", "-ldne", "--", *[str(p) for p, _ in mapping]], deadline)
    require_empty_acl(acl, got)
    opened, handles = HELPER.command(["/usr/sbin/lsof", "-nP", "-Fpcfn", "--", *[str(p) for p, _ in mapping]], deadline)
    require(opened.returncode == 1 and not opened.stdout and not opened.stderr, "restored-role-handle-observation-refused")
    HELPER.members(framework, entries, deadline)
    resource_sample(result, peer_bytes, deadline)
    # All body, target, ACL, handle and membership reads finish before times are
    # restored. Final lstat/xattr/getattrlist observations do not reread content.
    restore_times(mapping, deadline)
    verified = final_metadata(mapping, deadline)
    budget(deadline)
    proof = {"schema": "pro02-exact-eight-darwin-role-restore-v1", "role": role,
             "inventorySHA256": INVENTORY_SHA256, "archiveSHA256": candidate["archive"]["sha256"],
             "archiveBytes": candidate["archive"]["bytes"], "allRoleNodesVerified": True,
             "verifiedNodeCount": len(verified), "nodes": verified,
             "bodyReadbacks": got, "commands": [acl, handles], "verifiedUTC": utc(),
             "archiveSource": "Existing Mac ZIP byte-equal to actual encrypted GET and Google restore",
             "actualTemporaryCleanup": False}
    proof_pin = save(role + "-restore.json", proof)
    result["roles"][role] = {"proof": proof_pin, "verifiedNodeCount": len(verified), "ownedTemporaryRootDrained": False}
    save("result.json", result)
    cleanup_verified_role(root, mapping, proof, deadline)
    result["roles"][role]["ownedTemporaryRootDrained"] = True
    result["roles"][role]["cleanupUTC"] = utc()
    resource_sample(result, peer_bytes, deadline)
    save("result.json", result)


def main():
    global WORK_DEADLINE, HELPER
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--restore-exact-eight", action="store_true", required=True)
    parser.add_argument("--admission-sha256", required=True)
    args = parser.parse_args()
    started = time.monotonic()
    deadline = started + TOTAL_SECONDS
    WORK_DEADLINE = deadline - FINAL_SECONDS
    require(platform.system() == "Darwin" and platform.machine() == "arm64" and sys.version_info[:3] == (3, 12, 16) and
            os.getuid() == os.geteuid() == 501 and os.getgid() == os.getegid() == 20 and sys.flags.optimize == 0,
            "normal-original-m1-required")
    require(INPUT.is_dir() and INPUT.resolve() == INPUT and INPUT.stat().st_uid == 501 and
            stat.S_IMODE(INPUT.stat().st_mode) == 0o700 and BASE.resolve() == BASE and
            BASE.is_dir() and BASE.stat().st_uid == 501 and not os.path.lexists(OUTPUT), "fresh-private-paths-required")
    p = INPUT / "admission.json"
    admission = json.loads(read_ref({"file": p.name, "bytes": p.stat().st_size,
                                    "sha256": args.admission_sha256}, WORK_DEADLINE))
    own_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    require(admission["schema"] == "pro02-exact-eight-darwin-restore-admission-v1" and
            admission["decision"] == "ADMIT_ROLLING_METADATA_RESTORE_ONLY" and
            admission["controllerSHA256"] == own_hash and admission["collectorSHA256"] == COLLECTOR_SHA256 and
            admission["sourceSpecSHA256"] == SPEC_SHA256 and admission["inventorySHA256"] == INVENTORY_SHA256 and
            admission["originalRetirementAuthorized"] is False and admission["singleRestoreOwner"] is True,
            "exact-root-restore-only-admission-required")
    expiry_clock = time.monotonic()
    now = datetime.datetime.now(datetime.timezone.utc)
    issued, expires = (datetime.datetime.fromisoformat(admission[k]) for k in ("issuedUTC", "expiresUTC"))
    require(issued.tzinfo is not None and expires.tzinfo is not None and
            0 <= (now - issued).total_seconds() <= 300 and 0 < (expires - issued).total_seconds() <= 600 and
            expires > now, "fresh-finite-root-admission-required")
    deadline = min(deadline, expiry_clock + (expires - now).total_seconds())
    WORK_DEADLINE = deadline - FINAL_SECONDS
    budget()
    peer = admission["peerRemainingGrowthBytes"]
    require(type(peer) is int and 0 <= peer <= 64 * 1024 ** 3 and
            admission["payloadCapBytes"] == PAYLOAD_CAP and admission["evidenceCapBytes"] == EVIDENCE_CAP and
            admission["systemFloorBytes"] == OS_FLOOR, "exact-resource-policy-required")
    read_ref(admission["currentOwnerCapacityReview"], WORK_DEADLINE)
    helper_path = INPUT / "collect_current_metadata.py"
    read_ref({"file": helper_path.name, "bytes": 18711, "sha256": COLLECTOR_SHA256}, WORK_DEADLINE)
    loader = importlib.util.spec_from_file_location("pro02_restore_original_metadata", helper_path)
    HELPER = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(HELPER)
    HELPER.STOP = STOP
    spec, inventory, native = verify_inputs(admission, WORK_DEADLINE)
    budget()
    OUTPUT.mkdir(mode=0o700)
    ROLLING.mkdir(mode=0o700)
    remember(ROLLING)
    handlers = {}
    def receive(signum, frame):
        if STOP["signal"] is None:
            STOP["signal"] = signum
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGALRM):
        handlers[sig] = signal.signal(sig, receive)
    result = {"schema": "pro02-exact-eight-darwin-rolling-restore-controller-result-v1", "state": "RUNNING",
              "startedUTC": utc(), "controllerSHA256": own_hash, "admissionSHA256": args.admission_sha256,
              "interpreter": {"executable": sys.executable, "version": sys.version},
              "inventorySHA256": INVENTORY_SHA256, "metadataCompanionSHA256": COMPANION_SHA256,
              "nativeQualificationSHA256": NATIVE_QUALIFICATION_SHA256, "roles": {}, "commands": [],
              "all80NodeMappingsMatched": False, "originalInputsUnchanged": False,
              "originalAtimeMayChangeFromReadOnlyVerification": True, "ownedTemporaryRootsDrained": False,
              "maxRollingAllocatedBytes": 0, "maxEvidenceAllocatedBytes": 0,
              "actualProcessExitCode": None, "rootTerminalQualificationRequired": True,
              "originalMetadataSetters": 0, "originalPathsDeleted": [], "archiveUploads": 0,
              "compilerInvocations": 0, "runtimeInvocations": 0, "retirementAuthorized": False}
    lock_fd = None
    try:
        resource_sample(result, peer, WORK_DEADLINE)
        s = HELPER.MAINTENANCE_LOCK.lstat()
        require(stat.S_ISREG(s.st_mode) and s.st_uid == 501 and s.st_nlink == 1, "original-maintenance-lock-required")
        lock_fd = os.open(HELPER.MAINTENANCE_LOCK, os.O_RDONLY | os.O_NOFOLLOW)
        fcntl.flock(lock_fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        require((os.fstat(lock_fd).st_dev, os.fstat(lock_fd).st_ino) == (s.st_dev, s.st_ino), "maintenance-lock-replaced")
        result["maintenanceLock"] = {"path": str(HELPER.MAINTENANCE_LOCK), "mode": "SH", "device": s.st_dev, "inode": s.st_ino}
        verify_originals(spec, inventory, WORK_DEADLINE, result["commands"])
        save("result.json", result)
        by_role = {c["role"]: c for c in inventory["candidates"]}
        for candidate in spec["candidates"]:
            role_deadline = min(WORK_DEADLINE, time.monotonic() + ROLE_SECONDS)
            restore_role(candidate, by_role[candidate["role"]], result, peer, role_deadline)
        require(sum(r["verifiedNodeCount"] for r in result["roles"].values()) == 80 and
                all(r["ownedTemporaryRootDrained"] for r in result["roles"].values()) and
                not list(ROLLING.iterdir()), "complete80-and-owned-cleanup-required")
        verify_originals(spec, inventory, WORK_DEADLINE, result["commands"])
        resource_sample(result, peer, WORK_DEADLINE)
        result.update(state="PASS_ALL_FOUR_ROLES_AND_CURRENT_METADATA_RESTORED",
                      all80NodeMappingsMatched=True, originalInputsUnchanged=True, ownedTemporaryRootsDrained=True)
    except BaseException as error:
        result["state"] = "FAIL_RETAINED_TEMPORARY_ROLE_NO_AUTOMATIC_RETRY"
        result["failure"] = {"type": type(error).__name__, "message": str(error)[:1000]}
    finally:
        if lock_fd is not None:
            os.close(lock_fd)
        result["finishedUTC"] = utc()
        result["seconds"] = time.monotonic() - started
        result["controllerSignal"] = STOP["signal"]
        result["freeBytesAfter"] = shutil.disk_usage(BASE).free
        result["remainingOwnedTemporaryPaths"] = sorted(str(p) for p in CREATED if p != ROLLING)
        if STOP["signal"] is not None or time.monotonic() >= deadline:
            result["state"] = "FAIL_RETAINED_TEMPORARY_ROLE_NO_AUTOMATIC_RETRY"
        pin = save("result.json", result)
        if STOP["signal"] != result["controllerSignal"] or (time.monotonic() >= deadline and result["state"].startswith("PASS_")):
            result["controllerSignal"] = STOP["signal"]
            result["state"] = "FAIL_RETAINED_TEMPORARY_ROLE_NO_AUTOMATIC_RETRY"
            pin = save("result.json", result)
        for sig, handler in handlers.items():
            signal.signal(sig, handler)
    print(json.dumps({"state": result["state"], "result": pin, "verifiedRoles": len(result["roles"]),
                      "actualProcessExitCode": None, "rootTerminalQualificationRequired": True}))
    return 0 if result["state"].startswith("PASS_") and STOP["signal"] is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
