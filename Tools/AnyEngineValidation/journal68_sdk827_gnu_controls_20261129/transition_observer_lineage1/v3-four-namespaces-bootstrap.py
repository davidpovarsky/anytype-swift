import sys
sys.dont_write_bytecode = True
import os
import time
import signal
import resource
import hashlib
import json
import stat

SOURCE_PIN = {"gitBlob":"d54e08f12da437c8410d0bd97098a848c47bc64a","bytes":75745,"sha256":"a86633bc7562ca8dca8bfb43f85cad81bf509cda7605b1ba228311c1506bab21"}
START = time.monotonic()
control = int(sys.argv[1])
parent = int(sys.argv[2])
deadline = float(sys.argv[3])

def refuse(message):
    raise RuntimeError("fixed observer bootstrap: " + message)

def need(value, message):
    if not value:
        refuse(message)

def expired(_number, _frame):
    refuse("five-second source ingress deadline")

def tick():
    need(time.monotonic() < deadline, "source ingress remains within fixed five seconds")

def limits():
    return {"addressSpace": list(resource.getrlimit(resource.RLIMIT_AS)),
            "cpu": list(resource.getrlimit(resource.RLIMIT_CPU)),
            "descriptors": list(resource.getrlimit(resource.RLIMIT_NOFILE)),
            "fileSize": list(resource.getrlimit(resource.RLIMIT_FSIZE)),
            "core": list(resource.getrlimit(resource.RLIMIT_CORE))}

try:
    need(len(sys.argv) == 4 and 3 <= control < 32 and parent > 1,
         "closed source ingress arguments")
    need(0 < deadline - time.monotonic() <= 5, "original absolute ingress deadline")
    signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, max(.001, deadline - time.monotonic()))
    need(sys.flags.isolated == 1 and sys.flags.no_site == 1 and
         sys.flags.dont_write_bytecode == 1 and sys.flags.optimize == 0,
         "unoptimized -I -S -B interpreter")
    need(sys.executable == "/usr/bin/python3" and os.getcwd() == "/" and
         os.getppid() == parent and os.getpid() == os.getpgrp() == os.getsid(0),
         "actual new worker identity and isolated invocation")
    expected_limits = {"addressSpace": [134217728, 134217728], "cpu": [3, 4],
                       "descriptors": [32, 32], "fileSize": [0, 0], "core": [0, 0]}
    need(limits() == expected_limits, "unchanged observer hard limits before source ingress")
    for fd in (0, 1, 2, control):
        need(stat.S_ISFIFO(os.fstat(fd).st_mode), "only owned transport pipes")
    initial_rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    raw = bytearray()
    while len(raw) < SOURCE_PIN["bytes"]:
        tick()
        piece = os.read(0, min(16384, SOURCE_PIN["bytes"] - len(raw)))
        need(bool(piece), "complete exact source on stdin")
        raw.extend(piece)
    tick()
    need(not os.read(0, 1), "exact source EOF without trailing bytes")
    source = bytes(raw)
    need(hashlib.sha256(source).hexdigest() == SOURCE_PIN["sha256"],
         "whole original observer SHA256")
    git = hashlib.sha1(b"blob " + str(len(source)).encode("ascii") + b"\0" + source).hexdigest()
    need(git == SOURCE_PIN["gitBlob"], "whole original observer Git blob identity")
    code = compile(source, "<fixed-observer-" + SOURCE_PIN["gitBlob"] + ">", "exec")
    tick()
    receipt = {
        "schema": "pinkha-gnu-transition-new-worker-bootstrap-v1",
        "status": "EXACT_ORIGINAL_OBSERVER_READY_NOT_OBSERVER_ACCEPTANCE",
        "pid": os.getpid(), "parentPID": os.getppid(), "pgid": os.getpgrp(),
        "sid": os.getsid(0), "sourcePin": SOURCE_PIN, "sourceBytesRead": len(source),
        "isolated": sys.flags.isolated, "noSite": sys.flags.no_site,
        "dontWriteBytecode": bool(sys.dont_write_bytecode),
        "optimize": sys.flags.optimize, "limits": expected_limits,
        "realInitialSelfMaxRSSBytes": initial_rss,
        "realPreObserverSelfMaxRSSBytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
        "counterAssignedOrReset": False, "originalObserverUnmodified": True,
        "cwd": os.getcwd()
    }
    frame = json.dumps(receipt, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=True, allow_nan=False).encode("ascii") + b"\n"
    need(len(frame) <= 4096, "bounded separate bootstrap receipt")
    at = 0
    while at < len(frame):
        tick()
        count = os.write(control, frame[at:])
        need(count > 0, "bootstrap receipt pipe progress")
        at += count
    os.close(control)
    # This lists only this new worker's descriptor numbers, never their targets.
    # The transient directory-list descriptor is already closed when checked.
    present = []
    names = os.listdir("/proc/%d/fd" % os.getpid())
    need(len(names) <= 32, "finite self-only descriptor census")
    for name in names:
        need(name.isascii() and name.isdigit(), "decimal self descriptor name")
        number = int(name)
        try:
            os.fstat(number)
        except OSError as error:
            if error.errno == 9:
                continue
            raise
        present.append(number)
    need(sorted(present) == [0, 1, 2], "only standard pipes reach the observer")
    tick()
except BaseException as error:
    message = ("OBSERVER_BOOTSTRAP_REFUSED " + type(error).__name__ + ": " +
               str(error)[:1500] + "\n").encode("utf-8", "backslashreplace")
    try:
        os.write(2, message[:8192])
    finally:
        raise SystemExit(125)

# Exact unchanged source installs its own original twenty-second alarm and
# RUSAGE_SELF maximum-RSS checks. SystemExit and its stdout remain untouched.
exec(code, {"__name__": "__main__",
            "__file__": "<fixed-observer-" + SOURCE_PIN["gitBlob"] + ">"})
