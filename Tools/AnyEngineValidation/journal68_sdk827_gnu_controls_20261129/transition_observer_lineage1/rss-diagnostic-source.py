"""Current provider-process RSS diagnostic only; no input or runtime admission."""
import sys
sys.dont_write_bytecode = True
import os
import json
import time
import resource
import signal
import hashlib
import re

START = time.monotonic()
DEADLINE = START + 5
FDS = []
ROWS = []
SIGNALS = {signal.SIGALRM}
STATUS_CAP = 32768
OUTPUT_CAP = 98304


def need(value, message):
    if not value:
        raise RuntimeError(message)


def check():
    need(time.monotonic() < DEADLINE, "five-second self-metadata diagnostic bound")


def alarm(_number, _frame):
    raise RuntimeError("five-second self-metadata diagnostic alarm")


def opened(path, flags, parent=None):
    check()
    old = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
    try:
        fd = os.open(path, flags) if parent is None else os.open(path, flags, dir_fd=parent)
        FDS.append(fd)
        return fd
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, old)


def closed(fd):
    old = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
    try:
        if fd in FDS:
            os.close(fd)
            FDS.remove(fd)
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, old)


def sample(index):
    check()
    pid = os.getpid()
    before = resource.getrusage(resource.RUSAGE_SELF)
    handles = []
    raw = bytearray()
    try:
        flags = os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        proc = opened("/proc", flags)
        handles.append(proc)
        own = opened(str(pid), flags, proc)
        handles.append(own)
        fd = opened("status", os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC, own)
        handles.append(fd)
        while len(raw) < STATUS_CAP:
            check()
            block = os.read(fd, min(4096, STATUS_CAP - len(raw)))
            if not block:
                break
            raw.extend(block)
        need(len(raw) < STATUS_CAP, "complete bounded own status body")
    finally:
        for fd in reversed(handles):
            closed(fd)
    after = resource.getrusage(resource.RUSAGE_SELF)
    text = bytes(raw).decode("ascii", "strict")
    selected = {}
    for key in ("Pid", "PPid", "Tgid", "Threads", "VmRSS", "VmHWM"):
        matches = re.findall(r"^" + key + r":\s*(.*?)\s*$", text, re.M)
        need(len(matches) == 1, "one exact own-status field: " + key)
        value = matches[0]
        if key in ("VmRSS", "VmHWM"):
            match = re.fullmatch(r"([0-9]+)\s+kB", value)
            need(match is not None, "Linux KiB status unit")
            selected[key + "Bytes"] = int(match.group(1)) * 1024
        else:
            need(value.isdecimal(), "integer own-status field")
            selected[key] = int(value)
    need(selected["Pid"] == selected["Tgid"] == pid == os.getpid(),
         "same positively named current provider process")
    return {
        "sample": index,
        "pid": pid,
        "rusageSelfBeforeMaxRSSKiB": before.ru_maxrss,
        "rusageSelfAfterMaxRSSKiB": after.ru_maxrss,
        "rusageSelfBeforeMaxRSSBytes": before.ru_maxrss * 1024,
        "rusageSelfAfterMaxRSSBytes": after.ru_maxrss * 1024,
        "status": selected,
        "wholeStatusUTF8": text,
        "wholeStatusBytes": len(raw),
        "wholeStatusSHA256": hashlib.sha256(raw).hexdigest()
    }


resource.setrlimit(resource.RLIMIT_AS, (268435456, 268435456))
resource.setrlimit(resource.RLIMIT_CPU, (2, 3))
resource.setrlimit(resource.RLIMIT_NOFILE, (16, 16))
resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
signal.signal(signal.SIGALRM, alarm)
signal.setitimer(signal.ITIMER_REAL, max(0.001, DEADLINE - time.monotonic()))
out = {"schema": "pinkha-gnu-transition-provider-self-rss-diagnostic-v1",
       "status": "FAIL", "rows": ROWS, "children": 0, "targetWrites": 0,
       "projectOrConfigurationReads": 0, "original64MiBRSSGateUnchanged": True,
       "runtimeAcceptance": False, "inheritedLifetimePeakEstablished": False}
try:
    need(os.uname().nodename == "torah-social" and os.uname().machine == "aarch64",
         "exact Oracle aarch64 observer")
    out["python"] = {"version": sys.version, "executable": sys.executable,
                     "isolated": sys.flags.isolated, "noSite": sys.flags.no_site,
                     "dontWriteBytecode": sys.dont_write_bytecode}
    ROWS.append(sample(1))
    ROWS.append(sample(2))
    need(not FDS and ROWS[0]["pid"] == ROWS[1]["pid"],
         "same process and all owned descriptors closed")
    out["status"] = "SELF_RUSAGE_AND_CURRENT_MM_STATUS_OBSERVED_NOT_ADMISSION"
except BaseException as error:
    out["error"] = {"type": type(error).__name__, "message": str(error)[:1000]}
finally:
    errors = []
    for fd in list(reversed(FDS)):
        try:
            closed(fd)
        except BaseException as error:
            errors.append({"type": type(error).__name__, "message": str(error)[:200]})
    out["cleanupErrors"] = errors
    out["allOwnedDescriptorsClosed"] = not FDS and not errors
    if FDS or errors:
        out["status"] = "FAIL"
out["seconds"] = time.monotonic() - START
encoded = (json.dumps(out, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False) + "\n").encode("ascii")
need(len(encoded) <= OUTPUT_CAP, "complete diagnostic frame below96KiB")
check()
sys.stdout.buffer.write(encoded)
sys.stdout.buffer.flush()
check()
signal.setitimer(signal.ITIMER_REAL, 0)
raise SystemExit(0 if out["status"] ==
                 "SELF_RUSAGE_AND_CURRENT_MM_STATUS_OBSERVED_NOT_ADMISSION" else 1)
