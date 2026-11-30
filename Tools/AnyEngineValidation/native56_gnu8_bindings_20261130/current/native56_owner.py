#!/usr/bin/env python3
"""One concrete current-source Native56 owner.

The installed-entry caller supplies exact actual entry/self-source/configuration
pins. No import-time operation, implicit source binding, inherited environment
or source-only qualification can authorize a child. The unbound control slots
remain fatal until explicit reviewed successors supply their complete bodies.
All output is provisional until the original parent job and retained terminal
are independently qualified. Historical failed jobs remain failed.
"""
import base64
import copy
import errno
import fcntl
import gzip
import hashlib
import ipaddress
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import resource
import signal
import stat
import sys
import time
import types

MIB, GIB = 1048576, 1073741824
OUTPUT = "/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1"
PREPARATION = "/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-preparation1"
OWNER_PATH = PREPARATION + "/native56_owner.py"
SOURCE = OUTPUT + "/source"
SDK_SOURCE = SOURCE + "/.runtime-artifacts/sdk-source"
GOROOT = "/mnt/development/toolchains/go1.27.4/go"
MODULE = "/root/go/pkg/mod"
DEVELOPMENT = "/mnt/development"
OUTPUT_PARENT = "/mnt/development/projects/evidence"
CACHE = "/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127"
LIBRARY = "/usr/lib/aarch64-linux-gnu/libseccomp.so.2.5.5"
COMMAND_ORDER = ("sdk-object34", "sdk-crdt13", "any-editor6", "any-migrationnative3")
OWNED_SIGNALS = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
MAX_OWNER_FDS, MAX_OWNER_OPS = 24, 262144
CONTROL_READ_CAP, CONTROL_FILE_CAP = 128 * MIB, 8 * MIB
GO_DRIVER_FILE_CAP = 32 * MIB
MAIN_SECONDS, FINAL_SECONDS = 900, 90
CONTROLS = json.loads("{\"resources\":{\"name\":\"native56_resources.py\",\"pin\":{\"gitBlob\":\"448c8e9c85a91b7527c7cfa01dd07ac5831524d1\",\"bytes\":64566,\"sha256\":\"c5f4356d2427b662464f88d1cf97404dae451d09ec6ee040b25b07f314146edb\"}},\"source\":{\"name\":\"native56_source.py\",\"pin\":{\"gitBlob\":\"7a0a3c5ca706cf485c16715a4169426786ece5fc\",\"bytes\":31262,\"sha256\":\"360e9c014b237495f363851008a1b2ab14cd08ca6302280e2642b735d57f14a8\"}},\"public\":{\"name\":\"native56_public_inputs.py\",\"pin\":{\"gitBlob\":\"68958fc92225f3a15a65c68042abbff8ae6c601e\",\"bytes\":60503,\"sha256\":\"ceeadaccff68bcde7d6ceeab1808a21046ffb9f0c45948de2e2f211e19e54567\"}},\"models\":{\"name\":\"native56_models.py\",\"pin\":{\"gitBlob\":\"bbfd6168f044d865e7150718ee08b86d91f118f2\",\"bytes\":58639,\"sha256\":\"272a5a237ca99a22d3812f46b5dfdb51c7a00f02b5098d94934b776e1d458ca3\"}},\"owned\":{\"name\":\"native56_owned_files.py\",\"pin\":{\"gitBlob\":\"730cd446001354d6d202081e190e79c2aef2961d\",\"bytes\":28409,\"sha256\":\"802e9ade666ff8e4659dae83d023ab09f7b28b72c81833ae227b519bb7fb0789\"}},\"cgo\":{\"name\":\"native56_current_cgo.py\",\"pin\":{\"gitBlob\":\"f73de7ad29756611947ce63a0df9276279c3a302\",\"bytes\":62102,\"sha256\":\"1c81f572a0489707b90449020030221c6232d945b31466f0d2e081f6f2d01a2c\"}},\"auditor\":{\"name\":\"native56_build_audit.py\",\"pin\":{\"gitBlob\":\"5ca53715507868540f9f4f97d9388c500e3b2f21\",\"bytes\":69815,\"sha256\":\"a47258c21eb4f5cbcb7f17357dc731dfe82287de0016eb7a689c8ff80a6c71c5\"}},\"mainHelper\":{\"name\":\"native56_generated_main.py\",\"pin\":{\"gitBlob\":\"576cc4f51f599af56c7450a877fc40454aca6272\",\"bytes\":25558,\"sha256\":\"090db43cc43c136ba9b31b1011ecebdae6cffc9253e526ada6448467fd383251\"}},\"GNU\":{\"name\":\"native56_gnu8_observation.py\",\"pin\":{\"gitBlob\":\"5dd382c5e3fe755847babc5703f64d70ed2c068a\",\"bytes\":82285,\"sha256\":\"89116a0e236e5613b2769b263bfc1e6134d4d3fddeee755ea14bd87c008fd816\"}},\"osuserInputs\":{\"name\":\"native56_osuser_inputs.py\",\"pin\":{\"gitBlob\":\"d0e742898fc575de135ae0edd3b05938f90b3ee7\",\"bytes\":40147,\"sha256\":\"5f8c3b0cf000e8598977dd3b4350540d83162f3d2b89e038585ed4186fa1769e\"}},\"osuserAdapter\":{\"name\":\"native56_osuser_adapter.py\",\"pin\":{\"gitBlob\":\"cdd1e50ab95cf149c22fba26b8d8e9be105aae68\",\"bytes\":26531,\"sha256\":\"ff76f97d68f531237fa985af6cb53f27444a3349ffefe3a68e08dbd1ce0b2adf\"}},\"osuserCollector\":{\"name\":\"native56_osuser_collector.py\",\"pin\":{\"gitBlob\":\"6e56d8a4824b84cb8947411c0e11b9009b629ee2\",\"bytes\":10378,\"sha256\":\"6d36bc2e8b917adcfbc3dde8e6f33767b2eec3670fd14206e3d66969000a8cfe\"}},\"f9\":{\"name\":\"native56_f9.py\",\"pin\":{\"gitBlob\":\"e2155f395e5839ba0f8ed41e1057b9a228415f2c\",\"bytes\":9527,\"sha256\":\"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56\"}},\"loopback\":{\"name\":\"native56_loopback_only.py\",\"pin\":{\"gitBlob\":\"f85bdf2f1166488a48a21e61bf50193a51ee87fe\",\"bytes\":36759,\"sha256\":\"771781166fa9a4be787043f5452f0fdb76db373211e6eb521c76fefb28bf590a\"}},\"release\":{\"name\":\"native56_release.py\",\"pin\":{\"gitBlob\":\"0bf7b2b14ee4a2816a08d79848511602793a328f\",\"bytes\":29068,\"sha256\":\"c57d37febde29593f0bf0c6e2d262c8309fa71cfcb7c286b3c971e9c32ad5855\"}},\"mounts\":{\"name\":\"native56_mount_view.py\",\"pin\":{\"gitBlob\":\"3fc57379e74400127a243f55227a1e3d042be5c5\",\"bytes\":55860,\"sha256\":\"2ccc54d6b26d95dbeb8fe265b4544f151fc845ae3929f3e731fe90ad1a646cdc\"}},\"sequence\":{\"name\":\"native56_sequence.py\",\"pin\":{\"gitBlob\":\"583a7f6e7b7ba036e3c7d6292e2921f950d536c5\",\"bytes\":33490,\"sha256\":\"e6fdddc11174238d0e54424699301615a2ec14df85000a806c78f50d65ca1065\"}},\"ledger\":{\"name\":\"native56_event_ledger.py\",\"pin\":{\"gitBlob\":\"5898454b195e54d1a73135677de641c4704c1a61\",\"bytes\":33604,\"sha256\":\"9ad5add0c8db650dcd1a592740f154b45bc5c00a086577f17f29d14f31756edb\"}},\"osuserQualifier\":{\"name\":\"native56_osuser_original_qualifier.py\",\"pin\":{\"gitBlob\":\"a387c98b75c732a0f119aaf37544a4664f0b0964\",\"bytes\":50550,\"sha256\":\"973fb0deec6b09cf8826a2fc7cff9d22c4d5f0655da20fcdeac519457eff01e9\"}},\"osuserFeeder\":{\"name\":\"native56_osuser_feeder.py\",\"pin\":{\"gitBlob\":\"71326fa243acd53e4dd8da0581ccc97291874156\",\"bytes\":120867,\"sha256\":\"d900323c1a914c3a26c661f225e66b8f1b3febfbbeb96698a0243209f62dfa00\"}},\"loopbackQualifier\":{\"name\":\"native56_loopback_qualifier.py\",\"pin\":{\"gitBlob\":\"ad37c552bd711fbfc875c3ba21a2aabbfe6c5f04\",\"bytes\":37568,\"sha256\":\"d12dd6be1f0f62d975d42f91747599c7a91054ea311070d368b35285761052d6\"}}}")
DATA = json.loads("{\"combined\":{\"name\":\"source-map.json\",\"pin\":{\"gitBlob\":\"6a105138f1d6167b06f8bc6fc726205a059dbd98\",\"bytes\":398558,\"sha256\":\"42a84362fc5cbc9dac3ce4862c0df8d2774215a5835657d854e187ba927e0d16\"}},\"SDK\":{\"name\":\"sdk-source-map.json\",\"pin\":{\"gitBlob\":\"c8ef22cd5cb1774a1ae4e7ffdcd933381afb3e95\",\"bytes\":166640,\"sha256\":\"9f3915e3d8d8c48dba82d518883126b5ecbdca6200ab0622ae10f8fcfa40442f\"}},\"publicManifest\":{\"name\":\"public-inputs.json\",\"pin\":{\"gitBlob\":\"b55215fc297241f59584bda79b8faa07367fcaa8\",\"bytes\":2232148,\"sha256\":\"88ebd14d75d25e17884f9a3c7ead3f05f2fcb73cf572b0e04e367f23591731b5\"}},\"retainedPublic\":{\"name\":\"retained-public-inputs.json\",\"pin\":{\"gitBlob\":\"c73e6df109016feb36308aba87b7f3a06f7ccb5a\",\"bytes\":1531070,\"sha256\":\"cddcffcdb4186a791a54a2f69a2c64affc6a888aa67a59c90591e071d787f004\"}},\"sharedGNU\":{\"name\":\"shared-gnu-packet.json\",\"pin\":{\"gitBlob\":\"3ae427536cdb2de7d72bde27047cfb2973c958e3\",\"bytes\":152926,\"sha256\":\"263075f5f9cadeda041751ed0e7253f87f3d818f12149feeb81e7195566d88b1\"}},\"osuser\":{\"name\":\"osuser-packet.json\",\"pin\":{\"gitBlob\":\"ef82f7002839ca84a3e958e465fb3037b477e702\",\"bytes\":37630,\"sha256\":\"78c07f0b298d47396016087a48c14299f90d62171bdea36d55e0ac76457be6a5\"}},\"original\":{\"name\":\"original-source-map.json\",\"pin\":{\"gitBlob\":\"1bb7c086f3d28a8e7c2aedee26656a2ba40b71b3\",\"bytes\":369957,\"sha256\":\"3552d6f65350c1eba2e9763c7f9a9daa64ada0335f64020ad585fff4a0e286e4\"}},\"metadataQualification\":{\"name\":\"metadata-qualification.json\",\"pin\":{\"gitBlob\":\"6ea1e2cf905b74d073972fe012d430d451fa95c1\",\"bytes\":148221,\"sha256\":\"a38f7afe701dd477f71da9f1a4f2a4f469bbac6e9a025c2ab4a838c57355de76\"}},\"metadataController\":{\"name\":\"metadata-controller.py\",\"pin\":{\"gitBlob\":\"414321c9d11dbbdc47edf64b8d0edfdb32eeae88\",\"bytes\":56178,\"sha256\":\"2841aad13d6aa736a38c5e7d3b98a0284de020ca39de1fd2535acdbd588dc015\"}},\"metadataPacket\":{\"name\":\"metadata-packet.json\",\"pin\":{\"gitBlob\":\"bfe9b60edd9a0e97d907f3ec721b248318488b07\",\"bytes\":2090781,\"sha256\":\"06bf6643b6ed449cf3c92b71f907803a5abb8ca7d583b5d4a401ef11bb8d2d7a\"}}}")
EXPECTED_ENVIRONMENT = json.loads("{\"PATH\":\"/mnt/development/toolchains/go1.27.4/go/bin:/usr/bin:/bin\",\"HOME\":\"/root\",\"GOPATH\":\"/root/go\",\"LANG\":\"C.UTF-8\",\"LC_ALL\":\"C.UTF-8\",\"TZ\":\"UTC\",\"GOROOT\":\"/mnt/development/toolchains/go1.27.4/go\",\"GOOS\":\"linux\",\"GOARCH\":\"arm64\",\"GOENV\":\"off\",\"GOTOOLCHAIN\":\"local\",\"GOPROXY\":\"off\",\"GOSUMDB\":\"off\",\"GOWORK\":\"off\",\"GOFLAGS\":\"-mod=readonly\",\"GOCACHE\":\"/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127\",\"GOMODCACHE\":\"/root/go/pkg/mod\",\"TMPDIR\":\"/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/fixtures\",\"GOTMPDIR\":\"/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/temporary\",\"CGO_ENABLED\":\"1\",\"GOMAXPROCS\":\"2\",\"GOMEMLIMIT\":\"1GiB\",\"CC\":\"/usr/bin/aarch64-linux-gnu-gcc-13\",\"CXX\":\"/usr/bin/aarch64-linux-gnu-g++-13\",\"PINKHA_FRESH_FILES_FIXTURE_ROOT\":\"/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1/fixtures\"}")

def need(value, message):
    if not value:
        raise RuntimeError("native56 owner: " + message)

def metadata(st):
    return [str(st.st_dev), str(st.st_ino), str(st.st_mode), str(st.st_uid),
            str(st.st_gid), str(st.st_nlink), str(st.st_size), str(st.st_blocks),
            str(st.st_atime_ns), str(st.st_mtime_ns), str(st.st_ctime_ns)]

def owner5(st):
    return metadata(st)[:5]

def identity(value):
    need(type(value) is list and len(value) == 11 and
         all(type(item) is str and 1 <= len(item) <= 30 and item.isascii() and
             item.isdecimal() and str(int(item)) == item for item in value),
         "eleven canonical physical metadata fields")
    return list(value)

def whole_pin(raw):
    need(type(raw) is bytes, "whole original bytes")
    return {"gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") +
                                   b"\0" + raw).hexdigest(),
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def checked_pin(value):
    need(type(value) is dict and set(value) == {"gitBlob", "bytes", "sha256"} and
         type(value["bytes"]) is int and 0 < value["bytes"] <= 64 * MIB and
         type(value["gitBlob"]) is str and re.fullmatch("[0-9a-f]{40}", value["gitBlob"]) and
         type(value["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", value["sha256"]),
         "exact complete source/data pin")
    return dict(value)

def plain(value, depth=0):
    need(depth <= 64, "bounded owned JSON depth")
    if value is None or type(value) in (str, int, bool):
        return value
    if type(value) is float:
        need(math.isfinite(value), "finite original timing")
        return value
    if type(value) in (tuple, list):
        need(len(value) <= 100000, "bounded owned JSON list")
        return [plain(item, depth + 1) for item in value]
    need(type(value) is dict and len(value) <= 100000 and
         all(type(key) is str for key in value), "closed owned JSON value")
    return {key: plain(item, depth + 1) for key, item in value.items()}

def canonical(value):
    return json.dumps(plain(value), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")

def unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "duplicate JSON member")
        result[key] = value
    return result

def parse(raw, maximum):
    need(type(raw) is bytes and 0 < len(raw) <= maximum, "bounded whole original JSON")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
        parse_constant=lambda value: (_ for _ in ()).throw(
            RuntimeError("native56 owner: nonfinite JSON")))

def absolute(path):
    need(type(path) is str and 0 < len(path) <= 4096 and path.startswith("/") and
         str(PurePosixPath(path)) == path and "\\" not in path and "\0" not in path and
         ".." not in PurePosixPath(path).parts and len(PurePosixPath(path).parts) <= 33,
         "one canonical bounded absolute path")
    return path

def normal(row):
    return (type(row) is dict and row.get("exitCode") == 0 and
            row.get("stopReason") is None and row.get("processGroupAbsent") is True and
            row.get("forcedCleanup") is False and row.get("signals") == [] and
            row.get("cleanupErrors") == [] and
            row.get("unreapedLeaderDuringGroupCleanup") is True)

class OwnerFiles:
    """Fixed control/anchor reader and explicit descriptor custodian.

    No source/cache inventory is discovered here. Reads are requested only by
    the exact control table, closed caller binding, or the unchanged pinned
    Native117/Swift23 release qualifier. All complete bytes and current full11
    are retained in the one bounded ledger. It never writes a target file.
    """
    def __init__(self, check):
        need(callable(check), "existing owner deadline/resource checkpoint")
        self.check = check
        self.fds, self.uncertain, self.records = {}, {}, {}
        self.pending_fd = None
        self.pending_label = None
        self.close_errors, self.closed = [], False
        self.operations = self.requested_bytes = self.returned_bytes = 0
        self.peak_fds = 0
        self.failed = False
        self.parent_transition = None

    def tick(self):
        need(not self.closed and not self.failed, "live unfailed owner file custodian")
        need(self.operations < MAX_OWNER_OPS, "prospective bounded owner operations")
        self.operations += 1
        need(self.check() is None, "owner work guard returns None or raises")

    def acquire(self, operation, label):
        self.tick()
        need(len(self.fds) + len(self.uncertain) + (self.pending_fd is not None) <
             MAX_OWNER_FDS and self.pending_fd is None,
             "prospective owned and uncertain descriptor allowance")
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        fd = None
        try:
            fd = operation()
            self.pending_fd, self.pending_label = fd, label
            try:
                self.fds[fd] = label
            except BaseException:
                self.failed = True
                try:
                    os.close(fd)
                    # A registration failure may leave a committed dictionary
                    # entry. Keep the emergency slot until its removal also
                    # succeeds, so a bookkeeping error cannot trigger a retry.
                    if fd in self.fds:
                        del self.fds[fd]
                except BaseException as error:
                    self.close_errors.append({"fd": fd, "label": label,
                        "phase": "unregistered-open-or-bookkeeping", "error": type(error).__name__ + ": " + str(error)})
                    # The fixed pending slot retains uncertain custody even if
                    # dictionary allocation was the original triggering error.
                else:
                    self.pending_fd = self.pending_label = None
                raise
            self.pending_fd = self.pending_label = None
            self.peak_fds = max(self.peak_fds, len(self.fds) + len(self.uncertain))
            need(type(fd) is int and fd >= 3 and not os.get_inheritable(fd),
                 "owned noninheritable descriptor")
            return fd
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def close_fd(self, fd):
        need(fd in self.fds and fd not in self.uncertain and fd != self.pending_fd,
             "only an owned descriptor with no prior uncertain close is closed")
        label = self.fds[fd]
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            try:
                # Allocate the uncertainty entry before any close. The sole
                # pending slot belongs to a possibly unregistered acquisition
                # and must never be overwritten by another cleanup descriptor.
                self.uncertain[fd] = label
                os.close(fd)
                del self.fds[fd]
                # Clear uncertainty only after both the syscall and original
                # ownership removal completed positively.
                del self.uncertain[fd]
            except BaseException as error:
                self.failed = True
                self.close_errors.append({"fd": fd, "label": label,
                    "phase": "close-or-bookkeeping", "error": type(error).__name__ + ": " + str(error)})
                raise
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def directory(self, path, expected=None, private=False):
        absolute(path)
        current = self.acquire(lambda: os.open("/", os.O_RDONLY | os.O_DIRECTORY |
            os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC), "directory:/")
        self.tick()
        lineage = [{"path": "/", "metadata11": metadata(os.fstat(current))}]
        built = ""
        try:
            for component in PurePosixPath(path).parts[1:]:
                self.tick()
                before = os.stat(component, dir_fd=current, follow_symlinks=False)
                need(stat.S_ISDIR(before.st_mode), "physical directory component, never a symlink")
                following = self.acquire(lambda: os.open(component, os.O_RDONLY | os.O_DIRECTORY |
                    os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC, dir_fd=current),
                    "directory:" + built + "/" + component)
                try:
                    self.tick()
                    actual = os.fstat(following)
                    self.tick()
                    named = os.stat(component, dir_fd=current, follow_symlinks=False)
                    need(metadata(actual) == metadata(before) == metadata(named),
                         "same complete opened and named directory")
                except BaseException:
                    self.close_fd(following)
                    raise
                self.close_fd(current)
                current = following
                built += "/" + component
                lineage.append({"path": built, "metadata11": metadata(actual)})
            self.tick()
            st = os.fstat(current)
            need(stat.S_ISDIR(st.st_mode), "physical final directory")
            if expected is not None:
                need(metadata(st) == identity(expected), "actual caller-bound full directory identity")
            if private:
                need(st.st_uid == st.st_gid == 0 and stat.S_IMODE(st.st_mode) == 0o700,
                     "root-owned private directory")
            result = current
            current = None
            return result, metadata(st), lineage
        finally:
            if current is not None and current in self.fds:
                self.close_fd(current)

    def read(self, path, expected_sha, maximum, *, expected_pin=None, private=False):
        absolute(path)
        need(type(expected_sha) is str and re.fullmatch("[0-9a-f]{64}", expected_sha) and
             type(maximum) is int and 0 < maximum and
             (maximum <= CONTROL_FILE_CAP or
              (path == GOROOT + "/bin/go" and maximum <= GO_DRIVER_FILE_CAP)),
             "ordinary controls at most 8 MiB; only the fixed Go driver at most 32 MiB")
        parent, name = path.rsplit("/", 1)
        directory, parent_identity, lineage = self.directory(parent or "/")
        fd = None
        try:
            self.tick()
            before = os.stat(name, dir_fd=directory, follow_symlinks=False)
            need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and
                 0 < before.st_size <= maximum, "finite singly-linked physical control")
            if private:
                need(before.st_uid == before.st_gid == 0 and
                     stat.S_IMODE(before.st_mode) == 0o600, "private exact control mode/owner")
            fd = self.acquire(lambda: os.open(name, os.O_RDONLY | os.O_NOFOLLOW |
                os.O_NOATIME | os.O_CLOEXEC, dir_fd=directory), "file:" + path)
            self.tick()
            opened = os.fstat(fd)
            need(metadata(opened) == metadata(before), "whole control open joins its actual name")
            size, parts, received = before.st_size, [], 0
            while received < size:
                request = min(131072, size - received)
                self.tick()
                need(self.requested_bytes + request <= CONTROL_READ_CAP,
                     "prospective lifetime owner control-read allowance")
                self.requested_bytes += request
                part = os.read(fd, request)
                need(part, "complete control has no early EOF")
                parts.append(part)
                received += len(part)
                self.returned_bytes += len(part)
            self.tick()
            need(self.requested_bytes < CONTROL_READ_CAP, "prospective charged one-byte EOF probe")
            self.requested_bytes += 1
            extra = os.read(fd, 1)
            self.returned_bytes += len(extra)
            need(extra == b"", "complete exact control EOF")
            raw = b"".join(parts)
            actual = whole_pin(raw)
            need(actual["bytes"] == size and actual["sha256"] == expected_sha and
                 (expected_pin is None or actual == checked_pin(expected_pin)),
                 "complete original control bytes match their exact required pin")
            self.tick()
            after = os.fstat(fd)
            self.tick()
            named = os.stat(name, dir_fd=directory, follow_symlinks=False)
            self.tick()
            parent_after = os.fstat(directory)
            need(metadata(after) == metadata(named) == metadata(before) and
                 metadata(parent_after) == parent_identity,
                 "control and containing directory full11 survive whole read")
            self.close_fd(fd)
            fd = None
        finally:
            if fd is not None and fd in self.fds:
                self.close_fd(fd)
            if directory in self.fds:
                self.close_fd(directory)
        final_parent, final_identity, final_lineage = self.directory(parent or "/")
        try:
            self.tick()
            need(final_identity == parent_identity and final_lineage == lineage and
                 metadata(os.stat(name, dir_fd=final_parent, follow_symlinks=False)) ==
                 metadata(before), "complete no-follow final path/name lineage unchanged")
        finally:
            self.close_fd(final_parent)
        row = {"path": path, "pin": actual, "metadata11": metadata(before),
               "lineage": lineage, "private": private, "maximum": maximum}
        old = self.records.get(path)
        if old is not None:
            need({key: old[key] for key in old if key != "lineage"} ==
                 {key: row[key] for key in row if key != "lineage"} and
                 self.current_lineage(old["lineage"]) == row["lineage"],
                 "same whole control with only the recorded owned-parent transition")
        else:
            self.records[path] = row
        return raw, copy.deepcopy(self.records[path])

    def pin_callback(self, path, sha, maximum, mode=None):
        raw, row = self.read(str(path), sha, maximum, private=mode == 0o600)
        if mode is not None:
            need(stat.S_IMODE(int(row["metadata11"][2])) == mode, "exact source-required control mode")
        return raw

    def current_lineage(self, lineage):
        result = copy.deepcopy(lineage)
        if self.parent_transition is not None:
            change = self.parent_transition
            for row in result:
                if row["path"] == OUTPUT_PARENT and row["metadata11"] == change["before"]:
                    row["metadata11"] = list(change["after"])
        return result

    def record_output_creation(self, before, after, creation):
        before, after = identity(before), identity(after)
        need(self.parent_transition is None and before[:5] == after[:5] and
             before[8] == after[8] and type(creation) is dict and
             set(creation) == {"path", "full11AtCreation"} and creation["path"] == OUTPUT and
             identity(creation["full11AtCreation"])[:5] ==
             metadata(os.stat(OUTPUT, follow_symlinks=False))[:5],
             "one actual exclusive output creation with its same retained parent owner")
        for row in self.records.values():
            for parent in row["lineage"]:
                if parent["path"] == OUTPUT_PARENT:
                    need(parent["metadata11"] == before,
                         "all initial controls join the actual pre-creation parent")
        self.parent_transition = {"path": OUTPUT_PARENT, "before": before, "after": after,
                                  "created": copy.deepcopy(creation),
                                  "authority": "only this resource owner's mkdir"}

    def metadata_row(self, path):
        need(path in self.records, "metadata-only check follows an actual whole read")
        row = self.records[path]
        parent, name = path.rsplit("/", 1)
        first, first_meta, lineage = self.directory(parent or "/")
        try:
            self.tick()
            before = metadata(os.stat(name, dir_fd=first, follow_symlinks=False))
            self.tick()
            need(metadata(os.fstat(first)) == first_meta and
                 before == row["metadata11"] and
                 lineage == self.current_lineage(row["lineage"]),
                 "current named control and actual containing lineage join initial whole bytes")
        finally:
            self.close_fd(first)
        last, last_meta, last_lineage = self.directory(parent or "/")
        try:
            self.tick()
            need(last_meta == first_meta and last_lineage == lineage and
                 metadata(os.stat(name, dir_fd=last, follow_symlinks=False)) == before,
                 "second complete named control path remains exact")
        finally:
            self.close_fd(last)
        return copy.deepcopy(row)

    def audit(self, whole=True):
        need(type(whole) is bool, "explicit whole versus metadata-only control audit")
        before = copy.deepcopy(self.records)
        for path, row in sorted(before.items()):
            self.tick()
            if whole:
                self.read(path, row["pin"]["sha256"], row["maximum"],
                          expected_pin=row["pin"], private=row["private"])
            else:
                self.metadata_row(path)
        need(self.records == before, "original owner control ledger never rewritten")
        return {"schema": "pinkha-native56-owner-control-audit-v1", "files": len(before),
                "wholeBytesReadThisPass": sum(row["pin"]["bytes"] for row in before.values()) if whole else 0,
                "requestedLifetimeBytes": self.requested_bytes, "whole": whole,
                "allCurrentFull11AndRetainedPinsExact": True,
                "ownedParentTransition": copy.deepcopy(self.parent_transition),
                "runtimeAcceptance": False}

    def proc_status(self):
        self.tick()
        fd = self.acquire(lambda: os.open("/proc/self/status", os.O_RDONLY |
            os.O_NOFOLLOW | os.O_CLOEXEC), "kernel:self-status")
        try:
            self.tick()
            need(stat.S_ISREG(os.fstat(fd).st_mode), "fixed regular kernel self status")
            data = bytearray()
            while True:
                self.tick()
                request = min(4096, 32769 - len(data))
                need(request > 0, "bounded complete self status")
                part = os.read(fd, request)
                if not part:
                    break
                data.extend(part)
                need(len(data) <= 32768, "bounded complete self status")
        finally:
            self.close_fd(fd)
        values = dict(line.split(":", 1) for line in bytes(data).decode("ascii").splitlines() if ":" in line)
        keys = ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb",
                "NoNewPrivs", "Seccomp", "Seccomp_filters")
        need(all(key in values for key in keys), "whole original kernel capability/filter fields")
        return {key: values[key].strip() for key in keys}

    def namespaces(self):
        result = {}
        for name in ("net", "user", "mnt", "pid", "ipc", "uts", "cgroup"):
            self.tick()
            observed = os.stat("/proc/self/ns/" + name)
            result[name] = [observed.st_dev, observed.st_ino]
        return result

    def close(self):
        # No failed work guard is re-entered before bounded descriptor cleanup.
        errors = []
        for fd in tuple(reversed(tuple(self.fds))):
            if fd in self.uncertain or fd == self.pending_fd:
                continue
            try:
                self.close_fd(fd)
            except BaseException as error:
                errors.append(type(error).__name__ + ": " + str(error))
        self.closed = True
        need(not self.fds and not self.uncertain and self.pending_fd is None and
             not self.close_errors and not errors, "all owner descriptors positively closed")
        return {"ownedDescriptorsClosed": True, "peakDescriptors": self.peak_fds,
                "operations": self.operations, "requestedBytes": self.requested_bytes}


def loaded_module(raw, path, label):
    need(type(raw) is bytes and type(label) is str and
         re.fullmatch(r"[a-z][a-z0-9_]{0,80}", label), "fixed reviewed module label")
    module = types.ModuleType("_native56_" + label)
    module.__file__ = path
    # Every byte was already matched to the frozen source table. In particular
    # no original controller main is invoked, and imports use isolated Python.
    exec(compile(raw, path, "exec"), module.__dict__)
    return module


def limit_pair(value):
    need(type(value) in (tuple, list) and len(value) == 2 and
         all(type(x) is int and (x == resource.RLIM_INFINITY or x >= 0) for x in value),
         "actual inherited soft/hard resource pair")
    return list(value)


def thaw(value):
    if type(value) is types.MappingProxyType:
        value = dict(value)
    if type(value) is frozenset:
        value = sorted(value)
    if type(value) is dict:
        return {key: thaw(item) for key, item in value.items()}
    if type(value) in (list, tuple):
        return [thaw(item) for item in value]
    return plain(value)


class Native56Owner:
    """Own the one physical run, including all prerequisite and final callbacks.

    The only caller is the separately pinned installation entry. Its binding
    contains actual installed identities and raw input pins, never a future
    success boolean. Entry/self/configuration custody is rechecked here before
    loading any target module. No inherited compiler environment is used.
    """
    def __init__(self, actual_entry):
        need(type(actual_entry) is dict and set(actual_entry) == {
            "schema", "preparationMetadata11", "owner", "entry", "configuration",
            "beganMonotonic", "mainDeadline"}, "closed actual installed-entry binding")
        need(actual_entry["schema"] == "pinkha-native56-installed-entry-binding-v1",
             "exact actual entry schema")
        self.began, self.main_deadline = actual_entry["beganMonotonic"], actual_entry["mainDeadline"]
        need(type(self.began) in (int, float) and math.isfinite(self.began) and
             type(self.main_deadline) in (int, float) and math.isfinite(self.main_deadline) and
             self.main_deadline == self.began + MAIN_SECONDS and
             self.began <= time.monotonic() < self.main_deadline,
             "entry's actual original 900-second deadline, never a reset")
        need(sys.flags.isolated == 1 and sys.dont_write_bytecode is True and
             os.geteuid() == os.getuid() == os.getegid() == os.getgid() == 0 and
             signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0) and
             signal.getsignal(signal.SIGALRM) in (signal.SIG_DFL, signal.SIG_IGN),
             "isolated no-bytecode root owner with no raising parent alarm")
        need(not signal.pthread_sigmask(signal.SIG_BLOCK, []),
             "original owner signals are unmasked at entry")
        # The separately admitted entry establishes this before any f9 path
        # can create a default-mode directory or file. The read/set operation
        # retains 077; an unqualified inherited mask refuses before any I/O.
        self.entry_umask = os.umask(0o077)
        need(self.entry_umask == 0o077,
             "actual installed entry already established umask 077")
        self.phase, self.failed, self.closed = "ENTRY", False, False
        self.checkpoint = self._checkpoint
        self.deadline = self._deadline
        self.resources = self.source = self.view = self.public = None
        self.owned = self.gnu = self.osuser_inputs = self.osuser = self.cgo = None
        self.models = None
        self.files = OwnerFiles(self.checkpoint)
        self.processes, self.dependency_processes = [], []
        self.modules, self.loaded, self.data, self.data_rows, self.roots = {}, {}, {}, {}, {}
        self.reports, self.command_state, self.model_files = {}, {}, []
        self.cleanup_reports, self.cleanup_errors = [], []
        self.last_resource_check = 0.0
        self._resource_busy = False
        self.active_command, self.sequence_entered = None, False
        self.launch_pending, self.closed_launch_checked = False, set()
        self.binding = self.input_record = None
        self.public_passes, self.final_inputs_done = 0, False
        self.mount_verifications, self.mount_identity = 0, None
        self.output, self.preparation = Path(OUTPUT), Path(PREPARATION)
        self.environment = dict(EXPECTED_ENVIRONMENT)
        self.actual_entry = copy.deepcopy(actual_entry)
        self.inherited_limits = {
            name: limit_pair(resource.getrlimit(number)) for name, number in
            (("CPU", resource.RLIMIT_CPU), ("AS", resource.RLIMIT_AS),
             ("FSIZE", resource.RLIMIT_FSIZE), ("NOFILE", resource.RLIMIT_NOFILE),
             ("CORE", resource.RLIMIT_CORE))}
        self.preparation_identity = identity(actual_entry["preparationMetadata11"])
        self.phase = "ENTRY"

    def load_entry(self):
        need(self.phase == "ENTRY", "one installed-entry/self/control admission")
        actual_entry = self.actual_entry
        fd, actual, _ = self.files.directory(PREPARATION,
            self.preparation_identity, private=True)
        self.roots["preparation"] = fd
        need(actual == self.preparation_identity, "actual installed preparation owner")
        for name, required_path in (
                ("owner", OWNER_PATH), ("entry", PREPARATION + "/native56_entry.py"),
                ("configuration", PREPARATION + "/invocation.json")):
            item = actual_entry[name]
            need(type(item) is dict and set(item) == {"path", "pin", "metadata11"} and
                 item["path"] == required_path, "one fixed actual installed entry input")
            expected = checked_pin(item["pin"])
            raw, row = self.files.read(required_path, expected["sha256"], CONTROL_FILE_CAP,
                expected_pin=expected, private=True)
            need(row["metadata11"] == identity(item["metadata11"]),
                 "actual entry/self/configuration full11 and whole byte pin")
            if name == "configuration":
                self.configuration_raw, self.configuration_pin = raw, expected
        self.source_pin = checked_pin(actual_entry["owner"]["pin"])
        need(globals().get("__file__") == OWNER_PATH, "exact entry assigns the actual owner filename")
        self.configuration = parse(self.configuration_raw, CONTROL_FILE_CAP)
        need(type(self.configuration) is dict and set(self.configuration) == {
            "schema", "GNU8", "nativeSwiftInputs", "rootOwnershipRelease"} and
            self.configuration["schema"] == "pinkha-native56-runtime-prerequisites-v1",
            "closed original prerequisite descriptions, without source-only success flags")
        self.phase = "LOADING"
        for key, declaration in CONTROLS.items():
            self.checkpoint()
            required = checked_pin(declaration["pin"])
            path = PREPARATION + "/" + declaration["name"]
            raw, row = self.files.read(path, required["sha256"], CONTROL_FILE_CAP,
                                      expected_pin=required, private=True)
            self.loaded[key] = {"raw": raw, "pin": required, "path": path, "physical": row}
            # Feeder and loopback are separately executed fixed scripts. Their
            # source is admitted here but their main is never loaded or called.
            if key not in ("osuserFeeder", "loopback"):
                self.modules[key] = loaded_module(raw, path, key.lower())
        for key, declaration in DATA.items():
            self.checkpoint()
            expected = checked_pin(declaration["pin"])
            path = PREPARATION + "/" + declaration["name"]
            raw, row = self.files.read(path, expected["sha256"], CONTROL_FILE_CAP,
                                      expected_pin=expected, private=True)
            self.data[key], self.data_rows[key] = raw, row
        self.control_pins = copy.deepcopy(self.modules["sequence"].CONTROL_PINS)
        self.resource_policy = copy.deepcopy(self.modules["sequence"].RESOURCE_POLICY)
        self.actual_dependency_pins(self.control_pins)
        need(self.modules["sequence"].SOURCE_MAPS ==
             {name: DATA[name]["pin"] for name in ("combined", "SDK", "original")} and
             self.modules["sequence"].MODEL_METADATA_QUALIFICATION ==
             DATA["metadataQualification"]["pin"] and
             self.modules["ledger"].COMMANDS == self.modules["sequence"].COMMANDS and
             self.environment == self.modules["cgo"].DECLARATIONS["environment"] ==
             self.modules["osuserAdapter"].EXPECTED_ENVIRONMENT,
             "actual whole source/data joins and one exact closed compiler environment")
        self.combined = parse(self.data["combined"], CONTROL_FILE_CAP)
        need(len(self.combined["files"]) == 1742 and
             sum(row["bytes"] for row in self.combined["files"].values()) == 18652385,
             "the frozen selected source endpoint; no prospective W3 substitution")
        self.phase = "PREREQUISITES"

    def _deadline(self):
        need(not self.closed and time.monotonic() < self.main_deadline,
             "live original absolute native56 main deadline")
        return None

    def _checkpoint(self):
        self._deadline()
        need(not self.failed, "sticky owner failure")
        # All component operations still check the deadline. Full resource
        # observations are throttled here only to avoid a filesystem census
        # per model token; the resource module retains its one-second census
        # minimum and every effect/f9 boundary calls a forced current check.
        now = time.monotonic()
        if self.resources is not None and self.resources.closed:
            need(self.phase == "CLOSING" and self.active_command is None and
                 all(normal(row) for row in self.processes + self.dependency_processes),
                 "after resource closure only bounded same-owner descriptor closure remains")
            return None
        if (self.resources is not None and not self._resource_busy and
                now - self.last_resource_check >= 0.1):
            self._resource_busy = True
            try:
                self.resources.guard()
                self.last_resource_check = time.monotonic()
            finally:
                self._resource_busy = False
        return None

    def actual_dependency_pins(self, expected):
        available = [value["pin"] for value in self.loaded.values()]
        available += [value["pin"] for value in self.data_rows.values()]
        need(type(expected) is dict and all(checked_pin(value) in available
             for value in expected.values()),
             "every dependency pin joins an actual whole loaded source/data body")
        return copy.deepcopy(expected)

    def fresh_module(self, name, suffix):
        self.checkpoint()
        item = self.loaded[name]
        need(whole_pin(item["raw"]) == item["pin"], "whole in-memory source stays exact")
        return loaded_module(item["raw"], item["path"], name.lower() + "_" + suffix)

    def anchor(self, path, owner=None, expected=None, private=False):
        fd, meta, lineage = self.files.directory(path, expected, private)
        if owner is not None:
            need(meta[:5] == [str(value) for value in owner], "fixed actual physical root owner")
        return fd, meta, lineage

    def no_effect_metadata(self, path, maximum, expected=None):
        # Fixed model files are already whole-read by their independent reader;
        # this returns their current complete physical identity, not another
        # invented whole-byte witness.
        parent, name = absolute(path).rsplit("/", 1)
        fd, parent_meta, lineage = self.files.directory(parent or "/")
        try:
            self.files.tick()
            before = os.stat(name, dir_fd=fd, follow_symlinks=False)
            need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and
                 0 < before.st_size <= maximum, "finite ordinary model/control leaf")
            if expected is not None:
                need(metadata(before) == identity(expected), "whole-read initial metadata remains exact")
            self.files.tick()
            after = os.stat(name, dir_fd=fd, follow_symlinks=False)
            need(metadata(before) == metadata(after), "same named physical model leaf")
        finally:
            self.files.close_fd(fd)
        final, final_meta, final_lineage = self.files.directory(parent or "/")
        try:
            self.files.tick()
            need(final_meta == parent_meta and final_lineage == lineage and
                 metadata(os.stat(name, dir_fd=final, follow_symlinks=False)) == metadata(before),
                 "complete second current model path matches the first")
        finally:
            self.files.close_fd(final)
        return metadata(before)

    def qualify_release(self):
        release = self.configuration["rootOwnershipRelease"]
        need(type(release) is dict and set(release) == {"path", "pin"} and
             release["path"] == PREPARATION + "/root-cache-release.json",
             "one separate actual Root ownership document")
        expected = checked_pin(release["pin"])
        raw, row = self.files.read(release["path"], expected["sha256"],
                                  CONTROL_FILE_CAP, expected_pin=expected, private=True)
        grant = parse(raw, CONTROL_FILE_CAP)
        need(type(grant) is dict and set(grant) == {
            "schema", "scope", "ownerSource", "sourceMaps", "cachePath",
            "cacheOwner5", "nativePrimarySHA256", "swiftPrimarySHA256",
            "rootOwnershipGranted", "standaloneRuntimeAcceptance"} and
            grant["schema"] == "pinkha-native56-root-cache-ownership-release-v1" and
            grant["scope"] == "one fixed native56 owner with all unchanged prerequisites" and
            grant["ownerSource"] == self.source_pin and
            grant["sourceMaps"] == self.modules["sequence"].SOURCE_MAPS and
            grant["cachePath"] == CACHE and
            grant["cacheOwner5"] == ["2064", "168240", "16832", "0", "0"] and
            grant["rootOwnershipGranted"] is True and
            grant["standaloneRuntimeAcceptance"] is False,
            "actual explicitly installed Root grant, separate from original successful jobs")
        result = {"RootCacheReleaseAcknowledgedByCaller": True}
        control_metadata = self.modules["release"].admit(
            self.modules["release"].EXPECTED, grant["nativePrimarySHA256"],
            grant["swiftPrimarySHA256"], True, self.files.pin_callback, need, normal,
            lambda raw: {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()},
            result, qualified_inputs=copy.deepcopy(self.configuration["nativeSwiftInputs"]),
            checkpoint=self.checkpoint)
        need(type(control_metadata) is dict and len(control_metadata) == 108 and
             result["ECacheRelease"]["actualNativeEvents"] == 117 and
             result["ECacheRelease"]["actualSwiftMethods"] == 23,
             "complete actual unchanged Native117/Swift23 release checks")
        self.reports["release"] = {"root": {"pin": expected, "physical": row, "document": grant},
            "originalQualifiedInputs": result["ECacheRelease"],
            "readonlyControlMetadata": plain(control_metadata),
            "sourceOnlyBooleansUsedAsRuntimeAuthority": False}
        self.root_release_pin = expected

    def admit_and_stage(self):
        need(self.phase == "PREREQUISITES", "one actual owner admission")
        self.qualify_release()
        fixed = {
            "root": ("/", [2049, 2, 16877, 0, 0], False),
            "development": (DEVELOPMENT, [2064, 2, 17917, 1001, 1002], False),
            "parent": (OUTPUT_PARENT, None, False),
            "cache": (CACHE, [2064, 168240, 16832, 0, 0], False)}
        actual = {}
        for name, (path, owner, private) in fixed.items():
            fd, meta, _ = self.anchor(path, owner, private=private)
            self.roots[name], actual[name] = fd, meta
        self.resources = self.modules["resources"].Native56RuntimeResources(
            self.roots["root"], self.roots["development"], self.roots["parent"],
            self.roots["cache"], actual, self.began, self.main_deadline)
        self.reports["resources"] = self.resources.admit()
        self.files.tick()
        parent_before = metadata(os.fstat(self.roots["parent"]))
        creation = self.resources.create_output()
        self.files.tick()
        parent_after = metadata(os.fstat(self.roots["parent"]))
        self.files.record_output_creation(parent_before, parent_after, creation)
        for name in ("source", "fixtures", "temporary"):
            self.resources.create_private_directory(name)
        any_fd, _any_meta, _ = self.anchor(
            "/var/lib/pinkha-w1-structural-native56-current1742-20261129-metadata1/candidate",
            [2049, 2911388, 16832, 0, 0], private=True)
        sdk_fd, _sdk_meta, _ = self.anchor(
            "/var/lib/pinkha-w1-structural-sdk838-20261129-metadata1/candidate",
            [2049, 2911391, 16832, 0, 0], private=True)
        source_fd, _source_meta, _ = self.anchor(SOURCE, private=True)
        self.roots.update(originalANY=any_fd, originalSDK=sdk_fd, originalSource=source_fd)
        self.resources.begin_source_stage()
        self.phase = "STAGING"
        self.source = self.modules["source"].Native56SourceCustody(
            any_fd, sdk_fd, source_fd, self.data["combined"], self.data["SDK"],
            self.deadline, self.checkpoint, self.resources.reserve)
        self.reports["source"] = self.source.stage()
        self.reports["sourceReservations"] = self.resources.finish_source_stage()
        need(self.resources.phase == "OWNED" and self.resources.source_stage_completed and
             not self.processes and not self.dependency_processes,
             "complete serial source phase before any namespace/child admission")
        self.resources.write_json("source-stage.json", self.reports["source"])
        self.phase = "MOUNT"
        self.install_private_view()
        self.phase = "INPUTS"

    def install_private_view(self):
        need(self.view is None and self.resources.source_stage_completed and
             self.resources.phase == "OWNED" and
             self.processes == self.dependency_processes == [],
             "one private view only after complete source, before all children")
        expected = {}
        for name, path in (
                ("root", "/"), ("development", DEVELOPMENT), ("goroot", GOROOT),
                ("module", MODULE), ("usr", "/usr"), ("etc", "/etc"),
                ("preparation", PREPARATION), ("source", SOURCE),
                ("output", OUTPUT), ("cache", CACHE)):
            fd, meta, _ = self.anchor(path, private=name in ("preparation", "source", "output"))
            try:
                expected[name] = {"path": path, "metadata11": meta}
            finally:
                self.files.close_fd(fd)
        self.view = self.modules["mounts"].Native56MountView(
            expected, self.deadline, self.checkpoint)
        installed = self.view.install({
            "sourceStageCompleted": True, "resourcePhase": "OWNED",
            "nativeProcessCount": 0, "dependencyProcessCount": 0})
        mounted, identities = self.view.borrow_roots()
        need(set(mounted) == set(identities) == {"root", "goroot", "module", "source", "preparation"},
             "exact five actual namespace-owned borrowed descriptors")
        current = self.verify_mount()
        need(installed["rootBinding"] == current["rootBinding"] and
             metadata(os.fstat(mounted["root"])) == identities["root"],
             "actual same C instance, named mounted root and unchanged physical full11")
        self.mounted, self.mounted_identities = mounted, identities
        adopted = self.resources.adopt_mounted_root(mounted["root"], current["rootBinding"])
        need(self.resources.roots["root"] == mounted["root"] and
             adopted["freshMountedRootMetadata11"] == identities["root"],
             "resource borrower explicitly adopts only this same mounted root FD")
        self.reports["namespace"] = {"installed": installed, "current": current, "resourceAdoption": adopted,
                                    "oldDescriptorOwner": "aggregate", "newDescriptorOwner": "namespace"}
        self.files.audit(whole=False)

    def model_bindings(self):
        result = {}
        for context in ("SDK", "ANY"):
            pin = self.modules["sequence"].MODEL_PINS[context]
            result[context] = {"pin": copy.deepcopy(pin),
                "exactImportPaths": sorted(self.models.qualified_model_packages(context, pin))}
        return result

    def qualify_model_source_rows(self):
        external, projects = {}, {}
        for command in COMMAND_ORDER:
            context = self.modules["sequence"].COMMANDS[command]["moduleContext"]
            pin = self.modules["sequence"].MODEL_PINS[context]
            view = self.models.command_view(command, pin)
            for item in view["directSources"]:
                self.checkpoint()
                row = thaw(item)
                if row["role"] in ("goroot", "module"):
                    need(row["path"] in self.public_manifest_rows,
                         "every compiled public direct input has exact current admission")
                    external[row["path"]] = row["role"]
                else:
                    need(row["role"] in ("sdk", "any") and row["expectedSource"] is not None,
                         "project direct input retains its selected source-map declaration")
                    name = (".runtime-artifacts/sdk-source/" if row["role"] == "sdk" else "") + row["relativePath"]
                    declared = self.combined["files"][name]
                    need(all(declared[key] == row["expectedSource"][key] for key in ("bytes", "sha256")),
                         "every compiled project path joins the whole staged current map")
                    projects[name] = {"bytes": declared["bytes"], "sha256": declared["sha256"]}
        need(len(external) == 4554 and len(projects) == 576,
             "complete distinct current compiled direct union, no inferred extra closure")
        return {"externalDirectPaths": len(external), "projectDirectPaths": len(projects),
                "totalDirectPaths": 5130, "sourceMaps": copy.deepcopy(self.modules["sequence"].SOURCE_MAPS),
                "metadataDescriptionsAreNotRuntimeAcceptance": True}

    def prepare_inputs(self):
        need(self.phase == "INPUTS", "one source-complete current-input admission")
        self.models = self.modules["models"].load_native56_models(
            self.mounted["preparation"], self.mounted_identities["preparation"],
            self.deadline, self.checkpoint)
        self.reports["models"] = thaw(self.models.physical_read_receipt())
        self.check_model_files()
        self.gnu = self.modules["GNU"].GNU8Observation(
            copy.deepcopy(self.configuration["GNU8"]), self.checkpoint)
        self.reports["GNU_before"] = self.gnu.verify_before()
        need(type(self.gnu.files) is dict and 0 < len(self.gnu.files) <= 256,
             "actual shared GNU ledger fits the stricter fixed native callback bound before children")
        self.public = self.modules["public"].Native56PublicInputs(
            {name: self.mounted[name] for name in ("root", "goroot", "module")},
            {name: self.mounted_identities[name] for name in ("root", "goroot", "module")},
            self.data["publicManifest"], self.data["retainedPublic"],
            self.main_deadline, self.checkpoint)
        self.reports["publicAdmission"] = self.public.admit_all()
        self.public_passes = 1
        manifest = parse(self.data["publicManifest"], CONTROL_FILE_CAP)
        self.public_manifest_rows = {row["path"]: row for row in manifest["rows"]}
        need(len(self.public_manifest_rows) == 4691, "exact fixed admitted public manifest")
        self.owned = self.modules["owned"].Native56OwnedBuildFiles(
            self.resources.output_fd, self.mounted["source"], self.roots["cache"],
            {"output": metadata(os.fstat(self.resources.output_fd)),
             "source": self.mounted_identities["source"],
             "cache": metadata(os.fstat(self.roots["cache"]))},
            self.combined["files"], self.resources.cache_before,
            self.main_deadline, self.checkpoint)
        self.reports["compiledSourceUnion"] = self.qualify_model_source_rows()
        self.reports["assembly"] = self.qualify_assembly_inputs()
        self.qualify_invocation_binaries()
        self.parent_context = self.current_parent_context()
        for command in COMMAND_ORDER:
            context = self.modules["sequence"].COMMANDS[command]["moduleContext"]
            pin = self.modules["sequence"].MODEL_PINS[context]
            expectation = self.modules["mainHelper"].prepare_expected_main(
                self.models, command, pin, self.owned.read_source, self.checkpoint)
            self.command_state[command] = {"main": expectation, "checks": 0, "tools": {},
                                           "policy": None, "audit": None, "bound": False}
        self.reports["beforeDependencyChildren"] = {
            "namespace": self.verify_mount(), "currentPublic": self.public.summary(),
            "wholeModels": self.reports["models"], "sourceUnion": self.reports["compiledSourceUnion"],
            "assembly": self.reports["assembly"], "binaries": copy.deepcopy(self.binary_rows),
            "nativeSwiftRelease": self.reports["release"], "GNU": self.gnu.summary(),
            "source": self.reports["source"], "childrenAtReceipt": 0,
            "runtimeAcceptance": False}
        self.resources.write_json("model-admission.json", self.reports["beforeDependencyChildren"])
        self.guard(force=True)
        feeder_row = self.loaded["osuserFeeder"]["physical"]
        self.osuser_inputs = self.modules["osuserInputs"].Native56OsUserInputs(
            self.mounted["root"], self.mounted_identities["root"], feeder_row["metadata11"],
            self.gnu, self.main_deadline, self.checkpoint)
        self.reports["osuserInputPreparation"] = self.osuser_inputs.prepare()
        adapter = self.modules["osuserAdapter"]
        loaded = self.actual_dependency_pins({**adapter.SOURCE_PINS, "qualifier": adapter.QUALIFIER_PIN})
        self.osuser = adapter.Native56OsUserAdapter(
            self.resources, self.osuser_inputs, self.modules["osuserCollector"], self.modules["f9"],
            self.modules["osuserQualifier"].qualify_owned_original, self.data["osuser"],
            self.environment, loaded, self.checkpoint, self.dependency_processes)
        self.reports["osuser"] = self.osuser.collect()
        cgo_module = self.modules["cgo"]
        self.cgo = cgo_module.Native56CurrentCgo(
            self.models, self.public, self.owned, self.gnu, self.osuser, self.modules["ledger"],
            self.data["sharedGNU"], self.data["osuser"], self.environment,
            self.actual_dependency_pins(cgo_module.DECLARATIONS["sourcePins"]),
            self.main_deadline, self.checkpoint)
        self.reports["Cgo"] = self.cgo.prepare()
        self.finish_input_binding()


    def check_model_files(self):
        need(self.models is not None, "fixed model reader already completed")
        receipt = thaw(self.models.physical_read_receipt())
        need(receipt["fileCount"] == len(receipt["files"]) == 43 and
             receipt["ownedFDsClosed"] is True, "complete actual original model read")
        for row in receipt["files"]:
            self.checkpoint()
            need(type(row) is dict and set(row) == {"path", "pin", "full11"} and
                 row["path"].startswith(PREPARATION + "/models/"),
                 "only exact physically read fixed model members")
            self.no_effect_metadata(row["path"], CONTROL_FILE_CAP, row["full11"])
        return {"members": 43, "currentFull11Exact": True,
                "wholeByteAuthority": "same original fixed reader, not this metadata pass"}

    def current_parent_context(self):
        self.checkpoint()
        namespace = self.verify_mount()
        values = self.files.namespaces()
        need(values["mnt"] == [int(value) for value in namespace["rootBinding"]["mountNamespace"]],
             "actual parent namespace belongs to the installed private view")
        return {"namespaces": values, "status": self.files.proc_status(),
                "privateMountRootBinding": namespace["rootBinding"]}

    def python_alias(self, expected=None):
        need(self.view is not None and self.mount_identity is not None and
             self.resources.mounted_root_binding is not None,
             "fixed Python alias is observed only after the exact private noatime view")
        self.files.tick()
        mount_namespace = os.stat("/proc/self/ns/mnt")
        need([str(mount_namespace.st_dev), str(mount_namespace.st_ino)] ==
             self.mount_identity["mountNamespace"],
             "same current private mount namespace before the fixed alias read")
        fd, parent, lineage = self.files.directory("/usr/bin")
        try:
            self.files.tick()
            before = os.stat("python3", dir_fd=fd, follow_symlinks=False)
            need(stat.S_ISLNK(before.st_mode), "one explicitly declared Python symlink")
            self.files.tick()
            target = os.readlink("python3", dir_fd=fd)
            need(target == "python3.12", "only exact python3 to python3.12 target")
            self.files.tick()
            physical = os.stat("python3.12", dir_fd=fd, follow_symlinks=False)
            need(stat.S_ISREG(physical.st_mode) and physical.st_nlink == 1,
                 "explicit Python target is a physical single-link file")
            self.files.tick()
            after = os.stat("python3", dir_fd=fd, follow_symlinks=False)
            self.files.tick()
            target_after = os.stat("python3.12", dir_fd=fd, follow_symlinks=False)
            self.files.tick()
            need(metadata(before) == metadata(after) and
                 metadata(physical) == metadata(target_after) and
                 metadata(os.fstat(fd)) == parent,
                 "full alias, target and containing directory unchanged in one observation")
        finally:
            self.files.close_fd(fd)
        final, final_parent, final_lineage = self.files.directory("/usr/bin")
        try:
            self.files.tick()
            named_link = metadata(os.stat("python3", dir_fd=final, follow_symlinks=False))
            self.files.tick()
            named_target = metadata(os.stat("python3.12", dir_fd=final, follow_symlinks=False))
            need(final_parent == parent and final_lineage == lineage and
                 named_link == metadata(before) and named_target == metadata(physical),
                 "actual second no-follow alias/target path remains exact")
        finally:
            self.files.close_fd(final)
        row = {"path": "/usr/bin/python3", "target": "python3.12",
               "physicalPath": "/usr/bin/python3.12",
               "linkMetadata11": metadata(before), "targetMetadata11": metadata(physical),
               "lineage": lineage, "authority": "fresh explicit fixed alias observation",
               "historicalConsumedByteClaim": False}
        need(expected is None or row == expected, "the exact newly admitted alias never changes")
        return row

    def qualify_invocation_binaries(self):
        driver_path = GOROOT + "/bin/go"
        admitted = self.public.tool(driver_path)
        need(admitted["path"] == driver_path and admitted["bytes"] <= GO_DRIVER_FILE_CAP,
             "actual complete public driver admission and fixed 32 MiB class")
        raw, current = self.files.read(driver_path, admitted["sha256"], GO_DRIVER_FILE_CAP)
        need(raw[:4] == b"\x7fELF" and current["pin"]["bytes"] == admitted["bytes"] and
             current["metadata11"] == admitted["metadata11"] and
             admitted["gitBlob"] in (None, current["pin"]["gitBlob"]),
             "separate actual whole current driver pin; original reuse row stays unchanged")
        alias = self.python_alias()
        physical = alias["physicalPath"]
        need(physical in self.gnu.files, "fixed physical Python is in the original successful GNU ledger")
        python_old = self.gnu.files[physical]
        need("python" in python_old["roles"] and
             python_old["metadata11"] == alias["targetMetadata11"],
             "exact current original Python executable role and fixed alias target")
        python_raw, python_row = self.files.read(
            physical, python_old["sha256"], CONTROL_FILE_CAP)
        need(python_raw[:4] == b"\x7fELF" and
             python_row["pin"]["bytes"] == python_old["bytes"] and
             python_row["metadata11"] == alias["targetMetadata11"],
             "current complete Python target bytes and full11")
        need(LIBRARY in self.gnu.files, "same explicitly observed policy library")
        library = self.gnu.files[LIBRARY]
        library_raw, library_row = self.files.read(LIBRARY, library["sha256"], CONTROL_FILE_CAP)
        need(library_raw[:4] == b"\x7fELF" and
             library_row["pin"]["bytes"] == library["bytes"] and
             library_row["metadata11"] == library["metadata11"],
             "current complete actual policy library bytes and full11")
        self.binary_rows = {
            "driver": {"path": driver_path, "pin": current["pin"], "metadata11": current["metadata11"]},
            "python": {"path": "/usr/bin/python3", "pin": python_row["pin"],
                       "physicalPath": physical, "metadata11": python_row["metadata11"], "alias": alias},
            "library": {"path": LIBRARY, "pin": library_row["pin"], "metadata11": library_row["metadata11"]},
            "originalPublicDriverAdmission": admitted,
            "oldPublicGitBlobNeverRewritten": True}
        self.python_alias(alias)

    def recheck_binaries(self):
        for name in ("driver", "library"):
            expected = self.binary_rows[name]
            row = self.files.metadata_row(expected["path"])
            need(row["pin"] == expected["pin"] and row["metadata11"] == expected["metadata11"],
                 "same current whole-admitted invocation input")
        python = self.binary_rows["python"]
        row = self.files.metadata_row(python["physicalPath"])
        need(row["pin"] == python["pin"] and row["metadata11"] == python["metadata11"],
             "same current whole-admitted Python target")
        self.python_alias(python["alias"])
        current_driver = self.public.tool(self.binary_rows["driver"]["path"])
        need(current_driver == self.binary_rows["originalPublicDriverAdmission"],
             "initial driver proof remains unchanged after current byte observations")
        return {"driver": self.binary_rows["driver"], "python": python,
                "library": self.binary_rows["library"], "currentFull11Exact": True}

    def qualify_assembly_inputs(self):
        initial = set()
        for command in COMMAND_ORDER:
            context = self.modules["sequence"].COMMANDS[command]["moduleContext"]
            model_pin = self.modules["sequence"].MODEL_PINS[context]
            for row in self.models.command_view(command, model_pin)["directSources"]:
                if "SFiles" in row["metadataFields"] and row["path"].endswith(".s"):
                    initial.add(row["path"])
        need(len(initial) == 73, "exact actual-model union of 73 Go assembler roots")
        declared = set(self.public_manifest_rows)
        queue, visited, edges, generated_headers = sorted(initial), {}, [], []
        while queue:
            self.checkpoint()
            path = queue.pop(0)
            if path in visited:
                continue
            need(path in declared and len(visited) < 256,
                 "assembler closure only within fixed admitted source/support paths")
            raw, row = self.public.read(path, CONTROL_FILE_CAP)
            visited[path] = {"path": path, "current": row,
                             "currentRawPin": whole_pin(raw),
                             "initialAdmissionPreserved": True}
            text_value = raw.decode("utf-8", "strict")
            found = 0
            for number, line in enumerate(text_value.splitlines(), 1):
                self.checkpoint()
                if not re.match(r"^\s*#\s*include\b", line):
                    continue
                match = re.fullmatch(r'\s*#\s*include\s+(?:"([^"]+)"|<([^>]+)>)\s*(?://[^\r\n]*)?', line)
                need(match is not None, "complete literal Go assembler include, no macro filename")
                name = match.group(1) or match.group(2)
                need(0 < len(name) <= 256 and re.fullmatch(r"[A-Za-z0-9_./-]+", name) and
                     not name.startswith("/") and
                     str(PurePosixPath(name)) == name and
                     not any(part in ("", ".", "..") for part in name.split("/")) and
                     "\\" not in name and "\0" not in name,
                     "bounded relative literal include")
                found += 1
                need(found <= 64 and len(edges) + len(generated_headers) < 4096,
                     "unchanged bounded include occurrence closure")
                if name == "go_asm.h":
                    generated_headers.append({"source": path, "line": number, "include": name,
                        "authority": "actual generated body required by later owned build audit"})
                    continue
                candidates = [str(PurePosixPath(path).parent / name), GOROOT + "/pkg/include/" + name]
                actual = sorted(set(candidate for candidate in candidates if candidate in declared))
                need(actual, "every literal original include has at least one fixed declared source")
                edges.append({"source": path, "line": number, "include": name, "candidates": actual,
                              "compilerSearchOrderClaim": False})
                for candidate in actual:
                    if candidate not in visited and candidate not in queue:
                        queue.append(candidate)
        return {"schema": "pinkha-native56-current-assembler-include-closure-v1",
                "initialGoAssemblyRoots": sorted(initial), "visited": list(visited.values()),
                "edges": edges, "generatedHeaderObligations": generated_headers,
                "historical60RootProofPromoted": False, "gnuCapitalSOwnedByCgo": True,
                "compilerSearchOrderClaim": False, "runtimeAcceptance": False}

    def compact_source_summary(self):
        return {"files": 1742, "bytes": 18652385,
                "maps": copy.deepcopy(self.modules["sequence"].SOURCE_MAPS),
                "sourceStageCompleted": self.resources.source_stage_completed,
                "audits": copy.deepcopy(self.source.audits),
                "completeOriginalCandidatesPreserved": True,
                "prospectiveW3SourceWasNotSubstituted": True}

    def finish_input_binding(self):
        need(self.public_passes == 1 and self.cgo is not None and
             self.cgo.summary().get("prepared") is True and
             len(self.dependency_processes) == 7 and all(normal(row) for row in self.dependency_processes),
             "all prerequisite inputs and seven actual original observations closed")
        self.recheck_binaries()
        self.check_model_files()
        self.files.audit(whole=False)
        self.verify_mount()
        self.guard(force=True)
        original_release = self.reports["release"]["originalQualifiedInputs"]
        gnu_qualification = self.gnu.qualified_original
        admission = {"schema": "pinkha-native56-complete-input-admission-v1",
            "status": "CURRENT_INPUTS_CLOSED_BEFORE_NATIVE_COMMANDS",
            "ownerSource": self.source_pin, "actualEntry": self.actual_entry,
            "configuration": self.configuration_pin,
            "loadedControls": {key: value["pin"] for key, value in self.loaded.items()},
            "dataPins": {key: value["pin"] for key, value in self.data_rows.items()},
            "source": self.compact_source_summary(), "modelPhysicalRead": self.reports["models"],
            "compiledSourceUnion": self.reports["compiledSourceUnion"],
            "publicAdmission": self.public.summary(), "publicCompletePasses": self.public_passes,
            "initialPublicEvidence": self.public_evidence(),
            "assemblerClosure": self.reports["assembly"],
            "GNU8": self.gnu.summary(), "GNUOriginalQualification": gnu_qualification,
            "nativeSwiftRelease": original_release, "rootOwnershipRelease": self.root_release_pin,
            "namespace": self.view.summary(), "resources": self.resources.observations(),
            "binaries": copy.deepcopy(self.binary_rows), "osUser": self.osuser.summary(),
            "Cgo": self.cgo.summary(), "closedEnvironment": dict(self.environment),
            "nativeProcessCount": 0, "nativeEventsCounted": 0,
            "standaloneRuntimeAcceptance": False}
        self.input_record = self.resources.write_json("input-admission.json", admission)
        self.input_raw, self.input_physical = self.resources.read_owned_file(
            "input-admission.json", CONTROL_FILE_CAP)
        need(parse(self.input_raw, CONTROL_FILE_CAP) == admission and
             whole_pin(self.input_raw) ==
             {key: self.input_record["physical"][key] for key in ("gitBlob", "bytes", "sha256")},
             "complete actual retained input receipt, never a future hash")
        self.binding = {
            "schema": "pinkha-native56-actual-runtime-binding-v1",
            "metadataQualification": DATA["metadataQualification"]["pin"],
            "inputQualification": whole_pin(self.input_raw),
            "gnuQualification": whole_pin(canonical(gnu_qualification)),
            "nativeSwiftReleaseQualification": whole_pin(canonical(original_release)),
            "rootOwnershipRelease": self.root_release_pin, "ownerSource": self.source_pin,
            "moduleModels": self.model_bindings(), "controlPins": copy.deepcopy(self.control_pins),
            "sourceMaps": copy.deepcopy(self.modules["sequence"].SOURCE_MAPS),
            "driver": {"path": self.binary_rows["driver"]["path"], "pin": self.binary_rows["driver"]["pin"]},
            "python": {"path": "/usr/bin/python3", "pin": self.binary_rows["python"]["pin"]},
            "resourcePolicy": copy.deepcopy(self.resource_policy)}
        self.modules["sequence"]._bound_inputs(self.binding)
        self.models.check_binding(self.binding)
        self.phase = "READY"

    def assert_invocation_binding(self, binding):
        need(self.phase == "READY" and not self.sequence_entered and
             binding == self.binding and not self.processes and
             len(self.dependency_processes) == 7 and all(normal(row) for row in self.dependency_processes),
             "one actual invocation after all retained prerequisite proof")
        raw, _physical = self.resources.read_owned_file("input-admission.json", CONTROL_FILE_CAP)
        need(raw == self.input_raw and whole_pin(raw) == binding["inputQualification"],
             "whole retained input admission exactly equals this invocation")
        need(self.files.metadata_row(OWNER_PATH)["pin"] == binding["ownerSource"] and
             whole_pin(canonical(self.gnu.qualified_original)) == binding["gnuQualification"] and
             whole_pin(canonical(self.reports["release"]["originalQualifiedInputs"])) ==
             binding["nativeSwiftReleaseQualification"] and
             self.root_release_pin == binding["rootOwnershipRelease"],
             "current self-source and actual completed original qualifications")
        self.models.check_binding(binding)
        self.verify_mount()
        self.recheck_binaries()
        self.sequence_entered = True
        self.phase = "COMMANDS"
        return None

    def guard(self, admission=False, force=False):
        self._deadline()
        need(not self.failed and self.resources is not None and
             self.resources.phase in ("OWNED", "FINALIZING") and
             self.resources.source_stage_completed,
             "no native child while source staging or after a failed owner")
        self._resource_busy = True
        try:
            value = self.resources.guard(admission=admission, force=force)
            self.last_resource_check = time.monotonic()
        finally:
            self._resource_busy = False
        if self.active_command is not None and self.launch_pending:
            # f9 calls observe after creating its exact folder and immediately
            # before Popen. This is the fresh path/namespace launch join.
            self.verify_launch_anchors(self.active_command)
            self.launch_pending = False
        elif (self.active_command is not None and
              self.active_command not in self.closed_launch_checked and
              len(self.processes) == COMMAND_ORDER.index(self.active_command) + 1 and
              normal(self.processes[-1])):
            self.verify_launch_anchors(self.active_command)
            self.closed_launch_checked.add(self.active_command)
        return value

    def verify_launch_anchors(self, command):
        need(self.resources.phase == "OWNED" and self.source.phase == "STAGED" and
             command in COMMAND_ORDER and self.view is not None,
             "actual stage/mount owner still precedes this path-based f9")
        current = self.verify_mount()
        need(current["rootBinding"] == self.reports["namespace"]["current"]["rootBinding"],
             "same exact installed private namespace at launch/observation")
        for name, path, expected in (
            ("output", OUTPUT, self.resources.output_identity[:5]),
            ("source", SOURCE, self.mounted_identities["source"][:5]),
            ("preparation", PREPARATION, self.preparation_identity[:5]),
            ("cache", CACHE, self.resources.original_roots["cache"][:5])):
            fd, meta, _ = self.anchor(path, private=name != "cache")
            try:
                need(meta[:5] == expected, "same actual named resource/source/control/cache owner")
            finally:
                self.files.close_fd(fd)
        context = self.modules["sequence"].COMMANDS[command]["moduleContext"]
        path = SDK_SOURCE if context == "SDK" else SOURCE
        fd, _meta, _ = self.anchor(path, private=True)
        self.files.close_fd(fd)
        self.files.metadata_row(self.loaded["loopback"]["path"])
        self.files.metadata_row(self.loaded["osuserFeeder"]["path"])
        self.recheck_binaries()

    def qualified_model_packages(self, context, pin):
        return self.models.qualified_model_packages(context, pin)

    def qualified_command_packages(self, command, pin):
        return self.models.qualified_command_packages(command, pin)

    def recheck_command_inputs(self, command, binding):
        need(self.phase == "COMMANDS" and binding == self.binding and
             command in self.command_state, "one actual selected command")
        state = self.command_state[command]
        need(state["checks"] in (0, 1), "one before and one after input pass per command")
        if state["checks"] == 0:
            need(self.active_command is None and
                 len(self.processes) == COMMAND_ORDER.index(command),
                 "serial next original f9 command only")
            self.active_command = command
            self.parent_context = self.current_parent_context()
        else:
            need(self.active_command == command and state["audit"] is not None and
                 len(self.processes) == COMMAND_ORDER.index(command) + 1 and normal(self.processes[-1]),
                 "same completed command before its after-pass")
        self.verify_launch_anchors(command)
        self.source.audit(command + ("-before" if state["checks"] == 0 else "-after"),
                          allow_runtime_atime=False)
        self.check_model_files()
        self.files.audit(whole=False)
        self.cgo.recheck_sources()
        self.gnu._audit_inputs()
        state["checks"] += 1
        if state["checks"] == 1:
            self.launch_pending = True

    def persist_command(self, path, value):
        need(self.active_command is not None and
             Path(path).parent == Path(OUTPUT) / self.active_command,
             "only actual active original f9 journal")
        return self.resources.persist_command(path, value)

    def read_original_log(self, path, maximum):
        return self.resources.read_original_log(path, maximum)

    def bind_closed_work(self, command, raw):
        state = self.command_state[command]
        if state["bound"]:
            return state["work"]
        need(len(self.processes) == COMMAND_ORDER.index(command) + 1 and
             normal(self.processes[-1]), "same normally closed f9 row before WORK admission")
        # Only the source-grounded two exact global records establish WORK.
        lines = raw.splitlines()
        need(len(lines) >= 2, "complete original build prelude")
        completed, work = 0, None
        for number, line in enumerate(lines[:2], 1):
            event = parse(line, 65536)
            completed, work = self.modules["ledger"].admit_global_build_prelude(
                event, number, completed, work, self.environment["GOTMPDIR"])
        need(completed == 2 and type(work) is str, "actual complete owned WORK prelude")
        self.owned.bind_command(command, work, self.processes[-1])
        state.update(bound=True, work=work)
        return work

    def qualify_loopback_receipt(self, command, binding, logical, environment, row):
        need(binding == self.binding and environment == self.environment and
             row is self.processes[-1] and normal(row), "same original qualified f9 boundary")
        raw = self.read_original_log(Path(OUTPUT) / command / "original.log", 16 * MIB)
        self.bind_closed_work(command, raw)
        originals = {}
        for name in ("started.json", "result.json"):
            body, physical = self.resources.read_owned_file(command + "/" + name, CONTROL_FILE_CAP)
            originals[name] = parse(body, CONTROL_FILE_CAP)
        need(originals["result.json"] == row and
             originals["started.json"]["pid"] == row["pid"] == row["pgid"] and
             originals["started.json"]["argv"] == row["argv"] and
             originals["started.json"]["cwd"] == row["cwd"] and
             hashlib.sha256(raw).hexdigest() == row["logSHA256"],
             "whole original start/result/log independently join the returned actual row")
        policy_raw, pin, custody = self.owned.read_policy_receipt(command)
        expected = {"command": command, "argv": list(logical), "environment": dict(environment),
                    "originalF9": copy.deepcopy(row), "driver": copy.deepcopy(self.binary_rows["driver"]),
                    "library": copy.deepcopy(self.binary_rows["library"]),
                    "parentNamespaces": self.parent_context["namespaces"],
                    "parentStatus": self.parent_context["status"],
                    "outputMetadata11": metadata(os.fstat(self.resources.output_fd))}
        result = self.modules["loopbackQualifier"].qualify_native_loopback(
            policy_raw, pin, custody, expected, self.checkpoint)
        need(type(result) is dict and set(result) == {"receipt", "qualification"} and
             result["qualification"]["runtimeAcceptance"] is False,
             "actual pure complete policy qualification; receipt alone is not runtime credit")
        self.command_state[command]["policy"] = result
        return copy.deepcopy(result["receipt"])


    def verify_mount(self):
        need(self.view is not None and self.mount_verifications < 32,
             "bounded same-instance complete private mount verifications")
        value = self.view.verify()
        root = value["rootBinding"]
        need(self.mount_identity is None or root == self.mount_identity,
             "one installed current mount namespace/root binding")
        if self.mount_identity is None:
            self.mount_identity = copy.deepcopy(root)
        self.mount_verifications += 1
        return value

    def public_evidence(self):
        # The exact source-pinned reader exposes this existing non-I/O row-copy
        # helper. Export the initial admission records without calling file()
        # 4,691 more times or consuming a fourth complete metadata traversal.
        need(self.public is not None and self.public.summary()["allDeclaredPathsAdmitted"] is True and
             set(self.public._files) == set(self.public_manifest_rows),
             "only the complete actual existing reader's initial admission ledger")
        namespaces, namespace_index, rows = [], {}, []
        for path in sorted(self.public_manifest_rows):
            self.checkpoint()
            original = self.public._row_copy(path)
            need(original["path"] == path and original["schema"] ==
                 "pinkha-native56-public-input-file-v1", "owned initial public proof row")
            line = []
            for item in original.pop("lineage"):
                key = canonical(item)
                index = namespace_index.get(key)
                if index is None:
                    need(len(namespaces) < 16384, "bounded factored actual namespace observations")
                    index = len(namespaces)
                    namespaces.append(item)
                    namespace_index[key] = index
                line.append(index)
            rows.append({**original, "lineageIndices": line})
        need(len(rows) == 4691, "complete exact initial public proof membership")
        result = {"schema": "pinkha-native56-initial-public-evidence-v1",
                  "readerSource": CONTROLS["public"]["pin"],
                  "manifest": DATA["publicManifest"]["pin"],
                  "initialRows": rows, "actualNamespaceRows": namespaces,
                  "returnedRowsPreserveInitialGitBlobAndAdmission": True,
                  "currentAdditionalObservationClaim": False}
        need(len(canonical(result)) <= 6 * MIB,
             "finite factored complete admission evidence within original receipt cap")
        return result

    def tool_observation(self, command, path):
        state = self.command_state[command]
        need(self.active_command == command and type(path) is str,
             "tool belongs to the current closed original command audit")
        if path in state["tools"]:
            return copy.deepcopy(state["tools"][path])
        if path.startswith(GOROOT + "/pkg/tool/linux_arm64/"):
            need(path.rsplit("/", 1)[1] in ("compile", "asm", "link", "vet", "cgo"),
                 "only exact original Go action tools")
            row = self.public.tool(path)
            value = {"path": path, "originalCurrentAdmission": row,
                     "currentByteAndMetadataQualified": True,
                     "toolOrigin": "one current public reader",
                     "wholeByteReadClaimForThisMetadataCall": False}
        else:
            rows = self.gnu.files
            need(path in rows and set(rows[path]["roles"]) &
                 {"driver", "cc1", "as", "collect2", "ld"},
                 "only already-admitted original GNU executable roles")
            value = {"path": path, "originalCurrentAdmission": copy.deepcopy(rows[path]),
                     "currentByteAndMetadataQualified": True,
                     "toolOrigin": "one original-success/current-pair GNU8 reader",
                     "wholeByteReadClaimForThisMetadataCall": False}
        need(len(state["tools"]) < 64, "bounded current distinct tool observations")
        state["tools"][path] = value
        return copy.deepcopy(value)

    def qualify_complete_build_trace(self, command, raw, trace, model_pin, binding):
        need(binding == self.binding and self.active_command == command and
             command in self.command_state and self.command_state[command]["audit"] is None and
             self.command_state[command]["policy"] is not None,
             "one complete current-context build audit after its actual policy/original row")
        work = self.bind_closed_work(command, raw)
        module = self.fresh_module("auditor", command.replace("-", "_"))
        context = {
            "checkpoint": self.checkpoint,
            "read": self.owned.read_generated,
            "keep": self.owned.keep_generated,
            "artifact": self.owned.artifact,
            "tool": lambda path: self.tool_observation(command, path),
            "cgo": self.cgo}
        observed = module.audit(
            self.models, command, model_pin, dict(self.environment), raw, trace,
            self.modules["ledger"], self.modules["mainHelper"], self.command_state[command]["main"],
            list(self.gnu.files.values()), context, self.deadline)
        need(type(observed) is dict and observed["schema"] == "pinkha-native56-observed-build-audit-v1" and
             observed["command"] == command and observed["model"] == model_pin and
             observed["workDirectory"] == work and
             observed["standaloneRuntimeAcceptance"] is False and
             observed["normalReleasedBuildCacheHitsAllowed"] is True and
             observed["testResultCacheDisabled"] is True and
             observed["currentGNUProof"]["actualGeneratedInputsQualified"] is True,
             "complete actual source-pinned auditor return, including its current Cgo callback")
        need(self.public.summary()["allDeclaredPathsAdmitted"] is True and
             self.resources.source_stage_completed is True and
             self.source.audits[-1]["allSourceBytesExact"] is True and
             self.source.audits[-1]["runtimeReadAtimeAllowed"] is False and
             self.reports["compiledSourceUnion"]["totalDirectPaths"] == 5130,
             "actual complete admitted source/current metadata model join")
        result = {"schema": "pinkha-native56-complete-build-audit-v1",
            "command": command, "moduleContext": observed["moduleContext"], "model": dict(model_pin),
            "packageIdentitySHA256": observed["packageIdentitySHA256"], "workDirectory": work,
            "allRawLogActionsAccounted": True,
            "sourceByteClosureQualified": True, "goToolActionsQualified": True,
            "cgoGNUActionsQualified": True, "cacheAttributionQualified": True,
            "proof": observed,
            "proofAuthority": {"auditor": CONTROLS["auditor"]["pin"],
                              "currentCgo": CONTROLS["cgo"]["pin"],
                              "ownedFiles": CONTROLS["owned"]["pin"],
                              "publicReader": CONTROLS["public"]["pin"]},
            "followingCommandAfterPassStillRequired": True,
            "completeFreshCompileCoverageClaim": False,
            "hermeticGNUOrAnalyzerIOClaim": False,
            "standaloneRuntimeAcceptance": False}
        self.command_state[command]["audit"] = result
        return copy.deepcopy(result)

    def retain_command_evidence(self, command, result):
        state = self.command_state[command]
        need(self.active_command == command and state["checks"] == 2 and
             command in self.closed_launch_checked and state["audit"] == result["buildAudit"] and
             state["policy"]["receipt"] == result["loopbackPolicy"],
             "same complete command, both current passes and normal original closure")
        complete = {**copy.deepcopy(result),
                    "physicalPolicyQualification": copy.deepcopy(state["policy"]["qualification"]),
                    "beforeAndAfterSourcePasses": [copy.deepcopy(row) for row in self.source.audits
                        if row["label"] in (command + "-before", command + "-after")],
                    "currentToolObservations": copy.deepcopy(state["tools"]),
                    "originalsAreRetainedInOwnedWorkAndF9Paths": True}
        record = self.resources.retain_command_evidence(command, complete)
        raw, physical = self.resources.read_owned_file(command + "/qualification.json", CONTROL_FILE_CAP)
        need(parse(raw, CONTROL_FILE_CAP) == complete and
             whole_pin(raw) == {key: record["physical"][key] for key in ("gitBlob", "bytes", "sha256")},
             "whole original command qualification is durably retained and read back")
        state["retained"] = physical
        self.active_command = None
        self.launch_pending = False
        return copy.deepcopy(physical)

    def recheck_all_inputs_and_source(self, binding):
        need(binding == self.binding and self.phase == "COMMANDS" and
             self.active_command is None and len(self.processes) == 4 and
             all(normal(row) for row in self.processes) and
             all(self.command_state[command]["checks"] == 2 and
                 self.command_state[command].get("retained") for command in COMMAND_ORDER),
             "all four exact native groups and their current evidence close before final input work")
        self.reports["sourceFinalBeforeReceipts"] = self.source.audit(
            "commands-closed-before-final-receipts", allow_runtime_atime=False)
        need(self.public_passes == 1, "one mandatory commands-closed full public metadata pass")
        self.reports["publicAfterCommands"] = self.public.audit()
        self.public_passes = 2
        self.reports["CgoAfterCommands"] = self.cgo.audit_retained()
        self.check_model_files()
        self.recheck_binaries()
        self.files.audit(whole=True)
        self.verify_mount()
        need(self.gnu.needs_after is True, "same original GNU pair closes once after all child work")
        self.reports["GNU_after"] = self.gnu.verify_after()
        need(self.gnu.summary()["completedPairs"] == 1 and self.gnu.summary()["failed"] is False,
             "complete original single GNU current-input pair")
        self.guard(force=True)
        self.resources.write_json("source-final.json", {
            "source": self.compact_source_summary(), "public": self.public.summary(),
            "currentGeneratedAndCgo": self.reports["CgoAfterCommands"],
            "GNU": self.gnu.summary(), "namespace": self.view.summary(),
            "allActualOriginalGroupsClosed": True, "standaloneRuntimeAcceptance": False})
        self.final_inputs_done = True
        self.phase = "FINAL_READY"

    def final_input_check(self):
        need(self.final_inputs_done and self.public_passes == 2 and self.phase == "FINALIZING",
             "one complete current audit after both immutable final receipts")
        self.reports["sourceAfterReceipts"] = self.source.audit(
            "after-both-final-receipts", allow_runtime_atime=False)
        self.reports["publicAfterReceipts"] = self.public.audit()
        self.public_passes = 3
        self.reports["CgoAfterReceipts"] = self.cgo.audit_retained()
        self.check_model_files()
        self.recheck_binaries()
        self.files.audit(whole=False)
        self.reports["GNUAfterReceipts"] = {
            "inputs": self.gnu._audit_inputs(), "controls": self.gnu.audit_controls(),
            "summary": self.gnu.summary()}
        need(self.gnu.summary()["completedPairs"] == 1 and self.gnu.needs_after is False and
             self.gnu.summary()["controlReadBytes"] <= 64 * MIB and
             len(self.source.audits) == 11,
             "single GNU budget/pair and exact eleven whole staged-source audits")
        self.reports["namespaceAfterReceipts"] = self.verify_mount()
        self.guard(force=True)
        return None

    def final_summary(self, sequence):
        need(self.final_inputs_done and self.phase == "FINAL_READY" and
             sequence["selectedEvents"] == 56 and sequence["selectedParents"] == 24 and
             sequence["selectedChildren"] == 32 and len(sequence["commands"]) == 4,
             "actual exact event cohort before owner finalization")
        compact = []
        for item in sequence["commands"]:
            command = item["command"]
            compact.append({"command": command, "moduleContext": item["moduleContext"],
                "packageIdentitySHA256": item["packageIdentitySHA256"],
                "originalOwnedCommand": item["originalOwnedCommand"],
                "events": item["events"],
                "qualification": self.command_state[command]["retained"],
                "actualOriginalEvidenceStillRequired": True})
        self.resources.enter_finalization()
        self.phase = "FINALIZING"
        provisional = {
            "schema": "pinkha-native56-owner-primary-v1",
            "status": "PROVISIONAL_NATIVE56_OWNER_RESULT",
            "ownerSource": self.source_pin, "actualEntry": self.actual_entry,
            "inputQualification": self.input_physical, "binding": copy.deepcopy(self.binding),
            "commands": compact, "nativeParents": 24, "nativeChildren": 32,
            "nativeEvents": 56, "osUserObservations": self.osuser.summary(),
            "source": self.compact_source_summary(), "public": self.public.summary(),
            "currentCgo": self.cgo.summary(), "GNU": self.gnu.summary(),
            "resources": self.resources.observations(), "namespace": self.view.summary(),
            "controlPins": {key: value["pin"] for key, value in self.loaded.items()},
            "sourceScope": "frozen current SDK838 plus ANY904; exact selected1742 source maps",
            "initialEnvironment": dict(self.environment), "inheritedResourceLimits": self.inherited_limits,
            "inheritedAndRetainedEntryUmask": self.entry_umask,
            "finalPostwriteAuditsAndDescriptorClosureStillRequired": True,
            "standaloneRuntimeAcceptance": False}
        terminal = {
            "schema": "pinkha-native56-owner-terminal-v1",
            "status": "PROVISIONAL_NATIVE56_TERMINAL",
            "ownerSource": self.source_pin, "inputQualification": whole_pin(self.input_raw),
            "nativeCommands": 4, "nativeParents": 24, "nativeChildren": 32,
            "nativeEvents": 56, "dependencyObservations": 7,
            "allOriginalF9RowsNormal": all(normal(row) for row in self.processes + self.dependency_processes),
            "originalSuccessfulJobStillRequired": True, "standaloneRuntimeAcceptance": False}
        final = self.resources.final_retention(provisional, terminal, self.final_input_check)
        need(self.public_passes == 3 and self.gnu.summary()["completedPairs"] == 1,
             "all mandatory complete after-write input gates returned successfully")
        self.final_retention = final
        self.phase = "RETAINED"
        return final

    def perform(self):
        self.load_entry()
        self.admit_and_stage()
        self.prepare_inputs()
        sequence = self.modules["sequence"].run_bound_commands(
            self, self.modules["f9"], self.modules["ledger"], copy.deepcopy(self.binding))
        need(sequence["status"] == "COMMAND_SEQUENCE_CLOSED_OWNER_FINALIZATION_REQUIRED",
             "same actual sequence returned only after its concrete final callback")
        return self.final_summary(sequence)

    def failure_evidence(self, error):
        # Never start a child or retry a command here. Attempt the same single
        # GNU after-pass only while its original work guard is still available.
        after_error = None
        if self.gnu is not None and self.gnu.needs_after:
            try:
                self.reports["GNUFailureAfter"] = self.gnu.verify_after()
            except BaseException as current:
                after_error = {"type": type(current).__name__, "message": str(current)[:1024]}
        self.failed = True
        retained = None
        if self.resources is not None and self.resources.output_fd is not None:
            try:
                retained = self.resources.failure_retention(
                    error, self.phase, self.processes, self.dependency_processes)
            except BaseException as current:
                self.cleanup_errors.append({"phase": "failure-retention",
                    "type": type(current).__name__, "message": str(current)[:1024]})
        return {"status": "FAIL_NATIVE56_PRESERVED", "phase": self.phase,
                "error": {"type": type(error).__name__, "message": str(error)[:2048]},
                "GNUAfterError": after_error,
                "GNUConstructorCustody": plain(getattr(error, "gnu_reader_custody", None)),
                "retainedFailure": retained,
                "originalNativeRows": copy.deepcopy(self.processes),
                "originalDependencyRows": copy.deepcopy(self.dependency_processes),
                "standaloneRuntimeAcceptance": False}

    def close(self, successful):
        need(type(successful) is bool and not self.closed, "one aggregate closure")
        self.phase = "CLOSING"
        # Dependency consumers close before any borrowed namespace/resource
        # roots. Every exception is fatal; no cleanup result rewrites failure.
        for name in ("osuser_inputs", "gnu", "public", "owned", "source", "resources", "view"):
            component = getattr(self, name, None)
            if component is None:
                continue
            try:
                if name == "source":
                    report = component.finish() if successful else component.abort()
                else:
                    report = component.close()
                self.cleanup_reports.append({"component": name, "report": plain(report)})
                if name == "gnu":
                    need(type(report) is dict and
                         report.get("schema") == "pinkha-gnu8-observation-reader-close-v1" and
                         report.get("closed") is True and
                         type(report.get("descriptorCustody")) is dict,
                         "whole close result from the single concrete GNU8 reader")
                    custody = report["descriptorCustody"]
                    need(custody.get("schema") == "pinkha-gnu8-reader-descriptor-custody-v2" and
                         custody.get("closed") is True and custody.get("allClosed") is True and
                         custody.get("ownedDescriptors") == 0 and
                         custody.get("pendingRegistration") is False and
                         custody.get("uncertainDescriptors") == [] and custody.get("closeErrors") == [] and
                         type(custody.get("coreResolverCustody")) is dict and
                         custody["coreResolverCustody"].get("allClosed") is True and
                         custody["coreResolverCustody"].get("untransferredDescriptors") == [],
                         "positive Reader and retained-core descriptor closure without uncertain retry")
                    if successful:
                        need(report.get("failed") is False and custody.get("failed") is False and
                             custody["coreResolverCustody"].get("failed") is False and
                             report.get("completedPairs") == 1 and report.get("awaitingAfter") is False,
                             "successful owner preserves the one complete current GNU8 pair")
                if name == "view":
                    need(type(report) is dict and report.get("status") == "CLOSED" and
                         report.get("allFDsClosed") is True and
                         report.get("ownedDescriptors") == 0 and
                         report.get("closeErrors") == [] and report.get("unresolvedCustody") == [],
                         "positive namespace closure; a failed or uncertain view remains fatal")
            except BaseException as error:
                self.cleanup_errors.append({"component": name, "type": type(error).__name__,
                                            "message": str(error)[:1024]})
                if name == "source":
                    try:
                        component.abort()
                    except BaseException as second:
                        self.cleanup_errors.append({"component": "source-abort",
                            "type": type(second).__name__, "message": str(second)[:1024]})
        try:
            self.cleanup_reports.append({"component": "owner-files", "report": self.files.close()})
        except BaseException as error:
            self.cleanup_errors.append({"component": "owner-files",
                "type": type(error).__name__, "message": str(error)[:1024]})
        self.closed = True
        need(not self.cleanup_errors, "all concrete borrowers and descriptor owners close positively")
        return {"components": copy.deepcopy(self.cleanup_reports),
                "oldAndNewResourceRootOwnersClosed": True,
                "originalOutputAndCacheNotDeleted": True}

def only_standard_descriptors(deadline):
    """Bounded self-only closure witness; never closes an unknown descriptor."""
    need(callable(deadline), "existing final or entry deadline")
    deadline()
    old = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
    fd = None
    try:
        fd = os.open("/proc/self/fd", os.O_RDONLY | os.O_DIRECTORY |
                     os.O_NOFOLLOW | os.O_CLOEXEC)
        observed = []
        with os.scandir(fd) as iterator:
            for entry in iterator:
                deadline()
                need(len(observed) < 256 and entry.name.isascii() and entry.name.isdecimal(),
                     "bounded actual self descriptor census")
                observed.append(int(entry.name))
        # The scandir duplicate has closed. The one retained census directory
        # is the only extra open descriptor permitted at this instant.
        for number in sorted(set(observed)):
            if number in (0, 1, 2, fd):
                continue
            try:
                fcntl.fcntl(number, fcntl.F_GETFD)
            except OSError as error:
                need(error.errno == errno.EBADF, "positive closed temporary census descriptor")
            else:
                raise RuntimeError("native56 owner: unaccounted live descriptor after custody closure")
        need({0, 1, 2, fd} <= set(observed), "all actual standard and owned census descriptors seen")
    finally:
        try:
            if fd is not None:
                os.close(fd)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, old)
    deadline()
    return {"onlyStandardDescriptorsRemain": True, "unknownDescriptorsClosed": 0,
            "observedDescriptorEntries": len(observed)}

_OWNER_ENTERED = False

def run_installed_owner(actual_entry):
    global _OWNER_ENTERED
    need(not _OWNER_ENTERED, "one actual owner entry, never retry/reuse output")
    _OWNER_ENTERED = True
    owner, outcome, failure = None, None, None
    final_limit = actual_entry.get("mainDeadline", 0) + FINAL_SECONDS if type(actual_entry) is dict else 0

    def final_deadline():
        need(type(final_limit) in (int, float) and math.isfinite(final_limit) and
             time.monotonic() < final_limit, "original bounded owner finalization deadline")
        return None

    try:
        owner = Native56Owner(actual_entry)
        only_standard_descriptors(owner.deadline)
        outcome = owner.perform()
    except BaseException as error:
        if owner is not None:
            try:
                failure = owner.failure_evidence(error)
            except BaseException as retention_error:
                owner.failed = True
                failure = {"status": "FAIL_NATIVE56_FAILURE_RETENTION",
                    "error": {"type": type(error).__name__, "message": str(error)[:2048]},
                    "retentionError": {"type": type(retention_error).__name__,
                                       "message": str(retention_error)[:1024]},
                    "phase": owner.phase, "standaloneRuntimeAcceptance": False}
        else:
            failure = {"status": "FAIL_NATIVE56_BEFORE_EFFECT", "phase": "ENTRY",
                       "error": {"type": type(error).__name__, "message": str(error)[:2048]},
                       "standaloneRuntimeAcceptance": False}
    if owner is not None:
        try:
            closed = owner.close(successful=failure is None)
        except BaseException as error:
            failure = {"status": "FAIL_NATIVE56_CLOSURE", "earlierFailure": failure,
                       "error": {"type": type(error).__name__, "message": str(error)[:2048]},
                       "cleanupErrors": copy.deepcopy(owner.cleanup_errors),
                       "standaloneRuntimeAcceptance": False}
            closed = None
    else:
        closed = None
    closure_frame = None
    if owner is not None:
        try:
            # The same bounded frame preserves failed cleanup reports too.
            # No cleanup result may change an earlier failure into success.
            final_deadline()
            closure_value = closed if closed is not None else {
                "components": copy.deepcopy(owner.cleanup_reports),
                "cleanupErrors": copy.deepcopy(owner.cleanup_errors),
                "allComponentsClosed": False}
            closure_raw = canonical(closure_value)
            need(len(closure_raw) <= 2 * MIB, "bounded complete component closure evidence")
            closure_gzip = gzip.compress(closure_raw, compresslevel=9, mtime=0)
            need(len(closure_gzip) <= 48 * 1024, "bounded final compressed closure frame")
            closure_frame = {"format": "deterministic-gzip-base64",
                "raw": whole_pin(closure_raw), "gzip": whole_pin(closure_gzip),
                "body": base64.b64encode(closure_gzip).decode("ascii")}
            final_deadline()
            if failure is None:
                descriptors = only_standard_descriptors(final_deadline)
        except BaseException as error:
            failure = {"status": "FAIL_NATIVE56_FINAL_FD_OR_DEADLINE",
                       "earlierFailure": failure,
                       "error": {"type": type(error).__name__, "message": str(error)[:2048]},
                       "standaloneRuntimeAcceptance": False}
    if failure is not None:
        return 1, {"schema": "pinkha-native56-owner-last-stdout-v1", "status": "FAIL",
                   "failure": failure, "closures": closure_frame,
                   "outputMayContainOnlyProvisionalReceipts": True,
                   "standaloneRuntimeAcceptance": False}
    return 0, {"schema": "pinkha-native56-owner-last-stdout-v1",
        "status": "OWNER_CLOSED_ORIGINAL_PROVIDER_QUALIFICATION_REQUIRED",
        "source": owner.source_pin, "primary": outcome["primary"], "terminal": outcome["terminal"],
        "allFourNativeOriginalGroupsClosed": True, "allSevenDependencyOriginalGroupsClosed": True,
        "nativeParents": 24, "nativeChildren": 32, "nativeEvents": 56,
        "publicCompletePasses": owner.public_passes,
        "GNUCompletedPairs": owner.gnu.summary()["completedPairs"],
        "closures": closure_frame, "selfDescriptors": descriptors,
        "originalSuccessfulProviderAndWholeReceiptsStillRequired": True,
        "standaloneRuntimeAcceptance": False}


def main():
    actual_entry = globals().get("ACTUAL_NATIVE56_ENTRY")
    need(type(actual_entry) is dict,
         "only the actual separately pinned installation entry may invoke this owner")
    code, result = run_installed_owner(actual_entry)
    encoded = canonical(result) + b"\n"
    need(len(encoded) <= 96 * 1024, "bounded complete final original stdout")
    sys.stdout.buffer.write(encoded)
    sys.stdout.buffer.flush()
    if code == 0:
        need(time.monotonic() < actual_entry["mainDeadline"] + FINAL_SECONDS,
             "original final deadline remains active through final output")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
