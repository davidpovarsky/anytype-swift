"""Exact selected helpers from the reviewed53535 input owner; no main or command dispatch."""
from __future__ import annotations
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import sys
MIB=1024**2
MAX_BUNDLE=512*MIB
sys.dont_write_bytecode=True

def require(value, message):
    if not value:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def error(exc):
    return {'type': type(exc).__name__, 'message': str(exc)}


def physical(path, *, exists=True, directory=False):
    path = Path(path)
    require(path.is_absolute() and str(path) == os.path.normpath(str(path)), 'Canonical absolute path required')
    for item in (path, *path.parents):
        require(not item.is_symlink(), 'Symbolic path component refused: ' + str(item))
    if exists:
        require(path.resolve(strict=True) == path and (path.is_dir() if directory else path.is_file()),
                'Original physical input missing: ' + str(path))
    else:
        require(path.parent.resolve(strict=True) == path.parent and not path.exists(), 'Fresh exclusive path required')
    return path


def read(row, maximum=16 * MIB):
    require(set(row) == {'path', 'bytes', 'sha256'}, 'Exact file identity is required')
    path = physical(row['path'])
    require(type(row['bytes']) is int and 0 <= row['bytes'] <= maximum, 'Bounded file size required')
    flags = os.O_RDONLY | os.O_NOFOLLOW
    if sys.platform.startswith('linux'):
        flags |= os.O_NOATIME
    with os.fdopen(os.open(path, flags), 'rb') as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_size == row['bytes'], 'Input kind/length differs')
        raw = stream.read(row['bytes'] + 1)
        after = os.fstat(stream.fileno())
    # Access time is not a portable immutability witness on the Mac.
    keys = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_size', 'st_mtime_ns', 'st_ctime_ns', 'st_nlink')
    require(all(getattr(before, k) == getattr(after, k) for k in keys)
            and len(raw) == row['bytes'] and sha(raw) == row['sha256'], 'Input identity/content changed')
    return raw


def file_ref(path, maximum=MAX_BUNDLE):
    path = physical(path)
    before = path.stat()
    require(before.st_size <= maximum, 'Owned output exceeds its finite envelope')
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    after = path.stat()
    require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
            == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns),
            'Owned output changed while hashing')
    return {'path': str(path), 'bytes': before.st_size, 'sha256': digest}


def write(path, value):
    path = physical(path, exists=False)
    raw = value if isinstance(value, bytes) else encode(value)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600), 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    row = file_ref(path)
    require(row['bytes'] == len(raw) and row['sha256'] == sha(raw), 'Exclusive output readback differs')
    return row


def load(row, name, expected):
    require(row['sha256'] == expected, 'Original control pin differs: ' + name)
    read(row)
    spec = importlib.util.spec_from_file_location('warm_input_original_' + name, row['path'])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class OriginalOutcomeWrites:
    """Preserve a real earlier outcome if this isolated owner's receipt write fails.

    The original73bb Commands implementation and writer are unchanged.  This
    adapter binds only the freshly imported lifecycle module instance and the
    currently owned command directory. It changes no successful result and
    starts no process, signal, or ownership probe.
    """

    def __init__(self, original_write, owner, record):
        self.original_write, self.owner, self.record = original_write, owner, record
        self.active = None
        self.pending = None

    def begin(self, directory):
        self.active, self.pending = Path(directory), None

    def end(self):
        self.active, self.pending = None, None

    def __call__(self, path, value):
        path = Path(path)
        selected = (self.active is not None and path.parent == self.active
                    and self.active.parent == self.owner.root
                    and path.name in ('interruption.json', 'process-exit.json', 'result.json')
                    and isinstance(value, dict))
        if selected and self.pending is None:
            cause = None
            if isinstance(value.get('interruption'), dict):
                cause = value['interruption']
            elif isinstance(value.get('spawnError'), dict):
                cause = value['spawnError']
            elif value.get('commandStatus') == 'FAIL_COMMAND':
                if type(value.get('exitCode')) is int and value['exitCode'] != 0:
                    cause = {'type': 'OriginalCommandOutcome',
                             'message': 'Original command exited with status ' + str(value['exitCode']),
                             'exitCode': value['exitCode']}
                elif value.get('cleanupErrors'):
                    cause = value['cleanupErrors'][0]
            elif (value.get('status') == 'FAIL_COMMAND'
                  and value.get('ownedGroupObservationStatus') not in (None, 'ABSENT_ESRCH')):
                cause = {'type': 'OriginalOwnedGroupOutcome',
                         'message': 'Original owned group absence did not qualify: '
                                    + str(value['ownedGroupObservationStatus']),
                         'ownedGroupObservationStatus': value['ownedGroupObservationStatus']}
            if isinstance(cause, dict) and 'type' in cause and 'message' in cause:
                self.pending = {'path': str(path), 'cause': copy.deepcopy(cause),
                                'originalOutcome': copy.deepcopy(value)}
        try:
            return self.original_write(path, value)
        except BaseException as exc:
            if selected and self.pending is not None:
                # Latch the actual earlier outcome only on this write failure;
                # a successful original write keeps the normal exception path.
                if self.record['firstFailure'] is None:
                    self.record['firstFailure'] = self.pending['cause']
                    self.record['originalCommandFirstOutcome'] = self.pending
                self.record['secondaryErrors'].append(
                    {'phase': 'original-command-receipt-write', 'path': str(path), **error(exc)})
            raise


def repository_metadata(repository):
    """Record only original Git control files and explicit alternates dependencies."""
    repository = physical(repository, directory=True)
    result, visited = {'repository': str(repository), 'files': {}, 'alternateObjectDirectories': []}, set()
    for name in ('config', 'HEAD', 'shallow'):
        path = repository / name
        if path.exists() or path.is_symlink():
            result['files'][name] = file_ref(path, MIB)

    def objects(path):
        path = physical(path, directory=True)
        require(path not in visited and len(visited) < 8, 'Cyclic or excessive original alternate dependencies')
        visited.add(path)
        item = path / 'info/alternates'
        if item.exists() or item.is_symlink():
            ref = file_ref(item, MIB)
            lines = read(ref).decode('utf-8').splitlines()
            require(lines and all(line and Path(line).is_absolute() for line in lines),
                    'Only explicit original absolute alternates are supported')
            result['files'][str(item)] = ref
            for line in lines:
                alternate = physical(line, directory=True)
                result['alternateObjectDirectories'].append(str(alternate))
                objects(alternate)
    objects(repository / 'objects')
    return result
