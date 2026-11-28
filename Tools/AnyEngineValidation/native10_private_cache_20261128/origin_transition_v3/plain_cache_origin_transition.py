#!/usr/bin/env python3
"""Exact fixed plain-cache byte admission and metadata-only reuse.

Import performs no task I/O or process-policy mutation. The standalone entry
hashes the declared cache files once under the original finite limits. The
library accepts only a separately pinned successful result from this exact
source and then rechecks the complete names/metadata/xattrs without replaying
cache payload bytes. This does not grant cache, compiler or native authority.
"""
import base64
import copy
import hashlib
import json
import os
import re
import resource
import signal
import stat
import sys
import time
from types import SimpleNamespace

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

PREP = "/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1"
LIBRARY_PATH = PREP + "/plain_cache_origin_transition.py"
OBSERVATION = "/mnt/development/projects/evidence/pinkha-w1-native10-cache-atime-observation-20261128-attempt2"
OBSERVATION_SUMMARY = PREP + "/cache-atime-observation.json"
TRANSITION_MAP = OBSERVATION + "/metadata-transitions.json"
OBSERVER_SOURCE = OBSERVATION + "/observer.py"
ORIGIN_RECEIPT = PREP + "/cache-origin-admission.json"
OBSERVER_BYTES = 11367
OBSERVER_SHA = "2babe434e291dedc8ae1a2d8e5582721067fe6805c4bfa206a26bd421017c390"
OBSERVATION_SUMMARY_PIN = {"path": OBSERVATION_SUMMARY, "bytes": 1898,
    "sha256": "05ed6145a9ecbfd9d022fa8c063290aa64f38c395bcb749ad6e5c8c9c46faeb3"}
OBSERVER_DIRECTORY_TRANSITION = PREP + "/cache-observer-directory-transition.json"
OBSERVER_DIRECTORY_TRANSITION_PIN = {"path": OBSERVER_DIRECTORY_TRANSITION, "bytes": 516,
    "sha256": "da1474ad8d79312b4b1a61600bfeccd65715751ab59db767cbcceb7a47483d70"}
OBSERVER_DIRECTORY_TRANSITION_SCHEMA = "pinkha-origin-observer-directory-mismatch-read-v1"
SOURCE_CAP = 131072
MAP_CAP = 1048576
SUMMARY_CAP = 32768
FIELDS = ("dev", "ino", "mode", "uid", "gid", "nlink", "size", "atime_ns", "mtime_ns", "ctime_ns")
MAP_SCHEMA = "pinkha-plain-cache-exact-atime-transition-map-v1"
MAP_STATUS = "EXACT_ATIME_MAP_PENDING_FINAL_OBSERVER_AUDIT_NOT_CACHE_ADMISSION"
OBSERVATION_SCHEMA = "pinkha-retained-exact-cache-atime-observation-v1"
OBSERVATION_PASS = "PASS_RETAINED_EXACT_METADATA_MAP_NOT_CACHE_ADMISSION"
ORIGIN_SCHEMA = "pinkha-new-plain-go-cache-origin-admission-v3"
ORIGIN_PASS = "PASS_READONLY_PLAIN_COPY_BYTE_AND_EXACT_METADATA_ADMISSION_V3"
CUSTODY_PIN = {"path": CUSTODY, "bytes": CUSTODY_BYTES, "sha256": CUSTODY_SHA}
LIMITS = {"wallSeconds": WALL_SECONDS, "entriesPerPass": ENTRY_CAP,
          "expectedEntriesPerPass": EXPECTED_ENTRIES, "declaredFileBytes": EXPECTED_LOGICAL_BYTES,
          "addressSpaceBytes": 268435456, "outputBytes": OUTPUT_CAP}


def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def ident(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_nlink, st.st_size, st.st_atime_ns, st.st_mtime_ns, st.st_ctime_ns]

def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")

def safe_relative(rel):
    need(type(rel) is str and (rel == "" or
         (not rel.startswith("/") and len(rel) <= 4096 and
          len(rel.split("/")) <= 4 and
          all(part not in ("", ".", "..") and "\x00" not in part for part in rel.split("/")))),
         "bounded exact relative member")


def _strict_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            need(key not in result, "duplicate control member")
            result[key] = value
        return result
    def reject(value):
        raise ValueError("non-finite control value " + value)
    return json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=unique,
                      parse_constant=reject)


def _sha(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{64}", value) is not None


def _identity(value):
    need(type(value) is list and len(value) == 10 and all(type(x) is int for x in value),
         "exact ten-field integer identity")
    return value


def _pin(value, path, maximum):
    need(type(value) is dict and set(value) == {"path", "bytes", "sha256"} and
         value["path"] == path and type(path) is str and path.startswith("/") and
         all(part not in ("", ".", "..") for part in path[1:].split("/")) and
         type(value["bytes"]) is int and 0 < value["bytes"] <= maximum and
         _sha(value["sha256"]), "mandatory exact fixed input pin")
    return dict(value)


def _pin_only(record):
    return {key: record[key] for key in ("path", "bytes", "sha256")}


def _nine(identity):
    return identity[:7] + identity[8:]


def _finite_number(value):
    return type(value) in (int, float) and 0 <= value < 86400

def _make_reader(checkpoint):
    need(callable(checkpoint), "explicit parent checkpoint callback")
    started = time.monotonic()
    deadline = started + WALL_SECONDS
    fds = set()
    controls = {}
    counts = {"before": 0, "after": 0, "hashedBytes": 0, "hashedFiles": 0}

    def guard():
        if time.monotonic() >= deadline:
            raise TimeoutError("fixed cache-copy admission deadline")
        need(checkpoint() is None, "parent checkpoint must return None or raise")
        if time.monotonic() >= deadline:
            raise TimeoutError("fixed cache-copy admission deadline")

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

    def read_pin(pin, expected_path, maximum, expected_identity=None):
        pin = _pin(pin, expected_path, maximum)
        parent_path, name = expected_path.rsplit("/", 1)
        parent = physical_directory(parent_path)
        try:
            fd = acquired(lambda: os.open(name, FILE_FLAGS, dir_fd=parent))
        finally:
            close(parent)
        st = os.fstat(fd)
        need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == 0 and
             stat.S_IMODE(st.st_mode) == 0o600 and st.st_dev == ROOT_DEVICE and
             st.st_size == pin["bytes"], "exact private fixed control shape")
        before = ident(st)
        if expected_identity is not None:
            need(before == _identity(expected_identity), "exact producer control identity")
        parts, count = [], 0
        digest = hashlib.sha256()
        while count <= pin["bytes"]:
            guard()
            data = os.read(fd, min(65536, pin["bytes"] + 1 - count))
            if not data:
                break
            count += len(data)
            parts.append(data)
            digest.update(data)
        need(count == pin["bytes"] and digest.hexdigest() == pin["sha256"] and
             ident(os.fstat(fd)) == before, "whole stable exact fixed control")
        record = {**pin, "identity": before}
        if expected_path in controls:
            need(controls[expected_path]["record"] == record,
                 "one unchanged physical control per fixed path")
        controls[expected_path] = {"fd": fd, "record": record}
        parent = physical_directory(parent_path)
        try:
            need(ident(os.stat(name, dir_fd=parent, follow_symlinks=False)) == before,
                 "same fixed control path after read")
        finally:
            close(parent)
        return b"".join(parts), record

    def read_source(expected_pin=None):
        need(os.path.abspath(__file__) == LIBRARY_PATH, "fixed current library source path")
        parent = physical_directory(PREP)
        try:
            st = os.stat("plain_cache_origin_transition.py", dir_fd=parent, follow_symlinks=False)
        finally:
            close(parent)
        need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == 0 and
             stat.S_IMODE(st.st_mode) == 0o600 and st.st_dev == ROOT_DEVICE and
             0 < st.st_size <= SOURCE_CAP, "bounded private current library source")
        if expected_pin is None:
            fd = acquired(lambda: os.open(LIBRARY_PATH, FILE_FLAGS))
            before = ident(os.fstat(fd))
            need(before == ident(st), "same current library source descriptor")
            chunks, count = [], 0
            while count <= st.st_size:
                guard()
                data = os.read(fd, min(65536, st.st_size + 1 - count))
                if not data:
                    break
                chunks.append(data)
                count += len(data)
            need(count == st.st_size and ident(os.fstat(fd)) == before,
                 "whole current library source stable")
            close(fd)
            expected_pin = {"path": LIBRARY_PATH, "bytes": count,
                            "sha256": hashlib.sha256(b"".join(chunks)).hexdigest()}
        _, record = read_pin(expected_pin, LIBRARY_PATH, SOURCE_CAP)
        return record

    def whole_custody():
        raw, record = read_pin(CUSTODY_PIN, CUSTODY, CUSTODY_BYTES)
        return _strict_json(raw), record

    def check_control_records(records):
        for record in records:
            guard()
            need(type(record) is dict and set(record) == {"path", "bytes", "sha256", "identity"},
                 "closed retained control record")
            path = record["path"]
            need(path in (CUSTODY, LIBRARY_PATH, OBSERVATION_SUMMARY, TRANSITION_MAP,
                          OBSERVER_SOURCE, OBSERVER_DIRECTORY_TRANSITION, ORIGIN_RECEIPT),
                 "one closed public input role")
            _pin({k: record[k] for k in ("path", "bytes", "sha256")}, path, CUSTODY_BYTES)
            expected = _identity(record["identity"])
            parent_path, name = path.rsplit("/", 1)
            parent = physical_directory(parent_path)
            try:
                fd = acquired(lambda: os.open(name, FILE_FLAGS, dir_fd=parent))
                try:
                    st = os.fstat(fd)
                    need(ident(st) == expected and stat.S_ISREG(st.st_mode) and
                         st.st_nlink == 1 and st.st_uid == 0 and
                         stat.S_IMODE(st.st_mode) == 0o600 and
                         st.st_size == record["bytes"] and st.st_dev == ROOT_DEVICE,
                         "all ten public control fields remain exact")
                    need(ident(os.stat(name, dir_fd=parent, follow_symlinks=False)) == expected,
                         "same current public control path")
                finally:
                    close(fd)
            finally:
                close(parent)

    def check_controls():
        for item in controls.values():
            guard()
            need(ident(os.fstat(item["fd"])) == item["record"]["identity"],
                 "held control identity remains exact")
        check_control_records([item["record"] for item in controls.values()])

    def check_observer_directory(expected, observer_source, metadata_map):
        expected = _identity(expected)
        records = {"observer.py": observer_source, "metadata-transitions.json": metadata_map}
        for name, record in records.items():
            guard()
            need(type(record) is dict and set(record) == {"path", "bytes", "sha256", "identity"} and
                 record["path"] == OBSERVATION + "/" + name,
                 "exact two original observer control records")
            _pin(_pin_only(record), OBSERVATION + "/" + name, MAP_CAP - 1)
            _identity(record["identity"])
        fd = physical_directory(OBSERVATION)
        try:
            st = os.fstat(fd)
            need(ident(st) == expected and st.st_dev == ROOT_DEVICE and
                 st.st_uid == st.st_gid == 0 and stat.S_IMODE(st.st_mode) == 0o700,
                 "exact explicitly admitted observer-owned directory")
            names = set()
            with os.scandir(fd) as entries:
                for entry in entries:
                    guard()
                    need(len(names) < 2 and entry.name in records and entry.name not in names,
                         "only the two exact original observer names may exist")
                    need(ident(entry.stat(follow_symlinks=False)) == records[entry.name]["identity"],
                         "all ten original observer member fields remain exact")
                    names.add(entry.name)
            need(names == set(records), "complete closed original observer directory")
            for name, record in records.items():
                guard()
                _, actual = read_pin(_pin_only(record), record["path"], MAP_CAP - 1,
                                     record["identity"])
                need(actual == record and
                     ident(os.stat(name, dir_fd=fd, follow_symlinks=False)) == record["identity"],
                     "whole original observer control hash and anchored member remain exact")
            need(ident(os.fstat(fd)) == expected,
                 "all ten observer directory fields exact after NOATIME names and control reads")
            current = physical_directory(OBSERVATION)
            try:
                need(ident(os.fstat(current)) == expected,
                     "same exact observer directory still occupies the fixed pathname")
            finally:
                close(current)
        finally:
            close(fd)

    def close_all():
        errors = []
        for fd in list(fds):
            try:
                close(fd)
            except OSError as error:
                errors.append(type(error).__name__)
        if errors:
            raise RuntimeError("owned read descriptor cleanup failed: " + ",".join(errors))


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
                rows[rel] = {**row, "destinationIdentity": list(identity)}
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

    def walk(spec, phase, global_seen, cache_union, hash_files=False):
        need(phase in ("before", "after") and type(hash_files) is bool and
             (not hash_files or phase == "before"), "closed walk phase and byte mode")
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
                if hash_files:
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
                if hash_files:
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
            "wholeFileHashesJoined": hash_files,
        }

    return SimpleNamespace(guard=guard, counts=counts, started=started,
                           read_pin=read_pin, read_source=read_source,
                           whole_custody=whole_custody, select_entries=select_entries,
                           walk=walk, check_controls=check_controls,
                           check_control_records=check_control_records,
                           check_observer_directory=check_observer_directory,
                           close_all=close_all)


def _transition_rows(selected, artifact, guard):
    guard()
    expected = {}
    for spec in selected:
        for rel, row in spec["rows"].items():
            guard()
            path = spec["path"] + ("/" + rel if rel else "")
            need(path not in expected, "unique selected absolute path")
            expected[path] = row
    need(len(expected) == EXPECTED_ENTRIES, "complete old custody path closure")
    old_manifest = [[path, list(expected[path]["destinationIdentity"])] for path in sorted(expected)]
    current = {path: list(row["destinationIdentity"]) for path, row in expected.items()}
    transitions = artifact["atimeTransitions"]
    need(type(transitions) is list and len(transitions) <= EXPECTED_ENTRIES,
         "bounded explicit transition list")
    seen = set()
    paths = []
    for transition in transitions:
        guard()
        need(type(transition) is dict and set(transition) == {
            "path", "oldIdentity", "currentIdentity", "changedFields"},
            "closed explicit transition row")
        path = transition["path"]
        need(type(path) is str and path in expected and path not in seen,
             "one explicit transition for a selected custody member")
        before = _identity(transition["oldIdentity"])
        after = _identity(transition["currentIdentity"])
        need(before == expected[path]["destinationIdentity"] and
             _nine(after) == _nine(before) and after[7] != before[7] and
             transition["changedFields"] == ["atime_ns"],
             "only the exact declared per-path atime may change")
        seen.add(path)
        paths.append(path)
        current[path] = list(after)
    need(paths == sorted(paths) and type(artifact["transitionCount"]) is int and
         artifact["transitionCount"] == len(transitions), "exact ordered transition census")
    current_manifest = [[path, current[path]] for path in sorted(current)]
    non_atime = [[path, _nine(current[path])] for path in sorted(current)]
    checks = {
        "oldSelectedIdentitySHA256": hashlib.sha256(canonical(old_manifest)).hexdigest(),
        "currentSelectedIdentitySHA256": hashlib.sha256(canonical(current_manifest)).hexdigest(),
        "nonAtimeIdentitySHA256": hashlib.sha256(canonical(non_atime)).hexdigest(),
    }
    for key, digest in checks.items():
        need(_sha(artifact[key]) and artifact[key] == digest,
             "whole complete identity manifest equality: " + key)
    for path, row in expected.items():
        guard()
        need(_nine(current[path]) == _nine(row["destinationIdentity"]),
             "all nine original non-atime fields remain exact")
        row["destinationIdentity"] = current[path]
    return {**checks, "transitionCount": len(transitions),
            "selectedEntries": EXPECTED_ENTRIES, "fields": list(FIELDS),
            "allNineOriginalFieldsExact": True,
            "allCurrentTenFieldsRequired": True,
            "unlistedAtimeChangesAllowed": False}


def _observer_directory_transition(reader, transition_pin, observation):
    transition_pin = _pin(transition_pin, OBSERVER_DIRECTORY_TRANSITION, SUMMARY_CAP)
    need(transition_pin == OBSERVER_DIRECTORY_TRANSITION_PIN,
         "exact separately retained original directory diagnostic is mandatory")
    raw, record = reader.read_pin(transition_pin, OBSERVER_DIRECTORY_TRANSITION, SUMMARY_CAP)
    diagnostic = _strict_json(raw)
    need(type(diagnostic) is dict and set(diagnostic) == {
        "actual", "cacheBytesRead", "differences", "directoryListings", "expected",
        "path", "schema", "writes"} and
        diagnostic["schema"] == OBSERVER_DIRECTORY_TRANSITION_SCHEMA and
        diagnostic["path"] == OBSERVATION, "closed original directory diagnostic")
    for key in ("cacheBytesRead", "directoryListings", "writes"):
        need(type(diagnostic[key]) is int and diagnostic[key] == 0,
             "original diagnostic is only the retained exact lstat observation")
    old = _identity(diagnostic["expected"])
    current = _identity(diagnostic["actual"])
    need(old == _identity(observation["ownedDirectoryIdentity"]) and
         _nine(current) == _nine(old) and current[7] != old[7],
         "original summary and all nine original directory fields remain exact")
    differences = diagnostic["differences"]
    need(type(differences) is list and len(differences) == 1 and
         type(differences[0]) is dict and set(differences[0]) == {"after", "before", "field"} and
         type(differences[0]["before"]) is int and type(differences[0]["after"]) is int and
         differences[0] == {"before": old[7], "after": current[7], "field": "atimeNS"},
         "only the precise separately observed directory atime transition is admitted")
    validation = {
        "path": OBSERVATION, "originalIdentity": list(old), "currentIdentity": list(current),
        "changedFields": ["atime_ns"], "allNineOriginalFieldsExact": True,
        "allCurrentTenFieldsRequired": True, "unlistedAtimeChangesAllowed": False,
        "causeEstablished": False, "originalObservationSummaryRewritten": False,
        "closedObserverNames": ["metadata-transitions.json", "observer.py"],
        "bothOriginalControlsWholeHashRequired": True,
    }
    return record, validation


def _load_controls(reader, observation_pin, map_pin, directory_transition_pin, source_pin=None):
    library = reader.read_source(source_pin)
    custody, custody_record = reader.whole_custody()
    selected = reader.select_entries(custody)
    observation_pin = _pin(observation_pin, OBSERVATION_SUMMARY, SUMMARY_CAP)
    need(observation_pin == OBSERVATION_SUMMARY_PIN,
         "exact original provider-delivered summary bytes including its absent final LF")
    raw, observation_record = reader.read_pin(
        observation_pin, OBSERVATION_SUMMARY, SUMMARY_CAP)
    observation = _strict_json(raw)
    expected_observation_keys = {
        "schema", "status", "cacheAdmission", "cacheBytesRead", "directoryListings",
        "children", "initialLstatCalls", "finalLstatCalls", "observationDirectory",
        "ownedDirectoryCreated", "allCurrentTenFieldsStableAtCompletion",
        "originalCacheMutations", "observerSource", "metadataArtifact", "custody",
        "transitionCount", "oldSelectedIdentitySHA256", "currentSelectedIdentitySHA256",
        "all6513NonAtimeFieldsExact", "ownedDirectoryIdentity", "utc", "elapsedSeconds",
    }
    need(type(observation) is dict and set(observation) == expected_observation_keys and
         observation["schema"] == OBSERVATION_SCHEMA and
         observation["status"] == OBSERVATION_PASS and
         observation["cacheAdmission"] is False and
         observation["ownedDirectoryCreated"] is True and
         observation["allCurrentTenFieldsStableAtCompletion"] is True and
         observation["all6513NonAtimeFieldsExact"] is True and
         observation["observationDirectory"] == OBSERVATION,
         "complete successful final metadata observer summary is mandatory")
    for key in ("cacheBytesRead", "directoryListings", "children", "originalCacheMutations"):
        need(type(observation[key]) is int and observation[key] == 0,
             "metadata observer has no cache-byte/runtime authority: " + key)
    for key in ("initialLstatCalls", "finalLstatCalls"):
        need(type(observation[key]) is int and observation[key] == EXPECTED_ENTRIES,
             "both complete observer metadata passes are required")
    need(type(observation["utc"]) is str and
         re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", observation["utc"]) is not None and
         _finite_number(observation["elapsedSeconds"]), "bounded observer timing fields")
    need(observation["custody"] == custody_record, "whole observer/custody physical join")
    for key in ("observerSource", "metadataArtifact"):
        need(type(observation[key]) is dict and set(observation[key]) ==
             {"path", "bytes", "sha256", "identity"}, "complete observed output pin")
        _identity(observation[key]["identity"])
    need(_pin_only(observation["observerSource"]) ==
         {"path": OBSERVER_SOURCE, "bytes": OBSERVER_BYTES, "sha256": OBSERVER_SHA},
         "exact known observer2 executed source")
    _, observer_record = reader.read_pin(
        _pin_only(observation["observerSource"]), OBSERVER_SOURCE, SUMMARY_CAP,
        observation["observerSource"]["identity"])
    need(observer_record == observation["observerSource"], "exact retained observer source bytes/identity")
    map_pin = _pin(map_pin, TRANSITION_MAP, MAP_CAP - 1)
    need(map_pin == _pin_only(observation["metadataArtifact"]),
         "independently supplied whole map pin equals successful final observation")
    raw, map_record = reader.read_pin(map_pin, TRANSITION_MAP, MAP_CAP - 1,
                                      observation["metadataArtifact"]["identity"])
    need(map_record == observation["metadataArtifact"], "exact retained map bytes/identity")
    artifact = _strict_json(raw)
    expected_map_keys = {
        "schema", "status", "custody", "fields", "entryCountExpected", "lstatCalls",
        "cacheBytesRead", "directoryListings", "mutations", "cacheAdmission",
        "atimeTransitions", "oldSelectedIdentitySHA256", "currentSelectedIdentitySHA256",
        "nonAtimeIdentitySHA256", "all6513NonAtimeFieldsExact", "transitionCount",
        "utc", "elapsedSecondsBeforeArtifact",
    }
    need(type(artifact) is dict and set(artifact) == expected_map_keys and
         artifact["schema"] == MAP_SCHEMA and artifact["status"] == MAP_STATUS and
         artifact["custody"] == custody_record and artifact["fields"] == list(FIELDS) and
         type(artifact["entryCountExpected"]) is int and
         artifact["entryCountExpected"] == EXPECTED_ENTRIES and
         type(artifact["lstatCalls"]) is int and artifact["lstatCalls"] == EXPECTED_ENTRIES and
         artifact["all6513NonAtimeFieldsExact"] is True and artifact["cacheAdmission"] is False,
         "exact pending map requires its separately successful final observer")
    for key in ("cacheBytesRead", "directoryListings", "mutations"):
        need(type(artifact[key]) is int and artifact[key] == 0,
             "metadata map confers no byte admission")
    need(type(artifact["utc"]) is str and
         re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", artifact["utc"]) is not None and
         _finite_number(artifact["elapsedSecondsBeforeArtifact"]), "bounded map timing fields")
    transition_validation = _transition_rows(selected, artifact, reader.guard)
    for key in ("transitionCount", "oldSelectedIdentitySHA256", "currentSelectedIdentitySHA256"):
        need(observation[key] == transition_validation[key],
             "successful observation closes the exact transition material")
    directory_transition, directory_validation = _observer_directory_transition(
        reader, directory_transition_pin, observation)
    reader.check_observer_directory(directory_validation["currentIdentity"], observer_record, map_record)
    reader.check_controls()
    return {
        "librarySource": library, "custody": custody_record,
        "observationSummary": observation_record, "metadataMap": map_record,
        "observerSource": observer_record, "observerDirectoryTransition": directory_transition,
        "observerDirectoryIdentity": list(directory_validation["currentIdentity"]),
        "observerDirectoryTransitionValidation": directory_validation,
        "transitionValidation": transition_validation, "selected": selected,
    }


def _root_material(root):
    result = dict(root)
    result.pop("wholeFileHashesJoined", None)
    result.pop("finalFullInventoryEqual", None)
    return result


def _union_summary(reader, union, selected):
    conflicts = []
    duplicate_files = 0
    identical_duplicates = 0
    for rel, entries in union.items():
        reader.guard()
        if len(entries) > 1:
            duplicate_files += len(entries) - 1
            pins = {(r["bytes"], r["sha256"]) for r in entries}
            if len(pins) == 1:
                identical_duplicates += len(entries) - 1
            else:
                conflicts.append({"relativePath": rel, "copies": entries})
    return {
        "distinctFileNames": len(union), "duplicateFileNamesBeyondFirst": duplicate_files,
        "byteIdenticalDuplicatesBeyondFirst": identical_duplicates,
        "differingFileNames": len(conflicts), "differingFilesFirst12": conflicts[:12],
        "allDifferingFilesCanonicalSHA256": hashlib.sha256(canonical(conflicts)).hexdigest(),
        "firstCopyLogicalBytes": sum(entries[0]["bytes"] for entries in union.values()),
        "order": [s["path"] for s in selected],
        "goActionKeyCompatibilityClaim": False, "newOriginOnly": True,
    }, sum(bool(re.fullmatch("[0-9a-f]{2}/[0-9a-f]{64}-d", c["relativePath"]))
           for c in conflicts)


def _byte_admit(observation_pin, map_pin, directory_transition_pin, checkpoint):
    reader = _make_reader(checkpoint)
    try:
        controls = _load_controls(reader, observation_pin, map_pin, directory_transition_pin)
        selected = controls.pop("selected")
        union, before_seen, roots = {}, set(), []
        for spec in selected:
            roots.append(reader.walk(spec, "before", before_seen, union, hash_files=True))
        need((reader.counts["before"], reader.counts["hashedFiles"], reader.counts["hashedBytes"]) ==
             (EXPECTED_ENTRIES, EXPECTED_FILES, EXPECTED_LOGICAL_BYTES) and
             len(before_seen) == EXPECTED_ENTRIES, "whole exact byte admission totals")
        union_summary, conflicts = _union_summary(reader, union, selected)
        after_seen = set()
        for index, spec in enumerate(selected):
            after = reader.walk(spec, "after", after_seen, {}, hash_files=False)
            need(_root_material(after) == _root_material(roots[index]),
                 "full current names/metadata/xattrs unchanged after bytes")
            roots[index]["finalFullInventoryEqual"] = True
        need(reader.counts["after"] == EXPECTED_ENTRIES and len(after_seen) == EXPECTED_ENTRIES,
             "complete final metadata closure")
        reader.check_observer_directory(controls["observerDirectoryIdentity"],
                                        controls["observerSource"], controls["metadataMap"])
        reader.check_controls()
        reader.guard()
        result = {
            "schema": ORIGIN_SCHEMA, "status": ORIGIN_PASS, **controls,
            "limits": dict(LIMITS), "inputScope": [s[2] for s in SPECS],
            "roots": roots, "unionCacheLayout": union_summary,
            "counts": dict(reader.counts), "elapsedSeconds": time.monotonic() - reader.started,
            "all6513CurrentTenFieldsExact": True, "all6513OldNineNonAtimeFieldsExact": True,
            "all5742WholeFileSHA256Exact": True, "allCurrentCopyMetadataAndXattrsUnchanged": True,
            "allSourceRootsPhysicalSingleDevice": True, "onlyExplicitAtimeTransitionsApplied": True,
            "originalCustodyRewritten": False, "copiedPayloadEmitted": False,
            "projectWrites": 0, "children": 0, "mountsOrCacheMutations": 0,
            "oldRunRootsRead": False, "originalOverlayRestorationClaim": False,
            "cacheHitOrBuildFitClaim": False, "samePathDataConflicts": conflicts,
            "inputsBeforeAfterExact": True,
        }
        need(len(canonical(result)) <= OUTPUT_CAP, "bounded complete byte admission receipt")
        reader.guard()
        return result
    finally:
        reader.close_all()


_ORIGIN_KEYS = {
    "schema", "status", "librarySource", "custody", "observationSummary", "metadataMap",
    "observerSource", "observerDirectoryIdentity", "observerDirectoryTransition",
    "observerDirectoryTransitionValidation", "transitionValidation", "limits",
    "inputScope", "roots", "unionCacheLayout", "counts", "elapsedSeconds",
    "all6513CurrentTenFieldsExact", "all6513OldNineNonAtimeFieldsExact",
    "all5742WholeFileSHA256Exact", "allCurrentCopyMetadataAndXattrsUnchanged",
    "allSourceRootsPhysicalSingleDevice", "onlyExplicitAtimeTransitionsApplied",
    "originalCustodyRewritten", "copiedPayloadEmitted", "projectWrites", "children",
    "mountsOrCacheMutations", "oldRunRootsRead", "originalOverlayRestorationClaim",
    "cacheHitOrBuildFitClaim", "samePathDataConflicts", "inputsBeforeAfterExact",
}
_ROOT_KEYS = {
    "path", "custodyCohort", "custodyPrefix", "rootIdentity", "entries", "files", "directories",
    "logicalFileBytes", "allocatedFileBytes", "allocatedDirectoryBytes",
    "actualInventorySHA256", "layout", "otherNamesFirst24", "copyMembersWithXattrs",
    "actualCopyXattrs", "wholeFileHashesJoined", "finalFullInventoryEqual",
}
_CONTROL_KEYS = ("librarySource", "custody", "observationSummary", "metadataMap",
                 "observerSource", "observerDirectoryTransition")


def _validate_origin(receipt, controls):
    need(type(receipt) is dict and set(receipt) == _ORIGIN_KEYS and
         receipt["schema"] == ORIGIN_SCHEMA and receipt["status"] == ORIGIN_PASS,
         "an exact successful current-v3 byte admission receipt is mandatory")
    need(receipt["limits"] == LIMITS and
         all(type(value) is int for value in receipt["limits"].values()) and
         receipt["inputScope"] == [s[2] for s in SPECS],
         "same finite original byte admission policy and three fixed roots")
    for key in _CONTROL_KEYS + ("observerDirectoryIdentity", "observerDirectoryTransitionValidation",
                                "transitionValidation"):
        need(receipt[key] == controls[key], "whole current receipt/control correspondence: " + key)
    for key in ("all6513CurrentTenFieldsExact", "all6513OldNineNonAtimeFieldsExact",
                "all5742WholeFileSHA256Exact", "allCurrentCopyMetadataAndXattrsUnchanged",
                "allSourceRootsPhysicalSingleDevice", "onlyExplicitAtimeTransitionsApplied",
                "inputsBeforeAfterExact"):
        need(receipt[key] is True, "complete prior byte admission requirement: " + key)
    for key in ("originalCustodyRewritten", "copiedPayloadEmitted", "oldRunRootsRead",
                "originalOverlayRestorationClaim", "cacheHitOrBuildFitClaim"):
        need(receipt[key] is False, "prior byte admission must not confer unrelated authority")
    for key in ("projectWrites", "children", "mountsOrCacheMutations"):
        need(type(receipt[key]) is int and receipt[key] == 0, "read-only original admission")
    need(type(receipt["counts"]) is dict and set(receipt["counts"]) ==
         {"before", "after", "hashedBytes", "hashedFiles"} and
         all(type(value) is int for value in receipt["counts"].values()) and
         receipt["counts"] == {"before": EXPECTED_ENTRIES, "after": EXPECTED_ENTRIES,
                               "hashedBytes": EXPECTED_LOGICAL_BYTES, "hashedFiles": EXPECTED_FILES},
         "actual complete 5742-file byte proof and both6513 metadata passes")
    need(_finite_number(receipt["elapsedSeconds"]) and receipt["elapsedSeconds"] < WALL_SECONDS,
         "prior exact byte-admission duration within original limit")
    roots = receipt["roots"]
    need(type(roots) is list and len(roots) == len(SPECS), "exact prior three-root proof")
    for spec, root in zip(controls["selected"], roots):
        need(type(root) is dict and set(root) == _ROOT_KEYS and
             root["path"] == spec["path"] and root["custodyCohort"] == spec["name"] and
             root["custodyPrefix"] == spec["prefix"] and
             root["rootIdentity"] == spec["rows"][""]["destinationIdentity"] and
             root["wholeFileHashesJoined"] is True and root["finalFullInventoryEqual"] is True and
             _sha(root["actualInventorySHA256"]), "complete exact prior root admission")
        expected_files = sum(row["kind"] == "file" for row in spec["rows"].values())
        expected_dirs = len(spec["rows"]) - expected_files
        expected_bytes = sum(row["destinationIdentity"][6] for row in spec["rows"].values()
                             if row["kind"] == "file")
        need((root["entries"], root["files"], root["directories"], root["logicalFileBytes"]) ==
             (len(spec["rows"]), expected_files, expected_dirs, expected_bytes),
             "all prior root counts and byte totals equal the exact custody selection")
        for key in ("entries", "files", "directories", "logicalFileBytes",
                    "allocatedFileBytes", "allocatedDirectoryBytes", "copyMembersWithXattrs"):
            need(type(root[key]) is int and root[key] >= 0, "closed prior root integer field")
        need(type(root["layout"]) is dict and set(root["layout"]) ==
             {"action", "data", "test", "trim", "other"} and
             all(type(value) is int and value >= 0 for value in root["layout"].values()) and
             sum(root["layout"].values()) == expected_files and
             type(root["otherNamesFirst24"]) is list and len(root["otherNamesFirst24"]) <= 24 and
             all(type(value) is str for value in root["otherNamesFirst24"]) and
             type(root["actualCopyXattrs"]) is dict and len(root["actualCopyXattrs"]) <= 32,
             "bounded complete root layout/xattr material")
    need(type(receipt["samePathDataConflicts"]) is int and receipt["samePathDataConflicts"] >= 0 and
         type(receipt["unionCacheLayout"]) is dict and
         receipt["unionCacheLayout"]["order"] == [s[2] for s in SPECS] and
         receipt["unionCacheLayout"]["goActionKeyCompatibilityClaim"] is False and
         receipt["unionCacheLayout"]["newOriginOnly"] is True,
         "byte proof remains a new plain origin without Go cache semantics")


class PlainCacheOrigin:
    """Reuse one pinned actual byte proof through complete strict metadata checks.

    The parent must validate library_source_pin before importing this module,
    qualify the original byte-admission process, and own its runtime/resource
    policy. checkpoint is a required no-argument guard which returns None or raises.
    No current metadata or runtime acceptance is granted by construction alone.
    """

    def __init__(self, origin_receipt_pin, library_source_pin, checkpoint):
        need(callable(checkpoint), "explicit parent checkpoint callback")
        self._checkpoint = checkpoint
        self._failed = False
        self._active = False
        self._cycles = 0
        self._passes = 0
        self._last_before = None
        self._last_after = None
        reader = _make_reader(checkpoint)
        try:
            origin_receipt_pin = _pin(origin_receipt_pin, ORIGIN_RECEIPT, OUTPUT_CAP)
            library_source_pin = _pin(library_source_pin, LIBRARY_PATH, SOURCE_CAP)
            raw, origin_record = reader.read_pin(origin_receipt_pin, ORIGIN_RECEIPT, OUTPUT_CAP)
            receipt = _strict_json(raw)
            need(type(receipt) is dict and set(receipt) == _ORIGIN_KEYS,
                 "closed successful byte receipt before any derived locator use")
            for key in ("observationSummary", "metadataMap", "observerDirectoryTransition"):
                need(type(receipt[key]) is dict and set(receipt[key]) ==
                     {"path", "bytes", "sha256", "identity"}, "closed pinned producer input record")
            controls = _load_controls(reader, _pin_only(receipt["observationSummary"]),
                                      _pin_only(receipt["metadataMap"]),
                                      _pin_only(receipt["observerDirectoryTransition"]), library_source_pin)
            _validate_origin(receipt, controls)
            reader.check_controls()
            reader.guard()
            self._selected = controls["selected"]
            self._baseline_roots = copy.deepcopy(receipt["roots"])
            self._transition = copy.deepcopy(controls["transitionValidation"])
            self._observer_directory = list(controls["observerDirectoryIdentity"])
            self._observer_transition = copy.deepcopy(controls["observerDirectoryTransitionValidation"])
            self._input_pins = {key: copy.deepcopy(controls[key]) for key in _CONTROL_KEYS}
            self._input_pins["originReceipt"] = copy.deepcopy(origin_record)
            self._admission_counts = dict(receipt["counts"])
        except BaseException:
            self._failed = True
            raise
        finally:
            reader.close_all()

    @property
    def input_pins(self):
        return copy.deepcopy(self._input_pins)

    def _verify(self, phase):
        reader = None
        try:
            need(not self._failed, "failed origin object cannot be reused")
            need(phase in ("before", "after") and
                 ((phase == "before" and not self._active) or (phase == "after" and self._active)),
                 "paired complete before/after verification calls")
            reader = _make_reader(self._checkpoint)
            reader.check_control_records(self._input_pins.values())
            reader.check_observer_directory(self._observer_directory,
                                            self._input_pins["observerSource"], self._input_pins["metadataMap"])
            seen, roots = set(), []
            for spec, expected in zip(self._selected, self._baseline_roots):
                root = reader.walk(spec, "before", seen, {}, hash_files=False)
                need(_root_material(root) == _root_material(expected),
                     "complete current names/ten-fields/all-xattrs equal the actual byte proof")
                roots.append({"path": root["path"], "rootIdentity": root["rootIdentity"],
                              "entries": root["entries"],
                              "actualInventorySHA256": root["actualInventorySHA256"]})
            need(reader.counts == {"before": EXPECTED_ENTRIES, "after": 0,
                                   "hashedBytes": 0, "hashedFiles": 0} and
                 len(seen) == EXPECTED_ENTRIES, "complete metadata-only pass without byte replay")
            reader.check_control_records(self._input_pins.values())
            reader.check_observer_directory(self._observer_directory,
                                            self._input_pins["observerSource"], self._input_pins["metadataMap"])
            reader.guard()
            observation = {
                "phase": phase, "entries": EXPECTED_ENTRIES, "roots": roots,
                "cacheBytesRead": 0, "cacheFilesRehashed": 0,
                "allNamesMetadataAndXattrsExact": True, "allInputMetadataExact": True,
                "elapsedSeconds": time.monotonic() - reader.started,
                "originReceipt": copy.deepcopy(self._input_pins["originReceipt"]),
                "metadataMap": copy.deepcopy(self._input_pins["metadataMap"]),
                "testOrNativeAcceptance": False,
            }
            need(len(canonical(observation)) <= OUTPUT_CAP, "bounded metadata verification result")
            reader.guard()
            reader.close_all()
            reader = None
            self._passes += 1
            if phase == "before":
                self._active = True
                self._last_before = copy.deepcopy(observation)
            else:
                self._active = False
                self._cycles += 1
                self._last_after = copy.deepcopy(observation)
            return observation
        except BaseException:
            self._failed = True
            raise
        finally:
            if reader is not None:
                reader.close_all()

    def verify_before(self):
        return self._verify("before")

    def verify_after(self):
        return self._verify("after")

    def summary(self):
        if self._failed:
            status = "FAILED_CURRENT_METADATA_REUSE"
        elif self._active:
            status = "BEFORE_ONLY_NOT_QUALIFIED"
        elif self._cycles:
            status = "PAIRED_CURRENT_METADATA_VERIFIED_NO_BYTE_REPLAY"
        else:
            status = "PINNED_PRIOR_BYTE_PROOF_NOT_CURRENT_METADATA_VERIFICATION"
        result = {
            "schema": "pinkha-fixed-plain-cache-origin-reuse-v2", "status": status,
            "completedPairs": self._cycles, "completeMetadataPasses": self._passes,
            "beforeAwaitingAfter": self._active, "failed": self._failed,
            "priorActualByteAdmissionCounts": dict(self._admission_counts),
            "transitionValidation": copy.deepcopy(self._transition),
            "observerDirectoryTransitionValidation": copy.deepcopy(self._observer_transition),
            "inputPins": self.input_pins, "lastBefore": copy.deepcopy(self._last_before),
            "lastAfter": copy.deepcopy(self._last_after), "cacheBytesReplayed": 0,
            "projectWrites": 0, "cacheMutations": 0, "children": 0,
            "oldRunRootsRead": False, "runtimeRelease": False,
            "parentOwnsActualAdmissionAndResourceQualification": True,
        }
        need(len(canonical(result)) <= OUTPUT_CAP, "bounded current metadata summary")
        return result


def _cli(argv):
    started = time.monotonic()
    deadline = started + WALL_SECONDS
    result = {"schema": ORIGIN_SCHEMA, "status": "FAIL", "projectWrites": 0,
              "children": 0, "mountsOrCacheMutations": 0, "copiedPayloadEmitted": False}
    exit_code = 1

    def checkpoint():
        if time.monotonic() >= deadline:
            raise TimeoutError("fixed standalone byte-admission deadline")

    def interrupted(signum, _frame):
        raise TimeoutError("fixed observer signal " + str(signum))

    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
        resource.setrlimit(resource.RLIMIT_AS, (268435456, 268435456))
        resource.setrlimit(resource.RLIMIT_CPU, (40, 45))
        for sig in (signal.SIGALRM, signal.SIGTERM, signal.SIGINT, signal.SIGXCPU):
            signal.signal(sig, interrupted)
        signal.setitimer(signal.ITIMER_REAL, WALL_SECONDS)
        need(not sys.flags.optimize and sys.flags.isolated and sys.dont_write_bytecode and
             os.geteuid() == 0 and os.path.abspath(__file__) == LIBRARY_PATH,
             "fixed isolated unoptimized no-bytecode root source entry")
        need(len(argv) == 12 and argv[::2] == [
            "--observation-bytes", "--observation-sha256",
            "--metadata-map-bytes", "--metadata-map-sha256",
            "--observer-directory-transition-bytes", "--observer-directory-transition-sha256"],
            "all three exact public input pins are mandatory")
        for index in (1, 5, 9):
            need(argv[index].isdecimal() and str(int(argv[index])) == argv[index],
                 "canonical positive pin byte count")
        observation_pin = _pin({"path": OBSERVATION_SUMMARY, "bytes": int(argv[1]),
                                "sha256": argv[3]}, OBSERVATION_SUMMARY, SUMMARY_CAP)
        map_pin = _pin({"path": TRANSITION_MAP, "bytes": int(argv[5]),
                       "sha256": argv[7]}, TRANSITION_MAP, MAP_CAP - 1)
        directory_transition_pin = _pin(
            {"path": OBSERVER_DIRECTORY_TRANSITION, "bytes": int(argv[9]), "sha256": argv[11]},
            OBSERVER_DIRECTORY_TRANSITION, SUMMARY_CAP)
        result = _byte_admit(observation_pin, map_pin, directory_transition_pin, checkpoint)
        checkpoint()
        raw = canonical(result)
        need(len(raw) <= OUTPUT_CAP, "bounded complete standalone receipt")
        checkpoint()
        sys.stdout.buffer.write(raw)
        sys.stdout.buffer.flush()
        checkpoint()
        exit_code = 0
    except BaseException as error:
        failed = {"schema": ORIGIN_SCHEMA, "status": "FAIL",
                  "error": {"type": type(error).__name__, "message": str(error)[:2048]},
                  "elapsedSeconds": time.monotonic() - started,
                  "projectWrites": 0, "children": 0, "mountsOrCacheMutations": 0,
                  "copiedPayloadEmitted": False, "noSuccessfulOriginReceipt": True}
        raw = canonical(failed)
        if len(raw) > OUTPUT_CAP:
            raw = canonical({"schema": ORIGIN_SCHEMA, "status": "FAIL_OUTPUT_CAP",
                             "noSuccessfulOriginReceipt": True})
        try:
            sys.stdout.buffer.write(raw)
            sys.stdout.buffer.flush()
        except BaseException:
            pass
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    return exit_code


if __name__ == "__main__":
    sys.exit(_cli(sys.argv[1:]))
