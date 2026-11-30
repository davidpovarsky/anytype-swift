#!/usr/bin/env python3
"""Fixed metadata-only bridge for the two actual Native56 uploaded inputs."""
import sys
if sys.flags.dont_write_bytecode != 1:
    raise RuntimeError("Native56 upload metadata requires -B before other imports")
sys.dont_write_bytecode = True
import hashlib
import json
import os
import re
import resource
import signal
import stat
import time
START = time.monotonic()
MIB = 1048576
SOURCE_PATH = "/var/lib/sentinelx/uploads/pinkha-w1-native56-controls-20261130-transfer1/install_native56_controls.py"
BUNDLE_PATH = "/var/lib/sentinelx/uploads/pinkha-w1-native56-controls-20261130-transfer1/native56-controls.bundle"
UPLOAD = SOURCE_PATH.rsplit("/", 1)[0]
ANCESTORS = ("/", "/var", "/var/lib", "/var/lib/sentinelx",
             "/var/lib/sentinelx/uploads", UPLOAD, "/mnt", "/mnt/development",
             "/mnt/development/projects", "/mnt/development/projects/evidence")
INSTALLER_SOURCE = json.loads("{\"bytes\":58473,\"gitBlob\":\"b42d15de2eeaf40f467180be24d9d8877551e4c9\",\"sha256\":\"0f4e4fbd627e83e5918011408cc1a49ee97291514dd82863a87cf4c5e0d50d3e\"}")


HANDLES = [None] * 32
SCANNER = [None]
FD_FAILED = False
CLOSE_ERRORS = []
STOP = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC | os.O_NONBLOCK
OPERATIONS = PEAK_HANDLES = 0
FINALIZING = HOST_ADMITTED = False
LIMITS = {}
DIRS = {}
ROWS = {}
FILES = {}

def need(ok, message):
    if not ok:
        raise RuntimeError("Native56 upload metadata: " + message)

def check_time():
    global OPERATIONS, PEAK_HANDLES
    need(time.monotonic() < START + (7 if FINALIZING else 5),
         "one absolute five-second observation plus two-second final bound")
    need(OPERATIONS < 256 and not FD_FAILED, "bounded metadata operations and certain custody")
    OPERATIONS += 1
    PEAK_HANDLES = max(PEAK_HANDLES, sum(row is not None for row in HANDLES))

def alarm(number, frame):
    raise TimeoutError("Native56 upload metadata absolute deadline or termination")

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")

def unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "no repeated JSON key")
        result[key] = value
    return result

def checked_pin(value, maximum):
    need(type(value) is dict and set(value) == {"gitBlob", "bytes", "sha256"} and
         type(value["bytes"]) is int and 0 < value["bytes"] <= maximum and
         type(value["gitBlob"]) is str and re.fullmatch("[0-9a-f]{40}", value["gitBlob"]) and
         type(value["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", value["sha256"]),
         "whole canonical declared pin")
    return dict(value)

def request():
    need(sys.argv[:1] == ["-c"] and len(sys.argv) == 2 and
         type(sys.argv[1]) is str and sys.argv[1].isascii() and
         0 < len(sys.argv[1]) <= 8192, "one exact bounded received request")
    raw = sys.argv[1].encode("ascii")
    value = json.loads(raw, object_pairs_hook=unique,
        parse_constant=lambda x: (_ for _ in ()).throw(RuntimeError("nonfinite request JSON")))
    need(canonical(value) == raw and type(value) is dict and set(value) == {
        "schema", "source", "bundle", "originalUpload"} and
        value["schema"] == "pinkha-native56-upload-metadata-request-v1",
        "closed canonical noLF metadata request")
    for key, path, maximum in (("source", SOURCE_PATH, 131072),
                                ("bundle", BUNDLE_PATH, 40 * MIB)):
        row = value[key]
        need(type(row) is dict and set(row) == {"path", "pin"} and row["path"] == path,
             "one exact named upload input")
        checked_pin(row["pin"], maximum)
    need(value["source"]["pin"] == INSTALLER_SOURCE,
         "only the current frozen Native56 installer upload")
    provenance = value["originalUpload"]
    need(type(provenance) is dict and set(provenance) == {
        "sourceUpload", "bundleUpload", "rootPreuploadQualification"},
        "actual original upload and prior Root reservation pins")
    for item in provenance.values():
        checked_pin(item, 64 * MIB)
    return value, raw

def limits():
    for name, kind, soft, hard in (
        ("CPU", resource.RLIMIT_CPU, 5, 7), ("AS", resource.RLIMIT_AS, 128 * MIB, 128 * MIB),
        ("FSIZE", resource.RLIMIT_FSIZE, 0, 0), ("NOFILE", resource.RLIMIT_NOFILE, 32, 32),
        ("CORE", resource.RLIMIT_CORE, 0, 0)):
        before = resource.getrlimit(kind)
        def lesser(value, bound):
            need(type(value) is int and (value == resource.RLIM_INFINITY or value >= 0),
                 "actual inherited limit")
            return bound if value == resource.RLIM_INFINITY else min(value, bound)
        ceiling = lesser(before[1], hard)
        applied = (min(lesser(before[0], soft), ceiling), ceiling)
        LIMITS[name] = {"before": list(before), "requestedCeiling": [soft, hard],
                        "applied": list(applied)}
        resource.setrlimit(kind, applied)
        need(tuple(resource.getrlimit(kind)) == applied, "inherited minimum, never a raised limit")

def full(s):
    return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]

def acquire(path, flags, dir_fd=None):
    check_time()
    need(not FD_FAILED, "sticky descriptor custody failure")
    index = next((i for i, row in enumerate(HANDLES) if row is None), None)
    need(index is not None, "fixed32 descriptor custody bound")
    row = [None, os.fsdecode(path), False]
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        HANDLES[index] = row
        try:
            fd = os.open(path, flags, dir_fd=dir_fd)
        except BaseException:
            HANDLES[index] = None
            raise
        row[0] = fd
        return fd
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)

def release(fd):
    global FD_FAILED
    index = next((i for i, row in enumerate(HANDLES)
                  if row is not None and row[0] == fd), None)
    need(index is not None and not HANDLES[index][2],
         "one owned close; never retry a retained uncertain descriptor")
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        row = HANDLES[index]
        row[2] = True
        try:
            os.close(fd)
            HANDLES[index] = None
        except BaseException as error:
            FD_FAILED = True
            CLOSE_ERRORS.append({"fd": fd, "path": row[1],
                                 "error": type(error).__name__ + ": " + str(error)[:200]})
            raise
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)

def custody():
    return {"fixedDescriptorSlots": len(HANDLES),
            "liveRecords": [{"fd": row[0], "path": row[1], "uncertain": row[2]}
                            for row in HANDLES if row is not None],
            "scanner": None if SCANNER[0] is None else {
                "path": SCANNER[0][1], "uncertain": SCANNER[0][2],
                "handleAcquired": SCANNER[0][0] is not None},
            "failed": FD_FAILED, "closeErrors": list(CLOSE_ERRORS),
            "allClosed": all(row is None for row in HANDLES) and SCANNER[0] is None,
            "peakRecords": PEAK_HANDLES}

def whole_pin(raw):
    need(type(raw) is bytes, "whole exact byte string")
    return {"gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest(),
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def actual_stat(parent, name):
    check_time()
    return full(os.stat(name, dir_fd=parent, follow_symlinks=False))

def actual_fd(fd):
    check_time()
    return full(os.fstat(fd))

def location(path):
    if path == "/":
        return None, "/"
    parent, separator, name = path.rpartition("/")
    need((parent or "/") in DIRS, "fixed earlier admitted parent")
    return DIRS[parent or "/"], name

def observe_directory(path):
    parent, name = location(path)
    before = actual_stat(parent, name)
    need(stat.S_ISDIR(int(before[2])), "actual no-follow fixed directory")
    if path == "/":
        need(before[:5] == ["2049", "2", "16877", "0", "0"], "unchanged ROOT owner")
    if path == "/mnt/development":
        need(before[:5] == ["2064", "2", "17917", "1001", "1002"], "unchanged development owner")
    fd = acquire(name, FLAGS, dir_fd=parent)
    check_time()
    need(fd >= 3 and not os.get_inheritable(fd), "owned noninheritable directory descriptor")
    need(actual_fd(fd) == before and actual_stat(parent, name) == before,
         "same fixed directory before/open/after")
    DIRS[path], ROWS[path] = fd, before

def observe_file(key, declaration):
    parent, name = DIRS[UPLOAD], declaration["path"].rsplit("/", 1)[1]
    before = actual_stat(parent, name)
    need(before[0] == "2049" and before[3:7] == [
         "0", "0", "1", str(declaration["pin"]["bytes"])] and
         stat.S_ISREG(int(before[2])) and stat.S_IMODE(int(before[2])) in (0o600, 0o644),
         "actual root-owned single-link input and declared length")
    fd = acquire(name, FILE_FLAGS, dir_fd=parent)
    try:
        check_time()
        need(fd >= 3 and not os.get_inheritable(fd), "owned readonly noninheritable input")
        need(actual_fd(fd) == before and actual_stat(parent, name) == before,
             "same actual input before/open/after; zero payload reads")
        FILES[key] = {"path": declaration["path"], "pin": declaration["pin"],
                      "metadata11": before}
    finally:
        release(fd)

def observe(value, raw):
    for path in ANCESTORS:
        observe_directory(path)
    for key in ("source", "bundle"):
        observe_file(key, value[key])
    for path in ANCESTORS:
        parent, name = location(path)
        need(actual_fd(DIRS[path]) == ROWS[path] and actual_stat(parent, name) == ROWS[path],
             "all ten retained ancestor full11 rows remain exact")
    for key in ("source", "bundle"):
        row = FILES[key]
        need(actual_stat(DIRS[UPLOAD], row["path"].rsplit("/", 1)[1]) == row["metadata11"],
             "both final named full11 rows remain exact")
    return {"schema": "pinkha-native56-upload-metadata-original-stdout-v1",
            "status": "METADATA_ONLY_ORIGINAL_PROVIDER_QUALIFICATION_REQUIRED",
            "request": whole_pin(raw), "originalUpload": value["originalUpload"],
            "ancestors": [{"path": path, "metadata11": ROWS[path]} for path in ANCESTORS],
            "source": FILES["source"], "bundle": FILES["bundle"],
            "expectedPinsAreNotPayloadReadProof": True,
            "payloadBytesRead": 0, "directoryEnumerations": 0,
            "writes": 0, "children": 0, "unknownDescriptorsClosed": 0,
            "installationOrRuntimeAdmission": False}

def cleanup():
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        for row in reversed(HANDLES):
            if row is not None and row[0] is not None and not row[2]:
                try:
                    release(row[0])
                except BaseException:
                    pass
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)

def main():
    global HOST_ADMITTED, FINALIZING
    result = None
    failure = None
    try:
        need(os.getuid() == os.geteuid() == os.getgid() == os.getegid() == 0 and
             os.uname().nodename == "torah-social" and os.uname().machine == "aarch64" and
             sys.flags.isolated == 1 and sys.flags.optimize == 0 and
             sys.flags.dont_write_bytecode == 1 and sys.dont_write_bytecode,
             "already authorized isolated root Oracle observation")
        need(signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0) and
             signal.getsignal(signal.SIGALRM) in (signal.SIG_DFL, signal.SIG_IGN) and
             not signal.pthread_sigmask(signal.SIG_BLOCK, []),
             "no inherited timer or blocked signal state is displaced")
        HOST_ADMITTED = True
        value, raw = request()
        for number in STOP:
            signal.signal(number, alarm)
        signal.setitimer(signal.ITIMER_REAL, max(0.000001, START + 5 - time.monotonic()))
        limits()
        result = observe(value, raw)
        check_time()
    except BaseException as error:
        failure = error
    if not HOST_ADMITTED:
        raise failure
    FINALIZING = True
    remaining = START + 7 - time.monotonic()
    if remaining > 0:
        signal.signal(signal.SIGALRM, alarm)
        signal.setitimer(signal.ITIMER_REAL, remaining)
    try:
        cleanup()
    except BaseException as error:
        if failure is None:
            failure = error
    closed = custody()
    if (not closed["allClosed"] or FD_FAILED or CLOSE_ERRORS) and failure is None:
        failure = RuntimeError("uncertain metadata descriptor closure")
    if failure is not None:
        result = {"schema": "pinkha-native56-upload-metadata-original-stdout-v1",
                  "status": "FAIL_UPLOAD_METADATA",
                  "error": {"type": type(failure).__name__, "message": str(failure)[:1024]},
                  "partialAncestors": [{"path": path, "metadata11": row} for path, row in ROWS.items()],
                  "partialFiles": FILES, "payloadBytesRead": 0, "writes": 0, "children": 0,
                  "installationOrRuntimeAdmission": False}
    result.update(custody=closed, resourceLimits=LIMITS,
                  operations=OPERATIONS, elapsedSeconds=time.monotonic() - START)
    encoded = canonical(result) + b"\n"
    need(len(encoded) <= 16384 and time.monotonic() < START + 7,
         "whole bounded original observation output")
    sys.stdout.buffer.write(encoded)
    sys.stdout.buffer.flush()
    need(time.monotonic() < START + 7, "absolute deadline through final original output")
    signal.setitimer(signal.ITIMER_REAL, 0)
    return 0 if failure is None else 1

if __name__ == "__main__":
    raise SystemExit(main())
