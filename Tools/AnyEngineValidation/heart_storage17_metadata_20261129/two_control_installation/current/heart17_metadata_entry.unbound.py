#!/usr/bin/python3
"""Root-bound same-PID entry for the exact installed Heart17 metadata owner.

INSTALLATION_BINDING stays None until the original successful installation and
Root's independent qualification have both been whole received. No metadata
admission is inferred from syntax, a transfer receipt, or a path name.
"""
import base64
import contextlib
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import stat
import sys
import time

INSTALLATION_BINDING = None
TRANSFER = Path("/var/lib/pinkha-n-heart-storage17-20261129-metadata-transfer1")
PREP = Path("/var/lib/pinkha-n-heart-storage17-20261129-metadata-preparation1")
OUTPUT = Path("/var/lib/pinkha-n-heart-storage17-20261129-metadata1")
ENTRY_TRANSFER = Path("/var/lib/pinkha-n-heart-storage17-20261129-metadata-entry-transfer1")
SELF = ENTRY_TRANSFER / "heart17_metadata_entry.py"
OWNER_PATH = PREP / "heart17_metadata.py"
PACKET_PATH = PREP / "source-packet.json"
INSTALLER_PATH = TRANSFER / "install_heart17_controls.py"
BUNDLE_PATH = TRANSFER / "installation-inputs.json"
PARENT_OWNER = [2049,83657,16877,0,0]
INSTALLER_PIN = {"gitBlob":"1af9836846dc00f282237ef454388f9dcffd5f2c","bytes":29004,"sha256":"f36d563f0f0349be1c73b17060d105fb26143cdf62dc66911c6f843b29c8ad93"}
BUNDLE_PIN = {"gitBlob":"9b509707ef6faaf4f7e47524775ed976bfee04ad","bytes":464967,"sha256":"e76d8f8bbe5dcaa4c620deb15f6d18bf87081c25d2579de451696c6f214c299b"}
CONTROL_PINS = [{"name":"heart17_metadata.py","gitBlob":"e0a3261fcf1855e383b499801648485a43a45122","bytes":75885,"sha256":"3a807a10364a75eafae647b114f102a1fbd5b371c91608822a0ff4db79189ee1"},{"name":"source-packet.json","gitBlob":"b6422f1410b6519eb69bc5736039075bb3717aa7","bytes":272422,"sha256":"41f21e0403e40f31dab9b4388e01bcdcdd1d4513e20b1d1f409477a0f066e59d"}]
ROOT_INITIAL, ROOT_LIVE = 1140850688, 1073741824
MEM_INITIAL, MEM_LIVE = 2147483648, 1073741824
INSTALLATION_RESERVE = 4194304
FILE_CAP, READ_CAP, STDOUT_CAP = 2097152, 4194304, 32768
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
started = time.monotonic()
deadline = started + 10.0
phase = "unbound-original-installation"
live_fds, live_scanners, parent_owners = {}, {}, {}
read_reserved = 0

def need(value, message):
    if not value:
        raise RuntimeError(message)


def check_time():
    need(time.monotonic() < deadline, "bounded " + phase + " deadline")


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


def exact_pin(value, cap):
    need(isinstance(value, dict) and set(value) == {"bytes", "sha256", "gitBlob"} and
         type(value["bytes"]) is int and 0 < value["bytes"] <= cap,
         "closed positive bounded byte pin")
    for key, length in (("sha256", 64), ("gitBlob", 40)):
        need(isinstance(value[key], str) and len(value[key]) == length and
             all(char in "0123456789abcdef" for char in value[key]),
             "lowercase exact digest pin")
    return value


def no_name(fd, name):
    check_time()
    try:
        os.stat(name, dir_fd=fd, follow_symlinks=False)
    except FileNotFoundError:
        return
    raise RuntimeError("fixed fresh namespace already exists: " + name)


def private_snapshot(path, expected_names):
    fd = directory(path)
    try:
        before = os.fstat(fd)
        need(before.st_dev == PARENT_OWNER[0] and before.st_uid == 0 and
             before.st_gid == 0 and stat.S_IMODE(before.st_mode) == 0o700,
             "same-device private root-owned namespace")
        rows = {}
        with owned_entries(fd) as entries:
            for entry in entries:
                check_time()
                need(len(rows) < len(expected_names) and
                     entry.name in expected_names and entry.name not in rows,
                     "bounded exact namespace names")
                st = entry.stat(follow_symlinks=False)
                need(stat.S_ISREG(st.st_mode) and st.st_dev == before.st_dev and
                     st.st_nlink == 1 and st.st_uid == 0 and st.st_gid == 0 and
                     stat.S_IMODE(st.st_mode) == 0o600, "private ordinary control")
                rows[entry.name] = identity(st)
        need(set(rows) == set(expected_names) and
             identity(before) == identity(os.fstat(fd)),
             "complete stable private namespace")
        return {"path": str(path), "owner": owner5(before),
                "identity11": identity(before), "files": rows,
                "allocatedBytes": before.st_blocks * 512 +
                    sum(int(row[7]) * 512 for row in rows.values())}
    finally:
        close(fd)


def private_read(path, pin, wanted=None):
    observed, raw = read_file(path, pin, True)
    row = observed["identity11"]
    need(row[0] == str(PARENT_OWNER[0]) and
         row[2:6] == [str(stat.S_IFREG | 0o600), "0", "0", "1"],
         "whole-read private single-link root-owned source")
    if wanted is not None:
        need(row == wanted, "same previously observed full11 source")
    raw.decode("utf-8", "strict")
    return observed, raw


def self_pin():
    need(len(sys.argv) == 7 and
         sys.argv[1::2] == ["--self-bytes", "--self-sha256", "--self-git-blob"] and
         sys.argv[2].isascii() and sys.argv[2].isdecimal() and
         str(int(sys.argv[2])) == sys.argv[2], "three ordered independent self pins")
    return exact_pin({"bytes": int(sys.argv[2]), "sha256": sys.argv[4],
                      "gitBlob": sys.argv[6]}, 131072)



def interrupted(number, _frame):
    raise RuntimeError("bounded entry interrupted by signal " + str(number))


def identity11(value, kind, private_mode):
    need(isinstance(value, list) and len(value) == 11 and
         all(isinstance(item, str) and item.isascii() and item.isdecimal() and
             str(int(item)) == item for item in value),
         "closed full11 decimal-string identity")
    numbers = [int(item) for item in value]
    need(numbers[0] == PARENT_OWNER[0] and numbers[1] > 0 and
         numbers[2] == (kind | private_mode) and numbers[3:5] == [0, 0],
         "exact private root-owned expected inode type")
    if kind == stat.S_IFREG:
        need(numbers[5] == 1, "one regular source link")
    return numbers


def original_installation():
    binding = INSTALLATION_BINDING
    need(isinstance(binding, dict) and set(binding) ==
         {"originalTool", "rootQualification", "stdout"},
         "original successful installation and Root qualification are required")
    exact_pin(binding["originalTool"], 131072)
    exact_pin(binding["rootQualification"], 65536)
    row = binding["stdout"]
    need(isinstance(row, dict) and
         set(row) == {"bytes", "sha256", "gitBlob", "base64"} and
         type(row["bytes"]) is int and 0 < row["bytes"] <= STDOUT_CAP and
         isinstance(row["base64"], str) and
         len(row["base64"]) == 4 * ((row["bytes"] + 2) // 3),
         "closed bounded exact original installation stdout")
    exact_pin({key: row[key] for key in ("bytes", "sha256", "gitBlob")}, STDOUT_CAP)
    raw = decoded_body(row, STDOUT_CAP)
    raw.decode("utf-8", "strict")
    observed = parse_json(raw)
    keys = {
        "schema", "status", "preparation", "output", "transfer", "created",
        "completeFiles", "sourceImported", "sourceExecuted", "childrenStarted",
        "metadataQueries", "compilerCommands", "testEvents", "partialOutputsPreserved",
        "resourcesBefore", "resourcesBeforeCreation", "installer", "bundle",
        "parseOnlySourceCount", "installedLogicalBytes", "transferBefore",
        "preparationCreation", "preparationOwner", "preparationMetadata11", "files",
        "transferFinal", "preparationFinal", "aggregateAllocatedBytes", "resourcesAfter",
        "executionNamespaceAbsent", "allOwnedDescriptorsClosed", "descriptorClosureErrors",
        "phase", "elapsedSeconds", "readReservationBytes", "processLifetimeMaxRSSBytes",
        "maxRSSIsFreshWorkerPeak", "resourceLimits",
    }
    need(isinstance(observed, dict) and set(observed) == keys and
         observed["schema"] == "pinkha-heart17-two-control-installation-v1" and
         observed["status"] == "PASS_HEART17_CONTROL_INSTALLATION_ONLY" and
         observed["preparation"] == str(PREP) and observed["output"] == str(OUTPUT) and
         observed["transfer"] == str(TRANSFER),
         "exact successful original two-control installation record")
    need(observed["sourceImported"] is False and observed["sourceExecuted"] is False and
         observed["childrenStarted"] == observed["metadataQueries"] ==
         observed["compilerCommands"] == observed["testEvents"] == 0 and
         observed["parseOnlySourceCount"] == 3 and
         observed["installedLogicalBytes"] == 348307 and
         observed["executionNamespaceAbsent"] is True and
         observed["allOwnedDescriptorsClosed"] is True and
         observed["descriptorClosureErrors"] == [] and
         observed["maxRSSIsFreshWorkerPeak"] is False and
         observed["partialOutputsPreserved"] is True,
         "source installation only with complete original closure")
    need(observed["created"] == [str(PREP), str(OWNER_PATH), str(PACKET_PATH)] and
         observed["completeFiles"] == observed["files"] and
         isinstance(observed["files"], list) and len(observed["files"]) == 2 and
         observed["transferBefore"] == observed["transferFinal"] and
         type(observed["aggregateAllocatedBytes"]) is int and
         0 <= observed["aggregateAllocatedBytes"] <= INSTALLATION_RESERVE and
         type(observed["readReservationBytes"]) is int and
         0 < observed["readReservationBytes"] <= READ_CAP and
         type(observed["elapsedSeconds"]) in (int, float) and
         0 <= observed["elapsedSeconds"] <= 20.0,
         "bounded complete genuine install shape")
    limits = observed["resourceLimits"]
    specifications = [("CORE", 0, "bytes"), ("CPU", 10, "seconds"),
                      ("AS", 268435456, "bytes"), ("FSIZE", 2097152, "bytes"),
                      ("NOFILE", 32, "descriptors")]
    need(isinstance(limits, list) and len(limits) == len(specifications),
         "five actual non-raising installation limit records")
    for row, (name, ceiling, unit) in zip(limits, specifications):
        need(isinstance(row, dict) and set(row) ==
             {"name", "unit", "ceiling", "before", "requested", "applied"} and
             row["name"] == name and row["unit"] == unit and
             type(row["ceiling"]) is int and row["ceiling"] == ceiling,
             "exact original installation resource specification")
        for key in ("before", "requested", "applied"):
            pair = row[key]
            need(isinstance(pair, list) and len(pair) == 2 and
                 all(isinstance(value, str) and
                     (value == "-1" or (value.isascii() and value.isdecimal() and
                                       str(int(value)) == value)) for value in pair),
                 "closed exact original resource-limit pair")
        before = [int(value) for value in row["before"]]
        hard = ceiling if before[1] == -1 else min(before[1], ceiling)
        soft = hard if before[0] == -1 else min(before[0], hard)
        need(row["requested"] == row["applied"] == [str(soft), str(hard)],
             "applied limits preserve every tighter inherited soft and hard value")
    for name in ("resourcesBefore", "resourcesBeforeCreation", "resourcesAfter"):
        sample = observed[name]
        need(isinstance(sample, dict) and set(sample) ==
             {"rootFreeBytes", "developmentFreeBytes", "MemAvailableBytes"} and
             all(type(value) is int and value >= 0 for value in sample.values()) and
             sample["rootFreeBytes"] >= ROOT_INITIAL + INSTALLATION_RESERVE and
             sample["MemAvailableBytes"] >= MEM_INITIAL,
             "original installation gates passed independently at all three samples")
    for name, path, pin in (("installer", INSTALLER_PATH, INSTALLER_PIN),
                            ("bundle", BUNDLE_PATH, BUNDLE_PIN)):
        item = observed[name]
        need(isinstance(item, dict) and set(item) ==
             {"path", "bytes", "sha256", "gitBlob", "identity11"} and
             item["path"] == str(path) and
             {key: item[key] for key in pin} == pin,
             "exact original transfer control pin")
        identity11(item["identity11"], stat.S_IFREG, 0o600)
    for expected, actual in zip(CONTROL_PINS, observed["files"]):
        need(isinstance(actual, dict) and set(actual) ==
             {"path", "bytes", "sha256", "gitBlob", "identity11"} and
             actual["path"] == str(PREP / expected["name"]) and
             {key: actual[key] for key in ("bytes", "sha256", "gitBlob")} ==
             {key: expected[key] for key in ("bytes", "sha256", "gitBlob")},
             "exact ordered installed source pins")
        numbers = identity11(actual["identity11"], stat.S_IFREG, 0o600)
        need(numbers[6] == expected["bytes"], "actual installed file size")
    numbers = identity11(observed["preparationMetadata11"], stat.S_IFDIR, 0o700)
    need(observed["preparationOwner"] == numbers[:5] and
         observed["preparationFinal"]["identity11"] == observed["preparationMetadata11"] and
         observed["preparationFinal"]["owner"] == observed["preparationOwner"],
         "actual preparation full11 and owner are not synthesized")
    return observed


def compatible_entry_limits():
    # Do not consume the future metadata owner's required hard-limit headroom.
    for kind, soft, required_hard in (
            (resource.RLIMIT_CPU, 10, 60),
            (resource.RLIMIT_AS, 268435456, 4294967296),
            (resource.RLIMIT_NOFILE, 32, 256),
            (resource.RLIMIT_FSIZE, 2097152, 16777216)):
        old_soft, hard = resource.getrlimit(kind)
        need(hard == resource.RLIM_INFINITY or hard >= required_hard,
             "inherited hard limit permits the unchanged metadata owner")
        applied_soft = soft if old_soft == resource.RLIM_INFINITY else min(old_soft, soft)
        resource.setrlimit(kind, (applied_soft, hard))
        need(resource.getrlimit(kind) == (applied_soft, hard),
             "entry preserves tighter soft limits and exact inherited hard headroom")
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def enter():
    global phase
    need(os.path.abspath(__file__) == str(SELF) and sys.argv[0] == str(SELF) and
         sys.flags.optimize == 0 and sys.flags.isolated == 1 and
         sys.dont_write_bytecode and os.geteuid() == 0 and os.getegid() == 0 and
         os.uname().machine == "aarch64",
         "exact root-owned isolated -I -B same-PID entry invocation")
    entry_pin = self_pin()
    original = original_installation()
    phase = "read-only actual installation full11 and source audit"
    now = resources()
    need(now["rootFreeBytes"] >= ROOT_INITIAL and now["MemAvailableBytes"] >= MEM_INITIAL,
         "fresh unchanged Heart metadata initial floors")
    parent_fd = directory(PREP.parent)
    try:
        need(owner5(os.fstat(parent_fd)) == PARENT_OWNER, "exact /var/lib evidence parent")
        no_name(parent_fd, OUTPUT.name)
        prep_before = private_snapshot(PREP, [row["name"] for row in CONTROL_PINS])
        transfer_before = private_snapshot(TRANSFER, [INSTALLER_PATH.name, BUNDLE_PATH.name])
        entry_before = private_snapshot(ENTRY_TRANSFER, [SELF.name])
        need(prep_before == original["preparationFinal"] and
             transfer_before == original["transferFinal"],
             "same actual successful-install namespaces full11")
        own_observed, _ = private_read(SELF, entry_pin, entry_before["files"][SELF.name])
        source_rows, payloads = [], []
        for expected, actual in zip(CONTROL_PINS, original["files"]):
            row, raw = private_read(PREP / expected["name"],
                                   {key: expected[key] for key in ("bytes", "sha256", "gitBlob")},
                                   actual["identity11"])
            need(row == actual, "whole unchanged actual installed source body")
            source_rows.append(row)
            payloads.append(raw)
        for label, path, pin in (("installer", INSTALLER_PATH, INSTALLER_PIN),
                                 ("bundle", BUNDLE_PATH, BUNDLE_PIN)):
            row, _ = private_read(path, pin, original[label]["identity11"])
            need(row == original[label], "original transfer custody retained exactly")
        phase = "final preparation and source handoff"
        for expected, first in zip(CONTROL_PINS, source_rows):
            row, _ = private_read(PREP / expected["name"],
                                 {key: expected[key] for key in ("bytes", "sha256", "gitBlob")},
                                 first["identity11"])
            need(row == first, "final exact installed source identity")
        need(private_read(SELF, entry_pin, own_observed["identity11"])[0] == own_observed,
             "same whole bound entry source")
        need(private_snapshot(PREP, [row["name"] for row in CONTROL_PINS]) == prep_before and
             private_snapshot(TRANSFER, [INSTALLER_PATH.name, BUNDLE_PATH.name]) == transfer_before and
             private_snapshot(ENTRY_TRANSFER, [SELF.name]) == entry_before,
             "same final exact preparation and transfer namespaces")
        need(sum(row["allocatedBytes"] for row in
                 (prep_before, transfer_before, entry_before)) <= INSTALLATION_RESERVE,
             "all transfer, entry and preparation bytes charged to fixed 4MiB reserve")
        now = resources()
        need(now["rootFreeBytes"] >= ROOT_INITIAL and
             now["MemAvailableBytes"] >= MEM_INITIAL,
             "fresh unchanged owner initial floors immediately before handoff")
        need(owner5(os.fstat(parent_fd)) == PARENT_OWNER, "same final evidence parent")
        no_name(parent_fd, OUTPUT.name)
        os.fchdir(parent_fd)
        need(os.getcwd() == str(PREP.parent), "actual verified evidence-parent cwd")
    finally:
        close(parent_fd)
    check_time()
    cleanup = close_all_owned()
    need(not cleanup and not live_fds and not live_scanners,
         "all entry-owned descriptors and iterators closed before owner")
    signal.setitimer(signal.ITIMER_REAL, 0)
    return payloads[0]


try:
    compatible_entry_limits()
    os.umask(0o077)
    for number in OWNERSHIP_SIGNALS:
        signal.signal(number, interrupted)
    signal.setitimer(signal.ITIMER_REAL, max(0.001, deadline - time.monotonic()))
    owner_raw = enter()
except BaseException as error:
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNERSHIP_SIGNALS)
    signal.setitimer(signal.ITIMER_REAL, 0)
    cleanup = close_all_owned()
    failure = {
        "schema": "pinkha-heart17-installed-owner-entry-failure-v1",
        "status": "FAIL_HEART17_METADATA_ENTRY_OR_OWNER", "phase": phase,
        "error": (type(error).__name__ + ": " + str(error))[:2048],
        "allEntryOwnedDescriptorsClosed": not live_fds and not live_scanners,
        "descriptorClosureErrors": cleanup, "readReservationBytes": read_reserved,
        "elapsedSeconds": time.monotonic() - started,
        "installationBindingPresent": INSTALLATION_BINDING is not None,
        "processLifetimeMaxRSSBytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
        "maxRSSIsFreshWorkerPeak": False,
    }
    raw = canonical(failure)
    need(len(raw) <= STDOUT_CAP, "bounded original entry failure")
    sys.stderr.buffer.write(raw)
    sys.stderr.flush()
    signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    raise


# Supplied code is executed only here, after all entry-owned descriptors close.
# Owner exceptions and its final stdout remain the owner's original outcome.
sys.argv = [str(OWNER_PATH)]
namespace = {"__name__": "__main__", "__file__": str(OWNER_PATH)}
code = compile(owner_raw.decode("utf-8", "strict"), str(OWNER_PATH),
               "exec", dont_inherit=True, optimize=0)
exec(code, namespace)
