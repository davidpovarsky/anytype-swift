#!/usr/bin/python3
"""Current Heart17 metadata-only owner. No compiler, test or account request.

PACKET_PIN is intentionally unbound until the complete current W3 Oracle source
handoff is whole joined. A bound successor changes that one data literal; it
does not inherit an older Heart/SDK source root or dependency graph.
"""
import base64
import datetime
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import stat
import sys
import time

PREP = Path("/var/lib/pinkha-n-heart-storage17-20261129-metadata-preparation1")
ROOT = Path("/var/lib/pinkha-n-heart-storage17-20261129-metadata1")
SELF = PREP / "heart17_metadata.py"
PACKET_PATH = PREP / "source-packet.json"
PACKET_PIN = None
GO_ROOT = "/mnt/development/toolchains/go1.27.4/go"
GO = GO_ROOT + "/bin/go"
MODULE = "/root/go/pkg/mod"
HEART_VIEW = ROOT / "heart-source-view"
MODULE_VIEW = ROOT / "module-cache-view"
TARGET_REL = "space/spacecore/storage/anystorage"
TARGET = "github.com/anyproto/anytype-heart/" + TARGET_REL
PRODUCTION = TARGET_REL + "/storageservice.go"
TEST = TARGET_REL + "/storageservice_orphan_wal_failure_test.go"
OVERLAY_PINS = {
    PRODUCTION: {"bytes": 23115, "sha256": "17ca6d89ffa047cf20f8654cc80fcac9984e22c88c5385245c9b1956fcc4c637",
                 "gitBlob": "0423d4b45be09ef98bdee276da2c22312dba1b82"},
    TEST: {"bytes": 11627, "sha256": "e7a2cd9f2ee53e00751ed091a1592c61c12584ae06bb621f8583bfc9a79a43f6",
           "gitBlob": "66c28b7333eefe91575bbd1f35a7d3bda76922a2"},
}
GO_PIN = {"bytes": 15863091,
          "sha256": "59c65090beeda377c09007eb8fae1c6aadf0a7b551e65ee13d461092d29e8005"}
F9_PIN = {"bytes": 9527,
          "sha256": "f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56",
          "gitBlob": "e2155f395e5839ba0f8ed41e1057b9a228415f2c"}
ROOT_INITIAL, ROOT_LIVE = 1140850688, 1073741824
MEM_INITIAL, MEM_LIVE = 2147483648, 1073741824
NAMESPACE_CAP, PREP_CAP, FINAL_RESERVE = 67108864, 4194304, 524288
SOURCE_CAP, READ_CAP = 100663296, 268435456
LOG_CAP, MAP_CAP, FILE_CAP = 8388608, 4194304, 16777216
RSS_CAP = 536870912
MAIN_SECONDS, FINAL_SECONDS, ABSOLUTE_SECONDS = 90, 30, 150
QUERY_SECONDS = 45
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME
started = time.monotonic()
deadline = started + MAIN_SECONDS
phase = "unbound-input-admission"
sys.dont_write_bytecode = True
os.umask(0o077)
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
resource.setrlimit(resource.RLIMIT_FSIZE, (FILE_CAP, FILE_CAP))
resource.setrlimit(resource.RLIMIT_AS, (268435456, 4294967296))
resource.setrlimit(resource.RLIMIT_NOFILE, (32, 256))
root_owner = None
root_created = False
packet = None
source_files = []
source_directories = {}
external = []
controls = []
logs = {}
owner = {}
live_fds = set()
read_reserved = 0
parent_owners = {}
final_charged = 0
result = {
    "schema": "pinkha-heart17-current-overlay-metadata-observation-v1",
    "status": "PROVISIONAL_METADATA_ONLY_NO_ACCEPTANCE",
    "startedAtUTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "commands": [], "errors": [], "statistics": {},
    "currentSourceQualified": False, "overlayQualified": False,
    "viewsQualified": False, "descriptionsQualified": False,
    "finalInputLifetimeQualified": False, "finalNamespaceQualified": False,
    "compilationRequested": False, "testExecutionRequested": False,
    "testMethodsExecuted": 0, "retainedAccountAccess": False,
    "hermeticResolverIOClaim": False, "compilerToolClosureQualified": False,
    "externalDependencyBytesQualified": False, "unrelatedGatesUnchanged": True,
}


def need(value, message):
    if not value:
        raise RuntimeError(message)


def check_time():
    need(time.monotonic() < deadline, "bounded " + phase + " deadline")


def interrupted(number, _frame):
    raise RuntimeError("metadata owner interrupted by signal " + str(number))


for number in (signal.SIGTERM, signal.SIGINT, signal.SIGALRM):
    signal.signal(number, interrupted)
signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM, signal.SIGINT, signal.SIGALRM})
signal.setitimer(signal.ITIMER_REAL, ABSOLUTE_SECONDS)


def identity(st):
    return [str(value) for value in
            (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid, st.st_nlink,
             st.st_size, st.st_blocks, st.st_atime_ns, st.st_mtime_ns, st.st_ctime_ns)]


def owner5(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid]


def track(fd):
    live_fds.add(fd)
    need(len(live_fds) <= 24, "bounded explicitly owned descriptors")
    return fd


def close(fd):
    os.close(fd)
    live_fds.remove(fd)


def absolute(path):
    value = str(path)
    need(value.startswith("/") and value != "/" and
         all(part not in ("", ".", "..") for part in value[1:].split("/")) and
         len(value.encode("utf-8")) <= 4096 and
         all(ord(char) >= 32 and ord(char) != 127 for char in value),
         "canonical physical absolute path")
    return value


def relative(value):
    need(isinstance(value, str) and not value.startswith("/") and
         0 < len(value.encode("utf-8")) <= 4096 and
         len(value.split("/")) <= 32 and
         all(part not in ("", ".", "..") for part in value.split("/")) and
         all(ord(char) >= 32 and ord(char) != 127 for char in value),
         "bounded logical source path")
    return value


def directory(path):
    check_time()
    value = absolute(path)
    fd = track(os.open("/", DIR_FLAGS))
    current = ""
    try:
        for part in value[1:].split("/"):
            check_time()
            current += "/" + part
            before = os.stat(part, dir_fd=fd, follow_symlinks=False)
            need(stat.S_ISDIR(before.st_mode), "physical directory component")
            next_fd = track(os.open(part, DIR_FLAGS, dir_fd=fd))
            try:
                after = os.fstat(next_fd)
                need(identity(before) == identity(after) ==
                     identity(os.stat(part, dir_fd=fd, follow_symlinks=False)),
                     "stable physical directory binding")
                previous = parent_owners.setdefault(current, owner5(after))
                need(previous == owner5(after), "same observed ancestor owner")
            except BaseException:
                close(next_fd)
                raise
            close(fd)
            fd = next_fd
        return fd
    except BaseException:
        close(fd)
        raise


def stat_file(path):
    value = absolute(path)
    parent, name = value.rsplit("/", 1)
    fd = directory(parent)
    try:
        return os.stat(name, dir_fd=fd, follow_symlinks=False)
    finally:
        close(fd)


def read_file(path, pin, body=False, limit=FILE_CAP):
    global read_reserved
    check_time()
    value = absolute(path)
    need(isinstance(pin, dict) and type(pin.get("bytes")) is int and
         0 <= pin["bytes"] <= limit and
         isinstance(pin.get("sha256"), str) and len(pin["sha256"]) == 64 and
         all(char in "0123456789abcdef" for char in pin["sha256"]),
         "exact bounded input pin")
    read_reserved += pin["bytes"]
    need(read_reserved <= READ_CAP, "aggregate bounded whole-input reads")
    parent, name = value.rsplit("/", 1)
    parent_fd = directory(parent)
    fd = None
    try:
        named = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        need(stat.S_ISREG(named.st_mode) and named.st_nlink == 1 and
             named.st_size == pin["bytes"], "ordinary exact-size named input")
        fd = track(os.open(name, FILE_FLAGS, dir_fd=parent_fd))
        before = os.fstat(fd)
        need(identity(before) == identity(named), "full11 before/open equality")
        digest = hashlib.sha256()
        git = hashlib.sha1(("blob " + str(pin["bytes"]) + "\0").encode("ascii"))
        count, pieces = 0, []
        while count <= pin["bytes"]:
            check_time()
            data = os.read(fd, min(1048576, pin["bytes"] + 1 - count))
            if not data:
                break
            count += len(data)
            need(count <= pin["bytes"], "whole-read finite size")
            digest.update(data)
            git.update(data)
            if body:
                pieces.append(data)
        need(count == pin["bytes"] and digest.hexdigest() == pin["sha256"],
             "exact complete byte digest: " + value)
        if "gitBlob" in pin:
            need(git.hexdigest() == pin["gitBlob"], "exact original Git body")
        after = os.fstat(fd)
        final = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        need(identity(before) == identity(after) == identity(final),
             "full11 before/open/after/final equality")
        observation = {"path": value, "bytes": count, "sha256": digest.hexdigest(),
                       "gitBlob": git.hexdigest(), "identity11": identity(before)}
        return observation, b"".join(pieces) if body else None
    finally:
        if fd is not None:
            close(fd)
        close(parent_fd)


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        need(key not in value, "unique JSON object keys")
        value[key] = item
    return value


def reject_constant(value):
    raise RuntimeError("nonfinite JSON constant: " + value)


def parse_json(raw):
    return json.loads(raw, object_pairs_hook=unique_object, parse_constant=reject_constant)


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True) + "\n").encode("ascii")


def decoded_body(row, limit):
    need(isinstance(row, dict) and isinstance(row.get("base64"), str),
         "declared encoded control")
    raw = base64.b64decode(row["base64"], validate=True)
    need(base64.b64encode(raw).decode("ascii") == row["base64"] and
         len(raw) == row["bytes"] <= limit and
         hashlib.sha256(raw).hexdigest() == row["sha256"] and
         hashlib.sha1(("blob " + str(len(raw)) + "\0").encode("ascii") + raw).hexdigest()
         == row["gitBlob"], "whole canonical-base64 control pin")
    return raw


def sync_directory(path):
    fd = directory(path)
    try:
        check_time()
        os.fsync(fd)
    finally:
        close(fd)


def private_directory(path, root=False):
    global root_created, root_owner
    check_time()
    path = Path(absolute(path))
    need(path == ROOT or path.is_relative_to(ROOT), "fixed owned directory scope")
    parent_fd = directory(path.parent)
    fd = None
    masked = {signal.SIGTERM, signal.SIGINT, signal.SIGALRM}
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, masked)
    try:
        need(not os.path.lexists(path), "fresh directory absent")
        os.mkdir(path.name, 0o700, dir_fd=parent_fd)
        if root:
            root_created = True
        fd = track(os.open(path.name, DIR_FLAGS, dir_fd=parent_fd))
        before = os.fstat(fd)
        need(stat.S_ISDIR(before.st_mode) and before.st_uid == os.geteuid() and
             identity(before) == identity(os.stat(path.name, dir_fd=parent_fd,
                                                  follow_symlinks=False)),
             "exclusive new directory descriptor/name")
        os.fchown(fd, 0, 0)
        os.fchmod(fd, 0o700)
        after = os.fstat(fd)
        need(before.st_dev == after.st_dev and before.st_ino == after.st_ino and
             after.st_uid == 0 and after.st_gid == 0 and
             stat.S_IMODE(after.st_mode) == 0o700 and
             identity(after) == identity(os.stat(path.name, dir_fd=parent_fd,
                                                 follow_symlinks=False)),
             "same new inode normalized to private root ownership")
        parent_owners[str(path)] = owner5(after)
        if root:
            root_owner = owner5(after)
        os.fsync(fd)
        os.fsync(parent_fd)
    finally:
        if fd is not None:
            close(fd)
        close(parent_fd)
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    check_time()


def write_new(path, raw):
    check_time()
    path = Path(absolute(path))
    need(root_owner is not None and path.is_relative_to(ROOT) and
         isinstance(raw, bytes) and len(raw) <= FILE_CAP,
         "bounded exclusive owned output")
    root_fd = directory(ROOT)
    try:
        need(owner5(os.fstat(root_fd)) == root_owner, "same owned root")
    finally:
        close(root_fd)
    parent_fd = directory(path.parent)
    fd = None
    try:
        fd = track(os.open(path.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                           os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=parent_fd))
        before = os.fstat(fd)
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and
             before.st_uid == 0 and before.st_gid == 0 and
             stat.S_IMODE(before.st_mode) == 0o600, "new private regular output")
        view = memoryview(raw)
        while view:
            check_time()
            wrote = os.write(fd, view)
            need(wrote > 0, "output progress")
            view = view[wrote:]
        os.fsync(fd)
        after = os.fstat(fd)
        need(owner5(after) == owner5(before) and after.st_nlink == 1 and
             after.st_size == len(raw) and
             identity(after) == identity(os.stat(path.name, dir_fd=parent_fd,
                                                 follow_symlinks=False)),
             "complete same owned output")
        os.fsync(parent_fd)
    finally:
        if fd is not None:
            close(fd)
        close(parent_fd)


def save(path, value):
    raw = canonical(value)
    write_new(path, raw)
    return {"path": str(path), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(("blob " + str(len(raw)) + "\0").encode("ascii") + raw).hexdigest()}


def save_final(path, value):
    global final_charged
    path = Path(path)
    caps = {"result.json": 393216, "terminal-candidate.json": 32768,
            "terminal-failure.json": 32768}
    need(path.parent == ROOT and path.name in caps, "one of fixed final outputs")
    raw = canonical(value)
    need(len(raw) <= caps[path.name], "bounded final encoding")
    fs = os.statvfs(ROOT)
    block = max(fs.f_bsize, fs.f_frsize, 4096)
    need(block <= 65536, "bounded receipt block size")
    rounded = lambda size: ((size + block - 1) // block) * block
    pending = (["terminal-candidate.json", "terminal-failure.json"]
               if path.name == "result.json" else
               ["terminal-failure.json"] if path.name == "terminal-candidate.json" else [])
    charge = rounded(len(raw))
    need(final_charged + charge + sum(rounded(caps[name]) for name in pending)
         <= FINAL_RESERVE - 65536, "reserved final receipts plus directory margin")
    final_charged += charge
    write_new(path, raw)
    return {"path": str(path), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "gitBlob": hashlib.sha1(("blob " + str(len(raw)) + "\0").encode("ascii") + raw).hexdigest(),
            "allocationChargedBytes": charge}


def resources():
    check_time()
    fd = track(os.open("/proc/meminfo", os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC))
    try:
        raw = os.read(fd, 65537)
        need(len(raw) <= 65536, "bounded memory metadata")
    finally:
        close(fd)
    rows = [line.split() for line in raw.splitlines() if line.startswith(b"MemAvailable:")]
    need(len(rows) == 1 and len(rows[0]) == 3 and rows[0][2] == b"kB",
         "exact MemAvailable record")
    free = lambda path: (lambda fs: fs.f_bavail * fs.f_frsize)(os.statvfs(path))
    return {"rootFreeBytes": free("/"), "developmentFreeBytes": free("/mnt/development"),
            "MemAvailableBytes": int(rows[0][1]) * 1024}


def floors(observed, initial=False):
    need(observed["rootFreeBytes"] >= (ROOT_INITIAL if initial else ROOT_LIVE),
         "unchanged ROOT metadata/live reserve")
    need(observed["MemAvailableBytes"] >= (MEM_INITIAL if initial else MEM_LIVE),
         "unchanged metadata memory reserve")


def allocated_tree(path, expected_owner, cap, depth_cap=20):
    check_time()
    start = time.monotonic()
    count, allocated = 0, 0
    stack = [(Path(path), 0)]
    while stack:
        check_time()
        need(time.monotonic() - start < 3, "bounded owned allocation census")
        current, depth = stack.pop()
        need(depth <= depth_cap, "owned output depth bound")
        fd = directory(current)
        try:
            before = os.fstat(fd)
            need(before.st_dev == expected_owner[0] and stat.S_ISDIR(before.st_mode),
                 "owned output filesystem")
            if current == Path(path):
                need(owner5(before) == expected_owner, "owned root binding")
            allocated += before.st_blocks * 512
            count += 1
            with os.scandir(fd) as entries:
                for entry in entries:
                    check_time()
                    need(time.monotonic() - start < 3 and count <= 20000,
                         "bounded incremental allocation names")
                    try:
                        st = entry.stat(follow_symlinks=False)
                    except FileNotFoundError:
                        continue
                    need(st.st_dev == expected_owner[0], "no crossed output device")
                    if stat.S_ISDIR(st.st_mode):
                        stack.append((current / entry.name, depth + 1))
                    else:
                        count += 1
                        need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1,
                             "only ordinary unlinked-alias-free output files")
                        allocated += st.st_blocks * 512
                        if entry.name == "original.log":
                            need(st.st_size <= LOG_CAP, "bounded original metadata log")
                    need(allocated <= cap and count <= 20000, "owned output allocation/entries")
            need(allocated <= cap and count <= 20000, "owned output allocation")
        finally:
            close(fd)
    return {"allocatedBytes": allocated, "entries": count}


def census(final=False):
    prep = allocated_tree(PREP, packet["preparationOwner"], PREP_CAP, 4)
    out = {"allocatedBytes": 0, "entries": 0}
    if root_owner is not None:
        out = allocated_tree(ROOT, root_owner, NAMESPACE_CAP)
    total = prep["allocatedBytes"] + out["allocatedBytes"]
    need(total <= NAMESPACE_CAP - (0 if final else FINAL_RESERVE),
         "aggregate preparation/output allocation plus receipt reserve")
    result["statistics"]["maximumAllocatedBytes"] = max(
        result["statistics"].get("maximumAllocatedBytes", 0), total)
    return {"preparation": prep, "output": out, "aggregateAllocatedBytes": total,
            "includesFinalReceipts": final}


def group_rss():
    check_time()
    if not result["commands"]:
        return 0
    row = result["commands"][-1]
    pid = row.get("pid")
    if pid is None or row.get("processGroupAbsent"):
        return 0
    os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    need(os.getpgid(pid) == pid and os.getsid(pid) == pid, "owned live leader identity")
    total = 0
    for member in [pid] + owner["other_group_members"](pid):
        check_time()
        try:
            fd = track(os.open("/proc/%d/stat" % member,
                               os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC))
            try:
                raw = os.read(fd, 8193)
            finally:
                close(fd)
            need(len(raw) <= 8192, "bounded owned process identity")
            fields = raw[raw.rfind(b") ") + 2:].split()
            need(len(fields) >= 22 and int(fields[2]) == pid and int(fields[3]) == pid,
                 "owned member group/session")
            total += int(fields[21]) * os.sysconf("SC_PAGE_SIZE")
        except (FileNotFoundError, ProcessLookupError):
            continue
    result["statistics"]["maximumSampledGroupRSSBytes"] = max(
        result["statistics"].get("maximumSampledGroupRSSBytes", 0), total)
    return total


def observe():
    try:
        check_time()
        floors(resources())
        census()
        need(group_rss() <= RSS_CAP, "owned metadata group RSS cap")
        return None
    except BaseException as error:
        return type(error).__name__ + ": " + str(error)


def digest(path):
    st = stat_file(path)
    need(stat.S_ISREG(st.st_mode) and st.st_size <= LOG_CAP, "bounded ordinary Go log")
    # f9 owns the closed original log. Its first whole read defines its raw pin.
    value = absolute(path)
    parent, name = value.rsplit("/", 1)
    directory_fd = directory(parent)
    fd = None
    try:
        fd = track(os.open(name, FILE_FLAGS, dir_fd=directory_fd))
        before = os.fstat(fd)
        need(identity(before) == identity(st), "same closed log")
        h, count = hashlib.sha256(), 0
        while count <= st.st_size:
            check_time()
            data = os.read(fd, min(1048576, st.st_size + 1 - count))
            if not data:
                break
            count += len(data)
            need(count <= st.st_size, "log read bound")
            h.update(data)
        need(count == st.st_size and identity(before) == identity(os.fstat(fd)) ==
             identity(os.stat(name, dir_fd=directory_fd, follow_symlinks=False)),
             "stable complete closed log")
        observation = {"path": value, "bytes": count, "sha256": h.hexdigest(),
                       "identity11": identity(before)}
        logs[value] = observation
        return h.hexdigest()
    finally:
        if fd is not None:
            close(fd)
        close(directory_fd)


def mount_namespace():
    fd = track(os.open("/proc/self/ns/mnt", os.O_RDONLY | os.O_CLOEXEC))
    try:
        st = os.fstat(fd)
        return {"device": st.st_dev, "inode": st.st_ino}
    finally:
        close(fd)


def closed_success(row):
    return (row.get("exitCode") == 0 and row.get("processGroupAbsent") is True and
            row.get("forcedCleanup") is False and not row.get("signals") and
            not row.get("cleanupErrors") and not row.get("stopReason") and
            not row.get("originalError") and not row.get("retentionError"))


def remember(label, error):
    result["errors"].append({"phase": label, "type": type(error).__name__,
                             "message": str(error)[:4096]})


def same_input(before, after, atime=False):
    a, b = list(before["identity11"]), list(after["identity11"])
    if atime:
        a[8] = b[8]
    return (a == b and before["path"] == after["path"] and
            before["bytes"] == after["bytes"] and before["sha256"] == after["sha256"] and
            before.get("gitBlob") == after.get("gitBlob"))

