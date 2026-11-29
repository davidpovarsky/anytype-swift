"""Finite private mount view for the fixed native56 owner.

This module is import-safe. Only install() may unshare or mount, after the
caller's real source-stage/resource proof. It creates no child or output file.
The owner closes every borrower before close(); no namespace is ever restored.
"""
import ctypes
import fcntl
import hashlib
import json
import os
import signal
import stat
import time

CLONE_NEWNS = 0x00020000
MS_RDONLY, MS_NOSUID, MS_NODEV, MS_NOEXEC = 1, 2, 4, 8
MS_REMOUNT, MS_NOATIME, MS_NODIRATIME = 32, 1024, 2048
MS_BIND, MS_REC, MS_PRIVATE = 4096, 16384, 1 << 18
MAX_FDS, MAX_OPERATIONS, MAX_MOUNTS = 24, 65536, 15
MAX_MOUNTINFO, MAX_ROWS, MAX_LINE = 1048576, 1024, 16384
MAX_REPORT, MAX_PATH, MAX_DEPTH = 1048576, 4096, 32
SETUP_SECONDS = 10.0
OWNED_SIGNALS = frozenset((signal.SIGALRM, signal.SIGTERM, signal.SIGINT))
DIRECTORY_FLAGS = (os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW |
                   os.O_NOATIME | os.O_CLOEXEC)
PROC_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
NAMESPACES = ("net", "user", "mnt", "pid", "pid_for_children",
              "ipc", "uts", "cgroup", "time", "time_for_children")
PATHS = {
    "root": "/",
    "development": "/mnt/development",
    "goroot": "/mnt/development/toolchains/go1.27.4/go",
    "module": "/root/go/pkg/mod",
    "usr": "/usr",
    "etc": "/etc",
    "preparation": "/mnt/development/projects/evidence/"
                   "pinkha-w1-structural-native56-20261129-preparation1",
    "source": "/mnt/development/projects/evidence/"
              "pinkha-w1-structural-native56-20261129-runtime1/source",
    "output": "/mnt/development/projects/evidence/"
              "pinkha-w1-structural-native56-20261129-runtime1",
    "cache": "/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127",
}
FIXED_OWNERS = {
    "root": ("2049", "2", "16877", "0", "0"),
    "development": ("2064", "2", "17917", "1001", "1002"),
    "goroot": ("2064", "4718596", "17917", "1001", "1002"),
    "module": ("2049", "529231", "16877", "0", "0"),
}
READONLY = ("goroot", "module", "usr", "etc", "preparation", "source")
EXECUTABLE = frozenset(("goroot", "usr"))
WRITABLE = ("root", "development", "output", "cache")
EXPORTED = ("root", "goroot", "module", "source", "preparation")
PER_MOUNT_OPTIONS = frozenset(("rw", "ro", "nosuid", "nodev", "noexec",
                              "noatime", "nodiratime", "relatime", "strictatime"))
PROPAGATION_PREFIXES = ("shared:", "master:", "propagate_from:")
METADATA_FIELDS = ("device", "inode", "mode", "uid", "gid", "nlink", "size",
                   "blocks", "atimeNS", "mtimeNS", "ctimeNS")


def need(value, message):
    if not value:
        raise RuntimeError("native56 private mount view: " + message)


def canonical_decimal(value):
    return (type(value) is str and 1 <= len(value) <= 20 and
            value.isascii() and value.isdecimal() and
            (value == "0" or not value.startswith("0")))


def canonical_identity(value):
    need(type(value) in (list, tuple) and len(value) == 11 and
         all(canonical_decimal(part) for part in value),
         "eleven canonical nonnegative decimal metadata strings")
    need(int(value[0]) > 0 and int(value[1]) > 0 and
         stat.S_ISDIR(int(value[2])) and int(value[5]) >= 1,
         "positive physical directory metadata")
    return tuple(value)


def metadata11(st):
    return tuple(str(value) for value in (
        st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
        st.st_nlink, st.st_size, st.st_blocks, st.st_atime_ns,
        st.st_mtime_ns, st.st_ctime_ns))


def unescape_mount_field(value):
    # mountinfo escapes these four bytes. No path lookup or readlink occurs.
    for escaped, plain in (("\\040", " "), ("\\011", "\t"),
                           ("\\012", "\n"), ("\\134", "\\")):
        value = value.replace(escaped, plain)
    return value


def below(path, parent):
    return path == parent or path.startswith(parent.rstrip("/") + "/")


def expected_bind_root(source, source_mount):
    relative = source[len(source_mount["mountPoint"].rstrip("/")):].lstrip("/")
    return source_mount["root"].rstrip("/") + "/" + relative


def plain(value):
    if type(value) is dict:
        need(all(type(key) is str for key in value), "plain string-key evidence")
        return {key: plain(item) for key, item in value.items()}
    if type(value) in (tuple, list):
        return [plain(item) for item in value]
    need(value is None or type(value) in (str, int, bool, float),
         "owned plain evidence value")
    return value


def mount_without_ids(row):
    return {key: value for key, value in row.items()
            if key not in ("mountID", "parentID", "raw")}


class Native56MountView:
    """Own one private view and lend five final, noninheritable descriptors.

    Ten named roots and their literal ancestors are the only filesystem
    directory targets. Supporting reads are the current process's fixed
    namespace objects and mountinfo. The callbacks enforce the owner's
    original limits; no alarm, rlimit, child, payload write or restore exists.
    """

    def __init__(self, expected_roots, deadline, checkpoint):
        self._opened, self._emergency, self._exports = {}, None, {}
        self._close_errors, self._failure = [], None
        self._failed, self._closed, self._busy = False, False, False
        self._install_started, self._installed, self._borrowed_out = False, False, False
        self._operations = self._mount_calls = self._unshare_calls = 0
        self._propagation_calls = self._verification_count = 0
        self._setup_until, self._pid, self._libc = None, None, None
        self._expected, self._ancestor_owners = {}, {}
        self._before_ns, self._current_ns = None, None
        self._original, self._baseline, self._current_table = None, None, None
        self._namespace_id_map, self._mount_actions = [], []
        self._expected_mounts, self._added_mounts, self._root_rows = {}, {}, {}
        self._install_state, self._last_verification = None, None
        self._deadline, self._checkpoint = deadline, checkpoint
        try:
            need(callable(deadline) and callable(checkpoint),
                 "existing zero-argument deadline and resource callbacks")
            need(type(expected_roots) is dict and set(expected_roots) == set(PATHS),
                 "exact ten closed target roles")
            for key, path in PATHS.items():
                value = expected_roots[key]
                need(type(value) is dict and set(value) == {"path", "metadata11"} and
                     type(value["path"]) is str and value["path"] == path,
                     "literal role path with no caller-supplied mount flags")
                identity = canonical_identity(value["metadata11"])
                if key in FIXED_OWNERS:
                    need(identity[:5] == FIXED_OWNERS[key], "fixed admitted role owner")
                if key in ("usr", "etc", "preparation", "source", "output"):
                    need(identity[3:5] == ("0", "0"), "actual root-owned named role")
                if key in ("preparation", "source", "output"):
                    need(stat.S_IMODE(int(identity[2])) == 0o700,
                         "actual exclusive private directory")
                expected_device = "2049" if key in ("root", "module", "usr", "etc") else "2064"
                need(identity[0] == expected_device, "fixed ROOT or development device")
                self._expected[key] = identity
            self._allowed_directories = frozenset(
                prefix for path in PATHS.values() for prefix in self._prefixes(path))
            need(len(self._allowed_directories) <= 64 and
                 all(len(path.encode("utf-8")) <= MAX_PATH and
                     len(path.split("/")) - 1 <= MAX_DEPTH
                     for path in self._allowed_directories),
                 "finite literal ancestor union")
        except BaseException as error:
            self._failed = True
            self._failure = self._error_value("constructor", error)
            raise

    @staticmethod
    def _prefixes(path):
        if path == "/":
            return ("/",)
        parts = path[1:].split("/")
        need(path.startswith("/") and all(part not in ("", ".", "..") for part in parts),
             "canonical fixed absolute path")
        return ("/",) + tuple("/" + "/".join(parts[:index])
                              for index in range(1, len(parts) + 1))

    @staticmethod
    def _error_value(operation, error):
        return {"operation": operation, "type": type(error).__name__,
                "message": str(error)[:1024]}

    def _record_close_error(self, operation, error):
        self._failed = True
        # Only the first failed normal operation plus at most24 cleanup
        # records can reach here. Retain every error in that bounded path.
        self._close_errors.append(self._error_value(operation, error))

    def _guard(self):
        need(not self._failed and not self._closed, "same live non-refused view")
        self._operations += 1
        need(self._operations <= MAX_OPERATIONS and
             len(self._opened) + int(self._emergency is not None) <= MAX_FDS,
             "original cumulative operation and owned-descriptor bounds")
        if self._setup_until is not None:
            need(time.monotonic() < self._setup_until, "fixed ten-second setup budget")
        need(self._deadline() is None, "unchanged owner deadline callback")
        need(self._checkpoint() is None, "unchanged owner resource checkpoint")
        need(not self._failed and not self._closed, "live view after callbacks")
        if self._setup_until is not None:
            need(time.monotonic() < self._setup_until, "setup deadline after callbacks")

    def _restore_mask(self, previous, label):
        try:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        except BaseException as error:
            self._record_close_error(label + " signal-mask restoration", error)
            raise

    def _acquire(self, name, flags, parent, path):
        self._guard()
        need(self._emergency is None and len(self._opened) < MAX_FDS,
             "prospective descriptor ceiling and empty emergency custody slot")
        entry = {"fd": None, "path": path, "uncertainClose": False,
                 "cleanupAttempted": False}
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            self._emergency = entry
            try:
                fd = os.open(name, flags | os.O_CLOEXEC, dir_fd=parent)
            except BaseException:
                self._emergency = None
                raise
            entry["fd"] = fd
            try:
                self._opened[fd] = entry
            except BaseException:
                entry["uncertainClose"] = True
                try:
                    os.close(fd)
                except BaseException as error:
                    self._record_close_error("registration cleanup", error)
                else:
                    self._emergency = None
                raise
            self._emergency = None
            os.set_inheritable(fd, False)
        finally:
            self._restore_mask(previous, "open")
        return fd

    def _release(self, fd, exporting=False):
        need(type(fd) is int and fd in self._opened,
             "close only an actually registered owned descriptor")
        need(exporting or fd not in self._exports.values(),
             "final borrowed roots close only in explicit component cleanup")
        entry = self._opened[fd]
        need(not entry["uncertainClose"], "never retry an uncertain numeric descriptor")
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            entry["uncertainClose"] = True
            try:
                os.close(fd)
            except BaseException as error:
                self._record_close_error("owned close: " + entry["path"], error)
                raise
            else:
                del self._opened[fd]
        finally:
            self._restore_mask(previous, "close")

    def _cleanup(self, exporting=False):
        # No failed work guard, new observation, open or mount is used here.
        # A record is attempted once; uncertain closure never triggers a retry.
        entries = tuple(self._opened.items())
        need(len(entries) + int(self._emergency is not None) <= MAX_FDS,
             "bounded existing cleanup custody")
        for fd, entry in entries:
            if (entry["uncertainClose"] or entry["cleanupAttempted"] or
                    (fd in self._exports.values() and not exporting)):
                continue
            entry["cleanupAttempted"] = True
            try:
                self._release(fd, exporting=exporting)
            except BaseException as error:
                if not entry["uncertainClose"]:
                    self._record_close_error("cleanup not proved: " + entry["path"], error)
        # The emergency record can only survive a failed registration-close;
        # it is deliberately not retried even if its numeric FD was recycled.

    def _latch(self, operation, error):
        self._failed = True
        if self._failure is None:
            self._failure = self._error_value(operation, error)
        self._cleanup(exporting=not self._borrowed_out)

    def _fstat(self, fd):
        self._guard()
        return metadata11(os.fstat(fd))

    def _stat(self, name, parent=None):
        self._guard()
        if parent is None:
            need(name == "/", "only the fixed absolute root has no parent FD")
            result = os.stat("/", follow_symlinks=False)
        else:
            need(type(name) is str and name not in ("", ".", "..") and
                 "/" not in name and "\0" not in name, "one literal physical component")
            result = os.stat(name, dir_fd=parent, follow_symlinks=False)
        return metadata11(result)

    def _flags(self, fd):
        self._guard()
        flags = fcntl.fcntl(fd, fcntl.F_GETFL)
        self._guard()
        inheritable = os.get_inheritable(fd)
        need((flags & os.O_ACCMODE) == os.O_RDONLY and
             flags & os.O_DIRECTORY and flags & os.O_NOFOLLOW and
             flags & os.O_NOATIME and not inheritable,
             "fresh physical readonly/noatime noninheritable directory descriptor")
        return flags

    def _ancestor(self, path, metadata):
        need(path in self._allowed_directories and
             stat.S_ISDIR(int(metadata[2])), "declared physical directory ancestor")
        prior = self._ancestor_owners.get(path)
        if prior is None:
            self._ancestor_owners[path] = metadata[:5]
        else:
            need(metadata[:5] == prior, "same actual no-follow ancestor owner")
        for key, target in PATHS.items():
            if path == target:
                need(metadata[:5] == self._expected[key][:5], "same caller-bound target owner")
                if key in READONLY:
                    need(metadata == self._expected[key], "readonly target full11 unchanged")
                break

    def _walk_directory(self, path):
        need(path in self._allowed_directories, "only a fixed target or literal ancestor")
        chain = []
        before = self._stat("/")
        self._ancestor("/", before)
        fd = self._acquire("/", DIRECTORY_FLAGS, None, "/")
        opened = self._fstat(fd)
        named = self._stat("/")
        need(before == opened == named, "root before/open/named full11")
        chain.append({"fd": fd, "parent": None, "name": "/", "path": "/", "metadata": before})
        for current in self._prefixes(path)[1:]:
            name = current.rsplit("/", 1)[1]
            parent = chain[-1]["fd"]
            before = self._stat(name, parent)
            self._ancestor(current, before)
            fd = self._acquire(name, DIRECTORY_FLAGS, parent, current)
            opened = self._fstat(fd)
            named = self._stat(name, parent)
            need(before == opened == named, "component before/open/named full11")
            chain.append({"fd": fd, "parent": parent, "name": name,
                          "path": current, "metadata": before})
        for row in reversed(chain):
            need(self._fstat(row["fd"]) == row["metadata"] ==
                 self._stat(row["name"], row["parent"]),
                 "complete held ancestor/name full11 after the fixed walk")
        leaf = chain[-1]
        result = {"fd": leaf["fd"], "metadata11": leaf["metadata"],
                  "lineage": tuple((row["path"], row["metadata"]) for row in chain)}
        for row in reversed(chain[:-1]):
            self._release(row["fd"])
        return result

    def _observe_root(self, key, initial=False, keep=False):
        path = PATHS[key]
        first = self._walk_directory(path)
        fd, meta = first["fd"], first["metadata11"]
        need(meta == self._expected[key] if initial or key in READONLY
             else meta[:5] == self._expected[key][:5],
             "actual caller-bound initial/full readonly or writable-owner identity")
        self._flags(fd)
        self._guard()
        fs = os.fstatvfs(fd)
        second = self._walk_directory(path)
        need(second["metadata11"] == meta and second["lineage"] == first["lineage"] and
             self._fstat(fd) == meta,
             "whole directory observation before/open/after/final full11 and lineage")
        self._release(second["fd"])
        result = {"path": path, "metadata11": list(meta),
                  "owner5": list(meta[:5]), "statvfsFlags": str(fs.f_flag),
                  "mountReadOnly": bool(fs.f_flag & os.ST_RDONLY),
                  "mountNoatime": bool(fs.f_flag & os.ST_NOATIME),
                  "lineage": [{"path": p, "metadata11": list(m)}
                              for p, m in first["lineage"]]}
        if keep:
            return fd, result
        self._release(fd)
        return result

    def _namespaces(self):
        self._guard()
        need(self._pid is not None and os.getpid() == self._pid,
             "same actual parent process, no forked component")
        observed = None
        for _pass in range(2):
            result = {}
            for name in NAMESPACES:
                self._guard()
                # Deliberate kernel namespace magic-link stat; never retain a
                # namespace FD or a setns-capable restoration handle.
                value = os.stat("/proc/" + str(self._pid) + "/ns/" + name,
                                follow_symlinks=True)
                need(value.st_dev > 0 and value.st_ino > 0,
                     "positive actual fixed namespace identity")
                result[name] = (str(value.st_dev), str(value.st_ino))
            if observed is None:
                observed = result
            else:
                need(result == observed, "stable complete fixed namespace set")
        return observed

    @staticmethod
    def _mount_path(encoded):
        index = 0
        while index < len(encoded):
            if encoded[index] == "\\":
                need(encoded[index:index + 4] in ("\\040", "\\011", "\\012", "\\134"),
                     "only the four kernel mountinfo path escapes")
                index += 4
            else:
                need(ord(encoded[index]) >= 32 and encoded[index] != "\x7f",
                     "no unescaped mountinfo control byte")
                index += 1
        value = unescape_mount_field(encoded)
        need("\0" not in value and len(value.encode("utf-8")) <= MAX_PATH,
             "bounded decoded mount field")
        return value

    def _parse_mountinfo(self, raw):
        need(type(raw) is bytes and 0 < len(raw) <= MAX_MOUNTINFO,
             "complete bounded actual mountinfo bytes")
        text = raw.decode("utf-8", "strict")
        need(text.endswith("\n") and "\0" not in text and "\r" not in text,
             "complete LF-terminated kernel mountinfo")
        lines = text[:-1].split("\n")
        need(0 < len(lines) <= MAX_ROWS, "bounded whole mount table")
        rows, seen = [], set()
        for line in lines:
            self._guard()
            need(0 < len(line.encode("utf-8")) <= MAX_LINE,
                 "bounded complete mountinfo line")
            fields = line.split(" ")
            need(all(fields) and fields.count("-") == 1, "closed mountinfo token grammar")
            separator = fields.index("-")
            need(separator >= 6 and len(fields) == separator + 4,
                 "complete mountinfo columns")
            mount_id, parent_id = fields[:2]
            need(canonical_decimal(mount_id) and canonical_decimal(parent_id) and
                 int(mount_id) > 0 and int(parent_id) > 0 and mount_id not in seen,
                 "unique positive canonical mount and parent identifiers")
            seen.add(mount_id)
            device = fields[2].split(":")
            need(len(device) == 2 and all(canonical_decimal(v) for v in device),
                 "canonical physical major:minor")
            root, point = self._mount_path(fields[3]), self._mount_path(fields[4])
            for path in (root, point):
                need(path.startswith("/") and
                     (path == "/" or all(part not in ("", ".", "..")
                                         for part in path[1:].split("/"))),
                     "absolute canonical mount root and point")
            options, super_options = fields[5].split(","), fields[separator + 3].split(",")
            need(all(options) and len(set(options)) == len(options) and
                 all(super_options) and len(set(super_options)) == len(super_options) and
                 (("ro" in options) != ("rw" in options)),
                 "unambiguous kernel mount and superblock option lists")
            optional = fields[6:separator]
            need(len(optional) <= 4 and len(set(optional)) == len(optional),
                 "bounded unique propagation fields")
            for item in optional:
                need(any(item.startswith(prefix) and
                         canonical_decimal(item[len(prefix):]) and
                         int(item[len(prefix):]) > 0 for prefix in PROPAGATION_PREFIXES),
                     "only explicitly understood propagation fields")
            rows.append({
                "mountID": mount_id, "parentID": parent_id, "majorMinor": fields[2],
                "root": root, "mountPoint": point, "options": sorted(options),
                "optionalFields": list(optional), "fileSystemType": fields[separator + 1],
                "mountSource": self._mount_path(fields[separator + 2]),
                "superOptions": sorted(super_options), "raw": line})
        ids = {row["mountID"] for row in rows}
        roots = [row for row in rows if row["mountPoint"] == "/"]
        need(len(roots) == 1 and roots[0]["root"] == "/",
             "one existing full physical root mount")
        root = roots[0]
        need(root["parentID"] not in ids or root["parentID"] == root["mountID"],
             "the distinguished root terminates at an outside or self parent")
        need(all(row is root or (row["parentID"] in ids and
                                 row["parentID"] != row["mountID"])
                 for row in rows),
             "only the unique root may have an outside or self parent edge")
        # Each internal edge must reach that same root, including stacked
        # mounts at unrelated paths. No assumed mount-ID ordering is used.
        by_id = {row["mountID"]: row for row in rows}
        root_id = root["mountID"]
        for row in rows:
            visited, current = set(), row
            while current["mountID"] != root_id:
                need(current["mountID"] not in visited and
                     current["parentID"] in by_id and len(visited) < MAX_ROWS,
                     "finite acyclic complete root-connected mount topology")
                visited.add(current["mountID"])
                current = by_id[current["parentID"]]
        return {"raw": text, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                "rows": rows}

    def _mountinfo(self):
        if self._current_ns is not None:
            need(self._namespaces() == self._current_ns,
                 "same private namespace before mount-table observation")
        path = "/proc/" + str(self._pid) + "/mountinfo"
        self._guard()
        before = os.stat(path, follow_symlinks=False)
        need(stat.S_ISREG(before.st_mode), "current process's physical mountinfo leaf")
        fd = self._acquire(path, PROC_FLAGS, None, path)
        self._guard()
        opened = os.fstat(fd)
        need(metadata11(before) == metadata11(opened),
             "current mountinfo before/open metadata")
        chunks, total = [], 0
        while True:
            # With unknown proc size, an exactly-full cap is refused before an
            # additional syscall; accepted bodies always include observed EOF.
            need(total < MAX_MOUNTINFO, "prospective mountinfo read allowance")
            amount = min(65536, MAX_MOUNTINFO - total)
            self._guard()
            part = os.read(fd, amount)
            if not part:
                break
            total += len(part)
            chunks.append(part)
        self._guard()
        after = os.fstat(fd)
        self._guard()
        named = os.stat(path, follow_symlinks=False)
        need(metadata11(before) == metadata11(after) == metadata11(named),
             "complete noatime mountinfo before/open/after/named metadata")
        self._release(fd)
        table = self._parse_mountinfo(b"".join(chunks))
        if self._current_ns is not None:
            need(self._namespaces() == self._current_ns,
                 "same private namespace after complete mount-table observation")
        return table

    @staticmethod
    def _covering(rows, path):
        candidates = [row for row in rows if below(path, row["mountPoint"])]
        need(bool(candidates), "an actual containing mount")
        length = max(len(row["mountPoint"]) for row in candidates)
        selected = [row for row in candidates if len(row["mountPoint"]) == length]
        need(len(selected) == 1, "unambiguous deepest covering mount for a fixed role")
        return selected[0]

    @staticmethod
    def _unique_mount(rows, path):
        selected = [row for row in rows if row["mountPoint"] == path]
        need(len(selected) == 1, "one exact existing or created mount point")
        return selected[0]

    def _initial_topology(self, table):
        rows = table["rows"]
        need(len(rows) + len(READONLY) <= MAX_ROWS,
             "six new bind rows fit the unchanged total mount-row ceiling")
        for key in ("root", "development"):
            row = self._unique_mount(rows, PATHS[key])
            need(row["root"] == "/" and row["fileSystemType"] == "ext4" and
                 row["majorMinor"] == ("8:1" if key == "root" else "8:16") and
                 row["mountSource"] == ("/dev/sda1" if key == "root" else "/dev/sdb"),
                 "the observed physical ROOT and development filesystems")
        for key, path in PATHS.items():
            row = self._covering(rows, path)
            need(set(row["options"]) <= PER_MOUNT_OPTIONS and
                 "rw" in row["options"] and "ro" not in row["options"] and
                 "rw" in row["superOptions"] and "ro" not in row["superOptions"],
                 "supported writable existing per-mount policy and superblock")
            expected_cover = PATHS["root"] if key in ("root", "module", "usr", "etc") else PATHS["development"]
            need(row["mountPoint"] == expected_cover,
                 "no unexpected interposed mount for any fixed role")
            if key in EXECUTABLE:
                need("noexec" not in row["options"],
                     "executable role never clears an existing noexec restriction")
            if key in READONLY:
                need(not any(below(other["mountPoint"], path) for other in rows),
                     "no existing exact or nested mount may be hidden by a self-bind")
        self._guard()

    @staticmethod
    def _clone_key(row):
        # Namespace cloning can allocate new mount IDs. Source, flags and
        # topology still join; only propagation tags are removed by MS_PRIVATE.
        return (row["majorMinor"], row["root"], row["mountPoint"],
                tuple(row["options"]), row["fileSystemType"],
                row["mountSource"], tuple(row["superOptions"]))

    def _join_private_baseline(self, original, private):
        old_rows, new_rows = original["rows"], private["rows"]
        need(len(old_rows) == len(new_rows) and
             all(not row["optionalFields"] for row in new_rows),
             "same complete mount count and recursively private propagation")
        old_map, new_map = {}, {}
        for row in old_rows:
            key = self._clone_key(row)
            need(key not in old_map, "unambiguous original physical mount signature")
            old_map[key] = row
        for row in new_rows:
            key = self._clone_key(row)
            need(key not in new_map, "unambiguous cloned physical mount signature")
            new_map[key] = row
        need(set(old_map) == set(new_map), "all original mount source/options retained")
        ids = {old_map[key]["mountID"]: new_map[key]["mountID"] for key in old_map}
        new_ids = {row["mountID"] for row in new_rows}
        id_map = []
        for key, old in old_map.items():
            self._guard()
            new = new_map[key]
            if old["mountPoint"] == "/":
                need(new["mountPoint"] == "/" and
                     (new["parentID"] not in new_ids or
                      new["parentID"] == new["mountID"]),
                     "explicit actual root-boundary representation after namespace cloning")
            else:
                need(old["parentID"] in ids and
                     new["parentID"] == ids[old["parentID"]],
                     "every cloned internal parent edge preserved")
            id_map.append({"beforeMountID": old["mountID"],
                           "privateMountID": new["mountID"],
                           "beforeParentID": old["parentID"],
                           "privateParentID": new["parentID"],
                           "mountPoint": old["mountPoint"]})
        self._namespace_id_map = id_map
        self._expected_mounts = {row["mountID"]: mount_without_ids(row) |
                                 {"mountID": row["mountID"], "parentID": row["parentID"]}
                                 for row in new_rows}
        # Copy nested values as well; the retained raw baseline remains literal.
        self._expected_mounts = plain(self._expected_mounts)

    def _assert_table(self, table):
        rows = table["rows"]
        actual = {row["mountID"]: {key: value for key, value in row.items() if key != "raw"}
                  for row in rows}
        need(actual == self._expected_mounts,
             "whole private topology equals baseline plus only declared mount changes")
        need(all(not row["optionalFields"] for row in rows),
             "all retained and added mounts remain private")
        for key in READONLY:
            path = PATHS[key]
            need(not any(other["mountPoint"] != path and
                         below(other["mountPoint"], path) for other in rows),
                 "no nested mount under any readonly view")
        self._current_table = table
        self._guard()

    @staticmethod
    def _noatime_options(options):
        need(set(options) <= PER_MOUNT_OPTIONS, "closed known per-mount flags")
        value = set(options) - {"relatime", "strictatime"}
        value.add("noatime")
        return sorted(value)

    @staticmethod
    def _flag_word(options):
        need(set(options) <= PER_MOUNT_OPTIONS and
             (("ro" in options) != ("rw" in options)) and
             "noatime" in options and
             "relatime" not in options and "strictatime" not in options,
             "exact supported noatime remount flags")
        return (MS_BIND | MS_REMOUNT |
                (MS_RDONLY if "ro" in options else 0) |
                (MS_NOSUID if "nosuid" in options else 0) |
                (MS_NODEV if "nodev" in options else 0) |
                (MS_NOEXEC if "noexec" in options else 0) |
                MS_NOATIME |
                (MS_NODIRATIME if "nodiratime" in options else 0))

    def _configure_libc(self):
        self._guard()
        self._libc = ctypes.CDLL(None, use_errno=True)
        self._libc.unshare.argtypes = [ctypes.c_int]
        self._libc.unshare.restype = ctypes.c_int
        self._libc.mount.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p,
                                    ctypes.c_ulong, ctypes.c_void_p]
        self._libc.mount.restype = ctypes.c_int

    def _unshare(self):
        self._guard()
        need(self._unshare_calls == 0 and self._libc is not None,
             "one private mount namespace mutation")
        self._unshare_calls = 1
        self._mount_actions.append({"operation": "unshare-mount",
                                    "flags": str(CLONE_NEWNS), "completed": False})
        action = self._mount_actions[-1]
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            result = self._libc.unshare(CLONE_NEWNS)
            if result != 0:
                code = ctypes.get_errno()
                raise OSError(code, "unshare(CLONE_NEWNS): " + os.strerror(code))
            action["completed"] = True
        finally:
            self._restore_mask(previous, "unshare")

    def _mount(self, source, target, flags, operation):
        self._guard()
        need(self._unshare_calls == 1 and self._current_ns is not None and
             target in PATHS.values() and self._mount_calls < MAX_MOUNTS,
             "prospective fixed-target mount bound after actual private unshare")
        if operation == "private-propagation":
            need(source is None and target == "/" and flags == MS_REC | MS_PRIVATE and
                 self._propagation_calls == 0 and self._mount_calls == 0,
                 "one recursive private-propagation action only")
            self._propagation_calls = 1
        elif operation == "readonly-self-bind":
            need(source == target and target in (PATHS[key] for key in READONLY) and
                 flags == MS_BIND, "only six nonrecursive literal self-binds")
        else:
            need(operation in ("containing-noatime", "readonly-remount") and
                 source is None and flags & MS_BIND and flags & MS_REMOUNT and
                 not flags & MS_REC, "per-mount bind-remount, never superblock remount")
        action = {"operation": operation, "source": source, "target": target,
                  "flags": str(flags), "completed": False}
        self._mount_actions.append(action)
        self._mount_calls += 1
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            result = self._libc.mount(None if source is None else source.encode("utf-8"),
                                      target.encode("utf-8"), None, flags, None)
            if result != 0:
                code = ctypes.get_errno()
                raise OSError(code, operation + ": " + os.strerror(code))
            action["completed"] = True
        finally:
            self._restore_mask(previous, operation)

    def _check_role(self, key, observation, table):
        row = self._covering(table["rows"], PATHS[key])
        metadata = observation["metadata11"]
        device = str(os.major(int(metadata[0]))) + ":" + str(os.minor(int(metadata[0])))
        need(row["majorMinor"] == device and row["fileSystemType"] == "ext4",
             "actual descriptor device and known physical filesystem join mount row")
        options, flags = set(row["options"]), int(observation["statvfsFlags"])
        need(options <= PER_MOUNT_OPTIONS and "noatime" in options and
             "relatime" not in options and "strictatime" not in options and
             observation["mountNoatime"] and not row["optionalFields"],
             "actual private noatime role in mountinfo and fresh statvfs")
        readonly = key in READONLY
        need(observation["mountReadOnly"] is readonly and
             (("ro" in options) is readonly) and (("rw" in options) is not readonly),
             "exact readonly-view or still-writable role")
        for name, bit in (("nosuid", os.ST_NOSUID), ("nodev", os.ST_NODEV),
                          ("noexec", os.ST_NOEXEC), ("noatime", os.ST_NOATIME)):
            need(bool(flags & bit) == (name in options),
                 "fresh descriptor and actual per-mount security flags agree")
        if readonly:
            need(row["mountPoint"] == PATHS[key] and
                 self._added_mounts.get(key) == row["mountID"] and
                 {"ro", "nosuid", "nodev", "noatime"} <= options and
                 (("noexec" not in options) if key in EXECUTABLE else ("noexec" in options)),
                 "exact six readonly role views with executable policy preserved")
            source_row = self._covering(self._baseline["rows"], PATHS[key])
            need(row["root"] == expected_bind_root(PATHS[key], source_row) and
                 row["majorMinor"] == source_row["majorMinor"] and
                 row["mountSource"] == source_row["mountSource"] and
                 row["fileSystemType"] == source_row["fileSystemType"] and
                 row["superOptions"] == source_row["superOptions"],
                 "same physical source, bind root and unchanged filesystem superblock")
        else:
            expected = "/" if key == "root" else PATHS["development"]
            need(row["mountPoint"] == expected, "writable role retains its original covering mount")
        return row

    def _noatime_containing(self, key):
        table = self._mountinfo()
        self._assert_table(table)
        row = self._unique_mount(table["rows"], PATHS[key])
        actual = self._observe_root(key)
        need(not actual["mountReadOnly"], "original containing mount stays writable")
        expected_options = self._noatime_options(row["options"])
        if "noatime" not in row["options"]:
            self._mount(None, PATHS[key], self._flag_word(expected_options),
                        "containing-noatime")
            self._expected_mounts[row["mountID"]]["options"] = expected_options
        else:
            need(row["options"] == expected_options,
                 "already-noatime means exact supported current atime policy")
            self._mount_actions.append({
                "operation": "already-noatime-observation", "target": PATHS[key],
                "completed": True, "mountCall": False})
        table = self._mountinfo()
        self._assert_table(table)
        actual = self._observe_root(key)
        self._check_role(key, actual, table)
        self._root_rows[key] = actual

    def _bind_readonly(self, key):
        path = PATHS[key]
        before_table = self._mountinfo()
        self._assert_table(before_table)
        need(key not in self._added_mounts and
             not any(below(row["mountPoint"], path) for row in before_table["rows"]),
             "one nonrecursive view with no exact or nested mount to mask")
        before = self._observe_root(key)
        source = self._covering(before_table["rows"], path)
        need(not before["mountReadOnly"] and
             (key not in EXECUTABLE or "noexec" not in source["options"]),
             "current physical source and inherited executable restriction")
        self._mount(path, path, MS_BIND, "readonly-self-bind")
        bound_table = self._mountinfo()
        existing_ids = set(self._expected_mounts)
        new_rows = [row for row in bound_table["rows"] if row["mountID"] not in existing_ids]
        need(len(bound_table["rows"]) == len(existing_ids) + 1 and len(new_rows) == 1,
             "exactly one new mount from one literal self-bind")
        row = new_rows[0]
        need(row["mountPoint"] == path and row["parentID"] == source["mountID"] and
             row["root"] == expected_bind_root(path, source) and
             row["majorMinor"] == source["majorMinor"] and
             row["fileSystemType"] == source["fileSystemType"] and
             row["mountSource"] == source["mountSource"] and
             row["superOptions"] == source["superOptions"] and
             row["options"] == source["options"] and not row["optionalFields"],
             "fresh nonrecursive bind is the exact original physical source")
        self._expected_mounts[row["mountID"]] = plain(
            {name: value for name, value in row.items() if name != "raw"})
        self._added_mounts[key] = row["mountID"]
        self._assert_table(bound_table)
        bound = self._observe_root(key)
        need(bound["metadata11"] == before["metadata11"], "bind never replaces the source inode")
        options = set(self._noatime_options(source["options"]))
        options.discard("rw")
        options.update(("ro", "nosuid", "nodev", "noatime"))
        if key not in EXECUTABLE:
            options.add("noexec")
        else:
            need("noexec" not in options, "never clear a previously admitted noexec flag")
        new_options = sorted(options)
        self._mount(None, path, self._flag_word(new_options), "readonly-remount")
        self._expected_mounts[row["mountID"]]["options"] = new_options
        after_table = self._mountinfo()
        self._assert_table(after_table)
        after = self._observe_root(key)
        need(after["metadata11"] == before["metadata11"],
             "source full11 unchanged through bind and readonly remount")
        self._check_role(key, after, after_table)
        self._root_rows[key] = after

    def _verify_exports(self, table):
        need(set(self._exports) == set(EXPORTED) and
             len(set(self._exports.values())) == len(EXPORTED),
             "exact five distinct final exported descriptors")
        result = {}
        for key in EXPORTED:
            fd = self._exports[key]
            need(fd in self._opened and not self._opened[fd]["uncertainClose"],
                 "each final descriptor remains in precise owned custody")
            first = self._fstat(fd)
            self._flags(fd)
            self._guard()
            fs = os.fstatvfs(fd)
            named = self._observe_root(key)
            need(first == tuple(named["metadata11"]) == self._fstat(fd),
                 "exported mounted descriptor and fresh final pathname full11")
            need(str(fs.f_flag) == named["statvfsFlags"],
                 "exported FD observes the same final mounted view")
            self._check_role(key, named, table)
            result[key] = named
        return result

    def _verify_impl(self):
        need(self._current_ns is not None and self._baseline is not None and
             len(self._added_mounts) == 6 and set(self._exports) == set(EXPORTED),
             "complete private view before verification")
        need(self._namespaces() == self._current_ns, "actual private namespace before verification")
        first_table = self._mountinfo()
        self._assert_table(first_table)
        observed = {}
        for key in PATHS:
            row = self._observe_root(key)
            self._check_role(key, row, first_table)
            observed[key] = row
        exported = self._verify_exports(first_table)
        for key, row in exported.items():
            observed[key] = row
        final_table = self._mountinfo()
        self._assert_table(final_table)
        need(self._namespaces() == self._current_ns,
             "same complete namespace set after final mounted-path observations")
        need(set(self._opened) == set(self._exports.values()) and
             self._emergency is None and not self._close_errors,
             "only five proved exported descriptors remain, no uncertain custody")
        self._guard()
        self._root_rows = observed
        self._verification_count += 1
        root = exported["root"]
        binding = {
            "schema": "pinkha-native56-mounted-root-binding-v1",
            "mountNamespace": list(self._current_ns["mnt"]),
            "root": {"path": "/", "metadata11": list(root["metadata11"]),
                     "mountReadOnly": root["mountReadOnly"],
                     "mountNoatime": root["mountNoatime"]}}
        need(binding["root"]["mountReadOnly"] is False and
             binding["root"]["mountNoatime"] is True,
             "actual final root binding is writable and noatime")
        self._last_verification = {
            "schema": "pinkha-native56-private-mount-verification-v1",
            "verificationNumber": self._verification_count,
            "namespaceIdentities": plain(self._current_ns),
            "mountinfoSHA256": final_table["sha256"],
            "mountinfoBytes": final_table["bytes"],
            "mountRows": len(final_table["rows"]),
            "readonlyViews": list(READONLY), "writableRoles": list(WRITABLE),
            "roots": plain(observed), "rootBinding": binding,
            "allSourceFull11Exact": True, "allWritableOwner5Exact": True,
            "allMountTopologyAndFlagsExact": True,
            "runtimeOrGNUAuthorityGranted": False}
        return self._owned_json(self._last_verification)

    def _begin(self):
        need(not self._busy, "one serial nonreentrant namespace operation")
        self._busy = True
        self._guard()

    def install(self, stage_state):
        try:
            need(not self._install_started and not self._installed,
                 "exactly one install attempt without retry or namespace restoration")
            self._setup_until = time.monotonic() + SETUP_SECONDS
            self._begin()
            self._install_started = True
            need(type(stage_state) is dict and set(stage_state) == {
                "sourceStageCompleted", "resourcePhase", "nativeProcessCount",
                "dependencyProcessCount"} and
                stage_state["sourceStageCompleted"] is True and
                type(stage_state["resourcePhase"]) is str and
                stage_state["resourcePhase"] == "OWNED" and
                type(stage_state["nativeProcessCount"]) is int and
                stage_state["nativeProcessCount"] == 0 and
                type(stage_state["dependencyProcessCount"]) is int and
                stage_state["dependencyProcessCount"] == 0,
                "actual complete source stage, owned resource phase and no prior children")
            self._install_state = plain(stage_state)
            self._guard()
            self._pid = os.getpid()
            self._guard()
            need(os.geteuid() == 0, "existing privileged controller identity")
            self._guard()
            need(os.getegid() == 0, "existing privileged controller group")
            self._before_ns = self._namespaces()
            for key in PATHS:
                self._root_rows[key] = self._observe_root(key, initial=True)
            self._original = self._mountinfo()
            need(self._namespaces() == self._before_ns,
                 "same original namespace after all pre-effect root observations")
            self._initial_topology(self._original)
            need(not self._opened and self._emergency is None,
                 "all pre-mount descriptors closed; no stale descriptor becomes view proof")
            # Retain literal baseline metadata. Large reports refuse before
            # mutation when even their known original portion exceeds the cap.
            self._owned_json(self._report())
            self._configure_libc()
            self._unshare()
            after = self._namespaces()
            need(after["mnt"] != self._before_ns["mnt"] and
                 all(after[name] == self._before_ns[name]
                     for name in NAMESPACES if name != "mnt"),
                 "exactly the mount namespace changed, all other fixed namespaces unchanged")
            self._current_ns = after
            self._mount(None, "/", MS_REC | MS_PRIVATE, "private-propagation")
            self._baseline = self._mountinfo()
            self._join_private_baseline(self._original, self._baseline)
            self._initial_topology(self._baseline)
            self._assert_table(self._baseline)
            for key in ("root", "development"):
                self._noatime_containing(key)
            for key in READONLY:
                self._bind_readonly(key)
            table = self._mountinfo()
            self._assert_table(table)
            need(self._mount_calls <= MAX_MOUNTS and self._unshare_calls == 1 and
                 self._propagation_calls == 1 and len(self._added_mounts) == 6 and
                 all(action["completed"] for action in self._mount_actions),
                 "one closed namespace mutation sequence, all declared actions complete")
            # These five opens occur only through the final mounted paths.
            for key in EXPORTED:
                fd, observation = self._observe_root(key, keep=True)
                self._check_role(key, observation, table)
                self._exports[key] = fd
            self._verify_impl()
            self._guard()
            self._installed = True
            result = self._owned_json(self._report())
            self._guard()
            self._setup_until = None
            return result
        except BaseException as error:
            self._latch("install", error)
            raise
        finally:
            self._busy = False

    def borrow_roots(self):
        try:
            self._begin()
            need(self._installed, "only borrow successfully installed final roots")
            verification = self._verify_impl()
            values = (dict(self._exports),
                      {key: list(verification["roots"][key]["metadata11"])
                       for key in EXPORTED})
            self._guard()
            self._borrowed_out = True
            return values
        except BaseException as error:
            self._latch("borrow_roots", error)
            raise
        finally:
            self._busy = False

    def verify(self):
        try:
            self._begin()
            need(self._installed, "verify only a completed installed view")
            result = self._verify_impl()
            self._guard()
            return result
        except BaseException as error:
            self._latch("verify", error)
            raise
        finally:
            self._busy = False

    @staticmethod
    def _table_evidence(table):
        if table is None:
            return None
        return {"raw": table["raw"], "bytes": table["bytes"],
                "sha256": table["sha256"], "rows": len(table["rows"])}

    @staticmethod
    def _owned_json(value):
        encoded = json.dumps(plain(value), ensure_ascii=True, sort_keys=True,
                             separators=(",", ":"), allow_nan=False).encode("ascii")
        need(len(encoded) <= MAX_REPORT, "complete bounded owned JSON report")
        return json.loads(encoded.decode("ascii"))

    def _report(self):
        held = list(self._opened.values())
        if self._emergency is not None:
            held.append(self._emergency)
        unresolved = [{"path": entry["path"], "uncertainClose": entry["uncertainClose"],
                       "cleanupAttempted": entry["cleanupAttempted"]}
                      for entry in held]
        return {
            "schema": "pinkha-native56-private-mount-view-v1",
            "status": ("FAILED" if self._failed else "CLOSED" if self._closed else
                       "INSTALLED" if self._installed else "PREPARED"),
            "installAttempted": self._install_started,
            "installed": self._installed,
            "failure": self._failure, "closeErrors": plain(self._close_errors),
            "ownedDescriptors": len(held),
            "unresolvedCustody": unresolved,
            "allFDsClosed": not held and not self._close_errors,
            "exportedRoles": list(EXPORTED) if self._exports else [],
            "borrowersMustCloseFirst": self._borrowed_out,
            "operations": self._operations, "operationLimit": MAX_OPERATIONS,
            "mountCalls": self._mount_calls, "mountCallLimit": MAX_MOUNTS,
            "unshareCalls": self._unshare_calls,
            "propagationCalls": self._propagation_calls,
            "verificationCount": self._verification_count,
            "stageState": self._install_state,
            "beforeNamespaces": plain(self._before_ns),
            "privateNamespaces": plain(self._current_ns),
            "namespaceMountIDMap": plain(self._namespace_id_map),
            "originalMountinfo": self._table_evidence(self._original),
            "privateBaselineMountinfo": self._table_evidence(self._baseline),
            "currentMountinfo": self._table_evidence(self._current_table),
            "mountActions": plain(self._mount_actions),
            "lastVerification": plain(self._last_verification),
            "rootBinding": (None if self._last_verification is None else
                            plain(self._last_verification["rootBinding"])),
            "originalRoleIdentities": {key: list(value) for key, value in self._expected.items()},
            "observedAncestorOwners": {path: list(value)
                                      for path, value in self._ancestor_owners.items()},
            "setupSeconds": SETUP_SECONDS,
            "sourceFull11Rebased": False,
            "filesystemSuperblocksRemounted": False,
            "namespaceRestored": False, "namespaceRestoreHandlesRetained": False,
            "persistentPayloadWrites": 0, "children": 0, "networkChanges": 0,
            "signalsToOtherProcesses": 0, "resourceLimitsChanged": False,
            "runtimeOrGNUAuthorityGranted": False}

    def summary(self):
        # Owned-memory report only. Failure/cleanup reporting never re-enters
        # a failed resource callback or touches the physical filesystem.
        try:
            return self._owned_json(self._report())
        except BaseException as error:
            self._failed = True
            if self._failure is None:
                self._failure = self._error_value("summary", error)
            raise

    def close(self):
        need(not self._busy, "close after active operation and all borrowers finish")
        if self._closed:
            return self.summary()
        self._busy = True
        try:
            if not self._failed:
                try:
                    self._guard()
                except BaseException as error:
                    # Preserve a deadline/resource refusal, then close through
                    # the bounded emergency path without calling that guard again.
                    self._failed = True
                    if self._failure is None:
                        self._failure = self._error_value("close admission", error)
            self._cleanup(exporting=True)
            if not self._opened and self._emergency is None and not self._close_errors:
                self._closed = True
            else:
                self._failed = True
                if self._failure is None:
                    self._failure = {"operation": "close", "type": "UnprovedClosure",
                                     "message": "owned or uncertain descriptor custody remains"}
            # A FAILED result is fatal even when all physical closes succeeded.
            return self.summary()
        finally:
            self._busy = False
