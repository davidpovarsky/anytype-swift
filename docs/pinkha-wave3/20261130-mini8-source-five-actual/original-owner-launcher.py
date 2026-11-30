#!/usr/bin/env python3
"""Authenticate the returned private upload, then exec the unchanged reviewed source."""
import os
import sys
sys.dont_write_bytecode = True
import json
from pathlib import Path
import signal
import time

ROOT = Path("/Users/m1/builds/pinkha-mini8-family-source-five-20261130-1")
DATA = Path("/System/Volumes/Data")
FLOOR = 2 * 1024 ** 3
RESERVE = 128 * 1024 ** 2
OWNED = 16 * 1024 ** 2
ADMISSION = FLOOR + RESERVE + OWNED
START = time.monotonic()

def require(value, reason):
    if not value:
        raise ValueError(reason)

def available():
    value = os.statvfs(DATA)
    return value.f_bavail * value.f_frsize

def identity_and_admission():
    require(os.getuid() == 501 and os.getgid() == 20 and sys.platform == "darwin"
            and os.uname().machine == "arm64", "original Mac identity required")
    require(ROOT.parent.resolve(strict=True) == ROOT.parent and not os.path.lexists(ROOT),
            "unchanged fresh qualification namespace required")
    value = available()
    require(value >= ADMISSION, "unchanged fresh2GiB+128MiB+16MiB admission refused")
    require(time.monotonic() - START < 10, "bounded transport control expired")
    return value

def expired(_number, _frame):
    raise TimeoutError("transport control exceeded10s")

import hashlib
import stat

PYTHON = "/opt/homebrew/opt/python@3.12/bin/python3.12"
SOURCE_BYTES = 3877486
SOURCE_SHA256 = "fe8ed34efa005282f00fe3d5044ea8084a8394ea9639801fe324e1d4ce587895"
SOURCE_GIT_BLOB = "c1bd91220809fa7f21e6f7c20cb9c08f6bcf1e7d"
CONTROL_ALLOWANCE = 8 * 1024 ** 2
SMALL_CONTROL_AND_METADATA_ALLOWANCE = 192 * 1024
FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
          "st_size", "st_mtime_ns", "st_ctime_ns", "st_blocks")

def metadata(value):
    return {name: getattr(value, name) for name in FIELDS}

def main():
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(10)
    free_before = identity_and_admission()
    require(len(sys.argv) == 2, "one exact upload_complete returned path required")
    raw_path = sys.argv[1]
    require(raw_path.startswith("/") and "\\" not in raw_path
            and all(ord(value) >= 32 and ord(value) != 127 for value in raw_path),
            "literal absolute returned upload path required")
    reported = Path(raw_path)
    require(str(reported) == raw_path and all(part not in (".", "..") for part in raw_path.split("/")[1:]),
            "noncanonical returned path")
    before = reported.lstat()
    require(stat.S_ISREG(before.st_mode) and not stat.S_ISLNK(before.st_mode)
            and before.st_uid == 501 and before.st_gid == 20 and before.st_nlink == 1
            and before.st_size == SOURCE_BYTES and stat.S_IMODE(before.st_mode) & 0o022 == 0,
            "private whole uploaded source identity required")
    resolved = reported.resolve(strict=True)
    require(resolved.is_absolute() and ROOT not in resolved.parents and resolved != ROOT
            and metadata(resolved.lstat()) == metadata(before)
            and before.st_dev == DATA.stat().st_dev,
            "returned upload must resolve to that same private regular file on Data")
    allocated = before.st_blocks * 512
    require(allocated >= SOURCE_BYTES and 2 * allocated + SMALL_CONTROL_AND_METADATA_ALLOWANCE
            <= CONTROL_ALLOWANCE, "two-copy source transport exceeds its reviewed8MiB charge within original16MiB overall cap")
    own_control = Path(__file__).lstat()
    require(stat.S_ISREG(own_control.st_mode)
            and own_control.st_blocks * 512 <= 32 * 1024,
            "small launcher allocation exceeds its declared control allowance")
    fd = os.open(resolved, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    sha = hashlib.sha256()
    git = hashlib.sha1(b"blob " + str(SOURCE_BYTES).encode() + b"\0")
    count = 0
    try:
        require(metadata(os.fstat(fd)) == metadata(before), "uploaded source changed before read")
        while True:
            chunk = os.read(fd, min(65536, SOURCE_BYTES + 1 - count))
            if not chunk:
                break
            count += len(chunk)
            require(count <= SOURCE_BYTES, "uploaded source grew")
            sha.update(chunk)
            git.update(chunk)
        require(count == SOURCE_BYTES and sha.hexdigest() == SOURCE_SHA256
                and git.hexdigest() == SOURCE_GIT_BLOB, "whole uploaded source bytes differ")
        require(metadata(os.fstat(fd)) == metadata(before)
                and metadata(resolved.lstat()) == metadata(before)
                and metadata(reported.lstat()) == metadata(before)
                and reported.resolve(strict=True) == resolved,
                "complete uploaded source metadata changed during read")
    finally:
        os.close(fd)
    free_after = identity_and_admission()
    record = {"schema": "pinkha-fixture-private-upload-launch-v1",
              "status": "AUTHENTICATED_BEFORE_EXEC",
              "reportedUploadPath": str(reported), "resolvedUploadPath": str(resolved),
              "bytes": count, "sha256": sha.hexdigest(), "gitBlob": git.hexdigest(),
              "metadataBefore": metadata(before), "metadataAfter": metadata(resolved.lstat()),
              "sourceAllocatedBytes": allocated, "transportAllowanceBytes": CONTROL_ALLOWANCE,
              "twoSourceCopiesPlusSmallControlAllowanceBytes":
                  2 * allocated + SMALL_CONTROL_AND_METADATA_ALLOWANCE,
              "smallControlAndMetadataAllowanceBytes": SMALL_CONTROL_AND_METADATA_ALLOWANCE,
              "freeBytesBefore": free_before, "freeBytesAfter": free_after,
              "programWrites": 0, "childrenCreatedByLauncher": 0,
              "handoffMechanism": "os.execv_same_process",
              "argv": [PYTHON, "-B", str(resolved)],
              "qualificationResult": "NOT_YET_OBSERVED"}
    require(record["metadataAfter"] == metadata(before), "uploaded source changed before exec")
    print(json.dumps(record, sort_keys=True), flush=True)
    require(metadata(resolved.lstat()) == metadata(before)
            and reported.resolve(strict=True) == resolved, "upload changed at exec boundary")
    signal.alarm(0)
    os.execv(PYTHON, [PYTHON, "-B", str(resolved)])

if __name__ == "__main__":
    main()
