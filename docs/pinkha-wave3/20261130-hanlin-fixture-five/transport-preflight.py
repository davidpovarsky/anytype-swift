#!/usr/bin/env python3
"""Read-only admission before the separately reviewed private source upload."""
import os
import sys
sys.dont_write_bytecode = True
import json
from pathlib import Path
import signal
import time

ROOT = Path("/Users/m1/builds/pinkha-hanlin-63bc-fixture-admission-qualification-20261130-1")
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

def main():
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(10)
    before = available()
    print(json.dumps({"phase": "BEFORE_PRIVATE_SOURCE_UPLOAD", "freeBytes": before,
                      "admissionBytes": ADMISSION, "root": str(ROOT)}), flush=True)
    after = identity_and_admission()
    signal.alarm(0)
    print(json.dumps({"schema": "pinkha-fixture-upload-admission-v1",
                      "status": "PASS_TRANSPORT_ADMISSION_ONLY",
                      "uid": os.getuid(), "gid": os.getgid(),
                      "platform": sys.platform, "architecture": os.uname().machine,
                      "freeBytesBefore": before, "freeBytesAfter": after,
                      "admissionBytes": ADMISSION, "liveFloorAndReserveBytes": FLOOR + RESERVE,
                      "ownedAllocationCapBytes": OWNED, "programWrites": 0,
                      "children": 0, "networkRequests": 0,
                      "qualificationInvoked": False}), flush=True)

if __name__ == "__main__":
    main()
