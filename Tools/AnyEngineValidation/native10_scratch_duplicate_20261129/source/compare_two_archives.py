import hashlib
import json
import os
import resource
import signal
import socket
import stat
import sys
import time

sys.dont_write_bytecode = True
BEGIN = time.monotonic()
DEADLINE = BEGIN + 20
BASE = '/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt10-20261127'
EXPECTED_BYTES = 118868820
EXPECTED_CHARGED = 118874112
FILES = (
    ('scratch', BASE+'/temporary/go-build3853087846/b624/_pkg_.a'),
    ('protectedCache', BASE+'/cache-upper/48/48a2b84301ba793c797d00b3a4cb37152b586ae668012d6d41a6995d28776e41-d'),
)
OWNERS = {
    BASE: [2064, 185098, 17856, 0, 1002],
    BASE+'/temporary': [2064, 185100, 17856, 0, 1002],
    BASE+'/cache-upper': [2064, 185102, 16832, 0, 0],
}
FIELDS = ['device', 'inode', 'mode', 'uid', 'gid', 'nlink', 'size', 'blocks',
          'atimeNSDecimal', 'mtimeNSDecimal', 'ctimeNSDecimal']
DFLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
FFLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC | os.O_NONBLOCK
held = []
directories = {}
files = []
close_errors = []
out = {
    'schema': 'pinkha-native10-exact-two-archive-duplicate-observation-v1',
    'status': 'FAIL',
    'scope': 'One read-only comparison of two named regular files; no retirement or cache admission.',
    'metadataOrder': FIELDS,
    'expectedRetained': {
        'inventoryGitBlob': 'c91d295124e128bc7304c5fddac173ba10f56944',
        'inventorySHA256': '2eeb7305c364f47713260e668ad2a91b2662c60e44a7db8b962fa22e59fb2ac9',
        'eachLogicalBytes': EXPECTED_BYTES,
        'eachChargedBytes': EXPECTED_CHARGED,
        'eachNlink': 1,
        'historicalOwners': OWNERS,
        'unrecordedFileInodesNotGuessed': True,
    },
    'limits': {'innerSeconds': 20, 'outerAlarmSeconds': 25, 'requiredToolTimeoutSeconds': 30,
               'addressSpaceBytes': 128*1024**2, 'fdLimit': 32, 'maximumDirectoryDescriptors': 20,
               'outputBytes': 32768, 'maximumPayloadBytes': 2*(EXPECTED_BYTES+1),
               'readChunkBytes': 65536},
    'fileRows': files,
    'payloadBytesRead': 0,
    'directoryEnumeration': False,
    'xattrsRead': False,
    'regularFilesRequested': 2,
    'otherPayloadReads': 0,
    'writes': 0,
    'childrenCreatedByObserver': 0,
    'compilerOrNativeInvocations': 0,
    'sourceChanges': 0,
    'retirements': 0,
    'rootRecoveredBytes': 0,
    'developmentRecoveredBytes': 0,
    'noRuntimeOrRetirementGateChanged': True,
}

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def alarm(signum, frame):
    raise TimeoutError('bounded observer outer alarm')

def check():
    require(time.monotonic() < DEADLINE, 'bounded twenty-second read-only deadline')
    require(len(held) <= 22 and out['payloadBytesRead'] <= 2*(EXPECTED_BYTES+1),
            'bounded descriptors and payload bytes')

def metadata(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_blocks, str(info.st_atime_ns),
            str(info.st_mtime_ns), str(info.st_ctime_ns)]

def free():
    result = {}
    for path in ('/', '/mnt/development'):
        value = os.statvfs(path)
        result[path] = value.f_bavail*value.f_frsize
    return result

def track(fd):
    held.append(fd)
    return fd

def directory(path):
    require(path.startswith('/') and os.path.normpath(path) == path,
            'one canonical declared directory path')
    if path in directories:
        return directories[path]['fd']
    check()
    if path == '/':
        before = os.stat('/', follow_symlinks=False)
        fd = track(os.open('/', DFLAGS))
        parent = None
        name = '/'
    else:
        parent_path, name = os.path.split(path)
        parent = directory(parent_path or '/')
        before = os.stat(name, dir_fd=parent, follow_symlinks=False)
        require(stat.S_ISDIR(before.st_mode), 'no symlink or non-directory ancestor')
        fd = track(os.open(name, DFLAGS, dir_fd=parent))
    row = metadata(before)
    require(stat.S_ISDIR(before.st_mode) and metadata(os.fstat(fd)) == row,
            'same physical no-follow directory descriptor')
    require(len(directories) < 20, 'fixed ancestor count bound')
    if path == '/' or path == '/mnt':
        require(before.st_dev == 2049, 'retained ROOT filesystem identity')
    if path == '/mnt/development' or path.startswith('/mnt/development/'):
        require(before.st_dev == 2064, 'only retained DEV filesystem below development')
    if path in OWNERS:
        require(row[:5] == OWNERS[path], 'exact retained Native10 directory owner')
    directories[path] = {'fd': fd, 'parent': parent, 'name': name, 'before': row}
    return fd

def open_file(role, path):
    check()
    parent_path, name = os.path.split(path)
    parent = directory(parent_path)
    before = os.stat(name, dir_fd=parent, follow_symlinks=False)
    wanted = metadata(before)
    require(stat.S_ISREG(before.st_mode) and before.st_dev == 2064 and
            before.st_nlink == 1 and before.st_uid == 0 and before.st_gid in (0, 1002) and
            before.st_size == EXPECTED_BYTES and
            max(before.st_size, before.st_blocks*512) == EXPECTED_CHARGED,
            'exact retained ordinary single-link file size/allocation and owner domain')
    fd = track(os.open(name, FFLAGS, dir_fd=parent))
    require(metadata(os.fstat(fd)) == wanted, 'same opened regular file identity')
    row = {'role': role, 'path': path, 'beforeOpen': wanted, 'fdAtOpen': wanted,
           'allocatedBytes': before.st_blocks*512, 'chargedBytes': max(before.st_size, before.st_blocks*512),
           'bytesRead': 0, 'eofObserved': False}
    files.append(row)
    return {'fd': fd, 'parent': parent, 'name': name, 'row': row}

def hash_file(item):
    check()
    fd, row = item['fd'], item['row']
    hasher = hashlib.sha256()
    length = 0
    prefix = b''
    while length < EXPECTED_BYTES:
        check()
        data = os.read(fd, min(65536, EXPECTED_BYTES-length))
        require(data, 'complete expected archive bytes before EOF')
        if len(prefix) < 8:
            prefix = (prefix+data)[:8]
        hasher.update(data)
        length += len(data)
        out['payloadBytesRead'] += len(data)
        row['bytesRead'] = length
    check()
    extra = os.read(fd, 1)
    out['payloadBytesRead'] += len(extra)
    require(extra == b'', 'bounded EOF immediately after retained exact file length')
    row['eofObserved'] = True
    row['sha256'] = hasher.hexdigest()
    row['archiveMagicHex'] = prefix.hex()
    row['ordinaryArchiveMagic'] = prefix == b'!<arch>\n'
    row['fdAfterRead'] = metadata(os.fstat(fd))
    row['pathAfterRead'] = metadata(os.stat(item['name'], dir_fd=item['parent'], follow_symlinks=False))
    require(row['fdAfterRead'] == row['beforeOpen'] == row['pathAfterRead'],
            'all eleven file metadata fields unchanged through NOATIME read')
    require(row['ordinaryArchiveMagic'], 'expected ordinary Go package archive magic')

error = None
opened = []
signal.signal(signal.SIGALRM, alarm)
signal.setitimer(signal.ITIMER_REAL, 25)
try:
    resource.setrlimit(resource.RLIMIT_AS, (128*1024**2, 128*1024**2))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (20, 20))
    require(socket.gethostname() == 'torah-social' and os.geteuid() == 0,
            'exact connected Oracle hostname and original root reader identity')
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.flags.optimize == 0,
            'one isolated unoptimized no-bytecode Python observer')
    out['host'] = socket.gethostname()
    out['uid'] = os.geteuid()
    out['freeBytesBefore'] = free()
    for role, path in FILES:
        opened.append(open_file(role, path))
    require(files[0]['beforeOpen'][:2] != files[1]['beforeOpen'][:2],
            'two distinct physical regular file identities')
    for item in opened:
        hash_file(item)
    require(files[0]['sha256'] == files[1]['sha256'] and
            files[0]['bytesRead'] == files[1]['bytesRead'] == EXPECTED_BYTES,
            'whole exact two-file SHA256 and byte-count equality')
    for item in opened:
        check()
        row = item['row']
        row['fdAtFinal'] = metadata(os.fstat(item['fd']))
        row['pathAtFinal'] = metadata(os.stat(item['name'], dir_fd=item['parent'], follow_symlinks=False))
        require(row['fdAtFinal'] == row['beforeOpen'] == row['pathAtFinal'],
                'complete final file metadata and original path identity')
    directory_rows = []
    for path, item in directories.items():
        check()
        after = os.stat('/', follow_symlinks=False) if item['parent'] is None else \
            os.stat(item['name'], dir_fd=item['parent'], follow_symlinks=False)
        fd_after = metadata(os.fstat(item['fd']))
        path_after = metadata(after)
        require(fd_after == item['before'] == path_after, 'all ancestor full metadata unchanged')
        directory_rows.append({'path': path, 'beforeOpen': item['before'],
                               'fdAtFinal': fd_after, 'pathAtFinal': path_after})
    out['directories'] = directory_rows
    out['freeBytesAfter'] = free()
    out['allFileAndAncestorMetadataExact'] = True
    out['fullByteEquality'] = True
    out['sha256'] = files[0]['sha256']
    out['eachBytes'] = EXPECTED_BYTES
    out['historicalProcessClosureReplayed'] = False
    out['processProbe'] = False
    check()
except BaseException as exc:
    error = {'type': type(exc).__name__, 'message': str(exc)[:512]}
finally:
    for fd in reversed(held):
        try:
            os.close(fd)
        except BaseException as exc:
            close_errors.append({'fd': fd, 'type': type(exc).__name__, 'message': str(exc)[:160]})
    out['closedDescriptors'] = len(held)-len(close_errors)
    out['closeErrors'] = close_errors
    if error is not None:
        out['error'] = error
    if close_errors and error is None:
        out['error'] = {'type': 'CloseError', 'message': 'one or more owned descriptor closes failed'}
    out['elapsedSeconds'] = time.monotonic()-BEGIN
    out['selfMaxRSSBytes'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    if error is None and not close_errors and time.monotonic() < DEADLINE:
        out['status'] = 'PASS_EXACT_TWO_ARCHIVE_BYTES_EQUAL_NO_RETIREMENT'
    else:
        out['status'] = 'FAIL_PRESERVED_NO_RETIREMENT'
raw = json.dumps(out, sort_keys=True, separators=(',', ':'), allow_nan=False)
if len(raw.encode('utf-8')) > 32768:
    raise SystemExit(1)
sys.stdout.write(raw+'\n')
sys.stdout.flush()
if time.monotonic() >= DEADLINE:
    raise SystemExit(1)
signal.setitimer(signal.ITIMER_REAL, 0)
raise SystemExit(0 if out['status'] == 'PASS_EXACT_TWO_ARCHIVE_BYTES_EQUAL_NO_RETIREMENT' else 1)
