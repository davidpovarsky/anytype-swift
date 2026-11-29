#!/usr/bin/env python3
"""Same-PID isolated NOATIME entry for the one exact ordinary-copy producer.

This entry creates no child, output file, mount or readiness preamble. A
non-isolated Sentinel runpy entry re-execs this same script once with -I -B
in the same PID. The original job has60 seconds; the entry reads the fixed
source within10 seconds, then the producer owns its unchanged45-second cap.
Only the producer may create its one ordinary copy and two provisional controls.
"""
import hashlib
import os
from pathlib import Path
import signal
import stat
import sys
import time

SOURCE = Path('/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/failed_native10_plain_lower.py')
SOURCE_BYTES = 80106
SOURCE_SHA256 = '03227fbc43d307ba13f99ce5aa5162373a5130a35dbdf579f33c2581c0bb8461'
SOURCE_GIT = 'b3d816109a8fa756146eab91c021591069416af6'
ISOLATION_MARKER = '--pinkha-failed-native10-plain-copy-isolated-entry'
PREPARATION_OWNER = (2064, 1101866, 16832, 0, 0)
PRODUCER_ARGS = ('--admit', '--self-bytes', str(SOURCE_BYTES),
                 '--self-sha256', SOURCE_SHA256, '--self-git', SOURCE_GIT)
META = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
        'st_size', 'st_blocks', 'st_atime_ns', 'st_mtime_ns', 'st_ctime_ns')
DIR = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
FILE = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC | os.O_NONBLOCK
SIGNALS = {signal.SIGTERM, signal.SIGINT, signal.SIGALRM, signal.SIGXCPU}


def require(value, message):
    if not value:
        raise RuntimeError(message)


def main():
    require(sys.flags.optimize == 0 and os.geteuid() == 0 and
            os.uname().nodename == 'torah-social',
            'one unoptimized root entry on the exact torah-social host')
    ingress_args = list(sys.argv[1:])
    restarted = bool(ingress_args and ingress_args[0] == ISOLATION_MARKER)
    args = ingress_args[1:] if restarted else ingress_args[:]
    require(ISOLATION_MARKER not in args, 'only one fixed entry-only isolation marker')
    require(args == [], 'no supplied admission arguments or discoverable source pins')
    if sys.flags.isolated != 1 or sys.flags.dont_write_bytecode != 1:
        require(not restarted and type(__file__) is str and os.path.isabs(__file__) and
                '\x00' not in __file__ and os.path.isabs(sys.executable),
                'one explicit same-PID bootstrap from the original script')
        # execv replaces this process. It creates no child and starts no controller.
        # The entry takes no arguments; only this fixed continuation marker is added.
        os.execv(sys.executable, [sys.executable, '-I', '-B', __file__,
                                 ISOLATION_MARKER, *args])
        raise RuntimeError('same-PID isolation bootstrap unexpectedly returned')
    require(sys.flags.isolated == 1 and sys.flags.dont_write_bytecode == 1 and
            sys.flags.optimize == 0, 'one isolated no-bytecode unoptimized continuation')
    # The sole producer receives only the seven fixed tokens declared above.
    began, entry_pid = time.monotonic(), os.getpid()
    descriptors, ancestors = [], []
    def check():
        require(time.monotonic()-began < 10 and len(descriptors) <= 32,
                'bounded source-entry read and descriptor ownership')
    def open_owned(name, flags, parent=None):
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
        try:
            check()
            require(len(descriptors) < 32, 'finite descriptor budget before open')
            fd = os.open(name, flags) if parent is None else os.open(name, flags, dir_fd=parent)
            try:
                descriptors.append(fd)
            except BaseException:
                os.close(fd)
                raise
            return fd
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    def directory_tuple(info):
        return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)
    def full_tuple(info):
        return tuple(getattr(info, name) for name in META)
    try:
        fd = open_owned('/', DIR)
        ancestors.append((fd, None, '/', directory_tuple(os.fstat(fd))))
        for part in SOURCE.parts[1:-1]:
            check()
            parent = fd
            before = os.stat(part, dir_fd=parent, follow_symlinks=False)
            require(stat.S_ISDIR(before.st_mode), 'physical source directory ancestor')
            fd = open_owned(part, DIR, parent)
            expected = directory_tuple(before)
            require(directory_tuple(os.fstat(fd)) == expected, 'same opened source ancestor')
            ancestors.append((fd, parent, part, expected))
        parent = fd
        require(directory_tuple(os.fstat(parent)) == PREPARATION_OWNER,
                'exact retained preparation owner before controller open')
        before = os.stat(SOURCE.name, dir_fd=parent, follow_symlinks=False)
        require(stat.S_ISREG(before.st_mode) and before.st_dev == 2064 and
                before.st_nlink == 1 and before.st_uid == before.st_gid == 0 and
                stat.S_IMODE(before.st_mode) == 0o600 and before.st_size == SOURCE_BYTES,
                'one exact newly installed private failed-cache producer')
        fd = open_owned(SOURCE.name, FILE, parent)
        expected_file = full_tuple(before)
        require(full_tuple(os.fstat(fd)) == expected_file, 'exact opened controller metadata')
        raw = bytearray()
        while len(raw) <= SOURCE_BYTES:
            check()
            chunk = os.read(fd, min(65536, SOURCE_BYTES+1-len(raw)))
            if not chunk:
                break
            raw.extend(chunk)
        require(len(raw) == SOURCE_BYTES and hashlib.sha256(raw).hexdigest() == SOURCE_SHA256 and
                hashlib.sha1(b'blob '+str(len(raw)).encode('ascii')+b'\0'+raw).hexdigest() == SOURCE_GIT,
                'whole pinned failed-cache producer bytes, SHA256 and Git identity')
        require(full_tuple(os.fstat(fd)) == expected_file ==
                full_tuple(os.stat(SOURCE.name, dir_fd=parent, follow_symlinks=False)),
                'all eleven controller metadata fields unchanged through NOATIME read')
        for directory_fd, parent_fd, part, expected in reversed(ancestors):
            current = os.stat('/', follow_symlinks=False) if parent_fd is None else \
                os.stat(part, dir_fd=parent_fd, follow_symlinks=False)
            require(directory_tuple(os.fstat(directory_fd)) == expected == directory_tuple(current),
                    'same source ancestor descriptors and names')
        check()
    finally:
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, SIGNALS)
        try:
            while descriptors:
                os.close(descriptors.pop())
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    require(not descriptors and os.getpid() == entry_pid and list(sys.argv[1:]) == ingress_args,
            'same Python process and unchanged entry ingress before sole producer invocation')
    sys.dont_write_bytecode = True
    sys.argv = [str(SOURCE), *PRODUCER_ARGS]
    namespace = {'__name__': '__main__', '__file__': str(SOURCE),
                 '__package__': None, '__cached__': None}
    # The exact producer's own __main__/SystemExit is the sole result. Do not
    # catch it, emit an alternative success record, or invoke a second producer.
    exec(compile(bytes(raw), str(SOURCE), 'exec', dont_inherit=True), namespace)


if __name__ == '__main__':
    main()
