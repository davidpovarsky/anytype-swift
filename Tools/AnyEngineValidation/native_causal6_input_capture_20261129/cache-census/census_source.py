import os, sys
sys.dont_write_bytecode = True
import base64, collections, hashlib, json, resource, signal, stat, time

# Read-only directory census only: no payload read, archive or retirement.
START = time.monotonic()
DEADLINE = START + 20.0
ROOT_FLOOR, DEV_FLOOR = 1073741824, 536870912
MAX_ENTRIES, MAX_DEPTH = 20000, 6
MAX_CANONICAL_BYTES, MAX_STDOUT = 16777216, 32768
FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
VAR_LIB_OWNER = [2049, 83657, 16877, 0, 0]
ROOTS = (
    {"role": "current787",
     "parent": "pinkha-w1-structural-replay787-20261129-metadata1",
     "expectedParentOwner": [2049, 2894342, 16832, 0, 0],
     "closedJob": "job_af24dc6d185b",
     "retainedEvidenceCommit": "764439035145d493552b6f81328647d63654600b"},
    {"role": "retained767",
     "parent": "pinkha-w1-structural-integrations22-20261128-metadata1",
     "expectedParentOwner": None,
     "closedJob": "job_8e8ff42532bb",
     "retainedEvidenceCommit": "98dbdf986e0ca32bbabb48ca6224457490b0e677"},
)
_last_resources = None
_resource_samples = []
_terminal_started = False

def require(value, message):
    if not value:
        raise RuntimeError(message)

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

def deadline_check():
    require(time.monotonic() < DEADLINE, "twenty-second read-only census deadline")

def timeout(signum, frame):
    raise TimeoutError("twenty-second read-only census deadline")

def resource_check(force=False):
    global _last_resources
    deadline_check()
    require(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 < 134217728,
            "128 MiB sampled self RSS bound")
    now = time.monotonic()
    if force or _last_resources is None or now - _last_resources >= 0.25:
        values = {}
        for label, path in (("root", "/"), ("development", "/mnt/development")):
            v = os.statvfs(path)
            values[label] = v.f_bavail * v.f_frsize
        require(len(_resource_samples) < 96, "bounded resource observations")
        _resource_samples.append(values)
        _last_resources = now
        require(values["root"] >= ROOT_FLOOR, "independent census live ROOT floor")
        require(values["development"] >= DEV_FLOOR, "independent census live DEV floor")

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

def observe():
    resource_check(True)
    handles, parents = [], []
    try:
        root_fd = os.open("/", FLAGS)
        handles.append(root_fd)
        check_directory(os.fstat(root_fd))
        var_fd, var_before = open_directory(root_fd, b"var")
        handles.append(var_fd)
        lib_fd, lib_before = open_directory(var_fd, b"lib", VAR_LIB_OWNER)
        handles.append(lib_fd)
        anchors = {"root": owner(os.fstat(root_fd)), "var": var_before[:5], "varLib": lib_before[:5]}
        for spec in ROOTS:
            fd, before = open_directory(lib_fd, os.fsencode(spec["parent"]),
                                        spec["expectedParentOwner"], private=True)
            handles.append(fd)
            cache_fd, cache_before = open_directory(fd, b"cache")
            handles.append(cache_fd)
            parents.append((spec, fd, before, cache_fd, cache_before))
        first_state = {"discovered": len(ROOTS), "inodes": set()}
        first = [scan_cache(fd, cache_fd, cache_before, first_state)
                 for spec, fd, before, cache_fd, cache_before in parents]
        second_state = {"discovered": len(ROOTS), "inodes": set()}
        second = [scan_cache(fd, cache_fd, cache_before, second_state)
                  for spec, fd, before, cache_fd, cache_before in parents]
        require(first == second and first_state == second_state,
                "both complete name/full-metadata passes are equal")
        require(first_state["discovered"] == sum(x["totals"]["entriesIncludingRoot"] for x in first),
                "combined discovery/row accounting")
        observations = []
        for (spec, fd, before, cache_fd, cache_before), data in zip(parents, first):
            require(metadata(os.fstat(fd)) == before, "completed job parent full metadata unchanged")
            require(metadata(os.stat(os.fsencode(spec["parent"]), dir_fd=lib_fd,
                                     follow_symlinks=False)) == before, "job parent name unchanged")
            manifest = {"schema": "pinkha-metadata-cache-directory-census-rows-v1",
                        "role": spec["role"], "root": "/var/lib/" + spec["parent"] + "/cache",
                        "parentMetadata": before, "rootMetadata": cache_before, "rows": data["rows"]}
            encoded = canonical(manifest)
            require(len(encoded) <= MAX_CANONICAL_BYTES, "bounded canonical census metadata")
            observations.append({
                "role": spec["role"], "root": manifest["root"],
                "parentMetadata": before, "rootMetadata": cache_before,
                "parentOwnerWasIndependentlyPinned": spec["expectedParentOwner"] is not None,
                "cacheOwnerWasFreshlyObserved": True,
                "closedJobEvidenceReferenceOnly": spec["closedJob"],
                "retainedEvidenceCommit": spec["retainedEvidenceCommit"],
                "totals": data["totals"], "largestFiles": data["largestFiles"],
                "canonicalCensusBytes": len(encoded),
                "canonicalCensusSHA256": hashlib.sha256(encoded).hexdigest(),
                "fullTwoPassNamesAndMetadataEqual": True,
            })
        require(owner(os.fstat(root_fd)) == anchors["root"]
                and owner(os.fstat(var_fd)) == anchors["var"]
                and owner(os.fstat(lib_fd)) == VAR_LIB_OWNER, "shared anchor owners unchanged")
        require(owner(os.stat(b"var", dir_fd=root_fd, follow_symlinks=False)) == anchors["var"]
                and owner(os.stat(b"lib", dir_fd=var_fd, follow_symlinks=False)) == VAR_LIB_OWNER,
                "physical ancestor names unchanged")
        resource_check(True)
        return observations, anchors
    finally:
        for fd in reversed(handles):
            os.close(fd)

def emit(value, qualified):
    global _terminal_started
    if qualified:
        resource_check(True)
    else:
        deadline_check()
    value["elapsedSeconds"] = time.monotonic() - START
    value["resourceObservations"] = _resource_samples
    data = canonical(value) + b"\n"
    require(len(data) <= MAX_STDOUT, "32 KiB terminal stdout bound")
    require(stat.S_ISFIFO(os.fstat(1).st_mode) or stat.S_ISSOCK(os.fstat(1).st_mode),
            "stdout provider pipe/socket required")
    _terminal_started = True
    remaining = memoryview(data)
    while remaining:
        deadline_check()
        written = os.write(1, remaining)
        require(written > 0, "terminal pipe write progress")
        remaining = remaining[written:]
    deadline_check()
    signal.setitimer(signal.ITIMER_REAL, 0)

def main():
    resource.setrlimit(resource.RLIMIT_AS, (268435456, 268435456))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
    signal.signal(signal.SIGALRM, timeout)
    signal.setitimer(signal.ITIMER_REAL, max(0.001, DEADLINE - time.monotonic()))
    base = {"schema": "pinkha-root-two-metadata-cache-directory-census-v1",
            "payloadBytesRead": 0, "regularPayloadFilesOpened": 0,
            "cachePayloadHashesComputed": 0, "filesWritten": 0, "childrenCreated": 0,
            "xattrsRead": False, "archiveCreated": False, "gitCustodyQualified": False,
            "deletionAuthorized": False, "oldPIDProbes": 0,
            "metadataFields": ["dev", "ino", "mode", "uid", "gid", "nlink", "size", "blocks",
                               "atime_ns_decimal", "mtime_ns_decimal", "ctime_ns_decimal"],
            "limits": {"seconds": 20, "outerSecondsRequired": 30,
                       "entriesIncludingBothRoots": MAX_ENTRIES, "depth": MAX_DEPTH,
                       "stdoutBytes": MAX_STDOUT, "addressSpaceBytes": 268435456,
                       "sampledRSSBytes": 134217728, "fds": 32,
                       "rootLiveFloorBytes": ROOT_FLOOR, "developmentLiveFloorBytes": DEV_FLOOR}}
    try:
        caches, anchors = observe()
        result = dict(base)
        result.update(status="PASS_DIRECTORY_CENSUS_ONLY_NOT_ARCHIVED_OR_RETIRED",
                      caches=caches, anchorOwners=anchors,
                      totalAllocatedBytes=sum(x["totals"]["allocatedBytes"] for x in caches),
                      totalRegularLogicalBytes=sum(x["totals"]["regularLogicalBytes"] for x in caches),
                      totalEntriesIncludingRoots=sum(x["totals"]["entriesIncludingRoot"] for x in caches),
                      reclaimInterpretation="Descriptive allocation only; no free-space credit before separately authorized retirement and a fresh observation.")
        emit(result, True)
        return 0
    except BaseException as error:
        if not _terminal_started and time.monotonic() < DEADLINE:
            failure = dict(base)
            failure.update(status="FAIL_DIRECTORY_CENSUS_PRESERVED",
                           error={"type": type(error).__name__, "message": str(error)[:1024]})
            try:
                emit(failure, False)
            except BaseException:
                pass
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
