#!/usr/bin/env python3
"""Read only seven named originals from the closed one-shot offline qualification."""
import os
import sys
sys.dont_write_bytecode = True
import base64
import hashlib
import json
from pathlib import Path
import signal
import stat
import time

ROOT = Path("/Users/m1/builds/pinkha-hanlin-63bc-fixture-admission-qualification-20261130-1")
NAMES = (
    "receipt.original.json",
    "commands/new-fixture-admission-five/original.log",
    "commands/new-fixture-admission-five/result.json",
    "commands/new-fixture-admission-five/process-exit.json",
    "source-before.json",
    "source-after.json",
    "syntax.original.json",
)
FLOOR = 2 * 1024 ** 3
RESERVE = 128 * 1024 ** 2
ADMISSION = FLOOR + RESERVE + 16 * 1024 ** 2
LIMIT = 128 * 1024
FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
          "st_size", "st_mtime_ns", "st_ctime_ns", "st_blocks")
START = time.monotonic()

def require(value, reason):
    if not value:
        raise ValueError(reason)

def free():
    value = os.statvfs("/System/Volumes/Data")
    return value.f_bavail * value.f_frsize

def meta(value):
    return {key: getattr(value, key) for key in FIELDS}

def expired(_number, _frame):
    raise TimeoutError("seven-original read exceeded15s")

def main():
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(15)
    require(os.getuid() == 501 and os.getgid() == 20 and sys.platform == "darwin"
            and os.uname().machine == "arm64", "original Mac identity required")
    initial = free()
    require(initial >= ADMISSION, "unchanged admission refused before originals")
    root_before = ROOT.lstat()
    require(stat.S_ISDIR(root_before.st_mode) and not stat.S_ISLNK(root_before.st_mode)
            and root_before.st_uid == 501 and root_before.st_gid == 20
            and ROOT.resolve(strict=True) == ROOT, "exact physical qualification root required")
    rows, total, minimum = [], 0, initial
    for name in NAMES:
        require(time.monotonic() - START < 15, "bounded read deadline")
        minimum = min(minimum, free())
        require(minimum >= FLOOR + RESERVE, "unchanged live reserve refused")
        path = ROOT / name
        before = path.lstat()
        require(path.resolve(strict=True) == path and ROOT in path.parents
                and stat.S_ISREG(before.st_mode) and not stat.S_ISLNK(before.st_mode)
                and before.st_uid == 501 and before.st_gid == 20 and before.st_nlink == 1
                and 0 <= before.st_size <= LIMIT and total + before.st_size <= LIMIT,
                "exact bounded original file required: " + name)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        pieces, count = [], 0
        try:
            require(meta(os.fstat(fd)) == meta(before), "file changed before read")
            while True:
                piece = os.read(fd, min(32768, before.st_size + 1 - count))
                if not piece:
                    break
                count += len(piece)
                require(count <= before.st_size, "original grew while reading")
                pieces.append(piece)
            after = path.lstat()
            require(count == before.st_size and meta(os.fstat(fd)) == meta(before)
                    and meta(after) == meta(before), "whole original metadata changed")
        finally:
            os.close(fd)
        raw = b"".join(pieces)
        sha = hashlib.sha256(raw).hexdigest()
        if name == "receipt.original.json":
            require(len(raw) == 4484 and sha ==
                    "370aef693108e4c4cc894d63cd9418314901c1a08b8570a5cb081a72a5eb0ef6",
                    "Root-observed whole actual receipt differs")
        rows.append({"relativePath": name, "path": str(path), "bytes": len(raw),
                     "sha256": sha, "metadataBefore": meta(before),
                     "metadataAfter": meta(after),
                     "atimeBeforeNs": before.st_atime_ns, "atimeAfterNs": after.st_atime_ns,
                     "contentBase64": base64.b64encode(raw).decode("ascii")})
        total += len(raw)
    minimum = min(minimum, free())
    require(minimum >= FLOOR + RESERVE and time.monotonic() - START < 15
            and meta(ROOT.lstat()) == meta(root_before), "final read boundary changed")
    result = {"schema": "pinkha-fixture-five-seven-originals-read-v1",
              "status": "PASS_WHOLE_ORIGINAL_READ_ONLY",
              "root": str(ROOT), "files": rows, "fileCount": len(rows),
              "logicalBytes": total, "maximumLogicalBytes": LIMIT,
              "freeBytesBefore": initial, "minimumFreeBytes": minimum,
              "freeBytesAfter": free(), "durationSeconds": time.monotonic() - START,
              "children": 0, "programWrites": 0, "importsOfCandidateCode": 0,
              "testsReplayed": 0, "networkRequests": 0}
    output = json.dumps(result, sort_keys=True)
    require(len(output.encode("utf-8")) <= 256 * 1024, "bounded original output exceeded")
    signal.alarm(0)
    print(output, flush=True)

if __name__ == "__main__":
    main()
