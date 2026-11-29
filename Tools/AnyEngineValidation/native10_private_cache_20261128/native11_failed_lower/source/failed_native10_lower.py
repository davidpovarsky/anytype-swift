#!/usr/bin/env python3
"""One fixed failed Native10 cache-upper admission and read-only lower guard.

Importing this module performs no I/O. Cache payloads are hashed only by the
separately invoked bounded producer. Reuse checks the independently pinned
successful original admission job, provisional candidate, manifest and source,
plus every original failure witness, then metadata/names/xattrs only. No
failed native outcome is promoted, no cache is mutated or relocated, and no
current process, original accounts or earlier plain-copy payloads are read.
"""
import argparse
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
LOWER = BUILD/'cache-upper'
LOWER_OWNER = [2064, 185102, 16832, 0, 0]
LIBRARY = PREP/'failed_native10_lower.py'
ADMISSION = PREP/'failed-native10-lower-admission.json'
MANIFEST = PREP/'failed-native10-lower-manifest.json'
CANDIDATE = PREP/'failed-native10-lower-candidate.json'
EXPECTED_ENTRIES, EXPECTED_FILES, EXPECTED_DIRECTORIES = 4749, 4492, 257
EXPECTED_LOGICAL_ENTRY_BYTES = 485741460
EXPECTED_ALLOCATED_BYTES = EXPECTED_CHARGED_BYTES = 501964800
ENTRY_CAP, FD_CAP, DEPTH_CAP = 8000, 32, 4
WALL_SECONDS, ADDRESS_SPACE_BYTES = 45, 256*MIB
MANIFEST_CAP, RECEIPT_CAP, CONTROL_CAP = 4*MIB, 32768, 64*MIB
CONTROL_COUNT = 10
ROOT_FLOOR, DEV_FLOOR, OUTPUT_BUDGET = 2*1024**3, 512*MIB, 8*MIB
MANIFEST_SCHEMA = 'pinkha-failed-native10-cache-lower-manifest-v1'
CANDIDATE_SCHEMA = 'pinkha-failed-native10-cache-lower-candidate-v1'
CANDIDATE_STATUS = 'PROVISIONAL_FAILED_NATIVE10_LOWER_REQUIRES_ORIGINAL_SUCCESSFUL_JOB'
STDOUT_SCHEMA = 'pinkha-failed-native10-cache-lower-byte-admission-v1'
PASS = 'PASS_FAILED_NATIVE10_CACHE_BYTES_AS_READONLY_LOWER_NOT_NATIVE_ACCEPTANCE'
REUSE_SCHEMA = 'pinkha-failed-native10-cache-lower-reuse-v1'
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
            'bounded cache xattr names')
    require(names == [], 'this finite lower admits no overlay/security/ACL or other xattrs')
    return []


def _totals(rows):
    return {'entries': len(rows),
            'files': sum(row['kind'] == 'file' for row in rows.values()),
            'directories': sum(row['kind'] == 'directory' for row in rows.values()),
            'logicalEntryBytes': sum(row['metadata']['size'] for row in rows.values()),
            'logicalFileBytes': sum(row['metadata']['size'] for row in rows.values() if row['kind'] == 'file'),
            'allocatedBytes': sum(row['metadata']['blocks']*512 for row in rows.values()),
            'chargedBytes': sum(max(row['metadata']['size'], row['metadata']['blocks']*512)
                                for row in rows.values())}


def _require_totals(value):
    exact_keys(value, ('entries', 'files', 'directories', 'logicalEntryBytes', 'logicalFileBytes',
                       'allocatedBytes', 'chargedBytes'), 'closed cache inventory totals')
    require(all(integer(item) for item in value.values()) and
            (value['entries'], value['files'], value['directories'], value['logicalEntryBytes'],
             value['allocatedBytes'], value['chargedBytes']) ==
            (EXPECTED_ENTRIES, EXPECTED_FILES, EXPECTED_DIRECTORIES, EXPECTED_LOGICAL_ENTRY_BYTES,
             EXPECTED_ALLOCATED_BYTES, EXPECTED_CHARGED_BYTES) and
            0 <= value['logicalFileBytes'] <= value['logicalEntryBytes'],
            'exact observed root-inclusive cache inventory; no extra root or directory bytes hashed')


def _walk(scope, expected=None, hash_files=False):
    require((expected is None) == hash_files, 'one producer hash pass or one declared metadata-only pass')
    old_count = len(scope.fds)
    observed, physical_ids = {}, set()
    hashed_before = scope.payload_bytes
    try:
        root_fd, anchors = scope.directory(LOWER)
        require(owner(os.fstat(root_fd)) == LOWER_OWNER, 'exact failed-run cache-upper physical owner')
        def visit(fd, relative, initial):
            scope.check()
            safe_relative(relative)
            require(relative not in observed and len(observed) < ENTRY_CAP, 'incremental entry/alias bound')
            current = os.fstat(fd)
            require(metadata(current) == initial and current.st_dev == 2064 and
                    current.st_uid == current.st_gid == 0 and
                    not (stat.S_IMODE(current.st_mode) & 0o7022),
                    'ordinary generated cache ownership, permissions and full opened identity')
            physical = (current.st_dev, current.st_ino)
            require(physical not in physical_ids, 'no repeated inode or hardlink alias')
            physical_ids.add(physical)
            kind = 'directory' if stat.S_ISDIR(current.st_mode) else 'file'
            require(stat.S_ISDIR(current.st_mode) or
                    (stat.S_ISREG(current.st_mode) and current.st_nlink == 1),
                    'only physical directories or single-link regular cache files')
            row = {'relativePath': relative, 'kind': kind, 'metadata': initial,
                   'xattrs': _empty_xattrs(scope, fd)}
            observed[relative] = row
            if expected is not None:
                require(relative in expected and expected[relative]['kind'] == kind and
                        expected[relative]['metadata'] == initial, 'exact declared current cache member')
            if kind == 'directory':
                names = []
                with os.scandir(fd) as entries:
                    for entry in entries:
                        scope.check()
                        require(len(names) < ENTRY_CAP and len(observed)+len(names) < ENTRY_CAP,
                                'incremental directory-discovery cap before list growth')
                        safe_relative(entry.name)
                        require('/' not in entry.name and entry.name not in ('', '.', '..'),
                                'one exact immediate child name')
                        names.append(entry.name)
                names.sort()
                require(len(names) == len(set(names)), 'unique immediate child names')
                row['names'] = names
                if expected is not None:
                    require(names == expected[relative]['names'], 'complete exact current child-name census')
                for name in names:
                    scope.check()
                    child_rel = relative+'/'+name if relative else name
                    safe_relative(child_rel)
                    before = os.stat(name, dir_fd=fd, follow_symlinks=False)
                    require(stat.S_ISDIR(before.st_mode) or stat.S_ISREG(before.st_mode),
                            'refuse symlinks, whiteouts and special cache entries before open')
                    count = len(scope.fds)
                    child = scope.open(name, DIR_FLAGS if stat.S_ISDIR(before.st_mode) else FILE_FLAGS, fd)
                    try:
                        visit(child, child_rel, metadata(before))
                        require(metadata(os.stat(name, dir_fd=fd, follow_symlinks=False)) == metadata(before),
                                'same current child pathname after read/list')
                    finally:
                        scope.close_to(count)
            else:
                require(integer(current.st_size, 0, 256*MIB), 'bounded regular generated cache file')
                if hash_files:
                    digestor, count = hashlib.sha256(), 0
                    while count <= current.st_size:
                        scope.check()
                        data = os.read(fd, min(262144, current.st_size+1-count))
                        if not data:
                            break
                        count += len(data)
                        scope.payload_bytes += len(data)
                        require(scope.payload_bytes <= EXPECTED_LOGICAL_ENTRY_BYTES,
                                'fixed aggregate cache-payload read bound')
                        digestor.update(data)
                    require(count == current.st_size, 'complete exact regular-file byte read')
                    row['sha256'] = digestor.hexdigest()
                else:
                    row['sha256'] = expected[relative]['sha256']
            require(_empty_xattrs(scope, fd) == row['xattrs'] and
                    metadata(os.fstat(fd)) == initial, 'full cache metadata and xattrs unchanged')
            if expected is not None:
                require(row == expected[relative], 'whole declared cache member exact')
        visit(root_fd, '', metadata(os.fstat(root_fd)))
        scope.anchors(anchors)
        totals = _totals(observed)
        _require_totals(totals)
        require(len(physical_ids) == EXPECTED_ENTRIES, 'complete unique physical cache census')
        if hash_files:
            require(scope.payload_bytes-hashed_before == totals['logicalFileBytes'],
                    'all4492 regular files hashed once, directory sizes excluded from payload total')
        else:
            require(set(observed) == set(expected) and scope.payload_bytes == hashed_before,
                    'complete metadata-only closure, with no cache payload replay')
        return observed, totals
    finally:
        scope.close_to(old_count)


def _manifest_rows(value, source, provenance, scope):
    exact_keys(value, ('schema', 'root', 'rootOwner', 'producerSource', 'provenanceInputs',
                       'totals', 'entries', 'policy'), 'closed new lower manifest')
    require(value['schema'] == MANIFEST_SCHEMA and value['root'] == str(LOWER) and
            value['rootOwner'] == LOWER_OWNER and value['producerSource'] == source and
            value['provenanceInputs'] == provenance and value['policy'] == _policy(),
            'exact independently qualified lower source/provenance/policy')
    require(type(value['entries']) is list and len(value['entries']) == EXPECTED_ENTRIES,
            'exact bounded manifest entry count including root')
    rows = {}
    for row in value['entries']:
        scope.check()
        require(type(row) is dict and row.get('kind') in ('directory', 'file'), 'manifest ordinary member')
        directory = row['kind'] == 'directory'
        exact_keys(row, ('relativePath', 'kind', 'metadata', 'xattrs', 'names' if directory else 'sha256'),
                   'closed manifest member')
        name = row['relativePath']
        safe_relative(name)
        require(name not in rows and row['xattrs'] == [], 'unique plain manifest member')
        info = exact_metadata(row['metadata'])
        require(info['device'] == 2064 and info['uid'] == info['gid'] == 0 and
                not (stat.S_IMODE(info['mode']) & 0o7022) and
                ((directory and stat.S_ISDIR(info['mode'])) or
                 (not directory and stat.S_ISREG(info['mode']) and info['nlink'] == 1)),
                'exact regular manifest kind/owner/mode')
        if directory:
            require(type(row['names']) is list and len(row['names']) <= ENTRY_CAP and
                    row['names'] == sorted(set(row['names'])), 'closed sorted directory names')
            for child in row['names']:
                scope.check()
                safe_relative(child)
                require(child and '/' not in child, 'immediate manifest child')
        else:
            require(integer(info['size'], 0, 256*MIB) and type(row['sha256']) is str and
                    re.fullmatch('[0-9a-f]{64}', row['sha256']), 'exact bounded full file hash')
        rows[name] = row
    require(list(rows) == sorted(rows) and '' in rows and rows['']['kind'] == 'directory' and
            [rows['']['metadata'][key] for key in ('device', 'inode', 'mode', 'uid', 'gid')] == LOWER_OWNER,
            'complete canonical root-first manifest')
    children = {name: [] for name, row in rows.items() if row['kind'] == 'directory'}
    for name in rows:
        scope.check()
        if not name:
            continue
        parent, _, child = name.rpartition('/')
        require(parent in children, 'every manifest child has its declared directory parent')
        children[parent].append(child)
    for name, names in children.items():
        scope.check()
        require(sorted(names) == rows[name]['names'], 'closed whole-manifest membership')
    totals = _totals(rows)
    _require_totals(totals)
    require(totals == value['totals'], 'exact complete manifest aggregate')
    return rows


def _policy():
    return {'cacheWrites': 0, 'cacheRelocations': 0, 'children': 0, 'processProbes': 0,
            'mounts': 0, 'accountReads': 0, 'oldPlainCopyPayloadReads': 0,
            'native10OutcomePreserved': 'FAIL', 'newTestEventsCredited': 0,
            'nativeAcceptance': False, 'cacheHitOrBuildFitClaim': False,
            'sourceCapOrRuntimeCapRaised': False, 'readOnlyLowerOnly': True,
            'emptyXattrsRequired': True, 'noAtimeExceptions': True,
            'rootInclusiveEntries': EXPECTED_ENTRIES}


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
            request['ownedDirectoryIdentities'][str(LOWER)] == LOWER_OWNER and
            ready['root'] == str(RUNTIME) and ready['buildRoot'] == str(BUILD) and
            ready['verifiedCacheOverlay']['upper'] == str(LOWER) and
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


def _qualify_candidate(value, source, manifest_pin, provenance, totals):
    exact_keys(value, ('schema', 'status', 'computedOutcome', 'producerSource', 'manifest',
                       'provenanceSHA256', 'root', 'rootOwner', 'totals', 'hashedFiles', 'hashedBytes',
                       'requiresFinalMetadataResourceAndOriginalJobChecks', 'terminalReceiptQualified',
                       'policy'), 'closed provisional candidate')
    require(value['schema'] == CANDIDATE_SCHEMA and value['status'] == CANDIDATE_STATUS and
            value['computedOutcome'] == PASS and value['producerSource'] == source and
            value['manifest'] == manifest_pin and
            value['provenanceSHA256'] == hashlib.sha256(canonical(provenance)).hexdigest() and
            value['root'] == str(LOWER) and value['rootOwner'] == LOWER_OWNER and
            value['totals'] == totals and value['hashedFiles'] == EXPECTED_FILES and
            value['hashedBytes'] == totals['logicalFileBytes'] and
            value['requiresFinalMetadataResourceAndOriginalJobChecks'] is True and
            value['terminalReceiptQualified'] is False and value['policy'] == _policy(),
            'candidate alone is provisional; it binds the exact whole-byte origin and manifest')


def _qualify_stdout(value, source, manifest_pin):
    exact_keys(value, ('schema', 'status', 'producerSource', 'manifest', 'candidate', 'outputMetadata',
                       'root', 'rootOwner', 'totals', 'allCacheMetadataNamesXattrsExact',
                       'allProvenanceBytesAndMetadataExact', 'allOutputBytesAndMetadataExact',
                       'postWriteResources', 'elapsedSeconds', 'limits', 'policy'),
               'one closed qualified terminal stdout')
    candidate_pin = fixed_pin(value['candidate'], CANDIDATE, RECEIPT_CAP)
    require(value['schema'] == STDOUT_SCHEMA and value['status'] == PASS and
            value['producerSource'] == source and value['manifest'] == manifest_pin and
            value['root'] == str(LOWER) and value['rootOwner'] == LOWER_OWNER and
            value['allCacheMetadataNamesXattrsExact'] is True and
            value['allProvenanceBytesAndMetadataExact'] is True and
            value['allOutputBytesAndMetadataExact'] is True and value['policy'] == _policy() and
            value['limits'] == _limits() and
            type(value['elapsedSeconds']) in (int, float) and math.isfinite(value['elapsedSeconds']) and
            0 <= value['elapsedSeconds'] < WALL_SECONDS,
            'original successful final stdout qualifies the fixed lower only')
    exact_keys(value['outputMetadata'], ('manifest', 'candidate'), 'both exact final output identities')
    exact_metadata(value['outputMetadata']['manifest'])
    exact_metadata(value['outputMetadata']['candidate'])
    _require_totals(value['totals'])
    resources = value['postWriteResources']
    exact_keys(resources, ('rootFreeBytes', 'developmentFreeBytes', 'newOutputAllocatedBytes',
                           'rootFloorBytes', 'developmentFloorBytes', 'newOutputBudgetBytes'),
               'closed post-write resource gate')
    require(all(integer(item) for item in resources.values()) and
            resources['rootFreeBytes'] >= resources['rootFloorBytes'] == ROOT_FLOOR and
            resources['developmentFreeBytes'] >= resources['developmentFloorBytes'] == DEV_FLOOR and
            resources['newOutputAllocatedBytes'] <= resources['newOutputBudgetBytes'] == OUTPUT_BUDGET,
            'original post-write admission floor and bounded new evidence allocation')
    return candidate_pin


def _limits():
    return {'wallSeconds': WALL_SECONDS, 'addressSpaceBytes': ADDRESS_SPACE_BYTES,
            'entryCap': ENTRY_CAP, 'descriptorCap': FD_CAP, 'manifestBytes': MANIFEST_CAP,
            'candidateAndAdmissionBytes': RECEIPT_CAP, 'maximumFileBytes': 256*MIB,
            'maximumPayloadBytes': EXPECTED_LOGICAL_ENTRY_BYTES, 'outputBudgetBytes': OUTPUT_BUDGET}


class FailedNative10Lower:
    """One independently qualified origin and one metadata-before/after pair."""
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
            rows = _manifest_rows(manifest, self.source, provenance, scope)
            candidate_raw, _ = scope.raw('candidate', candidate_pin, stdout['outputMetadata']['candidate'])
            _qualify_candidate(parse(candidate_raw), self.source, self.manifest, provenance, manifest['totals'])
            require(stdout['totals'] == manifest['totals'] and len(scope.records) == CONTROL_COUNT and
                    set(scope.records) == ALL_ROLES, 'all ten independent current-use controls')
            scope.recheck()
            self._inputs = _public_records(scope)
            self._rows = rows
            self._totals = dict(manifest['totals'])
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
        require(phase != 'after' or self._attempted['before'], 'after follows the original before attempt')
        self._attempted[phase] = True
        scope = _ReadScope(self.checkpoint)
        try:
            for role, row in self._inputs.items():
                pin = self.source if role == 'librarySource' else pin_only(row)
                scope.raw(role, pin, row['metadata'])
            _, totals = _walk(scope, self._rows, False)
            require(totals == self._totals and scope.payload_bytes == 0,
                    'exact admitted lower metadata without repeating cached payload hashes')
            scope.recheck()
            result = {'phase': phase, 'entries': EXPECTED_ENTRIES, 'files': EXPECTED_FILES,
                      'directories': EXPECTED_DIRECTORIES, 'controls': CONTROL_COUNT,
                      'manifestSHA256': self.manifest['sha256'], 'cachePayloadBytesRead': 0,
                      'allMetadataNamesXattrsExact': True, 'allInputBytesAndMetadataExact': True,
                      'elapsedSeconds': time.monotonic()-scope.began}
            require(result['elapsedSeconds'] < WALL_SECONDS, 'finite complete metadata pass')
            if phase == 'before':
                self._before = result
            else:
                self._after = result
            return dict(result)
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
                'root': str(LOWER), 'rootOwner': list(LOWER_OWNER), 'totals': dict(self._totals),
                'originalNative10Failure': dict(self._failure), 'admissionOriginalJobID': self._admission_job_id,
                'before': None if self._before is None else dict(self._before),
                'after': None if self._after is None else dict(self._after),
                'inputPinCount': len(self._inputs), 'cachePayloadBytesRead': 0,
                'wholeByteAdmissionReplayed': False, 'nativeAcceptance': False,
                'cacheHitOrBuildFitClaim': False}


def _resources(reserve_bytes, output_metadata):
    require(integer(reserve_bytes, 0, OUTPUT_BUDGET), 'finite new evidence reservation')
    free = {}
    for key, path in (('rootFreeBytes', '/'), ('developmentFreeBytes', '/mnt/development')):
        values = os.statvfs(path)
        free[key] = values.f_bavail*values.f_frsize
    charged = sum(max(row['size'], row['blocks']*512) for row in output_metadata.values())
    require(charged+reserve_bytes <= OUTPUT_BUDGET and free['rootFreeBytes'] >= ROOT_FLOOR and
            free['developmentFreeBytes'] >= DEV_FLOOR+reserve_bytes,
            'unchanged root/development floors and bounded new control artifacts')
    return dict(free, newOutputAllocatedBytes=charged, rootFloorBytes=ROOT_FLOOR,
                developmentFloorBytes=DEV_FLOOR, newOutputBudgetBytes=OUTPUT_BUDGET)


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
            raise RuntimeError('exclusive new lower artifact already exists: '+path.name)
        scope.anchors(anchors)
    finally:
        scope.close_to(old)


def _write_control(scope, path, raw, created, previous_outputs):
    require(path in (MANIFEST, CANDIDATE) and type(raw) is bytes and
            len(raw) <= (MANIFEST_CAP if path == MANIFEST else RECEIPT_CAP),
            'only one bounded manifest and one bounded provisional candidate may be written')
    scope.check()
    geometry = os.statvfs(PREP)
    block = max(512, geometry.f_bsize, geometry.f_frsize)
    require(integer(block, 1), 'actual control-output allocation unit')
    reserve = ((len(raw)+block-1)//block)*block+2*block
    _resources(reserve, previous_outputs)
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
            'exact same-PID isolated unoptimized Oracle producer entry')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--admit', action='store_true', required=True)
    parser.add_argument('--self-bytes', type=int, required=True)
    parser.add_argument('--self-sha256', required=True)
    parser.add_argument('--self-git', required=True)
    args = parser.parse_args()
    source = fixed_pin({'path': str(LIBRARY), 'bytes': args.self_bytes,
                        'sha256': args.self_sha256, 'gitBlob': args.self_git}, LIBRARY, 262144, True)
    require(Path(__file__).absolute() == LIBRARY, 'one exact installed source filename')
    began = time.monotonic()
    def check():
        require(time.monotonic()-began < WALL_SECONDS, 'fixed45-second whole admission')
    def interrupted(number, _frame):
        raise TimeoutError('bounded admission signal '+str(number))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_AS, (ADDRESS_SPACE_BYTES, ADDRESS_SPACE_BYTES))
    resource.setrlimit(resource.RLIMIT_FSIZE, (MANIFEST_CAP, MANIFEST_CAP))
    resource.setrlimit(resource.RLIMIT_NOFILE, (FD_CAP, FD_CAP))
    resource.setrlimit(resource.RLIMIT_CPU, (40, 45))
    for number in SIGNALS:
        signal.signal(number, interrupted)
    signal.setitimer(signal.ITIMER_REAL, WALL_SECONDS)
    os.umask(0o077)
    scope = _ReadScope(check)
    created = []
    outcome, exit_code = None, 1
    try:
        _outputs_absent(scope)
        _resources(OUTPUT_BUDGET, {})
        provenance, failure = _provenance(scope, source)
        rows, totals = _walk(scope, None, True)
        manifest = {'schema': MANIFEST_SCHEMA, 'root': str(LOWER), 'rootOwner': LOWER_OWNER,
                    'producerSource': source, 'provenanceInputs': provenance, 'totals': totals,
                    'entries': [rows[name] for name in sorted(rows)], 'policy': _policy()}
        manifest_raw = canonical(manifest)
        require(len(manifest_raw) <= MANIFEST_CAP, 'bounded complete root-inclusive manifest encoding')
        _manifest_rows(manifest, source, provenance, scope)
        manifest_pin, manifest_metadata = _write_control(scope, MANIFEST, manifest_raw, created, {})
        retained, _ = scope.raw('manifest', manifest_pin, manifest_metadata)
        require(retained == manifest_raw, 'complete new manifest readback')
        candidate = {
            'schema': CANDIDATE_SCHEMA, 'status': CANDIDATE_STATUS, 'computedOutcome': PASS,
            'producerSource': source, 'manifest': manifest_pin,
            'provenanceSHA256': hashlib.sha256(canonical(provenance)).hexdigest(),
            'root': str(LOWER), 'rootOwner': LOWER_OWNER, 'totals': totals,
            'hashedFiles': EXPECTED_FILES, 'hashedBytes': scope.payload_bytes,
            'requiresFinalMetadataResourceAndOriginalJobChecks': True,
            'terminalReceiptQualified': False, 'policy': _policy()}
        candidate_raw = canonical(candidate)
        _qualify_candidate(candidate, source, manifest_pin, provenance, totals)
        candidate_pin, candidate_metadata = _write_control(
            scope, CANDIDATE, candidate_raw, created, {'manifest': manifest_metadata})
        retained, _ = scope.raw('candidate', candidate_pin, candidate_metadata)
        require(retained == candidate_raw, 'complete provisional candidate readback')
        # The candidate never claims these later checks have happened.
        after, after_totals = _walk(scope, rows, False)
        require(after == rows and after_totals == totals and len(scope.records) == 9,
                'whole final lower metadata/name/xattr closure and all original/new controls')
        scope.recheck()
        scope.check()
        output_metadata = {'manifest': manifest_metadata, 'candidate': candidate_metadata}
        resources = _resources(0, output_metadata)
        scope.check()
        outcome = {
            'schema': STDOUT_SCHEMA, 'status': PASS, 'producerSource': source,
            'manifest': manifest_pin, 'candidate': candidate_pin, 'outputMetadata': output_metadata,
            'root': str(LOWER), 'rootOwner': LOWER_OWNER, 'totals': totals,
            'allCacheMetadataNamesXattrsExact': True, 'allProvenanceBytesAndMetadataExact': True,
            'allOutputBytesAndMetadataExact': True, 'postWriteResources': resources,
            'elapsedSeconds': time.monotonic()-began, 'limits': _limits(), 'policy': _policy()}
        _qualify_stdout(outcome, source, manifest_pin)
        require(created == [str(MANIFEST), str(CANDIDATE)] and
                failure['status'] == 'FAIL' and failure['newNativeOrTestCredit'] == 0,
                'only two new controls, original native failure and zero credit preserved')
        exit_code = 0
    except BaseException as error:
        outcome = {'schema': STDOUT_SCHEMA, 'status': 'FAIL_LOWER_ADMISSION_PRESERVED',
                   'producerSource': source, 'createdArtifacts': created,
                   'candidateOrManifestAloneAccepted': False,
                   'error': {'type': type(error).__name__, 'message': str(error)[:1024]},
                   'elapsedSeconds': time.monotonic()-began,
                   'cachePayloadBytesRead': scope.payload_bytes, 'policy': _policy()}
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        scope.close()
    raw = canonical(outcome)
    require(len(raw) <= RECEIPT_CAP, 'one bounded original terminal stdout')
    sys.stdout.buffer.write(raw)
    sys.stdout.buffer.flush()
    return exit_code


if __name__ == '__main__':
    raise SystemExit(main())
