#!/usr/bin/env python3
"""Bounded, exact-scope archive/restore/retire of four owner-authorized closed DDs.

Use only on the original Mac2. No source, SDK, current DD, UI Products, or
foreign workspace is eligible. The original archive-object.py owns encrypted
immutable upload/readback and downloaded-container verification.
"""
import argparse
import ctypes
import ctypes.util
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
import threading
import time

BASE = Path('/Users/m1/builds/pinkha-shira-v3-49d39a71')
ROOT = BASE / 'cold-dd-archive-ayala-20261213-49d39a71'
HELPER = Path('/Users/m1/.local/bin/archive-object.py')
PYTHON = '/opt/homebrew/opt/python@3.12/libexec/bin/python3'
LIMIT = 512 * 1024**2
FLOOR = 8 * 1024**3
LIBC = ctypes.CDLL(ctypes.util.find_library('c'), use_errno=True)
for name, arguments, result in (
    ('listxattr', [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int], ctypes.c_ssize_t),
    ('getxattr', [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_int], ctypes.c_ssize_t),
    ('acl_get_link_np', [ctypes.c_char_p, ctypes.c_int], ctypes.c_void_p),
    ('acl_to_text', [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ssize_t)], ctypes.c_void_p),
    ('acl_free', [ctypes.c_void_p], ctypes.c_int),
):
    function = getattr(LIBC, name)
    function.argtypes, function.restype = arguments, result


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(2 * 1024**2), b''):
            value.update(block)
    return value.hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def save(path, value):
    data = encode(value)
    with path.open('xb') as stream:
        os.chmod(path, 0o600)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    return {'path': str(path), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def load(path):
    return json.loads(path.read_text())


def pin(path):
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': digest(path)}


def identity(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_flags]


def xattrs(path):
    encoded = os.fsencode(path)
    size = LIBC.listxattr(encoded, None, 0, 1)  # Darwin XATTR_NOFOLLOW.
    require(size >= 0, 'cannot list xattrs: ' + str(path))
    if not size:
        return {}
    names = ctypes.create_string_buffer(size)
    require(LIBC.listxattr(encoded, names, size, 1) == size, 'xattr names changed')
    answer = {}
    for name in sorted(n for n in names.raw.split(b'\0') if n):
        length = LIBC.getxattr(encoded, name, None, 0, 0, 1)
        require(0 <= length <= 8 * 1024**2, 'unsupported or oversized xattr')
        value = ctypes.create_string_buffer(length)
        require(LIBC.getxattr(encoded, name, value, length, 0, 1) == length, 'xattr changed')
        answer[os.fsdecode(name)] = {'bytes': length, 'sha256': hashlib.sha256(value.raw).hexdigest()}
    return answer


def acl(path):
    ctypes.set_errno(0)
    value = LIBC.acl_get_link_np(os.fsencode(path), 0x100)  # ACL_TYPE_EXTENDED.
    if not value:
        # Darwin represents an absent extended ACL as ENOENT. Require the
        # filesystem object itself to remain present before recording absence.
        error = ctypes.get_errno()
        require(error == errno.ENOENT, 'cannot inspect extended ACL: ' + str(error))
        path.lstat()
        return {'kind': 'absent'}
    try:
        length = ctypes.c_ssize_t()
        text = LIBC.acl_to_text(value, ctypes.byref(length))
        require(bool(text), 'cannot serialize extended ACL')
        try:
            raw = ctypes.string_at(text, length.value)
            return {'kind': 'extended', 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
        finally:
            LIBC.acl_free(text)
    finally:
        LIBC.acl_free(value)


def entries(root):
    yield root
    for directory, subdirs, files in os.walk(root, followlinks=False):
        for name in sorted(subdirs + files):
            yield Path(directory) / name


def allocated(root):
    seen, total = set(), 0
    for path in entries(root):
        try:
            st = path.lstat()
        except FileNotFoundError:
            continue
        key = (st.st_dev, st.st_ino)
        if key not in seen:
            total += st.st_blocks * 512
            seen.add(key)
    return total


def inventory(root):
    require(root.is_absolute() and root.resolve() == root and root.is_dir() and not root.is_symlink(), 'unaliased real directory required')
    portable, observed, hardlinks = [], [], {}
    forbidden = {'.ssh', '.config', '.appstoreconnect', 'keychains', 'private_keys', '.secrets', 'credentials', 'secrets', 'rclone.conf', '.env'}
    for path in sorted(entries(root), key=lambda p: os.fsencode(p.relative_to(root))):
        relative = path.relative_to(root).as_posix()
        require(not any(part.lower() in forbidden for part in path.relative_to(root).parts)
                and path.suffix.lower() not in {'.p8', '.p12', '.key', '.pem', '.keychain-db'}, 'credential path outside archive scope')
        before = path.lstat()
        require(before.st_dev == root.lstat().st_dev and before.st_uid == os.getuid(), 'foreign device or filesystem owner')
        kind = 'file' if stat.S_ISREG(before.st_mode) else 'directory' if stat.S_ISDIR(before.st_mode) else 'symlink' if stat.S_ISLNK(before.st_mode) else None
        require(kind is not None, 'special file outside archive scope')
        row = {'path': relative, 'kind': kind, 'mode': stat.S_IMODE(before.st_mode), 'uid': before.st_uid,
               'gid': before.st_gid, 'mtimeNs': before.st_mtime_ns, 'flags': before.st_flags,
               'xattrs': xattrs(path), 'acl': acl(path)}
        if kind == 'file':
            row.update(bytes=before.st_size, sha256=digest(path))
            inode = (before.st_dev, before.st_ino)
            row['hardlinkGroup'] = hardlinks.setdefault(inode, relative)
        elif kind == 'symlink':
            row['target'] = os.readlink(path)
        require(identity(path.lstat()) == identity(before), 'source object changed during capture: ' + relative)
        portable.append(row)
        observed.append({'path': relative, 'identity': identity(before)})
    return {'schema': 'pinkha-v3-cold-dd-filesystem-inventory-v1', 'root': str(root),
            'portable': portable, 'identity': observed,
            'logicalBytes': sum(row.get('bytes', 0) for row in portable), 'allocatedBytes': allocated(root)}


def same_source(before, after):
    require(before['portable'] == after['portable'] and before['identity'] == after['identity'], 'original DD changed; retain it')


def processes():
    result = subprocess.run(['/bin/ps', '-axo', 'pid=,ppid=,pgid=,rss=,command='], capture_output=True, text=True, timeout=5, check=True)
    return [line.strip().split(None, 4) for line in result.stdout.splitlines() if len(line.strip().split(None, 4)) == 5]


def overlaps(a, b):
    a, b = Path(a), Path(b)
    return a.is_relative_to(b) or b.is_relative_to(a)


def closed(path):
    r = subprocess.run(['/usr/sbin/lsof', '-nP', '+D', str(path)], capture_output=True, text=True, timeout=20)
    require(r.returncode == 1 and not r.stdout and not r.stderr, 'open-file observation is nonempty or unresolved')
    matches = [{'pid': int(row[0]), 'ppid': int(row[1]), 'pgid': int(row[2])}
               for row in processes() if str(path) in row[4]]
    require(not matches, 'a live command still names this exact DD')
    leases = []
    for file in Path('/Users/m1/.local/state/mac-storage/leases').glob('*.json'):
        value = load(file)
        if value.get('state') != 'running':
            continue
        relevant = {key: value[key] for key in ('workspace', 'derived', 'sources', 'packages')
                    if value.get(key) and overlaps(path, value[key])}
        if relevant:
            leases.append({'receipt': str(file), 'paths': relevant, 'pid': value.get('pid'), 'child_pid': value.get('child_pid')})
    require(not leases, 'a running storage lease intersects this exact DD')
    return {'at': time.time(), 'path': str(path), 'uid': path.lstat().st_uid,
            'openFiles': [], 'namingProcesses': matches, 'intersectingRunningLeases': leases}


class Guard:
    def __init__(self, output, phase):
        self.output, self.phase = output, phase
        self.groups, self.active, self.error = [], set(), None
        self.start = time.monotonic()
        self.minimum_free, self.peak_rss, self.peak_disk = shutil.disk_usage(BASE).free, 0, 0
        self.done = threading.Event()
        self.thread = threading.Thread(target=self.watch, daemon=True)

    def check(self):
        free = shutil.disk_usage(BASE).free
        disk = allocated(ROOT)
        rss = sum(int(row[3]) * 1024 for row in processes()
                  if int(row[0]) == os.getpid() or int(row[2]) in self.active)
        self.minimum_free = min(self.minimum_free, free)
        self.peak_rss, self.peak_disk = max(self.peak_rss, rss), max(self.peak_disk, disk)
        require(free >= FLOOR, 'archive 8 GiB free margin')
        require(disk <= LIMIT, 'archive 0.5 GiB total staging budget')
        require(rss + 32 * 1024**2 <= LIMIT, 'archive 0.5 GiB RSS budget including wrapper reserve')
        require(time.monotonic() - self.start <= 420, 'archive phase deadline')

    def watch(self):
        while not self.done.wait(0.5):
            try:
                self.check()
            except BaseException as error:
                self.error = str(error)
                for group in list(self.active):
                    self.stop(group)
                return

    def stop(self, group):
        require(group in self.groups, 'no signal authority for this group')
        try:
            os.killpg(group, signal.SIGTERM)
        except ProcessLookupError:
            return
        for _ in range(40):
            if not any(int(row[2]) == group for row in processes()):
                return
            time.sleep(0.1)
        try:
            os.killpg(group, signal.SIGKILL)
        except ProcessLookupError:
            pass

    def run(self, argv, label):
        self.check()
        require(self.error is None, 'resource guard stopped: ' + str(self.error))
        log = self.output / (label + '.log')
        env = dict(os.environ)
        env.pop('COPYFILE_DISABLE', None)
        with log.open('xb') as stream:
            os.chmod(log, 0o600)
            started = time.time()
            child = subprocess.Popen(argv, stdout=stream, stderr=subprocess.STDOUT, env=env, start_new_session=True)
            self.groups.append(child.pid)
            self.active.add(child.pid)
            save(self.output / (label + '-process.json'), {'argv': argv, 'pid': child.pid, 'pgid': child.pid, 'started': started})
            try:
                code = child.wait(timeout=max(1, 420 - (time.monotonic() - self.start)))
            finally:
                if child.poll() is None:
                    self.stop(child.pid)
                    child.wait(timeout=15)
                self.active.discard(child.pid)
        observations = []
        for _ in range(2):
            observations.append([int(row[0]) for row in processes() if int(row[2]) == child.pid])
            time.sleep(0.1)
        save(self.output / (label + '-terminal.json'), {'exit': code, 'groupObservations': observations, 'finished': time.time(), 'log': pin(log)})
        require(observations == [[], []], 'archive child descendants remain')
        require(code == 0 and self.error is None, 'archive command failed: ' + label + ' / ' + str(self.error))
        return log

    def finish(self):
        self.done.set()
        self.thread.join(timeout=10)
        require(not self.thread.is_alive(), 'archive resource guard did not return')
        require(not self.active, 'archive command still active')
        self.check()
        return {'minimumFreeBytes': self.minimum_free, 'peakOwnedRSSBytes': self.peak_rss,
                'wrapperRSSReserveBytes': 32 * 1024**2, 'peakStagingAllocatedBytes': self.peak_disk,
                'elapsedSeconds': time.monotonic() - self.start, 'resourceFailure': self.error,
                'limitStagingBytes': LIMIT, 'limitRSSBytes': LIMIT, 'freeMarginBytes': FLOOR}


def helper_receipt(log, expected):
    rows = []
    for line in log.read_text().splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get('status') == expected:
            rows.append(row)
    require(len(rows) == 1, 'one original archive helper receipt required')
    return rows[0]


def work(number, phase, guard, output, source):
    archive = output / ('DerivedData-retained.attempt%02d.pax.tar.gz' % number)
    if phase == 'pack':
        previous = load(source.parent / 'RESULT.json')
        require(previous.get('exit') == 65 and previous.get('groupObservations') == [[], []], 'original terminal failed-BFT receipt required')
        before = inventory(source)
        save(output / 'source-before.json', before)
        save(output / 'authority-and-custody.json', {'owner': 'Shira /root', 'worker': 'Ayala /root/ayala_ui',
             'conversation': 'conv-49d39a71127443fc99200a3cd6820598', 'source': str(source), 'sourceCommit': previous['source'],
             'authorization': 'Explicit parent assignment: only four closed DerivedData-retained children, archive and real restore before retirement.',
             'priorResult': pin(source.parent / 'RESULT.json'), 'priorProcess': pin(source.parent / 'process.json'),
             'archiveHelper': pin(HELPER), 'parentStorageKeep': pin(BASE / '.storage-keep'), 'initialClosure': closed(source)})
        guard.run(['/usr/bin/tar', '--format', 'pax', '--mac-metadata', '--acls', '--xattrs', '--fflags',
                   '-czf', str(archive), '-C', str(source.parent), source.name], 'pack')
        after = inventory(source)
        same_source(before, after)
        save(output / 'source-after-pack.json', after)
        require(allocated(ROOT) + before['allocatedBytes'] + 16 * 1024**2 <= LIMIT,
                'actual container plus real restore will exceed 0.5 GiB; retain source')
        return {'status': 'PACKED_SOURCE_UNCHANGED', 'container': pin(archive), 'entries': len(before['portable']),
                'sourceAllocatedBytes': before['allocatedBytes'], 'expectedRestorePeakAllocatedBytes': allocated(ROOT) + before['allocatedBytes']}
    before = load(output / 'source-before.json')
    original = load(output / 'pack-RESULT.json')['result']['container']
    require(pin(HELPER) == load(output / 'authority-and-custody.json')['archiveHelper'], 'original archive helper changed')
    if phase == 'offload':
        require(pin(archive) == original, 'packed container changed')
        same_source(before, inventory(source))
        subpath = 'pinkha/shira-v3-49d39a71/cold-dd/attempt%02d-%s' % (number, digest(output / 'source-before.json')[:16])
        log = guard.run([PYTHON, str(HELPER), 'put', '--category', 'builds', '--subpath', subpath, '--source', str(archive)], 'original-put')
        receipt = helper_receipt(log, 'VERIFIED_OFFLOAD_OK')
        require(receipt['sha256'] == original['sha256'] and receipt['bytes'] == original['bytes']
                and receipt['local_deleted'] is False and receipt['source'] == str(archive), 'original immutable readback differs')
        same_source(before, inventory(source))
        save(output / 'verified-offload.json', receipt)
        require(pin(archive) == original, 'container changed after readback')
        archive.unlink()  # Reproducible staging file; original DD and verified remote both remain.
        return {'status': 'VERIFIED_IMMUTABLE_REMOTE', 'remote': receipt, 'packedStagingRemoved': True, 'originalDDRetained': True}
    remote = load(output / 'verified-offload.json')
    download = output / ('restored-container.attempt%02d.pax.tar.gz' % number)
    restored_parent = output / 'actual-restored-filesystem'
    restored = restored_parent / source.name
    if phase == 'restore':
        require(allocated(ROOT) + before['allocatedBytes'] + original['bytes'] + 16 * 1024**2 <= LIMIT, 'restore staging forecast exceeds 0.5 GiB')
        require(shutil.disk_usage(BASE).free - before['allocatedBytes'] - original['bytes'] >= FLOOR, 'restore forecast breaches 8 GiB margin')
        log = guard.run([PYTHON, str(HELPER), 'get', '--remote', remote['remote'], '--sha256', original['sha256'], '--dest', str(download)], 'original-get')
        receipt = helper_receipt(log, 'VERIFIED_RESTORE_OK')
        require(receipt['sha256'] == original['sha256'] and receipt['bytes'] == original['bytes']
                and receipt['destination'] == str(download), 'downloaded container differs')
        require(digest(download) == original['sha256'], 'physical downloaded bytes differ')
        restored_parent.mkdir(mode=0o700)
        guard.run(['/usr/bin/tar', '--mac-metadata', '--acls', '--xattrs', '--fflags', '-xpf', str(download), '-C', str(restored_parent)], 'actual-restore')
        actual = inventory(restored)
        save(output / 'restored-inventory.json', actual)
        require(before['portable'] == actual['portable'], 'restored bytes/modes/mtime/symlinks/xattrs/ACLs differ; retain original')
        after = inventory(source)
        same_source(before, after)
        save(output / 'source-after-restore.json', after)
        return {'status': 'ACTUAL_RESTORE_EXACT', 'remote': remote['remote'], 'archiveSHA256': original['sha256'],
                'getReceipt': receipt, 'restoredPath': str(restored), 'comparedEntries': len(actual['portable']),
                'comparisonFields': ['paths', 'kinds', 'bytes', 'sha256', 'modes', 'uid', 'gid', 'mtimeNs', 'flags', 'symlinkTargets', 'xattrs', 'ACLs', 'hardlinkGroups'],
                'originalUnchanged': True, 'originalDDRetained': True}
    require(phase == 'retire', 'unknown phase')
    proof = load(output / 'restore-RESULT.json')
    require(proof['status'] == 'PASS' and proof['result']['status'] == 'ACTUAL_RESTORE_EXACT', 'real restore proof missing')
    require(digest(download) == original['sha256'], 'verified restored archive changed')
    after = inventory(source)
    same_source(before, after)
    require(inventory(restored)['portable'] == before['portable'], 'restored filesystem changed')
    closures = []
    for _ in range(2):
        closures.append({'original': closed(source), 'restored': closed(restored)})
        time.sleep(0.5)
    require(source.resolve() == source and source == BASE / ('bft-attempt%02d' % number) / 'DerivedData-retained', 'retire escaped exact allowlist')
    same_source(before, inventory(source))
    guard.check()
    save(output / 'retirement-gate.json', {'sourceUnchanged': True, 'restoreExact': True, 'remote': remote,
         'closureObservations': closures, 'immediateSourceIdentity': identity(source.lstat()), 'sourceInventorySHA256': digest(output / 'source-before.json')})
    free_before = shutil.disk_usage(BASE).free
    shutil.rmtree(source)
    require(not source.exists() and not source.is_symlink(), 'source retirement incomplete')
    time.sleep(0.25)
    free_after_source = shutil.disk_usage(BASE).free
    shutil.rmtree(restored_parent)
    download.unlink()
    custody = load(output / 'authority-and-custody.json')
    require(pin(source.parent / 'RESULT.json') == custody['priorResult']
            and pin(source.parent / 'process.json') == custody['priorProcess'], 'original build receipts changed')
    return {'status': 'VERIFIED_CLOSED_DD_RETIRED', 'source': str(source), 'remote': remote,
            'sourceAllocatedBytes': before['allocatedBytes'], 'freeBeforeSourceRetirement': free_before,
            'freeAfterSourceRetirement': free_after_source, 'observedFreeDeltaAtSourceRetirement': free_after_source - free_before,
            'freeAfterTemporaryRestoreRetirement': shutil.disk_usage(BASE).free,
            'originalBuildReceiptsRetained': True, 'logsAndEvidenceRetained': True,
            'retiredPaths': [str(source), str(restored_parent), str(download)], 'uniqueSourceRetiredWithoutArchive': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attempt', type=int, choices=range(1, 5), required=True)
    parser.add_argument('--phase', choices=['pack', 'offload', 'restore', 'retire'], required=True)
    args = parser.parse_args()
    require(sys.platform == 'darwin' and os.getuid() == 501 and BASE.resolve() == BASE, 'authorized original Mac2 m1 context required')
    require((BASE / '.storage-keep').is_file(), 'original source/evidence retention marker missing')
    source = BASE / ('bft-attempt%02d' % args.attempt) / 'DerivedData-retained'
    ROOT.mkdir(mode=0o700, exist_ok=True)
    lock = (ROOT / 'exclusive-archive.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    output = ROOT / ('attempt%02d' % args.attempt)
    if args.phase == 'pack':
        output.mkdir(mode=0o700)
    require(output.is_dir() and not (output / (args.phase + '-RESULT.json')).exists(), 'fresh unrepeated archive phase required')
    guard = Guard(output, args.phase)
    guard.check()
    guard.thread.start()
    value = {'phase': args.phase, 'attempt': args.attempt, 'started': time.time(), 'controller': pin(Path(__file__).resolve()), 'status': 'FAIL'}
    try:
        value['result'] = work(args.attempt, args.phase, guard, output, source)
        value['status'] = 'PASS'
    except BaseException as error:
        value['error'] = {'type': type(error).__name__, 'message': str(error)}
        for group in list(guard.active):
            guard.stop(group)
    finally:
        try:
            value['resources'] = guard.finish()
            require(guard.error is None, 'archive resource failure')
        except BaseException as error:
            value['status'] = 'FAIL'
            value['closureError'] = {'type': type(error).__name__, 'message': str(error)}
        value['finished'] = time.time()
        save(output / (args.phase + '-RESULT.json'), value)
        print(json.dumps(value, sort_keys=True), flush=True)
    return 0 if value['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
