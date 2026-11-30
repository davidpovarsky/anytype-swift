#!/usr/bin/env python3
"""Finite read-only allocation observation of the two original App15 DD roots.

This does not authorize removal or assert APFS-reclaimable bytes. Products,
SourcePackages, source, compiler witnesses and xcresults remain protected.
"""
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import stat
import sys
import time

sys.dont_write_bytecode = True
ROOTS = (
    '/Users/m1/development/anytype-d-active-20261125/main14/app-derived',
    '/Users/m1/development/anytype-d-active-20261125/main15/ui-derived',
)
LOCKS = ('/Users/m1/caches/hanlin-two-wave-native-app.lock',
         '/Users/m1/caches/.scaleway-cache-maintenance.lock')
PROTECTED = (
    ROOTS[0] + '/Build/Products', ROOTS[1] + '/Build/Products',
    ROOTS[0] + '/SourcePackages',
    '/Users/m1/development/anytype-d-active-20261125/main14/source',
    '/Users/m1/development/anytype-d-active-20261125/main15/ui-source-build15',
    '/Users/m1/development/anytype-d-active-20261125/main15/build15',
    '/Users/m1/development/anytype-d-active-20261125/main15/build15-ui-continuation1',
    ROOTS[0] + '/Build/Intermediates.noindex/Anytype.build/Debug-Anytype-iphonesimulator/AnytypeTests.build/Objects-normal/arm64/AnytypeTests.SwiftFileList',
)
FLOOR = 2 * 1024**3 + 128 * 1024**2
START, END = time.time(), time.monotonic() + 60
MAX_ENTRIES, MAX_RSS = 250000, 128 * 1024**2
RESULT = {'schema': 'pinkha-app15-exact-roots-allocation-readonly-v1',
          'startedAt': START, 'roots': [], 'locks': [], 'protected': [],
          'readOnlyDiskFloorBytes': FLOOR, 'readOnlyMemoryFloorBytes': 512 * 1024**2,
          'originalApp3FreshFloorBytes': 30 * 1024**3,
          'maxSeconds': 60, 'maxEntries': MAX_ENTRIES, 'maxRSSBytes': MAX_RSS,
          'children': 0, 'networkRequests': 0, 'targetWrites': 0, 'deletions': 0,
          'symlinksFollowed': 0, 'sourceOrProductsByteQualification': False,
          'releaseAuthority': False, 'guaranteedReclaimBytes': None,
          'activeProcessesInspected': False}
FDS, SEEN = [], set()
COUNT = 0


def require(value, message):
    if not value:
        raise RuntimeError(message)


def meta(st):
    return {k: str(getattr(st, k)) if k.endswith('_ns') else getattr(st, k)
            for k in ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
                      'st_size', 'st_blocks', 'st_mtime_ns', 'st_ctime_ns')}


def memory():
    lib = ctypes.CDLL('/usr/lib/libSystem.B.dylib')
    lib.mach_host_self.restype = ctypes.c_uint32
    lib.host_page_size.argtypes = [ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)]
    lib.host_page_size.restype = ctypes.c_int
    lib.host_statistics.argtypes = [ctypes.c_uint32, ctypes.c_int,
                                   ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_uint32)]
    lib.host_statistics.restype = ctypes.c_int
    host, page, data, count = lib.mach_host_self(), ctypes.c_uint32(), (ctypes.c_uint32 * 15)(), ctypes.c_uint32(15)
    require(lib.host_page_size(host, ctypes.byref(page)) == 0 and page.value in (4096, 16384), 'Mach page size')
    require(lib.host_statistics(host, 2, data, ctypes.byref(count)) == 0 and count.value >= 12, 'Mach VM counters')
    return {'availableBytes': (int(data[0]) + int(data[2])) * page.value,
            'freeBytes': int(data[0]) * page.value, 'inactiveBytes': int(data[2]) * page.value,
            'pageBytes': page.value, 'method': 'Mach HOST_VM_INFO free plus inactive; no purgeable double count'}


def pulse():
    require(time.monotonic() <= END, 'Read-only deadline')
    fs = os.statvfs('/Users/m1/development/anytype-d-active-20261125')
    free = fs.f_bavail * fs.f_frsize
    require(free >= FLOOR, 'Read-only live disk floor')
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    require(rss <= MAX_RSS, 'Read-only memory bound')
    return free


def within(path):
    return any(path == root or path.startswith(root + '/') for root in ROOTS)


def audit(event, args):
    if event in ('subprocess.Popen', 'os.system', 'os.fork', 'os.posix_spawn') or event.startswith('socket.'):
        raise RuntimeError('Read-only process/network prohibition: ' + event)
    if event == 'open':
        path, mode, flags = args
        require(not isinstance(path, int) and os.fspath(path) in LOCKS, 'Only two original lock files may open')
        require(not flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND), 'No writes')
    if event in ('os.listdir', 'os.scandir'):
        require(isinstance(args[0], (str, bytes, os.PathLike)) and within(os.fsdecode(args[0])), 'Exact two-root traversal')
    if event in ('os.remove', 'os.rmdir', 'os.rename', 'os.chmod', 'os.chown', 'os.mkdir', 'os.link', 'os.symlink', 'os.truncate'):
        raise RuntimeError('No target mutation: ' + event)


def alarm(_signum, _frame):
    raise TimeoutError('Read-only hard deadline')


def bucket(name):
    parts = name.split('/')
    return '/'.join(parts[:2]) if parts[0] == 'Build' and len(parts) > 1 else parts[0]


def measure(root):
    global COUNT
    path = Path(root)
    before = path.lstat()
    require(path.resolve(strict=True) == path and stat.S_ISDIR(before.st_mode), 'Unaliased DD root')
    require((before.st_uid, before.st_gid) == (501, 20), 'Original owner DD root')
    row = {'path': root, 'before': meta(before), 'buckets': {}, 'entryCount': 0,
           'crossOwnerEntries': 0, 'hardlinkedRegularEntries': 0, 'symlinks': 0,
           'unsupportedEntries': 0, 'logicalFileBytes': 0, 'uniqueAllocatedBytes': 0,
           'largestRegularEntries': [], 'immediateChildren': [], 'changedDirectories': []}
    RESULT['roots'].append(row)
    stream_hash = hashlib.sha256()
    pending = [path]
    while pending:
        pulse()
        directory = pending.pop()
        dbefore = meta(directory.lstat())
        with os.scandir(directory) as it:
            entries = list(it)
        require(COUNT + len(entries) <= MAX_ENTRIES, 'Finite exact-root entry limit')
        for ent in sorted(entries, key=lambda x: x.name):
            COUNT += 1
            row['entryCount'] += 1
            if COUNT % 256 == 0:
                pulse()
            p = Path(ent.path)
            st = ent.stat(follow_symlinks=False)
            name = p.relative_to(path).as_posix()
            facts = meta(st)
            stream_hash.update(json.dumps([name, facts], sort_keys=True, separators=(',', ':')).encode() + b'\n')
            if directory == path:
                row['immediateChildren'].append({'name': ent.name, 'metadata': facts})
            key = bucket(name)
            b = row['buckets'].setdefault(key, {'entries': 0, 'logicalFileBytes': 0, 'uniqueAllocatedBytes': 0,
                                              'crossOwnerEntries': 0, 'hardlinkedRegularEntries': 0, 'symlinks': 0})
            b['entries'] += 1
            if (st.st_uid, st.st_gid) != (501, 20):
                row['crossOwnerEntries'] += 1
                b['crossOwnerEntries'] += 1
            inode = (st.st_dev, st.st_ino)
            if inode not in SEEN:
                SEEN.add(inode)
                allocated = st.st_blocks * 512
                row['uniqueAllocatedBytes'] += allocated
                b['uniqueAllocatedBytes'] += allocated
            if stat.S_ISREG(st.st_mode):
                row['logicalFileBytes'] += st.st_size
                b['logicalFileBytes'] += st.st_size
                if st.st_nlink != 1:
                    row['hardlinkedRegularEntries'] += 1
                    b['hardlinkedRegularEntries'] += 1
                row['largestRegularEntries'].append({'path': str(p), 'bytes': st.st_size,
                                                    'allocatedBytes': st.st_blocks * 512, 'metadata': facts})
                row['largestRegularEntries'] = sorted(row['largestRegularEntries'], key=lambda x: x['allocatedBytes'], reverse=True)[:16]
            elif stat.S_ISDIR(st.st_mode):
                pending.append(p)
            elif stat.S_ISLNK(st.st_mode):
                row['symlinks'] += 1
                b['symlinks'] += 1
            else:
                row['unsupportedEntries'] += 1
        dafter = meta(directory.lstat())
        if dafter != dbefore:
            require(len(row['changedDirectories']) < 64, 'Changed directory report bound')
            row['changedDirectories'].append({'path': str(directory), 'before': dbefore, 'after': dafter})
    row['after'] = meta(path.lstat())
    row['metadataObservationSHA256'] = stream_hash.hexdigest()
    row['completeFiniteTraversal'] = True


try:
    signal.signal(signal.SIGALRM, alarm)
    signal.alarm(60)
    resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
    RESULT['host'] = {'hostname': os.uname().nodename, 'platform': sys.platform,
                      'machine': os.uname().machine, 'uid': os.geteuid(), 'gid': os.getegid(),
                      'python': sys.version, 'pid': os.getpid(), 'pgid': os.getpgrp()}
    require(sys.platform == 'darwin' and os.uname().machine == 'arm64'
            and os.uname().nodename == '109bcd84-6a7a-475f-9c53-0cf427912d04'
            and (os.geteuid(), os.getegid()) == (501, 20) and sys.version_info[:2] == (3, 12), 'Exact host identity')
    fs = os.statvfs('/Users/m1/development/anytype-d-active-20261125')
    RESULT['freeBefore'] = fs.f_bavail * fs.f_frsize
    RESULT['memoryBefore'] = memory()
    require(RESULT['freeBefore'] >= FLOOR, 'Read-only disk admission')
    require(RESULT['memoryBefore']['availableBytes'] >= 512 * 1024**2, 'Read-only memory admission')
    sys.addaudithook(audit)
    for name in LOCKS:
        p = Path(name)
        s = p.lstat()
        require(p.resolve(strict=True) == p and stat.S_ISREG(s.st_mode)
                and (s.st_uid, s.st_gid) == (501, 20) and s.st_nlink == 1, 'Original lock identity')
        fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        r = {'path': name, 'before': meta(s), 'state': 'OPENED_READ_ONLY'}
        RESULT['locks'].append(r)
        FDS.append((fd, r))
        require(meta(os.fstat(fd)) == r['before'], 'Opened lock differs')
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        r['state'] = 'NONBLOCKING_EXCLUSIVE_ACQUIRED'
    for name in PROTECTED:
        try:
            RESULT['protected'].append({'path': name, 'metadata': meta(Path(name).lstat()), 'excludedFromReclamation': True})
        except FileNotFoundError:
            RESULT['protected'].append({'path': name, 'status': 'MISSING', 'excludedFromReclamation': True})
    for root in ROOTS:
        measure(root)
    RESULT['freeAfter'] = pulse()
    RESULT['peakRSSBytes'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    RESULT['status'] = 'PASS_READ_ONLY_MEASUREMENT_NOT_RECLAMATION_AUTHORIZATION'
except BaseException as exc:
    RESULT['status'] = 'REFUSED_OR_PARTIAL'
    RESULT['failure'] = {'type': type(exc).__name__, 'message': str(exc)}
finally:
    for fd, row in reversed(FDS):
        try:
            row['after'] = meta(os.fstat(fd))
            require(row['after'] == row['before'], 'Lock metadata changed')
            fcntl.flock(fd, fcntl.LOCK_UN)
            row['released'] = True
        except BaseException as exc:
            row['releaseFailure'] = {'type': type(exc).__name__, 'message': str(exc)}
            RESULT['status'] = 'REFUSED_OR_PARTIAL'
        finally:
            os.close(fd)
    signal.alarm(0)
    RESULT['finishedAt'] = time.time()
    RESULT['elapsedSeconds'] = time.time() - START
    RESULT['entriesObserved'] = COUNT
    print(json.dumps(RESULT, sort_keys=True, separators=(',', ':')))
sys.exit(0 if RESULT['status'].startswith('PASS_') else 1)
