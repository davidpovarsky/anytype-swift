#!/usr/bin/python3
"""One child-only private cache overlay for the fixed Native97 attempt10.

The parent owns source/origin qualification, resource accounting and each f9
process group. This wrapper preserves that PID, mounts only fixed read-only
inputs plus the owned overlay, durably attests the exact request, and execs Go.
READY is a pre-exec mount/identity record, never native or test acceptance.
"""
import ctypes
import hashlib
import json
import os
import re
import signal
import stat
import sys
import time

BASE = "/mnt/development/projects/evidence/pinkha-e-final-engine-20261127"
ROOT = BASE + "/runtime-attempt11"
BUILD = "/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt11-20261127"
PREP = "/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1"
SELF = PREP + "/readonly_go_cache_native11.py"
UNIT_SHIM = PREP + "/go_unit_exec_cache_native11_v2.py"
MODULE = "/root/go/pkg/mod"
T2 = "/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127"
CUSTODY = "/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2"
GOROOT = "/mnt/development/toolchains/go1.27.4/go"
GO = GOROOT + "/bin/go"
GO_SHA = "59c65090beeda377c09007eb8fae1c6aadf0a7b551e65ee13d461092d29e8005"
OFFLINE = "/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/rpc-core-attempt5/private/crash/offline-exec.py"
OFFLINE_SHA = "cc8e57648682fddfe497eda2b5c21147558c84ac6a707d4869df057fe23260b8"
VIEW, UPPER, WORK = BUILD + "/cache-view", BUILD + "/cache-upper", BUILD + "/cache-work"
TEMP = BUILD + "/temporary"
REQUEST_DIR, RECEIPT_DIR = ROOT + "/cache-requests", ROOT + "/cache-receipts"
MODULE_IDENTITY = (2049, 529231, 16877, 0, 0)
GOROOT_IDENTITY = (2064, 4718596, 17917, 1001, 1002)
FAILED_LOWER = "/var/lib/pinkha-e-failed-native10-plain-copy-20261129-attempt1"
FAILED_RECEIPT = PREP + "/failed-native10-plain-lower-admission.json"
FAILED_MANIFEST = PREP + "/failed-native10-plain-lower-manifest.json"
LOWER_SPECS = (
    ("failed-native10", FAILED_LOWER, None),
    ("t2", T2, (2064, 168240, 16832, 0, 0)),
    ("queue-candidate", CUSTODY + "/queue-candidate", (2064, 1055931, 16832, 0, 0)),
    ("structural-candidate", CUSTODY + "/structural/cache-upper/candidate", (2064, 964797, 16832, 0, 0)),
    ("structural-baseline", CUSTODY + "/structural/cache-upper/baseline", (2064, 964796, 16832, 0, 0)),
)
LOWER_PATHS = tuple(item[1] for item in LOWER_SPECS)
LOWER_OPTION = ":".join(LOWER_PATHS)
COMMANDS = json.loads("[{\"index\":0,\"label\":\"unit-application\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./core/application\",\"methods\":[\"TestPinkhaAccountRunRotatesSameAppAndRejectsOldBinding\",\"TestPinkhaAccountRunPendingRetirementCannotRepublish\",\"TestPinkhaAccountRunSupersessionAndClosePreserveOnlyNewestPending\",\"TestPinkhaAccountRunFailedActivationStaysRetiredUntilExplicitSuccess\",\"TestPinkhaAccountSelectionCaptureClaimsOnlyItsOriginalInvocation\",\"TestPinkhaAccountSelectionLateFailureRetiresOnlyItsOwnActivation\",\"TestPinkhaAccountRunAdmittedLeaseDrainsBeforeReplacement\",\"TestPinkhaAccountRunRejectsMalformedCancelledAndUnpublishedBindings\",\"TestPinkhaAppLeaseExcludesStopAndReleasesOnce\",\"TestPinkhaAppLeaseRejectsCancelledContextWithoutLock\",\"TestService_AccountSelect\",\"TestService_AccountStop\",\"TestService_AccountStopRemoveData\",\"TestStartFailure\"]},{\"index\":1,\"label\":\"unit-clipboard\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./core/block/editor/clipboard\",\"methods\":[\"TestPinkhaClipboard_TransportModelsDetachReservedMarks\",\"TestPinkhaClipboard_CopyDetachesFullPartialAndMultipleRanges\",\"TestPinkhaClipboard_CutUndoRedoPreservesOriginalIdentity\",\"TestPinkhaClipboard_PasteAnyStripsSuppliedAnchorsWithoutChangingSource\",\"TestPinkhaClipboard_PasteMalformedTextAndMarksUsesOriginalSanitizer\",\"TestPinkhaClipboard_PasteHTMLStripsReservedHrefKeepsOrdinaryLink\",\"TestPinkhaClipboard_CodeHTMLRoundTripPreservesLiteralText\"]},{\"index\":2,\"label\":\"unit-core\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./core\",\"methods\":[\"TestPinkhaTorahSpaceIndexWireRequestRefusesInvalidAndVersionedInput\",\"TestPinkhaTorahSpaceIndexWireRoundTripAndIncompleteProjection\",\"TestPinkhaTorahSpaceIndexWireRejectsUncorrelatedOrContradictorySnapshot\",\"TestPinkhaTorahSpaceIndexWireWithholdsAllSnapshotAfterJoinedAuthorityError\",\"TestPinkhaNativeRequestIdentityBindsScopeOperationAndExactBytes\",\"TestPinkhaNativeRunWireRefusesBeforeOriginalInvocation\",\"TestPinkhaNativeRunWireErrorNeverPublishesNativePrivateText\"]},{\"index\":3,\"label\":\"unit-indexer\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./core/indexer\",\"methods\":[\"TestPinkhaIndexerEveryTransactionFailureSettlesAcceptedTasks\",\"TestPinkhaIndexerPerTaskFailureDoesNotPoisonCommittedNeighbor\",\"TestPinkhaIndexerCanceledCallerCannotBlockTransactionWorker\"]},{\"index\":4,\"label\":\"unit-service\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./clientlibrary/service\",\"methods\":[\"TestPinkhaTorahSpaceIndexGeneratedByteBoundary\",\"TestPinkhaNativeRunOriginalGeneratedByteBoundaryRefusesBeforeInvoke\"]},{\"index\":5,\"label\":\"unit-spaceindex\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./pkg/lib/localstore/objectstore/spaceindex\",\"methods\":[\"TestPinkhaNativeMetadataHeadsAndAdmissionShareTheOriginalTransaction\",\"TestPinkhaTerminalAdmissionRequiresOriginalTombstoneAndPreservesDeletionAudit\",\"TestPinkhaCollectionBoundNeverSucceedsWithPrefix\"]},{\"index\":6,\"label\":\"unit-spaceloader\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./space/internal/components/spaceloader\",\"methods\":[\"TestPinkhaReadinessLoadedFenceDoesNotStartOrWait\",\"TestPinkhaReadinessLoadedFenceBusyAndRetirement\",\"TestPinkhaReadinessCloseDuringNativeLoading\"]},{\"index\":7,\"label\":\"compile-core-acceptance\",\"kind\":\"build\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./core\",\"binary\":\"core-acceptance.test\"},{\"index\":8,\"label\":\"compile-service-acceptance\",\"kind\":\"build\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./clientlibrary/service\",\"binary\":\"service-acceptance.test\"},{\"index\":9,\"label\":\"fullspace-prepare\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaTorahSpaceIndexActualNativeTransitions\"],\"binary\":\"core-acceptance.test\"},{\"index\":10,\"label\":\"fullspace-cold\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaTorahSpaceIndexActualColdProcess\"],\"binary\":\"core-acceptance.test\"},{\"index\":11,\"label\":\"fullspace-read-wire\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaTorahSpaceIndexActualGeneratedRPCAndByteColdSnapshot\"],\"binary\":\"service-acceptance.test\"},{\"index\":12,\"label\":\"fullspace-failed-index-wire\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaTorahCutoverGeneratedRPCAndByteRetainIndexFailure\"],\"binary\":\"service-acceptance.test\"},{\"index\":13,\"label\":\"native-run-prepare\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaNativeRunActualQueuedWriteActivationAndDrain\"],\"binary\":\"core-acceptance.test\"},{\"index\":14,\"label\":\"native-run-cold\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaNativeRunActualColdProcessRejectsPreviousBindings\"],\"binary\":\"core-acceptance.test\"},{\"index\":15,\"label\":\"native-run-byte-copy\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaNativeRunActualGeneratedBytesColdCopy\"],\"binary\":\"service-acceptance.test\"}]")
TAGS = "pinkha_loaded_account_witness,pinkha_cutover_acceptance,pinkha_torah_index_acceptance,pinkha_native_run_acceptance"
REQUEST_SCHEMA = "pinkha-native97-private-cache-request-v1"
READY_SCHEMA = "pinkha-native97-private-cache-ready-v1"
READY_STATUS = "READY_PRIVATE_READONLY_CACHE_BEFORE_GO_EXEC_NOT_NATIVE_ACCEPTANCE"
REQUEST_CAP = 64 * 1024
RECEIPT_CAP = 64 * 1024
MOUNTINFO_CAP = 1024 * 1024
WRAPPER_SECONDS = 10.0
ROOT_FLOOR, DEV_FLOOR = 2 * 1024**3, 512 * 1024**2
BUILD_CAP, EVIDENCE_CAP, SHARED_GROWTH_CAP = 800 * 1024**2, 128 * 1024**2, 64 * 1024**2
POST_ENV_KEYS = (
    "PINKHA_GO_CACHE_REQUEST", "PINKHA_GO_CACHE_REQUEST_SHA256",
    "PINKHA_GO_CACHE_READY_RECEIPT", "PINKHA_GO_CACHE_READY_BYTES",
    "PINKHA_GO_CACHE_READY_SHA256",
)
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
controls = []
receipt_created = False
receipt_durable = False
stage = "initial"
RECEIPT = None
record = {
    "schema": READY_SCHEMA, "root": ROOT, "buildRoot": BUILD,
    "wrapperDeadlineSeconds": WRAPPER_SECONDS, "receiptMaximumBytes": RECEIPT_CAP,
    "goBuildExecutionClaim": False, "testExecutionClaim": False,
    "nativeAcceptanceClaim": False, "generalFilesystemSandboxClaim": False,
    "cacheHitOrBuildFitClaim": False, "wholeSharedCacheContentClaim": False,
    "parentNamespaceUnchangedClaim": False,
    "parentNamespaceVerification": "required independently after positively closed f9 group",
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

def syscall_ok(result, name):
    if result != 0:
        code = ctypes.get_errno()
        raise OSError(code, name + ": " + os.strerror(code))


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")

def closed_absolute(value):
    return (type(value) is str and 1 < len(value) <= 4096 and value.startswith("/") and
            all(part not in ("", ".", "..") for part in value[1:].split("/")) and
            all(32 <= ord(ch) < 127 and ch not in "\\,:\t\r\n" for ch in value))

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result

def parse_control(raw):
    def no_constant(value):
        raise ValueError("non-finite JSON constant: " + value)
    return json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=unique_object,
                      parse_constant=no_constant)

def pin_shape(pin, maximum):
    require(type(pin) is dict and set(pin) == {"path", "bytes", "sha256"} and
            closed_absolute(pin["path"]) and type(pin["bytes"]) is int and
            0 < pin["bytes"] <= maximum and type(pin["sha256"]) is str and
            re.fullmatch("[0-9a-f]{64}", pin["sha256"]) is not None,
            "one bounded exact parent-admitted file pin")

def read_file(path, maximum, pin=None, private=False):
    guard()
    require(closed_absolute(path), "closed physical file path")
    parent, name = path.rsplit("/", 1)
    directory = open_directory(parent)
    fd = None
    old = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM, signal.SIGINT, signal.SIGALRM})
    try:
        try:
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME, dir_fd=directory)
            fds.append(fd)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, old)
    finally:
        os.close(directory)
    before = os.fstat(fd)
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and
            0 < before.st_size <= maximum and not (stat.S_IMODE(before.st_mode) & 0o022),
            "bounded independent regular input: " + path)
    if private:
        require(before.st_uid == os.geteuid() == 0 and stat.S_IMODE(before.st_mode) == 0o600,
                "private parent-owned control: " + path)
    if pin is not None:
        pin_shape(pin, maximum)
        require(pin["path"] == path and pin["bytes"] == before.st_size, "exact pinned path and size")
    chunks, total = [], 0
    digest = hashlib.sha256()
    while total <= before.st_size:
        guard()
        data = os.read(fd, min(262144, before.st_size + 1 - total))
        if not data:
            break
        total += len(data)
        digest.update(data)
        chunks.append(data)
    after = os.fstat(fd)
    require(total == before.st_size and directory_details(after) == directory_details(before),
            "whole stable NOATIME input: " + path)
    value = {"path": path, "bytes": total, "sha256": digest.hexdigest(), "metadata": directory_details(after)}
    if pin is not None:
        require(value["sha256"] == pin["sha256"], "exact pinned input SHA256")
    controls.append({"fd": fd, "path": path, "metadata": directory_details(after)})
    return b"".join(chunks), value, fd

def current_owner():
    guard()
    fd = os.open("/proc/%d/stat" % os.getpid(), os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        data = os.read(fd, 8193)
        require(len(data) <= 8192, "bounded current-process identity")
    finally:
        os.close(fd)
    text = data.decode("ascii", "strict")
    close = text.rfind(")")
    require(close > 0, "current process stat shape")
    fields = text[close + 2:].split()
    require(len(fields) >= 20, "complete current process stat identity")
    pid = int(text[:text.index("(")].strip())
    row = {"pid": pid, "pgid": int(fields[2]), "sid": int(fields[3]), "startTicks": int(fields[19])}
    require(row["pid"] == os.getpid() == os.getpgid(0) == os.getsid(0) ==
            row["pgid"] == row["sid"] and row["startTicks"] > 0,
            "same f9-owned process-group and session leader")
    return row

def standard_descriptors(label):
    inp, out, err = (os.fstat(i) for i in (0, 1, 2))
    require(stat.S_ISCHR(inp.st_mode) and inp.st_rdev == os.makedev(1, 3), "f9 stdin is DEVNULL")
    require(stat.S_ISREG(out.st_mode) and stat.S_ISREG(err.st_mode) and
            (out.st_dev, out.st_ino) == (err.st_dev, err.st_ino) and
            out.st_uid == err.st_uid == 0 and out.st_nlink == err.st_nlink == 1,
            "f9 stdout/stderr share one owned regular log")
    path = ROOT + "/commands/" + label + "/original.log"
    require(os.readlink("/proc/%d/fd/1" % os.getpid()) == path and
            os.readlink("/proc/%d/fd/2" % os.getpid()) == path, "exact current f9 log descriptors")
    return {"stdin": "DEVNULL", "stdoutAndStderr": path,
            "logDevice": out.st_dev, "logInode": out.st_ino,
            "additionalOriginalInputDescriptorsTransferred": False}

def file_name(command):
    return "%02d-%s.json" % (command["index"], command["label"])

def source_roles(request):
    lower_owner = tuple(request["failedCacheLower"]["rootOwner"])
    return (("module", MODULE, MODULE_IDENTITY, False),
            ("goRoot", GOROOT, GOROOT_IDENTITY, True)) + tuple(
                ("cacheLower-" + name, path, lower_owner if path == FAILED_LOWER else owner, False)
                for name, path, owner in LOWER_SPECS)

def logical_argv(command, request):
    python = request["python"]["path"]
    if command["kind"] == "unit":
        selector = "^(" + "|".join(command["methods"]) + ")$"
        return [GO, "test", "-json", "-count=1", "-timeout=540s", "-run=" + selector,
                "-vet=off", "-mod=readonly", "-p", "1", "-tags=",
                "-overlay=" + ROOT + "/source-overlay.json",
                "-exec=" + python + " -B " + UNIT_SHIM, command["package"]]
    if command["kind"] == "build":
        return [GO, "test", "-c", "-mod=readonly", "-p", "1", "-tags=" + TAGS,
                "-overlay=" + ROOT + "/source-overlay.json",
                "-o", BUILD + "/binaries/" + command["binary"], command["package"]]
    selector = "^(" + "|".join(command["methods"]) + ")$"
    return [GO, "tool", "test2json", "-t", "-p", "final-engine-" + command["label"],
            request["unshare"]["path"], "--net", "--", python, "-B", OFFLINE,
            BUILD + "/binaries/" + command["binary"],
            "-test.v", "-test.count=1", "-test.timeout=540s", "-test.run=" + selector]

def validate_environment(command, request):
    environment = dict(os.environ)
    require(len(environment) <= 256 and len(canonical(environment)) <= 128 * 1024,
            "bounded inherited environment")
    require(hashlib.sha256(canonical(environment)).hexdigest() == request["environmentSHA256"],
            "entire original parent environment hash")
    require(all(key not in environment for key in POST_ENV_KEYS), "post-READY keys are absent before activation")
    physical_source = BASE + ("/source-attempt4/source" if command["kind"] == "native" else "/source-attempt2/source")
    expected = {
        "GOMODCACHE": MODULE, "GOROOT": GOROOT, "GOCACHE": VIEW,
        "GOTMPDIR": TEMP, "TMPDIR": TEMP, "GOPROXY": "off", "GOSUMDB": "off",
        "GOTOOLCHAIN": "local", "GOENV": "off", "GOMAXPROCS": "2", "GOMEMLIMIT": "2GiB",
        "CGO_ENABLED": "1", "GOFLAGS": "", "GOEXPERIMENT": "",
        "GOWORK": physical_source + "/go.work",
        "CGO_LDFLAGS": "-L" + physical_source + "/heart/deps/libs/linux-arm64-musl",
        "PINKHA_NATIVE_RUN_PYTHON": request["python"]["path"],
        "PINKHA_NATIVE_RUN_UNSHARE": request["unshare"]["path"],
    }
    if command["kind"] == "unit":
        expected["PINKHA_UNIT_EXEC_SHA256"] = request["unitShim"]["sha256"]
        expected["PINKHA_UNIT_GO"] = GO
        expected["PINKHA_UNIT_BUILD_ROOT"] = BUILD
        expected["PINKHA_UNIT_OWNER_RECORD"] = ROOT + "/commands/" + command["label"] + "/started.json"
        expected["PINKHA_UNIT_BUILD_CWD"] = command["cwd"]
        expected["PINKHA_UNIT_TEST_SELECTOR"] = "^(" + "|".join(command["methods"]) + ")$"
        expected["PINKHA_UNIT_OFFLINE_RUNNER"] = OFFLINE
        expected["PINKHA_UNIT_PACKAGE_CWD"] = command["cwd"] + "/" + command["package"].removeprefix("./")
        expected["PINKHA_UNIT_RECEIPT_ROOT"] = ROOT + "/private/unit-executions"
    for key, value in expected.items():
        require(environment.get(key) == value, "exact original/declarative environment " + key)
    require(not environment.get("GOCACHEPROG"), "no external Go cache program")
    require(not any(k.startswith(("LD_", "DYLD_")) for k in environment),
            "no inherited dynamic-loader override")
    return environment, expected

def validate_request(request, request_path, receipt_path):
    keys = {"schema", "commandIndex", "label", "originalGoArgv", "cwd", "cwdIdentity", "environmentSHA256",
            "driver", "python", "unshare", "unitShim", "wrapperSource", "parentMountNamespace",
            "ownedDirectoryIdentities", "cacheOrigin", "failedCacheLower", "previous", "receipt", "reservation"}
    require(type(request) is dict and set(request) == keys and request["schema"] == REQUEST_SCHEMA,
            "closed Native11 request schema")
    index = request["commandIndex"]
    require(type(index) is int and 0 <= index < len(COMMANDS), "one of sixteen declared command indices")
    command = COMMANDS[index]
    require(request["label"] == command["label"] and request["cwd"] == command["cwd"],
            "fixed logical label and source cwd")
    name = file_name(command)
    require(request_path == REQUEST_DIR + "/" + name and receipt_path == RECEIPT_DIR + "/" + name,
            "fixed one-use request and READY receipt locators")
    require(type(request["cwdIdentity"]) is list and len(request["cwdIdentity"]) == 5 and
            all(type(v) is int for v in request["cwdIdentity"]), "actual parent-admitted cwd identity")
    require(type(request["environmentSHA256"]) is str and
            re.fullmatch("[0-9a-f]{64}", request["environmentSHA256"]), "entire parent environment SHA256")
    for key in ("driver", "python", "unshare"):
        pin_shape(request[key], 256 * 1024 * 1024)
    pin_shape(request["unitShim"], 64 * 1024)
    pin_shape(request["wrapperSource"], 96 * 1024)
    require(request["driver"]["path"] == GO and request["driver"]["sha256"] == GO_SHA,
            "original exact Go driver")
    require(request["python"]["path"] == sys.executable and
            re.fullmatch("[A-Za-z0-9_./+-]+", request["python"]["path"]), "same admitted Python interpreter")
    require(request["unshare"]["path"].rsplit("/", 1)[1] == "unshare", "admitted original unshare tool")
    require(request["unitShim"]["path"] == UNIT_SHIM and request["wrapperSource"]["path"] == SELF,
            "fixed explicit new wrapper and v2 unit shim")
    require(request["originalGoArgv"] == logical_argv(command, request), "complete declared logical Go argv")
    require(sum(len(arg) for arg in request["originalGoArgv"]) <= 16384, "bounded exact original argv")
    wanted_receipt = {"path": receipt_path, "schema": READY_SCHEMA, "maximumBytes": RECEIPT_CAP,
                      "postEnvironmentKeys": list(POST_ENV_KEYS)}
    require(request["receipt"] == wanted_receipt, "non-circular exact READY receipt/pin export contract")
    parent_namespace = request["parentMountNamespace"]
    require(type(parent_namespace) is dict and set(parent_namespace) == {"device", "inode"} and
            all(type(v) is int and v > 0 for v in parent_namespace.values()), "exact parent mount namespace")
    pin_shape(request["cacheOrigin"], 8 * 1024 * 1024)
    require(request["cacheOrigin"]["path"].startswith("/mnt/development/projects/evidence/"),
            "parent-qualified public cache origin receipt")
    failed = request["failedCacheLower"]
    require(type(failed) is dict and set(failed) == {"receipt", "manifest", "root", "rootOwner"},
            "closed independently admitted ordinary-copy lower and actual owner")
    lower_owner = failed["rootOwner"]
    require(failed["root"] == FAILED_LOWER and
            type(lower_owner) is list and len(lower_owner) == 5 and
            all(type(value) is int and 0 <= value < 2**63 for value in lower_owner) and
            lower_owner[0] == 2049 and lower_owner[1] > 0 and
            lower_owner[2:] == [16832, 0, 0],
            "complete qualified RootFS destination owner, no original-upper identity")
    for key, path, maximum in (("receipt", FAILED_RECEIPT, 32768),
                               ("manifest", FAILED_MANIFEST, 4 * 1024 * 1024)):
        pin_shape(failed[key], maximum)
        require(failed[key]["path"] == path, "fixed ordinary-copy lower " + key)
    limits = request["reservation"]
    require(type(limits) is dict and set(limits) == {
        "requestBytes", "receiptBytes", "evidenceAllocatedBeforeRequestBytes", "evidenceCapBytes",
        "buildCapBytes", "sharedCacheGrowthCapBytes", "rootLiveFloorBytes", "developmentLiveFloorBytes"},
        "closed parent reservation fields")
    require(limits["requestBytes"] == REQUEST_CAP and limits["receiptBytes"] == RECEIPT_CAP and
            limits["evidenceCapBytes"] == EVIDENCE_CAP and limits["buildCapBytes"] == BUILD_CAP and
            limits["sharedCacheGrowthCapBytes"] == SHARED_GROWTH_CAP and
            limits["rootLiveFloorBytes"] == ROOT_FLOOR and limits["developmentLiveFloorBytes"] == DEV_FLOOR and
            type(limits["evidenceAllocatedBeforeRequestBytes"]) is int and
            0 <= limits["evidenceAllocatedBeforeRequestBytes"] < EVIDENCE_CAP - REQUEST_CAP - RECEIPT_CAP,
            "same native limits and explicit per-request/receipt reserve")
    paths = (ROOT, BUILD, REQUEST_DIR, RECEIPT_DIR, VIEW, UPPER, WORK, TEMP, BUILD + "/binaries")
    values = request["ownedDirectoryIdentities"]
    require(type(values) is dict and set(values) == set(paths), "all and only fixed owned directory identities")
    for path, value in values.items():
        require(type(value) is list and len(value) == 5 and all(type(x) is int for x in value) and
                value[0] == 2064 and value[3] == 0 and stat.S_ISDIR(value[2]) and
                not (stat.S_IMODE(value[2]) & 0o077), "actual private fixed development directory " + path)
    return command

def previous_closed(request, command):
    previous = request["previous"]
    if command["index"] == 0:
        require(previous is None, "first command has no previous owner")
        return {"firstCommand": True, "previousOwnedGroupProbed": False}
    require(type(previous) is dict and set(previous) == {"request", "ready", "result"},
            "three exact prior normal-closure pins")
    old_command = COMMANDS[command["index"] - 1]
    name = file_name(old_command)
    expected_paths = {"request": REQUEST_DIR + "/" + name, "ready": RECEIPT_DIR + "/" + name,
                      "result": ROOT + "/commands/" + old_command["label"] + "/result.json"}
    objects, pins = {}, {}
    for key in ("request", "ready", "result"):
        pin_shape(previous[key], RECEIPT_CAP)
        require(previous[key]["path"] == expected_paths[key], "fixed immediate predecessor " + key)
        raw, actual, _ = read_file(expected_paths[key], RECEIPT_CAP, previous[key], private=True)
        objects[key], pins[key] = parse_control(raw), actual
    prior_request, ready, result = objects["request"], objects["ready"], objects["result"]
    require(prior_request["schema"] == REQUEST_SCHEMA and
            prior_request["commandIndex"] == command["index"] - 1 and
            prior_request["label"] == old_command["label"] and
            prior_request["wrapperSource"] == request["wrapperSource"] and
            prior_request["cacheOrigin"] == request["cacheOrigin"] and
            prior_request["ownedDirectoryIdentities"] == request["ownedDirectoryIdentities"],
            "same declared source/origin/owned-root sequence")
    wrapper_argv = [prior_request["python"]["path"], "-I", "-B", SELF,
                    expected_paths["request"], expected_paths["ready"]]
    require(result["argv"] == wrapper_argv and result["cwd"] == old_command["cwd"] and
            result["exitCode"] == 0 and result["processGroupAbsent"] is True and
            result["forcedCleanup"] is False and result["cleanupErrors"] == [] and
            result["signals"] == [] and result["stopReason"] is None and
            not result.get("retentionError") and not result.get("originalError"),
            "prior f9 command normally ended and positively absent before upper reuse")
    require(ready["schema"] == READY_SCHEMA and ready["status"] == READY_STATUS and
            ready["commandIndex"] == command["index"] - 1 and ready["label"] == old_command["label"] and
            ready["request"]["sha256"] == previous["request"]["sha256"] and
            ready["request"]["bytes"] == previous["request"]["bytes"] and
            ready["originalGoArgv"] == prior_request["originalGoArgv"] == logical_argv(old_command, prior_request) and
            ready["selfOwner"]["pid"] == ready["selfOwner"]["pgid"] == ready["selfOwner"]["sid"] ==
            result["pid"] == result["pgid"] and ready["execCountAtReceipt"] == 0,
            "prior READY/request/original-argv/PID correspondence")
    return {"firstCommand": False, "previousCommandIndex": old_command["index"],
            "previousLabel": old_command["label"], "inputs": pins,
            "normalPositiveAbsenceFromQualifiedF9Result": True,
            "previousOwnedGroupProbed": False}

def overlay_options(upper, work):
    return "lowerdir=" + LOWER_OPTION + ",upperdir=" + upper + ",workdir=" + work +         ",index=off,metacopy=off,redirect_dir=nofollow"

def disk_reserve(required=0):
    guard()
    root_free = os.statvfs("/")
    development_free = os.fstatvfs(root_fd)
    root_bytes = root_free.f_bavail * root_free.f_frsize
    development_bytes = development_free.f_bavail * development_free.f_frsize
    require(root_bytes > ROOT_FLOOR and development_bytes > DEV_FLOOR + required,
            "unchanged live disk floors plus bounded receipt allocation")
    return {"rootAvailableBytes": root_bytes, "developmentAvailableBytes": development_bytes,
            "additionalReceiptReserveBytes": required}

def final_control_identity_check():
    for item in controls:
        guard()
        require(directory_details(os.fstat(item["fd"])) == item["metadata"],
                "every held original/control file metadata remains exact: " + item["path"])

def write_ready():
    global receipt_created, receipt_durable
    guard()
    require(root_fd is not None and not receipt_created, "one exclusive READY receipt")
    record["status"] = READY_STATUS
    record["stage"] = stage
    record["wrapperElapsedSecondsBeforeReceipt"] = time.monotonic() - started
    record["receiptReservation"] = {"maximumBytes": RECEIPT_CAP,
                                    "parentMustRecountAfterReadbackAndGroupClosure": True}
    payload = canonical(record)
    require(len(payload) <= RECEIPT_CAP, "reserved bounded READY receipt")
    before_free = disk_reserve(RECEIPT_CAP)
    masked = {signal.SIGTERM, signal.SIGINT, signal.SIGALRM}
    old = signal.pthread_sigmask(signal.SIG_BLOCK, masked)
    fd = None
    try:
        try:
            fd = os.open(RECEIPT, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                         0o600, dir_fd=root_fd)
            receipt_created = True
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, old)
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_uid == 0 and before.st_nlink == 1 and
                stat.S_IMODE(before.st_mode) == 0o600, "private independent READY file")
        remaining = memoryview(payload)
        while remaining:
            guard()
            count = os.write(fd, remaining)
            require(count > 0, "READY write progress")
            remaining = remaining[count:]
        guard()
        os.fsync(fd)
        after = os.fstat(fd)
        require(identity(after) == identity(before) and after.st_nlink == 1 and after.st_size == len(payload),
                "same complete READY output")
        os.fsync(root_fd)
    finally:
        if fd is not None:
            os.close(fd)
    path = RECEIPT_DIR + "/" + RECEIPT
    expected = {"path": path, "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()}
    raw, pin, _ = read_file(path, RECEIPT_CAP, expected, private=True)
    require(raw == payload, "complete durable READY readback")
    disk_reserve(0)
    receipt_durable = True
    return {"path": path, "bytes": len(payload), "sha256": pin["sha256"]}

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
    require(options.get("lowerdir") == LOWER_OPTION and options.get("upperdir") == upper and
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
        initial = owned[path]["containingMountBefore"]
        require(row["fileSystemType"] == initial["fileSystemType"] and
                row["majorMinor"] == initial["majorMinor"] and
                row["mountPoint"] == initial["mountPoint"] and private_mount(row),
                "upper/work remain on the same admitted private development mount")
    return {"mount": overlay, "view": directory_details(view_stat),
            "stReadonly": False, "lowers": list(LOWER_PATHS), "upper": upper, "work": work,
            "requestedOptions": overlay_options(upper, work),
            "requiredMountOptions": sorted(CACHE_OPTIONS)}


def net_namespace():
    guard()
    fd = os.open("/proc/%d/ns/net" % os.getpid(), os.O_RDONLY | os.O_CLOEXEC)
    try:
        st = os.fstat(fd)
        return {"device": st.st_dev, "inode": st.st_ino}
    finally:
        os.close(fd)

def main():
    global root_fd, stage, RECEIPT
    require(not sys.flags.optimize and sys.flags.isolated and sys.dont_write_bytecode,
            "same isolated unoptimized no-bytecode Python entry")
    require(os.geteuid() == 0 and os.uname().nodename == "torah-social" and
            os.uname().machine == "aarch64", "same admitted Oracle root/architecture")
    require(len(sys.argv) == 3 and os.path.abspath(__file__) == SELF, "fixed wrapper/request/receipt interface")
    request_path, receipt_path = sys.argv[1:3]
    require(closed_absolute(request_path) and request_path.startswith(REQUEST_DIR + "/") and
            "/" not in request_path[len(REQUEST_DIR) + 1:] and
            closed_absolute(receipt_path) and receipt_path.startswith(RECEIPT_DIR + "/") and
            "/" not in receipt_path[len(RECEIPT_DIR) + 1:], "bounded fixed control locators")
    raw_request, request_pin, _ = read_file(request_path, REQUEST_CAP, private=True)
    request = parse_control(raw_request)
    command = validate_request(request, request_path, receipt_path)
    RECEIPT = file_name(command)
    environment, required_environment = validate_environment(command, request)
    owner = current_owner()
    stdio = standard_descriptors(command["label"])
    original_namespace = namespace()
    original_net = net_namespace()
    require(original_namespace == request["parentMountNamespace"], "exact parent mount namespace before unshare")
    require(environment["PINKHA_CUTOVER_PARENT_NET_NAMESPACE"] == "net:[%d]" % original_net["inode"],
            "original unchanged parent network namespace")
    cwd_fd, cwd_stat = keep_directory(command["cwd"])
    require(identity(cwd_stat) == tuple(request["cwdIdentity"]) and
            identity(os.stat(".", follow_symlinks=False)) == identity(cwd_stat) and
            os.getcwd() == command["cwd"], "actual original physical current working directory")
    wrapper_bytes, wrapper_pin, _ = read_file(SELF, 96 * 1024, request["wrapperSource"])
    driver_bytes, driver_pin, driver_fd = read_file(GO, 256 * 1024 * 1024, request["driver"])
    require(driver_bytes[:4] == b"\x7fELF" and os.fstat(driver_fd).st_mode & 0o111,
            "original executable ELF Go driver")
    python_bytes, python_pin, _ = read_file(request["python"]["path"], 256 * 1024 * 1024, request["python"])
    unshare_bytes, unshare_pin, _ = read_file(request["unshare"]["path"], 256 * 1024 * 1024, request["unshare"])
    shim_bytes, shim_pin, _ = read_file(UNIT_SHIM, 64 * 1024, request["unitShim"])
    offline_bytes, offline_pin, _ = read_file(OFFLINE, 64 * 1024)
    require(offline_pin["sha256"] == OFFLINE_SHA, "unchanged original network-isolation helper")
    previous = previous_closed(request, command)
    owned = {}
    for path, expected in request["ownedDirectoryIdentities"].items():
        fd, st = keep_directory(path, private=True)
        require(identity(st) == tuple(expected), "actual parent-owned output directory " + path)
        owned[path] = {"fd": fd, "identity": identity(st), "details": directory_details(st)}
        if path == RECEIPT_DIR:
            root_fd = fd
    require_absent(RECEIPT, root_fd, "one immutable command READY")
    require(len({(v["identity"][0], v["identity"][1]) for v in owned.values()}) == len(owned),
            "distinct physical owned directories")
    require_empty(owned[VIEW]["fd"], "underlying unmounted cache-view directory")
    if command["index"] == 0:
        require_empty(owned[UPPER]["fd"], "fresh first-command upper")
        require_empty(owned[WORK]["fd"], "fresh first-command work")
    initial_mounts = mountinfo()
    for path in (ROOT, BUILD):
        unmounted_exact_subtree(initial_mounts, path, "owned root before child namespace")
    for path in (UPPER, WORK):
        owned[path]["containingMountBefore"] = containing_mount(initial_mounts, path)
    admitted = []
    for name, path, expected, executable in source_roles(request):
        for output_root in (ROOT, BUILD):
            require(not below(path, output_root) and not below(output_root, path),
                    "closed read-only input and owned output disjointness")
        unmounted_exact_subtree(initial_mounts, path, "fixed physical source")
        fd, st = keep_directory(path)
        require(identity(st) == expected and not os.get_inheritable(fd),
                "exact fixed physical input owner and close-on-exec descriptor")
        admitted.append({"name": name, "path": path, "expectedIdentity": expected,
                         "executable": executable, "fd": fd,
                         "beforeDetails": directory_details(st),
                         "containingMountBefore": containing_mount(initial_mounts, path)})
    require(len({(x["expectedIdentity"][0], x["expectedIdentity"][1]) for x in admitted}) == len(admitted),
            "no aliased fixed source roots")
    require(not any((x["expectedIdentity"][0], x["expectedIdentity"][1]) ==
                    (y["identity"][0], y["identity"][1]) for x in admitted for y in owned.values()),
            "no source/output physical alias")
    record.update({
        "commandIndex": command["index"], "label": command["label"], "cwd": command["cwd"],
        "cwdIdentity": list(identity(cwd_stat)), "originalGoArgv": request["originalGoArgv"],
        "request": request_pin, "wrapperSource": wrapper_pin, "driver": driver_pin,
        "python": python_pin, "unshare": unshare_pin, "unitShim": shim_pin, "offlineHelper": offline_pin,
        "selfOwner": owner, "execCountAtReceipt": 0,
        "originalNamespace": original_namespace, "originalNetNamespace": original_net,
        "receiptPath": receipt_path, "standardDescriptors": stdio,
        "environmentBeforePostReceiptAdditionsSHA256": request["environmentSHA256"],
        "requiredEnvironment": required_environment, "postReceiptEnvironmentKeys": list(POST_ENV_KEYS),
        "previousNormalClosedCommand": previous, "parentReservation": request["reservation"],
        "parentQualifiedCacheOriginReceipt": request["cacheOrigin"],
        "parentQualifiedFailedCacheLower": request["failedCacheLower"],
        "failedCacheLowerIsReadOnlyNotMutableResume": True,
        "failedCacheContentAdmissionOwnedByParent": True,
        "failedCacheContentHashesReexecutedByWrapper": False,
        "failedNative10AcceptanceClaim": False,
        "plainCopyContentAdmissionOwnedByParent": True,
        "plainCopyContentHashesReexecutedByWrapper": False,
        "lowerPrecedence": list(LOWER_PATHS),
        "plainCopiesAreNewOriginsNotRestoredOverlayHandles": True,
        "originalCopyXattrsAppliedByThisWrapper": False,
        "ownedDirectoryIdentities": request["ownedDirectoryIdentities"],
    })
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
    require(child_namespace != original_namespace and net_namespace() == original_net,
            "new mount namespace only; original network namespace retained")
    record["isolatedNamespace"] = child_namespace
    stage = "private-propagation"
    guard()
    syscall_ok(libc.mount(None, b"/", None, MS_REC | MS_PRIVATE, None), "mount(MS_REC|MS_PRIVATE)")
    for path, value in owned.items():
        same_path_directory(path, value["identity"])
    for item in admitted:
        guard()
        path = item["path"]
        same_path_directory(path, item["expectedIdentity"])
        stage = "self-bind-" + item["name"]
        syscall_ok(libc.mount(path.encode("ascii"), path.encode("ascii"), None, MS_BIND, None),
                   "private exact source self-bind")
        flags = MS_BIND | MS_REMOUNT | MS_RDONLY | MS_NOSUID | MS_NODEV | MS_NOATIME
        if not item["executable"]:
            flags |= MS_NOEXEC
        stage = "readonly-remount-" + item["name"]
        guard()
        syscall_ok(libc.mount(None, path.encode("ascii"), None, flags, None), "role-specific readonly remount")
    verified_sources = verify_source_mounts(admitted, child_namespace, mountinfo())
    for path in (VIEW, UPPER, WORK):
        same_path_directory(path, owned[path]["identity"])
    require_empty(owned[VIEW]["fd"], "still-empty underlying cache view")
    if command["index"] == 0:
        require_empty(owned[UPPER]["fd"], "still-fresh first upper")
        require_empty(owned[WORK]["fd"], "still-fresh first work")
    stage = "cache-overlay"
    data = overlay_options(UPPER, WORK).encode("ascii")
    require(len(data) <= 4096, "closed bounded exact overlay options")
    guard()
    syscall_ok(libc.mount(b"overlay", VIEW.encode("ascii"), b"overlay",
                         MS_NOSUID | MS_NODEV | MS_NOEXEC | MS_NOATIME,
                         ctypes.c_char_p(data)), "private exact ordered cache overlay")
    rows = mountinfo()
    verified_sources = verify_source_mounts(admitted, child_namespace, rows)
    verified_cache = verify_overlay(UPPER, WORK, owned, rows)
    stage = "verified-before-ready"
    record.update({
        "verifiedReadOnlySources": verified_sources, "verifiedCacheOverlay": verified_cache,
        "namespaceChangedBeforeMount": True, "propagationMadePrivateRecursively": True,
        "canonicalModulePathPreserved": True, "canonicalGoRootPathPreserved": True,
        "sharedT2CacheReadOnly": True, "sourceRootMetadataUnchangedBeforeExec": True,
        "upperReuseRequiresImmediatePriorPositiveGroupClosure": True,
        "firstCommandUpperAndWorkEmpty": command["index"] == 0,
        "overlaySpecialEntryScope": [UPPER, WORK],
        "overlaySpecialEntryPolicy": "Only kernel overlay whiteout/opaque/work entries in these two owned roles; parent counts all allocation and retains partial failure.",
        "privateUpperChargedToUnchangedBuildCapBytes": BUILD_CAP,
        "sharedCacheGrowthCapUnchangedBytes": SHARED_GROWTH_CAP,
        "originalSourceDescriptorsClosedBeforeExec": True,
        "noChildBeforeSoleExec": True, "noCleanupDeletionOrFallback": True,
        "parentMustPostReadbackRecountAndVerifyInputsAfterPositiveGroupClosure": True,
    })
    final_control_identity_check()
    ready_pin = write_ready()
    guard()
    after_rows = mountinfo()
    require(verify_source_mounts(admitted, child_namespace, after_rows) == verified_sources and
            verify_overlay(UPPER, WORK, owned, after_rows) == verified_cache,
            "same exact read-only inputs and overlay after durable READY")
    require(current_owner() == owner and net_namespace() == original_net and
            os.getcwd() == command["cwd"] and namespace() == child_namespace,
            "same live owner/mount/network/cwd through handoff")
    final_control_identity_check()
    require(hashlib.sha256(canonical(dict(os.environ))).hexdigest() == request["environmentSHA256"],
            "entire original environment still exact at handoff")
    require(receipt_durable, "durable READY before sole Go exec")
    require(directory_details(os.stat(GO, follow_symlinks=False)) == driver_pin["metadata"],
            "same pinned Go pathname on the admitted read-only noatime GOROOT bind")
    environment.update({
        POST_ENV_KEYS[0]: request_path, POST_ENV_KEYS[1]: request_pin["sha256"],
        POST_ENV_KEYS[2]: receipt_path, POST_ENV_KEYS[3]: str(ready_pin["bytes"]),
        POST_ENV_KEYS[4]: ready_pin["sha256"],
    })
    require(set(environment) - set(os.environ) == set(POST_ENV_KEYS), "only five declared post-READY environment additions")
    disk_reserve(0)
    guard()
    for fd in reversed(fds):
        os.close(fd)
    fds.clear()
    root_fd = None
    # Resolve Go through the newly verified RO/noatime canonical GOROOT bind,
    # never through an original-mount descriptor. The sole exec preserves
    # this f9 leader PID/startTicks and the exact logical argv.
    signal.setitimer(signal.ITIMER_REAL, 0)
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    os.execve(GO, request["originalGoArgv"], environment)

signal.signal(signal.SIGALRM, alarm_handler)
guard()
signal.setitimer(signal.ITIMER_REAL, deadline - time.monotonic())
try:
    main()
except BaseException as exc:
    signal.setitimer(signal.ITIMER_REAL, 0)
    for fd in reversed(fds):
        try:
            os.close(fd)
        except OSError:
            pass
    failure = {"schema": READY_SCHEMA, "status": "FAIL_PRIVATE_CACHE_WRAPPER",
               "stage": stage, "errorType": type(exc).__name__, "error": str(exc)[:1536],
               "receiptCreated": receipt_created, "receiptDurable": receipt_durable,
               "elapsedSeconds": time.monotonic() - started,
               "goExecSucceededClaim": False, "nativeAcceptanceClaim": False,
               "cleanupOrInputMutationAttempted": False}
    sys.stderr.write(json.dumps(failure, sort_keys=True, separators=(",", ":")) + "\n")
    sys.stderr.flush()
    sys.exit(78)
