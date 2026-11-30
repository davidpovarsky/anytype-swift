"""Physical files for the fixed native56 owner; no import-time operations.

This component is called only by the separately pinned owner after the exact
native/Swift/cache release and initial resource admission. It neither grants
that release nor runs a process. Public inputs and test fixtures are outside its
read scope. It reads only the private staged source, named closed-command WORK
files, and exact released-cache data names referenced by those commands.
"""
import fcntl
import hashlib
import json
import math
import os
from pathlib import PurePosixPath
import re
import signal
import stat
import time

OUTPUT = "/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1"
CACHE = "/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127"
SOURCE = OUTPUT + "/source"
TEMPORARY = OUTPUT + "/temporary"
COMMANDS = ("sdk-object34", "sdk-crdt13", "any-editor6", "any-migrationnative3")
SOURCE_BYTES = 18652385
SOURCE_FILES = 1742
SOURCE_READ_ALLOWANCE = 18515062  # Original cumulative-read formula is unchanged.
OUTPUT_CAP = 640 * 1024 * 1024
CACHE_GROWTH_CAP = 512 * 1024 * 1024
RAW_CAP = 2 * 1024 * 1024
RECEIPT_CAP = 32768
READ_CHUNK = 65536
MAX_FDS = 8
MAX_COMPONENTS = 32
MAX_OBSERVATIONS = 32768
MAX_DISTINCT = 8192
MAX_RETAINED_PROOFS = 4096
SIGNALS = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC | os.O_NONBLOCK


def need(value, message):
    if not value:
        raise RuntimeError("native56 physical files: " + message)


def metadata(st):
    return [str(st.st_dev), str(st.st_ino), str(st.st_mode), str(st.st_uid),
            str(st.st_gid), str(st.st_nlink), str(st.st_size), str(st.st_blocks),
            str(st.st_atime_ns), str(st.st_mtime_ns), str(st.st_ctime_ns)]


def owner5(st):
    return metadata(st)[:5]


def canonical_identity(row):
    need(type(row) is list and len(row) == 11 and
         all(type(value) is str and value.isascii() and value.isdecimal() and
             value == str(int(value)) and len(value) <= 30 for value in row),
         "complete canonical current full11")
    return list(row)


def whole_pin(raw):
    need(type(raw) is bytes, "literal whole bytes")
    return {"gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") +
                                   b"\0" + raw).hexdigest(),
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def closed_relative(value):
    need(type(value) is str and 0 < len(value.encode("utf-8")) <= 4096 and
         not value.startswith("/") and "\\" not in value and "\0" not in value and
         all(ord(character) >= 32 and ord(character) != 127 for character in value) and
         str(PurePosixPath(value)) == value and
         all(part not in ("", ".", "..") for part in value.split("/")) and
         len(value.split("/")) <= MAX_COMPONENTS,
         "one bounded canonical relative name")
    return value


def closed_absolute(value):
    need(type(value) is str and value.startswith("/") and not value.startswith("//") and
         str(PurePosixPath(value)) == value, "one canonical absolute name")
    closed_relative(value[1:])
    return value


def ordinary_directory(st, private=False):
    need(stat.S_ISDIR(st.st_mode) and st.st_uid == st.st_gid == 0 and
         st.st_nlink >= 1 and not (stat.S_IMODE(st.st_mode) & 0o022),
         "ordinary root-owned directory without group/world write")
    if private:
        need(stat.S_IMODE(st.st_mode) == 0o700, "private owned root")


def ordinary_file(st, maximum):
    need(stat.S_ISREG(st.st_mode) and st.st_uid == st.st_gid == 0 and
         st.st_nlink == 1 and 0 <= st.st_size <= maximum and
         not (stat.S_IMODE(st.st_mode) & 0o022),
         "bounded ordinary root-owned single-link file without writable peers")


def normal(row):
    return (type(row) is dict and row.get("exitCode") == 0 and
            row.get("stopReason") is None and row.get("processGroupAbsent") is True and
            row.get("forcedCleanup") is False and row.get("signals") == [] and
            row.get("cleanupErrors") == [] and not row.get("originalError") and
            not row.get("retentionError"))


class Native56OwnedBuildFiles:
    """Borrow exact output/source/cache FDs; own and close only child FDs.

    The parent keeps the absolute-path anchors and original release qualification.
    checkpoint must verify those anchors and the live resource/source-stage state.
    Each command becomes readable only after its same original f9 group closed.
    """

    def __init__(self, output_fd, source_fd, cache_fd, identities, source_rows,
                 cache_allocated_before, deadline, checkpoint):
        need(type(identities) is dict and set(identities) == {"output", "source", "cache"} and
             all(type(fd) is int and fd >= 3 for fd in (output_fd, source_fd, cache_fd)) and
             len({output_fd, source_fd, cache_fd}) == 3 and callable(checkpoint) and
             type(deadline) in (int, float) and math.isfinite(deadline) and
             time.monotonic() < deadline,
             "three actual borrowed anchors and inherited finite owner deadline")
        need(type(cache_allocated_before) is int and cache_allocated_before >= 0,
             "actual released-cache allocation from the original owner census")
        need(type(source_rows) is dict and len(source_rows) == SOURCE_FILES,
             "the exact complete staged source map")
        self.roots = {"output": output_fd, "source": source_fd, "cache": cache_fd}
        self.borrowed = frozenset(self.roots.values())
        self.identities = {}
        for name, fd in self.roots.items():
            st = os.fstat(fd)
            ordinary_directory(st, private=name != "cache")
            expected = canonical_identity(identities[name])
            flags = fcntl.fcntl(fd, fcntl.F_GETFL)
            need(metadata(st) == expected and not os.get_inheritable(fd) and
                 flags & os.O_DIRECTORY and flags & os.O_NOFOLLOW and flags & os.O_NOATIME and
                 (flags & os.O_ACCMODE) == os.O_RDONLY,
                 "actual no-follow/no-atime borrowed directory full11")
            self.identities[name] = expected
        need(os.fstat(output_fd).st_dev == os.fstat(cache_fd).st_dev ==
             os.fstat(source_fd).st_dev, "owned source and released cache stay on DEV")
        rows = {}
        for path, row in source_rows.items():
            closed_relative(path)
            need(type(row) is dict and type(row.get("bytes")) is int and
                 0 <= row["bytes"] <= RAW_CAP and
                 type(row.get("sha256")) is str and
                 re.fullmatch("[0-9a-f]{64}", row["sha256"]) is not None,
                 "exact bounded staged source bytes and SHA256")
            rows[path] = {"bytes": row["bytes"], "sha256": row["sha256"]}
        need(sum(row["bytes"] for row in rows.values()) == SOURCE_BYTES,
             "complete exact 18,652,385-byte source graph")
        self.source_rows = rows
        self.deadline, self.checkpoint = deadline, checkpoint
        self.read_budget = 4 * (OUTPUT_CAP + CACHE_GROWTH_CAP + cache_allocated_before + SOURCE_READ_ALLOWANCE)
        self.requested_bytes = self.returned_bytes = self.read_calls = 0
        self.opened, self.commands, self.observations = [], {}, []
        self.artifacts, self.proofs, self.source_observations, self.policy_receipts = {}, {}, {}, {}
        self.operation_count = self.peak_fds = 0
        self.closed = False
        self.failed = False
        self.unregistered = None
        self.uncertain_fds = [None] * MAX_FDS
        self.close_errors = []
        self.tick()

    def tick(self):
        need(not self.closed and not self.failed and time.monotonic() < self.deadline,
             "live original owner deadline and no sticky custody failure")
        need(self.checkpoint() is None, "owner checkpoint returns None")
        for name, fd in self.roots.items():
            st = os.fstat(fd)
            ordinary_directory(st, private=name != "cache")
            need(owner5(st) == self.identities[name][:5],
                 "same borrowed output/source/released-cache physical owner")
        need(len(self.opened) <= MAX_FDS and
             self.requested_bytes <= self.read_budget and
             self.operation_count <= MAX_OBSERVATIONS,
             "finite file, operation and prospective whole-read budgets")

    def acquire(self, operation):
        self.tick()
        need(self.unregistered is None and len(self.opened) < MAX_FDS,
             "prospective owned descriptor bound and empty emergency slot")
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
        try:
            try:
                fd = operation()
                # The field already exists. Store custody before validation,
                # list registration or any later allocation can fail.
                self.unregistered = fd
                need(type(fd) is int and fd >= 3 and fd not in self.borrowed and
                     fd not in self.opened and fd not in self.uncertain_fds,
                     "new owned descriptor")
                self.opened.append(fd)
                self.peak_fds = max(self.peak_fds, len(self.opened))
                self.unregistered = None
                return fd
            except BaseException:
                self.failed = True
                fd = self.unregistered
                if (type(fd) is int and fd >= 3 and fd not in self.borrowed and
                        fd not in self.uncertain_fds):
                    try:
                        self.close_fd(fd)
                    except BaseException:
                        # close_fd preserves the same entry and a preallocated
                        # uncertain slot. No second close is permitted.
                        pass
                raise
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def close_fd(self, fd):
        need(type(fd) is int and fd >= 3 and fd not in self.borrowed and
             (fd in self.opened or fd == self.unregistered) and
             fd not in self.uncertain_fds,
             "close one owned child FD with no previous uncertain close")
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
        try:
            slot = self.uncertain_fds.index(None)
            # Mark before os.close; the fixed slot survives syscall errors,
            # diagnostic-allocation failures and uncertain post-close custody.
            self.uncertain_fds[slot] = fd
            try:
                os.close(fd)
                if fd in self.opened:
                    self.opened.remove(fd)
                if self.unregistered == fd:
                    self.unregistered = None
                self.uncertain_fds[slot] = None
            except BaseException as error:
                self.failed = True
                self.close_errors.append({"fd": fd, "type": type(error).__name__,
                                          "message": str(error)[:1024]})
                raise
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def parent(self, root_name, relative):
        closed_relative(relative)
        need(root_name in self.roots, "fixed borrowed root")
        pieces = relative.split("/")
        fd = self.roots[root_name]
        lineage = []
        try:
            current = ""
            for name in pieces[:-1]:
                self.tick()
                current = name if not current else current + "/" + name
                before = os.stat(name, dir_fd=fd, follow_symlinks=False)
                ordinary_directory(before)
                child = self.acquire(lambda name=name, fd=fd: os.open(name, DIRECTORY_FLAGS, dir_fd=fd))
                opened = os.fstat(child)
                named = os.stat(name, dir_fd=fd, follow_symlinks=False)
                need(metadata(before) == metadata(opened) == metadata(named),
                     "named-before/open/named-after physical directory full11")
                lineage.append({"relative": current, "metadata11": metadata(opened)})
                if fd not in self.borrowed:
                    self.close_fd(fd)
                fd = child
            return fd, pieces[-1], lineage
        except BaseException:
            if fd not in self.borrowed and fd in self.opened:
                self.close_fd(fd)
            raise

    def reserve_read(self, count):
        self.tick()
        need(type(count) is int and 1 <= count <= READ_CHUNK and
             self.requested_bytes + count <= self.read_budget,
             "prospective byte allowance before every read, including EOF")
        self.requested_bytes += count
        self.read_calls += 1
        return count

    def verify_work(self, work):
        self.tick()
        matches = [row for row in self.commands.values() if row["work"] == work]
        need(len(matches) == 1, "one original closed command owns the current WORK name")
        registered = matches[0]
        relative = work[len(OUTPUT) + 1:] + "/placeholder"
        parent, _leaf, _lineage = self.parent("output", relative)
        try:
            current = os.fstat(parent)
            ordinary_directory(current)
            need(metadata(current) == registered["directoryMetadata11"],
                 "named WORK root remains the exact registered closed-command full11")
        finally:
            if parent not in self.borrowed:
                self.close_fd(parent)
        self.tick()

    def require_work_lineage(self, work, lineage):
        registered = [row for row in self.commands.values() if row["work"] == work]
        relative = work[len(OUTPUT) + 1:]
        actual = [row for row in lineage if row["relative"] == relative]
        need(len(registered) == len(actual) == 1 and
             actual[0]["metadata11"] == registered[0]["directoryMetadata11"],
             "the file-open directory chain contains the exact registered WORK root")

    def locate(self, path, work=None, source=False, policy=False):
        closed_absolute(path)
        if source:
            prefix = SOURCE + "/"
            need(path.startswith(prefix) and path[len(prefix):] in self.source_rows,
                 "only an exact staged source row")
            return "source", path[len(prefix):], "staged-source"
        if policy:
            prefix = OUTPUT + "/loopback-"
            need(path.startswith(prefix) and path.endswith(".json") and
                 path[len(prefix):-5] in self.commands,
                 "only a closed command's original policy receipt")
            return "output", path[len(OUTPUT) + 1:], "owned-policy"
        need(type(work) is str and any(row["work"] == work for row in self.commands.values()),
             "WORK belongs to an original normally closed command")
        self.verify_work(work)
        if path.startswith(work + "/"):
            relative = path[len(OUTPUT) + 1:]
            tail = path[len(work) + 1:]
            closed_relative(tail)
            need(re.fullmatch(r"b[0-9]{3}/[^/]+", tail) is not None,
                 "only a named ordinary file in this actual Go WORK action directory")
            return "output", relative, "owned"
        prefix = CACHE + "/"
        need(path.startswith(prefix) and
             re.fullmatch(r"[0-9a-f]{2}/[0-9a-f]{64}-d", path[len(prefix):]) is not None,
             "only an exact released native-cache data name from the current trace")
        return "cache", path[len(prefix):], "released-native-cache"

    def observe_file(self, path, maximum, *, work=None, source=False, policy=False,
                     expected=None, return_bytes=False, metadata_only=None):
        self.tick()
        need(type(maximum) is int and 0 <= maximum <= OUTPUT_CAP and
             type(return_bytes) is bool and
             (not return_bytes or maximum <= RAW_CAP),
             "finite physical-read mode and raw-memory bound")
        root_name, relative, origin = self.locate(path, work, source, policy)
        self.operation_count += 1
        self.tick()
        parent, name, lineage = self.parent(root_name, relative)
        fd = None
        try:
            if origin == "owned":
                self.require_work_lineage(work, lineage)
            before = os.stat(name, dir_fd=parent, follow_symlinks=False)
            ordinary_file(before, maximum)
            wanted = metadata(before)
            fd = self.acquire(lambda: os.open(name, FILE_FLAGS, dir_fd=parent))
            opened = os.fstat(fd)
            ordinary_file(opened, maximum)
            need(metadata(opened) == wanted and not os.get_inheritable(fd),
                 "same ordinary before/open full11")
            if metadata_only is not None:
                need(type(metadata_only) is dict and
                     metadata_only["metadata11"] == wanted and
                     metadata_only["path"] == path,
                     "current repeated observation equals the retained whole-read identity")
                result = dict(metadata_only)
                data = None
            else:
                size = before.st_size
                sha = hashlib.sha256()
                git = hashlib.sha1(b"blob " + str(size).encode("ascii") + b"\0")
                parts = [] if return_bytes else None
                remaining = size
                while remaining:
                    amount = self.reserve_read(min(READ_CHUNK, remaining))
                    chunk = os.read(fd, amount)
                    need(chunk and len(chunk) <= remaining, "whole bounded read progress")
                    self.returned_bytes += len(chunk)
                    remaining -= len(chunk)
                    sha.update(chunk)
                    git.update(chunk)
                    if parts is not None:
                        parts.append(chunk)
                self.reserve_read(1)
                need(os.read(fd, 1) == b"", "whole exact EOF")
                result = {"path": path, "bytes": size, "sha256": sha.hexdigest(),
                          "gitBlob": git.hexdigest(), "metadata11": wanted}
                data = b"".join(parts) if parts is not None else None
                if expected is not None:
                    need(type(expected) is dict and
                         all(result[key] == expected[key] for key in ("bytes", "sha256")) and
                         ("gitBlob" not in expected or result["gitBlob"] == expected["gitBlob"]),
                         "whole current bytes equal the admitted exact pin")
            after = os.fstat(fd)
            named = os.stat(name, dir_fd=parent, follow_symlinks=False)
            need(wanted == metadata(after) == metadata(named),
                 "complete before/open/after/named file full11")
            self.close_fd(fd)
            fd = None
            self.tick()
            named_parent, named_leaf, final_lineage = self.parent(root_name, relative)
            try:
                if origin == "owned":
                    self.require_work_lineage(work, final_lineage)
                final = os.stat(named_leaf, dir_fd=named_parent, follow_symlinks=False)
                need(metadata(final) == wanted and final_lineage == lineage,
                     "same complete named path and ordinary file after descriptor closure")
            finally:
                if named_parent not in self.borrowed:
                    self.close_fd(named_parent)
            if work is not None:
                self.verify_work(work)
            custody = {"origin": origin, "before": wanted, "opened": metadata(opened),
                       "after": metadata(after), "named": metadata(named),
                       "finalNamed": metadata(final), "lineage": lineage,
                       "beforeOpenAfterNamedFinalFull11Equal": True,
                       "wholeBytesReadThisObservation": metadata_only is None,
                       "noFollow": True, "noAtime": True}
            self.tick()
            return data, result, custody
        finally:
            if fd is not None and fd in self.opened:
                self.close_fd(fd)
            if parent not in self.borrowed and parent in self.opened:
                self.close_fd(parent)

    def bind_command(self, command, work, original_f9):
        self.tick()
        need(command in COMMANDS and command not in self.commands and
             len(self.commands) < len(COMMANDS) and normal(original_f9),
             "one original normal f9 completion before any WORK read")
        need(type(work) is str and
             re.fullmatch(re.escape(TEMPORARY) + r"/go-build[0-9]+", work) is not None and
             work not in {row["work"] for row in self.commands.values()},
             "one actual original global-prelude WORK per current command")
        # Inspect the WORK as a directory through the retained output anchor;
        # the placeholder leaf is never stat'ed or opened.
        parent, _leaf, lineage = self.parent("output", work[len(OUTPUT) + 1:] + "/placeholder")
        try:
            ordinary_directory(os.fstat(parent))
            self.commands[command] = {"work": work, "directoryMetadata11": metadata(os.fstat(parent)),
                                      "lineage": lineage,
                                      "originalF9": json.loads(json.dumps(original_f9))}
        finally:
            if parent not in self.borrowed:
                self.close_fd(parent)
        return None

    def read_source(self, path, maximum):
        need(type(maximum) is int and 0 < maximum <= RAW_CAP, "generated-main source read bound")
        _root, relative, _origin = self.locate(path, source=True)
        expected = self.source_rows[relative]
        need(expected["bytes"] <= maximum, "original complete source fits the requested bound")
        raw, pin, custody = self.observe_file(path, maximum, source=True,
                                             expected=expected, return_bytes=True)
        self.source_observations[path] = {"pin": pin, "custody": custody}
        return raw, {**pin, "before": custody["before"], "opened": custody["opened"],
                     "after": custody["after"], "named": custody["named"]}

    def read_generated(self, path, maximum):
        need(type(maximum) is int and 0 < maximum <= RAW_CAP,
             "whole small original generated proof bound")
        matching = [row["work"] for row in self.commands.values() if path.startswith(row["work"] + "/")]
        need(len(matching) == 1, "one closed command owns this generated proof")
        raw, pin, custody = self.observe_file(path, maximum, work=matching[0], return_bytes=True)
        old = self.proofs.get(path)
        if old is not None:
            need(old["pin"] == pin, "an already retained original generated proof never changes")
        need(old is not None or len(self.proofs) < MAX_RETAINED_PROOFS,
             "prospective retained proof count")
        self.proofs[path] = {"pin": pin, "custody": custody, "work": matching[0],
                             "preserved": False if old is None else old["preserved"]}
        return raw, dict(pin)

    def keep_generated(self, path, raw, pin):
        self.tick()
        need(path in self.proofs and type(raw) is bytes and len(raw) <= RAW_CAP,
             "only an actually read original generated proof")
        actual = self.proofs[path]
        need(pin == actual["pin"] and whole_pin(raw) ==
             {key: pin[key] for key in ("gitBlob", "bytes", "sha256")},
             "caller retains the same exact original bytes, not a substitute")
        actual["preserved"] = True
        return {**dict(pin), "preservedOriginalOwnedWork": True,
                "retention": "UNCHANGED_ORIGINAL_WORK_FILE_FINAL_RECHECK_REQUIRED"}

    def artifact(self, path, work):
        self.tick()
        _root, _relative, origin = self.locate(path, work)
        old = self.artifacts.get(path)
        need(old is not None or len(self.artifacts) < MAX_DISTINCT,
             "prospective distinct actual archive/binary count")
        _raw, pin, custody = self.observe_file(path, OUTPUT_CAP, work=work,
                                                metadata_only=None if old is None else old["pin"])
        if old is not None:
            need(pin == old["pin"], "repeated actual archive/binary stays whole-byte pinned")
        self.artifacts[path] = {"pin": pin, "custody": custody, "work": work}
        return {"logicalPath": path, "origin": origin, **dict(pin),
                "currentByteAndMetadataQualified": True,
                "wholeBytePinEstablishedBeforeMetadataReuse": True,
                "custody": custody}

    def read_policy_receipt(self, command):
        need(command in self.commands, "policy receipt belongs to an original closed command")
        path = OUTPUT + "/loopback-" + command + ".json"
        raw, pin, custody = self.observe_file(path, RECEIPT_CAP, policy=True, return_bytes=True)
        need(path not in self.policy_receipts, "one original policy receipt acquisition")
        self.policy_receipts[path] = {"pin": pin, "custody": custody}
        return raw, {key: pin[key] for key in ("gitBlob", "bytes", "sha256")}, custody

    def audit_retained(self):
        """Fresh whole checks of retained originals after all owned commands close."""
        self.tick()
        count = 0
        for path, row in self.proofs.items():
            need(row["preserved"], "every original generated proof was explicitly retained")
            _raw, pin, _custody = self.observe_file(
                path, RAW_CAP, work=row["work"], expected=row["pin"])
            need(pin == row["pin"], "final whole generated proof and complete full11 unchanged")
            count += 1
        for path, row in self.artifacts.items():
            _raw, pin, _custody = self.observe_file(
                path, OUTPUT_CAP, work=row["work"], expected=row["pin"])
            need(pin == row["pin"], "final whole archive/binary and complete full11 unchanged")
            count += 1
        for path, row in self.policy_receipts.items():
            _raw, pin, _custody = self.observe_file(
                path, RECEIPT_CAP, policy=True, expected=row["pin"])
            need(pin == row["pin"], "final whole original policy receipt unchanged")
            count += 1
        self.tick()
        return {"schema": "pinkha-native56-owned-build-files-final-v1",
                "retainedOriginalFiles": count,
                "wholeByteAndCurrentFull11Rechecked": True,
                "generatedProofs": len(self.proofs), "archivesAndBinaries": len(self.artifacts),
                "policyReceipts": len(self.policy_receipts),
                "sourceFinalAuditOwnedBySourceCustody": True,
                "readRequestedBytes": self.requested_bytes, "readReturnedBytes": self.returned_bytes,
                "readBudgetBytes": self.read_budget, "readCalls": self.read_calls,
                "physicalObservations": self.operation_count, "peakOwnedFDs": self.peak_fds,
                "privateFixturePayloadsRead": 0, "cacheWrites": 0, "createdFiles": 0,
                "standaloneRuntimeAcceptance": False}

    def close(self):
        errors = []
        pending = list(reversed(self.opened))
        if self.unregistered is not None and self.unregistered not in pending:
            pending.append(self.unregistered)
        need(len(pending) <= MAX_FDS, "bounded final child descriptor custody")
        for fd in pending:
            if fd in self.uncertain_fds:
                continue
            try:
                self.close_fd(fd)
            except BaseException as error:
                errors.append({"type": type(error).__name__, "message": str(error)[:1024]})
        self.closed = (not self.opened and self.unregistered is None and
                       all(fd is None for fd in self.uncertain_fds) and
                       not self.close_errors)
        need(self.closed and not errors,
             "all owned build-file descriptors positively closed without uncertain retry")
        return {"allOwnedDescriptorsClosed": True, "borrowedDescriptorsClosed": False,
                "priorOperationFailed": self.failed, "uncertainDescriptors": [],
                "closeErrors": []}
