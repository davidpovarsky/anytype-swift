#!/usr/bin/python3
"""Mount fixed read-only dependencies and one private cache overlay, then exec.

No process-group owner is introduced. The parent's existing f9 owner admits
all source/tool inputs, controls resource/output limits, and proves shutdown.
READY means only that the pre-exec mount boundary passed. It is not a Go build,
test, cache-content, current-account, or native acceptance result.
"""
import ctypes
import hashlib
import json
import os
import signal
import stat
import sys
import time

ROOT = "/var/lib/pinkha-w1-structural-component-20261128-attempt1"
RUNROOT = "/run/pinkha-w1-structural-component-20261128-attempt1"
MODULE = "/root/go/pkg/mod"
LOWER = "/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127"
RETAINED = "/run/pinkha-w1-files-queue-component-20261128-attempt1/cache-upper/candidate"
LOWER_STACK = RETAINED + ":" + LOWER
GOROOT = "/mnt/development/toolchains/go1.27.4/go"
GO = GOROOT + "/bin/go"
VIEW = ROOT + "/cache-view"
TEMP = RUNROOT + "/work"
WRAPPER_NAME = "structural_build_readonly.py"
SELF = ROOT + "/" + WRAPPER_NAME
MODULE_IDENTITY = (2049, 529231, 16877, 0, 0)
LOWER_IDENTITY = (2064, 168240, 16832, 0, 0)
RETAINED_IDENTITY = (28, 2997207, 16832, 0, 0)
# Exact directory identity from the parent's bounded source-closure observation.
# Its setgid, non-root owner is preserved; the self-bind does not chmod/chown it.
GOROOT_IDENTITY = (2064, 4718596, 17917, 1001, 1002)
ROOT_DEVICE = 2049
RUN_DEVICE = 28
PHASES = frozenset(("baseline", "candidate"))
WRAPPER_SECONDS = 10.0
RECEIPT_CAP = 32 * 1024
MOUNTINFO_CAP = 1024 * 1024
CLONE_NEWNS = 0x00020000
MS_RDONLY, MS_NOSUID, MS_NODEV, MS_NOEXEC = 1, 2, 4, 8
MS_REMOUNT, MS_NOATIME, MS_BIND, MS_REC = 32, 1024, 4096, 16384
MS_PRIVATE = 1 << 18
READONLY_OPTIONS = frozenset(("ro", "nosuid", "nodev", "noatime"))
CACHE_OPTIONS = frozenset(("rw", "nosuid", "nodev", "noexec", "noatime"))
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME

started = time.monotonic()
deadline = started + WRAPPER_SECONDS
root_fd = None
fds = []
receipt_created = False
receipt_durable = False
stage = "initial"
RECEIPT = None
record = {
    "schema": "pinkha-structural-build-readonly-dependencies-overlay-v1",
    "root": ROOT, "runRoot": RUNROOT, "moduleRoot": MODULE,
    "cacheLower": LOWER, "cacheRetainedUpper": RETAINED,
    "cacheLowerLayers": [RETAINED, LOWER], "goRoot": GOROOT, "cacheView": VIEW,
    "wrapperDeadlineSeconds": WRAPPER_SECONDS,
    "receiptMaximumBytes": RECEIPT_CAP,
    "goBuildExecutionClaim": False,
    "testExecutionClaim": False,
    "parentNamespaceUnchangedClaim": False,
    "generalFilesystemSandboxClaim": False,
    "parentNamespaceVerification": "required independently after owned group closure",
}

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def guard():
    if time.monotonic() >= deadline:
        raise TimeoutError("read-only build wrapper deadline")

def alarm_handler(_signum, _frame):
    raise TimeoutError("read-only build wrapper alarm")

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
    fd = os.open("/", DIRECTORY_FLAGS)
    try:
        for part in path[1:].split("/"):
            guard()
            next_fd = os.open(part, DIRECTORY_FLAGS, dir_fd=fd)
            os.close(fd)
            fd = next_fd
        require(stat.S_ISDIR(os.fstat(fd).st_mode), "directory descriptor")
        return fd
    except BaseException:
        os.close(fd)
        raise

def keep_directory(path, private=False):
    fd = open_directory(path)
    fds.append(fd)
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
        os.close(fd)

def namespace():
    guard()
    # This is the current process's procfs namespace handle, not a user path.
    fd = os.open("/proc/%d/ns/mnt" % os.getpid(), os.O_RDONLY | os.O_CLOEXEC)
    try:
        st = os.fstat(fd)
        return {"device": st.st_dev, "inode": st.st_ino}
    finally:
        os.close(fd)

def unescape_mount_field(value):
    # mountinfo escapes these four bytes. No path lookup or readlink occurs.
    for escaped, plain in (("\\040", " "), ("\\011", "\t"),
                           ("\\012", "\n"), ("\\134", "\\")):
        value = value.replace(escaped, plain)
    return value

def mountinfo():
    guard()
    fd = os.open("/proc/%d/mountinfo" % os.getpid(),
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
        os.close(fd)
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

def record_wrapper_source():
    guard()
    fd = os.open(WRAPPER_NAME,
                 os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME,
                 dir_fd=root_fd)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and
                before.st_uid == os.geteuid() and
                not (stat.S_IMODE(before.st_mode) & 0o022) and
                0 < before.st_size <= 64 * 1024, "bounded owned wrapper source")
        parts, count = [], 0
        while count <= before.st_size:
            guard()
            part = os.read(fd, min(65536, before.st_size + 1 - count))
            if not part:
                break
            parts.append(part)
            count += len(part)
        after = os.fstat(fd)
        require(count == before.st_size and directory_details(after) == directory_details(before),
                "wrapper source exact-size stable read")
        return {"path": SELF, "bytes": count,
                "sha256": hashlib.sha256(b"".join(parts)).hexdigest(),
                "metadata": directory_details(after)}
    finally:
        os.close(fd)


def require_absent(name, directory_fd, purpose):
    guard()
    try:
        os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
    except FileNotFoundError:
        return
    raise RuntimeError(purpose + " already exists")


def require_empty(fd, purpose):
    guard()
    with os.scandir(fd) as entries:
        require(next(entries, None) is None, purpose + " must be empty")
    guard()


def unmounted_exact_subtree(rows, path, purpose):
    require(not any(below(row["mountPoint"], path) for row in rows),
            purpose + " contains an existing mount")


def private_mount(row):
    return not any(field.startswith(("shared:", "master:", "propagate_from:"))
                   for field in row["optionalFields"])


def expected_bind_root(path, source_mount):
    relative = path[len(source_mount["mountPoint"].rstrip("/")):].lstrip("/")
    return source_mount["root"].rstrip("/") + "/" + relative


def source_roles():
    require(GOROOT_IDENTITY is not None, "actual GOROOT identity must be pinned before execution")
    return (
        ("module", MODULE, MODULE_IDENTITY, False),
        ("cacheLower", LOWER, LOWER_IDENTITY, False),
        ("cacheRetainedUpper", RETAINED, RETAINED_IDENTITY, False),
        ("goRoot", GOROOT, GOROOT_IDENTITY, True),
    )


def verify_source_mounts(admitted, namespace_identity, rows):
    guard()
    require(namespace() == namespace_identity, "same isolated mount namespace")
    verified = {}
    for role in admitted:
        guard()
        path, expected = role["path"], role["expectedIdentity"]
        fd = open_directory(path)
        try:
            st = os.fstat(fd)
            require(identity(st) == expected, "same fixed read-only source: " + role["name"])
            require(bool(os.fstatvfs(fd).f_flag & os.ST_RDONLY),
                    "read-only source ST_RDONLY: " + role["name"])
            require(directory_details(st) == role["beforeDetails"],
                    "full source root metadata unchanged: " + role["name"])
        finally:
            os.close(fd)
        require(directory_details(os.fstat(role["fd"])) == role["beforeDetails"],
                "held source root metadata unchanged: " + role["name"])
        selected = [row for row in rows if row["mountPoint"] == path]
        require(len(selected) == 1, "one exact self-bind: " + role["name"])
        row = selected[0]
        required = set(READONLY_OPTIONS)
        if not role["executable"]:
            required.add("noexec")
        require(required.issubset(set(row["options"])) and "rw" not in row["options"],
                "role-specific read-only source flags: " + role["name"])
        if role["executable"]:
            require("noexec" not in row["options"], "GOROOT remains executable")
        original = role["containingMountBefore"]
        require(row["majorMinor"] == original["majorMinor"] and
                row["fileSystemType"] == original["fileSystemType"] and
                row["root"] == expected_bind_root(path, original),
                "self-bind source correspondence: " + role["name"])
        require(private_mount(row), "private self-bind propagation")
        require(not any(other["mountPoint"] != path and below(other["mountPoint"], path)
                        for other in rows), "no nested source mounts")
        verified[role["name"]] = {
            "path": path, "expectedIdentity": list(expected),
            "before": role["beforeDetails"], "after": directory_details(st),
            "stReadonly": True, "executable": role["executable"],
            "requiredOptions": sorted(required), "mount": row,
        }
    return verified


def overlay_options(upper, work):
    # Fixed owned directories, never caller-provided mount option strings.
    # Disable optional cross-layer indexing/metadata/redirect behavior. An
    # unsupported option fails closed; no retry with reduced options occurs.
    return "lowerdir=" + LOWER_STACK + ",upperdir=" + upper + ",workdir=" + work + \
        ",index=off,metacopy=off,redirect_dir=nofollow"


def verify_overlay(upper, work, owned, rows):
    guard()
    for path, entry in owned.items():
        if path != VIEW:
            same_path_directory(path, entry["identity"])
        require(identity(os.fstat(entry["fd"])) == entry["identity"],
                "same held owned directory: " + path)
        require(not os.get_inheritable(entry["fd"]), "owned directory fd is close-on-exec")
    selected = [row for row in rows if row["mountPoint"] == VIEW]
    require(len(selected) == 1, "one exact cache overlay")
    overlay = selected[0]
    require(overlay["fileSystemType"] == "overlay" and overlay["mountSource"] == "overlay" and
            overlay["root"] == "/" and CACHE_OPTIONS.issubset(set(overlay["options"])) and
            "ro" not in overlay["options"] and private_mount(overlay),
            "fixed writable private noexec cache overlay")
    require(not any(row["mountPoint"] != VIEW and below(row["mountPoint"], VIEW)
                    for row in rows), "no nested cache overlay mounts")
    options = {}
    for option in overlay["superOptions"]:
        if "=" in option:
            key, value = option.split("=", 1)
            require(key not in options, "unique overlay super option")
            options[key] = unescape_mount_field(value)
    require(options.get("lowerdir") == LOWER_STACK and options.get("upperdir") == upper and
            options.get("workdir") == work, "exact lower/upper/work in mountinfo")
    for key, expected in (("index", "off"), ("metacopy", "off"), ("redirect_dir", "nofollow")):
        # Kernel mountinfo may omit an explicitly selected default option.
        # The mount syscall received the exact full option string, also retained.
        require(key not in options or options[key] == expected,
                "overlay option does not contradict requested policy: " + key)
    view_fd = open_directory(VIEW)
    try:
        view_stat = os.fstat(view_fd)
        require(stat.S_ISDIR(view_stat.st_mode) and view_stat.st_uid == os.geteuid() and
                not (stat.S_IMODE(view_stat.st_mode) & 0o077),
                "private overlay root ownership")
        require(not (os.fstatvfs(view_fd).f_flag & os.ST_RDONLY), "writable merged cache")
        require(overlay["majorMinor"] == "%d:%d" % (os.major(view_stat.st_dev), os.minor(view_stat.st_dev)),
                "overlay descriptor matches mount device")
    finally:
        os.close(view_fd)
    for path in (upper, work):
        require(not any(below(row["mountPoint"], path) for row in rows),
                "no mount substituted in upper/work")
        row = containing_mount(rows, path)
        require(row["fileSystemType"] == "tmpfs" and private_mount(row),
                "upper/work remain on private tmpfs mount")
    return {"mount": overlay, "view": directory_details(view_stat),
            "stReadonly": False, "lower": LOWER_STACK, "lowerLayers": [RETAINED, LOWER],
            "upper": upper, "work": work,
            "requestedOptions": overlay_options(upper, work),
            "requiredMountOptions": sorted(CACHE_OPTIONS)}


def validate_environment(phase):
    expected = {
        "GOMODCACHE": MODULE, "GOROOT": GOROOT, "GOCACHE": VIEW,
        "GOTMPDIR": TEMP, "TMPDIR": TEMP,
    }
    for key, value in expected.items():
        require(os.environ.get(key) == value, "exact " + key)
    require(not os.environ.get("GOCACHEPROG"), "no external cache program")
    require(os.getcwd() == ROOT + "/" + phase, "exact phase cwd")
    return expected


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
            fd = os.open(RECEIPT, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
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
            os.close(fd)

def syscall_ok(result, name):
    if result != 0:
        code = ctypes.get_errno()
        raise OSError(code, name + ": " + os.strerror(code))


def main():
    global root_fd, stage, RECEIPT
    require(len(sys.argv) == 3 and sys.argv[1] == ROOT and sys.argv[2] in PHASES,
            "exact ROOT and one fixed phase")
    require(os.path.abspath(__file__) == SELF, "fixed build wrapper source path")
    phase = sys.argv[2]
    cwd = ROOT + "/" + phase
    upper = RUNROOT + "/cache-upper/" + phase
    work = RUNROOT + "/cache-work/" + phase
    binary = ROOT + "/binaries/" + phase + ".test"
    RECEIPT = "build-mount-" + phase + ".json"
    argv = [GO, "test", "-c", "-p=1", "-x", "-work", "-o", binary,
            "./internal/structural"]
    record.update({"phase": phase, "cwd": cwd, "argv": argv, "binary": binary,
                   "receipt": ROOT + "/" + RECEIPT, "upper": upper, "work": work,
                   "requiredEnvironment": validate_environment(phase)})
    owned = {}
    for path in (ROOT, RUNROOT, cwd, VIEW, ROOT + "/binaries", TEMP, upper, work):
        fd, st = keep_directory(path, private=True)
        owned[path] = {"fd": fd, "identity": identity(st), "details": directory_details(st)}
        if path == ROOT:
            root_fd = fd
    require_absent(RECEIPT, root_fd, "one immutable phase receipt")
    require_absent(phase + ".test", owned[ROOT + "/binaries"]["fd"], "one new phase binary")
    record["wrapperSource"] = record_wrapper_source()
    require(identity(os.stat(".", follow_symlinks=False)) == owned[cwd]["identity"],
            "phase cwd descriptor identity")
    require(len({(entry["identity"][0], entry["identity"][1]) for entry in owned.values()}) == len(owned),
            "distinct physical owned directories")
    for path in (VIEW, upper, work):
        require_empty(owned[path]["fd"], "fresh " + path)
    require(all(owned[path]["identity"][0] == ROOT_DEVICE
                for path in (ROOT, cwd, VIEW, ROOT + "/binaries")),
            "all persistent output directories are on the admitted ROOT device")
    require(owned[RUNROOT]["identity"][0] == RUN_DEVICE,
            "new RAM output is on the admitted run tmpfs device")
    require(owned[upper]["identity"][0] == owned[work]["identity"][0] ==
            owned[RUNROOT]["identity"][0] == owned[TEMP]["identity"][0],
            "upper/work and temporary output on same owned RAM filesystem")
    initial_mounts = mountinfo()
    for path in (ROOT, RUNROOT):
        unmounted_exact_subtree(initial_mounts, path, "owned root")
    require(containing_mount(initial_mounts, RUNROOT)["fileSystemType"] == "tmpfs",
            "RUNROOT is an existing tmpfs directory")
    admitted = []
    for name, path, expected, executable in source_roles():
        for owned_root in (ROOT, RUNROOT):
            require(not below(path, owned_root) and not below(owned_root, path),
                    "read-only input and owned output roots are disjoint")
        unmounted_exact_subtree(initial_mounts, path, "fixed source")
        fd, st = keep_directory(path)
        require(identity(st) == expected, "exact admitted " + name + " directory")
        require(not os.get_inheritable(fd), "source descriptor is close-on-exec")
        admitted.append({
            "name": name, "path": path, "expectedIdentity": expected,
            "executable": executable, "fd": fd,
            "beforeDetails": directory_details(st),
            "containingMountBefore": containing_mount(initial_mounts, path),
        })
    require(len({(entry["expectedIdentity"][0], entry["expectedIdentity"][1])
                 for entry in admitted}) == len(admitted), "distinct physical source roots")
    record["ownedDirectoriesBefore"] = {path: entry["details"] for path, entry in owned.items()}
    record["sourceContainingMountsBefore"] = {
        entry["name"]: entry["containingMountBefore"] for entry in admitted}
    original_namespace = namespace()
    record["originalNamespace"] = original_namespace
    libc = ctypes.CDLL(None, use_errno=True)
    libc.unshare.argtypes = [ctypes.c_int]
    libc.unshare.restype = ctypes.c_int
    libc.mount.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p,
                           ctypes.c_ulong, ctypes.c_void_p]
    libc.mount.restype = ctypes.c_int
    stage = "unshare"
    guard()
    syscall_ok(libc.unshare(CLONE_NEWNS), "unshare(CLONE_NEWNS)")
    child_namespace = namespace()
    require(child_namespace != original_namespace, "new mount namespace before any mount")
    record["isolatedNamespace"] = child_namespace
    stage = "private-propagation"
    guard()
    syscall_ok(libc.mount(None, b"/", None, MS_REC | MS_PRIVATE, None),
               "mount(MS_REC|MS_PRIVATE)")
    for path, entry in owned.items():
        same_path_directory(path, entry["identity"])
    for entry in admitted:
        guard()
        name, path = entry["name"], entry["path"]
        same_path_directory(path, entry["expectedIdentity"])
        stage = "self-bind-" + name
        syscall_ok(libc.mount(path.encode("ascii"), path.encode("ascii"), None, MS_BIND, None),
                   "private exact source self-bind: " + name)
        flags = MS_BIND | MS_REMOUNT | MS_RDONLY | MS_NOSUID | MS_NODEV | MS_NOATIME
        if not entry["executable"]:
            flags |= MS_NOEXEC
        stage = "readonly-remount-" + name
        guard()
        syscall_ok(libc.mount(None, path.encode("ascii"), None, flags, None),
                   "role-specific read-only self-bind: " + name)
    # Prove all four roots read-only BEFORE the writable overlay is requested.
    verified_sources = verify_source_mounts(admitted, child_namespace, mountinfo())
    for path in (VIEW, upper, work):
        same_path_directory(path, owned[path]["identity"])
        require_empty(owned[path]["fd"], "fresh pre-overlay " + path)
    stage = "cache-overlay"
    data = overlay_options(upper, work).encode("ascii")
    require(len(data) <= 4096, "bounded fixed overlay option data")
    guard()
    syscall_ok(libc.mount(b"overlay", VIEW.encode("ascii"), b"overlay",
                         MS_NOSUID | MS_NODEV | MS_NOEXEC | MS_NOATIME,
                         ctypes.c_char_p(data)), "private cache overlay")
    rows = mountinfo()
    verified_sources = verify_source_mounts(admitted, child_namespace, rows)
    verified_cache = verify_overlay(upper, work, owned, rows)
    stage = "verified-preexec"
    record.update({
        "verifiedReadOnlySources": verified_sources,
        "verifiedCacheOverlay": verified_cache,
        "namespaceChangedBeforeMount": True,
        "propagationMadePrivateRecursively": True,
        "canonicalModulePathPreserved": True,
        "canonicalGoRootPathPreserved": True,
        "warmCacheAliasFollowed": False,
        "sourceRootMetadataUnchangedBeforeExec": True,
        "freshPhaseUpperAndWork": True,
        "upperAndWorkFilesystem": "tmpfs",
        "overlaySpecialEntryScope": [upper, work],
        "overlaySpecialEntryPolicy": "Kernel whiteout/opaque/work metadata is allowed only in these owned overlay roles; caller must census and account for it. This is not permission for arbitrary special files in other output directories.",
        "cacheGrowthPolicy": "Copy-up, including metadata-triggered full-file copies, consumes the caller's real whole-output/RAM budget. No zero-growth or cache-hit guarantee.",
        "originalSourceDescriptorsCloseOnExec": True,
        "noChildBeforeExec": True,
        "noCleanupOrDeletion": True,
        "parentOwnsClosedRemainingEnvironment": True,
        "parentMustVerifyNamespaceAndUnchangedInputsAfterGroupClosure": True,
    })
    guard()
    write_receipt("READY_READONLY_DEPENDENCIES_PRIVATE_CACHE_NOT_GO_BUILD")
    # READY is necessary but insufficient. A failure here or at exec retains
    # READY together with a nonzero command result; the parent must reject it.
    rows_after_receipt = mountinfo()
    second_sources = verify_source_mounts(admitted, child_namespace, rows_after_receipt)
    second_cache = verify_overlay(upper, work, owned, rows_after_receipt)
    require(second_sources == verified_sources and second_cache == verified_cache,
            "same exact sources and overlay after durable receipt")
    require(receipt_durable, "durable pre-exec phase receipt")
    guard()
    # No descriptor opened on an original writable mount is transferred to Go.
    for fd in reversed(fds):
        os.close(fd)
    fds.clear()
    root_fd = None
    signal.setitimer(signal.ITIMER_REAL, 0)
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    os.execve(GO, argv, dict(os.environ))


signal.signal(signal.SIGALRM, alarm_handler)
guard()
signal.setitimer(signal.ITIMER_REAL, deadline - time.monotonic())
try:
    main()
except BaseException as exc:
    failure = {
        "status": "READONLY_BUILD_WRAPPER_FAILED",
        "stage": stage, "errorType": type(exc).__name__,
        "error": str(exc)[:1024], "receiptCreated": receipt_created,
        "receiptDurable": receipt_durable,
        "elapsedSeconds": time.monotonic() - started,
        "goBuildExecutionClaim": False, "testExecutionClaim": False,
    }
    if root_fd is not None and not receipt_created and time.monotonic() < deadline:
        try:
            record["failure"] = failure
            write_receipt("FAIL_READONLY_DEPENDENCIES_PRIVATE_CACHE_NOT_GO_EXECUTED")
        except BaseException as receipt_error:
            failure["receiptError"] = (type(receipt_error).__name__ + ": " + str(receipt_error))[:512]
    signal.setitimer(signal.ITIMER_REAL, 0)
    for fd in reversed(fds):
        try:
            os.close(fd)
        except OSError:
            pass
    # Preserve every owned directory, receipt and kernel overlay artifact.
    # No unmount, path cleanup, global mount change or fallback is attempted.
    sys.stderr.write(json.dumps(failure, sort_keys=True) + "\n")
    sys.stderr.flush()
    sys.exit(1)
