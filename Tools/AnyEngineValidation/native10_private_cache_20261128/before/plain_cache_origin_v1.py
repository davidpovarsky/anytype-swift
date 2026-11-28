#!/usr/bin/env python3
"""One fixed read-only admission of three plain retained generated Go-cache copies."""
import sys
sys.dont_write_bytecode = True
import base64
import hashlib
import json
import os
import re
import resource
import signal
import stat
import time

CUSTODY = "/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2/CUSTODY.json"
CUSTODY_BYTES = 4038483
CUSTODY_SHA = "175a9df7229080d73826061235ad72ae737f812c768ad16eed179f508d05dcd1"
BASE = CUSTODY.rsplit("/", 1)[0]
SPECS = (
    ("queue-candidate", "", BASE + "/queue-candidate", 2785, 2528, 257, 152332703),
    ("structural", "cache-upper/candidate", BASE + "/structural/cache-upper/candidate", 1859, 1602, 257, 97763085),
    ("structural", "cache-upper/baseline", BASE + "/structural/cache-upper/baseline", 1869, 1612, 257, 97780422),
)
EXPECTED_ENTRIES = 6513
EXPECTED_FILES = 5742
EXPECTED_DIRECTORIES = 771
EXPECTED_LOGICAL_BYTES = 347876210
ENTRY_CAP = 8000
WALL_SECONDS = 45
OUTPUT_CAP = 32768
ROOT_DEVICE = 2064
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME
started = time.monotonic()
deadline = started + WALL_SECONDS
fds = set()
counts = {"before": 0, "after": 0, "hashedBytes": 0, "hashedFiles": 0}
result = {
    "schema": "pinkha-new-plain-go-cache-origin-admission-v1",
    "status": "FAIL",
    "custody": {"path": CUSTODY, "bytes": CUSTODY_BYTES, "sha256": CUSTODY_SHA},
    "limits": {"wallSeconds": WALL_SECONDS, "entriesPerPass": ENTRY_CAP,
               "expectedEntriesPerPass": EXPECTED_ENTRIES, "declaredFileBytes": EXPECTED_LOGICAL_BYTES,
               "addressSpaceBytes": 268435456, "outputBytes": OUTPUT_CAP},
    "inputScope": [s[2] for s in SPECS],
    "copiedPayloadEmitted": False, "projectWrites": 0, "children": 0,
    "mountsOrCacheMutations": 0, "oldRunRootsRead": False,
    "originalOverlayRestorationClaim": False, "cacheHitOrBuildFitClaim": False,
    "roots": [],
}

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def guard():
    if time.monotonic() >= deadline:
        raise TimeoutError("fixed cache-copy admission deadline")

def interrupted(signum, _frame):
    raise TimeoutError("fixed observer signal " + str(signum))

def acquired(op):
    old = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM, signal.SIGTERM, signal.SIGINT})
    try:
        fd = op()
        fds.add(fd)
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, old)
    return fd

def close(fd):
    if fd in fds:
        fds.remove(fd)
        os.close(fd)

def ident(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_nlink, st.st_size, st.st_atime_ns, st.st_mtime_ns, st.st_ctime_ns]

def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")

def physical_directory(path):
    need(path.startswith("/") and path != "/" and
         all(p not in ("", ".", "..") for p in path[1:].split("/")), "fixed physical absolute path")
    fd = acquired(lambda: os.open("/", DIR_FLAGS))
    try:
        for part in path[1:].split("/"):
            guard()
            next_fd = acquired(lambda: os.open(part, DIR_FLAGS, dir_fd=fd))
            close(fd)
            fd = next_fd
        need(stat.S_ISDIR(os.fstat(fd).st_mode), "directory descriptor")
        return fd
    except BaseException:
        close(fd)
        raise

def whole_custody():
    parent = physical_directory(BASE)
    try:
        fd = acquired(lambda: os.open("CUSTODY.json", FILE_FLAGS, dir_fd=parent))
    finally:
        close(parent)
    st = os.fstat(fd)
    need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == 0 and
         stat.S_IMODE(st.st_mode) == 0o600 and st.st_size == CUSTODY_BYTES and
         st.st_dev == ROOT_DEVICE, "exact private custody control shape")
    parts = []
    count = 0
    while count <= CUSTODY_BYTES:
        guard()
        block = os.read(fd, min(65536, CUSTODY_BYTES + 1 - count))
        if not block:
            break
        parts.append(block)
        count += len(block)
    raw = b"".join(parts)
    need(count == CUSTODY_BYTES and hashlib.sha256(raw).hexdigest() == CUSTODY_SHA,
         "whole custody exact bytes and SHA256")
    need(ident(os.fstat(fd)) == ident(st), "custody metadata stable through read")
    value = json.loads(raw)
    result["custody"]["identityBefore"] = ident(st)
    return value, fd, ident(st)

def safe_relative(rel):
    need(type(rel) is str and (rel == "" or
         (not rel.startswith("/") and len(rel) <= 4096 and
          len(rel.split("/")) <= 4 and
          all(part not in ("", ".", "..") and "\x00" not in part for part in rel.split("/")))),
         "bounded exact relative member")

def select_entries(value):
    cohorts = value.get("cohorts")
    need(type(cohorts) is list and len(cohorts) == 2, "exact two custody cohorts")
    by_name = {c["name"]: c for c in cohorts}
    need(set(by_name) == {"queue-candidate", "structural"}, "exact custody cohort names")
    selected = []
    selected_count = 0
    for name, prefix, path, entries, files, directories, logical in SPECS:
        cohort = by_name[name]
        need(cohort["destination"] == (BASE + "/" + name), "exact new plain destination")
        need(type(cohort["entries"]) is list and len(cohort["entries"]) <= ENTRY_CAP, "finite custody entries")
        rows = {}
        for row in cohort["entries"]:
            guard()
            relative = row["relativePath"]
            safe_relative(relative)
            if prefix and relative != prefix and not relative.startswith(prefix + "/"):
                continue
            rel = relative[len(prefix):].lstrip("/") if prefix else relative
            safe_relative(rel)
            need(rel not in rows, "unique selected member")
            identity = row["destinationIdentity"]
            need(type(identity) is list and len(identity) == 10 and
                 all(type(v) is int for v in identity), "exact ten-column integer destination identity")
            need(identity[0] == ROOT_DEVICE and identity[3:5] == [0, 0],
                 "fixed filesystem and owner")
            kind = row["kind"]
            need(kind in ("file", "directory") and
                 ((kind == "file" and stat.S_ISREG(identity[2]) and identity[5] == 1) or
                  (kind == "directory" and stat.S_ISDIR(identity[2]))), "plain physical copied member")
            need(not (stat.S_IMODE(identity[2]) & 0o022), "copied member not group/world writable")
            if kind == "file":
                need(type(row["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", row["sha256"]) and
                     0 <= identity[6] <= 256 * 1024 * 1024, "bounded exact file pin")
            else:
                need(type(row["names"]) is list and row["names"] == sorted(set(row["names"])) and
                     len(row["names"]) <= ENTRY_CAP and
                     all(type(v) is str and v not in ("", ".", "..") and "/" not in v and "\x00" not in v
                         for v in row["names"]), "exact bounded immediate child names")
            rows[rel] = row
        need("" in rows and rows[""]["kind"] == "directory", "selected root directory")
        got_files = sum(r["kind"] == "file" for r in rows.values())
        got_dirs = sum(r["kind"] == "directory" for r in rows.values())
        got_bytes = sum(r["destinationIdentity"][6] for r in rows.values() if r["kind"] == "file")
        need((len(rows), got_files, got_dirs, got_bytes) == (entries, files, directories, logical),
             "exact selected inventory totals")
        for rel, row in rows.items():
            if row["kind"] == "directory":
                immediate = sorted(other[len(rel) + 1:] if rel else other
                                   for other in rows if other != rel and
                                   (other.startswith(rel + "/") if rel else True) and
                                   "/" not in (other[len(rel) + 1:] if rel else other))
                need(immediate == row["names"], "closed selected immediate member census")
        selected_count += len(rows)
        selected.append({"name": name, "prefix": prefix, "path": path, "rows": rows})
    need(selected_count == EXPECTED_ENTRIES, "exact complete selected closure")
    return selected

def xattrs(fd):
    guard()
    names = sorted(os.listxattr(fd))
    need(len(names) <= 16 and sum(len(n) for n in names) <= 4096, "bounded current copy xattr names")
    values = []
    for name in names:
        guard()
        data = os.getxattr(fd, name)
        need(len(data) <= 65536, "bounded current copy xattr value")
        values.append({"name": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                       "base64": base64.b64encode(data).decode("ascii")})
    return values

def walk(spec, phase, global_seen, cache_union):
    rows = spec["rows"]
    observed = {}
    allocated_files = 0
    allocated_dirs = 0
    logical = 0
    kinds = {"files": 0, "directories": 0}
    layouts = {"action": 0, "data": 0, "test": 0, "trim": 0, "other": 0}
    other_names = []
    nonempty_xattrs = 0
    all_xattrs = {}
    root = physical_directory(spec["path"])
    def visit(fd, rel):
        nonlocal allocated_files, allocated_dirs, logical, nonempty_xattrs
        guard()
        counts[phase] += 1
        need(counts[phase] <= ENTRY_CAP, "incremental whole-pass entry limit")
        need(rel in rows, "no undeclared copied member: " + rel)
        row = rows[rel]
        st = os.fstat(fd)
        expected = row["destinationIdentity"]
        need(ident(st) == expected, "exact destination identity " + spec["path"] + "/" + rel)
        key = (st.st_dev, st.st_ino)
        need(key not in global_seen, "no physical alias or repeated inode")
        global_seen.add(key)
        attrs = xattrs(fd)
        if attrs:
            nonempty_xattrs += 1
            need(len(all_xattrs) < 32, "bounded nonempty copy-xattr records")
            all_xattrs[rel] = attrs
        observation = {"relativePath": rel, "kind": row["kind"], "identity": ident(st),
                       "allocatedBytes": st.st_blocks * 512, "xattrs": attrs}
        if row["kind"] == "directory":
            kinds["directories"] += 1
            allocated_dirs += st.st_blocks * 512
            names = []
            with os.scandir(fd) as iterator:
                for entry in iterator:
                    guard()
                    need(len(names) < ENTRY_CAP and counts[phase] + len(names) <= ENTRY_CAP,
                         "incremental bounded directory listing")
                    names.append(entry.name)
            names.sort()
            need(names == row["names"], "exact current child-name census " + spec["path"] + "/" + rel)
            observation["names"] = names
            for name in names:
                child_rel = rel + "/" + name if rel else name
                need(child_rel in rows, "declared immediate child")
                flags = DIR_FLAGS if rows[child_rel]["kind"] == "directory" else FILE_FLAGS
                child = acquired(lambda: os.open(name, flags, dir_fd=fd))
                try:
                    visit(child, child_rel)
                finally:
                    close(child)
        else:
            kinds["files"] += 1
            allocated_files += st.st_blocks * 512
            logical += st.st_size
            if phase == "before":
                digest = hashlib.sha256()
                size = 0
                while size <= st.st_size:
                    guard()
                    data = os.read(fd, min(262144, st.st_size + 1 - size))
                    if not data:
                        break
                    size += len(data)
                    counts["hashedBytes"] += len(data)
                    need(counts["hashedBytes"] <= EXPECTED_LOGICAL_BYTES, "whole declared file-byte cap")
                    digest.update(data)
                need(size == st.st_size and digest.hexdigest() == row["sha256"],
                     "whole copied file SHA256 " + spec["path"] + "/" + rel)
                counts["hashedFiles"] += 1
            observation["sha256"] = row["sha256"]
            match = re.fullmatch("([0-9a-f]{2})/([0-9a-f]{64})-([adt])", rel)
            if match and match.group(1) == match.group(2)[:2]:
                category = {"a": "action", "d": "data", "t": "test"}[match.group(3)]
                layouts[category] += 1
            elif rel == "trim.txt":
                layouts["trim"] += 1
            else:
                layouts["other"] += 1
                if len(other_names) < 24:
                    other_names.append(rel)
            if phase == "before":
                cache_union.setdefault(rel, []).append({"root": spec["path"], "bytes": st.st_size,
                                                       "sha256": row["sha256"]})
        need(ident(os.fstat(fd)) == expected, "copied member stable after read/list " + rel)
        observed[rel] = observation
    try:
        visit(root, "")
    finally:
        close(root)
    need(set(observed) == set(rows), "whole fixed closure observed")
    canonical_rows = [observed[rel] for rel in sorted(observed)]
    return {
        "path": spec["path"], "custodyCohort": spec["name"], "custodyPrefix": spec["prefix"],
        "rootIdentity": observed[""]["identity"], "entries": len(observed), **kinds,
        "logicalFileBytes": logical, "allocatedFileBytes": allocated_files,
        "allocatedDirectoryBytes": allocated_dirs,
        "actualInventorySHA256": hashlib.sha256(canonical(canonical_rows)).hexdigest(),
        "layout": layouts, "otherNamesFirst24": other_names,
        "copyMembersWithXattrs": nonempty_xattrs, "actualCopyXattrs": all_xattrs,
        "wholeFileHashesJoined": phase == "before",
    }

def run():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    resource.setrlimit(resource.RLIMIT_AS, (268435456, 268435456))
    resource.setrlimit(resource.RLIMIT_CPU, (40, 45))
    for sig in (signal.SIGALRM, signal.SIGTERM, signal.SIGINT, signal.SIGXCPU):
        signal.signal(sig, interrupted)
    signal.setitimer(signal.ITIMER_REAL, WALL_SECONDS)
    custody, control_fd, control_identity = whole_custody()
    selected = select_entries(custody)
    union = {}
    before_seen = set()
    for spec in selected:
        result["roots"].append(walk(spec, "before", before_seen, union))
    need((counts["before"], counts["hashedFiles"], counts["hashedBytes"]) ==
         (EXPECTED_ENTRIES, EXPECTED_FILES, EXPECTED_LOGICAL_BYTES), "whole expected admission totals")
    conflicts = []
    duplicate_files = 0
    identical_duplicates = 0
    for rel, entries in union.items():
        guard()
        if len(entries) > 1:
            duplicate_files += len(entries) - 1
            pins = {(r["bytes"], r["sha256"]) for r in entries}
            if len(pins) == 1:
                identical_duplicates += len(entries) - 1
            else:
                conflicts.append({"relativePath": rel, "copies": entries})
    result["unionCacheLayout"] = {
        "distinctFileNames": len(union), "duplicateFileNamesBeyondFirst": duplicate_files,
        "byteIdenticalDuplicatesBeyondFirst": identical_duplicates,
        "differingFileNames": len(conflicts), "differingFilesFirst12": conflicts[:12],
        "allDifferingFilesCanonicalSHA256": hashlib.sha256(canonical(conflicts)).hexdigest(),
        "firstCopyLogicalBytes": sum(entries[0]["bytes"] for entries in union.values()),
        "order": [s["path"] for s in selected],
        "goActionKeyCompatibilityClaim": False, "newOriginOnly": True,
    }
    after_seen = set()
    for i, spec in enumerate(selected):
        after = walk(spec, "after", after_seen, {})
        before = dict(result["roots"][i])
        after.pop("wholeFileHashesJoined")
        before.pop("wholeFileHashesJoined")
        need(after == before, "full current inventory/metadata/xattrs identical in final pass")
        result["roots"][i]["finalFullInventoryEqual"] = True
    need(counts["after"] == EXPECTED_ENTRIES and len(after_seen) == EXPECTED_ENTRIES,
         "complete final metadata closure")
    need(ident(os.fstat(control_fd)) == control_identity, "custody control stable at final")
    parent = physical_directory(BASE)
    try:
        need(ident(os.stat("CUSTODY.json", dir_fd=parent, follow_symlinks=False)) == control_identity,
             "same current custody path")
    finally:
        close(parent)
    result["custody"]["identityAfter"] = ident(os.fstat(control_fd))
    result["all6513DestinationIdentitiesExact"] = True
    result["all5742WholeFileSHA256Exact"] = True
    result["allCurrentCopyMetadataAndXattrsUnchanged"] = True
    result["allSourceRootsPhysicalSingleDevice"] = True
    result["samePathDataConflicts"] = sum(bool(re.fullmatch("[0-9a-f]{2}/[0-9a-f]{64}-d", c["relativePath"]))
                                         for c in conflicts)
    result["status"] = "PASS_READONLY_PLAIN_COPY_BYTE_AND_METADATA_ADMISSION"

try:
    run()
except BaseException as exc:
    result["error"] = {"type": type(exc).__name__, "message": str(exc)[:2048]}
finally:
    signal.setitimer(signal.ITIMER_REAL, 0)
    for fd in list(fds):
        try:
            close(fd)
        except OSError:
            pass
    result["counts"] = counts
    result["elapsedSeconds"] = time.monotonic() - started
    raw = canonical(result)
    output_qualified = len(raw) <= OUTPUT_CAP
    if not output_qualified:
        raw = canonical({"schema": result["schema"], "status": "FAIL_OUTPUT_CAP",
                         "requiredBytes": len(raw), "limitBytes": OUTPUT_CAP, "counts": counts,
                         "projectWrites": 0, "children": 0})
    sys.stdout.buffer.write(raw)
    sys.stdout.buffer.flush()
sys.exit(0 if result["status"] == "PASS_READONLY_PLAIN_COPY_BYTE_AND_METADATA_ADMISSION" and output_qualified else 1)
