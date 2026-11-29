import os, sys
sys.dont_write_bytecode = True
import base64, hashlib, json, resource, signal, stat, time

# Transport-only, one selected chunk from the exact successful custody output.
# Mandatory pins come from the independently retained original succeeded job.
# A chunk PASS never qualifies the complete archive or permits retirement.
START = time.monotonic()
DEADLINE = START + 10.0
FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC | os.O_NONBLOCK
ROOT_FLOOR, DEV_FLOOR = 1073741824, 536870912
CHUNK, MAX_STDOUT = 49152, 98304
ROOT_PATH = "/mnt/development/projects/evidence/pinkha-c-metadata767-cache-custody-20261129-attempt1"
ROOT_NAME = b"pinkha-c-metadata767-cache-custody-20261129-attempt1"
NAMES = {"archive": b"cache-custody.json.gz", "candidate": b"candidate.json"}
SCHEMA = "pinkha-metadata767-cache-custody-chunk-v1"
_resources = []
_terminal_started = False
_close_errors = []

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
    require(time.monotonic() < DEADLINE, "ten-second chunk transport deadline")

def timeout(signum, frame):
    raise TimeoutError("ten-second chunk transport alarm")

def checkpoint(force=False):
    deadline_check()
    require(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 < 67108864,
            "64 MiB sampled reader RSS")
    if force or not _resources:
        require(len(_resources) < 16, "bounded resource samples")
        v1, v2 = os.statvfs("/"), os.statvfs("/mnt/development")
        values = {"root": v1.f_bavail * v1.f_frsize, "development": v2.f_bavail * v2.f_frsize}
        _resources.append(values)
        require(values["root"] >= ROOT_FLOOR and values["development"] >= DEV_FLOOR,
                "unchanged ROOT1GiB/DEV512MiB live floors")

def close_all(handles):
    for fd in reversed(handles):
        try:
            os.close(fd)
        except BaseException as error:
            if len(_close_errors) < 32:
                _close_errors.append({"fd": fd, "type": type(error).__name__})
    handles.clear()

def descriptor_snapshot():
    numbers = []
    with os.scandir("/proc/self/fd") as iterator:
        for entry in iterator:
            deadline_check()
            require(len(numbers) < 32 and entry.name.isdecimal(), "bounded self FD names")
            numbers.append(int(entry.name))
    result = []
    for fd in sorted(numbers):
        try:
            s = os.fstat(fd)
        except OSError as error:
            require(error.errno == 9, "only closed temporary scandir FD may disappear")
            continue
        result.append([fd, s.st_dev, s.st_ino, stat.S_IFMT(s.st_mode)])
    return result

def unique_object(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, "no duplicate input pin field")
        result[name] = value
    return result

def no_constant(value):
    raise RuntimeError("nonfinite input pin value")

def sha(value):
    require(type(value) is str and len(value) == 64
            and all(c in "0123456789abcdef" for c in value), "exact lowercase SHA256")
    return value

def full_metadata(value, directory=False):
    require(type(value) is list and len(value) == 11
            and all(type(x) is int and 0 <= x <= 9007199254740991 for x in value[:8])
            and all(type(x) is str and x.isdecimal() and x == str(int(x))
                    and len(x) <= 30 for x in value[8:]), "integer-safe complete full11 metadata")
    require(value[0] == 2064 and value[1] > 0
            and value[2] == (stat.S_IFDIR | 0o700 if directory else stat.S_IFREG | 0o600)
            and value[3:5] == [0, 0] and value[5] == (2 if directory else 1),
            "exact successful private DEV artifact kind/owner/link count")
    return value

def parse_inputs():
    require(len(sys.argv) == 7 and sys.argv[1] == "--role" and sys.argv[3] == "--offset"
            and sys.argv[5] == "--custody-pins-base64", "closed three-flag reader interface")
    role = sys.argv[2]
    require(role in NAMES, "only archive or candidate role")
    raw_offset = sys.argv[4]
    require(raw_offset.isdecimal() and len(raw_offset) <= 8
            and str(int(raw_offset)) == raw_offset, "canonical finite nonnegative offset")
    offset = int(raw_offset)
    encoded = sys.argv[6]
    require(type(encoded) is str and len(encoded) <= 16384, "bounded mandatory actual pin packet")
    raw = base64.b64decode(encoded, validate=True)
    require(len(raw) <= 12288 and b64(raw) == encoded, "canonical mandatory pin packet encoding")
    pins = json.loads(raw, object_pairs_hook=unique_object, parse_constant=no_constant)
    require(type(pins) is dict and set(pins) == {"custodyRootMetadata11", "archive", "candidate"},
            "exact independently supplied successful stdout pin shape")
    full_metadata(pins["custodyRootMetadata11"], True)
    for key in ("archive", "candidate"):
        pin = pins[key]
        keys = {"path", "bytes", "sha256", "metadata11"}
        if key == "archive":
            keys |= {"rawBytes", "rawSHA256"}
        require(type(pin) is dict and set(pin) == keys, "closed actual artifact pin")
        require(pin["path"] == ROOT_PATH + "/" + NAMES[key].decode("ascii"),
                "fixed exact successful artifact path")
        require(type(pin["bytes"]) is int and 0 < pin["bytes"] <= (8388608 if key == "archive" else 262144),
                "exact bounded actual artifact size")
        sha(pin["sha256"])
        full_metadata(pin["metadata11"])
        require(pin["metadata11"][6] == pin["bytes"], "actual full11 size agrees with pin")
        if key == "archive":
            require(type(pin["rawBytes"]) is int and 0 < pin["rawBytes"] <= 12582912,
                    "exact bounded actual decoded archive size")
            sha(pin["rawSHA256"])
    require(0 <= offset < pins[role]["bytes"] and offset % CHUNK == 0,
            "only the fixed finite 49,152-byte chunk partition")
    return role, offset, pins, hashlib.sha256(raw).hexdigest()

def anchor(parent, name, expected, handles, links):
    checkpoint()
    before = os.stat(name, dir_fd=parent, follow_symlinks=False)
    require(stat.S_ISDIR(before.st_mode) and owner(before) == expected,
            "exact independently observed physical ancestor")
    fd = os.open(name, FLAGS, dir_fd=parent)
    handles.append(fd)
    require(owner(os.fstat(fd)) == expected, "opened ancestor owner")
    links.append((parent, name, fd, expected))
    return fd

def two_names(root_fd):
    result = []
    with os.scandir(root_fd) as iterator:
        for entry in iterator:
            checkpoint()
            require(len(result) < 2, "exactly two custody names")
            name = os.fsencode(entry.name)
            require(name in NAMES.values(), "no extra custody name")
            result.append(name)
    require(sorted(result) == sorted(NAMES.values()), "complete original custody names")
    return result

def read_chunk(role, offset, pins, input_sha):
    handles, links = [], []
    try:
        checkpoint(True)
        root = os.open("/", FLAGS)
        handles.append(root)
        require(owner(os.fstat(root)) == [2049, 2, 16877, 0, 0], "exact ROOT owner")
        mnt = anchor(root, b"mnt", [2049, 1668, 16877, 0, 0], handles, links)
        dev = anchor(mnt, b"development", [2064, 2, 17917, 1001, 1002], handles, links)
        projects = anchor(dev, b"projects", [2064, 5767169, 17917, 1001, 1002], handles, links)
        evidence = anchor(projects, b"evidence", [2064, 28196, 17917, 1001, 1002], handles, links)
        before = os.stat(ROOT_NAME, dir_fd=evidence, follow_symlinks=False)
        require(metadata(before) == pins["custodyRootMetadata11"], "independent exact custody root full11")
        custody = os.open(ROOT_NAME, FLAGS, dir_fd=evidence)
        handles.append(custody)
        require(metadata(os.fstat(custody)) == pins["custodyRootMetadata11"],
                "custody root before/open full11")
        two_names(custody)
        artifact_fds = {}
        for key in ("archive", "candidate"):
            before = os.stat(NAMES[key], dir_fd=custody, follow_symlinks=False)
            require(metadata(before) == pins[key]["metadata11"], "both artifact before-open full11 pins")
            fd = os.open(NAMES[key], FILE_FLAGS, dir_fd=custody)
            handles.append(fd)
            require(metadata(os.fstat(fd)) == pins[key]["metadata11"], "both artifact opened full11 pins")
            artifact_fds[key] = fd
        length = min(CHUNK, pins[role]["bytes"] - offset)
        data = bytearray()
        while len(data) < length:
            checkpoint()
            part = os.pread(artifact_fds[role], length - len(data), offset + len(data))
            require(part and len(part) <= length - len(data), "exact bounded chunk read progress")
            data.extend(part)
        require(len(data) == length, "complete declared chunk")
        for key, fd in artifact_fds.items():
            require(metadata(os.fstat(fd)) == pins[key]["metadata11"]
                    and metadata(os.stat(NAMES[key], dir_fd=custody, follow_symlinks=False)) == pins[key]["metadata11"],
                    "both artifact before/open/after/final full11 unchanged")
        two_names(custody)
        require(metadata(os.fstat(custody)) == pins["custodyRootMetadata11"]
                and metadata(os.stat(ROOT_NAME, dir_fd=evidence, follow_symlinks=False)) == pins["custodyRootMetadata11"],
                "custody root complete full11 unchanged")
        for parent, name, fd, expected in links:
            require(owner(os.fstat(fd)) == expected
                    and owner(os.stat(name, dir_fd=parent, follow_symlinks=False)) == expected,
                    "all physical ancestor owner/name joins unchanged")
        require(owner(os.fstat(root)) == [2049, 2, 16877, 0, 0]
                and owner(os.lstat("/")) == [2049, 2, 16877, 0, 0], "ROOT anchor unchanged")
        checkpoint(True)
        return {"schema": SCHEMA, "status": "PASS_CHUNK_ONLY_REQUIRES_COMPLETE_HASH_AND_ORIGINAL_JOB",
                "role": role, "path": pins[role]["path"], "offset": offset, "bytes": length,
                "totalBytes": pins[role]["bytes"], "chunkBytesLimit": CHUNK,
                "chunkSHA256": hashlib.sha256(data).hexdigest(), "bodyBase64": b64(data),
                "expectedWholeSHA256": pins[role]["sha256"], "actualPinPacketSHA256": input_sha,
                "custodyRootMetadata11": pins["custodyRootMetadata11"],
                "artifactMetadata11": pins[role]["metadata11"],
                "bothOriginalArtifactMetadataPins": {k: pins[k]["metadata11"] for k in ("archive", "candidate")},
                "fullBeforeOpenAfterFinalEquality": True, "completeTwoNameMembership": True,
                "wholeArtifactHashCheckedByThisChunkReader": False,
                "sourceCachePayloadsRead": 0, "filesWritten": 0, "childrenCreated": 0,
                "archiveOrRetirementQualified": False}
    finally:
        close_all(handles)

def emit(value):
    global _terminal_started
    checkpoint(True)
    value.update(elapsedSeconds=time.monotonic() - START, resourceObservations=_resources)
    data = canonical(value) + b"\n"
    require(len(data) <= MAX_STDOUT, "96 KiB complete original stdout bound")
    require(stat.S_ISFIFO(os.fstat(1).st_mode) or stat.S_ISSOCK(os.fstat(1).st_mode),
            "original provider pipe/socket stdout")
    _terminal_started = True
    remaining = memoryview(data)
    while remaining:
        deadline_check()
        written = os.write(1, remaining)
        require(written > 0, "terminal pipe progress")
        remaining = remaining[written:]
    checkpoint(True)
    deadline_check()
    signal.setitimer(signal.ITIMER_REAL, 0)

def main():
    resource.setrlimit(resource.RLIMIT_AS, (134217728, 134217728))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (5, 10))
    signal.signal(signal.SIGALRM, timeout)
    signal.setitimer(signal.ITIMER_REAL, max(0.000001, DEADLINE - time.monotonic()))
    baseline = None
    try:
        require(os.geteuid() == 0 and os.getegid() == 0 and os.uname().nodename == "torah-social",
                "exact authorized Oracle Root reader")
        baseline = descriptor_snapshot()
        result = read_chunk(*parse_inputs())
        require(not _close_errors and descriptor_snapshot() == baseline,
                "all owned descriptors closed and original FD identities retained")
        result["allOwnedDescriptorsClosed"] = True
        emit(result)
        return 0
    except BaseException as error:
        if not _terminal_started and time.monotonic() < DEADLINE:
            try:
                closed = baseline is not None and not _close_errors and descriptor_snapshot() == baseline
                emit({"schema": SCHEMA, "status": "FAIL_CHUNK_UNQUALIFIED",
                      "error": {"type": type(error).__name__, "message": str(error)[:1024]},
                      "allOwnedDescriptorsClosed": closed, "filesWritten": 0, "childrenCreated": 0,
                      "archiveOrRetirementQualified": False})
            except BaseException:
                pass
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
