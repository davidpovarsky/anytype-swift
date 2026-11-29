#!/usr/bin/python3
"""Current Heart17 metadata-only owner. No compiler, test or account request.

PACKET_PIN is intentionally unbound until the complete current W3 Oracle source
handoff is whole joined. A bound successor changes that one data literal; it
does not inherit an older Heart/SDK source root or dependency graph.
"""
import base64
import contextlib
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
PACKET_PIN = {"bytes":272422,"sha256":"41f21e0403e40f31dab9b4388e01bcdcdd1d4513e20b1d1f409477a0f066e59d","gitBlob":"b6422f1410b6519eb69bc5736039075bb3717aa7"}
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
live_fds = {}
live_scanners = {}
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


OWNERSHIP_SIGNALS = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
OWNED_HANDLE_LIMIT = 24


def fd_token(fd):
    observed = os.fstat(fd)
    return (observed.st_dev, observed.st_ino, stat.S_IFMT(observed.st_mode))


def open_owned(path, flags, mode=0o777, *, dir_fd=None):
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNERSHIP_SIGNALS)
    fd = None
    try:
        need(len(live_fds) + len(live_scanners) < OWNED_HANDLE_LIMIT,
             "prospective owned descriptor/iterator bound")
        fd = os.open(path, flags, mode, dir_fd=dir_fd)
        try:
            live_fds[fd] = {"identity": None, "uncertainClose": False}
        except BaseException:
            # Registration itself must not strand a successful acquisition.
            os.close(fd)
            raise
        try:
            live_fds[fd]["identity"] = fd_token(fd)
        except BaseException:
            try:
                os.close(fd)
            except BaseException:
                live_fds[fd]["uncertainClose"] = True
            else:
                del live_fds[fd]
            raise
        return fd
    finally:
        # A pending handler can raise here, before the caller assigns its local
        # variable. The global registry already owns the acquired descriptor.
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


def close_owned(fd):
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNERSHIP_SIGNALS)
    try:
        need(fd in live_fds, "only a registered owned descriptor may be closed")
        entry = live_fds[fd]
        need(not entry["uncertainClose"] and entry["identity"] is not None,
             "never repeat an uncertain descriptor close")
        try:
            need(fd_token(fd) == entry["identity"], "same owned descriptor inode/type")
        except BaseException:
            entry["uncertainClose"] = True
            raise
        try:
            os.close(fd)
        except BaseException:
            entry["uncertainClose"] = True
            raise
        del live_fds[fd]
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


def close_scanner(key):
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNERSHIP_SIGNALS)
    try:
        need(key in live_scanners, "registered directory iterator")
        entry = live_scanners[key]
        need(not entry["uncertainClose"], "never repeat an uncertain iterator close")
        try:
            entry["iterator"].close()
        except BaseException:
            entry["uncertainClose"] = True
            raise
        del live_scanners[key]
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


@contextlib.contextmanager
def owned_entries(fd):
    scanner = None
    key = None
    try:
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNERSHIP_SIGNALS)
        try:
            need(len(live_fds) + len(live_scanners) < OWNED_HANDLE_LIMIT,
                 "prospective directory iterator bound")
            scanner = os.scandir(fd)
            key = id(scanner)
            live_scanners[key] = {"iterator": scanner, "uncertainClose": False}
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        yield scanner
    finally:
        if key is not None and key in live_scanners:
            close_scanner(key)


def close_all_owned(keep=None):
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNERSHIP_SIGNALS)
    errors = []
    try:
        for key in list(live_scanners):
            try:
                close_scanner(key)
            except BaseException as error:
                errors.append(type(error).__name__ + ": " + str(error))
        for fd in reversed(list(live_fds)):
            if fd == keep:
                continue
            try:
                close_owned(fd)
            except BaseException as error:
                errors.append(type(error).__name__ + ": " + str(error))
        return errors
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


close = close_owned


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
    fd = open_owned("/", DIR_FLAGS)
    current = ""
    try:
        for part in value[1:].split("/"):
            check_time()
            current += "/" + part
            before = os.stat(part, dir_fd=fd, follow_symlinks=False)
            need(stat.S_ISDIR(before.st_mode), "physical directory component")
            next_fd = open_owned(part, DIR_FLAGS, dir_fd=fd)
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
        fd = open_owned(name, FILE_FLAGS, dir_fd=parent_fd)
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
        fd = open_owned(path.name, DIR_FLAGS, dir_fd=parent_fd)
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
        fd = open_owned(path.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                           os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=parent_fd)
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
    fd = open_owned("/proc/meminfo", os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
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
    count, allocated, discovered = 0, 0, 1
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
            with owned_entries(fd) as entries:
                for entry in entries:
                    check_time()
                    need(time.monotonic() - start < 3 and count <= 20000,
                         "bounded incremental allocation names")
                    discovered += 1
                    need(discovered <= 20000, "bounded incremental owned namespace entries")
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
    need(prep_owner is not None, "actual admitted preparation owner")
    prep = allocated_tree(PREP, prep_owner, PREP_CAP, 4)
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
            fd = open_owned("/proc/%d/stat" % member,
                               os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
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
    global read_reserved
    st = stat_file(path)
    read_reserved += st.st_size
    need(read_reserved <= READ_CAP, "aggregate bounded closed-output reads")
    need(stat.S_ISREG(st.st_mode) and st.st_size <= LOG_CAP, "bounded ordinary Go log")
    # f9 owns the closed original log. Its first whole read defines its raw pin.
    value = absolute(path)
    parent, name = value.rsplit("/", 1)
    directory_fd = directory(parent)
    fd = None
    try:
        fd = open_owned(name, FILE_FLAGS, dir_fd=directory_fd)
        before = os.fstat(fd)
        need(identity(before) == identity(st), "same closed log")
        h, count = hashlib.sha256(), 0
        git = hashlib.sha1(("blob " + str(st.st_size) + "\0").encode("ascii"))
        while count <= st.st_size:
            check_time()
            data = os.read(fd, min(1048576, st.st_size + 1 - count))
            if not data:
                break
            count += len(data)
            need(count <= st.st_size, "log read bound")
            h.update(data)
            git.update(data)
        need(count == st.st_size and identity(before) == identity(os.fstat(fd)) ==
             identity(os.stat(name, dir_fd=directory_fd, follow_symlinks=False)),
             "stable complete closed log")
        observation = {"path": value, "bytes": count, "sha256": h.hexdigest(),
                       "gitBlob": git.hexdigest(), "identity11": identity(before)}
        logs[value] = observation
        return h.hexdigest()
    finally:
        if fd is not None:
            close(fd)
        close(directory_fd)


def mount_namespace():
    fd = open_owned("/proc/self/ns/mnt", os.O_RDONLY | os.O_CLOEXEC)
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


def git_tree(files):
    nodes = {"": {}}
    for path, row in files.items():
        relative(path)
        parts = path.split("/")
        parent = ""
        for part in parts[:-1]:
            child = part if not parent else parent + "/" + part
            nodes.setdefault(child, {})
            previous = nodes[parent].setdefault(part, ("tree", child))
            need(previous == ("tree", child), "tree/file path conflict")
            parent = child
        need(parts[-1] not in nodes[parent], "unique source tree path")
        need(row["mode"] in (0o644, 0o755) and
             isinstance(row["gitBlob"], str) and len(row["gitBlob"]) == 40,
             "ordinary logical Git source mode and body")
        nodes[parent][parts[-1]] = ("file", row)
    hashes = {}
    for parent in sorted(nodes, key=lambda value: (-value.count("/"), -len(value))):
        payload = []
        entries = sorted(nodes[parent].items(),
                         key=lambda item: (item[0] + ("/" if item[1][0] == "tree" else "")).encode("utf-8"))
        for name, item in entries:
            if item[0] == "tree":
                mode, sha = b"40000", hashes[item[1]]
            else:
                mode = b"100644" if item[1]["mode"] == 0o644 else b"100755"
                sha = item[1]["gitBlob"]
            payload.append(mode + b" " + name.encode("utf-8") + b"\0" + bytes.fromhex(sha))
        raw = b"".join(payload)
        hashes[parent] = hashlib.sha1(("tree " + str(len(raw)) + "\0").encode("ascii") + raw).hexdigest()
    return hashes[""]


def source_map_admission(raw, declaration):
    value = parse_json(raw)
    need(isinstance(value, dict) and value.get("schema") == declaration["mapSchema"],
         "exact delivered map schema")
    field = declaration["mapTreeField"]
    need(isinstance(field, list) and 0 < len(field) <= 4 and
         all(isinstance(key, str) and key for key in field), "fixed map tree field path")
    tree = value
    for key in field:
        need(isinstance(tree, dict) and key in tree, "declared map tree field exists")
        tree = tree[key]
    need(tree == declaration["tree"], "actual delivered logical tree")
    rows = value.get("files")
    need(isinstance(rows, list) and len(rows) == declaration["fileCount"] <= 4096,
         "complete exact current source-map count")
    files = {}
    total = 0
    for row in rows:
        check_time()
        need(isinstance(row, dict) and
             all(key in row for key in ("path", "bytes", "sha256", "gitBlob", "mode")),
             "complete mapped source row")
        path = relative(row["path"])
        need(path not in files and type(row["bytes"]) is int and
             0 <= row["bytes"] <= FILE_CAP and row["mode"] in (0o644, 0o755),
             "unique bounded current source")
        for key, length in (("sha256", 64), ("gitBlob", 40)):
            need(isinstance(row[key], str) and len(row[key]) == length and
                 all(char in "0123456789abcdef" for char in row[key]),
                 "exact mapped digest")
        files[path] = {key: row[key] for key in ("bytes", "sha256", "gitBlob", "mode")}
        total += row["bytes"]
        need(total <= SOURCE_CAP, "bounded complete current source payload")
    need(total == declaration["logicalBytes"] and git_tree(files) == declaration["tree"],
         "complete current logical bytes/tree")
    mode_authority = declaration["physicalModes"]
    need(isinstance(mode_authority, dict) and
         set(mode_authority) == {"kind", "value", "rows", "authority"} and
         isinstance(mode_authority["authority"], dict),
         "explicit physical mode authority distinct from logical Git modes")
    if mode_authority["kind"] == "uniform":
        need(mode_authority["value"] in (0o600, 0o644, 0o755) and
             mode_authority["rows"] == {}, "exact delivered uniform physical mode")
        modes = {path: mode_authority["value"] for path in files}
    else:
        need(mode_authority["kind"] == "per-file" and mode_authority["value"] is None and
             isinstance(mode_authority["rows"], dict) and
             set(mode_authority["rows"]) == set(files) and
             all(type(mode) is int and mode in (0o600, 0o644, 0o755)
                 for mode in mode_authority["rows"].values()), "complete physical mode rows")
        modes = dict(mode_authority["rows"])
    expected = declaration["overlayBeforeImages"]
    need(isinstance(expected, dict) and set(expected) == {PRODUCTION, TEST},
         "explicit two actual overlay beforeimages")
    for path in (PRODUCTION, TEST):
        actual = files.get(path)
        actual = None if actual is None else {key: actual[key]
                                             for key in ("bytes", "sha256", "gitBlob", "mode")}
        need(actual == expected[path], "delivered map equals declared overlay beforeimage")
    prod = expected[PRODUCTION]
    need(prod is not None and
         ((prod["gitBlob"] == "e68121d8a277364314d882fe87c901c9fece473c" and
           prod["bytes"] == 22288 and
           prod["sha256"] == "238a8625b4627c95036db5fc851591451b1c2259c31198313ff4ae3d4dc47a12")
          or all(prod[key] == OVERLAY_PINS[PRODUCTION][key]
                 for key in ("bytes", "sha256", "gitBlob"))),
         "storage production beforeimage is reviewed original or exact current fix")
    need(expected[TEST] is None or
         all(expected[TEST][key] == OVERLAY_PINS[TEST][key]
             for key in ("bytes", "sha256", "gitBlob")),
         "new test absent or exact already-composed current fixture")
    inherited = {
        "clientstorage.go": "06328b6d026b16dc8a6c57668b3da1078e7f506a",
        "owned_snapshot.go": "8f3cc33f509d8e0080b1b98a2458c45a1249d9fd",
        "snapshot_owner.go": "afb19a04191802aa8bae7172a11d7f10fbf92899",
        "storageservice_lock_test.go": "c2c4bd1f0d6adbc0be9f49c0d4f5a0cf2daddeaa",
        "storageservice_race_test.go": "10bb74203a90a80ee4ae342039526cdee5e2eb9a",
        "storageservice_test.go": "88fbc886b37d0e579d80aadbc19f777f1943e94a",
    }
    actual_go = {path for path in files if str(Path(path).parent) == TARGET_REL and path.endswith(".go")}
    expected_go = {TARGET_REL + "/" + name for name in inherited} | {PRODUCTION}
    if TEST in files:
        expected_go.add(TEST)
    need(actual_go == expected_go, "complete reviewed local package source membership")
    for name, sha in inherited.items():
        need(files[TARGET_REL + "/" + name]["gitBlob"] == sha,
             "whole unchanged package fixture/helper beforeimage")
    overlay_files = dict(files)
    for path, pin in OVERLAY_PINS.items():
        overlay_files[path] = {**pin, "mode": 0o644}
    return files, modes, git_tree(overlay_files)


def closed_source_names(source, files, first):
    expected = {"": {}}
    for path in files:
        parts, parent = path.split("/"), ""
        for part in parts[:-1]:
            child = part if not parent else parent + "/" + part
            previous = expected[parent].setdefault(part, "directory")
            need(previous == "directory", "closed directory/file map")
            expected.setdefault(child, {})
            parent = child
        need(parts[-1] not in expected[parent], "closed file name unique")
        expected[parent][parts[-1]] = "file"
    need(len(expected) <= 4096, "bounded complete source directories")
    current = {}
    for rel in sorted(expected, key=lambda item: (item.count("/"), item)):
        check_time()
        path = Path(source) if not rel else Path(source) / rel
        fd = directory(path)
        try:
            before = os.fstat(fd)
            need(before.st_dev == packet["currentSource"]["owner"][0],
                 "single source filesystem")
            names = {}
            with owned_entries(fd) as entries:
                for entry in entries:
                    check_time()
                    need(len(names) < len(expected[rel]) and entry.name not in names,
                         "no source namespace expansion")
                    st = entry.stat(follow_symlinks=False)
                    kind = ("directory" if stat.S_ISDIR(st.st_mode)
                            else "file" if stat.S_ISREG(st.st_mode) and st.st_nlink == 1 else None)
                    need(kind is not None and st.st_dev == before.st_dev,
                         "ordinary no-symlink source entry")
                    names[entry.name] = kind
            need(names == expected[rel] and identity(before) == identity(os.fstat(fd)),
                 "complete stable source immediate entries")
            current[rel] = {"path": str(path), "identity11": identity(before)}
        finally:
            close(fd)
    if first:
        source_directories.update(current)
    else:
        need(current == source_directories, "complete source-directory full11 lifetime")
    return {"directories": len(current), "files": len(files),
            "directoryMetadataSHA256": hashlib.sha256(canonical(current)).hexdigest()}


def audit_source(files, modes, first):
    source = packet["currentSource"]["root"]
    fd = directory(source)
    try:
        need(owner5(os.fstat(fd)) == packet["currentSource"]["owner"],
             "actual current source root owner")
    finally:
        close(fd)
    names = closed_source_names(source, files, first)
    observations = []
    previous = {row["relativePath"]: row for row in source_files}
    for index, path in enumerate(sorted(files)):
        check_time()
        if index % 32 == 0:
            floors(resources())
        observation, _ = read_file(Path(source) / path, files[path])
        need(stat.S_IMODE(int(observation["identity11"][2])) == modes[path],
             "actual declared source physical mode")
        row = {**observation, "relativePath": path, "logicalMode": files[path]["mode"],
               "physicalMode": modes[path]}
        if first:
            source_files.append(row)
        else:
            need(row == previous[path], "source whole bytes and full11 lifetime: " + path)
        observations.append(row)
    need(len(observations) == len(files), "all mapped source bodies audited")
    final_names = closed_source_names(source, files, False)
    need(final_names == names, "same closed source census across whole body reads")
    return {"sourceRoot": source, "sourceOwner": packet["currentSource"]["owner"],
            "map": packet["currentSource"]["map"], "tree": packet["currentSource"]["tree"],
            "files": observations, "directories": source_directories,
            "full11Stable": True, "atimeException": False,
            "wholeBytes": sum(row["bytes"] for row in observations)}


def metadata_names(row, key):
    value = row.get(key, [])
    need(isinstance(value, list) and len(value) <= 4096 and
         all(isinstance(item, str) and 0 < len(item.encode("utf-8")) <= 4096 and
             "\0" not in item for item in value), "bounded Go metadata string list " + key)
    return value


def parse_metadata(raw):
    need(isinstance(raw, bytes) and 0 < len(raw) <= LOG_CAP, "bounded whole metadata log")
    decoder = json.JSONDecoder(object_pairs_hook=unique_object, parse_constant=reject_constant)
    text = raw.decode("utf-8", "strict")
    cursor, rows = 0, []
    while cursor < len(text):
        check_time()
        while cursor < len(text) and text[cursor].isspace():
            cursor += 1
        if cursor == len(text):
            break
        row, cursor = decoder.raw_decode(text, cursor)
        need(isinstance(row, dict) and len(rows) < 4096 and
             not row.get("Error") and not row.get("DepsErrors") and not row.get("Incomplete"),
             "complete bounded error-free metadata object")
        rows.append(row)
    need(rows, "actual metadata is nonempty")
    return rows


def qualify_descriptions(rows, files, overlay_tree):
    by_name = {}
    modules = {}
    cgo = []
    for row in rows:
        check_time()
        name = row.get("ImportPath")
        need(isinstance(name, str) and 0 < len(name) <= 4096 and name not in by_name,
             "unique complete exact package variant")
        by_name[name] = row
        folder = row.get("Dir")
        need(isinstance(folder, str) and
             (folder == str(HEART_VIEW) or folder.startswith(str(HEART_VIEW) + "/") or
              folder.startswith(str(MODULE_VIEW) + "/") or
              folder == GO_ROOT + "/src" or folder.startswith(GO_ROOT + "/src/") or
              (name == TARGET + ".test" and
               (folder.startswith(str(ROOT / "cache") + "/") or
                folder.startswith(str(ROOT / "work") + "/")))),
             "metadata package source resolves only through admitted roots")
        module = row.get("Module")
        if module:
            need(isinstance(module, dict) and isinstance(module.get("Path"), str),
                 "actual module record")
            key = (module["Path"], module.get("Version", ""))
            if key in modules:
                need(modules[key] == module, "same module record across package variants")
            else:
                modules[key] = module
        if metadata_names(row, "CgoFiles"):
            cgo.append(name)
        for key in ("GoFiles", "CgoFiles", "CFiles", "CXXFiles", "MFiles", "HFiles",
                    "FFiles", "SFiles", "SwigFiles", "SwigCXXFiles", "SysoFiles",
                    "EmbedFiles", "TestGoFiles", "XTestGoFiles", "TestEmbedFiles",
                    "XTestEmbedFiles", "IgnoredGoFiles", "IgnoredOtherFiles",
                    "Imports", "Deps"):
            metadata_names(row, key)
        need(not row.get("InvalidGoFiles"), "no invalid current Go sources")
    need(TARGET in by_name and TARGET + ".test" in by_name,
         "ordinary target and genuine synthetic testmain descriptions")
    variants = [row for row in rows
                if row.get("ImportPath") == TARGET + " [" + TARGET + ".test]"]
    need(len(variants) == 1 and variants[0].get("ForTest") == TARGET,
         "one exact actual target internal-test variant")
    ordinary = by_name[TARGET]
    need(ordinary.get("Dir") == str(HEART_VIEW / TARGET_REL) and
         ordinary.get("Module", {}).get("Path") == "github.com/anyproto/anytype-heart" and
         ordinary.get("Module", {}).get("Main") is True and
         ordinary.get("Module", {}).get("Dir") == str(HEART_VIEW) and
         ordinary.get("Module", {}).get("GoMod") == str(HEART_VIEW / "go.mod"),
         "genuine current Heart main-module target")
    categories = {key: metadata_names(ordinary, key)
                  for key in ("GoFiles", "CgoFiles", "TestGoFiles", "XTestGoFiles", "IgnoredGoFiles")}
    values = [item for items in categories.values() for item in items]
    actual_go = {Path(path).name for path in files
                 if str(Path(path).parent) == TARGET_REL and path.endswith(".go")}
    actual_go.add(Path(TEST).name)
    need(all(Path(item).name == item for item in values) and
         len(values) == len(set(values)) and set(values) == actual_go,
         "complete current target Go/test/ignored membership")
    need(Path(PRODUCTION).name in categories["GoFiles"] and
         Path(TEST).name in categories["TestGoFiles"] and
         "storageservice_race_test.go" in categories["TestGoFiles"] and
         "snapshot_owner.go" in categories["IgnoredGoFiles"] and
         not categories["XTestGoFiles"] and not categories["CgoFiles"],
         "real default-build target and exact added/inherited test discovery")
    need(set(metadata_names(variants[0], "GoFiles")) ==
         set(categories["GoFiles"] + categories["TestGoFiles"]),
         "ForTest actually includes all real test bodies")
    edges = 0
    for name, row in by_name.items():
        imports = row.get("ImportMap", {})
        need(isinstance(imports, dict) and len(imports) <= 4096 and
             all(isinstance(k, str) and isinstance(v, str) for k, v in imports.items()),
             "bounded exact variant ImportMap")
        for field in ("Imports", "Deps"):
            for item in metadata_names(row, field):
                if item == "C":
                    need(field == "Imports" and metadata_names(row, "CgoFiles"),
                         "only explicit Cgo pseudopackage edge")
                    continue
                actual = imports.get(item, item)
                need(actual in by_name, "all actual dependency identities resolve: " + actual)
                edges += 1
    module_rows = [{"path": key[0], "version": key[1], "description": modules[key]}
                   for key in sorted(modules)]
    package_rows = [{"importPath": name, "metadataBytes": len(canonical(by_name[name])),
                     "metadataSHA256": hashlib.sha256(canonical(by_name[name])).hexdigest(),
                     "dir": by_name[name]["Dir"], "forTest": by_name[name].get("ForTest"),
                     "standard": by_name[name].get("Standard", False)}
                    for name in sorted(by_name)]
    return {
        "schema": "pinkha-heart17-current-metadata-description-summary-v1",
        "packageCount": len(rows), "moduleCount": len(module_rows),
        "allRecordsFreshFromOneCurrentQuery": True, "reusedPackageDescriptions": 0,
        "packages": package_rows, "modules": module_rows, "packagesWithCgo": sorted(cgo),
        "resolvedImportAndDepsEdges": edges, "target": TARGET,
        "targetCategories": categories, "forTestVariant": variants[0]["ImportPath"],
        "allForTestVariants": sorted(name for name, row in by_name.items()
                                     if row.get("ForTest") == TARGET),
        "sourceTreeBeforeOverlay": packet["currentSource"]["tree"],
        "logicalSourceTreeAfterOverlay": overlay_tree,
        "selectedParentCountForLaterOnly": 5, "selectedChildCountForLaterOnly": 12,
        "futureSelectedEvents": 17, "testMethodsExecuted": 0,
        "externalSourceBytesQualified": False, "compilerToolClosureQualified": False,
        "defaultVetForLaterTestsUnchanged": True, "CGO_ENABLED": "1",
        "sourceTranslation": {
            str(HEART_VIEW): packet["currentSource"]["root"],
            str(MODULE_VIEW): MODULE, GO_ROOT: GO_ROOT,
            str(HEART_VIEW / PRODUCTION): str(ROOT / "overlay-sources" / Path(PRODUCTION).name),
            str(HEART_VIEW / TEST): str(ROOT / "overlay-sources" / Path(TEST).name),
        },
    }


def qualify_views(request, wrapper_pin):
    st = stat_file(ROOT / "readonly-view-receipt.json")
    need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == 0 and
         st.st_gid == 0 and stat.S_IMODE(st.st_mode) == 0o600 and st.st_size <= 16384,
         "bounded private wrapper receipt")
    digest(ROOT / "readonly-view-receipt.json")
    pin = logs[str(ROOT / "readonly-view-receipt.json")]
    observed, raw = read_file(pin["path"], pin, True, 16384)
    value = parse_json(raw)
    need(value.get("schema") == "pinkha-heart17-metadata-readonly-views-v1" and
         value.get("status") == "READY_READONLY_HEART_MODULE_VIEWS_NOT_GO_EXECUTION" and
         value.get("stage") == "verified-preexec" and value.get("root") == str(ROOT) and
         value.get("cwd") == str(HEART_VIEW) and value.get("argv") == request["argv"],
         "exact metadata-only pre-exec boundary")
    need(value.get("originalNamespace") == request["parentNamespace"] and
         value.get("isolatedNamespace") != request["parentNamespace"],
         "new isolated child mount namespace")
    need(value.get("wrapperSource", {}).get("path") == str(ROOT / "heart_metadata_view.py") and
         value["wrapperSource"].get("bytes") == wrapper_pin["bytes"] and
         value["wrapperSource"].get("sha256") == wrapper_pin["sha256"],
         "exact wrapper source receipt")
    need(value.get("request", {}).get("sha256") == result["request"]["sha256"] and
         value["request"].get("bytes") == result["request"]["bytes"],
         "exact immutable parent request")
    details = lambda st: [st.get(key) for key in ("device", "inode", "mode", "uid", "gid")]
    need(details(value.get("rootBefore", {})) == root_owner and
         details(value.get("heartViewBefore", {})) == request["sourceViewBefore"] and
         details(value.get("moduleViewBefore", {})) == request["moduleViewBefore"],
         "actual parent-owned mountpoints")
    flags = {"ro", "nosuid", "nodev", "noexec", "noatime"}
    need(set(value.get("requiredMountOptions", [])) == flags and
         value.get("bindFlags") == 4096 and value.get("readonlyRemountFlags") == 5167,
         "exact fixed mount policy")
    for key, src, dst, expected in (
        ("heart", request["source"], str(HEART_VIEW), request["sourceOwner"]),
        ("module", MODULE, str(MODULE_VIEW), request["moduleOwner"]),
        ("overlayReadOnly", str(ROOT / "overlay-sources"), str(ROOT / "overlay-sources"),
         request["overlayDirectoryOwner"]),
    ):
        view = value.get(key, {})
        need(view.get("source") == src and view.get("view") == dst and
             view.get("sourceBefore") == view.get("sourceAfter") and
             details(view.get("sourceBefore", {})) == expected and
             details(view.get("viewAfter", {})) == expected and
             view.get("viewSTReadonly") is True, "exact stable mounted source: " + key)
        mount = view.get("verifiedMount", {})
        parent = view.get("sourceContainingMountBefore", {})
        point, parent_root = parent.get("mountPoint"), parent.get("root")
        need(isinstance(point, str) and isinstance(parent_root, str) and
             (src == point or src.startswith(point.rstrip("/") + "/")),
             "source containing mount")
        rel = src[len(point.rstrip("/")):].lstrip("/")
        need(mount.get("mountPoint") == dst and
             mount.get("majorMinor") == parent.get("majorMinor") and
             mount.get("fileSystemType") == parent.get("fileSystemType") and
             mount.get("root") == parent_root.rstrip("/") + "/" + rel and
             flags.issubset(set(mount.get("options", []))) and
             "rw" not in mount.get("options", []) and
             not any(field.startswith(("shared:", "master:", "propagate_from:"))
                     for field in mount.get("optionalFields", [])),
             "exact read-only private mount join")
    for key in ("namespaceChangedBeforeMount", "propagationMadePrivateRecursively",
                "cwdReenteredFinalMountedPath", "noChildBeforeExec", "noCleanupOrDeletion"):
        need(value.get(key) is True, "positive source boundary: " + key)
    for key in ("goExecutionClaim", "parentNamespaceUnchangedClaim", "networkNamespaceClaim"):
        need(value.get(key) is False, "limited wrapper claim: " + key)
    need(value.get("wrapperDeadlineSeconds") == 10.0 and
         value.get("receiptMaximumBytes") == 16384 and
         0 <= value.get("wrapperElapsedSecondsBeforeReceipt", 11) < 10,
         "finite actual wrapper interval")
    controls.append((observed, False))
    return observed


def admit_packet(value):
    need(isinstance(value, dict) and set(value) ==
         {"schema", "currentSource", "evidenceParentOwner", "goRootOwner", "moduleOwner",
          "ownerHelper", "readonlyWrapper", "overlayBodies", "selection", "sourceContract"},
         "closed bound metadata packet")
    need(value["schema"] == "pinkha-heart17-current-overlay-metadata-inputs-v1",
         "fixed current Heart metadata packet schema")
    current = value["currentSource"]
    need(isinstance(current, dict) and set(current) ==
         {"root", "owner", "parentOwner", "map", "mapSchema", "mapTreeField", "tree",
          "fileCount", "logicalBytes", "physicalModes", "overlayBeforeImages",
          "custodyInputs", "rootQualification"}, "closed current Heart source binding")
    root = absolute(current["root"])
    need(root.startswith(("/var/lib/", "/mnt/development/projects/")) and
         not Path(root).is_relative_to(ROOT) and not ROOT.is_relative_to(root) and
         not Path(root).is_relative_to(PREP) and not PREP.is_relative_to(root),
         "separate fixed current source root")
    for item in (value["evidenceParentOwner"], value["goRootOwner"], value["moduleOwner"],
                 current["owner"], current["parentOwner"]):
        need(isinstance(item, list) and len(item) == 5 and
             all(type(number) is int and number >= 0 for number in item),
             "exact five-field actual directory owner")
    need(value["goRootOwner"] == [2064, 4718596, 17917, 1001, 1002] and
         value["moduleOwner"] == [2049, 529231, 16877, 0, 0],
         "unchanged existing Go/module root owners")
    need(type(current["fileCount"]) is int and 0 < current["fileCount"] <= 4096 and
         type(current["logicalBytes"]) is int and 0 < current["logicalBytes"] <= SOURCE_CAP and
         isinstance(current["tree"], str) and len(current["tree"]) == 40,
         "finite actual current source totals")
    need(isinstance(current["rootQualification"], dict) and
         set(current["rootQualification"]) == {"gitBlob", "bytes", "sha256"},
         "explicit independent current-source qualification pin")
    need(isinstance(current["custodyInputs"], list) and
         1 <= len(current["custodyInputs"]) <= 8 and
         all(isinstance(row, dict) and set(row) ==
             {"role", "path", "bytes", "sha256", "gitBlob"}
             for row in current["custodyInputs"]),
         "finite exact original custody inputs")
    need({key: value["ownerHelper"].get(key) for key in F9_PIN} == F9_PIN,
         "unchanged exact f9 source")
    expected_wrapper = {"gitBlob":"015fef8e3e90f9f879ffb404623a8e7dbdb91d13","bytes":33552,"sha256":"37e8f1e2e66288eb7c07d05129b465006e51b584e464f350b426ac1cbadeb6a9"}
    need({key: value["readonlyWrapper"].get(key) for key in expected_wrapper}
         == expected_wrapper, "exact frozen Heart/module/overlay wrapper")
    need(isinstance(value["overlayBodies"], list) and
         [row.get("path") for row in value["overlayBodies"]] == [PRODUCTION, TEST],
         "two exact ordered overlay bodies")
    for row in value["overlayBodies"]:
        need({key: row.get(key) for key in ("bytes", "sha256", "gitBlob")} ==
             OVERLAY_PINS[row["path"]], "fixed production/test body pins")
    need({key: value["selection"].get(key) for key in ("gitBlob", "bytes", "sha256")} ==
         {"gitBlob": "e0cdfa151b08229af4bc7c539fd3be7752d18678", "bytes": 3647,
          "sha256": "77dd89e696914fbabd8af90a1e3dac8595475444f5b448dade395bf3f4fc79ad"},
         "unchanged exact seventeen-event source selection")
    need(value["sourceContract"] ==
         {"gitBlob": "ca2f887a8779bc8072c1814e45dee06f9b8866f5", "bytes": 23027,
          "sha256": "bc30fafa3f2e2cd20e06fb8bdabce62a6ddb082a9a2365f92c6ee2f6ee95573f"},
         "fixed source contract and no altered assertions")
    return expected_wrapper


def retain_control(path, raw, atime=False):
    write_new(path, raw)
    pin = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
           "gitBlob": hashlib.sha1(("blob " + str(len(raw)) + "\0").encode("ascii") + raw).hexdigest()}
    observed, _ = read_file(path, pin)
    controls.append((observed, atime))
    return observed


def exact_private_preparation():
    global prep_owner
    fd = directory(PREP)
    try:
        before = os.fstat(fd)
        need(before.st_uid == 0 and before.st_gid == 0 and
             stat.S_IMODE(before.st_mode) == 0o700, "private installed preparation")
        names = set()
        with owned_entries(fd) as entries:
            for entry in entries:
                check_time()
                need(len(names) < 2 and entry.name not in names,
                     "bounded exact two preparation files")
                st = entry.stat(follow_symlinks=False)
                need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and
                     st.st_uid == 0 and st.st_gid == 0 and stat.S_IMODE(st.st_mode) == 0o600,
                     "private single-link installed control")
                names.add(entry.name)
        need(names == {"heart17_metadata.py", "source-packet.json"} and
             identity(before) == identity(os.fstat(fd)), "complete stable preparation namespace")
        prep_owner = owner5(before)
        result["preparationOwner"] = prep_owner
        result["preparationMetadata11"] = identity(before)
    finally:
        close(fd)


def command_environment():
    env = {
        "PATH": GO_ROOT + "/bin:/usr/bin:/bin", "GOROOT": GO_ROOT,
        "GOMODCACHE": str(MODULE_VIEW), "GOCACHE": str(ROOT / "cache"),
        "GOTMPDIR": str(ROOT / "work"), "TMPDIR": str(ROOT / "work"),
        "GOPATH": str(ROOT / "gopath"), "XDG_CACHE_HOME": str(ROOT / "xdg-cache"),
        "XDG_CONFIG_HOME": str(ROOT / "xdg-config"),
        "GOENV": "off", "GOWORK": "off", "GOTOOLCHAIN": "local",
        "GOPROXY": "off", "GOSUMDB": "off", "GOFLAGS": "",
        "GOMAXPROCS": "2", "GOMEMLIMIT": "256MiB", "CGO_ENABLED": "1",
        "GOOS": "linux", "GOARCH": "arm64",
        "CC": "/usr/bin/aarch64-linux-gnu-gcc-13",
        "CXX": "/usr/bin/aarch64-linux-gnu-g++-13",
        "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    if "HOME" in os.environ:
        env["HOME"] = os.environ["HOME"]
    return env


prep_owner = None
files = modes = None
source_audit_before = None
source_audit_after = None
summary_pin = None
go_observed = None
parent_ns = None
request = None
try:
    need(isinstance(PACKET_PIN, dict) and set(PACKET_PIN) == {"bytes", "sha256", "gitBlob"},
         "current Heart Oracle binding is not yet frozen; source-only control")
    need(os.path.abspath(__file__) == str(SELF) and len(sys.argv) == 1 and
         sys.flags.optimize == 0 and sys.flags.isolated == 1 and
         sys.dont_write_bytecode and os.geteuid() == 0 and os.getegid() == 0,
         "one exact isolated -I -B root-owned control invocation")
    initial = resources()
    result["resourcesBefore"] = initial
    floors(initial, True)
    phase = "exact-control-inputs"
    exact_private_preparation()
    packet_observed, packet_raw = read_file(PACKET_PATH, PACKET_PIN, True, MAP_CAP)
    external.append((packet_observed, False))
    packet = parse_json(packet_raw)
    wrapper_pin = admit_packet(packet)
    result["sourcePacket"] = packet_observed
    parent_fd = directory(ROOT.parent)
    try:
        need(owner5(os.fstat(parent_fd)) == packet["evidenceParentOwner"],
             "exact existing evidence parent")
    finally:
        close(parent_fd)
    need(not os.path.lexists(ROOT), "one fresh metadata output namespace")
    self_st = stat_file(SELF)
    need(stat.S_ISREG(self_st.st_mode) and self_st.st_size <= 1048576,
         "bounded exact installed controller")
    self_sha = digest(SELF)
    self_observed, self_raw = read_file(SELF, logs[str(SELF)], True, 1048576)
    external.append((self_observed, False))
    result["controller"] = self_observed
    result["controllerAdmission"] = "Requires independent exact successful installer/entry binding; this is the observed whole controller."
    for path, expected in ((GO_ROOT, packet["goRootOwner"]), (MODULE, packet["moduleOwner"]),
                           (packet["currentSource"]["root"], packet["currentSource"]["owner"]),
                           (str(Path(packet["currentSource"]["root"]).parent),
                            packet["currentSource"]["parentOwner"])):
        fd = directory(path)
        try:
            need(owner5(os.fstat(fd)) == expected, "actual fixed source/tool directory")
        finally:
            close(fd)
    phase = "current-source-map-and-custody"
    current = packet["currentSource"]
    map_pin = current["map"]
    need(isinstance(map_pin, dict) and set(map_pin) == {"path", "bytes", "sha256", "gitBlob"} and
         not Path(map_pin["path"]).is_relative_to(current["root"]),
         "separately retained exact complete map")
    map_observed, map_raw = read_file(map_pin["path"], map_pin, True, MAP_CAP)
    external.append((map_observed, False))
    for row in current["custodyInputs"]:
        observed, _ = read_file(row["path"], row, False, MAP_CAP)
        external.append((observed, False))
    files, modes, overlay_tree = source_map_admission(map_raw, current)
    need("go.mod" in files and "go.sum" in files, "current real main-module files")
    result["currentSource"] = {
        key: current[key] for key in ("root", "owner", "parentOwner", "map", "tree",
                                     "fileCount", "logicalBytes", "rootQualification",
                                     "overlayBeforeImages")
    }
    result["logicalSourceTreeAfterOverlay"] = overlay_tree
    phase = "whole-current-source-admission"
    source_audit_before = audit_source(files, modes, True)
    result["currentSourceQualified"] = True
    go_observed, _ = read_file(GO, GO_PIN)
    need(owner5(stat_file(GO)) == [int(value) for value in go_observed["identity11"][:5]] and
         stat.S_IMODE(int(go_observed["identity11"][2])) & 0o111,
         "actual admitted executable Go driver")
    external.append((go_observed, True))
    result["goDriver"] = go_observed
    helper_raw = decoded_body(packet["ownerHelper"], 16384)
    wrapper_raw = decoded_body(packet["readonlyWrapper"], 65536)
    overlay_raws = [(row, decoded_body(row, 32768)) for row in packet["overlayBodies"]]
    selection_raw = decoded_body(packet["selection"], 16384)
    selected = parse_json(selection_raw)
    need(selected.get("parentCount") == 5 and selected.get("childCount") == 12 and
         selected.get("eventCount") == 17 and selected.get("package") == TARGET,
         "same five-parent twelve-child future scope")
    floors(resources(), True)
    census()
    parent_ns = mount_namespace()
    result["parentMountNamespaceBefore"] = parent_ns
    phase = "exclusive-two-source-staging"
    private_directory(ROOT, True)
    for name in ("heart-source-view", "module-cache-view", "overlay-sources",
                 "cache", "work", "commands", "gopath", "xdg-cache", "xdg-config"):
        private_directory(ROOT / name)
    retain_control(ROOT / "controller.py", self_raw)
    retain_control(ROOT / "source-packet.json", packet_raw)
    retain_control(ROOT / "owned_commands.py", helper_raw)
    retain_control(ROOT / "heart_metadata_view.py", wrapper_raw, True)
    retain_control(ROOT / "selection.json", selection_raw)
    overlay_inputs = []
    for row, raw in overlay_raws:
        overlay_inputs.append(retain_control(ROOT / "overlay-sources" / Path(row["path"]).name, raw))
    overlay = {"Replace": {
        str(HEART_VIEW / PRODUCTION): str(ROOT / "overlay-sources" / Path(PRODUCTION).name),
        str(HEART_VIEW / TEST): str(ROOT / "overlay-sources" / Path(TEST).name),
    }}
    overlay_observed = retain_control(ROOT / "overlay.json", canonical(overlay), True)
    result["overlayQualified"] = True
    before_pin = save(ROOT / "source-inputs-before.json", {
        "schema": "pinkha-heart17-complete-current-source-before-v1",
        "source": source_audit_before, "externalInputs": [row for row, _ in external],
        "overlays": overlay_inputs, "logicalOverlayTree": overlay_tree,
        "actualAtimeException": False, "testMethodsExecuted": 0,
    })
    before_observed, _ = read_file(before_pin["path"], before_pin)
    controls.append((before_observed, False))
    result["sourceInputsBefore"] = before_observed
    env = command_environment()
    argv = [GO, "list", "-json", "-deps", "-test", "-mod=readonly",
            "-overlay=" + str(ROOT / "overlay.json"), "./" + TARGET_REL]
    request = {
        "schema": "pinkha-heart17-fixed-metadata-request-v1",
        "source": current["root"], "sourceOwner": current["owner"],
        "moduleSource": MODULE, "moduleOwner": packet["moduleOwner"],
        "sourceViewBefore": parent_owners[str(HEART_VIEW)],
        "moduleViewBefore": parent_owners[str(MODULE_VIEW)],
        "overlayDirectoryOwner": parent_owners[str(ROOT / "overlay-sources")],
        "rootOwner": root_owner, "parentNamespace": parent_ns, "argv": argv,
        "overlayPin": {key: overlay_observed[key] for key in ("bytes", "sha256", "identity11")},
        "overlaySources": [{key: item[key] for key in ("path", "bytes", "sha256", "identity11")}
                           for item in overlay_inputs],
        "goDriver": {key: go_observed[key] for key in ("path", "bytes", "sha256", "identity11")},
        "environment": env,
    }
    request_observed = retain_control(ROOT / "metadata-request.json", canonical(request))
    need(request_observed["bytes"] <= 65536, "fixed bounded wrapper request")
    result["request"] = request_observed
    result["environment"] = env
    result["logicalArgv"] = argv
    exec(compile(helper_raw, str(ROOT / "owned_commands.py"), "exec"), owner)
    original_child_signals = owner["child_signals"]

    def child_setup():
        original_child_signals()
        resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
        resource.setrlimit(resource.RLIMIT_FSIZE, (LOG_CAP, LOG_CAP))
        resource.setrlimit(resource.RLIMIT_AS, (4294967296, 4294967296))
        resource.setrlimit(resource.RLIMIT_NOFILE, (256, 256))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    owner["child_signals"] = child_setup
    owner["install_interrupt_handlers"]()
    phase = "sole-current-heart-metadata-query"
    read_reserved += 17039360
    need(read_reserved <= READ_CAP, "reserve bounded child wrapper input reads")
    result["wrapperInputReadReservationBytes"] = 17039360
    wrapper_argv = ["/usr/bin/python3", "-I", "-B", str(ROOT / "heart_metadata_view.py"),
                    str(ROOT), str(request_observed["bytes"]), request_observed["sha256"]]
    log_path, command = owner["run"](
        ROOT / "commands" / "go-list-storage", wrapper_argv, ROOT, env, QUERY_SECONDS,
        observe, save, digest, result["commands"], result["statistics"])
    need(closed_success(command) and len(result["commands"]) == 1,
         "one actual normal metadata group closure")
    for name in ("started.json", "result.json"):
        path = ROOT / "commands" / "go-list-storage" / name
        st = stat_file(path)
        need(st.st_size <= 65536 and st.st_uid == 0 and st.st_gid == 0 and
             stat.S_IMODE(st.st_mode) == 0o600, "bounded private original f9 record")
        digest(path)
        observed, raw = read_file(path, logs[str(path)], True, 65536)
        original = parse_json(raw)
        if name == "started.json":
            need(set(original) == {"pid", "argv", "cwd", "at"} and
                 original["pid"] == command["pid"] and original["argv"] == wrapper_argv and
                 original["cwd"] == str(ROOT), "actual original f9 start joins")
        else:
            need(original == command, "whole original f9 result equals returned ledger")
        controls.append((observed, False))
        result.setdefault("originalCommandRecords", {})[name] = observed
    result["readonlyViews"] = qualify_views(request, wrapper_pin)
    result["viewsQualified"] = True
    raw_pin = logs[str(log_path)]
    need(raw_pin["sha256"] == command["logSHA256"], "exact retained raw Go output")
    raw_observed, metadata_raw = read_file(log_path, raw_pin, True, LOG_CAP)
    controls.append((raw_observed, False))
    phase = "actual-current-descriptions"
    rows = parse_metadata(metadata_raw)
    summary = qualify_descriptions(rows, files, overlay_tree)
    summary_pin = save(ROOT / "dependency-summary.json", summary)
    summary_observed, _ = read_file(summary_pin["path"], summary_pin)
    controls.append((summary_observed, False))
    result["dependencySummary"] = summary_observed
    result["metadataCounts"] = {key: summary[key] for key in
                              ("packageCount", "moduleCount", "resolvedImportAndDepsEdges")}
    result["packagesWithCgo"] = summary["packagesWithCgo"]
    result["targetCategories"] = summary["targetCategories"]
    result["originalMetadataLog"] = raw_pin
    result["descriptionsQualified"] = True
except BaseException as error:
    remember(phase, error)
finally:
    phase = "bounded-finalization"
    deadline = min(started + ABSOLUTE_SECONDS, time.monotonic() + FINAL_SECONDS)
    primary = terminal = failure = None
    final_ok = False
    try:
        if live_fds or live_scanners:
            unwind_errors = close_all_owned()
            result["descriptorUnwindErrors"] = unwind_errors
            need(not unwind_errors and not live_fds and not live_scanners,
                 "all interrupted acquisitions closed without uncertainty")
    except BaseException as unwind_error:
        remember("bounded-owned-descriptor-unwind", unwind_error)
    try:
        if files is not None and modes is not None and result["currentSourceQualified"]:
            source_audit_after = audit_source(files, modes, False)
            need(source_audit_after == source_audit_before,
                 "complete identical final source body and full11 evidence")
            if root_owner is not None:
                after_pin = save(ROOT / "source-inputs-after.json", source_audit_after)
                after_observed, _ = read_file(after_pin["path"], after_pin)
                controls.append((after_observed, False))
                result["sourceInputsAfter"] = after_observed
        else:
            need(False, "complete source admission was not reached")
        transitions = []
        for before, allow_atime in external + controls:
            after, _ = read_file(before["path"], before)
            need(same_input(before, after, allow_atime), "final exact input lifetime")
            if before["identity11"][8] != after["identity11"][8]:
                need(allow_atime, "source atime changes are not permitted")
                transitions.append({"path": before["path"],
                                    "beforeIdentity11": before["identity11"],
                                    "afterIdentity11": after["identity11"],
                                    "reason": "Explicit Go/Python runtime read of this source-bound control/driver only."})
        result["allowedRuntimeAtimeObservations"] = transitions
        result["finalInputLifetimeQualified"] = True
    except BaseException as error:
        remember("final-input-lifetime", error)
    try:
        need(root_owner is not None and packet is not None, "owned output was established")
        need(mount_namespace() == parent_ns, "parent mount namespace unchanged")
        for view in (HEART_VIEW, MODULE_VIEW):
            fd = directory(view)
            try:
                need(owner5(os.fstat(fd)) == parent_owners[str(view)] and
                     not os.path.ismount(view), "original unmounted parent view")
                with owned_entries(fd) as entries:
                    need(next(entries, None) is None, "parent view still empty")
            finally:
                close(fd)
        need(not os.path.ismount(ROOT / "overlay-sources"),
             "private overlay self-bind did not enter parent")
        for path, expected in list(parent_owners.items()):
            fd = directory(path)
            try:
                need(owner5(os.fstat(fd)) == expected, "all observed ancestor owners final")
            finally:
                close(fd)
        need(not live_fds and not live_scanners, "all owner descriptors closed")
        result["resourcesAfter"] = resources()
        floors(result["resourcesAfter"])
        result["namespaceBeforeFinalReceipts"] = census()
        result["finalNamespaceQualified"] = True
    except BaseException as error:
        remember("final-namespace-resources-and-fds", error)
    result["endedAtUTC"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    result["secondsBeforeFinalReceipts"] = time.monotonic() - started
    result["wholeReadReservedBytes"] = read_reserved
    result["allOwnedDescriptorsClosed"] = not live_fds and not live_scanners
    good = (not result["errors"] and all(result[key] for key in
            ("currentSourceQualified", "overlayQualified", "viewsQualified",
             "descriptionsQualified", "finalInputLifetimeQualified", "finalNamespaceQualified"))
            and len(result["commands"]) == 1 and
            all(closed_success(row) for row in result["commands"]))
    result["computedOutcome"] = ("PASS_CURRENT_HEART_METADATA_ONLY"
                                 if good else "FAIL_CURRENT_HEART_METADATA")
    try:
        need(root_owner is not None, "no owned output for final receipts")
        primary = save_final(ROOT / "result.json", result)
        primary_observed, _ = read_file(primary["path"], primary)
        candidate = {
            "schema": "pinkha-heart17-metadata-terminal-candidate-v1",
            "status": "CANDIDATE_REQUIRES_EXACT_SUCCESSFUL_ORIGINAL_JOB",
            "computedOutcome": result["computedOutcome"],
            "primary": primary_observed, "controller": result.get("controller"),
            "sourcePacket": result.get("sourcePacket"), "outputRootOwner": root_owner,
            "sourceRootOwner": result.get("currentSource", {}).get("owner"),
            "oneCommandNormallyClosed": len(result["commands"]) == 1 and
                all(closed_success(row) for row in result["commands"]),
            "allOwnedDescriptorsClosed": not live_fds and not live_scanners,
            "sourceInputsBefore": result.get("sourceInputsBefore"),
            "sourceInputsAfter": result.get("sourceInputsAfter"),
            "dependencySummary": result.get("dependencySummary"),
            "testMethodsExecuted": 0, "compilerOrTestAcceptance": False,
        }
        terminal = save_final(ROOT / "terminal-candidate.json", candidate)
        terminal_observed, _ = read_file(terminal["path"], terminal)
        sync_directory(ROOT)
        final_namespace = census(True)
        final_resources = resources()
        floors(final_resources)
        check_time()
        need(not live_fds and not live_scanners, "all final receipt descriptors closed")
        final_ok = True
    except BaseException as error:
        remember("final-receipt-qualification", error)
        result["computedOutcome"] = "FAIL_CURRENT_HEART_METADATA"
        try:
            if root_owner is not None:
                failure = save_final(ROOT / "terminal-failure.json", {
                    "status": "FAIL_CURRENT_HEART_METADATA", "primary": primary,
                    "terminalCandidate": terminal, "errors": result["errors"],
                    "seconds": time.monotonic() - started,
                    "allOwnedDescriptorsClosed": not live_fds and not live_scanners,
                    "allOwnedGroupsPositivelyAbsent": all(
                        row.get("processGroupAbsent") is True for row in result["commands"]),
                    "compilerOrTestAcceptance": False,
                })
                read_file(failure["path"], failure)
                sync_directory(ROOT)
        except BaseException as secondary:
            remember("bounded-failure-retention", secondary)
    output = {
        "status": result["computedOutcome"] if final_ok else "FAIL_CURRENT_HEART_METADATA",
        "terminalReceiptQualified": final_ok, "output": str(ROOT),
        "outputCreated": root_created, "outputOwner": root_owner,
        "primary": primary, "terminalCandidate": terminal, "terminalFailure": failure,
        "commands": result["commands"], "errors": result["errors"],
        "currentSourceQualified": result["currentSourceQualified"],
        "finalInputLifetimeQualified": result["finalInputLifetimeQualified"],
        "metadataCounts": result.get("metadataCounts"),
        "originalMetadataLog": result.get("originalMetadataLog"),
        "allOwnedDescriptorsClosed": not live_fds and not live_scanners,
        "allOwnedGroupsPositivelyAbsent": all(
            row.get("processGroupAbsent") is True for row in result["commands"]),
        "wholeReadReservedBytes": read_reserved, "statistics": result["statistics"],
        "resourcesBefore": result.get("resourcesBefore"),
        "testMethodsExecuted": 0, "compilationRequested": False,
        "elapsedSeconds": time.monotonic() - started,
    }
    if final_ok:
        output["namespaceAfterFinalReceipts"] = final_namespace
        output["resourcesAfterFinalReceipts"] = final_resources
    check_time()
    print(json.dumps(output, sort_keys=True, ensure_ascii=True), flush=True)
    check_time()
if output["status"] != "PASS_CURRENT_HEART_METADATA_ONLY":
    raise SystemExit(1)
