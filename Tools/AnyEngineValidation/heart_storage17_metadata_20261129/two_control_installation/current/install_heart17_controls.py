#!/usr/bin/python3
"""Install exactly two pinned Heart17 metadata controls; never execute them.

Root must first qualify and upload this script and its fixed data bundle.
Invoke this exact path using /usr/bin/python3 -I -B and the three self pins.
This process does not grant metadata, compiler, test, account or source admission.
"""
import ast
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

TRANSFER = Path("/var/lib/pinkha-n-heart-storage17-20261129-metadata-transfer1")
PREP = Path("/var/lib/pinkha-n-heart-storage17-20261129-metadata-preparation1")
OUTPUT = Path("/var/lib/pinkha-n-heart-storage17-20261129-metadata1")
SELF = TRANSFER / "install_heart17_controls.py"
BUNDLE_PATH = TRANSFER / "installation-inputs.json"
PARENT_OWNER = [2049,83657,16877,0,0]
BUNDLE_PIN = {"gitBlob":"9b509707ef6faaf4f7e47524775ed976bfee04ad","bytes":464967,"sha256":"e76d8f8bbe5dcaa4c620deb15f6d18bf87081c25d2579de451696c6f214c299b"}
CONTROL_PINS = [{"name":"heart17_metadata.py","gitBlob":"e0a3261fcf1855e383b499801648485a43a45122","bytes":75885,"sha256":"3a807a10364a75eafae647b114f102a1fbd5b371c91608822a0ff4db79189ee1"},{"name":"source-packet.json","gitBlob":"b6422f1410b6519eb69bc5736039075bb3717aa7","bytes":272422,"sha256":"41f21e0403e40f31dab9b4388e01bcdcdd1d4513e20b1d1f409477a0f066e59d"}]
EMBEDDED_PINS = {"ownerHelper":{"bytes":9527,"sha256":"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56","gitBlob":"e2155f395e5839ba0f8ed41e1057b9a228415f2c"},"readonlyWrapper":{"bytes":33552,"sha256":"37e8f1e2e66288eb7c07d05129b465006e51b584e464f350b426ac1cbadeb6a9","gitBlob":"015fef8e3e90f9f879ffb404623a8e7dbdb91d13"}}
ROOT_INITIAL, ROOT_LIVE = 1140850688, 1073741824
MEM_INITIAL, MEM_LIVE = 2147483648, 1073741824
INSTALLATION_RESERVE = 4194304
FILE_CAP, READ_CAP, STDOUT_CAP = 2097152, 4194304, 32768
SOURCE_TOTAL = 348307
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
started = time.monotonic()
deadline = started + 20.0
phase = "initial"
live_fds, live_scanners, parent_owners = {}, {}, {}
read_reserved = 0
created, complete_files = [], []
result = {
    "schema": "pinkha-heart17-two-control-installation-v1",
    "status": "FAIL_HEART17_CONTROL_INSTALLATION",
    "preparation": str(PREP), "output": str(OUTPUT), "transfer": str(TRANSFER),
    "created": created, "completeFiles": complete_files,
    "sourceImported": False, "sourceExecuted": False, "childrenStarted": 0,
    "metadataQueries": 0, "compilerCommands": 0, "testEvents": 0,
    "partialOutputsPreserved": True,
}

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



def interrupted(number, _frame):
    raise RuntimeError("bounded installer interrupted by signal " + str(number))


def preserve_inherited_limits():
    specifications = (
        ("CORE", resource.RLIMIT_CORE, 0, "bytes"),
        ("CPU", resource.RLIMIT_CPU, 10, "seconds"),
        ("AS", resource.RLIMIT_AS, 268435456, "bytes"),
        ("FSIZE", resource.RLIMIT_FSIZE, 2097152, "bytes"),
        ("NOFILE", resource.RLIMIT_NOFILE, 32, "descriptors"),
    )
    rows = []
    for name, kind, ceiling, unit in specifications:
        before = resource.getrlimit(kind)
        need(all(type(value) is int and
                 (value >= 0 or value == resource.RLIM_INFINITY) for value in before),
             "recognized inherited resource limits")
        hard = ceiling if before[1] == resource.RLIM_INFINITY else min(before[1], ceiling)
        soft = hard if before[0] == resource.RLIM_INFINITY else min(before[0], hard)
        rows.append({"name": name, "unit": unit, "ceiling": ceiling,
                     "before": [str(value) for value in before],
                     "requested": [str(soft), str(hard)], "applied": None})
    result["resourceLimits"] = rows
    for (_name, kind, _ceiling, _unit), row in zip(specifications, rows):
        wanted = tuple(int(value) for value in row["requested"])
        resource.setrlimit(kind, wanted)
        actual = resource.getrlimit(kind)
        row["applied"] = [str(value) for value in actual]
        need(actual == wanted, "actual resource limits equal the non-raising request")


def exact_pin(value, cap):
    need(isinstance(value, dict) and set(value) == {"bytes", "sha256", "gitBlob"} and
         type(value["bytes"]) is int and 0 < value["bytes"] <= cap,
         "closed positive bounded byte pin")
    for key, length in (("sha256", 64), ("gitBlob", 40)):
        need(isinstance(value[key], str) and len(value[key]) == length and
             all(char in "0123456789abcdef" for char in value[key]),
             "lowercase exact digest pin")
    return value


def self_pin():
    need(len(sys.argv) == 7 and
         sys.argv[1::2] == ["--self-bytes", "--self-sha256", "--self-git-blob"] and
         sys.argv[2].isascii() and sys.argv[2].isdecimal() and
         str(int(sys.argv[2])) == sys.argv[2], "three ordered independent self pins")
    return exact_pin({"bytes": int(sys.argv[2]), "sha256": sys.argv[4],
                      "gitBlob": sys.argv[6]}, 65536)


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


def admitted_resources():
    row = resources()
    need(row["rootFreeBytes"] >= ROOT_INITIAL + INSTALLATION_RESERVE and
         row["MemAvailableBytes"] >= MEM_INITIAL,
         "unchanged metadata initial gates plus full installation reserve")
    return row


def parse_only(payloads):
    packet = parse_json(payloads[1])
    need(isinstance(packet, dict) and set(packet) ==
         {"schema", "currentSource", "evidenceParentOwner", "goRootOwner",
          "moduleOwner", "ownerHelper", "readonlyWrapper", "overlayBodies",
          "selection", "sourceContract"} and
         packet["schema"] == "pinkha-heart17-current-overlay-metadata-inputs-v1" and
         packet["evidenceParentOwner"] == PARENT_OWNER,
         "whole-pinned current Heart packet shape")
    bodies = [(str(PREP / "heart17_metadata.py"), payloads[0])]
    for key, name in (("ownerHelper", "owned_commands.py"),
                      ("readonlyWrapper", "heart_metadata_view.py")):
        row = packet[key]
        need(isinstance(row, dict) and
             set(row) == {"bytes", "sha256", "gitBlob", "base64"} and
             {field: row[field] for field in ("bytes", "sha256", "gitBlob")}
             == EMBEDDED_PINS[key], "exact unchanged embedded Python source")
        bodies.append((name, decoded_body(row, 65536)))
    for name, raw in bodies:
        check_time()
        ast.parse(raw.decode("utf-8", "strict"), filename=name, mode="exec")
        check_time()
    return len(bodies)


def create_preparation(parent_fd):
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNERSHIP_SIGNALS)
    fd = None
    try:
        check_time()
        no_name(parent_fd, PREP.name)
        need(owner5(os.fstat(parent_fd)) == PARENT_OWNER, "same admitted /var/lib")
        os.mkdir(PREP.name, 0o700, dir_fd=parent_fd)
        created.append(str(PREP))
        fd = open_owned(PREP.name, DIR_FLAGS, dir_fd=parent_fd)
        before = os.fstat(fd)
        need(stat.S_ISDIR(before.st_mode) and before.st_uid == 0 and
             before.st_dev == PARENT_OWNER[0] and
             identity(before) == identity(os.stat(PREP.name, dir_fd=parent_fd,
                                                  follow_symlinks=False)),
             "exclusive new preparation descriptor/name")
        os.fchown(fd, 0, 0)
        os.fchmod(fd, 0o700)
        after = os.fstat(fd)
        need(before.st_dev == after.st_dev and before.st_ino == after.st_ino and
             after.st_uid == 0 and after.st_gid == 0 and
             stat.S_IMODE(after.st_mode) == 0o700 and
             identity(after) == identity(os.stat(PREP.name, dir_fd=parent_fd,
                                                 follow_symlinks=False)),
             "same new inode normalized before any child")
        os.fsync(fd)
        os.fsync(parent_fd)
        result["preparationCreation"] = {
            "beforeNormalization11": identity(before),
            "afterNormalization11": identity(after), "owner": owner5(after)}
        return owner5(after)
    finally:
        if fd is not None:
            close(fd)
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


def write_control(pin, raw, prep_owner):
    check_time()
    parent_fd = directory(PREP)
    fd = None
    try:
        need(owner5(os.fstat(parent_fd)) == prep_owner, "same created preparation")
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNERSHIP_SIGNALS)
        try:
            fd = open_owned(pin["name"], os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                            os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=parent_fd)
            created.append(str(PREP / pin["name"]))
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        before = os.fstat(fd)
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and
             owner5(before)[2:] == [stat.S_IFREG | 0o600, 0, 0] and
             before.st_dev == PARENT_OWNER[0], "exclusive private control inode")
        view = memoryview(raw)
        while view:
            check_time()
            count = os.write(fd, view)
            need(count > 0, "bounded source write progress")
            view = view[count:]
        os.fsync(fd)
        after = os.fstat(fd)
        need(owner5(after) == owner5(before) and after.st_nlink == 1 and
             after.st_size == len(raw) and
             identity(after) == identity(os.stat(pin["name"], dir_fd=parent_fd,
                                                 follow_symlinks=False)),
             "same complete control descriptor/name")
        os.fsync(parent_fd)
    finally:
        if fd is not None:
            close(fd)
        close(parent_fd)
    observed, _ = private_read(PREP / pin["name"],
                              {key: pin[key] for key in ("bytes", "sha256", "gitBlob")})
    complete_files.append(observed)
    return observed


def perform():
    global phase
    need(os.path.abspath(__file__) == str(SELF) and
         sys.argv[0] == str(SELF) and sys.flags.optimize == 0 and
         sys.flags.isolated == 1 and sys.dont_write_bytecode and
         os.geteuid() == 0 and os.getegid() == 0 and
         os.uname().machine == "aarch64",
         "exact root-owned isolated -I -B installer invocation")
    pin = self_pin()
    exact_pin(BUNDLE_PIN, FILE_CAP)
    need([row["name"] for row in CONTROL_PINS] ==
         ["heart17_metadata.py", "source-packet.json"] and
         sum(row["bytes"] for row in CONTROL_PINS) == SOURCE_TOTAL,
         "two current controls exact total")
    phase = "read-only fixed transfer and preparation admission"
    result["resourcesBefore"] = admitted_resources()
    parent_fd = directory(PREP.parent)
    try:
        need(owner5(os.fstat(parent_fd)) == PARENT_OWNER, "exact observed /var/lib owner")
        no_name(parent_fd, PREP.name)
        no_name(parent_fd, OUTPUT.name)
        transfer_before = private_snapshot(TRANSFER, [SELF.name, BUNDLE_PATH.name])
        source_observed, _ = private_read(SELF, pin, transfer_before["files"][SELF.name])
        bundle_observed, bundle_raw = private_read(BUNDLE_PATH, BUNDLE_PIN,
                                                  transfer_before["files"][BUNDLE_PATH.name])
        result["installer"] = source_observed
        result["bundle"] = bundle_observed
        bundle = parse_json(bundle_raw)
        need(isinstance(bundle, dict) and set(bundle) == {"schema", "controls"} and
             bundle["schema"] == "pinkha-heart17-two-control-install-inputs-v1" and
             isinstance(bundle["controls"], list) and len(bundle["controls"]) == 2,
             "closed received two-control bundle")
        payloads = []
        for row, expected in zip(bundle["controls"], CONTROL_PINS):
            check_time()
            need(isinstance(row, dict) and set(row) ==
                 {"name", "bytes", "sha256", "gitBlob", "base64"} and
                 {key: row[key] for key in expected} == expected,
                 "exact ordered two-control rows")
            payloads.append(decoded_body(row, FILE_CAP))
        need(sum(map(len, payloads)) == SOURCE_TOTAL, "exact current decoded control total")
        result["parseOnlySourceCount"] = parse_only(payloads)
        result["installedLogicalBytes"] = SOURCE_TOTAL
        need(private_snapshot(TRANSFER, [SELF.name, BUNDLE_PATH.name]) == transfer_before,
             "unchanged complete transfer after validation")
        result["transferBefore"] = transfer_before
        need(transfer_before["allocatedBytes"] + SOURCE_TOTAL + 131072 <=
             INSTALLATION_RESERVE, "prospective transfer plus two-control allocation reserve")
        phase = "exclusive exact two-control creation"
        result["resourcesBeforeCreation"] = admitted_resources()
        no_name(parent_fd, OUTPUT.name)
        prep_owner = create_preparation(parent_fd)
        observations = []
        for expected, raw in zip(CONTROL_PINS, payloads):
            admitted_resources()
            need(owner5(os.fstat(parent_fd)) == PARENT_OWNER, "same evidence parent")
            no_name(parent_fd, OUTPUT.name)
            observations.append(write_control(expected, raw, prep_owner))
        phase = "final complete same-input and private namespace readback"
        prep_before = private_snapshot(PREP, [row["name"] for row in CONTROL_PINS])
        need(prep_before["owner"] == prep_owner, "same actual created preparation")
        for expected, first in zip(CONTROL_PINS, observations):
            again, _ = private_read(PREP / expected["name"],
                                   {key: expected[key] for key in ("bytes", "sha256", "gitBlob")},
                                   prep_before["files"][expected["name"]])
            need(again == first, "both installed controls complete final full11 readback")
        need(private_read(SELF, pin, source_observed["identity11"])[0] == source_observed and
             private_read(BUNDLE_PATH, BUNDLE_PIN, bundle_observed["identity11"])[0]
             == bundle_observed, "whole original transfer bodies retained unchanged")
        transfer_final = private_snapshot(TRANSFER, [SELF.name, BUNDLE_PATH.name])
        prep_final = private_snapshot(PREP, [row["name"] for row in CONTROL_PINS])
        need(transfer_final == transfer_before and prep_final == prep_before,
             "same complete final source and preparation namespaces")
        allocated = transfer_final["allocatedBytes"] + prep_final["allocatedBytes"]
        need(allocated <= INSTALLATION_RESERVE, "combined transfer and preparation 4MiB cap")
        need(owner5(os.fstat(parent_fd)) == PARENT_OWNER, "same final /var/lib owner")
        no_name(parent_fd, OUTPUT.name)
        result.update({
            "preparationOwner": prep_owner, "preparationMetadata11": prep_final["identity11"],
            "files": observations, "transferFinal": transfer_final,
            "preparationFinal": prep_final, "aggregateAllocatedBytes": allocated,
            "resourcesAfter": admitted_resources(), "executionNamespaceAbsent": True,
            "status": "PASS_HEART17_CONTROL_INSTALLATION_ONLY",
        })
    finally:
        close(parent_fd)


failure = None
try:
    preserve_inherited_limits()
    os.umask(0o077)
    for number in OWNERSHIP_SIGNALS:
        signal.signal(number, interrupted)
    signal.setitimer(signal.ITIMER_REAL, max(0.001, deadline - time.monotonic()))
    perform()
    check_time()
except BaseException as error:
    failure = (type(error).__name__ + ": " + str(error))[:2048]
finally:
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNERSHIP_SIGNALS)
    signal.setitimer(signal.ITIMER_REAL, 0)
    cleanup = close_all_owned()
    result["allOwnedDescriptorsClosed"] = not live_fds and not live_scanners
    result["descriptorClosureErrors"] = cleanup
    result["phase"] = phase
    result["elapsedSeconds"] = time.monotonic() - started
    result["readReservationBytes"] = read_reserved
    result["processLifetimeMaxRSSBytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    result["maxRSSIsFreshWorkerPeak"] = False
    if (failure is not None or cleanup or not result["allOwnedDescriptorsClosed"] or
            result["elapsedSeconds"] > 20.0):
        result["status"] = "FAIL_HEART17_CONTROL_INSTALLATION"
        result["error"] = failure or "owned descriptor closure or installation deadline failed"
    raw = canonical(result)
    need(len(raw) <= STDOUT_CAP, "bounded original installer stdout")
    sys.stdout.buffer.write(raw)
    sys.stdout.flush()
    # Keep termination signals blocked only while emitting this process's final result.
    signal.pthread_sigmask(signal.SIG_SETMASK, previous)
if result["status"] != "PASS_HEART17_CONTROL_INSTALLATION_ONLY":
    raise SystemExit(1)
