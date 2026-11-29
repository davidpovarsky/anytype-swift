import sys
sys.dont_write_bytecode = True
import os, stat, time, signal, resource, json, heapq, gzip, base64, hashlib
from collections import deque
START = time.monotonic()
SCAN_END = START + 18.0
HARD_END = START + 20.0
PATHS = ("/root/go/pkg/mod/cache/download",)
DEVICE = 2049
ENTRY_CAP = 100000
DEPTH_CAP = 20
BUCKET_CAP = 128
QUEUE_BYTES_CAP = 8 * 1024 * 1024
class StopScan(Exception):
    pass
def require(ok, message):
    if not ok:
        raise StopScan(message)
def scan_check():
    if time.monotonic() >= SCAN_END:
        raise StopScan("scan deadline reached; final output reserve retained")
def hard_check():
    if time.monotonic() >= HARD_END:
        raise TimeoutError("twenty-second hard deadline")
def alarm(signum, frame):
    raise TimeoutError("twenty-second hard alarm")
def identity(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid]
def fullmeta(s):
    return identity(s) + [s.st_nlink, s.st_size, s.st_blocks, str(s.st_atime_ns), str(s.st_mtime_ns), str(s.st_ctime_ns)]
FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
R = {
    "schema": "pinkha-go-module-download-device-allocation-observation-v1",
    "status": "INCOMPLETE",
    "scope": list(PATHS),
    "device": DEVICE,
    "entriesExamined": 0,
    "uniqueInodesObserved": 0,
    "duplicateInodePaths": 0,
    "pathAllocatedBytes": 0,
    "uniqueAllocatedBytes": 0,
    "regularFileLogicalBytesByPath": 0,
    "symbolicLinksNotFollowed": 0,
    "foreignDeviceEntriesNotTraversed": 0,
    "duplicateDirectoryInodesNotTraversed": 0,
    "payloadBytesRead": 0,
    "xattrReads": 0,
    "writesRequested": 0,
    "childrenCreated": 0,
    "compilerOrNativeInvocations": 0,
    "reclaimableBytesQualified": 0,
    "errors": [],
    "omittedErrors": 0,
    "stopReasons": [],
    "roots": [],
}
roots = []
queue = deque()
queue_bytes = 0
seen = set()
visited_dirs = set()
buckets = {}
top = []
fds = set()
active = None
initializing = True
def mark_error(path, message):
    if len(R["errors"]) < 8:
        R["errors"].append({"path": path, "message": str(message)[:256]})
    else:
        R["omittedErrors"] += 1
def counted():
    scan_check()
    require(R["entriesExamined"] < ENTRY_CAP, "100000-entry observation bound")
    R["entriesExamined"] += 1
def open_dir_chain(path, base_fd=None, relative=None):
    scan_check()
    if base_fd is None:
        fd = os.open("/", FLAGS)
        fds.add(fd)
        components = path.strip("/").split("/")
    else:
        fd = os.dup(base_fd)
        fds.add(fd)
        components = list(relative)
    try:
        for name in components:
            scan_check()
            s = os.stat(name, dir_fd=fd, follow_symlinks=False)
            require(stat.S_ISDIR(s.st_mode), "non-directory or symlink ancestor")
            require(s.st_dev == DEVICE, "foreign-device ancestor")
            child = os.open(name, FLAGS, dir_fd=fd)
            fds.add(child)
            if identity(os.fstat(child)) != identity(s):
                os.close(child)
                fds.remove(child)
                raise StopScan("ancestor identity changed")
            os.close(fd)
            fds.remove(fd)
            fd = child
        return fd
    except BaseException:
        os.close(fd)
        fds.discard(fd)
        raise
def bucket_for(root, parts, is_dir):
    n = min(2, len(parts) if is_dir else max(0, len(parts) - 1))
    key = (root["index"], parts[:n])
    if key not in buckets:
        require(len(buckets) < BUCKET_CAP, "128 depth-two bucket bound")
        buckets[key] = {"root": root["path"], "relativeDirectory": "/".join(parts[:n]) or ".",
                        "entries": 0, "pathAllocatedBytes": 0, "uniqueAllocatedBytes": 0,
                        "regularFileLogicalBytesByPath": 0, "ordinaryFiles": 0,
                        "directories": 0, "symlinks": 0, "otherEntries": 0}
    return buckets[key]
def account(root, parts, s):
    require(s.st_dev == DEVICE, "accounting foreign device")
    is_dir = stat.S_ISDIR(s.st_mode)
    b = bucket_for(root, parts, is_dir)
    charged = s.st_blocks * 512
    require(charged >= 0 and s.st_size >= 0, "invalid allocation metadata")
    key = (s.st_dev, s.st_ino)
    first = key not in seen
    if first:
        seen.add(key)
        R["uniqueInodesObserved"] += 1
    else:
        R["duplicateInodePaths"] += 1
    R["pathAllocatedBytes"] += charged
    b["pathAllocatedBytes"] += charged
    root["pathAllocatedBytes"] += charged
    if first:
        R["uniqueAllocatedBytes"] += charged
        b["uniqueAllocatedBytes"] += charged
        root["uniqueAllocatedBytes"] += charged
    b["entries"] += 1
    root["entries"] += 1
    path = root["path"] + ("/" + "/".join(parts) if parts else "")
    if stat.S_ISREG(s.st_mode):
        b["ordinaryFiles"] += 1
        b["regularFileLogicalBytesByPath"] += s.st_size
        R["regularFileLogicalBytesByPath"] += s.st_size
        if first and s.st_size >= 1024 * 1024:
            row = {"path": path, "device": s.st_dev, "inode": s.st_ino,
                   "mode": s.st_mode, "uid": s.st_uid, "gid": s.st_gid,
                   "nlink": s.st_nlink, "logicalBytes": s.st_size,
                   "allocatedBytes": charged,
                   "classification": "PROTECTED_UNTIL_EXACT_CONSUMER_AND_ORIGIN_REVIEW"}
            value = (charged, s.st_size, path, row)
            if len(top) < 20:
                heapq.heappush(top, value)
            elif value[:3] > top[0][:3]:
                heapq.heapreplace(top, value)
    elif is_dir:
        b["directories"] += 1
    elif stat.S_ISLNK(s.st_mode):
        b["symlinks"] += 1
        R["symbolicLinksNotFollowed"] += 1
    else:
        b["otherEntries"] += 1
    return key
def enqueue(root, parts, ident):
    global queue_bytes
    scan_check()
    cost = sum(len(os.fsencode(p)) + 16 for p in parts) + 128
    require(queue_bytes + cost <= QUEUE_BYTES_CAP, "8MiB pending-path bound")
    queue.append((root["index"], parts, ident, cost))
    queue_bytes += cost
    root["pendingDirectories"] += 1
signal.signal(signal.SIGALRM, alarm)
signal.setitimer(signal.ITIMER_REAL, 20.0)
exit_code = 1
try:
    resource.setrlimit(resource.RLIMIT_AS, (128 * 1024 * 1024, 128 * 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode, "isolated no-bytecode interpreter")
    require(os.geteuid() == 0, "existing Oracle root observer")
    for index, path in enumerate(PATHS):
        scan_check()
        root = {"index": index, "path": path, "entries": 0, "pathAllocatedBytes": 0,
                "uniqueAllocatedBytes": 0, "pendingDirectories": 0,
                "completedDirectories": 0, "initializationError": None}
        roots.append(root)
        try:
            fd = open_dir_chain(path)
            s = os.fstat(fd)
            counted()
            root["fd"] = fd
            root["before"] = fullmeta(s)
            account(root, (), s)
            enqueue(root, (), identity(s))
        except (OSError, StopScan) as exc:
            root["initializationError"] = str(exc)
            mark_error(path, exc)
            if isinstance(exc, StopScan) and time.monotonic() >= SCAN_END:
                raise
    initializing = False
    while queue:
        scan_check()
        index, parts, expected_identity, cost = queue.popleft()
        queue_bytes -= cost
        root = roots[index]
        root["pendingDirectories"] -= 1
        path = root["path"] + ("/" + "/".join(parts) if parts else "")
        active = {"root": root["path"], "path": path}
        fd = None
        try:
            fd = open_dir_chain(path, root["fd"], parts)
            s = os.fstat(fd)
            require(identity(s) == expected_identity, "queued directory identity changed")
            key = (s.st_dev, s.st_ino)
            if key in visited_dirs:
                R["duplicateDirectoryInodesNotTraversed"] += 1
                active = None
                continue
            visited_dirs.add(key)
            with os.scandir(fd) as iterator:
                for entry in iterator:
                    counted()
                    entry_parts = parts + (entry.name,)
                    try:
                        s = os.stat(entry.name, dir_fd=fd, follow_symlinks=False)
                    except OSError as exc:
                        mark_error(path + "/" + entry.name, exc)
                        continue
                    if s.st_dev != DEVICE:
                        R["foreignDeviceEntriesNotTraversed"] += 1
                        continue
                    account(root, entry_parts, s)
                    if stat.S_ISDIR(s.st_mode):
                        if len(entry_parts) >= DEPTH_CAP:
                            mark_error(root["path"] + "/" + "/".join(entry_parts), "depth20 limit; directory not traversed")
                            continue
                        enqueue(root, entry_parts, identity(s))
            root["completedDirectories"] += 1
            active = None
        except OSError as exc:
            mark_error(path, exc)
            active = None
        finally:
            if fd is not None:
                os.close(fd)
                fds.discard(fd)
    if not R["errors"] and not R["omittedErrors"] and not initializing:
        R["status"] = "COMPLETE_FINITE_NOFOLLOW_DEVICE_METADATA_OBSERVATION"
        exit_code = 0
except BaseException as exc:
    R["stopReasons"].append({"type": type(exc).__name__, "message": str(exc)[:256]})
finally:
    R["activeUnfinishedDirectory"] = active
    R["pendingDirectoryCount"] = len(queue)
    R["pendingPathBytes"] = queue_bytes
    queue.clear()
    seen.clear()
    visited_dirs.clear()
    for root in roots:
        fd = root.pop("fd", None)
        if fd is not None:
            try:
                root["after"] = fullmeta(os.fstat(fd))
                root["rootIdentityUnchanged"] = root["after"][:5] == root["before"][:5]
                root["rootFullMetadataUnchanged"] = root["after"] == root["before"]
                if not root["rootIdentityUnchanged"]:
                    mark_error(root["path"], "root identity changed")
            except OSError as exc:
                mark_error(root["path"], exc)
        R["roots"].append(root)
    close_errors = []
    for fd in tuple(fds):
        try:
            os.close(fd)
        except OSError as exc:
            close_errors.append(str(exc)[:128])
    R["closeErrors"] = close_errors
    if close_errors or R["errors"] or R["omittedErrors"] or R["pendingDirectoryCount"] or active is not None or initializing:
        R["status"] = "INCOMPLETE_BOUNDED_OBSERVATION_NOT_ADMISSION"
        exit_code = 1
R["depthTwoBuckets"] = sorted(buckets.values(), key=lambda b: (b["root"], b["relativeDirectory"]))
R["top20DistinctInodeOrdinaryFilesAtLeast1MiB"] = [x[3] for x in sorted(top, key=lambda x: (-x[0], -x[1], x[2]))]
R["limits"] = {"wallSeconds": 20, "scanSeconds": 18, "finalOutputReserveSeconds": 2,
               "entries": 100000, "addressSpaceBytes": 134217728, "fileDescriptors": 32,
               "depth": 20, "buckets": 128, "pendingPathBytes": 8388608}
R["counting"] = "st_blocks*512. Path totals can double-count hardlinks; unique inode totals are first-observed attribution within only this one download-cache root. Roots count once. Symlink inode metadata is counted, targets never followed; foreign-device allocation excluded."
R["bucketMeaning"] = "Disjoint allocation partition: root/immediate files in '.', first-level directory and its immediate files in that directory bucket, deeper entries in their first two directory components."
R["qualification"] = "Point-in-time bounded metadata observation only; no payload/xattrs, immutable snapshot, current consumer, cache validity, deletion, transfer or runtime admission."
R["elapsedSecondsBeforeEncoding"] = round(time.monotonic() - START, 6)
hard_check()
def frame_bytes():
    raw = json.dumps(R, ensure_ascii=True, separators=(",", ":")).encode("utf-8") + b"\n"
    compressed = gzip.compress(raw, compresslevel=1, mtime=0)
    frame = {"schema": "pinkha-bounded-original-json-gzip-transport-v1", "codec": "gzip+base64",
             "jsonBytes": len(raw), "jsonSHA256": hashlib.sha256(raw).hexdigest(),
             "compressedBytes": len(compressed), "compressedSHA256": hashlib.sha256(compressed).hexdigest(),
             "payloadBase64": base64.b64encode(compressed).decode("ascii")}
    return raw, json.dumps(frame, separators=(",", ":")).encode("utf-8") + b"\n"
R["outputRowsOmitted"] = 0
raw, wire = frame_bytes()
while len(raw) > 262144 or len(wire) > 65536:
    hard_check()
    R["status"] = "INCOMPLETE_OUTPUT_BOUND_NOT_ADMISSION"
    exit_code = 1
    if R["depthTwoBuckets"]:
        R["depthTwoBuckets"].pop()
    elif R["top20DistinctInodeOrdinaryFilesAtLeast1MiB"]:
        R["top20DistinctInodeOrdinaryFilesAtLeast1MiB"].pop()
    elif R["errors"]:
        R["errors"].pop()
    else:
        raise RuntimeError("fixed output cannot fit")
    R["outputRowsOmitted"] += 1
    raw, wire = frame_bytes()
hard_check()
sys.stdout.buffer.write(wire)
sys.stdout.buffer.flush()
hard_check()
signal.setitimer(signal.ITIMER_REAL, 0)
raise SystemExit(exit_code)
