"""Current finite os/user inputs; no subprocess, writes or consumer creation.

The aggregate owns the single successful GNU5Observation before/after pair.
This reader only checks that existing pair and current physical inputs. New
reported headers are first whole-admitted after their reporting probe; their
bytes never become a retrospective statement of what that probe consumed.
"""
import base64
import copy
import fcntl
import hashlib
import json
import math
import os
import posixpath
import signal
import stat
import time

FEEDER_PIN = {"gitBlob":"71326fa243acd53e4dd8da0581ccc97291874156","bytes":120867,"sha256":"d900323c1a914c3a26c661f225e66b8f1b3febfbbeb96698a0243209f62dfa00"}
PACKET_PIN = {"gitBlob":"ef82f7002839ca84a3e958e465fb3037b477e702","bytes":37630,"sha256":"78c07f0b298d47396016087a48c14299f90d62171bdea36d55e0ac76457be6a5"}
GNU_CONSUMER_PIN = {"gitBlob":"668dd3c9423042b995710378c418afc0d50c9395","bytes":54139,"sha256":"4583aec5479a51d5f5409931b7f1d0fe3856786af99d2aade1d109a623ceffee"}
SOURCE_QUALIFICATION_PIN = {"gitBlob":"907f3efadbe88ae7e38bcc081642d959ad4bfa1f","bytes":3757,"sha256":"f6454f047ea0abe7c8b6e7bc507f62187947dd2dd21b0bd97228319b07ffd852"}
ORIGINAL_SOURCE_ROWS = json.loads("[{\"path\":\"/mnt/development/toolchains/go1.27.4/go/src/os/user/cgo_lookup_cgo.go\",\"pin\":{\"gitBlob\":\"4f78dcad23dbd9ff547a1e759a34c771e8a1b59b\",\"bytes\":3526,\"sha256\":\"9ed2800b5271dcaa260b4d335dc0b65c45c3ac7a3dc359ce69126f660a19035f\"},\"metadata11\":[\"2064\",\"4729586\",\"33188\",\"1001\",\"1002\",\"1\",\"3526\",\"8\",\"1795915070726389306\",\"1793651780000000000\",\"1795390907741457233\"]},{\"path\":\"/mnt/development/toolchains/go1.27.4/go/src/os/user/getgrouplist_unix.go\",\"pin\":{\"gitBlob\":\"9b033b89815e31f9226a6715b6a75efbcd7c175f\",\"bytes\":601,\"sha256\":\"c3270991ecea12944ee46ce9633f7df85b7181dcd1e0bf1a7f2213c877e8f674\"},\"metadata11\":[\"2064\",\"4729592\",\"33188\",\"1001\",\"1002\",\"1\",\"601\",\"8\",\"1795915070732389343\",\"1793651780000000000\",\"1795390907742501560\"]}]")
ORIGINAL_CWD_METADATA11 = ["2064","4729584","17917","1001","1002","2","4096","8","1795875970482739333","1793651780000000000","1795390909129735871"]
ACTION_IDS = ("cgo_lookup_cgo.go-default", "cgo_lookup_cgo.go-unoptimized", "cgo_lookup_cgo.go-wrapper-headers", "getgrouplist_unix.go-default", "getgrouplist_unix.go-unoptimized", "getgrouplist_unix.go-wrapper-headers", "osuser-common-export-headers")

FEEDER = "/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-preparation1/native56_osuser_feeder.py"
CC = "/usr/bin/aarch64-linux-gnu-gcc-13"
LIBRARY = "/usr/lib/aarch64-linux-gnu/libseccomp.so.2.5.5"
LIBRARY_SHA256 = "3d128123b494ca9e88f3c237b0912397145af1754e86ea99f460af6857441f19"
CWD = "/mnt/development/toolchains/go1.27.4/go/src/os/user"
HEADER_ROOTS = ("/usr/include", "/usr/lib/gcc/aarch64-linux-gnu/13",
                "/usr/libexec/gcc/aarch64-linux-gnu/13")
MAX_HEADER_BYTES, MAX_HEADER_READ_BYTES, MAX_HEADERS = 1048576, 16777216, 1024
MAX_BASE_READ_BYTES = 8 * 1048576 + 262144 + 8192
MAX_FDS, MAX_OPS, MAX_NAMESPACES, MAX_LINKS = 8, 262144, 4096, 1024
OWNED_SIGNALS = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}


def need(value, message):
    if not value:
        raise RuntimeError("native56 os/user current inputs: " + message)


def metadata11(st):
    return [str(value) for value in (
        st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid, st.st_nlink,
        st.st_size, st.st_blocks, st.st_atime_ns, st.st_mtime_ns, st.st_ctime_ns)]


def identity(value):
    need(type(value) is list and len(value) == 11 and all(
        type(item) is str and item.isascii() and item.isdecimal() and
        item == str(int(item)) and len(item) <= 30 for item in value),
        "canonical actual full11 strings")
    return list(value)


def pin(raw):
    need(type(raw) is bytes, "whole raw bytes")
    return {"gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") +
                                   b"\0" + raw).hexdigest(),
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def canonical_hash(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=True, allow_nan=False).encode("ascii")
    need(len(raw) <= 4 * 1048576, "bounded existing GNU qualification value")
    return hashlib.sha256(raw).hexdigest()


def absolute(value):
    need(type(value) is str and 0 < len(value.encode("utf-8")) <= 4096 and
         value.startswith("/") and not value.startswith("//") and
         posixpath.normpath(value) == value and
         "\0" not in value and "\\" not in value and
         len(value.split("/")) - 1 <= 32,
         "finite canonical absolute physical name")
    return value


def header_path(value):
    absolute(value)
    need(any(value.startswith(root + "/") for root in HEADER_ROOTS),
         "only actual reported paths inside the three explicit os/user header roots")
    return value


class Native56OsUserInputs:
    """One concrete reader owned by the same serial Native56 controller.

    root_fd is the already-anchored readonly/noatime root descriptor borrowed
    from the concrete owner. feeder_metadata is the actual installed control
    full11 from that owner's original installation/current-control admission.
    Neither the caller nor this reader can manufacture a successful GNU job.
    """

    def __init__(self, root_fd, root_metadata, feeder_metadata, gnu, deadline, checkpoint):
        need(type(root_fd) is int and root_fd >= 3 and callable(checkpoint) and
             type(deadline) in (int, float) and math.isfinite(deadline) and
             time.monotonic() < deadline, "actual borrowed root and existing deadline")
        expected = identity(root_metadata)
        st = os.fstat(root_fd)
        flags = fcntl.fcntl(root_fd, fcntl.F_GETFL)
        need(stat.S_ISDIR(st.st_mode) and metadata11(st) == expected and
             (flags & os.O_ACCMODE) == os.O_RDONLY and flags & os.O_NOATIME and
             flags & os.O_DIRECTORY and not os.get_inheritable(root_fd),
             "same actual readonly/noatime noninheritable root")
        self.root_fd, self.root_owner = root_fd, expected[:5]
        self.deadline, self.checkpoint, self.gnu = deadline, checkpoint, gnu
        self.opened, self.operations, self.closed = {}, 0, False
        self._fd_pending, self._fd_failed, self._fd_errors = None, False, []
        self.failed = False
        self.base_read_bytes, self.header_read_bytes = 0, 0
        self.namespaces, self.links, self.aliases = {}, {}, {}
        self.headers, self.header_paths, self.pending_headers = {}, {}, {}
        self.completed, self.active = 0, None
        self._source_bodies = {}
        self._base = {}
        self._prepared = False
        self.feeder_expected = identity(feeder_metadata)
        self.tick()
        initial = self.gnu_frame()
        self.gnu_qualification_hash = initial["qualifiedOriginalSHA256"]
        self.gnu_input_pins_hash = initial["inputPinsSHA256"]
        self.gnu_files = self.gnu.files
        existing_ledger = self.gnu.input_ledger
        need(type(existing_ledger) is dict and
             all(type(existing_ledger.get(key)) is list for key in
                 ('namespaces', 'symlinks', 'logicalAliases')),
             'actual successful GNU5 current namespace/link/alias ledger')
        for row in existing_ledger['namespaces']:
            need(set(row) == {'path', 'metadata11'}, 'closed shared namespace row')
            self.namespace(absolute(row['path']), identity(row['metadata11']))
        for row in existing_ledger['symlinks']:
            need(set(row) == {'path', 'metadata11', 'targetBase64'} and
                 row['path'] not in self.links and len(self.links) < MAX_LINKS,
                 'unique bounded shared current symlink row')
            absolute(row['path'])
            identity(row['metadata11'])
            self.links[row['path']] = copy.deepcopy(row)
        self.gnu_aliases = {}
        for row in existing_ledger['logicalAliases']:
            need(set(row) == {'path', 'physicalPath'} and
                 row['path'] not in self.gnu_aliases and len(self.gnu_aliases) < 4096,
                 'unique bounded shared logical-to-physical row')
            self.gnu_aliases[absolute(row['path'])] = absolute(row['physicalPath'])
        need(type(self.gnu_files) is dict and CC in self.gnu_files,
             "exact driver physical path exists in the one successful GNU5 byte ledger")
        row = self.gnu_files[CC]
        need(type(row) is dict and row.get("path") == CC and
             type(row.get("bytes")) is int and 0 < row["bytes"] <= 128 * 1048576 and
             type(row.get("sha256")) is str and len(row["sha256"]) == 64,
             "closed existing GNU driver whole-byte declaration")
        identity(row["metadata11"])
        self._base["driver"] = {"path": CC,
            "pin": {"bytes": row["bytes"], "sha256": row["sha256"]},
            "metadata11": list(row["metadata11"]),
            "authority": "GNU5_SUCCESSFUL_ORIGINAL_BYTE_LEDGER"}
        self._base["cwd"] = {"path": CWD, "metadata11": list(ORIGINAL_CWD_METADATA11),
                            "authority": "ROOT907F_ORIGINAL_CWD_FULL11"}
        self._base["sources"] = [dict(path=row["path"], pin=dict(row["pin"]),
            metadata11=list(row["metadata11"]), authority="ROOT907F_EXACT_ORIGINAL_SOURCE")
            for row in ORIGINAL_SOURCE_ROWS]
        self.tick()

    def tick(self):
        need(not self.closed and not self.failed and not self._fd_failed and
             time.monotonic() < self.deadline,
             "one original owner deadline and live input reader")
        self.operations += 1
        need(self.operations <= MAX_OPS and
             len(self.opened) + int(self._fd_pending is not None) <= MAX_FDS,
             "finite complete input operations/descriptors")
        need(metadata11(os.fstat(self.root_fd))[:5] == self.root_owner,
             "same actual borrowed physical root")
        need(self.checkpoint() is None, "source-pinned concrete owner checkpoint")

    def acquire(self, operation):
        self.tick()
        need(not self._fd_failed and self._fd_pending is None and
             len(self.opened) < MAX_FDS,
             'prospective owned descriptor bound and empty emergency custody')
        # Allocate the custody record before the OS acquisition. Registration
        # failure cannot discard its number, including when cleanup-close fails.
        entry = {'fd': None, 'uncertainClose': False}
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            self._fd_pending = entry
            try:
                fd = operation()
            except BaseException:
                self._fd_pending = None
                raise
            entry['fd'] = fd
            try:
                self.opened[fd] = entry
            except BaseException:
                self._fd_failed = True
                entry['uncertainClose'] = True
                try:
                    os.close(fd)
                except BaseException as error:
                    if len(self._fd_errors) < MAX_FDS:
                        self._fd_errors.append('registration cleanup: ' +
                            type(error).__name__ + ': ' + str(error)[:256])
                else:
                    self._fd_pending = None
                raise
            self._fd_pending = None
            os.set_inheritable(fd, False)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        return fd

    def close_fd(self, fd):
        need(fd != self.root_fd, 'never close the caller-owned borrowed root')
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            if fd in self.opened:
                entry = self.opened[fd]
                need(not entry['uncertainClose'],
                     'never retry an uncertain close of a possibly reused descriptor')
                # The existing record is marked before close, without allocating
                # new custody after a syscall that may already release the FD.
                entry['uncertainClose'] = True
                try:
                    os.close(fd)
                except BaseException as error:
                    self._fd_failed = True
                    if len(self._fd_errors) < MAX_FDS:
                        self._fd_errors.append('owned close: ' +
                            type(error).__name__ + ': ' + str(error)[:256])
                    raise
                else:
                    del self.opened[fd]
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def _cleanup_fds(self):
        # This bounded failure path performs no fresh resource/deadline work.
        # Uncertain registered or emergency custody is retained, never retried.
        for fd in tuple(reversed(self.opened)):
            if self.opened[fd]['uncertainClose']:
                continue
            try:
                self.close_fd(fd)
            except BaseException as error:
                self._fd_failed = True
                if (not self.opened.get(fd, {}).get('uncertainClose', False) and
                        len(self._fd_errors) < MAX_FDS):
                    self._fd_errors.append(type(error).__name__ + ': ' + str(error)[:256])

    def _fd_custody(self):
        held = tuple(self.opened.values()) + (
            () if self._fd_pending is None else (self._fd_pending,))
        return {'ownedDescriptors': len(held),
                'registeredDescriptors': list(self.opened),
                'emergencyDescriptor': (None if self._fd_pending is None else
                                        self._fd_pending['fd']),
                'uncertainDescriptors': [entry['fd'] for entry in held
                                         if entry['uncertainClose']],
                'failed': self._fd_failed, 'closeErrors': list(self._fd_errors)}

    def namespace(self, path, meta):
        identity(meta)
        old = self.namespaces.get(path)
        if old is None:
            need(len(self.namespaces) < MAX_NAMESPACES,
                 "prospective finite current namespace ledger")
            self.namespaces[path] = list(meta)
        else:
            need(old == meta, "same current full11 namespace throughout this reader")

    def open_path(self, requested, *, directory=False, payload=False, header=False):
        absolute(requested)
        if header:
            header_path(requested)
        pending = requested.split("/")[1:]
        current, fd, own = "/", self.root_fd, False
        root_now = metadata11(os.fstat(self.root_fd))
        self.namespace('/', root_now)
        lineage, followed, restarts = [{'path': '/', 'metadata11': root_now}], [], 0
        try:
            while pending:
                self.tick()
                name = pending.pop(0)
                path = (current.rstrip("/") + "/" + name)
                before = os.stat(name, dir_fd=fd, follow_symlinks=False)
                meta = metadata11(before)
                last = not pending
                if stat.S_ISLNK(before.st_mode):
                    need(header and any(path == root or path.startswith(root + "/")
                                        for root in HEADER_ROOTS) and
                         0 < before.st_size <= 4096 and restarts < 16,
                         "only a bounded explicit reported-header symlink")
                    restarts += 1
                    target = os.readlink(name, dir_fd=fd)
                    after = metadata11(os.stat(name, dir_fd=fd, follow_symlinks=False))
                    need(meta == after and len(os.fsencode(target)) == before.st_size and
                         "\0" not in target and "\\" not in target,
                         "complete unchanged current symlink bytes/full11")
                    link = {"path": path, "metadata11": meta,
                            "targetBase64": base64.b64encode(os.fsencode(target)).decode("ascii")}
                    previous = self.links.get(path)
                    if previous is None:
                        need(len(self.links) < MAX_LINKS, "prospective explicit symlink cap")
                        self.links[path] = copy.deepcopy(link)
                    else:
                        need(previous == link, "same previously retained current link")
                    followed.append(link)
                    resolved = posixpath.normpath(target if target.startswith("/") else
                                                  posixpath.join(current, target))
                    if pending:
                        resolved = posixpath.join(resolved, *pending)
                    header_path(posixpath.normpath(resolved))
                    pending = posixpath.normpath(resolved).split("/")[1:]
                    if own:
                        self.close_fd(fd)
                    current, fd, own = "/", self.root_fd, False
                    self.namespace('/', metadata11(os.fstat(self.root_fd)))
                    continue
                is_directory = not last or directory
                need(stat.S_ISDIR(before.st_mode) if is_directory else stat.S_ISREG(before.st_mode),
                     "physical ordinary directory or regular input leaf")
                flags = (os.O_RDONLY | os.O_DIRECTORY | os.O_NOATIME if is_directory else
                         (os.O_RDONLY | os.O_NOATIME if payload else os.O_PATH))
                next_fd = self.acquire(lambda: os.open(
                    name, flags | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd))
                try:
                    opened = metadata11(os.fstat(next_fd))
                    named = metadata11(os.stat(name, dir_fd=fd, follow_symlinks=False))
                    need(meta == opened == named, "same physical before/open/named full11")
                    if is_directory:
                        self.namespace(path, opened)
                        lineage.append({"path": path, "metadata11": list(opened)})
                except BaseException:
                    self.close_fd(next_fd)
                    raise
                if own:
                    self.close_fd(fd)
                fd, own, current = next_fd, True, path
                if last:
                    if header and requested in self.gnu_aliases:
                        need(path == self.gnu_aliases[requested],
                             'same qualified GNU5 logical-to-physical header mapping')
                    result = {"requestedPath": requested, "physicalPath": path,
                              "metadata11": opened, "lineage": lineage,
                              "symlinks": followed}
                    return fd, result
            raise RuntimeError("native56 os/user current inputs: empty leaf path")
        except BaseException:
            if own:
                self.close_fd(fd)
            raise

    def metadata(self, path, expected, *, directory=False, header=False):
        fd, first = self.open_path(path, directory=directory, header=header)
        try:
            need(first["metadata11"] == identity(expected),
                 "current complete metadata matches its exact retained authority")
            if not directory:
                st = os.fstat(fd)
                need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and
                     not (stat.S_IMODE(st.st_mode) & 0o6022),
                     "ordinary non-special single-link public/control input")
            held_after = metadata11(os.fstat(fd))
            named_fd, named = self.open_path(path, directory=directory, header=header)
            try:
                need(named["physicalPath"] == first["physicalPath"] and
                     held_after == named["metadata11"] == first["metadata11"] and
                     named["lineage"] == first["lineage"] and
                     named["symlinks"] == first["symlinks"],
                     "actual descriptor and final named directory chain are exact")
            finally:
                self.close_fd(named_fd)
            return copy.deepcopy(first)
        finally:
            self.close_fd(fd)

    def read_whole(self, path, expected_pin, expected_metadata, maximum, kind):
        need(kind in ("base", "header") and type(maximum) is int and maximum > 0,
             "finite known payload class")
        header = kind == "header"
        fd, first = self.open_path(path, payload=True, header=header)
        try:
            st = os.fstat(fd)
            need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and
                 not (stat.S_IMODE(st.st_mode) & 0o6022) and
                 0 <= st.st_size <= maximum, "bounded ordinary complete input")
            if expected_metadata is not None:
                need(first["metadata11"] == identity(expected_metadata),
                     "actual expected full11 before any whole payload")
            before_count = self.header_read_bytes if header else self.base_read_bytes
            ceiling = MAX_HEADER_READ_BYTES if header else MAX_BASE_READ_BYTES
            need(before_count + st.st_size + 1 <= ceiling,
                 "prospective whole payload plus final EOF probe stays within one cumulative cap")
            key = first["physicalPath"]
            if header:
                need(len(self.headers) + len(self.pending_headers) < MAX_HEADERS,
                     "prospective physical header count before new bytes")
                self.pending_headers[key] = copy.deepcopy(first)
            raw = bytearray()
            while True:
                self.tick()
                length = min(65536, st.st_size + 1 - len(raw))
                count = self.header_read_bytes if header else self.base_read_bytes
                need(length > 0 and count + length <= ceiling,
                     "prospective requested read length before syscall")
                block = os.read(fd, length)
                if header:
                    self.header_read_bytes += len(block)
                else:
                    self.base_read_bytes += len(block)
                if not block:
                    break
                raw.extend(block)
                need(len(raw) <= st.st_size, "no extra payload beyond observed exact length")
            raw = bytes(raw)
            actual = pin(raw)
            need(len(raw) == st.st_size and
                 metadata11(os.fstat(fd)) == first["metadata11"],
                 "complete whole bytes and unchanged held leaf")
            if expected_pin is not None:
                need(all(actual[name] == value for name, value in expected_pin.items()),
                     "exact original source/control whole byte pin")
            after = self.metadata(path, first["metadata11"], header=header)
            need(after["physicalPath"] == first["physicalPath"] and
                 after["lineage"] == first["lineage"] and
                 after["symlinks"] == first["symlinks"],
                 "whole input remains on its original actual open chain")
            return raw, {"path": first["physicalPath"], "pin": actual,
                         "metadata11": list(first["metadata11"]),
                         "lineage": copy.deepcopy(first["lineage"]),
                         "symlinks": copy.deepcopy(first["symlinks"])}
        finally:
            self.close_fd(fd)

    def gnu_frame(self, final=False):
        summary = self.gnu.summary()
        active = (summary.get("completedPairs") == 0 and
                  summary.get("awaitingAfter") is True and self.gnu.needs_after is True)
        completed = (summary.get("completedPairs") == 1 and
                     summary.get("awaitingAfter") is False and self.gnu.needs_after is False)
        need(type(final) is bool and
             summary.get("schema") == "pinkha-gnu5-qualified-observation-reuse-v1" and
             (active or (final and completed)) and summary.get("failed") is False and
             type(summary.get("controlReadBytes")) is int and
             0 <= summary["controlReadBytes"] <= summary["controlReadLimitBytes"] == 64 * 1048576,
             "one already-active successful GNU5 pair; never reset or instantiate per probe")
        qualification = canonical_hash(self.gnu.qualified_original)
        inputs = canonical_hash(self.gnu.input_pins)
        if hasattr(self, "gnu_qualification_hash"):
            need(qualification == self.gnu_qualification_hash and
                 inputs == self.gnu_input_pins_hash, "same whole GNU original/control inputs")
        return {"consumerPin": dict(GNU_CONSUMER_PIN),
                "qualifiedOriginalSHA256": qualification, "inputPinsSHA256": inputs,
                "completedPairs": summary["completedPairs"],
                "awaitingAfter": summary["awaitingAfter"], "failed": False,
                "controlReadBytes": summary["controlReadBytes"],
                "controlReadLimitBytes": summary["controlReadLimitBytes"]}

    def prepare(self):
        try:
            return self._prepare_once()
        except BaseException:
            self.failed = True
            raise

    def _prepare_once(self):
        need(not self._prepared and self.active is None and self.completed == 0,
             "one original current input preparation")
        self.gnu_frame()
        self.metadata(CC, self._base["driver"]["metadata11"])
        self.metadata(CWD, ORIGINAL_CWD_METADATA11, directory=True)
        for row in self._base["sources"]:
            body, observed = self.read_whole(row["path"], row["pin"], row["metadata11"], 8192, "base")
            self._source_bodies[row["path"]] = body
            need(observed["path"] == row["path"], "same exact original os/user source path")
        _, feeder = self.read_whole(FEEDER, FEEDER_PIN, self.feeder_expected, 262144, "base")
        need(feeder["path"] == FEEDER and int(feeder["metadata11"][2]) == 0o100600 and
             feeder["metadata11"][3:5] == ["0", "0"],
             "actual private installed feeder and current installation full11")
        _, library = self.read_whole(LIBRARY, {"sha256": LIBRARY_SHA256}, None, 8 * 1048576, "base")
        need(library["path"] == LIBRARY, "same exact physical fixed policy library")
        self._base["feeder"] = {**feeder, "authority": "EXACT_INSTALLED_FEEDER_CURRENT_WHOLE_READ"}
        self._base["library"] = {**library, "authority": "EXACT_POLICY_HASH_CURRENT_WHOLE_READ"}
        self._prepared = True
        self.tick()
        return {"schema": "pinkha-native56-osuser-initial-input-custody-v1",
                "basePayloadBytesRead": self.base_read_bytes,
                "baseReadLimitBytes": MAX_BASE_READ_BYTES,
                "sourceQualificationPin": dict(SOURCE_QUALIFICATION_PIN),
                "gnuPair": self.gnu_frame(), "controls": copy.deepcopy(self._base),
                "newHeaderPayloadBytesRead": 0,
                "runtimeOrTestAcceptance": False}

    def source_bodies(self):
        need(self._prepared, "source byte bodies require complete actual preparation")
        return dict(self._source_bodies)

    def base_controls(self):
        need(self._prepared, "actual base input preparation precedes a probe")
        result = {}
        for key in ("driver", "library", "feeder"):
            row = self._base[key]
            observed = self.metadata(row["path"], row["metadata11"])
            result[key] = {"path": row["path"], "pin": dict(row["pin"]),
                           "metadata11": list(observed["metadata11"]),
                           "lineage": copy.deepcopy(observed["lineage"]),
                           "authority": row["authority"]}
        observed = self.metadata(CWD, ORIGINAL_CWD_METADATA11, directory=True)
        result["cwd"] = {"path": CWD, "metadata11": list(observed["metadata11"]),
                         "lineage": copy.deepcopy(observed["lineage"]),
                         "authority": self._base["cwd"]["authority"]}
        result["sources"] = []
        for row in self._base["sources"]:
            observed = self.metadata(row["path"], row["metadata11"])
            result["sources"].append({"path": row["path"], "pin": dict(row["pin"]),
                "metadata11": list(observed["metadata11"]),
                "lineage": copy.deepcopy(observed["lineage"]), "authority": row["authority"]})
        return result


    def audit_headers(self):
        need(not self.pending_headers, "no unadmitted leaf can become current header authority")
        for logical, physical in sorted(self.header_paths.items()):
            self.tick()
            row = self.headers[physical]
            observed = self.metadata(logical, row["metadata11"], header=True)
            need(observed["physicalPath"] == physical and
                 observed["metadata11"] == row["metadata11"],
                 "every retained logical header still reaches its exact physical byte witness")
        return {"logicalPaths": len(self.header_paths), "physicalHeaders": len(self.headers),
                "allCurrentMetadataRechecked": True, "payloadBytesReread": 0}

    def admit_header(self, logical, action_id):
        header_path(logical)
        need(action_id in ACTION_IDS and self.active == ACTION_IDS.index(action_id),
             "reported header is admitted only after its exact active probe")
        if logical not in self.header_paths:
            need(len(self.header_paths) < MAX_HEADERS, "prospective finite logical header set")
        fd, first = self.open_path(logical, header=True)
        try:
            st = os.fstat(fd)
            need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and
                 not (stat.S_IMODE(st.st_mode) & 0o6022) and
                 0 <= st.st_size <= MAX_HEADER_BYTES,
                 "bounded ordinary reported header before payload admission")
            physical = first["physicalPath"]
            header_path(physical)
            existed = physical in self.headers
            if not existed:
                need(len(self.headers) < MAX_HEADERS and physical not in self.pending_headers,
                     "prospective unique physical header admission")
                if physical in self.gnu_files:
                    original = self.gnu_files[physical]
                    need(original.get("path") == physical and
                         original.get("metadata11") == first["metadata11"] and
                         original.get("bytes") == st.st_size and
                         type(original.get("sha256")) is str and
                         len(original["sha256"]) == 64,
                         "same exact shared GNU5 whole-byte header witness")
                    row = {"path": physical,
                        "pin": {"bytes": original["bytes"], "sha256": original["sha256"]},
                        "metadata11": list(first["metadata11"]),
                        "byteAuthority": "GNU5_SUCCESSFUL_ORIGINAL_BYTE_LEDGER",
                        "firstByteAdmissionAfterActionID": None,
                        "sharedGNU5BytesQualifiedBeforeOwner": True}
                    observed = self.metadata(logical, row["metadata11"], header=True)
                    need(observed["physicalPath"] == physical, "same shared current header route")
                else:
                    # First whole-read occurs after the exact reporting probe.
                    # This never claims the earlier child consumed these bytes.
                    body, observed = self.read_whole(
                        logical, None, first["metadata11"], MAX_HEADER_BYTES, "header")
                    need(observed["path"] == physical and len(body) == st.st_size,
                         "one complete new header on the original observed chain")
                    row = {"path": physical, "pin": dict(observed["pin"]),
                        "metadata11": list(observed["metadata11"]),
                        "byteAuthority": "FIRST_WHOLE_ADMISSION_AFTER_REPORTING_PROBE",
                        "firstByteAdmissionAfterActionID": action_id,
                        "sharedGNU5BytesQualifiedBeforeOwner": False}
                self.headers[physical] = copy.deepcopy(row)
                self.pending_headers.pop(physical, None)
            else:
                row = self.headers[physical]
                observed = self.metadata(logical, row["metadata11"], header=True)
                need(observed["physicalPath"] == physical, "same retained physical header")
            old_alias = self.aliases.get(logical)
            alias = {"physicalPath": physical, "firstObservedAfterActionID": action_id}
            if old_alias is None:
                need(len(self.aliases) < MAX_HEADERS, "prospective retained logical alias count")
                self.aliases[logical] = alias
            else:
                need(old_alias["physicalPath"] == physical, "existing logical header cannot rebind")
            self.header_paths[logical] = physical
            return not existed
        finally:
            self.close_fd(fd)

    def header_frame(self, phase, reported, added, before_bytes, metadata_audit):
        rows = []
        for logical in reported:
            physical = self.header_paths[logical]
            row = self.headers[physical]
            rows.append({
                "logicalPath": logical, "physicalPath": physical, "pin": dict(row["pin"]),
                "metadata11": list(row["metadata11"]), "byteAuthority": row["byteAuthority"],
                "firstByteAdmissionAfterActionID": row["firstByteAdmissionAfterActionID"],
                "logicalAliasFirstObservedAfterActionID":
                    self.aliases[logical]["firstObservedAfterActionID"],
                "sharedGNU5BytesQualifiedBeforeOwner": row["sharedGNU5BytesQualifiedBeforeOwner"],
                "retroactiveConsumedByteClaim": False})
        return {"schema": "pinkha-native56-osuser-reported-headers-v1", "phase": phase,
                "reportedPaths": list(reported), "rows": rows,
                "firstPhysicalAdmissionsThisAction": list(added),
                "totalUniquePhysicalHeaders": len(self.headers),
                "totalLogicalHeaderPaths": len(self.header_paths),
                "payloadBytesReadThisAction": self.header_read_bytes - before_bytes,
                "totalFreshHeaderPayloadBytesRead": self.header_read_bytes,
                "freshHeaderReadLimitBytes": MAX_HEADER_READ_BYTES,
                "metadataAudit": metadata_audit,
                "newHeadersFirstWholeReadOnlyAfterReportingProbe": True,
                "retroactiveConsumedByteClaim": False}

    def before(self, action_id):
        try:
            need(self._prepared and type(action_id) is str and
                 self.completed < 7 and action_id == ACTION_IDS[self.completed] and
                 self.active is None, "one next exact before frame in the serial seven-action set")
            gnu = self.gnu_frame()
            audited = self.audit_headers()
            controls = self.base_controls()
            self.active = self.completed
            frame = {"schema": "pinkha-native56-osuser-current-input-check-v1",
                     "phase": "before", "actionID": action_id, "actionIndex": self.active,
                     "gnuPair": gnu, "controls": controls,
                     "headers": self.header_frame("before", [], [], self.header_read_bytes, audited)}
            self.tick()
            return frame
        except BaseException:
            self.failed = True
            raise

    def after(self, action_id, reported_paths):
        try:
            need(self._prepared and type(action_id) is str and self.active is not None and
                 action_id == ACTION_IDS[self.active] and self.active == self.completed and
                 type(reported_paths) is list and 0 < len(reported_paths) <= MAX_HEADERS and
                 all(type(path) is str for path in reported_paths) and
                 len(set(reported_paths)) == len(reported_paths),
                 "one exact complete post-probe dependency path list")
            for path in reported_paths:
                header_path(path)
            gnu = self.gnu_frame()
            controls = self.base_controls()
            before_bytes = self.header_read_bytes
            added = []
            for logical in reported_paths:
                if self.admit_header(logical, action_id):
                    added.append(self.header_paths[logical])
            audited = self.audit_headers()
            frame = {"schema": "pinkha-native56-osuser-current-input-check-v1",
                     "phase": "after", "actionID": action_id, "actionIndex": self.active,
                     "gnuPair": gnu, "controls": controls,
                     "headers": self.header_frame("after", reported_paths, added,
                                                  before_bytes, audited)}
            self.tick()
            self.completed += 1
            self.active = None
            return frame
        except BaseException:
            self.failed = True
            raise

    def audit(self):
        try:
            need(self._prepared and self.completed == 7 and self.active is None,
                 "final current-input recheck only after all seven actual observations")
            # This inspects the same GNU object whether its single pair is still
            # active or has completed. It never opens a second verification pair.
            gnu = self.gnu_frame(final=True)
            controls = self.base_controls()
            headers = self.audit_headers()
            self.tick()
            return {"schema": "pinkha-native56-osuser-final-current-input-audit-v1",
                    "gnuPair": gnu, "controls": controls, "headers": headers,
                    "completedObservations": self.completed,
                    "basePayloadBytesRead": self.base_read_bytes,
                    "freshHeaderPayloadBytesRead": self.header_read_bytes,
                    "pendingUnadmittedHeaders": 0,
                    "runtimeOrTestAcceptance": False}
        except BaseException:
            self.failed = True
            raise

    def summary(self):
        return {"schema": "pinkha-native56-osuser-current-input-summary-v1",
                "prepared": self._prepared, "completedObservations": self.completed,
                "activeObservation": self.active, "failed": self.failed, "closed": self.closed,
                "operations": self.operations, "basePayloadBytesRead": self.base_read_bytes,
                "baseReadLimitBytes": MAX_BASE_READ_BYTES,
                "freshHeaderPayloadBytesRead": self.header_read_bytes,
                "freshHeaderReadLimitBytes": MAX_HEADER_READ_BYTES,
                "headers": copy.deepcopy(self.headers), "logicalAliases": copy.deepcopy(self.aliases),
                "namespaces": copy.deepcopy(self.namespaces), "symlinks": copy.deepcopy(self.links),
                "unadmittedLeaves": copy.deepcopy(self.pending_headers),
                "sharedGNU5ConsumerCreatedByThisReader": False,
                "sharedGNU5VerificationPairsStartedOrClosedByThisReader": 0,
                "sharedGNU5ControlBudgetResetByThisReader": False,
                "subprocesses": 0, "writes": 0,
                "retroactiveProbeConsumedByteClaim": False,
                "generatedCOrHeaderAcceptance": False, "runtimeOrTestAcceptance": False}

    def close(self):
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            self._cleanup_fds()
            clean = (not self.opened and self._fd_pending is None and
                     not self._fd_errors and not self._fd_failed)
            self.closed = clean
            need(clean, 'all owned current-input descriptors closed; custody=' +
                 str(self._fd_custody()))
            return {"ownedDescriptorsClosed": True, "borrowedRootClosed": False,
                    "partialOutputDeleted": False}
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
