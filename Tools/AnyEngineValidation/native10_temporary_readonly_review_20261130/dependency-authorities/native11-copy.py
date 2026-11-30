#!/usr/bin/env python3
"""One fixed ordinary byte copy of the stopped Native10 cache and its guard.

Importing this module performs no I/O. The bounded producer joins the exact
full source metadata/name/xattr census, reads each original file once while
copying into one new private directory and verifies every destination byte.
Original attributes are data only; none is copied, erased or changed. Reuse
qualifies the original successful job and artifacts, then checks both trees
by metadata/names/xattrs only. No failed native outcome is promoted and no
current process, original account or earlier plain-copy payload is read.
"""
import argparse
import base64
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import resource
import signal
import stat
import sys
import time

MIB = 1024**2
PREP = Path('/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1')
PREP_OWNER = [2064, 1101866, 16832, 0, 0]
RUNTIME = Path('/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt10')
BUILD = Path('/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt10-20261127')
SOURCE = BUILD/'cache-upper'
SOURCE_OWNER = [2064, 185102, 16832, 0, 0]
COPY_PARENT = Path('/var/lib')
COPY_PARENT_OWNER = [2049, 83657, 16877, 0, 0]
COPY = COPY_PARENT/'pinkha-e-failed-native10-plain-copy-20261129-attempt1'
COPY_DEVICE = 2049
COPY_CAP, COPY_DIRECTORY_CAP, COPY_PARENT_RESERVE = 512*MIB, 65536, 65536
ROOT_NATIVE_ADMISSION, DEV_NATIVE_ADMISSION = 2281701376, 1577058304
SOURCE_CENSUS = {'bytes': 1425074,
    'sha256': 'cca349f6349dafa6be46b23eb0d66262976ece94177ae0aeb3ae9119954c6e2a'}
ROOT_SOURCE_XATTRS = [['trusted.overlay.impure', 'eQ=='],
                      ['trusted.overlay.uuid', 'ASjYZK0SQ1CCUjV9yd7G9g==']]
LIBRARY = PREP/'failed_native10_plain_lower.py'
ADMISSION = PREP/'failed-native10-plain-lower-admission.json'
MANIFEST = PREP/'failed-native10-plain-lower-manifest.json'
CANDIDATE = PREP/'failed-native10-plain-lower-candidate.json'
EXPECTED_ENTRIES, EXPECTED_FILES, EXPECTED_DIRECTORIES = 4749, 4492, 257
EXPECTED_LOGICAL_ENTRY_BYTES = 485741460
EXPECTED_ALLOCATED_BYTES = EXPECTED_CHARGED_BYTES = 501964800
ENTRY_CAP, FD_CAP, DEPTH_CAP = 8000, 32, 4
WALL_SECONDS, ADDRESS_SPACE_BYTES = 45, 256*MIB
MANIFEST_CAP, RECEIPT_CAP, CONTROL_CAP = 4*MIB, 32768, 64*MIB
CONTROL_COUNT = 10
ROOT_FLOOR, DEV_FLOOR, OUTPUT_BUDGET = 2*1024**3, 512*MIB, 8*MIB
MANIFEST_SCHEMA = 'pinkha-failed-native10-ordinary-copy-lower-manifest-v1'
CANDIDATE_SCHEMA = 'pinkha-failed-native10-ordinary-copy-lower-candidate-v1'
CANDIDATE_STATUS = 'PROVISIONAL_FAILED_NATIVE10_ORDINARY_COPY_REQUIRES_ORIGINAL_SUCCESSFUL_JOB'
STDOUT_SCHEMA = 'pinkha-failed-native10-ordinary-copy-lower-byte-admission-v1'
PASS = 'PASS_FAILED_NATIVE10_ORDINARY_COPY_BYTES_AS_READONLY_LOWER_NOT_NATIVE_ACCEPTANCE'
REUSE_SCHEMA = 'pinkha-failed-native10-ordinary-copy-lower-reuse-v1'
HOST = 'host_299cf75f6b338ecd'
FAILED_JOB_ID = 'job_ca11912e067d'
FAILURE_MESSAGE = 'owned native product and compiler temporary allocation cap'
METADATA_FIELDS = ('device', 'inode', 'mode', 'uid', 'gid', 'nlink', 'size',
                   'blocks', 'atimeNS', 'mtimeNS', 'ctimeNS')
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC | os.O_NONBLOCK
SIGNALS = {signal.SIGTERM, signal.SIGINT, signal.SIGALRM, signal.SIGXCPU}
FAILURE_PINS = {
    'originalFailedJob': {'path': str(PREP/'native10-failed-original-job.json'),
        'bytes': 10934, 'sha256': '5f4b5afd3d85adf85098ceba06e8624a80613f4681a3ee6353255d4dd9c8ff48'},
    'request': {'path': str(RUNTIME/'cache-requests/00-unit-application.json'),
        'bytes': 4441, 'sha256': '34a87c7dc429c0597bb04181cd25047ce47ea66d7b2d0397e89f0d4db24b52e5'},
    'ready': {'path': str(RUNTIME/'cache-receipts/00-unit-application.json'),
        'bytes': 22895, 'sha256': '10a6c5e3b14b466a5b182292a85e5b9936c917cb5a143a0d7d1557e668c5a345'},
    'started': {'path': str(RUNTIME/'commands/unit-application/started.json'),
        'bytes': 606, 'sha256': '9242f60eb10d33e38465b3070ed4e2d9cbd9d5ff75beb85edc0df80985b7cbe8'},
    'result': {'path': str(RUNTIME/'commands/unit-application/result.json'),
        'bytes': 1138, 'sha256': '9ca9b54b517c7f9a69ee68747ad8c9de83fa201eece4af93ba6ea24dbae3e7eb'},
    'terminalFailure': {'path': str(RUNTIME/'terminal-failure.json'),
        'bytes': 348, 'sha256': 'd3206f596b0997c7e7bfab42aa6d02ed28ed744832f783ed4ed8c8a4466a22c0'},
}
PROVENANCE_ROLES = frozenset(('librarySource', *FAILURE_PINS))
ALL_ROLES = frozenset((*PROVENANCE_ROLES, 'admission', 'manifest', 'candidate'))


def require(value, message):
    if not value:
        raise RuntimeError(message)


def integer(value, minimum=0, maximum=(1 << 63)-1):
    return type(value) is int and minimum <= value <= maximum


def exact_keys(value, keys, purpose):
    require(type(value) is dict and set(value) == set(keys), purpose)


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)+'\n').encode('ascii')


def parse(raw):
    def object_pairs(pairs):
        result = {}
        for name, value in pairs:
            require(name not in result, 'no duplicate JSON keys')
            result[name] = value
        return result
    def invalid(value):
        raise ValueError('nonfinite JSON value '+value)
    return json.loads(raw.decode('utf-8', 'strict'), object_pairs_hook=object_pairs, parse_constant=invalid)


def digest(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def git_sha(raw):
    return hashlib.sha1(b'blob '+str(len(raw)).encode('ascii')+b'\0'+raw).hexdigest()


def metadata(info):
    return {'device': info.st_dev, 'inode': info.st_ino, 'mode': info.st_mode,
            'uid': info.st_uid, 'gid': info.st_gid, 'nlink': info.st_nlink,
            'size': info.st_size, 'blocks': info.st_blocks, 'atimeNS': info.st_atime_ns,
            'mtimeNS': info.st_mtime_ns, 'ctimeNS': info.st_ctime_ns}


def owner(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid]


def exact_metadata(value):
    exact_keys(value, METADATA_FIELDS, 'closed eleven-field integer metadata')
    require(all(integer(value[name]) for name in METADATA_FIELDS), 'unrounded exact metadata integers')
    return value


def fixed_pin(value, path, maximum, source=False):
    exact_keys(value, ('path', 'bytes', 'sha256', 'gitBlob') if source else
               ('path', 'bytes', 'sha256'), 'closed independent whole-file pin')
    require(value['path'] == str(path) and integer(value['bytes'], 1, maximum) and
            type(value['sha256']) is str and re.fullmatch('[0-9a-f]{64}', value['sha256']),
            'fixed absolute input and exact bounded bytes/SHA')
    if source:
        require(type(value['gitBlob']) is str and re.fullmatch('[0-9a-f]{40}', value['gitBlob']),
                'independently pinned library Git identity')
    return dict(value)


def pin_only(value):
    return {key: value[key] for key in ('path', 'bytes', 'sha256')}


def safe_relative(value):
    require(type(value) is str and len(value.encode('utf-8', 'strict')) <= 4096 and
            (value == '' or (not value.startswith('/') and
             len(value.split('/')) <= DEPTH_CAP and
             all(part not in ('', '.', '..') and '\0' not in part for part in value.split('/')))),
            'bounded exact UTF8 relative cache name')


class _ReadScope:
    def __init__(self, checkpoint):
        require(callable(checkpoint), 'finite caller checkpoint required')
        self.checkpoint = checkpoint
        self.began = time.monotonic()
        self.fds = []
        self.control_bytes = 0
        self.payload_bytes = 0
        self.records = {}

    def check(self):
        require(self.checkpoint() is None, 'checkpoint returns None or raises')
        require(time.monotonic()-self.began < WALL_SECONDS and len(self.fds) <= FD_CAP and
                self.control_bytes <= CONTROL_CAP and self.payload_bytes <= EXPECTED_LOGICAL_ENTRY_BYTES,
                'fixed read-only deadline/descriptor/control/payload bounds')

    def open(self, name, flags, parent=None, mode=0o600):
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
        try:
            self.check()
            require(len(self.fds) < FD_CAP-1, 'finite tracked descriptors plus one scandir iterator')
            fd = os.open(name, flags, mode) if parent is None else os.open(name, flags, mode, dir_fd=parent)
            try:
                self.fds.append(fd)
            except BaseException:
                os.close(fd)
                raise
            return fd
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def close_to(self, count):
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
        try:
            while len(self.fds) > count:
                os.close(self.fds.pop())
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def directory(self, path):
        path = Path(path)
        require(path.is_absolute() and str(path) == os.path.normpath(str(path)) and
                all(part not in ('', '.', '..') for part in path.parts[1:]),
                'one canonical fixed physical directory')
        fd = self.open('/', DIR_FLAGS)
        anchors = [(fd, None, '/', owner(os.fstat(fd)))]
        for name in path.parts[1:]:
            self.check()
            parent = fd
            before = os.stat(name, dir_fd=parent, follow_symlinks=False)
            require(stat.S_ISDIR(before.st_mode), 'no symlink or special ancestor')
            fd = self.open(name, DIR_FLAGS, parent)
            wanted = owner(before)
            require(owner(os.fstat(fd)) == wanted, 'same physical ancestor descriptor')
            anchors.append((fd, parent, name, wanted))
        return fd, anchors

    def anchors(self, rows):
        for fd, parent, name, wanted in reversed(rows):
            self.check()
            current = os.stat('/', follow_symlinks=False) if parent is None else \
                os.stat(name, dir_fd=parent, follow_symlinks=False)
            require(owner(os.fstat(fd)) == wanted == owner(current), 'same ancestor identities and names')

    def raw(self, role, pin, expected_metadata=None, remember=True):
        self.check()
        old_count = len(self.fds)
        began = time.monotonic()
        path = Path(pin['path'])
        try:
            parent, anchors = self.directory(path.parent)
            before = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
            require(stat.S_ISREG(before.st_mode) and before.st_dev == 2064 and
                    before.st_nlink == 1 and before.st_uid == 0 and before.st_gid in (0, 1002) and
                    stat.S_IMODE(before.st_mode) == 0o600 and before.st_size == pin['bytes'],
                    'exact private original/generated control shape, with legitimate inherited gid')
            if path.parent == PREP:
                require(owner(os.fstat(parent)) == PREP_OWNER and before.st_gid == 0,
                        'exact fixed private preparation owner and control gid')
            observed = metadata(before)
            if expected_metadata is not None:
                require(observed == exact_metadata(expected_metadata), 'exact original control metadata')
            fd = self.open(path.name, FILE_FLAGS, parent)
            require(metadata(os.fstat(fd)) == observed, 'same opened control')
            parts, length = [], 0
            while length <= pin['bytes']:
                self.check()
                require(time.monotonic()-began < 5, 'finite single control read')
                data = os.read(fd, min(65536, pin['bytes']+1-length))
                if not data:
                    break
                parts.append(data)
                length += len(data)
                self.control_bytes += len(data)
            raw = b''.join(parts)
            require(digest(raw) == {key: pin[key] for key in ('bytes', 'sha256')},
                    'whole exact original control bytes')
            if 'gitBlob' in pin:
                require(git_sha(raw) == pin['gitBlob'], 'whole exact library source identity')
            require(metadata(os.fstat(fd)) == observed ==
                    metadata(os.stat(path.name, dir_fd=parent, follow_symlinks=False)),
                    'all eleven control fields unchanged through NOATIME read')
            self.anchors(anchors)
            row = dict(pin, metadata=observed)
            if remember:
                require(role not in self.records and len(self.records) < CONTROL_COUNT,
                        'one bounded explicit role per original control')
                self.records[role] = row
            return raw, row
        finally:
            self.close_to(old_count)

    def recheck(self):
        require(not self.fds, 'all prior descriptors closed')
        for role, row in self.records.items():
            self.raw(role, {k: v for k, v in row.items() if k != 'metadata'}, row['metadata'], False)
        self.check()
        require(not self.fds, 'all final control descriptors closed')

    def close(self):
        self.close_to(0)


def _empty_xattrs(scope, fd):
    scope.check()
    names = os.listxattr(fd)
    require(len(names) <= 16 and sum(len(name.encode('utf-8', 'strict')) for name in names) <= 4096,
            'bounded ordinary-copy xattr names')
    require(names == [], 'every ordinary destination entry must have strictly empty xattrs')
    return []


def _validate_source_xattrs(value, relative):
    require(type(value) is list and len(value) <= 2 and
            all(type(row) is list and len(row) == 2 and
                type(row[0]) is str and type(row[1]) is str for row in value),
            'closed bounded original xattr pairs')
    names = [row[0] for row in value]
    require(names == sorted(set(names)) and
            set(names) <= {'trusted.overlay.impure', 'trusted.overlay.origin', 'trusted.overlay.uuid'},
            'only actual source-only names; no metacopy, redirect, opaque or whiteout')
    for name, encoded in value:
        require(len(encoded) <= 40, 'bounded canonical original attribute bytes')
        raw = base64.b64decode(encoded, validate=True)
        require(base64.b64encode(raw).decode('ascii') == encoded, 'canonical exact attribute bytes')
        if name == 'trusted.overlay.impure':
            require(raw == b'y', 'exact impure marker retained only as data')
        elif name == 'trusted.overlay.uuid':
            require(relative == '' and encoded == ROOT_SOURCE_XATTRS[1][1] and len(raw) == 16,
                    'exact root-only UUID retained only as data')
        else:
            require(relative != '' and 0 < len(raw) <= 29, 'bounded opaque original handle data')
    if relative == '':
        require(value == ROOT_SOURCE_XATTRS, 'exact original root attribute pair')
    return value


def _source_xattrs(scope, fd, relative):
    scope.check()
    names = sorted(os.listxattr(fd))
    require(len(names) <= 2 and
            all(name in {'trusted.overlay.impure', 'trusted.overlay.origin', 'trusted.overlay.uuid'}
                for name in names), 'closed actual source names before reading values')
    result = []
    for name in names:
        scope.check()
        raw = os.getxattr(fd, name)
        require(len(raw) <= 29, 'finite original attribute value')
        result.append([name, base64.b64encode(raw).decode('ascii')])
    require(sorted(os.listxattr(fd)) == names, 'unchanged complete source attribute names')
    return _validate_source_xattrs(result, relative)


def _totals(rows):
    return {'entries': len(rows),
            'files': sum(row['kind'] == 'file' for row in rows.values()),
            'directories': sum(row['kind'] == 'directory' for row in rows.values()),
            'logicalEntryBytes': sum(row['metadata']['size'] for row in rows.values()),
            'logicalFileBytes': sum(row['metadata']['size'] for row in rows.values() if row['kind'] == 'file'),
            'allocatedBytes': sum(row['metadata']['blocks']*512 for row in rows.values()),
            'chargedBytes': sum(max(row['metadata']['size'], row['metadata']['blocks']*512)
                                for row in rows.values())}


def _require_source_totals(value):
    exact_keys(value, ('entries', 'files', 'directories', 'logicalEntryBytes', 'logicalFileBytes',
                       'allocatedBytes', 'chargedBytes'), 'closed original inventory totals')
    require(all(integer(item) for item in value.values()) and
            (value['entries'], value['files'], value['directories'], value['logicalEntryBytes'],
             value['allocatedBytes'], value['chargedBytes']) ==
            (EXPECTED_ENTRIES, EXPECTED_FILES, EXPECTED_DIRECTORIES, EXPECTED_LOGICAL_ENTRY_BYTES,
             EXPECTED_ALLOCATED_BYTES, EXPECTED_CHARGED_BYTES) and
            0 <= value['logicalFileBytes'] <= value['logicalEntryBytes'],
            'exact root-inclusive original inventory, with directory bytes never hashed')


def _require_copy_totals(value, source_totals):
    exact_keys(value, source_totals, 'same closed destination inventory fields')
    require(all(integer(item) for item in value.values()) and
            (value['entries'], value['files'], value['directories'], value['logicalFileBytes']) ==
            (EXPECTED_ENTRIES, EXPECTED_FILES, EXPECTED_DIRECTORIES, source_totals['logicalFileBytes']) and
            value['logicalEntryBytes'] >= value['logicalFileBytes'] and
            value['chargedBytes']+COPY_PARENT_RESERVE <= COPY_CAP and
            value['allocatedBytes'] <= value['chargedBytes'],
            'exact copied bytes/counts and bounded actual destination allocation')


def _copy_owner(value):
    require(type(value) is list and len(value) == 5 and
            all(integer(item) for item in value) and value[0] == COPY_DEVICE and
            value[1] > 0 and value[2:] == [stat.S_IFDIR|0o700, 0, 0],
            'complete actual fresh ROOTFS private owner; no guessed inode')
    return list(value)


def _directory_names(scope, fd, observed_count):
    scope.check()
    os.lseek(fd, 0, os.SEEK_SET)
    names = []
    with os.scandir(fd) as entries:
        for entry in entries:
            scope.check()
            require(len(names) < ENTRY_CAP and observed_count+len(names) < ENTRY_CAP,
                    'incremental per-tree discovery cap before list growth')
            safe_relative(entry.name)
            require(entry.name and '/' not in entry.name and entry.name not in ('.', '..'),
                    'one exact immediate child name')
            names.append(entry.name)
    names.sort()
    require(len(names) == len(set(names)), 'unique complete immediate names')
    return names


def _source_census(scope, rows):
    """Exact Root observer shape: Python integers, root dot, no terminal LF."""
    value, groups = {}, {}
    for relative, row in rows.items():
        scope.check()
        attrs = _validate_source_xattrs(row['xattrs'], relative)
        group = tuple(item[0] for item in attrs)
        groups[group] = groups.get(group, 0)+1
        value['.' if relative == '' else relative] = {
            'kind': row['kind'], 'metadata': [row['metadata'][name] for name in METADATA_FIELDS],
            'xattrs': attrs, 'names': row['names'] if row['kind'] == 'directory' else []}
    require(groups == {(): 3287, ('trusted.overlay.impure', 'trusted.overlay.origin'): 254,
                        ('trusted.overlay.impure', 'trusted.overlay.uuid'): 1,
                        ('trusted.overlay.origin',): 1207}, 'exact complete observed attribute groups')
    raw = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                     allow_nan=False).encode()
    require(digest(raw) == SOURCE_CENSUS, 'entire exact original metadata/names/attribute census')
    return dict(SOURCE_CENSUS)


def _walk_tree(scope, source_tree, root_owner, expected=None):
    require(type(source_tree) is bool and (source_tree or expected is not None),
            'explicit source baseline or declared metadata-only tree pass')
    root = SOURCE if source_tree else COPY
    wanted_owner = SOURCE_OWNER if source_tree else _copy_owner(root_owner)
    old_count = len(scope.fds)
    observed, physical_ids = {}, set()
    hashed_before = scope.payload_bytes
    try:
        root_fd, anchors = scope.directory(root)
        require(owner(os.fstat(root_fd)) == wanted_owner, 'exact physical tree root')
        def visit(fd, relative, initial):
            scope.check()
            safe_relative(relative)
            require(relative not in observed and len(observed) < ENTRY_CAP, 'incremental per-tree entry bound')
            current = os.fstat(fd)
            require(metadata(current) == initial and current.st_dev == wanted_owner[0] and
                    current.st_uid == current.st_gid == 0 and
                    not (stat.S_IMODE(current.st_mode) & 0o7022),
                    'ordinary ownership, permissions and whole opened identity')
            physical = (current.st_dev, current.st_ino)
            require(physical not in physical_ids, 'no repeated inode or hardlink alias')
            physical_ids.add(physical)
            directory = stat.S_ISDIR(current.st_mode)
            require(directory or (stat.S_ISREG(current.st_mode) and current.st_nlink == 1),
                    'directories or single-link regular files only')
            kind = 'directory' if directory else 'file'
            attrs = _source_xattrs(scope, fd, relative) if source_tree else _empty_xattrs(scope, fd)
            row = {'relativePath': relative, 'kind': kind, 'metadata': initial, 'xattrs': attrs}
            observed[relative] = row
            if expected is not None:
                require(relative in expected and expected[relative]['kind'] == kind and
                        expected[relative]['metadata'] == initial and expected[relative]['xattrs'] == attrs,
                        'exact declared current member')
            if directory:
                names = _directory_names(scope, fd, len(observed))
                row['names'] = names
                if not source_tree:
                    require(current.st_size <= COPY_DIRECTORY_CAP and current.st_blocks*512 <= COPY_DIRECTORY_CAP,
                            'bounded new directory allocation')
                if expected is not None:
                    require(names == expected[relative]['names'], 'complete exact child census')
                for name in names:
                    scope.check()
                    child_rel = relative+'/'+name if relative else name
                    safe_relative(child_rel)
                    before = os.stat(name, dir_fd=fd, follow_symlinks=False)
                    require(stat.S_ISDIR(before.st_mode) or stat.S_ISREG(before.st_mode),
                            'no symlink, whiteout or special member before open')
                    count = len(scope.fds)
                    child = scope.open(name, DIR_FLAGS if stat.S_ISDIR(before.st_mode) else FILE_FLAGS, fd)
                    try:
                        visit(child, child_rel, metadata(before))
                        require(metadata(os.stat(name, dir_fd=fd, follow_symlinks=False)) == metadata(before),
                                'same member pathname after metadata pass')
                    finally:
                        scope.close_to(count)
                require(_directory_names(scope, fd, len(observed)) == names,
                        'all child names exact after descendants')
            else:
                require(integer(current.st_size, 0, 256*MIB), 'bounded regular generated file')
                if expected is not None and 'sha256' in expected[relative]:
                    row['sha256'] = expected[relative]['sha256']
            final_attrs = _source_xattrs(scope, fd, relative) if source_tree else _empty_xattrs(scope, fd)
            require(final_attrs == attrs and metadata(os.fstat(fd)) == initial,
                    'all eleven fields and complete attributes unchanged')
            if expected is not None:
                require(row == expected[relative], 'whole declared member exact')
        visit(root_fd, '', metadata(os.fstat(root_fd)))
        scope.anchors(anchors)
        totals = _totals(observed)
        if source_tree:
            _require_source_totals(totals)
            _source_census(scope, observed)
        require(len(physical_ids) == len(observed) == EXPECTED_ENTRIES and
                scope.payload_bytes == hashed_before, 'complete metadata pass with zero payload reads')
        if expected is not None:
            require(set(observed) == set(expected), 'complete exact member set')
        return observed, totals
    finally:
        scope.close_to(old_count)


def _copy_resources(scope, accounting, reserve_bytes=0):
    scope.check()
    require(integer(reserve_bytes, 0, COPY_CAP) and
            integer(accounting['completedFileChargedBytes']) and
            integer(accounting['createdFiles'], 0, EXPECTED_FILES) and
            integer(accounting['createdDirectories'], 0, EXPECTED_DIRECTORIES),
            'finite ordinary-copy allocation accounting')
    charged = accounting['completedFileChargedBytes']+EXPECTED_DIRECTORIES*COPY_DIRECTORY_CAP+COPY_PARENT_RESERVE
    require(charged+reserve_bytes <= COPY_CAP, 'strict separate ordinary-copy allocation cap')
    free = {}
    for key, path in (('rootFreeBytes', '/'), ('developmentFreeBytes', '/mnt/development')):
        geometry = os.statvfs(path)
        free[key] = geometry.f_bavail*geometry.f_frsize
    directory_reserve = (EXPECTED_DIRECTORIES-accounting['createdDirectories'])*COPY_DIRECTORY_CAP
    require(free['rootFreeBytes'] >= ROOT_NATIVE_ADMISSION+reserve_bytes+directory_reserve+COPY_PARENT_RESERVE and
            free['developmentFreeBytes'] >= DEV_NATIVE_ADMISSION+OUTPUT_BUDGET,
            'unchanged native floors plus next file, all remaining directories and DEV evidence reservation')
    scope.check()
    return dict(free, conservativeCopyChargedBytes=charged, copyCapBytes=COPY_CAP,
                nextWriteReservationBytes=reserve_bytes)


def _new_copy_directory(scope, parent, name, source_mode, accounting):
    require(type(name) is str and name not in ('', '.', '..') and '/' not in name and
            '\0' not in name and stat.S_ISDIR(source_mode) and
            not (stat.S_IMODE(source_mode)&0o7022), 'one new ordinary destination directory')
    scope.check()
    require(accounting['createdDirectories'] < EXPECTED_DIRECTORIES, 'finite fresh directory count')
    _copy_resources(scope, accounting, 0)
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
    try:
        os.mkdir(name, 0o700, dir_fd=parent)
        accounting['createdDirectories'] += 1
        descriptor = scope.open(name, DIR_FLAGS, parent)
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    opened = os.fstat(descriptor)
    require(stat.S_ISDIR(opened.st_mode) and opened.st_dev == COPY_DEVICE and
            opened.st_uid == 0 and opened.st_nlink == 2, 'exclusive new ordinary ROOTFS directory')
    # These affect only this new inode. No original cache field is modified.
    os.fchown(descriptor, 0, 0)
    os.fchmod(descriptor, stat.S_IMODE(source_mode))
    require(owner(os.fstat(descriptor))[2:] == [source_mode, 0, 0] and
            _empty_xattrs(scope, descriptor) == [], 'source permissions and empty new attributes')
    return descriptor


def _copy_file(scope, source_fd, destination_parent, name, source_row, accounting):
    """Hash one original stream while writing one exclusive ordinary file."""
    scope.check()
    info = exact_metadata(source_row['metadata'])
    require(source_row['kind'] == 'file' and stat.S_ISREG(info['mode']) and
            info['nlink'] == 1 and integer(info['size'], 0, 256*MIB),
            'one previously enumerated original regular cache file')
    geometry = os.fstatvfs(destination_parent)
    block = max(512, geometry.f_bsize, geometry.f_frsize)
    require(integer(block, 1, 65536), 'finite destination allocation granularity')
    reserve = ((info['size']+block-1)//block)*block+2*block
    _copy_resources(scope, accounting, reserve)
    old = len(scope.fds)
    try:
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
        try:
            fd = scope.open(name, os.O_RDWR|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|
                            os.O_CLOEXEC|os.O_NOATIME|os.O_NONBLOCK, destination_parent, 0o600)
            accounting['createdFiles'] += 1
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        opened = os.fstat(fd)
        require(stat.S_ISREG(opened.st_mode) and opened.st_nlink == 1 and opened.st_size == 0 and
                opened.st_dev == COPY_DEVICE,
                'exclusive new single-link ordinary destination file')
        os.fchown(fd, 0, 0)
        os.fchmod(fd, stat.S_IMODE(info['mode']))
        _empty_xattrs(scope, fd)
        digestor, count = hashlib.sha256(), 0
        while count <= info['size']:
            scope.check()
            data = os.read(source_fd, min(262144, info['size']+1-count))
            if not data:
                break
            count += len(data)
            scope.payload_bytes += len(data)
            require(count <= info['size'] and
                    scope.payload_bytes <= EXPECTED_LOGICAL_ENTRY_BYTES,
                    'one bounded source stream, never an unbounded growing-file copy')
            digestor.update(data)
            offset = 0
            while offset < len(data):
                scope.check()
                written = os.write(fd, data[offset:])
                require(written > 0, 'positive exclusive destination write progress')
                offset += written
                accounting['copiedBytes'] += written
        require(count == info['size'], 'whole original source byte count')
        os.fsync(fd)
        written_info = metadata(os.fstat(fd))
        require(written_info['size'] == count and written_info['nlink'] == 1 and
                written_info['uid'] == written_info['gid'] == 0 and
                written_info['mode'] == info['mode'] and
                metadata(os.stat(name, dir_fd=destination_parent, follow_symlinks=False)) == written_info,
                'same new file, original permissions and exact copied size')
        os.lseek(fd, 0, os.SEEK_SET)
        verify, verified = hashlib.sha256(), 0
        while verified <= count:
            scope.check()
            data = os.read(fd, min(262144, count+1-verified))
            if not data:
                break
            verified += len(data)
            accounting['verifiedBytes'] += len(data)
            require(verified <= count and
                    accounting['verifiedBytes'] <= EXPECTED_LOGICAL_ENTRY_BYTES,
                    'finite destination-only whole verification')
            verify.update(data)
        require(verified == count and verify.hexdigest() == digestor.hexdigest(),
                'whole destination bytes equal the one original source stream')
        require(_empty_xattrs(scope, fd) == [] and
                metadata(os.fstat(fd)) == written_info ==
                metadata(os.stat(name, dir_fd=destination_parent, follow_symlinks=False)),
                'all destination metadata and empty xattrs stable after NOATIME verification')
        accounting['completedFileChargedBytes'] += max(written_info['size'], written_info['blocks']*512)
        _copy_resources(scope, accounting, 0)
        return {'relativePath': source_row['relativePath'], 'kind': 'file',
                'metadata': written_info, 'xattrs': [], 'sha256': digestor.hexdigest()}
    finally:
        scope.close_to(old)



def _copy_tree(scope, source_rows, accounting):
    """One exclusive ordinary copy; original attributes are never transferred."""
    old = len(scope.fds)
    copied, source_hashes, identities = {}, {}, set()
    try:
        source_root, source_anchors = scope.directory(SOURCE)
        require(owner(os.fstat(source_root)) == SOURCE_OWNER and
                metadata(os.fstat(source_root)) == source_rows['']['metadata'],
                'exact original source before the first destination effect')
        destination_parent, destination_anchors = scope.directory(COPY_PARENT)
        require(owner(os.fstat(destination_parent)) == COPY_PARENT_OWNER,
                'independently pinned ordinary-copy parent')
        root_fd = _new_copy_directory(scope, destination_parent, COPY.name,
                                      source_rows['']['metadata']['mode'], accounting)
        root_owner = _copy_owner(owner(os.fstat(root_fd)))
        accounting['rootOwner'] = root_owner
        require(root_owner[:2] != SOURCE_OWNER[:2], 'independent new destination inode')
        def visit(source_fd, destination_fd, relative):
            scope.check()
            safe_relative(relative)
            source_row = source_rows[relative]
            require(source_row['kind'] == 'directory' and relative not in copied and
                    metadata(os.fstat(source_fd)) == source_row['metadata'] and
                    _source_xattrs(scope, source_fd, relative) == source_row['xattrs'],
                    'same enumerated original directory and attributes')
            destination_owner = owner(os.fstat(destination_fd))
            names = _directory_names(scope, source_fd, len(copied))
            require(names == source_row['names'], 'complete unchanged source names before copying')
            for name in names:
                scope.check()
                child_relative = relative+'/'+name if relative else name
                child_row = source_rows[child_relative]
                before = os.stat(name, dir_fd=source_fd, follow_symlinks=False)
                require(metadata(before) == child_row['metadata'], 'same source member before open')
                start = len(scope.fds)
                child_source = scope.open(name, DIR_FLAGS if child_row['kind'] == 'directory'
                                          else FILE_FLAGS, source_fd)
                try:
                    require(metadata(os.fstat(child_source)) == child_row['metadata'] and
                            _source_xattrs(scope, child_source, child_relative) == child_row['xattrs'],
                            'same opened original member and exact source-only attributes')
                    if child_row['kind'] == 'directory':
                        child_destination = _new_copy_directory(
                            scope, destination_fd, name, child_row['metadata']['mode'], accounting)
                        visit(child_source, child_destination, child_relative)
                    else:
                        copied[child_relative] = _copy_file(
                            scope, child_source, destination_fd, name, child_row, accounting)
                        source_hashes[child_relative] = copied[child_relative]['sha256']
                    require(metadata(os.fstat(child_source)) == child_row['metadata'] ==
                            metadata(os.stat(name, dir_fd=source_fd, follow_symlinks=False)) and
                            _source_xattrs(scope, child_source, child_relative) == child_row['xattrs'],
                            'whole original metadata/attributes unchanged after copy')
                finally:
                    scope.close_to(start)
            os.fsync(destination_fd)
            destination_info = metadata(os.fstat(destination_fd))
            require(owner(os.fstat(destination_fd)) == destination_owner and
                    destination_info['size'] <= COPY_DIRECTORY_CAP and
                    destination_info['blocks']*512 <= COPY_DIRECTORY_CAP and
                    destination_info['mode'] == source_row['metadata']['mode'] and
                    destination_info['uid'] == destination_info['gid'] == 0 and
                    _directory_names(scope, destination_fd, len(copied)) == names and
                    _empty_xattrs(scope, destination_fd) == [],
                    'complete synced ordinary directory with exact permissions and empty attributes')
            copied[relative] = {'relativePath': relative, 'kind': 'directory',
                                'metadata': destination_info, 'xattrs': [], 'names': list(names)}
            require(metadata(os.fstat(source_fd)) == source_row['metadata'] and
                    _source_xattrs(scope, source_fd, relative) == source_row['xattrs'],
                    'original directory unchanged after descendant reads')
        visit(source_root, root_fd, '')
        os.fsync(destination_parent)
        scope.anchors(source_anchors)
        scope.anchors(destination_anchors)
        require(owner(os.stat(COPY.name, dir_fd=destination_parent, follow_symlinks=False)) == root_owner,
                'same complete newly owned destination root')
        require(set(copied) == set(source_rows) and
                len(copied) == EXPECTED_ENTRIES and len(source_hashes) == EXPECTED_FILES and
                accounting['createdFiles'] == EXPECTED_FILES and
                accounting['createdDirectories'] == EXPECTED_DIRECTORIES,
                'one exhaustive new destination for every source member')
        for name, row in copied.items():
            scope.check()
            physical = (row['metadata']['device'], row['metadata']['inode'])
            require(physical not in identities and row['metadata']['device'] == COPY_DEVICE,
                    'one distinct destination inode per source path')
            identities.add(physical)
            require(row['kind'] == source_rows[name]['kind'] and
                    row['metadata']['mode'] == source_rows[name]['metadata']['mode'],
                    'exact source kind and permission correspondence')
            if row['kind'] == 'file':
                require(row['metadata']['size'] == source_rows[name]['metadata']['size'],
                        'exact per-file original size')
        require(scope.payload_bytes == accounting['copiedBytes'] ==
                accounting['verifiedBytes'] == _totals(source_rows)['logicalFileBytes'],
                'all source bytes read once during copy, all destination bytes verified')
        return copied, source_hashes, root_owner
    finally:
        scope.close_to(old)


def _manifest_entries(source_rows, copied_rows):
    result = []
    for name in sorted(source_rows):
        source, copied = source_rows[name], copied_rows[name]
        row = {'relativePath': name, 'kind': source['kind'],
               'sourceMetadata': [source['metadata'][field] for field in METADATA_FIELDS],
               'sourceXattrs': source['xattrs'],
               'metadata': [copied['metadata'][field] for field in METADATA_FIELDS], 'xattrs': []}
        if source['kind'] == 'directory':
            row['names'] = source['names']
        else:
            require(source['sha256'] == copied['sha256'], 'one shared whole source/destination digest')
            row['sha256'] = source['sha256']
        result.append(row)
    return result


def _array_metadata(value):
    require(type(value) is list and len(value) == len(METADATA_FIELDS) and
            all(integer(item) for item in value), 'exact compact eleven-field integer metadata')
    return dict(zip(METADATA_FIELDS, value))


def _manifest_rows(value, source, provenance, scope):
    exact_keys(value, ('schema', 'root', 'rootOwner', 'sourceRoot', 'sourceRootOwner',
                       'sourceCensus', 'producerSource', 'provenanceInputs',
                       'sourceTotals', 'totals', 'entries', 'policy'), 'closed ordinary-copy manifest')
    require(value['schema'] == MANIFEST_SCHEMA and value['root'] == str(COPY) and
            value['sourceRoot'] == str(SOURCE) and value['sourceRootOwner'] == SOURCE_OWNER and
            value['sourceCensus'] == SOURCE_CENSUS and value['producerSource'] == source and
            value['provenanceInputs'] == provenance and value['policy'] == _policy(),
            'exact original source and new ordinary-copy provenance')
    root_owner = _copy_owner(value['rootOwner'])
    require(type(value['entries']) is list and len(value['entries']) == EXPECTED_ENTRIES,
            'exact bounded root-inclusive correspondence')
    source_rows, copied_rows, source_ids, copied_ids = {}, {}, set(), set()
    for row in value['entries']:
        scope.check()
        require(type(row) is dict and row.get('kind') in ('directory', 'file'), 'ordinary manifest member')
        directory = row['kind'] == 'directory'
        exact_keys(row, ('relativePath', 'kind', 'sourceMetadata', 'sourceXattrs',
                        'metadata', 'xattrs', 'names' if directory else 'sha256'),
                   'closed one-to-one original/copy member')
        name = row['relativePath']
        safe_relative(name)
        require(name not in source_rows and row['xattrs'] == [], 'unique plain destination member')
        original, copied = _array_metadata(row['sourceMetadata']), _array_metadata(row['metadata'])
        attrs = _validate_source_xattrs(row['sourceXattrs'], name)
        for info, device, identities in ((original, SOURCE_OWNER[0], source_ids), (copied, COPY_DEVICE, copied_ids)):
            require(info['device'] == device and info['uid'] == info['gid'] == 0 and
                    not (stat.S_IMODE(info['mode']) & 0o7022) and
                    ((directory and stat.S_ISDIR(info['mode'])) or
                     (not directory and stat.S_ISREG(info['mode']) and info['nlink'] == 1)),
                    'exact per-tree kind, ownership and permissions')
            physical = (info['device'], info['inode'])
            require(info['inode'] > 0 and physical not in identities, 'unique physical member per tree')
            identities.add(physical)
        require(original['mode'] == copied['mode'], 'all original permission bits on new inode')
        original_row = {'relativePath': name, 'kind': row['kind'], 'metadata': original, 'xattrs': attrs}
        copied_row = {'relativePath': name, 'kind': row['kind'], 'metadata': copied, 'xattrs': []}
        if directory:
            require(type(row['names']) is list and len(row['names']) <= ENTRY_CAP and
                    row['names'] == sorted(set(row['names'])) and
                    copied['size'] <= COPY_DIRECTORY_CAP and copied['blocks']*512 <= COPY_DIRECTORY_CAP,
                    'complete sorted names and finite destination directory allocation')
            for child in row['names']:
                scope.check()
                safe_relative(child)
                require(child and '/' not in child, 'immediate child only')
            original_row['names'], copied_row['names'] = list(row['names']), list(row['names'])
        else:
            require(integer(original['size'], 0, 256*MIB) and original['size'] == copied['size'] and
                    type(row['sha256']) is str and re.fullmatch('[0-9a-f]{64}', row['sha256']),
                    'same exact file size and verified whole digest')
            original_row['sha256'] = copied_row['sha256'] = row['sha256']
        source_rows[name], copied_rows[name] = original_row, copied_row
    require(list(source_rows) == sorted(source_rows) and '' in source_rows and
            source_rows['']['kind'] == copied_rows['']['kind'] == 'directory' and
            [source_rows['']['metadata'][field] for field in ('device', 'inode', 'mode', 'uid', 'gid')] ==
                SOURCE_OWNER and
            [copied_rows['']['metadata'][field] for field in ('device', 'inode', 'mode', 'uid', 'gid')] ==
                root_owner and not (source_ids & copied_ids), 'canonical independent physical roots')
    children = {name: [] for name, row in source_rows.items() if row['kind'] == 'directory'}
    for name in source_rows:
        scope.check()
        if name:
            parent, _, child = name.rpartition('/')
            require(parent in children, 'every child has a declared directory')
            children[parent].append(child)
    for name, names in children.items():
        require(sorted(names) == source_rows[name]['names'] == copied_rows[name]['names'],
                'exhaustive membership in both trees')
        subdirectories = sum(source_rows[(name+'/'+child) if name else child]['kind'] == 'directory'
                             for child in names)
        require(copied_rows[name]['metadata']['nlink'] == 2+subdirectories, 'exact fresh directory link count')
    source_totals, copy_totals = _totals(source_rows), _totals(copied_rows)
    _require_source_totals(source_totals)
    _require_copy_totals(copy_totals, source_totals)
    require(source_totals == value['sourceTotals'] and copy_totals == value['totals'],
            'complete original/copy aggregate identities')
    _source_census(scope, source_rows)
    return source_rows, copied_rows, root_owner


def _policy():
    return {'sourceCacheWrites': 0, 'sourceAttributeMutations': 0, 'sourceRelocations': 0,
            'children': 0, 'processProbes': 0, 'mounts': 0, 'accountReads': 0,
            'oldPlainCopyPayloadReads': 0, 'native10OutcomePreserved': 'FAIL',
            'newTestEventsCredited': 0, 'nativeAcceptance': False, 'cacheHitOrBuildFitClaim': False,
            'nativeRuntimeCapsUnchanged': True, 'ordinaryCopyOnly': True, 'readOnlyLowerOnly': True,
            'destinationEmptyXattrsRequired': True, 'sourceXattrsRetainedOnlyAsData': True,
            'sourceAndDestinationPermissionsEqual': True, 'noAtimeExceptions': True,
            'rootInclusiveEntriesPerTree': EXPECTED_ENTRIES, 'sourcePayloadHashPasses': 1,
            'destinationPayloadVerificationPasses': 1, 'partialCopiesRetainedUnqualified': True}


def _public_records(scope, roles=None):
    selected = scope.records if roles is None else {role: scope.records[role] for role in roles}
    return {role: dict(pin_only(row), metadata=dict(row['metadata'])) for role, row in selected.items()}


def _job(value, success):
    exact_keys(value, ('ok', 'job'), 'original notifications_get envelope')
    require(value['ok'] is True, 'original job retrieval')
    job = value['job']
    exact_keys(job, ('id', 'type', 'source', 'severity', 'tool', 'host', 'status',
                    'exit_code', 'created_at', 'started_at', 'finished_at', 'duration_s',
                    'error', 'output_truncated', 'timeout_s', 'read', 'notified',
                    'notify_spec', 'output'), 'complete original job schema')
    require(type(job['id']) is str and re.fullmatch('[A-Za-z0-9_-]{1,128}', job['id']) and
            job['type'] == 'job_result' and job['source'] == 'script_run@'+HOST and
            job['tool'] == 'script_run' and job['host'] == HOST and
            job['status'] == ('succeeded' if success else 'failed') and
            job['severity'] == ('info' if success else 'warning') and
            type(job['exit_code']) is int and job['exit_code'] == (0 if success else 1) and
            job['error'] is None and job['output_truncated'] is False and
            type(job['timeout_s']) is int and job['timeout_s'] == (60 if success else 3160),
            'exact successful admission job or preserved failed Native10 job')
    require(type(job['read']) is bool and type(job['notified']) is dict and
            type(job['notify_spec']) is dict and
            type(job['created_at']) in (int, float) and math.isfinite(job['created_at']) and
            0 <= job['created_at'] <= 1e12 and
            type(job['duration_s']) in (int, float) and math.isfinite(job['duration_s']) and
            0 <= job['duration_s'] <= job['timeout_s'], 'finite actual original job duration')
    stamps = []
    for key in ('started_at', 'finished_at'):
        require(type(job[key]) is str and len(job[key]) <= 64, 'bounded actual UTC stamp')
        stamp = datetime.datetime.fromisoformat(job[key].replace('Z', '+00:00'))
        require(stamp.tzinfo is not None and stamp.utcoffset() == datetime.timedelta(0), 'actual UTC stamp')
        stamps.append(stamp)
    require(stamps[1] >= stamps[0], 'actual job completion after start')
    output = job['output']
    require(type(output) is str and '\0' not in output and
            0 < len(output.encode('utf-8')) <= RECEIPT_CAP, 'bounded complete original stdout')
    lines = output.splitlines()
    require(len(lines) == (1 if success else 7) and all(lines),
            'one final admission stdout or exact retained Native10 failure stream')
    return job, [parse(line.encode('utf-8')) for line in lines]


def _failure_join(values):
    original, rows = _job(values['originalFailedJob'], False)
    request, ready = values['request'], values['ready']
    started, result, failure = values['started'], values['result'], values['terminalFailure']
    require(original['id'] == FAILED_JOB_ID and
            rows[5]['schema'] == 'pinkha-e-native10-private-cache-dispatch-v1' and
            rows[5]['status'] == 'PASS_NATIVE10_PRECHECK_NATIVE_RESULT_PENDING' and
            rows[5]['sourceBytes'] == 192570 and
            rows[5]['sourceSHA256'] == 'a3e1f62bad743a05cb0ca072d6b72dad4764c82061eceacf10712011136bbe88',
            'exact actual failed source attempt, with no native acceptance from precheck')
    final = rows[-1]
    require(final['schema'] == 'pinkha-native117-private-cache-qualified-controller-stdout-v1' and
            final['status'] == 'FAIL' and final['receipt'] is final['terminalGate'] is None and
            final['primaryReceiptAloneIsAcceptance'] is False and
            final['allOwnedGroupsPositivelyAbsent'] is True and
            final['terminalRetentionFailure'] == FAILURE_PINS['terminalFailure'],
            'original failed final stdout and exact terminal-failure witness')
    require(request['schema'] == 'pinkha-native97-private-cache-request-v1' and
            ready['schema'] == 'pinkha-native97-private-cache-ready-v1' and
            request['commandIndex'] == ready['commandIndex'] == 0 and
            request['label'] == ready['label'] == 'unit-application' and
            request['previous'] is None and
            ready['previousNormalClosedCommand'] == {'firstCommand': True, 'previousOwnedGroupProbed': False} and
            ready['firstCommandUpperAndWorkEmpty'] is True and
            ready['status'] == 'READY_PRIVATE_READONLY_CACHE_BEFORE_GO_EXEC_NOT_NATIVE_ACCEPTANCE' and
            ready['stage'] == 'verified-before-ready' and ready['execCountAtReceipt'] == 0 and
            ready['goBuildExecutionClaim'] is ready['testExecutionClaim'] is ready['nativeAcceptanceClaim'] is False,
            'original first-command empty upper and pre-exec-only READY')
    require(pin_only(ready['request']) == FAILURE_PINS['request'] and
            request['ownedDirectoryIdentities'] == ready['ownedDirectoryIdentities'] and
            request['ownedDirectoryIdentities'][str(SOURCE)] == SOURCE_OWNER and
            ready['root'] == str(RUNTIME) and ready['buildRoot'] == str(BUILD) and
            ready['verifiedCacheOverlay']['upper'] == str(SOURCE) and
            ready['privateUpperChargedToUnchangedBuildCapBytes'] == 800*MIB and
            request['reservation']['buildCapBytes'] == ready['parentReservation']['buildCapBytes'] == 800*MIB and
            request['reservation']['sharedCacheGrowthCapBytes'] == 64*MIB and
            request['reservation']['evidenceCapBytes'] == 128*MIB,
            'actual owned upper, unchanged original build/evidence/cache limits')
    exact_keys(ready['wrapperSource'], ('path', 'bytes', 'sha256', 'metadata'), 'complete READY source row')
    exact_metadata(ready['wrapperSource']['metadata'])
    require(request['originalGoArgv'] == ready['originalGoArgv'] and
            request['wrapperSource'] == pin_only(ready['wrapperSource']) and
            request['driver'] == pin_only(ready['driver']) and
            request['originalGoArgv'][0] == request['driver']['path'] and
            request['wrapperSource']['path'] == str(PREP/'readonly_go_cache.py') and
            request['wrapperSource']['bytes'] == 54188 and
            request['wrapperSource']['sha256'] ==
                'fdf32709c55237bcd8da5475ad1c8f97ad88514d579613052605bf1c4bd1dddf',
            'exact failed owner request and executed wrapper source')
    expected_argv = [request['python']['path'], '-I', '-B', request['wrapperSource']['path'],
                     FAILURE_PINS['request']['path'], FAILURE_PINS['ready']['path']]
    require(started['argv'] == result['argv'] == expected_argv and
            started['cwd'] == result['cwd'] == request['cwd'] == ready['cwd'] and
            started['pid'] == result['pid'] == result['pgid'] ==
                ready['selfOwner']['pid'] == ready['selfOwner']['pgid'] == ready['selfOwner']['sid'] == 2328932 and
            result['processGroupAbsent'] is True and result['forcedCleanup'] is True and
            result['exitCode'] == -15 and result['signals'] == [15] and result['cleanupErrors'] == [] and
            result['stopReason'] == FAILURE_MESSAGE and
            result['originalError'] == {'type': 'RuntimeError', 'message': FAILURE_MESSAGE} and
            result['logSHA256'] == hashlib.sha256(b'').hexdigest(),
            'recorded failed owned group closed after SIGTERM, with zero log/test credit')
    require(failure['schema'] == 'pinkha-native117-retention-failure-v1' and failure['status'] == 'FAIL' and
            failure['terminalReceiptQualified'] is False and
            failure['primary'] == {'candidatePath': str(RUNTIME/'receipt.json'), 'qualified': False} and
            failure['error'] == {'type': 'RuntimeError', 'message': FAILURE_MESSAGE},
            'failed primary/terminal remain unqualified')
    return {'originalJobID': FAILED_JOB_ID, 'status': 'FAIL', 'groupPID': result['pid'],
            'historicalGroupAbsenceRecorded': True, 'currentProcessProbe': False,
            'forcedCleanupPreserved': True, 'newNativeOrTestCredit': 0}


def _provenance(scope, source, expected=None):
    values = {}
    for role, pin in {'librarySource': source, **FAILURE_PINS}.items():
        wanted = None
        if expected is not None:
            exact_keys(expected, PROVENANCE_ROLES, 'complete original source/failure roles')
            row = expected[role]
            exact_keys(row, ('path', 'bytes', 'sha256', 'metadata'), 'closed original provenance row')
            require(pin_only(row) == pin_only(pin), 'exact fixed provenance source pin')
            wanted = row['metadata']
        raw, _ = scope.raw(role, pin, wanted)
        if role != 'librarySource':
            values[role] = parse(raw)
    return _public_records(scope), _failure_join(values)


def _qualify_candidate(value, source, manifest_pin, provenance, source_totals, totals, root_owner):
    exact_keys(value, ('schema', 'status', 'computedOutcome', 'producerSource', 'manifest',
                       'provenanceSHA256', 'sourceRoot', 'sourceRootOwner', 'sourceCensus',
                       'sourceTotals', 'root', 'rootOwner', 'totals', 'hashedFiles', 'hashedBytes',
                       'copiedFiles', 'copiedBytes', 'destinationVerifiedBytes',
                       'requiresFinalMetadataResourceAndOriginalJobChecks', 'terminalReceiptQualified',
                       'policy'), 'closed provisional ordinary-copy candidate')
    require(value['schema'] == CANDIDATE_SCHEMA and value['status'] == CANDIDATE_STATUS and
            value['computedOutcome'] == PASS and value['producerSource'] == source and
            value['manifest'] == manifest_pin and
            value['provenanceSHA256'] == hashlib.sha256(canonical(provenance)).hexdigest() and
            value['sourceRoot'] == str(SOURCE) and value['sourceRootOwner'] == SOURCE_OWNER and
            value['sourceCensus'] == SOURCE_CENSUS and value['sourceTotals'] == source_totals and
            value['root'] == str(COPY) and value['rootOwner'] == _copy_owner(root_owner) and
            value['totals'] == totals and value['hashedFiles'] == value['copiedFiles'] == EXPECTED_FILES and
            value['hashedBytes'] == value['copiedBytes'] == value['destinationVerifiedBytes'] ==
                source_totals['logicalFileBytes'] == totals['logicalFileBytes'] and
            value['requiresFinalMetadataResourceAndOriginalJobChecks'] is True and
            value['terminalReceiptQualified'] is False and value['policy'] == _policy(),
            'candidate alone is provisional; exact source stream and whole verified ordinary copy')


def _qualify_stdout(value, source, manifest_pin):
    exact_keys(value, ('schema', 'status', 'producerSource', 'manifest', 'candidate', 'outputMetadata',
                       'sourceRoot', 'sourceRootOwner', 'sourceCensus', 'sourceTotals',
                       'root', 'rootOwner', 'totals', 'allSourceMetadataNamesXattrsExact',
                       'allCacheMetadataNamesXattrsExact', 'allProvenanceBytesAndMetadataExact',
                       'allOutputBytesAndMetadataExact', 'postWriteResources', 'elapsedSeconds',
                       'limits', 'policy'), 'one closed qualified ordinary-copy stdout')
    candidate_pin = fixed_pin(value['candidate'], CANDIDATE, RECEIPT_CAP)
    require(value['schema'] == STDOUT_SCHEMA and value['status'] == PASS and
            value['producerSource'] == source and value['manifest'] == manifest_pin and
            value['sourceRoot'] == str(SOURCE) and value['sourceRootOwner'] == SOURCE_OWNER and
            value['sourceCensus'] == SOURCE_CENSUS and value['root'] == str(COPY) and
            value['rootOwner'] == _copy_owner(value['rootOwner']) and
            value['allSourceMetadataNamesXattrsExact'] is True and
            value['allCacheMetadataNamesXattrsExact'] is True and
            value['allProvenanceBytesAndMetadataExact'] is True and
            value['allOutputBytesAndMetadataExact'] is True and value['policy'] == _policy() and
            value['limits'] == _limits() and
            type(value['elapsedSeconds']) in (int, float) and math.isfinite(value['elapsedSeconds']) and
            0 <= value['elapsedSeconds'] < WALL_SECONDS,
            'successful final stdout qualifies only the exact new ordinary lower')
    exact_keys(value['outputMetadata'], ('manifest', 'candidate'), 'both final control identities')
    exact_metadata(value['outputMetadata']['manifest'])
    exact_metadata(value['outputMetadata']['candidate'])
    _require_source_totals(value['sourceTotals'])
    _require_copy_totals(value['totals'], value['sourceTotals'])
    resources = value['postWriteResources']
    exact_keys(resources, ('rootFreeBytes', 'developmentFreeBytes', 'newOutputAllocatedBytes',
                           'newCopyAllocatedBytes', 'newCopyChargedBytes', 'copyParentReservationBytes',
                           'rootFloorBytes', 'developmentFloorBytes', 'rootNativeAdmissionBytes',
                           'developmentNativeAdmissionBytes', 'newOutputBudgetBytes', 'newCopyBudgetBytes'),
               'closed post-copy/write resources')
    require(all(integer(item) for item in resources.values()) and
            resources['rootFreeBytes'] >= resources['rootNativeAdmissionBytes'] == ROOT_NATIVE_ADMISSION and
            resources['developmentFreeBytes'] >= resources['developmentNativeAdmissionBytes'] ==
                DEV_NATIVE_ADMISSION and
            resources['rootFloorBytes'] == ROOT_FLOOR and resources['developmentFloorBytes'] == DEV_FLOOR and
            resources['newOutputAllocatedBytes'] <= resources['newOutputBudgetBytes'] == OUTPUT_BUDGET and
            resources['newCopyAllocatedBytes'] == value['totals']['allocatedBytes'] and
            resources['newCopyChargedBytes'] == value['totals']['chargedBytes'] and
            resources['copyParentReservationBytes'] == COPY_PARENT_RESERVE and
            resources['newCopyChargedBytes']+resources['copyParentReservationBytes'] <=
                resources['newCopyBudgetBytes'] == COPY_CAP,
            'exact final copy/evidence allocation and unchanged native admission floors')
    return candidate_pin


def _limits():
    return {'wallSeconds': WALL_SECONDS, 'addressSpaceBytes': ADDRESS_SPACE_BYTES,
            'entryCapPerTree': ENTRY_CAP, 'declaredTrees': 2, 'descriptorCap': FD_CAP,
            'manifestBytes': MANIFEST_CAP, 'candidateAndAdmissionBytes': RECEIPT_CAP,
            'maximumFileBytes': 256*MIB, 'fileSizeRLimitBytes': 256*MIB,
            'maximumSourcePayloadBytes': EXPECTED_LOGICAL_ENTRY_BYTES,
            'maximumDestinationVerificationBytes': EXPECTED_LOGICAL_ENTRY_BYTES,
            'outputBudgetBytes': OUTPUT_BUDGET, 'ordinaryCopyBudgetBytes': COPY_CAP,
            'newDirectoryCapBytes': COPY_DIRECTORY_CAP, 'copyParentReserveBytes': COPY_PARENT_RESERVE}


class FailedNative10Lower:
    """One qualified ordinary copy and one exact two-tree metadata pair."""
    def __init__(self, receipt_pin, manifest_pin, library_source_pin, checkpoint):
        self.receipt = fixed_pin(receipt_pin, ADMISSION, RECEIPT_CAP)
        self.manifest = fixed_pin(manifest_pin, MANIFEST, MANIFEST_CAP)
        self.source = fixed_pin(library_source_pin, LIBRARY, 262144, True)
        require(callable(checkpoint), 'mandatory caller finite checkpoint')
        self.checkpoint = checkpoint
        self._before = self._after = None
        self._attempted = {'before': False, 'after': False}
        self._failures = []
        scope = _ReadScope(checkpoint)
        try:
            provenance, failure = _provenance(scope, self.source)
            original_raw, _ = scope.raw('admission', self.receipt)
            original_job, outputs = _job(parse(original_raw), True)
            stdout = outputs[0]
            candidate_pin = _qualify_stdout(stdout, self.source, self.manifest)
            manifest_raw, _ = scope.raw('manifest', self.manifest, stdout['outputMetadata']['manifest'])
            manifest = parse(manifest_raw)
            source_rows, rows, root_owner = _manifest_rows(manifest, self.source, provenance, scope)
            candidate_raw, _ = scope.raw('candidate', candidate_pin, stdout['outputMetadata']['candidate'])
            _qualify_candidate(parse(candidate_raw), self.source, self.manifest, provenance,
                               manifest['sourceTotals'], manifest['totals'], root_owner)
            require(stdout['totals'] == manifest['totals'] and
                    stdout['sourceTotals'] == manifest['sourceTotals'] and stdout['rootOwner'] == root_owner and
                    len(scope.records) == CONTROL_COUNT and set(scope.records) == ALL_ROLES,
                    'all ten current-use controls and the independently qualified destination owner')
            scope.recheck()
            self._inputs = _public_records(scope)
            self._source_rows, self._rows = source_rows, rows
            self._source_totals, self._totals = dict(manifest['sourceTotals']), dict(manifest['totals'])
            self._root_owner = root_owner
            self._failure = failure
            self._candidate = candidate_pin
            self._admission_job_id = original_job['id']
        finally:
            scope.close()

    @property
    def input_pins(self):
        return {role: dict(pin_only(row), metadata=dict(row['metadata']))
                for role, row in self._inputs.items()}

    def _verify(self, phase):
        require(phase in ('before', 'after') and not self._attempted[phase],
                'one finite before/after attempt, never an implicit retry')
        require(phase != 'after' or self._attempted['before'], 'after follows original before attempt')
        self._attempted[phase] = True
        scope = _ReadScope(self.checkpoint)
        try:
            for role, row in self._inputs.items():
                pin = self.source if role == 'librarySource' else pin_only(row)
                scope.raw(role, pin, row['metadata'])
            _, source_totals = _walk_tree(scope, True, SOURCE_OWNER, self._source_rows)
            _, totals = _walk_tree(scope, False, self._root_owner, self._rows)
            _require_copy_totals(totals, source_totals)
            require(source_totals == self._source_totals and totals == self._totals and scope.payload_bytes == 0,
                    'both exact trees without any source or destination payload replay')
            scope.recheck()
            result = {'phase': phase, 'entries': EXPECTED_ENTRIES, 'files': EXPECTED_FILES,
                      'directories': EXPECTED_DIRECTORIES, 'controls': CONTROL_COUNT,
                      'sourceEntries': EXPECTED_ENTRIES, 'sourceCensus': dict(SOURCE_CENSUS),
                      'manifestSHA256': self.manifest['sha256'], 'cachePayloadBytesRead': 0,
                      'allSourceMetadataNamesXattrsExact': True,
                      'allMetadataNamesXattrsExact': True, 'allInputBytesAndMetadataExact': True,
                      'elapsedSeconds': time.monotonic()-scope.began}
            require(result['elapsedSeconds'] < WALL_SECONDS, 'finite complete metadata pair')
            if phase == 'before':
                self._before = result
            else:
                self._after = result
            return dict(result, sourceCensus=dict(result['sourceCensus']))
        except BaseException as error:
            self._failures.append({'phase': phase, 'type': type(error).__name__, 'message': str(error)[:1024]})
            raise
        finally:
            scope.close()

    def verify_before(self):
        return self._verify('before')

    def verify_after(self):
        return self._verify('after')

    def summary(self):
        complete = self._before is not None and self._after is not None and not self._failures
        status = 'VERIFIED_COMPLETE_PAIR' if complete else \
            ('FAILED' if self._failures else ('BEFORE_VERIFIED' if self._before is not None else 'PENDING'))
        return {'schema': REUSE_SCHEMA, 'status': status, 'completedPair': complete,
                'failures': [dict(row) for row in self._failures],
                'receipt': dict(self.receipt), 'manifest': dict(self.manifest),
                'librarySource': dict(self.source), 'candidate': dict(self._candidate),
                'root': str(COPY), 'rootOwner': list(self._root_owner), 'totals': dict(self._totals),
                'sourceRoot': str(SOURCE), 'sourceRootOwner': list(SOURCE_OWNER),
                'sourceCensus': dict(SOURCE_CENSUS), 'sourceTotals': dict(self._source_totals),
                'originalNative10Failure': dict(self._failure), 'admissionOriginalJobID': self._admission_job_id,
                'before': None if self._before is None else dict(self._before, sourceCensus=dict(self._before['sourceCensus'])),
                'after': None if self._after is None else dict(self._after, sourceCensus=dict(self._after['sourceCensus'])),
                'inputPinCount': len(self._inputs), 'cachePayloadBytesRead': 0,
                'wholeByteAdmissionReplayed': False, 'nativeAcceptance': False,
                'cacheHitOrBuildFitClaim': False}


def _resources(reserve_bytes, output_metadata, copy_totals=None):
    require(integer(reserve_bytes, 0, OUTPUT_BUDGET), 'bounded new evidence reservation')
    free = {}
    for key, path in (('rootFreeBytes', '/'), ('developmentFreeBytes', '/mnt/development')):
        values = os.statvfs(path)
        free[key] = values.f_bavail*values.f_frsize
    charged = sum(max(row['size'], row['blocks']*512) for row in output_metadata.values())
    copy_reserve = COPY_CAP if copy_totals is None else 0
    copy_allocated = 0 if copy_totals is None else copy_totals['allocatedBytes']
    copy_charged = 0 if copy_totals is None else copy_totals['chargedBytes']
    require(charged+reserve_bytes <= OUTPUT_BUDGET and
            copy_charged+COPY_PARENT_RESERVE <= COPY_CAP and
            free['rootFreeBytes'] >= ROOT_NATIVE_ADMISSION+copy_reserve and
            free['developmentFreeBytes'] >= DEV_NATIVE_ADMISSION+reserve_bytes,
            'complete ROOT copy/DEV evidence reservation preserves unchanged native admission floors')
    return dict(free, newOutputAllocatedBytes=charged, newCopyAllocatedBytes=copy_allocated,
                newCopyChargedBytes=copy_charged, copyParentReservationBytes=COPY_PARENT_RESERVE,
                rootFloorBytes=ROOT_FLOOR, developmentFloorBytes=DEV_FLOOR,
                rootNativeAdmissionBytes=ROOT_NATIVE_ADMISSION,
                developmentNativeAdmissionBytes=DEV_NATIVE_ADMISSION,
                newOutputBudgetBytes=OUTPUT_BUDGET, newCopyBudgetBytes=COPY_CAP)


def _outputs_absent(scope):
    old = len(scope.fds)
    try:
        fd, anchors = scope.directory(PREP)
        require(owner(os.fstat(fd)) == PREP_OWNER, 'exact private preparation namespace')
        for path in (MANIFEST, CANDIDATE, ADMISSION):
            try:
                os.stat(path.name, dir_fd=fd, follow_symlinks=False)
            except FileNotFoundError:
                continue
            raise RuntimeError('preserve existing copy control: '+path.name)
        scope.anchors(anchors)
    finally:
        scope.close_to(old)
    try:
        fd, anchors = scope.directory(COPY_PARENT)
        require(owner(os.fstat(fd)) == COPY_PARENT_OWNER, 'exact separately observed ROOT destination parent')
        try:
            os.stat(COPY.name, dir_fd=fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise RuntimeError('preserve existing ordinary-copy destination')
        scope.anchors(anchors)
    finally:
        scope.close_to(old)


def _write_control(scope, path, raw, created, previous_outputs, copy_totals):
    require(path in (MANIFEST, CANDIDATE) and type(raw) is bytes and
            len(raw) <= (MANIFEST_CAP if path == MANIFEST else RECEIPT_CAP),
            'only one bounded manifest and one bounded provisional candidate may be written')
    scope.check()
    geometry = os.statvfs(PREP)
    block = max(512, geometry.f_bsize, geometry.f_frsize)
    require(integer(block, 1), 'actual control-output allocation unit')
    reserve = ((len(raw)+block-1)//block)*block+2*block
    _resources(reserve, previous_outputs, copy_totals)
    scope.check()
    old = len(scope.fds)
    try:
        parent, anchors = scope.directory(PREP)
        require(owner(os.fstat(parent)) == PREP_OWNER, 'same exact output namespace')
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
        try:
            fd = scope.open(path.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                            os.O_NOFOLLOW | os.O_CLOEXEC, parent, 0o600)
            created.append(str(path))
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        os.fchmod(fd, 0o600)
        written = 0
        while written < len(raw):
            scope.check()
            count = os.write(fd, raw[written:written+65536])
            require(count > 0, 'positive complete new-control write')
            written += count
        os.fsync(fd)
        os.fsync(parent)
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_dev == 2064 and
                info.st_nlink == 1 and info.st_uid == info.st_gid == 0 and
                stat.S_IMODE(info.st_mode) == 0o600 and info.st_size == len(raw),
                'owned exclusive0600 single-link complete control')
        expected = metadata(info)
        require(metadata(os.stat(path.name, dir_fd=parent, follow_symlinks=False)) == expected,
                'same just-written output pathname')
        scope.anchors(anchors)
        return {'path': str(path), **digest(raw)}, expected
    finally:
        scope.close_to(old)


def main():
    require(sys.flags.isolated == 1 and sys.flags.dont_write_bytecode == 1 and
            sys.flags.optimize == 0 and os.geteuid() == 0 and os.uname().nodename == 'torah-social',
            'same-PID isolated unoptimized Oracle copy producer')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--admit', action='store_true', required=True)
    parser.add_argument('--self-bytes', type=int, required=True)
    parser.add_argument('--self-sha256', required=True)
    parser.add_argument('--self-git', required=True)
    args = parser.parse_args()
    source = fixed_pin({'path': str(LIBRARY), 'bytes': args.self_bytes,
                        'sha256': args.self_sha256, 'gitBlob': args.self_git}, LIBRARY, 262144, True)
    require(Path(__file__).absolute() == LIBRARY, 'one exact new installed library filename')
    began = time.monotonic()
    def check():
        require(time.monotonic()-began < WALL_SECONDS, 'fixed45-second complete copy admission')
    def interrupted(number, _frame):
        raise TimeoutError('bounded copy-admission signal '+str(number))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_AS, (ADDRESS_SPACE_BYTES, ADDRESS_SPACE_BYTES))
    resource.setrlimit(resource.RLIMIT_FSIZE, (256*MIB, 256*MIB))
    resource.setrlimit(resource.RLIMIT_NOFILE, (FD_CAP, FD_CAP))
    resource.setrlimit(resource.RLIMIT_CPU, (40, 45))
    for number in SIGNALS:
        signal.signal(number, interrupted)
    signal.setitimer(signal.ITIMER_REAL, WALL_SECONDS)
    os.umask(0o077)
    scope = _ReadScope(check)
    created = []
    accounting = {'createdFiles': 0, 'createdDirectories': 0, 'copiedBytes': 0,
                  'verifiedBytes': 0, 'completedFileChargedBytes': 0, 'rootOwner': None}
    outcome, exit_code = None, 1
    try:
        _outputs_absent(scope)
        _resources(OUTPUT_BUDGET, {})
        provenance, failure = _provenance(scope, source)
        source_rows, source_totals = _walk_tree(scope, True, SOURCE_OWNER)
        require(scope.payload_bytes == 0, 'whole pinned source census before any copy or payload read')
        _resources(OUTPUT_BUDGET, {})
        copied_rows, source_hashes, root_owner = _copy_tree(scope, source_rows, accounting)
        for name, digest_value in source_hashes.items():
            source_rows[name]['sha256'] = digest_value
        totals = _totals(copied_rows)
        _require_copy_totals(totals, source_totals)
        _walk_tree(scope, True, SOURCE_OWNER, source_rows)
        _walk_tree(scope, False, root_owner, copied_rows)
        manifest = {'schema': MANIFEST_SCHEMA, 'root': str(COPY), 'rootOwner': root_owner,
                    'sourceRoot': str(SOURCE), 'sourceRootOwner': SOURCE_OWNER,
                    'sourceCensus': dict(SOURCE_CENSUS), 'producerSource': source,
                    'provenanceInputs': provenance, 'sourceTotals': source_totals, 'totals': totals,
                    'entries': _manifest_entries(source_rows, copied_rows), 'policy': _policy()}
        manifest_raw = canonical(manifest)
        require(len(manifest_raw) <= MANIFEST_CAP, 'bounded complete two-tree correspondence manifest')
        _manifest_rows(manifest, source, provenance, scope)
        manifest_pin, manifest_metadata = _write_control(scope, MANIFEST, manifest_raw, created, {}, totals)
        retained, _ = scope.raw('manifest', manifest_pin, manifest_metadata)
        require(retained == manifest_raw, 'whole exact new manifest readback')
        candidate = {
            'schema': CANDIDATE_SCHEMA, 'status': CANDIDATE_STATUS, 'computedOutcome': PASS,
            'producerSource': source, 'manifest': manifest_pin,
            'provenanceSHA256': hashlib.sha256(canonical(provenance)).hexdigest(),
            'sourceRoot': str(SOURCE), 'sourceRootOwner': SOURCE_OWNER,
            'sourceCensus': dict(SOURCE_CENSUS), 'sourceTotals': source_totals,
            'root': str(COPY), 'rootOwner': root_owner, 'totals': totals,
            'hashedFiles': EXPECTED_FILES, 'hashedBytes': scope.payload_bytes,
            'copiedFiles': accounting['createdFiles'], 'copiedBytes': accounting['copiedBytes'],
            'destinationVerifiedBytes': accounting['verifiedBytes'],
            'requiresFinalMetadataResourceAndOriginalJobChecks': True,
            'terminalReceiptQualified': False, 'policy': _policy()}
        candidate_raw = canonical(candidate)
        _qualify_candidate(candidate, source, manifest_pin, provenance, source_totals, totals, root_owner)
        candidate_pin, candidate_metadata = _write_control(
            scope, CANDIDATE, candidate_raw, created, {'manifest': manifest_metadata}, totals)
        retained, _ = scope.raw('candidate', candidate_pin, candidate_metadata)
        require(retained == candidate_raw, 'whole provisional candidate readback')
        # No provisional artifact claims these later checks have already happened.
        final_source, final_source_totals = _walk_tree(scope, True, SOURCE_OWNER, source_rows)
        final_copy, final_copy_totals = _walk_tree(scope, False, root_owner, copied_rows)
        require(final_source == source_rows and final_copy == copied_rows and
                final_source_totals == source_totals and final_copy_totals == totals and
                len(scope.records) == 9, 'both final whole trees and all original/new controls exact')
        scope.recheck()
        scope.check()
        output_metadata = {'manifest': manifest_metadata, 'candidate': candidate_metadata}
        resources = _resources(0, output_metadata, totals)
        scope.check()
        outcome = {
            'schema': STDOUT_SCHEMA, 'status': PASS, 'producerSource': source,
            'manifest': manifest_pin, 'candidate': candidate_pin, 'outputMetadata': output_metadata,
            'sourceRoot': str(SOURCE), 'sourceRootOwner': SOURCE_OWNER,
            'sourceCensus': dict(SOURCE_CENSUS), 'sourceTotals': source_totals,
            'root': str(COPY), 'rootOwner': root_owner, 'totals': totals,
            'allSourceMetadataNamesXattrsExact': True, 'allCacheMetadataNamesXattrsExact': True,
            'allProvenanceBytesAndMetadataExact': True, 'allOutputBytesAndMetadataExact': True,
            'postWriteResources': resources, 'elapsedSeconds': time.monotonic()-began,
            'limits': _limits(), 'policy': _policy()}
        _qualify_stdout(outcome, source, manifest_pin)
        require(created == [str(MANIFEST), str(CANDIDATE)] and
                failure['status'] == 'FAIL' and failure['newNativeOrTestCredit'] == 0 and
                accounting['createdFiles'] == EXPECTED_FILES and
                accounting['createdDirectories'] == EXPECTED_DIRECTORIES,
                'only the new complete ordinary copy and two controls; original failure unchanged')
        exit_code = 0
    except BaseException as error:
        outcome = {'schema': STDOUT_SCHEMA, 'status': 'FAIL_COPY_ADMISSION_PRESERVED',
                   'producerSource': source, 'createdArtifacts': created,
                   'newCopyRootCreated': accounting['createdDirectories'] > 0,
                   'newCopyRoot': str(COPY), 'partialCopyRetainedUnqualified': True,
                   'candidateOrManifestAloneAccepted': False,
                   'error': {'type': type(error).__name__, 'message': str(error)[:1024]},
                   'elapsedSeconds': time.monotonic()-began,
                   'sourcePayloadBytesRead': scope.payload_bytes,
                   'confirmedDestinationBytesWritten': accounting['copiedBytes'],
                   'confirmedDestinationBytesVerified': accounting['verifiedBytes'],
                   'policy': _policy()}
    finally:
        scope.close()
    try:
        raw = canonical(outcome)
        require(len(raw) <= RECEIPT_CAP, 'one bounded original terminal stdout')
        check()
        sys.stdout.buffer.write(raw)
        sys.stdout.buffer.flush()
        check()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    return exit_code


if __name__ == '__main__':
    raise SystemExit(main())
