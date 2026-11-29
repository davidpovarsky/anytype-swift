#!/usr/bin/python3
"""One fixed metadata-only Go query through private read-only Heart/module views.

The f9 parent owns the process group and all runtime resource/terminal acceptance.
This file creates no child. READY is pre-exec evidence only. The parent must join
the exact request, normal Go closure, whole raw metadata and final input audits.
"""
import ctypes
import contextlib
import hashlib
import json
import os
import resource
import signal
import stat
import sys
import time

ROOT = "/var/lib/pinkha-n-heart-storage17-20261129-metadata1"
SOURCE = "/root/go/pkg/mod"
VIEW = ROOT + "/module-cache-view"
HEART_VIEW = ROOT + "/heart-source-view"
SELF = ROOT + "/heart_metadata_view.py"
GO = "/mnt/development/toolchains/go1.27.4/go/bin/go"
OVERLAY = ROOT + "/overlay.json"
OVERLAY_SOURCE = ROOT + "/overlay-sources"
ARGV = (GO, "list", "-json", "-deps", "-test", "-mod=readonly",
        "-overlay=" + OVERLAY, "./space/spacecore/storage/anystorage")
RECEIPT = "readonly-view-receipt.json"
SOURCE_IDENTITY = (2049, 529231, 16877, 0, 0)
WRAPPER_SECONDS = 10.0
RECEIPT_CAP = 16 * 1024
MOUNTINFO_CAP = 1024 * 1024
CLONE_NEWNS = 0x00020000
MS_RDONLY, MS_NOSUID, MS_NODEV, MS_NOEXEC = 1, 2, 4, 8
MS_REMOUNT, MS_NOATIME, MS_BIND, MS_REC = 32, 1024, 4096, 16384
MS_PRIVATE = 1 << 18
REQUIRED_OPTIONS = frozenset(("ro", "nosuid", "nodev", "noexec", "noatime"))
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME
started = time.monotonic()
deadline = started + WRAPPER_SECONDS
root_fd = None
go_fd = None
live_fds = {}
live_scanners = {}
receipt_created = False
receipt_durable = False
stage = "initial"
record = {
    "schema": "pinkha-heart17-metadata-readonly-views-v1",
    "root": ROOT, "source": SOURCE, "view": VIEW,
    "cwd": HEART_VIEW, "argv": list(ARGV),
    "wrapperDeadlineSeconds": WRAPPER_SECONDS,
    "receiptMaximumBytes": RECEIPT_CAP,
    "goExecutionClaim": False,
    "parentNamespaceUnchangedClaim": False,
    "parentNamespaceVerification": "required independently by caller after group closure",
    "networkNamespaceClaim": False,
}

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

need = require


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


def guard():
    if time.monotonic() >= deadline:
        raise TimeoutError("read-only module wrapper deadline")

def alarm_handler(_signum, _frame):
    raise TimeoutError("read-only module wrapper alarm")

def identity(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid)

def directory_details(st):
    return {
        "device": st.st_dev, "inode": st.st_ino, "mode": st.st_mode,
        "uid": st.st_uid, "gid": st.st_gid, "nlink": st.st_nlink,
        "size": st.st_size, "blocks": st.st_blocks,
        "atimeNS": st.st_atime_ns, "mtimeNS": st.st_mtime_ns,
        "ctimeNS": st.st_ctime_ns,
    }

def open_directory(path):
    guard()
    require(path.startswith("/") and path != "/" and
            all(part not in ("", ".", "..") for part in path[1:].split("/")),
            "fixed absolute physical directory")
    fd = open_owned("/", DIRECTORY_FLAGS)
    try:
        for part in path[1:].split("/"):
            guard()
            next_fd = open_owned(part, DIRECTORY_FLAGS, dir_fd=fd)
            close_owned(fd)
            fd = next_fd
        require(stat.S_ISDIR(os.fstat(fd).st_mode), "directory descriptor")
        return fd
    except BaseException:
        close_owned(fd)
        raise

def keep_directory(path, private=False):
    fd = open_directory(path)
    st = os.fstat(fd)
    if private:
        require(st.st_uid == os.geteuid() and not (stat.S_IMODE(st.st_mode) & 0o077),
                "private current-owner directory: " + path)
    return fd, st

def same_path_directory(path, wanted):
    fd = open_directory(path)
    try:
        current = os.fstat(fd)
        require(identity(current) == wanted, "fixed directory identity: " + path)
        return current
    finally:
        close_owned(fd)

def namespace():
    guard()
    # This is the current process's procfs namespace handle, not a user path.
    fd = open_owned("/proc/%d/ns/mnt" % os.getpid(), os.O_RDONLY | os.O_CLOEXEC)
    try:
        st = os.fstat(fd)
        return {"device": st.st_dev, "inode": st.st_ino}
    finally:
        close_owned(fd)

def unescape_mount_field(value):
    # mountinfo escapes these four bytes. No path lookup or readlink occurs.
    for escaped, plain in (("\\040", " "), ("\\011", "\t"),
                           ("\\012", "\n"), ("\\134", "\\")):
        value = value.replace(escaped, plain)
    return value

def mountinfo():
    guard()
    fd = open_owned("/proc/%d/mountinfo" % os.getpid(),
                 os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        chunks, total = [], 0
        while True:
            guard()
            data = os.read(fd, min(65536, MOUNTINFO_CAP + 1 - total))
            if not data:
                break
            chunks.append(data)
            total += len(data)
            require(total <= MOUNTINFO_CAP, "bounded mountinfo")
        text = b"".join(chunks).decode("utf-8", "strict")
    finally:
        close_owned(fd)
    result = []
    for line in text.splitlines():
        guard()
        fields = line.split(" ")
        require(fields.count("-") == 1, "mountinfo separator")
        separator = fields.index("-")
        require(separator >= 6 and len(fields) == separator + 4, "mountinfo fields")
        result.append({
            "mountID": int(fields[0]), "parentID": int(fields[1]),
            "majorMinor": fields[2],
            "root": unescape_mount_field(fields[3]),
            "mountPoint": unescape_mount_field(fields[4]),
            "options": sorted(fields[5].split(",")),
            "optionalFields": fields[6:separator],
            "fileSystemType": fields[separator + 1],
            "mountSource": unescape_mount_field(fields[separator + 2]),
            "superOptions": sorted(fields[separator + 3].split(",")),
            "raw": line,
        })
    return result

def below(path, parent):
    return path == parent or path.startswith(parent.rstrip("/") + "/")

def containing_mount(rows, path):
    candidates = [row for row in rows if below(path, row["mountPoint"])]
    require(bool(candidates), "containing physical mount")
    return max(candidates, key=lambda row: len(row["mountPoint"]))

def write_receipt(status):
    global receipt_created, receipt_durable
    guard()
    require(root_fd is not None and not receipt_created, "one owned receipt")
    record["status"] = status
    record["stage"] = stage
    record["wrapperElapsedSecondsBeforeReceipt"] = time.monotonic() - started
    payload = (json.dumps(record, sort_keys=True, indent=2, ensure_ascii=True) + "\n").encode("ascii")
    require(len(payload) <= RECEIPT_CAP, "bounded receipt")
    # Mask termination across first exclusive ownership acquisition. The caller
    # still owns whole-group deadlines and preserves any incomplete receipt.
    masked = {signal.SIGTERM, signal.SIGINT, signal.SIGALRM}
    previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, masked)
    fd = None
    try:
        try:
            fd = open_owned(RECEIPT, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                         os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=root_fd)
            receipt_created = True
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous_mask)
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and
                before.st_uid == os.geteuid() and stat.S_IMODE(before.st_mode) == 0o600,
                "private single-link receipt")
        view = memoryview(payload)
        while view:
            guard()
            count = os.write(fd, view)
            require(count > 0, "receipt progress")
            view = view[count:]
        guard()
        os.fsync(fd)
        after = os.fstat(fd)
        require(identity(after) == identity(before) and after.st_nlink == 1 and
                after.st_size == len(payload), "complete same receipt descriptor")
        guard()
        os.fsync(root_fd)
        receipt_durable = True
    finally:
        if fd is not None:
            close_owned(fd)

def syscall_ok(result, name):
    if result != 0:
        code = ctypes.get_errno()
        raise OSError(code, name + ": " + os.strerror(code))

def unique_object(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, "unique JSON keys")
        value[key] = item
    return value


def read_regular(path, expected, limit, retain=False):
    guard()
    require(isinstance(path, str) and path.startswith("/") and
            all(part not in ("", ".", "..") for part in path[1:].split("/")),
            "physical absolute input file")
    require(isinstance(expected, dict) and
            type(expected.get("bytes")) is int and 0 <= expected["bytes"] <= limit and
            isinstance(expected.get("sha256"), str) and len(expected["sha256"]) == 64,
            "closed exact byte pin")
    parent, name = path.rsplit("/", 1)
    directory = open_directory(parent)
    fd = None
    try:
        before_name = os.stat(name, dir_fd=directory, follow_symlinks=False)
        require(stat.S_ISREG(before_name.st_mode) and before_name.st_nlink == 1 and
                before_name.st_size == expected["bytes"], "regular exact-size input")
        fd = open_owned(name, FILE_FLAGS, dir_fd=directory)
        before = os.fstat(fd)
        require(directory_details(before) == directory_details(before_name),
                "same before/open input")
        digest, total, parts = hashlib.sha256(), 0, []
        while total <= expected["bytes"]:
            guard()
            part = os.read(fd, min(65536, expected["bytes"] + 1 - total))
            if not part:
                break
            total += len(part)
            require(total <= expected["bytes"], "bounded input read")
            digest.update(part)
            if retain:
                parts.append(part)
        require(total == expected["bytes"] and digest.hexdigest() == expected["sha256"],
                "whole exact input bytes")
        after = os.fstat(fd)
        final = os.stat(name, dir_fd=directory, follow_symlinks=False)
        require(directory_details(before) == directory_details(after) ==
                directory_details(final), "complete stable input metadata")
        if "identity11" in expected:
            details = directory_details(before)
            require([str(details[key]) for key in
                     ("device", "inode", "mode", "uid", "gid", "nlink", "size", "blocks",
                      "atimeNS", "mtimeNS", "ctimeNS")] == expected["identity11"],
                    "same full11 parent input admission")
        return {"path": path, "bytes": total, "sha256": digest.hexdigest(),
                "metadata": directory_details(before)}, b"".join(parts) if retain else None
    finally:
        if fd is not None:
            close_owned(fd)
        close_owned(directory)


def record_wrapper_source():
    guard()
    st = os.stat("heart_metadata_view.py", dir_fd=root_fd, follow_symlinks=False)
    require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and
            st.st_uid == 0 and st.st_gid == 0 and stat.S_IMODE(st.st_mode) == 0o600 and
            0 < st.st_size <= 64 * 1024, "bounded owned wrapper source")
    directory = open_directory(ROOT)
    fd = None
    try:
        fd = open_owned("heart_metadata_view.py", FILE_FLAGS, dir_fd=directory)
        before = os.fstat(fd)
        require(directory_details(before) == directory_details(st), "same wrapper input")
        parts, size = [], 0
        while size <= st.st_size:
            guard()
            part = os.read(fd, min(65536, st.st_size + 1 - size))
            if not part:
                break
            parts.append(part)
            size += len(part)
            require(size <= st.st_size, "wrapper size")
        after = os.fstat(fd)
        named = os.stat("heart_metadata_view.py", dir_fd=directory, follow_symlinks=False)
        require(size == st.st_size and directory_details(before) ==
                directory_details(after) == directory_details(named), "whole stable wrapper")
        return {"path": SELF, "bytes": size,
                "sha256": hashlib.sha256(b"".join(parts)).hexdigest(),
                "metadata": directory_details(before)}
    finally:
        if fd is not None:
            close_owned(fd)
        close_owned(directory)


def empty_owned_view(path, expected):
    fd, before = keep_directory(path, private=True)
    require(identity(before) == tuple(expected) and before.st_uid == 0 and
            before.st_gid == 0 and stat.S_IMODE(before.st_mode) == 0o700,
            "exact owned empty view")
    with owned_entries(fd) as entries:
        require(next(entries, None) is None, "empty precreated view")
    return fd, before


def expected_bind_root(source, source_mount):
    relative = source[len(source_mount["mountPoint"].rstrip("/")):].lstrip("/")
    return source_mount["root"].rstrip("/") + "/" + relative


def verify_view(source, target, source_fd, before, owner, source_mount, ns):
    guard()
    require(namespace() == ns, "same private namespace")
    same_path_directory(source, tuple(owner))
    require(identity(os.fstat(source_fd)) == tuple(owner) and
            directory_details(os.fstat(source_fd)) == directory_details(before),
            "same complete source directory")
    view_fd = open_directory(target)
    try:
        after = os.fstat(view_fd)
        require(identity(after) == tuple(owner) and
                bool(os.fstatvfs(view_fd).f_flag & os.ST_RDONLY),
                "reopened mounted-path descriptor is exact read-only source")
    finally:
        close_owned(view_fd)
    rows = mountinfo()
    matches = [row for row in rows if row["mountPoint"] == target]
    require(len(matches) == 1, "one exact view mount")
    mounted = matches[0]
    require(REQUIRED_OPTIONS.issubset(set(mounted["options"])) and
            "rw" not in mounted["options"], "fixed read-only view options")
    require(mounted["majorMinor"] == source_mount["majorMinor"] and
            mounted["fileSystemType"] == source_mount["fileSystemType"] and
            mounted["root"] == expected_bind_root(source, source_mount),
            "exact source bind root/device/type")
    require(not any(field.startswith(("shared:", "master:", "propagate_from:"))
                    for field in mounted["optionalFields"]), "private propagation")
    require(not any(row["mountPoint"] != target and below(row["mountPoint"], target)
                    for row in rows), "no nested view mount")
    require(not any(row["mountPoint"] != source and below(row["mountPoint"], source)
                    for row in rows), "no nested source mount")
    return {"source": source, "view": target,
            "sourceBefore": directory_details(before),
            "sourceAfter": directory_details(os.fstat(source_fd)),
            "viewAfter": directory_details(after), "viewSTReadonly": True,
            "sourceContainingMountBefore": source_mount, "verifiedMount": mounted}


def bind_view(libc, source, target):
    guard()
    syscall_ok(libc.mount(source.encode("utf-8"), target.encode("utf-8"),
                         None, MS_BIND, None), "fixed private source bind")
    guard()
    flags = MS_BIND | MS_REMOUNT | MS_RDONLY | MS_NOSUID | MS_NODEV | MS_NOEXEC | MS_NOATIME
    syscall_ok(libc.mount(None, target.encode("utf-8"), None, flags, None),
               "private read-only source remount")
    return flags


def admit_go(expected):
    global go_fd
    guard()
    require(set(expected) == {"path", "bytes", "sha256", "identity11"} and
            expected["path"] == GO and expected["bytes"] == 15863091 and
            expected["sha256"] ==
            "59c65090beeda377c09007eb8fae1c6aadf0a7b551e65ee13d461092d29e8005",
            "one exact already-held Go driver")
    observed, _ = read_regular(GO, expected, 16 * 1024 * 1024)
    require([str(observed["metadata"][key]) for key in
             ("device", "inode", "mode", "uid", "gid", "nlink", "size", "blocks",
              "atimeNS", "mtimeNS", "ctimeNS")] == expected["identity11"],
            "driver joins parent's full11 byte admission")
    parent, name = GO.rsplit("/", 1)
    directory = open_directory(parent)
    try:
        go_fd = open_owned(name, FILE_FLAGS, dir_fd=directory)
        require(directory_details(os.fstat(go_fd)) == observed["metadata"] ==
                directory_details(os.stat(name, dir_fd=directory, follow_symlinks=False)),
                "same admitted driver descriptor/name")
        require(stat.S_IMODE(os.fstat(go_fd).st_mode) & 0o111 and
                os.execve in os.supports_fd, "executable descriptor-based Go")
    finally:
        close_owned(directory)
    return observed


def fixed_descriptors(driver):
    guard()
    require(resource.getrlimit(resource.RLIMIT_NOFILE) == (256, 256),
            "exact inherited descriptor bound")
    observed = set()
    for candidate in range(256):
        guard()
        try:
            os.fstat(candidate)
        except OSError as error:
            require(error.errno == 9, "only EBADF denotes an absent descriptor")
        else:
            observed.add(candidate)
    require(observed == {0, 1, 2, driver}, "only stdio and exact Go descriptor")

def main():
    global root_fd, stage
    require(len(sys.argv) == 4 and sys.argv[1] == ROOT and
            sys.argv[2].isdecimal() and 0 < int(sys.argv[2]) <= 65536 and
            len(sys.argv[3]) == 64 and
            all(char in "0123456789abcdef" for char in sys.argv[3]),
            "one fixed ROOT and exact bounded request pin")
    require(os.path.abspath(__file__) == SELF and os.getcwd() == ROOT,
            "fixed wrapper source and initial owned cwd")
    require(os.geteuid() == 0 and os.getegid() == 0, "root-owned namespace identity")
    root_fd, root_before = keep_directory(ROOT, private=True)
    require(root_before.st_uid == 0 and root_before.st_gid == 0 and
            stat.S_IMODE(root_before.st_mode) == 0o700, "exact private ROOT")
    record["wrapperSource"] = record_wrapper_source()
    request_pin = {"bytes": int(sys.argv[2]), "sha256": sys.argv[3]}
    request_observed, raw = read_regular(ROOT + "/metadata-request.json",
                                         request_pin, 65536, True)
    request = json.loads(raw, object_pairs_hook=unique_object)
    keys = {"schema", "source", "sourceOwner", "moduleSource", "moduleOwner",
            "sourceViewBefore", "moduleViewBefore", "rootOwner", "parentNamespace",
            "argv", "overlayPin", "overlaySources", "overlayDirectoryOwner",
            "goDriver", "environment"}
    require(isinstance(request, dict) and set(request) == keys and
            request["schema"] == "pinkha-heart17-fixed-metadata-request-v1",
            "closed parent request schema")
    require(request["argv"] == list(ARGV) and
            request["moduleSource"] == SOURCE and
            tuple(request["moduleOwner"]) == SOURCE_IDENTITY and
            tuple(request["rootOwner"]) == identity(root_before),
            "exact metadata action and owned source identities")
    source = request["source"]
    require(isinstance(source, str) and source.startswith(("/var/lib/", "/mnt/development/projects/")) and
            not below(source, ROOT) and not below(ROOT, source) and
            not below(source, SOURCE) and not below(SOURCE, source),
            "separate explicitly bound current Heart source")
    require(isinstance(request["sourceOwner"], list) and
            len(request["sourceOwner"]) == 5 and
            all(type(value) is int and value >= 0 for value in request["sourceOwner"]),
            "actual Heart five-field owner")
    require(dict(os.environ) == request["environment"] and
            os.environ.get("GOMODCACHE") == VIEW and
            os.environ.get("GOROOT") == "/mnt/development/toolchains/go1.27.4/go" and
            os.environ.get("GOENV") == "off" and
            os.environ.get("GOTOOLCHAIN") == "local" and
            os.environ.get("GOWORK") == "off" and
            os.environ.get("GOPROXY") == "off" and
            os.environ.get("GOSUMDB") == "off" and
            os.environ.get("GOFLAGS") == "" and
            os.environ.get("CGO_ENABLED") == "1",
            "same exact offline parent environment")
    record["request"] = request_observed
    require(isinstance(request["overlayPin"], dict) and
            set(request["overlayPin"]) == {"bytes", "sha256", "identity11"},
            "closed exact physical overlay-JSON pin")
    overlay_observed, overlay_raw = read_regular(OVERLAY, request["overlayPin"], 16384, True)
    overlay = json.loads(overlay_raw, object_pairs_hook=unique_object)
    suffix = "/space/spacecore/storage/anystorage/"
    replacements = {
        HEART_VIEW + suffix + "storageservice.go": ROOT + "/overlay-sources/storageservice.go",
        HEART_VIEW + suffix + "storageservice_orphan_wal_failure_test.go":
            ROOT + "/overlay-sources/storageservice_orphan_wal_failure_test.go",
    }
    require(overlay == {"Replace": replacements}, "exact two-file logical Go overlay")
    source_pins = request["overlaySources"]
    require(isinstance(source_pins, list) and len(source_pins) == 2 and
            [row["path"] for row in source_pins] == list(replacements.values()),
            "two ordered physical overlay inputs")
    require(all(set(pin) == {"path", "bytes", "sha256", "identity11"}
                for pin in source_pins), "closed physical overlay input pins")
    expected_bytes = [23115, 11627]
    expected_shas = [
        "17ca6d89ffa047cf20f8654cc80fcac9984e22c88c5385245c9b1956fcc4c637",
        "e7a2cd9f2ee53e00751ed091a1592c61c12584ae06bb621f8583bfc9a79a43f6"]
    overlay_inputs = []
    for number, pin in enumerate(source_pins):
        require(pin["bytes"] == expected_bytes[number] and
                pin["sha256"] == expected_shas[number], "fixed storage source overlay pin")
        observed, _ = read_regular(pin["path"], pin, 32768)
        overlay_inputs.append(observed)
    record["overlay"] = overlay_observed
    record["overlayInputs"] = overlay_inputs
    overlay_fd, overlay_before = keep_directory(OVERLAY_SOURCE, private=True)
    require(identity(overlay_before) == tuple(request["overlayDirectoryOwner"]) and
            overlay_before.st_uid == 0 and overlay_before.st_gid == 0 and
            stat.S_IMODE(overlay_before.st_mode) == 0o700,
            "exact owned overlay source directory")
    _, heart_view_before = empty_owned_view(HEART_VIEW, request["sourceViewBefore"])
    _, module_view_before = empty_owned_view(VIEW, request["moduleViewBefore"])
    require(heart_view_before.st_dev == root_before.st_dev ==
            module_view_before.st_dev, "both fresh mountpoints on owned ROOT")
    heart_fd, heart_before = keep_directory(source)
    module_fd, module_before = keep_directory(SOURCE)
    require(identity(heart_before) == tuple(request["sourceOwner"]) and
            identity(module_before) == SOURCE_IDENTITY, "actual bound source roots")
    before_mounts = mountinfo()
    for src, target in ((source, HEART_VIEW), (SOURCE, VIEW),
                        (OVERLAY_SOURCE, OVERLAY_SOURCE)):
        require(not any(row["mountPoint"] == target for row in before_mounts),
                "fresh unmounted view")
        require(not any(row["mountPoint"] != src and below(row["mountPoint"], src)
                        for row in before_mounts), "source has no nested mount")
    heart_mount = containing_mount(before_mounts, source)
    module_mount = containing_mount(before_mounts, SOURCE)
    overlay_mount = containing_mount(before_mounts, OVERLAY_SOURCE)
    original_ns = namespace()
    require(original_ns == request["parentNamespace"], "same actual f9 parent namespace")
    record["rootBefore"] = directory_details(root_before)
    record["heartViewBefore"] = directory_details(heart_view_before)
    record["moduleViewBefore"] = directory_details(module_view_before)
    record["originalNamespace"] = original_ns
    record["goDriver"] = admit_go(request["goDriver"])
    libc = ctypes.CDLL(None, use_errno=True)
    libc.unshare.argtypes, libc.unshare.restype = [ctypes.c_int], ctypes.c_int
    libc.mount.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p,
                          ctypes.c_ulong, ctypes.c_void_p]
    libc.mount.restype = ctypes.c_int
    stage = "unshare"
    guard()
    syscall_ok(libc.unshare(CLONE_NEWNS), "unshare(CLONE_NEWNS)")
    child_ns = namespace()
    require(child_ns != original_ns, "fresh mount namespace")
    record["isolatedNamespace"] = child_ns
    stage = "private-propagation"
    syscall_ok(libc.mount(None, b"/", None, MS_REC | MS_PRIVATE, None),
               "mount(MS_REC|MS_PRIVATE)")
    same_path_directory(ROOT, identity(root_before))
    same_path_directory(source, tuple(request["sourceOwner"]))
    same_path_directory(SOURCE, SOURCE_IDENTITY)
    same_path_directory(HEART_VIEW, identity(heart_view_before))
    same_path_directory(VIEW, identity(module_view_before))
    stage = "readonly-binds"
    flags = bind_view(libc, source, HEART_VIEW)
    require(bind_view(libc, SOURCE, VIEW) == flags and
            bind_view(libc, OVERLAY_SOURCE, OVERLAY_SOURCE) == flags,
            "same exact Heart/module/overlay read-only noatime policy")
    heart = verify_view(source, HEART_VIEW, heart_fd, heart_before,
                        request["sourceOwner"], heart_mount, child_ns)
    module = verify_view(SOURCE, VIEW, module_fd, module_before,
                         request["moduleOwner"], module_mount, child_ns)
    overlay_view = verify_view(OVERLAY_SOURCE, OVERLAY_SOURCE, overlay_fd,
                               overlay_before, request["overlayDirectoryOwner"],
                               overlay_mount, child_ns)
    mounted_cwd = open_directory(HEART_VIEW)
    try:
        require(identity(os.fstat(mounted_cwd)) == tuple(request["sourceOwner"]) and
                bool(os.fstatvfs(mounted_cwd).f_flag & os.ST_RDONLY),
                "new mounted Heart cwd descriptor")
        os.fchdir(mounted_cwd)
        current = open_owned(".", DIRECTORY_FLAGS)
        try:
            require(identity(os.fstat(current)) == tuple(request["sourceOwner"]) and
                    bool(os.fstatvfs(current).f_flag & os.ST_RDONLY) and
                    os.getcwd() == HEART_VIEW, "actual cwd enters final read-only mount")
        finally:
            close_owned(current)
    finally:
        close_owned(mounted_cwd)
    stage = "verified-preexec"
    record.update({
        "heart": heart, "module": module, "overlayReadOnly": overlay_view,
        "requiredMountOptions": sorted(REQUIRED_OPTIONS),
        "readonlyRemountFlags": flags, "bindFlags": MS_BIND,
        "namespaceChangedBeforeMount": True, "propagationMadePrivateRecursively": True,
        "cwdReenteredFinalMountedPath": True, "noChildBeforeExec": True,
        "noCleanupOrDeletion": True,
    })
    guard()
    write_receipt("READY_READONLY_HEART_MODULE_VIEWS_NOT_GO_EXECUTION")
    require(verify_view(source, HEART_VIEW, heart_fd, heart_before,
                        request["sourceOwner"], heart_mount, child_ns) == heart and
            verify_view(SOURCE, VIEW, module_fd, module_before,
                        request["moduleOwner"], module_mount, child_ns) == module and
            verify_view(OVERLAY_SOURCE, OVERLAY_SOURCE, overlay_fd, overlay_before,
                        request["overlayDirectoryOwner"], overlay_mount, child_ns) == overlay_view,
            "same mounted source views after durable READY")
    require(receipt_durable and directory_details(os.fstat(go_fd)) ==
            record["goDriver"]["metadata"], "same driver after durable READY")
    cleanup_errors = close_all_owned(keep=go_fd)
    require(not cleanup_errors and set(live_fds) == {go_fd} and not live_scanners,
            "all pre-exec owned handles closed except exact Go descriptor")
    root_fd = None
    fixed_descriptors(go_fd)
    guard()
    signal.setitimer(signal.ITIMER_REAL, 0)
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    os.execve(go_fd, list(ARGV), dict(os.environ))


signal.signal(signal.SIGALRM, alarm_handler)
guard()
signal.setitimer(signal.ITIMER_REAL, deadline - time.monotonic())
try:
    main()
except BaseException as exc:
    failure = {
        "status": "READONLY_HEART_METADATA_WRAPPER_FAILED", "stage": stage,
        "errorType": type(exc).__name__, "error": str(exc)[:1024],
        "receiptCreated": receipt_created, "receiptDurable": receipt_durable,
        "elapsedSeconds": time.monotonic() - started, "goExecutionClaim": False,
    }
    if root_fd is not None and not receipt_created and time.monotonic() < deadline:
        try:
            record["failure"] = failure
            write_receipt("FAIL_READONLY_HEART_MODULE_VIEWS_NOT_GO_EXECUTED")
        except BaseException as receipt_error:
            failure["receiptError"] = (type(receipt_error).__name__ + ": " + str(receipt_error))[:512]
    signal.setitimer(signal.ITIMER_REAL, 0)
    failure["cleanupErrors"] = close_all_owned()
    failure["allOwnedDescriptorsClosed"] = not live_fds and not live_scanners
    sys.stderr.write(json.dumps(failure, sort_keys=True) + "\n")
    sys.stderr.flush()
    sys.exit(1)
