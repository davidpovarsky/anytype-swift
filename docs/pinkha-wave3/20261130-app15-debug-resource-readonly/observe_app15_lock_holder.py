#!/usr/bin/env python3
"""One exact lock-holder lsof query under the unchanged original 73bb owner."""
import base64
import ctypes
import hashlib
import json
import os
from pathlib import Path
import resource
import stat
import sys
import time
import types
import zlib

sys.dont_write_bytecode = True
OWNER = Path('/Users/m1/builds/pinkha-apple-release-readonly-controls-20261130-1/main/combined_heart_semantics_owned_outcomes.py')
OWNER_SHA = '73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a'
LOCK = Path('/Users/m1/caches/.scaleway-cache-maintenance.lock')
OUTPUT = Path('/Users/m1/builds/pinkha-app15-cache-lock-readonly-20261130-1')
ARGV = ['/usr/sbin/lsof', '-nP', '-F', 'pcuftn', str(LOCK)]
FRESH = 2 * 1024**3 + 128 * 1024**2 + 1024**2
START = time.time()
RESULT = {'schema': 'pinkha-app15-one-original-lock-holder-query-v1',
          'startedAt': START, 'argv': ARGV, 'ownerSource': str(OWNER),
          'ownerSHA256': OWNER_SHA, 'outputRoot': str(OUTPUT),
          'freshFloorBytes': FRESH, 'originalOwnerLiveFloorBytes': 2 * 1024**3,
          'memoryAdmissionBytes': 512 * 1024**2, 'maximumRetainedBytes': 1024**2,
          'maximumCommands': 1, 'commandTimeoutSeconds': 10,
          'builds': 0, 'networkRequests': 0, 'targetWrites': 0, 'deletions': 0,
          'lockOwnerSignals': 0, 'traversalRetry': False, 'files': []}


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


def free():
    fs = os.statvfs('/Users/m1/builds')
    return fs.f_bavail * fs.f_frsize


try:
    RESULT['host'] = {'hostname': os.uname().nodename, 'platform': sys.platform,
                      'machine': os.uname().machine, 'uid': os.geteuid(), 'gid': os.getegid(),
                      'python': sys.version, 'pid': os.getpid(), 'pgid': os.getpgrp()}
    require(sys.platform == 'darwin' and os.uname().machine == 'arm64'
            and os.uname().nodename == '109bcd84-6a7a-475f-9c53-0cf427912d04'
            and (os.geteuid(), os.getegid()) == (501, 20) and sys.version_info[:2] == (3, 12), 'Exact host identity')
    RESULT['freeBefore'] = free()
    RESULT['memoryBefore'] = memory()
    require(RESULT['freeBefore'] >= FRESH, 'Fresh source-query disk admission')
    require(RESULT['memoryBefore']['availableBytes'] >= 512 * 1024**2, 'Source-query memory admission')
    require(not OUTPUT.exists() and not OUTPUT.is_symlink(), 'Create-only evidence namespace')
    require(OUTPUT.parent.resolve(strict=True) == OUTPUT.parent, 'Physical evidence parent')
    st = OWNER.lstat()
    require(OWNER.resolve(strict=True) == OWNER and stat.S_ISREG(st.st_mode)
            and st.st_size == 63344 and (st.st_uid, st.st_gid) == (501, 20), 'Exact original owner input')
    RESULT['ownerBefore'] = meta(st)
    fd = os.open(OWNER, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        raw = os.read(fd, 63345)
        require(meta(os.fstat(fd)) == RESULT['ownerBefore'], 'Original owner descriptor changed')
    finally:
        os.close(fd)
    require(len(raw) == 63344 and hashlib.sha256(raw).hexdigest() == OWNER_SHA, 'Whole original owner')
    require(meta(OWNER.lstat()) == RESULT['ownerBefore'], 'Original owner input changed')
    RESULT['lockBefore'] = meta(LOCK.lstat())
    require(LOCK.resolve(strict=True) == LOCK and stat.S_ISREG(LOCK.lstat().st_mode), 'Exact original lock path')
    module = types.ModuleType('app15_original_owned73bb')
    module.__file__ = str(OWNER)
    exec(compile(raw, str(OWNER), 'exec'), module.__dict__)
    require(module.FLOOR == 2 * 1024**3, 'Original owner live floor unchanged')
    commands = module.Commands(OUTPUT, Path('/Users/m1'))
    log, outcome = commands.run(ARGV, 'maintenance-lock-holder', timeout=10, checked=False)
    RESULT['command'] = outcome
    RESULT['ownerGroups'] = commands.groups
    RESULT['ownerAbsentGroups'] = sorted(commands.absent_groups)
    require(len(commands.groups) == 1 and set(commands.groups) == commands.absent_groups,
            'One original owned command positively closed')
    require(not outcome['termination'] and not outcome['cleanupErrors'], 'No signals or cleanup errors')
    RESULT['lockAfter'] = meta(LOCK.lstat())
    require(RESULT['lockAfter'] == RESULT['lockBefore'], 'Original lock metadata changed')
    RESULT['ownerAfter'] = meta(OWNER.lstat())
    require(RESULT['ownerAfter'] == RESULT['ownerBefore'], 'Original owner source changed')
    files = sorted(p for p in OUTPUT.rglob('*') if p.is_file())
    require(len(files) <= 8, 'Finite original owner leaf count')
    total = 0
    for p in files:
        st = p.lstat()
        require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and p.resolve() == p, 'Owned regular evidence')
        total += st.st_size
        require(total <= 1024**2, 'Owned source-query retention limit')
        b = p.read_bytes()
        require(meta(p.lstat()) == meta(st), 'Original query evidence changed')
        RESULT['files'].append({'path': str(p), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest(),
                                'metadata': meta(st), 'contentEncoding': 'base64-zlib',
                                'content': base64.b64encode(zlib.compress(b, 9)).decode('ascii')})
    RESULT['retainedBytes'] = total
    RESULT['freeAfter'] = free()
    RESULT['peakRSSBytes'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    require(RESULT['freeAfter'] >= 2 * 1024**3, 'Original live disk floor retained')
    require(RESULT['peakRSSBytes'] <= 128 * 1024**2, 'Source-query RSS bound')
    RESULT['status'] = 'PASS_ORIGINAL_OWNED_READONLY_QUERY' if outcome['exitCode'] == 0 else 'QUERY_EXIT_NONZERO_ORIGINAL_CLOSED'
except BaseException as exc:
    RESULT['status'] = 'FAIL_OR_REFUSED'
    RESULT['failure'] = {'type': type(exc).__name__, 'message': str(exc)}
finally:
    RESULT['finishedAt'] = time.time()
    RESULT['elapsedSeconds'] = time.time() - START
    print(json.dumps(RESULT, sort_keys=True, separators=(',', ':')))
sys.exit(0 if RESULT['status'].startswith('PASS_') else 1)
