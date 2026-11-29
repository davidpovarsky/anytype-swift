import os, sys
sys.dont_write_bytecode = True
import base64, collections, contextlib, gzip, hashlib, json, resource, signal, stat, time, zlib

# One exact completed metadata cache only. This program preserves bytes; it never
# unlinks, truncates, restores, retires, launches children, or grants retirement.
START = time.monotonic()
WORK_DEADLINE, FINAL_DEADLINE = START + 45.0, START + 60.0
ROOT_FLOOR, DEV_FLOOR, INITIAL_DEV_RESERVE = 1073741824, 536870912, 16777216
MAX_ENTRIES, MAX_DEPTH = 20000, 6
MAX_RAW, MAX_GZIP, MAX_CANDIDATE, MAX_OWNED = 12582912, 8388608, 262144, 16777216
MAX_STDOUT, MAX_FILE, MAX_XATTR_TOTAL = 32768, 1048576, 1048576
FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC | os.O_NONBLOCK
VAR_LIB_OWNER = [2049, 83657, 16877, 0, 0]
SOURCE_ROOT = "/var/lib/pinkha-w1-structural-integrations22-20261128-metadata1/cache"
SOURCE_PARENT_NAME = b"pinkha-w1-structural-integrations22-20261128-metadata1"
SOURCE_PARENT_META = [2049, 2892439, 16832, 0, 0, 7, 4096, 8,
                      "1795905916362317162", "1795905916360317150", "1795905916360317150"]
SOURCE_ROOT_META = [2049, 2892447, 16832, 0, 0, 258, 4096, 8,
                    "1795905904387247646", "1795905904235420284", "1795905904235420284"]
CENSUS_BYTES = 310851
CENSUS_SHA256 = "f081f1e0382e7a38c79b6c369fb7e89c99b973d6ce0bcaeb55889def9466c59f"
EXPECTED_TOTALS = {"allLogicalBytes": 5329187, "allocatedBytes": 7753728,
                   "chargedBytes": 7753728, "directories": 257,
                   "entriesIncludingRoot": 1016, "regularFiles": 759,
                   "regularLogicalBytes": 4276515}
DESTINATION_PARENT = "/mnt/development/projects/evidence"
DESTINATION_NAME = b"pinkha-c-metadata767-cache-custody-20261129-attempt1"
DESTINATION = DESTINATION_PARENT + "/" + DESTINATION_NAME.decode("ascii")
ARCHIVE_NAME, CANDIDATE_NAME = b"cache-custody.json.gz", b"candidate.json"
ARCHIVE_SCHEMA = "pinkha-metadata767-cache-lossless-custody-v1"
CANDIDATE_SCHEMA = "pinkha-metadata767-cache-custody-candidate-v1"
FINAL_SCHEMA = "pinkha-metadata767-cache-custody-original-result-v1"
PROVISIONAL = "PROVISIONAL_COMPLETE_CACHE_CUSTODY_NOT_RETIREMENT_AUTHORITY"
PASS = "PASS_COMPLETE_CACHE_CUSTODY_REQUIRES_ORIGINAL_JOB_AND_ROOT_READBACK"
METADATA_FIELDS = ["dev", "ino", "mode", "uid", "gid", "nlink", "size", "blocks",
                   "atime_ns_decimal", "mtime_ns_decimal", "ctime_ns_decimal"]
REFERENCES = {
    "censusSource": {"gitBlob": "b602909f31152a8ae6c92502cb2b29d7ac9cefc2",
                     "bytes": 15367, "sha256": "649e44156c334468cc846a61eeeb744f4c8ac95dd59ae8d378ee9c23002ca79e"},
    "actualCensusStdout": {"gitBlob": "d36d2bcd01b7143e4956932753ccaa34a95c6e52",
                          "bytes": 8693, "sha256": "8851a07183a0aecac2fb6d4637167c6d57e955d526455bde5f1c0ee59da6bf26"},
    "actualCensusQualification": {"gitBlob": "879eae0a83239e7a0a6045911285759b57b1756f",
                                 "bytes": 2124, "sha256": "90b3e61b3e910657a9c633ff6a12b4376f102af6cd33f8e992e8999c9a5fb80e"},
    "declaredDependencyReview": {"gitBlob": "44f0446cee5d927d67f9fb353dbe778be1c3de28",
                                "bytes": 12608, "sha256": "053e177aadc1c448503f9f6b67136f0a4cc6a703d8130f53e95bf6e4715d7b2f"},
    "consumerSource": {"gitBlob": "390352c1a0593f31db7d0b616837bc7dcb69dca9",
                       "bytes": 15957, "sha256": "b2eb3fdf50885056e84bf7cf7f326a13309218eea3ae1bf21e1f89369e620adb"},
    "closedHistoricalJobReferenceOnly": "job_8e8ff42532bb",
    "closedHistoricalEvidenceCommit": "98dbdf986e0ca32bbabb48ca6224457490b0e677"
}
LIMITS = {"workSeconds": 45, "totalSeconds": 60, "outerSecondsRequired": 75,
          "addressSpaceBytes": 268435456, "sampledRSSBytes": 134217728,
          "fds": 32, "cpuSoftSeconds": 45, "cpuHardSeconds": 60,
          "rootLiveFloorBytes": ROOT_FLOOR, "developmentLiveFloorBytes": DEV_FLOOR,
          "initialDevelopmentReservationBytes": INITIAL_DEV_RESERVE,
          "rawArchiveBytes": MAX_RAW, "gzipBytes": MAX_GZIP,
          "candidateBytes": MAX_CANDIDATE, "ownedAllocationBytes": MAX_OWNED,
          "stdoutBytes": MAX_STDOUT, "sourceEntries": 1016, "sourceFiles": 759,
          "sourcePayloadBytes": 4276515, "sourceDepth": MAX_DEPTH,
          "xattrsPerEntry": 32, "xattrNameBytes": 255,
          "xattrValueBytes": 65536, "xattrAggregateBytes": MAX_XATTR_TOTAL}
_final_phase = False
_terminal_started = False
_last_resources = None
_resource_samples = []
_close_errors = []
_created = []
_file_pins = {}
_owned_fd = None
_root_fd_for_resources = None
_dev_fd_for_resources = None
_payload_bytes = 0
_payload_files = 0
_bytes_written = 0

def require(value, message):
    if not value:
        raise RuntimeError(message)

def deadline_check():
    require(time.monotonic() < (FINAL_DEADLINE if _final_phase else WORK_DEADLINE),
            "bounded custody phase deadline")

def timeout(signum, frame):
    raise TimeoutError("bounded custody phase alarm")

def resource_check(force=False, reserve_bytes=0):
    global _last_resources
    deadline_check()
    require(type(reserve_bytes) is int and 0 <= reserve_bytes <= MAX_OWNED,
            "finite explicit allocation reservation")
    require(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 < 134217728,
            "128 MiB sampled self RSS bound")
    now = time.monotonic()
    if force or reserve_bytes or _last_resources is None or now - _last_resources >= 0.25:
        values = {}
        for label, fd, path in (("root", _root_fd_for_resources, "/"),
                                ("development", _dev_fd_for_resources, "/mnt/development")):
            v = os.fstatvfs(fd) if fd is not None else os.statvfs(path)
            values[label] = v.f_bavail * v.f_frsize
        require(len(_resource_samples) < 512, "bounded resource observations")
        _resource_samples.append(values)
        _last_resources = now
        require(values["root"] >= ROOT_FLOOR, "unchanged independent live ROOT floor")
        require(values["development"] >= DEV_FLOOR + reserve_bytes,
                "unchanged independent live DEV floor plus explicit reservation")

def close_all(handles):
    for fd in reversed(handles):
        try:
            os.close(fd)
        except BaseException as error:
            if len(_close_errors) < 32:
                _close_errors.append({"fd": fd, "type": type(error).__name__})
    handles.clear()

def descriptor_snapshot():
    result = []
    with os.scandir("/proc/self/fd") as iterator:
        for entry in iterator:
            deadline_check()
            require(len(result) < 32, "bounded self FD discovery")
            require(entry.name.isdecimal(), "ordinary self FD number")
            result.append(int(entry.name))
    present = []
    for fd in sorted(result):
        try:
            s = os.fstat(fd)
        except OSError as error:
            require(error.errno == 9, "only the closed scandir descriptor may disappear")
            continue
        present.append([fd, s.st_dev, s.st_ino, stat.S_IFMT(s.st_mode)])
    return present


def metadata(s):
    # Exact decimal nanoseconds survive provider/JavaScript JSON handling.
    return [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid, s.st_nlink,
            s.st_size, s.st_blocks, str(s.st_atime_ns), str(s.st_mtime_ns), str(s.st_ctime_ns)]

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")

def b64(value):
    return base64.b64encode(value).decode("ascii")

def owner(s):
    return metadata(s)[:5]

def check_directory(s, private=False):
    require(stat.S_ISDIR(s.st_mode), "ordinary physical directory")
    require(s.st_dev == VAR_LIB_OWNER[0], "same ROOT filesystem")
    require(s.st_uid == 0 and s.st_gid == 0, "Root-owned directory")
    require(not (s.st_mode & 0o7022), "no special bits or exposed write mode")
    if private:
        require(stat.S_IMODE(s.st_mode) == 0o700, "private metadata job parent")

def names(fd, discovery=None):
    found = []
    with os.scandir(fd) as iterator:
        for entry in iterator:
            resource_check()
            require(len(found) < MAX_ENTRIES, "bounded directory-name discovery")
            value = os.fsencode(entry.name)
            require(0 < len(value) <= 255 and value not in (b".", b"..")
                    and b"/" not in value and b"\x00" not in value, "single raw child name")
            if discovery is not None:
                require(discovery["discovered"] < MAX_ENTRIES,
                        "combined entry bound before name-list growth")
                discovery["discovered"] += 1
            found.append(value)
    found.sort()
    require(len(set(found)) == len(found), "unique physical directory names")
    return found

def open_directory(parent_fd, name, expected=None, private=False):
    before = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
    check_directory(before, private)
    if expected is not None:
        require(owner(before) == expected, "exact independently pinned directory owner")
    fd = os.open(name, FLAGS, dir_fd=parent_fd)
    try:
        require(metadata(os.fstat(fd)) == metadata(before), "opened directory full identity")
        return fd, metadata(before)
    except BaseException:
        os.close(fd)
        raise

def scan_cache(parent_fd, root_fd, root_before, state):
    rows, largest = [], []
    totals = collections.Counter()

    def add_row(parts, s, kind, child_names=None):
        resource_check()
        require(s.st_dev == VAR_LIB_OWNER[0], "no nested foreign filesystem")
        require(s.st_uid == 0 and s.st_gid == 0, "Root-owned cache entry")
        require(not (s.st_mode & 0o7022), "no special bits or exposed write mode")
        require(s.st_size >= 0 and s.st_blocks >= 0, "nonnegative accounting")
        key = (s.st_dev, s.st_ino)
        require(key not in state["inodes"], "no inode aliases within or across the two caches")
        state["inodes"].add(key)
        if kind == "file":
            require(stat.S_ISREG(s.st_mode) and s.st_nlink == 1, "single-link ordinary cache file")
            totals["regularFiles"] += 1
            totals["regularLogicalBytes"] += s.st_size
        else:
            check_directory(s)
            totals["directories"] += 1
        totals["entriesIncludingRoot"] += 1
        totals["allLogicalBytes"] += s.st_size
        totals["allocatedBytes"] += s.st_blocks * 512
        totals["chargedBytes"] += max(s.st_size, s.st_blocks * 512)
        row = {"relativeComponentsBase64": [b64(p) for p in parts],
               "kind": kind, "metadata": metadata(s)}
        if child_names is not None:
            row["namesBase64"] = [b64(n) for n in child_names]
        rows.append(row)
        if kind == "file":
            largest.append({"relativeComponentsBase64": row["relativeComponentsBase64"],
                            "logicalBytes": s.st_size, "allocatedBytes": s.st_blocks * 512})
            largest.sort(key=lambda x: (-x["allocatedBytes"], x["relativeComponentsBase64"]))
            del largest[16:]

    def walk(fd, parts, depth):
        resource_check()
        require(depth <= MAX_DEPTH, "bounded directory depth")
        before = metadata(os.fstat(fd))
        initial_names = names(fd, state)
        add_row(parts, os.fstat(fd), "directory", initial_names)
        for name in initial_names:
            resource_check()
            child_parts = parts + (name,)
            require(sum(len(p) + 1 for p in child_parts) <= 4096, "bounded relative path")
            s = os.stat(name, dir_fd=fd, follow_symlinks=False)
            if stat.S_ISDIR(s.st_mode):
                child, child_before = open_directory(fd, name)
                try:
                    require(child_before == metadata(s), "child discovery/open identity")
                    walk(child, child_parts, depth + 1)
                    require(metadata(os.fstat(child)) == child_before, "child directory unchanged")
                finally:
                    os.close(child)
                require(metadata(os.stat(name, dir_fd=fd, follow_symlinks=False)) == child_before,
                        "child name/full identity unchanged")
            elif stat.S_ISREG(s.st_mode):
                # No regular cache file is opened, read, hashed or modified.
                add_row(child_parts, s, "file")
            else:
                raise RuntimeError("symlink or special cache entry refused")
        require(names(fd) == initial_names, "complete directory names unchanged")
        require(metadata(os.fstat(fd)) == before, "directory full metadata unchanged")

    walk(root_fd, (), 0)
    require(metadata(os.fstat(root_fd)) == root_before, "cache root full metadata unchanged")
    require(metadata(os.stat(b"cache", dir_fd=parent_fd, follow_symlinks=False)) == root_before,
            "cache root name still binds the same full metadata")
    require(totals["entriesIncludingRoot"] == len(rows), "complete row accounting")
    return {"rows": rows, "totals": dict(totals), "largestFiles": largest}


def strict_b64(value, cap):
    require(type(value) is str and len(value) <= ((cap + 2) // 3) * 4,
            "bounded base64 field")
    decoded = base64.b64decode(value, validate=True)
    require(len(decoded) <= cap and b64(decoded) == value, "canonical base64 bytes")
    return decoded

def components(row):
    values = row["relativeComponentsBase64"]
    require(type(values) is list and len(values) <= MAX_DEPTH + 1, "finite raw path components")
    result = []
    for value in values:
        name = strict_b64(value, 255)
        require(name and name not in (b".", b"..") and b"/" not in name and b"\x00" not in name,
                "ordinary single relative name")
        result.append(name)
    require(sum(len(p) + 1 for p in result) <= 4096, "bounded relative path")
    return tuple(result)

def bound_anchor(parent, name, expected, handles, links):
    before = os.stat(name, dir_fd=parent, follow_symlinks=False)
    require(stat.S_ISDIR(before.st_mode) and owner(before) == expected,
            "exact independently observed physical ancestor")
    fd = os.open(name, FLAGS, dir_fd=parent)
    handles.append(fd)
    require(owner(os.fstat(fd)) == expected, "opened physical ancestor owner")
    require(owner(os.stat(name, dir_fd=parent, follow_symlinks=False)) == expected,
            "physical ancestor name still joined")
    links.append((parent, name, fd, expected))
    return fd

def verify_anchors(links):
    for parent, name, fd, expected in links:
        resource_check()
        require(owner(os.fstat(fd)) == expected
                and owner(os.stat(name, dir_fd=parent, follow_symlinks=False)) == expected,
                "physical ancestor owner/name unchanged")

def source_census(parent_fd, root_fd):
    state = {"discovered": 1, "inodes": set()}
    data = scan_cache(parent_fd, root_fd, SOURCE_ROOT_META, state)
    require(data["totals"] == EXPECTED_TOTALS and state["discovered"] == 1016,
            "exact complete old767 census totals")
    require(metadata(os.fstat(parent_fd)) == SOURCE_PARENT_META,
            "exact old767 completed-job parent metadata")
    manifest = {"schema": "pinkha-metadata-cache-directory-census-rows-v1",
                "role": "retained767", "root": SOURCE_ROOT,
                "parentMetadata": SOURCE_PARENT_META, "rootMetadata": SOURCE_ROOT_META,
                "rows": data["rows"]}
    encoded = canonical(manifest)
    require(len(encoded) == CENSUS_BYTES and hashlib.sha256(encoded).hexdigest() == CENSUS_SHA256,
            "whole exact independently observed census before payload or qualification")
    require(sum(r["metadata"][7] * 512 for r in data["rows"] if r["kind"] == "file") == 6701056,
            "exact regular-file allocation; no exclusive free-space credit")
    return manifest

@contextlib.contextmanager
def source_entry(root_fd, row, index):
    handles, links = [], []
    try:
        parts = components(row)
        current = root_fd
        for i, name in enumerate(parts[:-1]):
            expected = index[parts[:i + 1]]
            require(expected["kind"] == "directory", "census ancestor is a directory")
            fd, before = open_directory(current, name)
            handles.append(fd)
            require(before == expected["metadata"], "complete source ancestor metadata")
            links.append((current, name, fd, expected["metadata"]))
            current = fd
        if not parts:
            fd = os.dup(root_fd)
            handles.append(fd)
            require(row["kind"] == "directory", "only directory root has empty relative path")
        else:
            name = parts[-1]
            before = os.stat(name, dir_fd=current, follow_symlinks=False)
            require(metadata(before) == row["metadata"], "source leaf before-open metadata")
            expected_kind = stat.S_ISDIR if row["kind"] == "directory" else stat.S_ISREG
            require(expected_kind(before.st_mode), "source leaf ordinary kind")
            fd = os.open(name, FLAGS if row["kind"] == "directory" else FILE_FLAGS, dir_fd=current)
            handles.append(fd)
            links.append((current, name, fd, row["metadata"]))
        require(metadata(os.fstat(fd)) == row["metadata"], "source leaf opened full11 metadata")
        yield fd
        require(metadata(os.fstat(fd)) == row["metadata"], "source leaf after-read full11 metadata")
        for parent, name, child, expected in reversed(links):
            require(metadata(os.fstat(child)) == expected
                    and metadata(os.stat(name, dir_fd=parent, follow_symlinks=False)) == expected,
                    "complete source descriptor/name binding unchanged")
        require(metadata(os.fstat(root_fd)) == SOURCE_ROOT_META, "source root stays exact")
    finally:
        close_all(handles)

def read_xattrs(fd, ledger=None):
    resource_check()
    before = metadata(os.fstat(fd))
    # Linux listxattr is kernel-bounded to 64 KiB; each result and value is
    # additionally bounded here and stored as raw bytes, never interpreted.
    raw_names = sorted(os.fsencode(n) for n in os.listxattr(fd))
    require(len(raw_names) <= 32 and len(set(raw_names)) == len(raw_names),
            "bounded unique xattr names")
    rows = []
    total = 0
    for name in raw_names:
        resource_check()
        require(0 < len(name) <= 255 and b"\x00" not in name, "bounded raw xattr name")
        value = os.getxattr(fd, name)
        require(len(value) <= 65536, "bounded raw xattr value")
        total += len(name) + len(value)
        require(total <= MAX_XATTR_TOTAL, "per-entry xattr aggregate bound")
        rows.append({"nameBase64": b64(name), "valueBase64": b64(value)})
    require(sorted(os.fsencode(n) for n in os.listxattr(fd)) == raw_names,
            "complete xattr names unchanged during read")
    require(metadata(os.fstat(fd)) == before, "full11 metadata unchanged across xattrs")
    if ledger is not None:
        ledger["bytes"] += total
        ledger["attributes"] += len(rows)
        require(ledger["bytes"] <= MAX_XATTR_TOTAL, "complete xattr aggregate bound")
    return rows

def capture_entries(root_fd, manifest):
    global _payload_bytes, _payload_files
    index = {components(row): row for row in manifest["rows"]}
    require(len(index) == 1016, "unique complete source membership")
    entries, attrs = [], {"bytes": 0, "attributes": 0}
    for row in manifest["rows"]:
        resource_check()
        with source_entry(root_fd, row, index) as fd:
            entry = {"relativeComponentsBase64": list(row["relativeComponentsBase64"]),
                     "kind": row["kind"], "metadata": list(row["metadata"]),
                     "xattrs": read_xattrs(fd, attrs)}
            if row["kind"] == "file":
                size = row["metadata"][6]
                require(0 <= size <= MAX_FILE and row["metadata"][5] == 1,
                        "single-link bounded source file")
                _payload_files += 1
                payload = bytearray()
                digest = hashlib.sha256()
                while True:
                    resource_check()
                    data = os.read(fd, min(65536, size - len(payload) + 1))
                    if not data:
                        break
                    require(len(payload) + len(data) <= size, "source file exact byte ceiling")
                    _payload_bytes += len(data)
                    require(_payload_bytes <= 4276515 and _payload_files <= 759,
                            "whole fixed source payload ceiling")
                    payload.extend(data)
                    digest.update(data)
                require(len(payload) == size, "complete source file exact bytes")
                entry.update(bytes=size, sha256=digest.hexdigest(), payloadBase64=b64(payload))
            require(read_xattrs(fd) == entry["xattrs"], "source xattrs unchanged across payload read")
            entries.append(entry)
    require(_payload_files == 759 and _payload_bytes == 4276515,
            "all759 complete payloads captured once")
    return entries, attrs

def audit_source(parent_fd, root_fd, manifest, entries, attrs):
    resource_check()
    require(source_census(parent_fd, root_fd) == manifest, "complete final source census equality")
    index = {components(row): row for row in manifest["rows"]}
    ledger = {"bytes": 0, "attributes": 0}
    require(len(entries) == len(manifest["rows"]) == 1016, "complete source entry audit")
    for row, entry in zip(manifest["rows"], entries):
        require(row["relativeComponentsBase64"] == entry["relativeComponentsBase64"]
                and row["kind"] == entry["kind"] and row["metadata"] == entry["metadata"],
                "entry remains in original ordered census")
        with source_entry(root_fd, row, index) as fd:
            require(read_xattrs(fd, ledger) == entry["xattrs"], "full original xattr bytes unchanged")
    require(ledger == attrs, "complete source xattr accounting unchanged")
    require(source_census(parent_fd, root_fd) == manifest,
            "complete names/full11 scan after final xattr reads")
    return {"completeEntries": 1016, "regularFiles": 759, "directories": 257,
            "censusBytes": CENSUS_BYTES, "censusSHA256": CENSUS_SHA256,
            "fullNamesAndMetadataEqual": True, "fullXattrsEqual": True,
            "payloadReRead": False, "xattrTotals": dict(attrs)}


def scan_consumers(cache_root, inode_pairs, checkpoint):
    """Read one bounded current reference snapshot for the fixed old767 cache.

    This is a refusal/admission observation, not a lock or future-inactivity
    guarantee. The caller owns physical cache admission, resource floors,
    exclusive coordination and every archive/retirement decision.
    No command line, environment, signal, payload or historical PID is used.
    """
    import hashlib
    import json
    import os
    import stat
    import time
    import signal

    fixed_root = "/var/lib/pinkha-w1-structural-integrations22-20261128-metadata1/cache"
    expected_owner = [2049, 2892447, 16832, 0, 0]
    limits = {"seconds": 10, "pids": 8192, "procNames": 16384,
              "fdObservations": 100000, "mapsBytesPerRead": 1048576,
              "mapsBytesTotal": 33554432, "statBytesPerRead": 16384,
              "linkBytes": 8192, "openFileDescriptorsUsed": 4}
    started = time.monotonic()
    deadline = started + limits["seconds"]
    started_utc_ns = str(time.time_ns())
    self_pid = os.getpid()
    counts = {"processes": 0, "emptyKernelOrZombieProcesses": 0,
              "fdObservations": 0, "mapRows": 0, "mapsBytes": 0,
              "statBytes": 0, "referenceChecks": 0}
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    file_flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC
    path_prefix = os.fsencode(fixed_root)
    digest = hashlib.sha256()
    proc_device = None
    admitted_inodes = set()

    def need(value, message):
        if not value:
            raise RuntimeError("old767 consumer admission: " + message)

    def tick():
        need(time.monotonic() < deadline, "ten-second deadline")
        need(checkpoint() is None, "checkpoint must return None")
        need(time.monotonic() < deadline, "deadline after checkpoint")

    def first5(s):
        return [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid]

    def decimal_name(value):
        return bool(value) and all(48 <= c <= 57 for c in value) and (
            len(value) == 1 or value[0] != 48)

    def names(fd, purpose):
        found = []
        with os.scandir(fd) as iterator:
            for entry in iterator:
                tick()
                name = os.fsencode(entry.name)
                need(len(found) < limits["procNames" if purpose == "proc" else "fdObservations"],
                     "bounded " + purpose + " name discovery")
                need(0 < len(name) <= 255 and b"/" not in name and b"\x00" not in name
                     and name not in (b".", b".."), "ordinary single proc name")
                if purpose == "proc":
                    if not decimal_name(name):
                        found.append((False, name))
                        continue
                    need(int(name) > 0, "positive PID")
                    found.append((True, name))
                else:
                    need(decimal_name(name), "decimal FD entry")
                    counts["fdObservations"] += 1
                    need(counts["fdObservations"] <= limits["fdObservations"],
                         "total FD observation bound")
                    found.append(name)
        if purpose == "proc":
            result = sorted(name for is_pid, name in found if is_pid)
            need(len(result) <= limits["pids"], "PID count bound")
        else:
            result = sorted(found)
        need(len(set(result)) == len(result), "unique proc names")
        return result

    def open_dir(parent_fd, name):
        tick()
        before = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        need(stat.S_ISDIR(before.st_mode), "physical proc directory")
        fd = os.open(name, flags, dir_fd=parent_fd)
        try:
            need(first5(os.fstat(fd)) == first5(before), "proc directory discovery/open identity")
            need(os.fstat(fd).st_dev == proc_device, "same proc filesystem")
            return fd, first5(before)
        except BaseException:
            os.close(fd)
            raise

    def read_proc_file(parent_fd, name, cap, maps=False):
        tick()
        fd = os.open(name, file_flags, dir_fd=parent_fd)
        try:
            before = os.fstat(fd)
            need(stat.S_ISREG(before.st_mode) and before.st_dev == proc_device,
                 "ordinary proc metadata pseudo-file")
            chunks = bytearray()
            while True:
                tick()
                data = os.read(fd, min(65536, cap - len(chunks) + 1))
                if not data:
                    break
                need(len(chunks) + len(data) <= cap, "proc metadata read bound")
                if maps:
                    counts["mapsBytes"] += len(data)
                    need(counts["mapsBytes"] <= limits["mapsBytesTotal"],
                         "total maps byte bound")
                else:
                    counts["statBytes"] += len(data)
                    need(counts["statBytes"] <= limits["pids"] * 2 * limits["statBytesPerRead"],
                         "total stat byte bound")
                chunks.extend(data)
            after = os.fstat(fd)
            need(first5(after) == first5(before), "proc pseudo-file identity unchanged")
            return bytes(chunks)
        finally:
            os.close(fd)

    def process_identity(pid_fd, pid):
        data = read_proc_file(pid_fd, b"stat", limits["statBytesPerRead"])
        need(data.startswith(str(pid).encode("ascii") + b" ("), "stat PID match")
        close = data.rfind(b")")
        need(close >= 0, "complete stat comm delimiter")
        fields = data[close + 1:].split()
        need(len(fields) >= 20 and len(fields[0]) == 1, "complete proc stat fields")
        need(fields[6].isdigit() and fields[19].isdigit(), "decimal flags/start ticks")
        flags_value, start_ticks = int(fields[6]), int(fields[19])
        need(start_ticks > 0, "positive current process start ticks")
        return {"pid": pid, "startTicks": start_ticks,
                "kernelThread": bool(flags_value & 0x00200000),
                "state": fields[0].decode("ascii")}

    def exact_cache_path(target):
        return (target == path_prefix or target == path_prefix + b" (deleted)"
                or target.startswith(path_prefix + b"/"))

    def reference(parent_fd, name, pid, kind, allow_absent=False):
        tick()
        try:
            target = os.readlink(name, dir_fd=parent_fd)
        except FileNotFoundError:
            need(allow_absent, "missing ordinary " + kind + " reference")
            try:
                os.stat(name, dir_fd=parent_fd, follow_symlinks=True)
            except FileNotFoundError:
                return None
            raise RuntimeError("old767 consumer admission: inconsistent absent " + kind)
        need(isinstance(target, bytes) and len(target) <= limits["linkBytes"],
             "bounded raw proc reference")
        s = os.stat(name, dir_fd=parent_fd, follow_symlinks=True)
        counts["referenceChecks"] += 1
        need(not exact_cache_path(target) and (s.st_dev, s.st_ino) not in admitted_inodes,
             "live cache reference pid=" + str(pid) + " kind=" + kind)
        if kind in ("cwd", "root"):
            need(stat.S_ISDIR(s.st_mode), "directory " + kind + " reference")
        return [s.st_dev, s.st_ino, stat.S_IFMT(s.st_mode),
                hashlib.sha256(target).hexdigest()]

    def inspect_maps(data, pid):
        for line in data.splitlines():
            tick()
            fields = line.split(None, 5)
            need(len(fields) in (5, 6), "complete maps metadata row")
            bounds = fields[0].split(b"-")
            device = fields[3].split(b":")
            need(len(bounds) == 2 and len(device) == 2 and fields[4].isdigit(),
                 "maps address/device/inode grammar")
            need(all(0 < len(value) <= 16 and all(c in b"0123456789abcdefABCDEF" for c in value)
                     for value in bounds + device + [fields[2]]), "bounded maps hexadecimal fields")
            need(len(fields[4]) <= 20 and len(fields[1]) == 4
                 and fields[1][0:1] in (b"r", b"-")
                 and fields[1][1:2] in (b"w", b"-")
                 and fields[1][2:3] in (b"x", b"-")
                 and fields[1][3:4] in (b"p", b"s"), "maps permission grammar")
            inode = int(fields[4])
            dev = os.makedev(int(device[0], 16), int(device[1], 16))
            target = fields[5] if len(fields) == 6 else b""
            need(not exact_cache_path(target) and (dev, inode) not in admitted_inodes,
                 "live cache reference pid=" + str(pid) + " kind=maps")
            counts["mapRows"] += 1

    def observe():
        nonlocal proc_device, admitted_inodes
        need(type(cache_root) is str and cache_root == fixed_root, "one fixed cache root only")
        need(type(inode_pairs) in (list, tuple, set, frozenset) and len(inode_pairs) == 1016,
             "complete 1016-row inode set required")
        admitted_inodes = set()
        for pair in inode_pairs:
            need(type(pair) in (list, tuple) and len(pair) == 2
                 and all(type(value) is int and value > 0 for value in pair),
                 "exact positive device/inode pair")
            need(pair[0] == expected_owner[0], "cache inode device")
            admitted_inodes.add(tuple(pair))
        need(len(admitted_inodes) == 1016 and tuple(expected_owner[:2]) in admitted_inodes,
             "unique cache inodes including root")
        need(callable(checkpoint) and os.geteuid() == 0, "Root identity and finite checkpoint")
        tick()
        need(first5(os.lstat(cache_root)) == expected_owner, "current fixed cache root owner")

        proc_fd = os.open("/proc", flags)
        try:
            proc_stat = os.fstat(proc_fd)
            need(stat.S_ISDIR(proc_stat.st_mode), "physical proc root")
            proc_device = proc_stat.st_dev
            proc_owner = first5(proc_stat)
            initial = names(proc_fd, "proc")
            need(str(self_pid).encode("ascii") in initial, "current self PID present")
            for name in initial:
                pid = int(name)
                if pid == self_pid:
                    continue
                tick()
                pid_fd, pid_owner = open_dir(proc_fd, name)
                try:
                    before = process_identity(pid_fd, pid)
                    empty_allowed = before["kernelThread"] or before["state"] in ("Z", "X")
                    cwd = reference(pid_fd, b"cwd", pid, "cwd", empty_allowed)
                    root = reference(pid_fd, b"root", pid, "root", empty_allowed)
                    fd_dir, fd_owner = open_dir(pid_fd, b"fd")
                    try:
                        initial_fds = names(fd_dir, "fd")
                        fd_refs = [(n, reference(fd_dir, n, pid, "fd")) for n in initial_fds]
                        maps = read_proc_file(pid_fd, b"maps", limits["mapsBytesPerRead"], maps=True)
                        inspect_maps(maps, pid)
                        # Compare references again without retaining paths or map contents.
                        need(names(fd_dir, "fd") == initial_fds, "FD names stable during process observation")
                        for n, old in fd_refs:
                            need(reference(fd_dir, n, pid, "fd") == old,
                                 "FD target identity stable during process observation")
                        need(first5(os.fstat(fd_dir)) == fd_owner
                             and first5(os.stat(b"fd", dir_fd=pid_fd, follow_symlinks=False)) == fd_owner,
                             "FD directory binding unchanged")
                    finally:
                        os.close(fd_dir)
                    need(reference(pid_fd, b"cwd", pid, "cwd", empty_allowed) == cwd
                         and reference(pid_fd, b"root", pid, "root", empty_allowed) == root,
                         "cwd/root references stable during process observation")
                    after = process_identity(pid_fd, pid)
                    need(before["pid"] == after["pid"] and before["startTicks"] == after["startTicks"]
                         and before["kernelThread"] == after["kernelThread"],
                         "same current process, no PID reuse")
                    if cwd is None or root is None:
                        need(empty_allowed and (after["kernelThread"] or after["state"] in ("Z", "X"))
                             and not initial_fds and not maps,
                             "only witnessed empty kernel/zombie references may be absent")
                        counts["emptyKernelOrZombieProcesses"] += 1
                    need(first5(os.fstat(pid_fd)) == pid_owner
                         and first5(os.stat(name, dir_fd=proc_fd, follow_symlinks=False)) == pid_owner,
                         "current PID directory binding unchanged")
                    row = {"pid": pid, "startTicks": before["startTicks"],
                           "kernelThread": before["kernelThread"], "procOwner": pid_owner,
                           "fdCount": len(initial_fds), "mapsBytes": len(maps),
                           "mapsSHA256": hashlib.sha256(maps).hexdigest()}
                    digest.update(json.dumps(row, sort_keys=True, separators=(",", ":"),
                                             ensure_ascii=True, allow_nan=False).encode("ascii") + b"\n")
                    counts["processes"] += 1
                finally:
                    os.close(pid_fd)
            need(names(proc_fd, "proc") == initial, "complete PID names stable across bounded snapshot")
            need(first5(os.fstat(proc_fd)) == proc_owner
                 and first5(os.lstat("/proc")) == proc_owner, "proc root binding unchanged")
            need(first5(os.lstat(cache_root)) == expected_owner, "fixed cache root owner unchanged")
            tick()
            return {"schema": "pinkha-old767-cache-consumer-snapshot-v1",
                    "status": "NO_OBSERVED_CURRENT_CACHE_REFERENCES_SNAPSHOT_ONLY",
                    "root": fixed_root, "rootOwner": expected_owner,
                    "inodePairs": len(admitted_inodes), "excludedSelfPID": self_pid,
                    "excludedOtherPIDs": 0, "pidNamesBeforeAfterEqual": True,
                    "samePIDStartTicksAndReferenceBindings": True,
                    "noObservedMatches": True, "processIdentityDigestSHA256": digest.hexdigest(),
                    "observations": counts, "limits": limits,
                    "startedUTCNanoseconds": started_utc_ns, "endedUTCNanoseconds": str(time.time_ns()),
                    "elapsedSeconds": time.monotonic() - started,
                    "scope": "Bounded current cwd/root/fd/maps observation only; no future inactivity or atomic global snapshot guarantee.",
                    "commandLinesRead": False, "environmentsRead": False,
                    "signalsSent": 0, "historicalPIDsProbed": 0}
        finally:
            os.close(proc_fd)

    def own_timeout(signum, frame):
        raise TimeoutError("old767 consumer admission: nested ten-second hard deadline")

    previous_handler = signal.getsignal(signal.SIGALRM)
    previous_alarm = signal.getitimer(signal.ITIMER_REAL)
    need(previous_alarm[1] == 0.0, "one-shot caller alarm required")
    alarm_started = time.monotonic()
    if previous_alarm[0] > 0:
        deadline = min(deadline, alarm_started + previous_alarm[0])
    signal.signal(signal.SIGALRM, own_timeout)
    signal.setitimer(signal.ITIMER_REAL, max(0.000001, deadline - time.monotonic()))
    try:
        return observe()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous_handler)
        if previous_alarm[0] > 0:
            left = previous_alarm[0] - (time.monotonic() - alarm_started)
            signal.setitimer(signal.ITIMER_REAL, max(0.000001, left))

