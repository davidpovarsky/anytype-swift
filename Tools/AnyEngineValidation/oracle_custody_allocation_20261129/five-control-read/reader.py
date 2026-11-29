import sys
sys.dont_write_bytecode = True
import os, stat, json, hashlib, time, signal, resource, gzip, base64
START = time.monotonic()
DEADLINE = START + 10.0
SPECS = (
    ("/var/lib/pinkha-w1-offhost-custody-20261127/four-frozen-e-attempt3/READY-TO-RETIRE.json", 915),
    ("/var/lib/pinkha-w1-offhost-custody-20261127/four-frozen-e-attempt3/restoration-map.json", 7378),
    ("/var/lib/pinkha-w1-offhost-custody-20261127/four-frozen-e-attempt3/result.json", 53468),
    ("/var/lib/pinkha-w1-root-swift-offhost-custody-20261127/attempt2/READY-TO-RETIRE.json", 817),
    ("/var/lib/pinkha-w1-root-swift-offhost-custody-20261127/attempt2/result.json", 30383),
)
def require(ok, message):
    if not ok:
        raise RuntimeError(message)
def checkpoint():
    require(time.monotonic() < DEADLINE, "ten-second reader deadline")
def alarm_handler(signum, frame):
    raise TimeoutError("ten-second reader alarm")
def metadata(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid,
            s.st_nlink, s.st_size, s.st_blocks,
            str(s.st_atime_ns), str(s.st_mtime_ns), str(s.st_ctime_ns)]
FD_FLAGS = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NOATIME
opened = []
directories = {}
file_handles = []
result = {
    "schema": "pinkha-five-offhost-custody-records-noatime-read-v1",
    "status": "UNQUALIFIED",
    "metadataOrder": ["device", "inode", "mode", "uid", "gid", "nlink", "size", "blocks", "atime_ns_decimal", "mtime_ns_decimal", "ctime_ns_decimal"],
    "files": [],
    "directories": [],
    "declaredFiles": 5,
    "declaredPayloadBytes": 92961,
    "bytesRead": 0,
    "directoryEnumeration": False,
    "followedSymlinks": False,
    "writesRequested": 0,
    "childrenCreated": 0,
    "compilerOrNativeInvocations": 0,
    "noAllocationOrRuntimeGrant": True,
}
signal.signal(signal.SIGALRM, alarm_handler)
signal.setitimer(signal.ITIMER_REAL, 10.0)
exit_code = 1
try:
    resource.setrlimit(resource.RLIMIT_AS, (128 * 1024 * 1024, 128 * 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode, "isolated no-bytecode interpreter")
    require(os.geteuid() == 0, "existing Oracle root reader")
    root_before = metadata(os.stat("/", follow_symlinks=False))
    root_fd = os.open("/", FD_FLAGS | os.O_DIRECTORY)
    opened.append(root_fd)
    require(metadata(os.fstat(root_fd)) == root_before, "root before/open metadata")
    directories["/"] = (root_fd, None, None, root_before)
    def parent_for(path):
        current = "/"
        for component in path.split("/")[1:-1]:
            checkpoint()
            child = current.rstrip("/") + "/" + component
            if child not in directories:
                parent_fd = directories[current][0]
                before = metadata(os.stat(component, dir_fd=parent_fd, follow_symlinks=False))
                require(stat.S_ISDIR(before[2]), "non-directory ancestor")
                fd = os.open(component, FD_FLAGS | os.O_DIRECTORY, dir_fd=parent_fd)
                opened.append(fd)
                require(metadata(os.fstat(fd)) == before, "ancestor before/open metadata")
                directories[child] = (fd, parent_fd, component, before)
            current = child
        return directories[current][0], path.rsplit("/", 1)[1]
    for path, expected_bytes in SPECS:
        checkpoint()
        parent_fd, name = parent_for(path)
        before = metadata(os.stat(name, dir_fd=parent_fd, follow_symlinks=False))
        require(stat.S_ISREG(before[2]), "nonregular manifest")
        require(before[6] == expected_bytes, "observed exact byte length changed")
        fd = os.open(name, FD_FLAGS, dir_fd=parent_fd)
        opened.append(fd)
        at_open = metadata(os.fstat(fd))
        require(at_open == before, "file before/open metadata")
        pieces = []
        remaining = expected_bytes
        while remaining:
            checkpoint()
            piece = os.read(fd, min(8192, remaining))
            require(bool(piece), "unexpected EOF")
            pieces.append(piece)
            remaining -= len(piece)
            result["bytesRead"] += len(piece)
            require(result["bytesRead"] <= 92961, "aggregate input bound")
        require(os.read(fd, 1) == b"", "unexpected bytes beyond observed size")
        raw = b"".join(pieces)
        text = raw.decode("utf-8", "strict")
        require(isinstance(json.loads(text), (dict, list)), "expected JSON control")
        after_read = metadata(os.fstat(fd))
        path_after_read = metadata(os.stat(name, dir_fd=parent_fd, follow_symlinks=False))
        require(after_read == before == path_after_read, "file changed during read")
        item = {
            "path": path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "beforeOpen": before, "fdAtOpen": at_open,
            "fdAfterRead": after_read, "pathAfterRead": path_after_read,
            "rawUTF8": text,
        }
        result["files"].append(item)
        file_handles.append((fd, parent_fd, name, before, item))
    for fd, parent_fd, name, before, item in file_handles:
        checkpoint()
        final_fd = metadata(os.fstat(fd))
        final_path = metadata(os.stat(name, dir_fd=parent_fd, follow_symlinks=False))
        require(final_fd == before == final_path, "file final metadata")
        item["fdAtFinal"] = final_fd
        item["pathAtFinal"] = final_path
    for path, (fd, parent_fd, name, before) in directories.items():
        checkpoint()
        final_fd = metadata(os.fstat(fd))
        final_path = metadata(os.stat("/", follow_symlinks=False)) if parent_fd is None else metadata(os.stat(name, dir_fd=parent_fd, follow_symlinks=False))
        require(final_fd == before == final_path, "ancestor final metadata")
        result["directories"].append({"path": path, "beforeOpen": before, "fdAtFinal": final_fd, "pathAtFinal": final_path})
    require(len(result["files"]) == 5 and result["bytesRead"] == 92961, "exact complete file set")
    result["status"] = "PASS_EXACT_FIVE_JSON_CONTROL_READ_NOATIME_METADATA_UNCHANGED"
    result["allBeforeOpenAfterFinalMetadataExact"] = True
    exit_code = 0
except BaseException as exc:
    result["status"] = "FAIL_BOUNDED_READ_NO_RETRY"
    result["error"] = {"type": type(exc).__name__, "message": str(exc)[:512]}
finally:
    close_errors = []
    for fd in reversed(opened):
        try:
            os.close(fd)
        except OSError as exc:
            close_errors.append(str(exc)[:128])
    result["closedDescriptorCount"] = len(opened) - len(close_errors)
    result["closeErrors"] = close_errors
    if close_errors:
        exit_code = 1
        result["status"] = "FAIL_BOUNDED_READ_NO_RETRY"
result["elapsedSeconds"] = round(time.monotonic() - START, 6)
checkpoint()
encoded = json.dumps(result, ensure_ascii=True, separators=(",", ":")).encode("utf-8") + b"\n"
require(len(encoded) <= 262144, "bounded decoded observation")
compressed = gzip.compress(encoded, compresslevel=6, mtime=0)
frame = {
    "schema": "pinkha-bounded-original-json-gzip-transport-v1",
    "codec": "gzip+base64",
    "jsonBytes": len(encoded),
    "jsonSHA256": hashlib.sha256(encoded).hexdigest(),
    "compressedBytes": len(compressed),
    "compressedSHA256": hashlib.sha256(compressed).hexdigest(),
    "payloadBase64": base64.b64encode(compressed).decode("ascii"),
}
wire = json.dumps(frame, ensure_ascii=True, separators=(",", ":")).encode("utf-8") + b"\n"
require(len(wire) <= 65536, "bounded stdout")
sys.stdout.buffer.write(wire)
sys.stdout.buffer.flush()
checkpoint()
signal.setitimer(signal.ITIMER_REAL, 0)
raise SystemExit(exit_code)
