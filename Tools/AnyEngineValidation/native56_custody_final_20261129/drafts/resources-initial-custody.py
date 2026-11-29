"""Private native56 resources and retained evidence, source component only.

The caller is the separately frozen owner. It must qualify actual source,
module, GNU, original native/Swift and cache-release evidence before admit().
This component does not infer those authorities from a caller boolean, execute
a child, read test-fixture payloads, change a cache, or delete partial output.
The original C16 numeric resource policy and 900+90 second lifetime are fixed.
"""
import errno
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import signal
import stat
import time

MIB, GIB = 1024 * 1024, 1024 * 1024 * 1024
OUTPUT = Path('/mnt/development/projects/evidence/pinkha-w1-structural-native56-20261129-runtime1')
CACHE = Path('/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127')
ROOT_FLOOR, DEV_FLOOR = 2 * GIB, 512 * MIB
ROOT_RESERVE, OUTPUT_CAP, CACHE_CAP = 32 * MIB, 640 * MIB, 512 * MIB
MAIN_SECONDS, FINAL_SECONDS, OUTER_SECONDS = 900, 90, 1050
LOG_CAP, RECEIPT_CAP = 16 * MIB, 8 * MIB
MAX_COMPONENT_FDS, MAX_CENSUS_ENTRIES, CENSUS_SECONDS = 6, 100000, 8
OWNED_SIGNALS = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
COMMAND_IDS = ('sdk-object34', 'sdk-crdt13', 'any-editor6', 'any-migrationnative3')
TOP_RECEIPTS = frozenset((
    'input-admission.json', 'model-admission.json', 'source-stage.json',
    'source-final.json', 'result.json', 'terminal.json', 'failure.json'))
COMMAND_RECEIPTS = frozenset(('started.json', 'result.json', 'qualification.json'))
PRIVATE_SUBDIRECTORIES = frozenset(('source', 'fixtures', 'temporary'))
OSUSER_ACTION_IDS = ("cgo_lookup_cgo.go-default", "cgo_lookup_cgo.go-unoptimized", "cgo_lookup_cgo.go-wrapper-headers", "getgrouplist_unix.go-default", "getgrouplist_unix.go-unoptimized", "getgrouplist_unix.go-wrapper-headers", "osuser-common-export-headers")
OSUSER_FOLDERS = tuple('osuser-observation-%d' % i for i in range(7))
OSUSER_LOG_CAP, OSUSER_SMALL_CAP, OSUSER_QUALIFICATION_CAP = 131072, 32768, MIB
OSUSER_OWNER_RECEIPT_ATTEMPTS = 28  # Seven request/start/result/qualification sets.


def need(value, message):
    if not value:
        raise RuntimeError('native56 retained resources: ' + message)


def full11(st):
    return [str(x) for x in (
        st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid, st.st_nlink,
        st.st_size, st.st_blocks, st.st_atime_ns, st.st_mtime_ns, st.st_ctime_ns)]


def owner5(st):
    return full11(st)[:5]


def whole_pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'gitBlob': hashlib.sha1(b'blob ' + str(len(raw)).encode('ascii') +
                                   b'\0' + raw).hexdigest()}


def regular_private(st):
    need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o600 and
         st.st_uid == st.st_gid == 0 and st.st_nlink == 1,
         'single-link private regular retained file')


def directory_private(st):
    need(stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode) == 0o700 and
         st.st_uid == st.st_gid == 0, 'private physical output directory')


def canonical_identity(row):
    need(type(row) is list and len(row) == 11 and all(
        type(x) is str and x.isascii() and x.isdecimal() and
        str(int(x)) == x for x in row), 'actual full11 canonical decimal strings')
    return list(row)


def canonical_relative(value):
    need(type(value) is str and 0 < len(value) <= 4096 and
         '\0' not in value and '\\' not in value and
         not value.startswith('/') and str(Path(value)) == value and
         all(x not in ('', '.', '..') for x in value.split('/')) and
         len(value.split('/')) <= 64, 'bounded physical relative name')
    return value


def osuser_path(relative_name):
    for index, folder in enumerate(OSUSER_FOLDERS):
        if relative_name == 'osuser-request-%d.json' % index:
            return index, 'request', OSUSER_SMALL_CAP
        if relative_name == 'osuser-exec-%d.json' % index:
            return index, 'mapping', OSUSER_SMALL_CAP
        if relative_name.startswith(folder + '/'):
            leaf = relative_name[len(folder) + 1:]
            if leaf == 'original.log':
                return index, 'log', OSUSER_LOG_CAP
            if leaf in ('started.json', 'result.json'):
                return index, leaf[:-5], OSUSER_SMALL_CAP
            if leaf == 'qualification.json':
                return index, 'qualification', OSUSER_QUALIFICATION_CAP
    return None


def normal_owned_row(row):
    return (type(row) is dict and row.get('exitCode') == 0 and
            row.get('stopReason') is None and row.get('processGroupAbsent') is True and
            row.get('forcedCleanup') is False and row.get('signals') == [] and
            row.get('cleanupErrors') == [] and not row.get('retentionError') and
            not row.get('originalError'))


class Native56RuntimeResources:
    """Own output/control FDs; borrow four actually anchored root FDs.

    rootfs_fd and development_fd designate / and /mnt/development.
    parent_fd is OUTPUT.parent, cache_fd is the independently released exact
    CACHE. The fixed owning controller must have physically walked each full
    path without aliases and supplied actual current full11 identities.
    Output creation, file writes and payload reads below use only dir_fd chains.
    The caller must retain/revalidate those absolute-path anchors before f9.
    """
    def __init__(self, rootfs_fd, development_fd, parent_fd, cache_fd,
                 actual_root_identities, began, main_deadline):
        roots = {'root': rootfs_fd, 'development': development_fd,
                 'parent': parent_fd, 'cache': cache_fd}
        need(type(actual_root_identities) is dict and
             set(actual_root_identities) == set(roots) and
             all(type(fd) is int and fd >= 3 for fd in roots.values()) and
             len(set(roots.values())) == 4, 'four distinct actual borrowed root FDs')
        need(type(began) in (int, float) and type(main_deadline) in (int, float) and
             math.isfinite(began) and math.isfinite(main_deadline) and
             main_deadline == began + MAIN_SECONDS and
             began <= time.monotonic() < main_deadline,
             'inherit original 900 second deadline, never reset admission time')
        need(os.geteuid() == os.getegid() == 0,
             'existing root controller identity, not a new credential boundary')
        self.roots, self.borrowed = roots, frozenset(roots.values())
        self.original_roots = {}
        for name, fd in roots.items():
            expected = canonical_identity(actual_root_identities[name])
            st = os.fstat(fd)
            flags = fcntl.fcntl(fd, fcntl.F_GETFL)
            need(stat.S_ISDIR(st.st_mode) and full11(st) == expected and
                 not os.get_inheritable(fd) and
                 (flags & os.O_ACCMODE) == os.O_RDONLY and
                 flags & os.O_DIRECTORY and flags & os.O_NOFOLLOW and
                 flags & os.O_NOATIME,
                 'actual no-follow/no-atime readonly borrowed directory')
            self.original_roots[name] = expected
        need(os.fstat(parent_fd).st_dev == os.fstat(development_fd).st_dev and
             os.fstat(cache_fd).st_dev == os.fstat(development_fd).st_dev,
             'owned output and released cache remain on original development filesystem')
        self.began, self.main_deadline = began, main_deadline
        self.final_deadline = None
        self.phase, self.closed = 'NEW', False
        self.opened, self.created, self.operations = {}, [], []
        self._fd_pending, self._fd_failed, self._fd_errors = None, False, []
        self.output_fd, self.output_identity = None, None
        self.output_root_ownership = None
        self.directories, self.receipts = {}, {}
        self.cache_before, self.last_census = None, None
        self.last_resources, self.peaks, self.minimum_free = {}, {
            'ownedOutputBytes': 0, 'observedCacheGrowthBytes': 0}, {}
        self.census_count, self.retention_attempts = 0, 0
        self.osuser_receipt_attempts, self.osuser_actions = 0, []
        self.active_osuser = None
        self.failure_attempted, self.finalized = False, False
        self.initial_memory = None
        self.source_stage_completed = False
        self.source_reservation = None
        self.mounted_root_binding = None
        self.check_deadline()

    def check_deadline(self):
        limit = self.final_deadline if self.final_deadline is not None else self.main_deadline
        need(not self.closed and not self._fd_failed and time.monotonic() < limit,
             'original main/final deadline and live resource owner without descriptor failure')

    def check_roots(self):
        self.check_deadline()
        for name, fd in self.roots.items():
            st = os.fstat(fd)
            need(stat.S_ISDIR(st.st_mode) and
                 owner5(st) == self.original_roots[name][:5],
                 'same borrowed physical filesystem/output-parent/cache owner')
        if self.output_fd is not None:
            st = os.fstat(self.output_fd)
            directory_private(st)
            need(owner5(st) == self.output_identity[:5],
                 'same originally created output root')
            named = os.stat(OUTPUT.name, dir_fd=self.roots['parent'],
                            follow_symlinks=False)
            need(owner5(named) == self.output_identity[:5],
                 'output name still addresses its owned physical root')
            try:
                os.stat('abort', dir_fd=self.output_fd, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                raise RuntimeError('native56 retained resources: owned abort requested')
        self.check_deadline()

    def acquire(self, operation, created=None):
        self.check_deadline()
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
            if created is not None:
                self.created.append(created)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        need(not os.get_inheritable(fd), 'owned descriptor is noninheritable')
        return fd

    def close_fd(self, fd):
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
                except BaseException as error:
                    self._fd_failed = True
                    if len(self._fd_errors) < MAX_COMPONENT_FDS:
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

    def open_directory(self, root_fd, relative_name='', remember=False):
        """Bounded no-follow component walk; returned non-root FD is caller-closed."""
        if relative_name == '':
            return root_fd
        canonical_relative(relative_name)
        fd, owned = root_fd, False
        try:
            current = []
            for name in relative_name.split('/'):
                self.check_deadline()
                current.append(name)
                before = os.stat(name, dir_fd=fd, follow_symlinks=False)
                need(stat.S_ISDIR(before.st_mode), 'physical directory component')
                next_fd = self.acquire(lambda: os.open(
                    name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW |
                    os.O_NOATIME | os.O_CLOEXEC, dir_fd=fd))
                try:
                    after = os.fstat(next_fd)
                    named = os.stat(name, dir_fd=fd, follow_symlinks=False)
                    need(owner5(before) == owner5(after) == owner5(named),
                         'directory before/open/name physical identity')
                    if root_fd == self.output_fd:
                        directory_private(after)
                        key = '/'.join(current)
                        old = self.directories.get(key)
                        if old is not None:
                            need(owner5(after) == old[:5],
                                 'previously retained owned directory is unchanged')
                        elif remember:
                            self.directories[key] = full11(after)
                except BaseException:
                    self.close_fd(next_fd)
                    raise
                if owned:
                    self.close_fd(fd)
                fd, owned = next_fd, True
            return fd
        except BaseException:
            if owned:
                self.close_fd(fd)
            raise

    def memory_available(self):
        # Read only the existing kernel accounting record; this is no process scan.
        fd = self.acquire(lambda: os.open(
            '/proc/meminfo', os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC))
        try:
            need(stat.S_ISREG(os.fstat(fd).st_mode), 'kernel memory record is regular')
            raw = bytearray()
            while True:
                self.check_deadline()
                request = min(8192, 65536 + 1 - len(raw))
                need(request > 0, 'bounded kernel memory observation')
                part = os.read(fd, request)
                if not part:
                    break
                raw.extend(part)
                need(len(raw) <= 65536, 'bounded kernel memory record')
        finally:
            self.close_fd(fd)
        values = []
        for line in bytes(raw).splitlines():
            if line.startswith(b'MemAvailable:'):
                fields = line.split()
                need(len(fields) == 3 and fields[0] == b'MemAvailable:' and
                     fields[1].isdigit() and fields[2] == b'kB',
                     'actual kernel MemAvailable in KiB')
                values.append(int(fields[1]) * 1024)
        need(len(values) == 1 and values[0] > 0, 'one actual available-memory sample')
        return values[0]

    def filesystem_free(self):
        result = {}
        for name in ('root', 'development'):
            vfs = os.fstatvfs(self.roots[name])
            need(vfs.f_frsize > 0 and vfs.f_bavail >= 0,
                 'actual filesystem availability geometry')
            result[name] = vfs.f_frsize * vfs.f_bavail
        return result

    def allocation(self, root_fd, mutable):
        """Metadata only; never open fixture/cache/source file payloads."""
        self.check_roots()
        started = time.monotonic()
        count, total, seen, pending = 0, 0, set(), ['']
        root_owner = owner5(os.fstat(root_fd))
        while pending:
            self.check_deadline()
            need(time.monotonic() - started <= CENSUS_SECONDS,
                 'original eight second allocation-census deadline')
            relative_name = pending.pop()
            try:
                directory_fd = self.open_directory(root_fd, relative_name)
            except FileNotFoundError:
                if mutable:
                    continue
                raise
            try:
                root_info = os.fstat(directory_fd)
                need(stat.S_ISDIR(root_info.st_mode), 'census physical directory')
                if relative_name == '':
                    need(owner5(root_info) == root_owner, 'same census root')
                count += 1
                need(count <= MAX_CENSUS_ENTRIES, 'original allocation entry bound')
                key = (root_info.st_dev, root_info.st_ino)
                if key not in seen:
                    total += root_info.st_blocks * 512
                    seen.add(key)
                with os.scandir(directory_fd) as entries:
                    names = []
                    for entry in entries:
                        self.check_deadline()
                        count += 1
                        need(count <= MAX_CENSUS_ENTRIES and
                             time.monotonic() - started <= CENSUS_SECONDS,
                             'entry and deadline bounds before discovery append')
                        canonical_relative(entry.name)
                        need('/' not in entry.name, 'one census name')
                        names.append(entry.name)
                for name in names:
                    self.check_deadline()
                    need(time.monotonic() - started <= CENSUS_SECONDS,
                         'bounded per-entry allocation observation')
                    try:
                        st = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
                    except FileNotFoundError:
                        if mutable:
                            continue
                        raise
                    need(stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode),
                         'no output/cache symlinks or special files')
                    key = (st.st_dev, st.st_ino)
                    if key not in seen:
                        total += (max(st.st_size, st.st_blocks * 512)
                                  if stat.S_ISREG(st.st_mode) else st.st_blocks * 512)
                        seen.add(key)
                    if stat.S_ISDIR(st.st_mode):
                        child = relative_name + '/' + name if relative_name else name
                        canonical_relative(child)
                        need(len(pending) < MAX_CENSUS_ENTRIES,
                             'prospective directory-worklist bound')
                        pending.append(child)
                    if name == 'original.log':
                        cap = (OSUSER_LOG_CAP if root_fd == self.output_fd and
                               relative_name in OSUSER_FOLDERS else LOG_CAP)
                        need(st.st_size <= cap, 'fixed native or os/user original log cap')
            finally:
                if directory_fd != root_fd:
                    self.close_fd(directory_fd)
        self.census_count += 1
        need(time.monotonic() - started <= CENSUS_SECONDS,
             'complete allocation census within original deadline')
        return total

    def guard(self, admission=False, force=False, reserve_bytes=0):
        need(type(admission) is bool and type(force) is bool and
             type(reserve_bytes) is int and 0 <= reserve_bytes <= OUTPUT_CAP,
             'closed original-budget observation arguments')
        self.check_roots()
        free = self.filesystem_free()
        for name, floor, reserve in (
                ('root', ROOT_FLOOR, ROOT_RESERVE),
                ('development', DEV_FLOOR, OUTPUT_CAP + CACHE_CAP)):
            self.minimum_free[name] = min(free[name], self.minimum_free.get(name, free[name]))
            extra = reserve if admission else (reserve_bytes if name == 'development' else 0)
            need(free[name] >= floor + extra, name + ' unchanged admission/floor')
        if (force or admission or reserve_bytes or self.last_census is None or
                time.monotonic() - self.last_census >= 1):
            used = self.allocation(self.output_fd, True) if self.output_fd is not None else 0
            need(used + reserve_bytes <= OUTPUT_CAP,
                 'original owned-output cap including prospective write allocation')
            self.peaks['ownedOutputBytes'] = max(used, self.peaks['ownedOutputBytes'])
            observation = {'ownedOutputBytes': used, 'reservedAdditionalBytes': reserve_bytes,
                           'ownedOutputCapBytes': OUTPUT_CAP}
            if self.cache_before is not None:
                now = self.allocation(self.roots['cache'], True)
                growth = max(0, now - self.cache_before)
                need(growth <= CACHE_CAP, 'original measured shared-cache growth cap')
                self.peaks['observedCacheGrowthBytes'] = max(
                    growth, self.peaks['observedCacheGrowthBytes'])
                observation.update(cacheAllocationBytes=now, cacheGrowthBytes=growth,
                                   cacheGrowthCapBytes=CACHE_CAP)
            self.last_census = time.monotonic()
            self.last_resources = observation
        self.check_roots()
        after = self.filesystem_free()
        need(after['root'] >= ROOT_FLOOR + (ROOT_RESERVE if admission else 0) and
             after['development'] >= DEV_FLOOR +
             (OUTPUT_CAP + CACHE_CAP if admission else reserve_bytes),
             'fresh unchanged floors after complete allocation observation')
        return {'freeBytesBefore': free, 'freeBytesAfter': after,
                **dict(self.last_resources),
                'observationIsFilesystemQuotaOrAtomicLease': False}

    def admit(self):
        need(self.phase == 'NEW' and self.output_fd is None,
             'one resource-admission entry before output creation')
        self.check_roots()
        memory = self.memory_available()
        need(memory >= 3 * GIB, 'original three GiB available-memory admission')
        self.initial_memory = memory
        self.guard(admission=True, force=True)
        self.cache_before = self.allocation(self.roots['cache'], True)
        result = self.guard(admission=True, force=True)
        self.phase = 'ADMITTED'
        return {'schema': 'pinkha-native56-resource-admission-v1',
                'initialMemoryAvailableBytes': memory,
                'observedReleasedCacheAllocationBytes': self.cache_before,
                'resources': result,
                'sourceGNUReleaseOrRuntimeAuthorityGranted': False}

    def begin_source_stage(self):
        need(self.phase == 'OWNED' and not self.source_stage_completed and
             self.source_reservation is None and
             PRIVATE_SUBDIRECTORIES <= set(self.directories),
             'one serial source-only write phase after the three private directories')
        before = self.guard(force=True)
        self.source_reservation = {
            'outputAllocationBefore': before['ownedOutputBytes'],
            'reservedAdditionalBytes': 0, 'requests': 0}
        self.phase = 'STAGING'
        return dict(self.source_reservation)

    def finish_source_stage(self):
        need(self.phase == 'STAGING' and self.source_reservation is not None,
             'finish the one actual serial complete-source stage')
        after = self.guard(force=True)
        need(after['ownedOutputBytes'] <=
             self.source_reservation['outputAllocationBefore'] +
             self.source_reservation['reservedAdditionalBytes'],
             'actual source-stage allocation fits all prior prospective reservations')
        self.source_reservation['actualOutputAllocationAfter'] = after['ownedOutputBytes']
        self.source_stage_completed = True
        self.phase = 'OWNED'
        return dict(self.source_reservation)


    def adopt_mounted_root(self, fresh_root_fd, namespace_root_binding):
        """Borrow the source-pinned namespace component's final mounted root.

        The aggregate has already verified that this FD is the exact root
        returned by its one qualified Native56MountView instance. This method
        independently rejoins current physical identity/namespace/mount flags;
        it never duplicates or closes either descriptor or grants release.
        """
        need(self.phase == 'OWNED' and self.source_stage_completed is True and
             self.source_reservation is not None and self.mounted_root_binding is None and
             self.active_osuser is None and self.osuser_actions == [] and
             not any(name.split('/')[0] in COMMAND_IDS for name in self.receipts),
             'one actual mounted-root adoption before any dependency/native child')
        self.guard(force=True)
        need(type(fresh_root_fd) is int and fresh_root_fd >= 3 and
             fresh_root_fd not in self.borrowed and fresh_root_fd not in self.opened,
             'a separate namespace-owned final root descriptor')
        value = namespace_root_binding
        need(type(value) is dict and set(value) == {'schema', 'mountNamespace', 'root'} and
             value['schema'] == 'pinkha-native56-mounted-root-binding-v1' and
             type(value['mountNamespace']) is list and len(value['mountNamespace']) == 2 and
             all(type(item) is str and item.isascii() and item.isdecimal() and
                 len(item) <= 30 and str(int(item)) == item
                 for item in value['mountNamespace']),
             'closed actual current mount-namespace binding')
        root = value['root']
        need(type(root) is dict and set(root) ==
             {'path', 'metadata11', 'mountReadOnly', 'mountNoatime'} and
             root['path'] == '/' and root['mountReadOnly'] is False and
             root['mountNoatime'] is True,
             'writable noatime containing root, distinct from readonly source views')
        expected = canonical_identity(root['metadata11'])
        old_fd = self.roots['root']
        old_meta, fresh_meta = full11(os.fstat(old_fd)), full11(os.fstat(fresh_root_fd))
        named = full11(os.stat('/', follow_symlinks=False))
        need(expected == fresh_meta == old_meta == named == self.original_roots['root'] and
             stat.S_ISDIR(os.fstat(fresh_root_fd).st_mode),
             'old custody/new mounted/current named root preserve complete physical full11')
        flags = fcntl.fcntl(fresh_root_fd, fcntl.F_GETFL)
        need(not os.get_inheritable(fresh_root_fd) and
             (flags & os.O_ACCMODE) == os.O_RDONLY and flags & os.O_DIRECTORY and
             flags & os.O_NOFOLLOW and flags & os.O_NOATIME,
             'actual readonly-access no-follow/noatime noninheritable directory descriptor')
        namespace = os.stat('/proc/self/ns/mnt')
        need([str(namespace.st_dev), str(namespace.st_ino)] == value['mountNamespace'],
             'binding belongs to the actual current private mount namespace')
        vfs = os.fstatvfs(fresh_root_fd)
        need(bool(vfs.f_flag & os.ST_NOATIME) and not bool(vfs.f_flag & os.ST_RDONLY),
             'fresh descriptor actually references writable noatime root mount')
        self.check_deadline()
        roots, original_roots = dict(self.roots), dict(self.original_roots)
        roots['root'], original_roots['root'] = fresh_root_fd, list(expected)
        borrowed = frozenset(roots.values())
        need(len(borrowed) == 4, 'four distinct resource borrowed anchors remain')
        receipt = {
            'schema': 'pinkha-native56-resource-mounted-root-adoption-v1',
            'namespaceRootBinding': json.loads(json.dumps(value)),
            'oldBorrowedRootMetadata11': old_meta,
            'freshMountedRootMetadata11': fresh_meta,
            'actualNamedRootMetadata11': named,
            'descriptorAccessReadOnly': True, 'rootMountReadOnly': False,
            'rootMountNoatime': True,
            'oldRootDescriptorRemainsAggregateOwned': True,
            'freshRootDescriptorRemainsNamespaceOwned': True,
            'closesOrDuplicatesDescriptors': False,
            'sourceGNUReleaseOrRuntimeAuthorityGranted': False}
        # All allocations precede the atomic update; no syscall/close happens
        # inside this bookkeeping block and no work guard can lose custody.
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            self.roots, self.original_roots, self.borrowed = roots, original_roots, borrowed
            self.mounted_root_binding = receipt
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        self.check_roots()
        self.guard(force=True)
        return json.loads(json.dumps(receipt))

    def reserve(self, additional_bytes):
        need(self.output_fd is not None and
             self.phase in ('OWNED', 'STAGING', 'FINALIZING') and
             type(additional_bytes) is int and 0 <= additional_bytes <= OUTPUT_CAP,
             'prospective bounded writes only within the admitted owned output')
        if self.phase != 'STAGING':
            return self.guard(force=True, reserve_bytes=additional_bytes)
        # No f9 child or other writer may exist in this owner-controlled phase.
        # Keep every reservation, including an in-progress write, until the
        # whole source stage closes. Periodic censuses cannot erase a pending
        # allocation allowance. This avoids 1,724 full cache walks while still
        # checking both the exact pre-write allowance and original live limits.
        observation = self.guard()
        budget = self.source_reservation
        prospective = budget['reservedAdditionalBytes'] + additional_bytes
        need(budget['requests'] < 2048 and
             budget['outputAllocationBefore'] + prospective <= OUTPUT_CAP,
             'prospective complete serial source-write allocation bound')
        free = self.filesystem_free()
        need(free['root'] >= ROOT_FLOOR and
             free['development'] >= DEV_FLOOR + additional_bytes,
             'fresh original floors before each serial source write')
        budget['reservedAdditionalBytes'] = prospective
        budget['requests'] += 1
        self.check_roots()
        return {'resources': observation, 'serialSourceReservation': dict(budget),
                'observationIsFilesystemQuotaOrAtomicLease': False}

    def create_output(self):
        need(self.phase == 'ADMITTED' and self.output_fd is None,
             'one exclusive fixed output creation after resource admission')
        self.guard(admission=True, force=True)
        try:
            os.stat(OUTPUT.name, dir_fd=self.roots['parent'], follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise RuntimeError('native56 retained resources: fixed output already exists')
        operation = {'operation': 'create-exclusive-output', 'path': str(OUTPUT),
                     'state': 'attempting'}
        self.operations.append(operation)
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            os.mkdir(OUTPUT.name, mode=0o700, dir_fd=self.roots['parent'])
            self.created.append(str(OUTPUT))
            operation['state'] = 'created'
            named_before = os.stat(OUTPUT.name, dir_fd=self.roots['parent'],
                                   follow_symlinks=False)
            need(stat.S_ISDIR(named_before.st_mode) and named_before.st_uid == 0,
                 'only the newly exclusive root-owned directory may be normalized')
            self.output_root_ownership = {
                'path': str(OUTPUT), 'exclusiveMkdirCompleted': True,
                'initialNamedFull11': full11(named_before), 'openedFull11': None,
                'privateOpenedFull11': None, 'privateNamedFull11': None,
                'normalizationCompleted': False, 'borrowedRootsChownedOrChmodded': False}
            operation['rootOwnership'] = self.output_root_ownership
            fd = self.acquire(lambda: os.open(OUTPUT.name,
                os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW |
                os.O_NOATIME | os.O_CLOEXEC, dir_fd=self.roots['parent']))
            self.output_fd = fd
            opened_before = os.fstat(fd)
            self.output_root_ownership['openedFull11'] = full11(opened_before)
            need(full11(opened_before) == full11(named_before) ==
                 full11(os.stat(OUTPUT.name, dir_fd=self.roots['parent'],
                                follow_symlinks=False)),
                 'exclusive directory name and retained descriptor agree before normalization')
            # A shared SGID parent can supply a group/setgid bit. Normalize only
            # this just-created directory through its already-owned descriptor.
            os.fchown(fd, 0, 0)
            os.fchmod(fd, 0o700)
            opened_after = os.fstat(fd)
            named_after = os.stat(OUTPUT.name, dir_fd=self.roots['parent'],
                                  follow_symlinks=False)
            self.output_root_ownership['privateOpenedFull11'] = full11(opened_after)
            self.output_root_ownership['privateNamedFull11'] = full11(named_after)
            directory_private(opened_after)
            need(full11(opened_after) == full11(named_after) and
                 full11(opened_before)[:2] == full11(opened_after)[:2] and
                 full11(opened_before)[5:10] == full11(opened_after)[5:10],
                 'same exclusive inode/name; only owner/mode/ctime may normalize')
            self.output_root_ownership['normalizationCompleted'] = True
            self.output_identity = full11(opened_after)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        need(owner5(os.stat(OUTPUT.name, dir_fd=self.roots['parent'], follow_symlinks=False)) ==
             self.output_identity[:5], 'new physical output opened and retained')
        os.fsync(fd)
        os.fsync(self.roots['parent'])
        self.phase = 'OWNED'
        self.guard(force=True)
        return {'path': str(OUTPUT), 'full11AtCreation': list(self.output_identity)}

    def create_private_directory(self, name):
        need(self.phase == 'OWNED' and name in PRIVATE_SUBDIRECTORIES and
             name not in self.directories, 'one fixed private source/fixture/temporary directory')
        self.reserve(2 * self.allocation_unit())
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            os.mkdir(name, mode=0o700, dir_fd=self.output_fd)
            self.created.append(str(OUTPUT / name))
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        fd = self.open_directory(self.output_fd, name, remember=True)
        try:
            os.fsync(fd)
            os.fsync(self.output_fd)
        finally:
            self.close_fd(fd)
        self.guard(force=True)
        return dict(path=str(OUTPUT / name), full11AtCreation=self.directories[name])

    def allocation_unit(self):
        need(self.output_fd is not None, 'owned output allocation geometry')
        vfs = os.fstatvfs(self.output_fd)
        block = max(512, vfs.f_bsize, vfs.f_frsize)
        need(type(block) is int and block > 0, 'actual output allocation unit')
        return block

    def receipt_name(self, relative_name):
        canonical_relative(relative_name)
        parts = relative_name.split('/')
        need((len(parts) == 1 and parts[0] in TOP_RECEIPTS) or
             (len(parts) == 2 and parts[0] in COMMAND_IDS and
              parts[1] in COMMAND_RECEIPTS) or
             (osuser_path(relative_name) is not None and
              osuser_path(relative_name)[1] != 'log'),
             'closed fixed owner/native-f9/osuser receipt path')
        return parts

    def encode_json(self, value, maximum=RECEIPT_CAP):
        need(type(maximum) is int and 0 < maximum <= RECEIPT_CAP,
             'bounded encoded receipt')
        pending, count, string_characters = [(value, 0)], 0, 0
        while pending:
            self.check_deadline()
            current, depth = pending.pop()
            count += 1
            need(count <= 1000000 and depth <= 32,
                 'bounded receipt object shape before encoding')
            if type(current) is dict:
                need(all(type(key) is str for key in current) and
                     len(pending) + 2 * len(current) + count <= 1000000,
                     'receipt string keys and prospective traversal bound')
                pending.extend((key, depth + 1) for key in current)
                pending.extend((member, depth + 1) for member in current.values())
            elif type(current) is list:
                need(len(pending) + len(current) + count <= 1000000,
                     'prospective list traversal bound')
                pending.extend((member, depth + 1) for member in current)
            elif type(current) is str:
                string_characters += len(current)
                need(len(current) <= RECEIPT_CAP and string_characters <= RECEIPT_CAP,
                     'bounded receipt strings')
            else:
                need(current is None or type(current) in (bool, int) or
                     (type(current) is float and math.isfinite(current)),
                     'finite ordinary JSON receipt values')
            need(len(pending) <= 1000000, 'prospective receipt traversal bound')
        encoder = json.JSONEncoder(ensure_ascii=True, sort_keys=True,
                                   allow_nan=False, indent=2)
        raw = bytearray()
        for part in encoder.iterencode(value):
            self.check_deadline()
            encoded = part.encode('ascii')
            need(len(raw) + len(encoded) + 1 <= maximum,
                 'prospective encoded receipt byte cap')
            raw.extend(encoded)
        raw.extend(b'\n')
        return bytes(raw)

    def read_owned_file(self, relative_name, maximum, expected=None):
        canonical_relative(relative_name)
        need(self.output_fd is not None and type(maximum) is int and
             0 < maximum <= LOG_CAP, 'bounded owned retained-file read')
        parts = relative_name.split('/')
        observation = osuser_path(relative_name)
        need((len(parts) == 2 and parts[0] in COMMAND_IDS and
              parts[1] == 'original.log') or
             (observation is not None and observation[1] == 'log') or
             self.receipt_name(relative_name),
             'only original f9 log or closed owner receipt payload')
        if observation is not None:
            need(maximum <= observation[2], 'fixed smaller os/user payload read cap')
        parent = self.open_directory(self.output_fd, '/'.join(parts[:-1]), remember=True)
        fd = None
        try:
            before = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
            regular_private(before)
            need(0 <= before.st_size <= maximum, 'actual whole retained-file size bound')
            fd = self.acquire(lambda: os.open(
                parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME |
                os.O_CLOEXEC, dir_fd=parent))
            opened = os.fstat(fd)
            need(full11(opened) == full11(before), 'retained-file before/open full11 join')
            raw = bytearray()
            while True:
                self.check_roots()
                request = min(65536, before.st_size + 1 - len(raw))
                need(request > 0, 'prospective exact read plus single EOF probe')
                part = os.read(fd, request)
                if not part:
                    break
                raw.extend(part)
                need(len(raw) <= before.st_size, 'no bytes beyond declared retained file')
            after = os.fstat(fd)
            named = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
            need(len(raw) == before.st_size and
                 full11(before) == full11(opened) == full11(after) == full11(named),
                 'complete retained-file read and final name/full11 stability')
            raw = bytes(raw)
            if expected is not None:
                need(raw == expected, 'exact complete originally encoded receipt readback')
            return raw, {'path': str(OUTPUT / relative_name), **whole_pin(raw),
                         'before': full11(before), 'opened': full11(opened),
                         'after': full11(after), 'named': full11(named)}
        finally:
            if fd is not None:
                self.close_fd(fd)
            if parent != self.output_fd:
                self.close_fd(parent)

    def write_json(self, relative_name, value, maximum=RECEIPT_CAP):
        parts = self.receipt_name(relative_name)
        need(self.phase in ('OWNED', 'FINALIZING') and
             relative_name not in self.receipts,
             'one exclusive write per declared receipt, no replacement or overwrite')
        observation = osuser_path(relative_name)
        if observation is None:
            need(self.retention_attempts < 24, 'bounded owner and four-command receipt attempts')
            self.retention_attempts += 1
        else:
            index, kind, cap = observation
            need(kind not in ('log', 'mapping') and maximum <= cap and
                 self.phase == 'OWNED' and self.source_stage_completed and
                 self.active_osuser == index and
                 self.osuser_receipt_attempts < OSUSER_OWNER_RECEIPT_ATTEMPTS,
                 'serial fixed os/user owner receipt; child mapping cannot be fabricated')
            self.osuser_receipt_attempts += 1
        raw = self.encode_json(value, maximum)
        block = self.allocation_unit()
        rounded = ((len(raw) + block - 1) // block) * block
        reserve = 2 * rounded + 2 * block
        before_write = self.reserve(reserve)
        parent = self.open_directory(self.output_fd, '/'.join(parts[:-1]), remember=True)
        fd = None
        operation = {'operation': 'retain-exclusive-receipt',
                     'path': str(OUTPUT / relative_name), 'state': 'attempting',
                     **whole_pin(raw)}
        self.operations.append(operation)
        self.receipts[relative_name] = {'state': 'attempting', 'pin': whole_pin(raw)}
        try:
            fd = self.acquire(lambda: os.open(
                parts[-1], os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=parent),
                created=str(OUTPUT / relative_name))
            regular_private(os.fstat(fd))
            offset = 0
            while offset < len(raw):
                self.check_roots()
                written = os.write(fd, raw[offset:offset + 65536])
                need(written > 0, 'finite positive receipt write progress')
                offset += written
            os.fsync(fd)
            retained = os.fstat(fd)
            regular_private(retained)
            need(retained.st_size == len(raw) and
                 full11(retained) == full11(os.stat(
                     parts[-1], dir_fd=parent, follow_symlinks=False)),
                 'complete exclusive encoded receipt, same physical name')
            self.close_fd(fd)
            fd = None
            os.fsync(parent)
            if parent != self.output_fd:
                os.fsync(self.output_fd)
        finally:
            if fd is not None:
                self.close_fd(fd)
            if parent != self.output_fd:
                self.close_fd(parent)
        retained_raw, physical = self.read_owned_file(relative_name, maximum, raw)
        need(json.loads(retained_raw) == value,
             'full encoded JSON value survives exact whole readback')
        after_readback = self.guard(force=True)
        operation['state'] = 'read-back'
        record = {'state': 'read-back', 'physical': physical,
                  'beforeWriteResources': before_write,
                  'afterReadbackResources': after_readback,
                  'encodedBytes': len(raw), 'allocationUnitBytes': block,
                  'reservedAdditionalBytes': reserve,
                  'sourceOrRuntimeAcceptedFromReceiptAlone': False}
        self.receipts[relative_name] = record
        return record

    def persist_command(self, path, value):
        path = Path(path)
        need(path.parent.parent == OUTPUT and path.parent.name in COMMAND_IDS and
             path.name in ('started.json', 'result.json'),
             'only current original f9 start/result files')
        return self.write_json(str(path.relative_to(OUTPUT)), value)

    def read_original_log(self, path, maximum):
        path = Path(path)
        need(maximum == LOG_CAP and path.parent.parent == OUTPUT and
             path.parent.name in COMMAND_IDS and path.name == 'original.log',
             'whole current f9 log at its unchanged cap')
        self.guard(force=True)
        raw, _ = self.read_owned_file(str(path.relative_to(OUTPUT)), maximum)
        self.guard(force=True)
        return raw

    def retain_command_evidence(self, command_id, value):
        need(command_id in COMMAND_IDS, 'one of four fixed native56 commands')
        return self.write_json(command_id + '/qualification.json', value)


    def begin_osuser_action(self, index):
        need(type(index) is int and 0 <= index < 7 and
             self.phase == 'OWNED' and self.source_stage_completed and
             self.active_osuser is None and len(self.osuser_actions) == index and
             all(row['state'] == 'RETAINED_ORIGINALS_NOT_RUNTIME_ACCEPTANCE'
                 for row in self.osuser_actions),
             'one serial os/user action after complete source staging')
        for name in (OSUSER_FOLDERS[index], 'osuser-request-%d.json' % index,
                     'osuser-exec-%d.json' % index):
            try:
                os.stat(name, dir_fd=self.output_fd, follow_symlinks=False)
            except FileNotFoundError:
                pass
            else:
                raise RuntimeError('native56 retained resources: os/user output already exists')
        block = self.allocation_unit()
        maximum = OSUSER_LOG_CAP + 4 * OSUSER_SMALL_CAP + OSUSER_QUALIFICATION_CAP
        # Reserve each finite raw file plus directory/rounding overhead before
        # request creation or the original f9 mkdir/open. This is observation,
        # not an atomic quota; all subsequent operations keep the global guard.
        prospective = maximum + 16 * block
        reserved = self.reserve(prospective)
        row = {'index': index, 'actionID': OSUSER_ACTION_IDS[index],
               'folder': str(OUTPUT / OSUSER_FOLDERS[index]),
               'state': 'RESERVED', 'reservedAdditionalBytes': prospective,
               'resourcesBeforeAction': reserved,
               'nativeTestCommand': False, 'runtimeAcceptance': False}
        self.osuser_actions.append(row)
        self.active_osuser = index
        return {'folder': row['folder'], 'reservedAdditionalBytes': prospective,
                'resources': reserved}

    def write_osuser_request(self, index, value):
        need(type(index) is int and 0 <= index < 7 and
             self.active_osuser == index and self.osuser_actions[index]['state'] == 'RESERVED' and
             type(value) is dict and
             value.get('schema') == 'pinkha-native56-osuser-fixed-exec-request-v1' and
             value.get('actionID') == OSUSER_ACTION_IDS[index],
             'one actual exact-action feeder request')
        record = self.write_json('osuser-request-%d.json' % index, value, OSUSER_SMALL_CAP)
        self.osuser_actions[index]['state'] = 'REQUEST_RETAINED'
        self.osuser_actions[index]['request'] = dict(record['physical'])
        return record

    def persist_osuser(self, path, value):
        path = Path(path)
        need(self.active_osuser is not None and
             path.parent == OUTPUT / OSUSER_FOLDERS[self.active_osuser] and
             path.name in ('started.json', 'result.json') and
             self.osuser_actions[self.active_osuser]['state'] == 'REQUEST_RETAINED',
             'preserve only original current os/user f9 start/result, including failure')
        return self.write_json(str(path.relative_to(OUTPUT)), value, OSUSER_SMALL_CAP)

    def read_osuser_log(self, path):
        path = Path(path)
        need(path.parent.parent == OUTPUT and path.parent.name in OSUSER_FOLDERS and
             path.name == 'original.log', 'one of seven exact original os/user logs')
        index = OSUSER_FOLDERS.index(path.parent.name)
        need(index < len(self.osuser_actions), 'log belongs to an actually reserved action')
        self.guard(force=True)
        raw, physical = self.read_owned_file(str(path.relative_to(OUTPUT)), OSUSER_LOG_CAP)
        self.guard(force=True)
        return raw, physical

    def read_osuser_originals(self, index):
        need(type(index) is int and 0 <= index < len(self.osuser_actions),
             'actual reserved observation index')
        folder = OSUSER_FOLDERS[index]
        names = {
            'request': ('osuser-request-%d.json' % index, OSUSER_SMALL_CAP),
            'mapping': ('osuser-exec-%d.json' % index, OSUSER_SMALL_CAP),
            'started': (folder + '/started.json', OSUSER_SMALL_CAP),
            'result': (folder + '/result.json', OSUSER_SMALL_CAP),
            'log': (folder + '/original.log', OSUSER_LOG_CAP)}
        result = {}
        self.guard(force=True)
        for key, (relative_name, cap) in names.items():
            raw, custody = self.read_owned_file(relative_name, cap)
            result[key] = {'raw': raw, 'pin': whole_pin(raw), 'custody': custody}
        self.guard(force=True)
        return result

    def retain_osuser_evidence(self, index, process_row, value):
        need(type(index) is int and self.active_osuser == index and
             self.osuser_actions[index]['state'] == 'REQUEST_RETAINED' and
             normal_owned_row(process_row) and type(value) is dict,
             'retain one normally closed observation with separately qualified evidence')
        originals = self.read_osuser_originals(index)
        started = json.loads(originals['started']['raw'])
        result = json.loads(originals['result']['raw'])
        need(result == process_row and type(started) is dict and
             started.get('pid') == result.get('pid') == result.get('pgid') and
             started.get('argv') == result.get('argv') and
             started.get('cwd') == result.get('cwd') and
             result.get('logSHA256') == originals['log']['pin']['sha256'],
             'whole actual original f9 start/result/log join, never synthetic process rows')
        retained = self.write_json(OSUSER_FOLDERS[index] + '/qualification.json',
                                   value, OSUSER_QUALIFICATION_CAP)
        row = self.osuser_actions[index]
        row['state'] = 'RETAINED_ORIGINALS_NOT_RUNTIME_ACCEPTANCE'
        row['originalPins'] = {key: dict(item['custody']) for key, item in originals.items()}
        row['qualification'] = dict(retained['physical'])
        row['resourcesAfterAction'] = self.guard(force=True)
        self.active_osuser = None
        return retained

    def audit_osuser_retained(self):
        need(self.active_osuser is None and len(self.osuser_actions) == 7 and
             all(row['state'] == 'RETAINED_ORIGINALS_NOT_RUNTIME_ACCEPTANCE'
                 for row in self.osuser_actions),
             'all seven distinct observations closed before final retention')
        for row in self.osuser_actions:
            originals = self.read_osuser_originals(row['index'])
            for key, item in originals.items():
                prior = row['originalPins'][key]
                need(item['pin'] == {name: prior[name] for name in
                                    ('gitBlob', 'bytes', 'sha256')} and
                     item['custody']['before'] == item['custody']['opened'] ==
                     item['custody']['after'] == item['custody']['named'] ==
                     prior['after'],
                     'complete retained original os/user bytes and same full11')
            name = OSUSER_FOLDERS[row['index']] + '/qualification.json'
            raw, now = self.read_owned_file(name, OSUSER_QUALIFICATION_CAP)
            prior = row['qualification']
            need(whole_pin(raw) == {key: prior[key] for key in
                                   ('gitBlob', 'bytes', 'sha256')} and
                 now['before'] == now['opened'] == now['after'] == now['named'] ==
                 prior['after'], 'same complete original observation qualification')
        return {'observations': 7, 'allOriginalBodiesRetainedAndUnchanged': True,
                'nativeTestCommandsOrEventsCounted': 0, 'runtimeAcceptance': False}

    def fixture_directories(self):
        need('fixtures' in self.directories, 'fresh private fixture root was created')
        self.guard(force=True)
        fd = self.open_directory(self.output_fd, 'fixtures')
        try:
            names = []
            with os.scandir(fd) as rows:
                for row in rows:
                    self.check_deadline()
                    need(len(names) < 64, 'original immediate fixture-directory bound')
                    canonical_relative(row.name)
                    need('/' not in row.name, 'one fixture-directory name')
                    names.append(row.name)
            for name in names:
                directory_private(os.stat(name, dir_fd=fd, follow_symlinks=False))
            return sorted(names)
        finally:
            self.close_fd(fd)

    def enter_finalization(self):
        need(self.final_deadline is None and not self.closed,
             'one transition to original bounded finalization')
        self.final_deadline = min(time.monotonic() + FINAL_SECONDS,
                                  self.began + MAIN_SECONDS + FINAL_SECONDS)
        self.phase = 'FINALIZING'
        self.check_deadline()
        return self.final_deadline

    def final_retention(self, provisional, terminal, final_source_input_check):
        """Caller supplies concrete final proofs; this function grants no authority.

        Both supplied objects must be plain, fully built owned JSON objects.
        A source-pinned caller performs semantic/56-event acceptance before this
        boundary. The last callback is the same concrete full source/input
        audit, not a user callback or asserted success dictionary.
        """
        need(self.phase == 'FINALIZING' and not self.finalized and
             callable(final_source_input_check) and
             type(provisional) is dict and type(terminal) is dict,
             'one frozen-owner finalization with actual final source/input audit')
        need(provisional.get('schema') == 'pinkha-native56-owner-primary-v1' and
             provisional.get('status') == 'PROVISIONAL_NATIVE56_OWNER_RESULT' and
             provisional.get('standaloneRuntimeAcceptance') is False and
             terminal.get('schema') == 'pinkha-native56-owner-terminal-v1' and
             terminal.get('status') == 'PROVISIONAL_NATIVE56_TERMINAL' and
             terminal.get('originalSuccessfulJobStillRequired') is True,
             'provisional retained bodies never impersonate original successful execution')
        observation_check_before = self.audit_osuser_retained()
        self.finalized = True
        primary = self.write_json('result.json', provisional)
        terminal_copy = dict(terminal)
        need('primary' not in terminal_copy, 'terminal primary identity is owner-derived')
        terminal_copy['primary'] = dict(primary['physical'])
        terminal_record = self.write_json('terminal.json', terminal_copy)
        final_source_input_check()
        observation_check_after = self.audit_osuser_retained()
        resource_check = self.guard(force=True)
        primary_raw, primary_now = self.read_owned_file('result.json', RECEIPT_CAP)
        terminal_raw, terminal_now = self.read_owned_file('terminal.json', RECEIPT_CAP)
        need(whole_pin(primary_raw) == {
                 key: primary['physical'][key] for key in ('gitBlob', 'bytes', 'sha256')} and
             whole_pin(terminal_raw) == {
                 key: terminal_record['physical'][key] for key in ('gitBlob', 'bytes', 'sha256')},
             'both original retained final receipts are whole and unchanged')
        after = self.guard(force=True)
        return {'schema': 'pinkha-native56-owner-final-retention-v1',
                'primary': primary_now, 'terminal': terminal_now,
                'finalSourceAndInputsRecheckedAfterBothWrites': True,
                'resourcesBeforeLastReceiptRead': resource_check,
                'resourcesAfterLastReceiptRead': after,
                'osuserOriginalsBeforeWrites': observation_check_before,
                'osuserOriginalsAfterWrites': observation_check_after,
                'originalSuccessfulJobStillRequired': True,
                'standaloneRuntimeAcceptance': False}

    def failure_retention(self, error, phase, processes, dependency_processes=None):
        need(not self.failure_attempted, 'one bounded failure-retention attempt')
        self.failure_attempted = True
        need(type(processes) is list and len(processes) <= 4,
             'only the current four f9-owned rows, no old-PID probing')
        need(all(type(row) is dict for row in processes), 'actual current f9 rows only')
        dependency_processes = [] if dependency_processes is None else dependency_processes
        need(type(dependency_processes) is list and len(dependency_processes) <= 7 and
             all(type(row) is dict for row in dependency_processes),
             'separate seven actual os/user f9 rows, no native event count expansion')
        dependency_started = [row for row in dependency_processes if 'pid' in row]
        all_started = [row for row in processes + dependency_processes if 'pid' in row]
        started_rows = [row for row in processes if 'pid' in row]
        absent = bool(started_rows) and all(
            row.get('processGroupAbsent') is True for row in started_rows)
        failure = {'schema': 'pinkha-native56-owner-failure-v1',
                   'status': 'FAIL_NATIVE56_PRESERVED', 'phase': str(phase)[:128],
                   'error': {'type': type(error).__name__, 'message': str(error)[:1024]},
                   'output': str(OUTPUT), 'outputOwned': self.output_fd is not None,
                   'ownedGroupsRecorded': len(processes),
                   'ownedGroupsStarted': sum('pid' in row for row in processes),
                   'allStartedGroupsPositivelyAbsent': absent,
                   'noOwnedGroupStarted': not any('pid' in row for row in processes),
                   'originalCountFieldsCoverFourNativeCommandsOnly': True,
                   'osuserGroupsRecorded': len(dependency_processes),
                   'osuserGroupsStarted': len(dependency_started),
                   'allCurrentStartedGroupsPositivelyAbsent': bool(all_started) and all(
                       row.get('processGroupAbsent') is True for row in all_started),
                   'noCurrentGroupStarted': not all_started,
                   'retainedCandidateReceiptQualified': False,
                   'runtimeAcceptance': False,
                   'partialOutputsPreserved': True,
                   'outputRootOwnership': self.output_root_ownership,
                   'descriptorCustody': self._fd_custody()}
        result = {'failure': failure, 'originalControllerMustExitNonzero': True}
        if self.output_fd is not None:
            try:
                result['retainedFailure'] = self.write_json('failure.json', failure, 32768)
            except BaseException as secondary:
                result['failureRetentionError'] = {
                    'type': type(secondary).__name__, 'message': str(secondary)[:1024]}
        # Do not recursively invoke the failing resource guard merely to return
        # this bounded failure object. The owning controller retains its hard
        # deadline/output limit and exit1 while serializing the small stdout.
        return result

    def observations(self):
        return {'schema': 'pinkha-native56-owned-resource-observations-v1',
                'initialMemoryAvailableBytes': self.initial_memory,
                'minimumFreeBytes': dict(self.minimum_free), 'peaks': dict(self.peaks),
                'cacheAllocationBaseline': self.cache_before,
                'allocationCensusCount': self.census_count,
                'receiptAttempts': self.retention_attempts,
                'osuserReceiptAttempts': self.osuser_receipt_attempts,
                'osuserActionStates': [{'index': row['index'], 'actionID': row['actionID'],
                                        'state': row['state']} for row in self.osuser_actions],
                'osuserActiveIndex': self.active_osuser,
                'osuserRowsCountAsNativeTestEvents': False,
                'serialSourceReservation': (dict(self.source_reservation)
                    if self.source_reservation is not None else None),
                'sourceStageCompleted': self.source_stage_completed,
                'outputRootOwnership': self.output_root_ownership,
                'descriptorCustody': self._fd_custody(),
                'created': list(self.created), 'operations': list(self.operations),
                'controlledOutputsOnDevelopmentOnly': True,
                'sharedCacheIsNeverCopiedCleanedOrDeletedByThisComponent': True,
                'fixturePayloadsOpenedByThisComponent': 0,
                'globalRootWritesMeasured': False,
                'allocationIsEstimateNotMeasuredNewPeak': True}

    def close(self):
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            self._cleanup_fds()
            clean = (not self.opened and self._fd_pending is None and
                     not self._fd_errors and not self._fd_failed)
            if clean:
                self.output_fd = None
            self.closed, self.phase = clean, ('CLOSED' if clean else 'FAILED')
            need(clean, 'all component descriptors closed; custody=' +
                 str(self._fd_custody()))
            return {'ownedComponentFDsClosed': True,
                    'borrowedRootsRemainCallerManaged': True,
                    'partialOutputDeleted': False}
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
