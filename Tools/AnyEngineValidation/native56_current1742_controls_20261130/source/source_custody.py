"""Exact native56 private source copy and subsequent byte/identity audits.

Import-safe. This module does not create the runtime namespace, inspect a cache,
load model or GNU controls, spawn, compile, or grant native runtime admission.
The frozen owner supplies already anchored read-only root descriptors and its
live original resource/deadline/reservation functions. The caller must finish
all actual prerequisite and ownership gates before calling stage().
"""
import fcntl
import hashlib
import json
import os
from pathlib import PurePosixPath
import signal
import stat

SPEC = json.loads("{\"schema\":\"pinkha-native56-fixed-source-stage-spec-v1\",\"roots\":{\"ANY\":{\"path\":\"/var/lib/pinkha-w1-structural-native56-current1742-20261129-metadata1/candidate\",\"owner\":[\"2049\",\"2911388\",\"16832\",\"0\",\"0\"],\"files\":904,\"bytes\":10844293,\"emptySDKMountpointOwner\":[\"2049\",\"2913925\",\"16832\",\"0\",\"0\"]},\"SDK\":{\"path\":\"/var/lib/pinkha-w1-structural-sdk838-20261129-metadata1/candidate\",\"owner\":[\"2049\",\"2911391\",\"16832\",\"0\",\"0\"],\"files\":838,\"bytes\":7808092}},\"output\":\"/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1\",\"sdkPrefix\":\".runtime-artifacts/sdk-source\",\"mapPins\":{\"combined\":{\"gitBlob\":\"6a105138f1d6167b06f8bc6fc726205a059dbd98\",\"bytes\":398558,\"sha256\":\"42a84362fc5cbc9dac3ce4862c0df8d2774215a5835657d854e187ba927e0d16\"},\"SDK\":{\"gitBlob\":\"c8ef22cd5cb1774a1ae4e7ffdcd933381afb3e95\",\"bytes\":166640,\"sha256\":\"9f3915e3d8d8c48dba82d518883126b5ecbdca6200ab0622ae10f8fcfa40442f\"}},\"metadataQualification\":{\"gitBlob\":\"6ea1e2cf905b74d073972fe012d430d451fa95c1\",\"bytes\":148221,\"sha256\":\"a38f7afe701dd477f71da9f1a4f2a4f469bbac6e9a025c2ab4a838c57355de76\"},\"sourceAudit\":{\"gitBlob\":\"ee982cc561bb9b2c9032e717521c29970563a602\",\"bytes\":1618725,\"sha256\":\"9e358f223535eb85e3aafe8d2de3df8c7160dcfe2bb080831440bd6fde22c88e\"},\"files\":1742,\"logicalBytes\":18652385,\"directoriesIncludingRoot\":132,\"maximumFileBytes\":697272,\"physicalFileMode\":384,\"physicalDirectoryMode\":448,\"originalMapModesRemainProvenance\":true,\"sourceAuditHistoricalFieldCount\":10,\"runtimeReadAtimeMayChange\":true,\"externalInputsOrRuntimeQualified\":false}")
READ_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
DIRECTORY_FLAGS = READ_FLAGS | os.O_DIRECTORY
WRITE_FLAGS = os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC
OWNED_SIGNALS = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
READ_BLOCK = 65536
MAX_COMPONENT_FDS = 4
MAX_TREE_ENTRIES = 2048


def need(value, message):
    if not value:
        raise RuntimeError(message)


def full11(st):
    return [str(getattr(st, key)) for key in
            ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
             'st_size', 'st_blocks', 'st_atime_ns', 'st_mtime_ns', 'st_ctime_ns')]


def owner5(st):
    return full11(st)[:5]


def without_atime(row):
    need(type(row) is list and len(row) == 11 and
         all(type(x) is str and x.isdecimal() for x in row),
         'eleven exact nonnegative decimal metadata strings')
    return row[:8] + row[9:]


def pairs_unique(rows):
    out = {}
    for key, value in rows:
        need(key not in out, 'no duplicate source map field')
        out[key] = value
    return out


def invalid_constant(value):
    raise RuntimeError('nonfinite source map literal ' + value)


def whole_pin(raw, expected):
    need(type(raw) is bytes and len(raw) == expected['bytes'] and
         hashlib.sha256(raw).hexdigest() == expected['sha256'] and
         hashlib.sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest() ==
         expected['gitBlob'], 'whole original source-map length/SHA256/Git')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=pairs_unique,
                      parse_constant=invalid_constant)


def relative(value):
    need(type(value) is str and 0 < len(value) <= 4096 and
         str(PurePosixPath(value)) == value and not value.startswith('/') and
         '\\' not in value and '\0' not in value and
         all(part not in ('', '.', '..') and len(part) <= 255
             for part in value.split('/')) and len(value.split('/')) <= 8,
         'closed bounded source-relative path')
    return value


def private_directory(st):
    need(stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o700 and
         st.st_uid == st.st_gid == 0, 'physical root-owned private source directory')


def private_file(st, expected):
    need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o600 and
         st.st_uid == st.st_gid == 0 and st.st_nlink == 1 and
         st.st_size == expected['bytes'] and 0 <= st.st_size <= SPEC['maximumFileBytes'],
         'exact private source regular file, single link and declared size')


def source_tree(files, empty_directories=()):
    tree = {'': {}}
    for name in sorted(files):
        relative(name)
        parts = name.split('/')
        parent = ''
        for part in parts[:-1]:
            current = parent + '/' + part if parent else part
            need(tree[parent].get(part) in (None, 'directory'), 'no file/directory collision')
            tree[parent][part] = 'directory'
            tree.setdefault(current, {})
            parent = current
        leaf = parts[-1]
        need(leaf not in tree[parent], 'one source file path')
        tree[parent][leaf] = 'file'
    for name in empty_directories:
        relative(name)
        parent = ''
        for part in name.split('/'):
            current = parent + '/' + part if parent else part
            need(tree[parent].get(part) in (None, 'directory'), 'fixed empty mountpoint path')
            tree[parent][part] = 'directory'
            tree.setdefault(current, {})
            parent = current
        need(not tree[parent], 'SDK metadata mountpoint is currently empty')
    need(sum(len(entries) for entries in tree.values()) < MAX_TREE_ENTRIES,
         'fixed complete source tree discovery bound')
    return tree


def validate_maps(combined_raw, sdk_raw):
    combined = whole_pin(combined_raw, SPEC['mapPins']['combined'])
    sdk = whole_pin(sdk_raw, SPEC['mapPins']['SDK'])
    for value in (combined, sdk):
        need(type(value) is dict and type(value.get('files')) is dict and
             type(value.get('modes')) is dict and
             set(value['files']) == set(value['modes']), 'whole map membership and provenance modes')
        for name, row in value['files'].items():
            relative(name)
            need(type(row) is dict and set(row) == {'bytes', 'sha256'} and
                 type(row['bytes']) is int and 0 <= row['bytes'] <= SPEC['maximumFileBytes'] and
                 type(row['sha256']) is str and len(row['sha256']) == 64 and
                 all(x in '0123456789abcdef' for x in row['sha256']) and
                 type(value['modes'][name]) is int and
                 value['modes'][name] in (0o600, 0o644, 0o700),
                 'exact whole expected source pin and original mode provenance')
    prefix = SPEC['sdkPrefix'] + '/'
    sdk_part = {name[len(prefix):]: row for name, row in combined['files'].items()
                if name.startswith(prefix)}
    sdk_modes = {name[len(prefix):]: mode for name, mode in combined['modes'].items()
                 if name.startswith(prefix)}
    outer = {name: row for name, row in combined['files'].items() if not name.startswith(prefix)}
    need(sdk_part == sdk['files'] and sdk_modes == sdk['modes'] and
         len(combined['files']) == SPEC['files'] == 1742 and
         sum(row['bytes'] for row in combined['files'].values()) == SPEC['logicalBytes'],
         'entire exact combined1742 and SDK838 inverse')
    for context, rows in (('ANY', outer), ('SDK', sdk['files'])):
        need(len(rows) == SPEC['roots'][context]['files'] and
             sum(row['bytes'] for row in rows.values()) == SPEC['roots'][context]['bytes'],
             'whole two current candidates with no source omission')
    tree = source_tree(combined['files'])
    need(len(tree) == SPEC['directoriesIncludingRoot'] == 132,
         'whole fixed private runtime directory membership')
    return combined, {'ANY': outer, 'SDK': sdk['files']}


class Native56SourceCustody:
    """Own only opened child FDs. The three root FDs remain the owner's.

    root descriptors must be physically anchored by the exact owner. No path
    alias or historical10-field receipt is upgraded into a current full11 read.
    reserve(bytes) checks all original output/cache/floor budgets prospectively;
    it does not grant authority or silently enlarge a cap.
    """
    def __init__(self, any_fd, sdk_fd, destination_fd, combined_raw, sdk_raw,
                 deadline, resource_guard, reserve):
        need(all(type(fd) is int and fd >= 3 for fd in (any_fd, sdk_fd, destination_fd)) and
             len({any_fd, sdk_fd, destination_fd}) == 3 and
             all(callable(x) for x in (deadline, resource_guard, reserve)),
             'three distinct already-anchored root FDs and exact owner guard functions')
        self.deadline, self.resource_guard, self.reserve = deadline, resource_guard, reserve
        self.combined, self.inputs = validate_maps(combined_raw, sdk_raw)
        self.roots = {'ANY': any_fd, 'SDK': sdk_fd, 'STAGED': destination_fd}
        self.anchors, self.opened, self.borrowed = {}, {}, frozenset(self.roots.values())
        self._fd_pending, self._fd_failed, self._fd_errors = None, False, []
        self.phase, self.finished = 'NEW', False
        self.input_rows, self.staged_rows, self.audits = {}, {}, []
        self.created, self.stage_bytes, self.read_bytes = [], 0, 0
        self.read_probes, self.read_calls = 0, 0
        self.trees = {
            'ANY': source_tree(self.inputs['ANY'], (SPEC['sdkPrefix'],)),
            'SDK': source_tree(self.inputs['SDK']),
            'STAGED': source_tree(self.combined['files'])}
        for context, fd in self.roots.items():
            st = os.fstat(fd)
            private_directory(st)
            flags = fcntl.fcntl(fd, fcntl.F_GETFL)
            need(not os.get_inheritable(fd) and (flags & os.O_ACCMODE) == os.O_RDONLY and
                 flags & os.O_DIRECTORY and flags & os.O_NOFOLLOW and flags & os.O_NOATIME,
                 'owner opened each directory with the closed readonly/no-follow/no-atime flags')
            if context != 'STAGED':
                need(owner5(st) == SPEC['roots'][context]['owner'],
                     'exact actually observed candidate root, not an invented source owner')
            self.anchors[context] = full11(st)
        self.deadline()
        self.resource_guard()

    def tick(self):
        self.deadline()
        need(not self.finished and not self._fd_failed,
             'live source-custody component without descriptor failure')
        for context, fd in self.roots.items():
            st = os.fstat(fd)
            private_directory(st)
            if context == 'STAGED':
                need(owner5(st) == self.anchors[context][:5],
                     'same caller-owned private destination root')
            else:
                need(full11(st) == self.anchors[context],
                     'current immutable candidate root full11 unchanged')
        self.resource_guard()
        self.deadline()

    def acquire(self, operation):
        self.tick()
        need(not self._fd_failed and self._fd_pending is None and
             len(self.opened) < MAX_COMPONENT_FDS,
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
                    if len(self._fd_errors) < MAX_COMPONENT_FDS:
                        self._fd_errors.append('registration cleanup: ' +
                            type(error).__name__ + ': ' + str(error)[:256])
                else:
                    self._fd_pending = None
                raise
            self._fd_pending = None
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        need(not os.get_inheritable(fd), 'component FD is noninheritable')
        return fd

    def close(self, fd):
        need(fd not in self.borrowed, 'never close the caller-owned borrowed root')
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
                    del self.opened[fd]
                except BaseException as error:
                    self._fd_failed = True
                    if len(self._fd_errors) < MAX_COMPONENT_FDS:
                        self._fd_errors.append('owned close or bookkeeping: ' +
                            type(error).__name__ + ': ' + str(error)[:256])
                    raise
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def _cleanup_fds(self):
        # This bounded failure path performs no fresh resource/deadline work.
        # Uncertain registered or emergency custody is retained, never retried.
        for fd in tuple(reversed(self.opened)):
            if self.opened[fd]['uncertainClose']:
                continue
            try:
                self.close(fd)
            except BaseException as error:
                self._fd_failed = True
                if (not self.opened.get(fd, {}).get('uncertainClose', False) and
                        len(self._fd_errors) < MAX_COMPONENT_FDS):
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

    def directory(self, context, name):
        need(context in self.roots and (name == '' or name in self.trees[context]),
             'only an exact derived directory')
        fd = self.roots[context]
        if not name:
            return fd
        try:
            for part in name.split('/'):
                self.tick()
                before = os.stat(part, dir_fd=fd, follow_symlinks=False)
                private_directory(before)
                child = self.acquire(lambda: os.open(part, DIRECTORY_FLAGS, dir_fd=fd))
                try:
                    need(full11(os.fstat(child)) ==
                         full11(os.stat(part, dir_fd=fd, follow_symlinks=False)) == full11(before),
                         'directory before/open/name full11')
                except BaseException:
                    self.close(child)
                    raise
                if fd not in self.borrowed:
                    self.close(fd)
                fd = child
            return fd
        except BaseException:
            if fd not in self.borrowed:
                self.close(fd)
            raise

    def release_directory(self, fd):
        if fd not in self.borrowed:
            self.close(fd)

    def names(self, fd, expected):
        self.tick()
        before, found, entries = full11(os.fstat(fd)), set(), None
        try:
            previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
            try:
                entries = os.scandir(fd)
            finally:
                signal.pthread_sigmask(signal.SIG_SETMASK, previous)
            with entries:
                for entry in entries:
                    self.tick()
                    need(len(found) < len(expected) and entry.name in expected and
                         entry.name not in found, 'incremental exact source membership')
                    found.add(entry.name)
        finally:
            if entries is not None:
                entries.close()
        need(found == set(expected) and full11(os.fstat(fd)) == before,
             'whole bounded directory names and full11 unchanged')

    def census(self, context, allow_runtime_atime=False):
        self.tick()
        result = {'directories': {}, 'files': {}}
        tree = self.trees[context]
        files = self.combined['files'] if context == 'STAGED' else self.inputs[context]
        count = 0
        for directory in sorted(tree, key=lambda x: (x.count('/'), x)):
            self.tick()
            fd = self.directory(context, directory)
            try:
                self.names(fd, tree[directory])
                identity = full11(os.fstat(fd))
                result['directories'][directory] = identity
                for name, kind in sorted(tree[directory].items()):
                    self.tick()
                    count += 1
                    need(count < MAX_TREE_ENTRIES, 'finite exact complete source census')
                    st = os.stat(name, dir_fd=fd, follow_symlinks=False)
                    relative_name = directory + '/' + name if directory else name
                    if kind == 'directory':
                        private_directory(st)
                    else:
                        private_file(st, files[relative_name])
                        result['files'][relative_name] = full11(st)
            finally:
                self.release_directory(fd)
        need(set(result['files']) == set(files) and set(result['directories']) == set(tree),
             'all and only expected source entries')
        if context == 'ANY':
            need(result['directories'][SPEC['sdkPrefix']][:5] ==
                 SPEC['roots']['ANY']['emptySDKMountpointOwner'],
                 'actual empty metadata SDK mountpoint owner retained')
        if context == 'STAGED' and self.staged_rows:
            previous = self.staged_rows
            for kind in ('directories', 'files'):
                need(set(result[kind]) == set(previous[kind]), 'same staged entry membership')
                for name, identity in result[kind].items():
                    wanted = previous[kind][name]
                    need((without_atime(identity) == without_atime(wanted)
                          if allow_runtime_atime else identity == wanted),
                         'all staged full11 fields unchanged except explicitly allowed runtime read atime')
        self.tick()
        return result

    def read_file(self, context, name, expected, pass_limit, wanted=None, runtime_atime=False):
        self.tick()
        parent, _, leaf = name.rpartition('/')
        fd_parent = self.directory(context, parent)
        fd = None
        try:
            before = os.stat(leaf, dir_fd=fd_parent, follow_symlinks=False)
            private_file(before, expected)
            before_id = full11(before)
            if wanted is not None:
                need((without_atime(before_id) == without_atime(wanted)
                      if runtime_atime else before_id == wanted),
                     'exact retained current source identity before whole reread')
            fd = self.acquire(lambda: os.open(leaf, READ_FLAGS, dir_fd=fd_parent))
            need(full11(os.fstat(fd)) == before_id ==
                 full11(os.stat(leaf, dir_fd=fd_parent, follow_symlinks=False)),
                 'whole-source before/open/name full11')
            body = bytearray()
            while len(body) < expected['bytes']:
                self.tick()
                count = min(READ_BLOCK, expected['bytes']-len(body))
                need(self.read_bytes + count <= pass_limit,
                     'prospective exact source-pass payload cap')
                block = os.read(fd, count)
                self.read_calls += 1
                need(0 < len(block) <= count, 'complete exact source payload')
                self.read_bytes += len(block)
                body.extend(block)
            self.tick()
            need(self.read_probes < SPEC['files'], 'one bounded EOF probe per source file per pass')
            self.read_probes += 1
            need(os.read(fd, 1) == b'', 'exact source EOF')
            self.read_calls += 1
            need(full11(os.fstat(fd)) ==
                 full11(os.stat(leaf, dir_fd=fd_parent, follow_symlinks=False)) == before_id,
                 'whole-source after/name full11 unchanged')
            raw = bytes(body)
            need(hashlib.sha256(raw).hexdigest() == expected['sha256'],
                 'every source payload matches the exact current map')
            self.tick()
            return raw, before_id
        finally:
            if fd is not None:
                self.close(fd)
            self.release_directory(fd_parent)

    def make_directories(self):
        need(self.phase == 'STAGING', 'directories only during one admitted stage')
        tree = self.trees['STAGED']
        for name in sorted((x for x in tree if x), key=lambda x: (x.count('/'), x)):
            self.tick()
            parent, _, leaf = name.rpartition('/')
            fd = self.directory('STAGED', parent)
            try:
                unit = max(512, os.fstatvfs(fd).f_bsize, os.fstatvfs(fd).f_frsize)
                self.reserve(2*unit)
                previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
                try:
                    os.mkdir(leaf, 0o700, dir_fd=fd)
                    self.created.append(name + '/')
                finally:
                    signal.pthread_sigmask(signal.SIG_SETMASK, previous)
                st = os.stat(leaf, dir_fd=fd, follow_symlinks=False)
                private_directory(st)
                child = self.directory('STAGED', name)
                try:
                    os.fsync(child)
                finally:
                    self.release_directory(child)
                os.fsync(fd)
            finally:
                self.release_directory(fd)
            self.tick()
        need(len(self.created) == SPEC['directoriesIncludingRoot']-1,
             'exact new private source directory count')

    def write_file(self, name, raw, expected):
        need(self.phase == 'STAGING' and type(raw) is bytes and
             len(raw) == expected['bytes'] and hashlib.sha256(raw).hexdigest() == expected['sha256'],
             'only one exact newly verified source body')
        parent, _, leaf = name.rpartition('/')
        fd_parent = self.directory('STAGED', parent)
        fd = None
        try:
            self.tick()
            geometry = os.fstatvfs(fd_parent)
            unit = max(512, geometry.f_bsize, geometry.f_frsize)
            reserve = ((len(raw)+unit-1)//unit)*unit + 2*unit
            self.reserve(reserve)
            previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
            try:
                fd = self.acquire(lambda: os.open(leaf, WRITE_FLAGS, 0o600,
                                                  dir_fd=fd_parent))
                self.created.append(name)
            finally:
                signal.pthread_sigmask(signal.SIG_SETMASK, previous)
            st = os.fstat(fd)
            need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o600 and
                 st.st_uid == st.st_gid == 0 and st.st_nlink == 1 and st.st_size == 0 and
                 not os.get_inheritable(fd), 'one exclusive new private source leaf')
            offset = 0
            while offset < len(raw):
                self.tick()
                amount = min(READ_BLOCK, len(raw)-offset)
                need(self.stage_bytes + amount <= SPEC['logicalBytes'],
                     'prospective whole source-write byte cap')
                wrote = os.write(fd, raw[offset:offset+amount])
                need(0 < wrote <= amount, 'positive bounded source write')
                offset += wrote
                self.stage_bytes += wrote
            os.fchmod(fd, 0o600)
            os.fsync(fd)
            os.fsync(fd_parent)
            private_file(os.fstat(fd), expected)
            identity = full11(os.fstat(fd))
            need(full11(os.stat(leaf, dir_fd=fd_parent, follow_symlinks=False)) == identity,
                 'new source leaf descriptor/name complete identity')
            # Readback uses a new no-atime read-only descriptor after close.
            self.close(fd)
            fd = None
            self.tick()
        finally:
            if fd is not None:
                self.close(fd)
            self.release_directory(fd_parent)

    def reset_pass(self):
        self.read_bytes = self.read_probes = self.read_calls = 0

    def stage(self):
        need(self.phase == 'NEW' and not self.opened, 'exactly one source staging entry')
        self.tick()
        self.names(self.roots['STAGED'], {})
        self.phase = 'STAGING'
        self.input_rows = {context: self.census(context) for context in ('ANY', 'SDK')}
        self.make_directories()
        self.reset_pass()
        for name in sorted(self.combined['files']):
            self.tick()
            prefix = SPEC['sdkPrefix'] + '/'
            context = 'SDK' if name.startswith(prefix) else 'ANY'
            original_name = name[len(prefix):] if context == 'SDK' else name
            expected = self.combined['files'][name]
            raw, _ = self.read_file(context, original_name, expected, SPEC['logicalBytes'],
                                    self.input_rows[context]['files'][original_name])
            self.write_file(name, raw, expected)
        need(self.read_bytes == self.stage_bytes == SPEC['logicalBytes'] and
             self.read_probes == SPEC['files'] and
             len(self.created) == SPEC['files']+SPEC['directoriesIncludingRoot']-1 and
             not self.opened, 'entire exact source stage and all child FDs closed')
        for context in ('ANY', 'SDK'):
            need(self.census(context) == self.input_rows[context],
                 'all original candidate names/full11 unchanged after copying')
        self.staged_rows = self.census('STAGED')
        self.phase = 'STAGED'
        readback = self.audit('complete-stage-readback', allow_runtime_atime=False)
        return {'schema': 'pinkha-native56-private-source-stage-v1',
                'maps': SPEC['mapPins'], 'metadataQualification': SPEC['metadataQualification'],
                'sourceAuditHistorical10': SPEC['sourceAudit'],
                'sourceFiles': SPEC['files'], 'sourceBytes': self.stage_bytes,
                'privateMode': 0o600, 'privateDirectoryMode': 0o700,
                'originalMapModesRemainProvenance': True,
                'currentOriginalSources': self.input_rows,
                'newPrivateSource': self.staged_rows, 'readback': readback,
                'externalModuleGoGNUCacheOrRuntimeAdmission': False}

    def audit(self, label, allow_runtime_atime):
        need(self.phase == 'STAGED' and type(label) is str and 0 < len(label) <= 128 and
             type(allow_runtime_atime) is bool and len(self.audits) < 12,
             'bounded original source/current private source audit phase')
        self.tick()
        for context in ('ANY', 'SDK'):
            need(self.census(context) == self.input_rows[context],
                 'original source candidates remain exact full11 and membership')
        before = self.census('STAGED', allow_runtime_atime)
        self.reset_pass()
        for name, expected in sorted(self.combined['files'].items()):
            self.read_file('STAGED', name, expected, SPEC['logicalBytes'],
                           self.staged_rows['files'][name], allow_runtime_atime)
        after = self.census('STAGED', allow_runtime_atime)
        need(before == after and self.read_bytes == SPEC['logicalBytes'] and
             self.read_probes == SPEC['files'] and not self.opened,
             'complete whole-source payload/readback/full11 audit and closed child FDs')
        current = {'label': label, 'files': SPEC['files'], 'bytes': self.read_bytes,
                   'readCalls': self.read_calls, 'EOFProbeRequestedBytes': self.read_probes,
                   'allSourceBytesExact': True, 'allSourceModesExact': True,
                   'allSourceIdentitiesExactExceptDeclaredAtime': True,
                   'runtimeReadAtimeAllowed': allow_runtime_atime,
                   'observedAtimeChanges': [
                       {'kind': kind, 'path': name,
                        'before': self.staged_rows[kind][name][8], 'after': identity[8]}
                       for kind in ('directories', 'files') for name, identity in after[kind].items()
                       if identity[8] != self.staged_rows[kind][name][8]],
                   'allOriginalCandidateFull11Exact': True,
                   'ownedChildFDsClosed': True,
                   'externalInputsOrRuntimeQualified': False}
        self.audits.append(current)
        self.tick()
        return current

    def finish(self):
        self.tick()
        need(self.phase == 'STAGED' and not self.opened and
             self._fd_pending is None and not self._fd_errors and
             not self._fd_failed and self.audits,
             'completed private source ownership before release')
        self.phase, self.finished = 'CLOSED', True
        return {'ownedChildFDsClosed': True, 'borrowedRootsRemainOwnerManaged': True,
                'auditCount': len(self.audits), 'sourceBytes': self.stage_bytes,
                'sourceStageIsStandaloneRuntimeAcceptance': False}

    def abort(self):
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            self._cleanup_fds()
            self.phase, self.finished = 'FAILED', True
            need(not self.opened and self._fd_pending is None and
                 not self._fd_errors and not self._fd_failed,
                 'complete child-FD failure closure; custody=' + str(self._fd_custody()))
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
