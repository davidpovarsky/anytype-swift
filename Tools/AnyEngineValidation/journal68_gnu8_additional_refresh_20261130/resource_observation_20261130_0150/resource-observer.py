#!/usr/bin/env python3
"""One fixed read-only resource observation; no runtime admission or cleanup."""
import datetime
import json
import os
import resource
import time

started = time.monotonic()
assert os.uname().nodename == "torah-social" and os.uname().machine == "aarch64"
assert os.getuid() == os.geteuid() == 0
applied = []
for name, kind, ceiling in (
    ("AS", resource.RLIMIT_AS, 67108864),
    ("CPU", resource.RLIMIT_CPU, 2),
    ("NOFILE", resource.RLIMIT_NOFILE, 32),
    ("FSIZE", resource.RLIMIT_FSIZE, 0),
    ("CORE", resource.RLIMIT_CORE, 0),
):
    old = resource.getrlimit(kind)
    hard = ceiling if old[1] == resource.RLIM_INFINITY else min(old[1], ceiling)
    soft = hard if old[0] == resource.RLIM_INFINITY else min(old[0], hard)
    resource.setrlimit(kind, (soft, hard))
    assert resource.getrlimit(kind) == (soft, hard)
    applied.append({"name": name, "before": [str(v) for v in old],
                    "applied": [str(soft), str(hard)]})
rows = []
for path in ("/", "/mnt/development", "/dev/shm"):
    v = os.statvfs(path)
    rows.append({"path": path, "availableBytes": v.f_bavail * v.f_frsize,
                 "totalBytes": v.f_blocks * v.f_frsize,
                 "freeInodes": v.f_favail, "blockBytes": v.f_frsize})
with open("/proc/meminfo", "rb") as handle:
    raw = handle.read(65537)
assert 0 < len(raw) <= 65536
mem = [line.split() for line in raw.splitlines() if line.startswith(b"MemAvailable:")]
assert len(mem) == 1 and len(mem[0]) == 3 and mem[0][1].isdigit() and mem[0][2] == b"kB"
result = {
    "schema": "pinkha-w1-fixed-resource-observation-v1",
    "status": "OBSERVATION_ONLY_NO_RUNTIME_ADMISSION",
    "observedUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "host": os.uname().nodename, "filesystemRows": rows,
    "MemAvailableBytes": int(mem[0][1]) * 1024,
    "memoryRecordBytes": len(raw), "appliedLimits": applied,
    "targetMutations": 0, "subprocesses": 0, "compilerInvocations": 0,
    "userPayloadReads": 0, "directoryEnumerations": 0,
    "seconds": time.monotonic() - started
}
print(json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False))
