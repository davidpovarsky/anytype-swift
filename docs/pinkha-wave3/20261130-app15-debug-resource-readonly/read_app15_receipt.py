#!/usr/bin/env python3
"""Read one original App15 receipt; no children, network, staging or cleanup."""
import base64
import ctypes
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import stat
import sys
import time
import zlib

sys.dont_write_bytecode = True
TARGET = Path('/Users/m1/development/anytype-d-active-20261125/main15/build15-ui-continuation1/receipt.json')
EXPECTED_SIZE = 141246
EXPECTED_SHA = '0f0a1241dc76b6585a42866f5d129ea8f5aaa722addc74873245ebe71a09b735'
FLOOR = 2 * 1024**3 + 128 * 1024**2
MEMORY_FLOOR = 512 * 1024**2
START = time.time()
DEADLINE = time.monotonic() + 30
RESULT = {'schema': 'pinkha-app15-exact-readonly-receipt-v1', 'startedAt': START,
          'target': str(TARGET), 'children': 0, 'targetWrites': 0, 'networkRequests': 0,
          'buildAdmissionClaim': False, 'originalApp3FreshFloorBytes': 30 * 1024**3,
          'readOnlyDiskFloorBytes': FLOOR, 'readOnlyMemoryFloorBytes': MEMORY_FLOOR,
          'maximumReadBytes': EXPECTED_SIZE, 'maximumSeconds': 30}


def require(value, message):
    if not value:
        raise RuntimeError(message)


def mac_memory():
    require(sys.platform == 'darwin' and os.uname().machine == 'arm64'
            and (os.geteuid(), os.getegid()) == (501, 20), 'Exact existing Mac identity')
    lib = ctypes.CDLL('/usr/lib/libSystem.B.dylib')
    lib.mach_host_self.restype = ctypes.c_uint32
    lib.host_page_size.argtypes = [ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)]
    lib.host_page_size.restype = ctypes.c_int
    lib.host_statistics.argtypes = [ctypes.c_uint32, ctypes.c_int,
                                   ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_uint32)]
    lib.host_statistics.restype = ctypes.c_int
    host = lib.mach_host_self()
    page = ctypes.c_uint32()
    data = (ctypes.c_uint32 * 15)()
    count = ctypes.c_uint32(15)
    require(lib.host_page_size(host, ctypes.byref(page)) == 0 and page.value in (4096, 16384),
            'Original Mach page size')
    require(lib.host_statistics(host, 2, data, ctypes.byref(count)) == 0 and count.value >= 12,
            'Original Mach VM counters')
    free, inactive = int(data[0]) * page.value, int(data[2]) * page.value
    return {'availableBytes': free + inactive, 'freeBytes': free, 'inactiveBytes': inactive,
            'pageBytes': page.value, 'flavor': 2, 'counterCount': count.value,
            'method': 'Mach HOST_VM_INFO free_count plus inactive_count; no purgeable double count'}


def metadata(st):
    return {k: str(getattr(st, k)) if k.endswith('_ns') else getattr(st, k)
            for k in ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
                      'st_size', 'st_blocks', 'st_mtime_ns', 'st_ctime_ns')}


def pulse():
    require(time.monotonic() <= DEADLINE, 'Read-only deadline exceeded')
    fs = os.statvfs(TARGET.parent)
    free = fs.f_bavail * fs.f_frsize
    require(free >= FLOOR, 'Read-only disk floor')
    return free


def audit(event, args):
    if event in ('subprocess.Popen', 'os.system', 'os.fork', 'os.posix_spawn') or event.startswith('socket.'):
        raise RuntimeError('Read-only process/network prohibition: ' + event)
    if event == 'open':
        path, mode, flags = args
        require(not isinstance(path, int) and os.fspath(path) == str(TARGET), 'Only exact original receipt may open')
        require(not flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND), 'No target writes')


def alarm(_signum, _frame):
    raise TimeoutError('Read-only hard deadline')


try:
    signal.signal(signal.SIGALRM, alarm)
    signal.alarm(30)
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    RESULT['host'] = {'hostname': os.uname().nodename, 'platform': sys.platform,
                      'machine': os.uname().machine, 'uid': os.geteuid(), 'gid': os.getegid(),
                      'python': sys.version, 'executable': sys.executable,
                      'pid': os.getpid(), 'pgid': os.getpgrp()}
    require(os.uname().nodename == '109bcd84-6a7a-475f-9c53-0cf427912d04', 'Exact existing host')
    require(sys.version_info[:2] == (3, 12), 'Original Python 3.12 family')
    fs = os.statvfs(TARGET.parent)
    RESULT['freeBefore'] = fs.f_bavail * fs.f_frsize
    RESULT['memoryBefore'] = mac_memory()
    require(RESULT['freeBefore'] >= FLOOR, 'Read-only disk admission')
    require(RESULT['memoryBefore']['availableBytes'] >= MEMORY_FLOOR, 'Read-only memory admission')
    require(TARGET.resolve(strict=True) == TARGET, 'No receipt path alias')
    before = TARGET.lstat()
    RESULT['before'] = metadata(before)
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and (before.st_uid, before.st_gid) == (501, 20)
            and before.st_size == EXPECTED_SIZE, 'Exact bounded original receipt')
    sys.addaudithook(audit)
    fd = os.open(TARGET, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        require(metadata(os.fstat(fd)) == RESULT['before'], 'Opened identity differs')
        parts, count = [], 0
        while True:
            pulse()
            chunk = os.read(fd, min(65536, EXPECTED_SIZE + 1 - count))
            if not chunk:
                break
            count += len(chunk)
            require(count <= EXPECTED_SIZE, 'Original receipt grew')
            parts.append(chunk)
        RESULT['afterFD'] = metadata(os.fstat(fd))
        require(RESULT['afterFD'] == RESULT['before'], 'Descriptor changed')
    finally:
        os.close(fd)
    raw = b''.join(parts)
    RESULT['after'] = metadata(TARGET.lstat())
    RESULT.update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    require(RESULT['after'] == RESULT['before'], 'Original receipt metadata changed')
    require(len(raw) == EXPECTED_SIZE and RESULT['sha256'] == EXPECTED_SHA, 'Original receipt whole-byte identity')
    RESULT['contentEncoding'] = 'base64-zlib'
    RESULT['content'] = base64.b64encode(zlib.compress(raw, 9)).decode('ascii')
    RESULT['freeAfter'] = pulse()
    RESULT['peakRSSBytes'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    require(RESULT['peakRSSBytes'] <= 128 * 1024**2, 'Read-only RSS bound')
    RESULT['status'] = 'PASS'
except BaseException as exc:
    RESULT['status'] = 'REFUSED'
    RESULT['failure'] = {'type': type(exc).__name__, 'message': str(exc)}
finally:
    signal.alarm(0)
    RESULT['finishedAt'] = time.time()
    RESULT['elapsedSeconds'] = time.time() - START
    print(json.dumps(RESULT, sort_keys=True, separators=(',', ':')))
sys.exit(0 if RESULT['status'] == 'PASS' else 1)
