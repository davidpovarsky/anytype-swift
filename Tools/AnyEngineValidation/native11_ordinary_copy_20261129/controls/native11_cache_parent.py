#!/usr/bin/env python3
"""Import-safe parent controls for the fixed Native10 private-cache continuation.

This module does not start processes or qualify the copied cache origin. The
unchanged native controller owns f9, the declared tests, source graphs and
resource floors; the separately pinned origin module owns the complete plain
copy proof. A wrapper READY alone never grants execution or native acceptance.
"""
import hashlib
import json
import os
from pathlib import Path
import stat
import time

MIB = 1024**2
ROOT = Path('/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt11')
BUILD = Path('/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt11-20261127')
PREP = Path('/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1')
WRAPPER = PREP/'readonly_go_cache_native11.py'
WRAPPER_SHA = 'aa6f6ba7990aa09f72db0f26ac8cb623db49bcd7114ab5b39dc1434b517e9309'
UNIT = PREP/'go_unit_exec_cache_native11_v2.py'
UNIT_SHA = 'a76c626feb344f762c69f869125974839a08412b3c9283e82c2d6e57e62e3293'
GO = '/mnt/development/toolchains/go1.27.4/go/bin/go'
GO_SHA = '59c65090beeda377c09007eb8fae1c6aadf0a7b551e65ee13d461092d29e8005'
OFFLINE = '/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/rpc-core-attempt5/private/crash/offline-exec.py'
OFFLINE_SHA = 'cc8e57648682fddfe497eda2b5c21147558c84ac6a707d4869df057fe23260b8'
TAGS = 'pinkha_loaded_account_witness,pinkha_cutover_acceptance,pinkha_torah_index_acceptance,pinkha_native_run_acceptance'
MODULE = '/root/go/pkg/mod'
GOROOT = '/mnt/development/toolchains/go1.27.4/go'
T2 = '/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127'
CUSTODY = '/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2'
FAILED_LOWER = '/var/lib/pinkha-e-failed-native10-plain-copy-20261129-attempt1'
FAILED_RECEIPT = PREP/'failed-native10-plain-lower-admission.json'
FAILED_MANIFEST = PREP/'failed-native10-plain-lower-manifest.json'
LOWER_PATHS = (FAILED_LOWER, T2, CUSTODY+'/queue-candidate',
               CUSTODY+'/structural/cache-upper/candidate',
               CUSTODY+'/structural/cache-upper/baseline')
ROLES = (
    ('module', MODULE, [2049, 529231, 16877, 0, 0], False),
    ('goRoot', GOROOT, [2064, 4718596, 17917, 1001, 1002], True),
    ('cacheLower-failed-native10', FAILED_LOWER, None, False),
    ('cacheLower-t2', T2, [2064, 168240, 16832, 0, 0], False),
    ('cacheLower-queue-candidate', LOWER_PATHS[2], [2064, 1055931, 16832, 0, 0], False),
    ('cacheLower-structural-candidate', LOWER_PATHS[3], [2064, 964797, 16832, 0, 0], False),
    ('cacheLower-structural-baseline', LOWER_PATHS[4], [2064, 964796, 16832, 0, 0], False),
)
BUILD_CAP, EVIDENCE_CAP, SHARED_GROWTH_CAP = 800*MIB, 128*MIB, 64*MIB
ROOT_FLOOR, DEV_FLOOR = 2*1024**3, 512*MIB
REQUEST_CAP, READY_CAP = 65536, 65536
POST_ENV_KEYS = ('PINKHA_GO_CACHE_REQUEST', 'PINKHA_GO_CACHE_REQUEST_SHA256',
                'PINKHA_GO_CACHE_READY_RECEIPT', 'PINKHA_GO_CACHE_READY_BYTES',
                'PINKHA_GO_CACHE_READY_SHA256')
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
CHECKPOINT = None


def require(value, message):
    if not value:
        raise RuntimeError(message)


def configure_checkpoint(checkpoint):
    global CHECKPOINT
    require(CHECKPOINT is None and callable(checkpoint), 'one actual parent lifecycle checkpoint')
    CHECKPOINT = checkpoint


def lifecycle_checkpoint():
    require(callable(CHECKPOINT), 'parent lifecycle checkpoint configured before any operation')
    CHECKPOINT()


def live_disks(additional=0):
    lifecycle_checkpoint()
    root_fs, dev_fs = os.statvfs('/'), os.statvfs(ROOT)
    require(root_fs.f_bavail*root_fs.f_frsize > ROOT_FLOOR and
            dev_fs.f_bavail*dev_fs.f_frsize > DEV_FLOOR+additional,
            'original live disk floors plus bounded owned allocation')


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                       allow_nan=False)+'\n').encode('ascii')


def parse(raw):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            require(key not in value, 'duplicate parent cache control key')
            value[key] = item
        return value
    def reject(value):
        raise ValueError('non-finite parent control '+value)
    return json.loads(raw.decode('utf-8', 'strict'), object_pairs_hook=unique,
                      parse_constant=reject)


def directory_identity(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path and not path.is_symlink(),
            'physical parent-owned directory')
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode), 'ordinary parent-owned directory')
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid]


def metadata(info):
    return {'device': info.st_dev, 'inode': info.st_ino, 'mode': info.st_mode,
            'uid': info.st_uid, 'gid': info.st_gid, 'nlink': info.st_nlink,
            'size': info.st_size, 'blocks': info.st_blocks,
            'atimeNS': info.st_atime_ns, 'mtimeNS': info.st_mtime_ns, 'ctimeNS': info.st_ctime_ns}


def pin_part(row):
    require(type(row) is dict and all(k in row for k in ('path', 'bytes', 'sha256')),
            'complete parent cache input pin')
    pin = {k: row[k] for k in ('path', 'bytes', 'sha256')}
    require(type(pin['path']) is str and Path(pin['path']).is_absolute() and
            type(pin['bytes']) is int and 0 < pin['bytes'] <= 256*MIB and
            type(pin['sha256']) is str and len(pin['sha256']) == 64 and
            all(c in '0123456789abcdef' for c in pin['sha256']), 'exact bounded file pin')
    return pin


def read_control(path, maximum, expected=None, private=True):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path and not path.is_symlink(),
            'physical exact parent control')
    fd = os.open(path, FILE_FLAGS)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and
                0 < before.st_size <= maximum and not (stat.S_IMODE(before.st_mode) & 0o022),
                'ordinary finite parent control')
        if private:
            require(before.st_uid == 0 and stat.S_IMODE(before.st_mode) == 0o600,
                    'private parent control')
        raw = bytearray()
        deadline = time.monotonic()+5
        while len(raw) <= before.st_size:
            require(time.monotonic() < deadline, 'bounded parent control read')
            part = os.read(fd, min(65536, before.st_size+1-len(raw)))
            if not part:
                break
            raw.extend(part)
        require(len(raw) == before.st_size and metadata(before) ==
                metadata(os.fstat(fd)) == metadata(path.lstat()), 'complete stable parent control')
        pin = {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
        if expected is not None:
            require(pin == pin_part(expected), 'whole expected parent control pin')
        return bytes(raw), {**pin, 'metadata': metadata(before)}
    finally:
        os.close(fd)


def namespace(name='mnt'):
    require(name in ('mnt', 'net'), 'one current parent namespace')
    fd = os.open('/proc/self/ns/'+name, os.O_RDONLY | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        return {'device': info.st_dev, 'inode': info.st_ino}
    finally:
        os.close(fd)


def mount_rows():
    fd = os.open('/proc/self/mountinfo', os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        raw = bytearray()
        while len(raw) <= MIB:
            part = os.read(fd, min(65536, MIB+1-len(raw)))
            if not part:
                break
            raw.extend(part)
            require(len(raw) <= MIB, 'bounded current parent mount table')
    finally:
        os.close(fd)
    def unescape(value):
        for a, b in (('\\040', ' '), ('\\011', '\t'), ('\\012', '\n'), ('\\134', '\\')):
            value = value.replace(a, b)
        return value
    result = []
    for line in raw.decode('utf-8', 'strict').splitlines():
        fields = line.split(' ')
        require(fields.count('-') == 1, 'current parent mount field shape')
        sep = fields.index('-')
        require(sep >= 6 and len(fields) == sep+4, 'complete current parent mount')
        result.append({'mountPoint': unescape(fields[4]), 'root': unescape(fields[3]),
                       'majorMinor': fields[2], 'fileSystemType': fields[sep+1]})
    require(len(result) <= 8192, 'finite current parent mounts')
    return result


def bounded_walk(root, maximum_entries=200000, transient=False, special_roles=(), maximum_seconds=5):
    """Yield each stable nofollow entry; account limits apply during discovery."""
    root = Path(root)
    expected = directory_identity(root)
    deadline = time.monotonic()+maximum_seconds
    count = 0
    root_fd = os.open(root, DIR_FLAGS)
    def vanished(path, exc):
        return isinstance(exc, FileNotFoundError) and (
            transient is True or (callable(transient) and transient(path)))
    def visit(fd, path, depth):
        nonlocal count
        lifecycle_checkpoint()
        require(time.monotonic() < deadline and depth <= 64, 'bounded directory traversal')
        info = os.fstat(fd)
        require(stat.S_ISDIR(info.st_mode) and info.st_dev == expected[0],
                'one ordinary owned traversal filesystem')
        yield path, info
        with os.scandir(fd) as entries:
            for entry in entries:
                lifecycle_checkpoint()
                require(time.monotonic() < deadline, 'bounded discovery time')
                count += 1
                require(count <= maximum_entries, 'incremental output entry limit')
                child = path/entry.name
                try:
                    st = entry.stat(follow_symlinks=False)
                except FileNotFoundError as exc:
                    if vanished(child, exc):
                        continue
                    raise
                require(st.st_dev == expected[0], 'no child mount or physical alias')
                if stat.S_ISDIR(st.st_mode):
                    next_fd = None
                    try:
                        next_fd = os.open(entry.name, DIR_FLAGS, dir_fd=fd)
                        now = os.fstat(next_fd)
                        require((now.st_dev, now.st_ino, now.st_mode) ==
                                (st.st_dev, st.st_ino, st.st_mode), 'same discovered directory')
                        yield from visit(next_fd, child, depth+1)
                    except FileNotFoundError as exc:
                        if not vanished(child, exc):
                            raise
                    finally:
                        if next_fd is not None:
                            os.close(next_fd)
                else:
                    whiteout = (stat.S_ISCHR(st.st_mode) and st.st_rdev == 0 and
                                st.st_uid == 0 and st.st_nlink == 1 and
                                any(child.is_relative_to(role) for role in special_roles))
                    require(stat.S_ISREG(st.st_mode) or whiteout,
                            'only ordinary files or explicit owned overlay whiteouts')
                    yield child, st
    try:
        require([getattr(os.fstat(root_fd), k) for k in
                 ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid')] == expected,
                'same opened traversal root')
        yield from visit(root_fd, root, 0)
    finally:
        os.close(root_fd)


def allocated(folder, transient=False, maximum_entries=200000):
    folder = Path(folder)
    roles = (BUILD/'cache-upper', BUILD/'cache-work') if folder == BUILD else ()
    return sum(max(info.st_size, info.st_blocks*512)
               for _, info in bounded_walk(folder, maximum_entries, transient, roles))


def regular_files(root, maximum_files, maximum_entries):
    count = 0
    for path, info in bounded_walk(root, maximum_entries, maximum_seconds=2400):
        if stat.S_ISDIR(info.st_mode):
            continue
        count += 1
        require(count <= maximum_files and stat.S_ISREG(info.st_mode),
                'complete finite ordinary input-file shape')
        yield path, info


def fsync_directory(path):
    fd = os.open(path, DIR_FLAGS)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write_exclusive(path, raw, maximum):
    path = Path(path)
    require(path.is_relative_to(ROOT) and 0 < len(raw) <= maximum, 'bounded fresh owned control write')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_uid == 0 and before.st_nlink == 1 and
                stat.S_IMODE(before.st_mode) == 0o600, 'new private control ownership')
        view = memoryview(raw)
        deadline = time.monotonic()+5
        while view:
            require(time.monotonic() < deadline, 'bounded owned write')
            size = os.write(fd, view)
            require(size > 0, 'owned write progress')
            view = view[size:]
        os.fsync(fd)
        after = os.fstat(fd)
        require((after.st_dev, after.st_ino) == (before.st_dev, before.st_ino) and
                after.st_size == len(raw), 'same complete owned output')
    finally:
        os.close(fd)
    fsync_directory(path.parent)
    pin = {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
    read_control(path, maximum, pin)
    return pin


def normally_closed(row):
    return (row.get('exitCode') == 0 and row.get('processGroupAbsent') is True and
            row.get('forcedCleanup') is False and row.get('signals') == [] and
            row.get('cleanupErrors') == [] and row.get('stopReason') is None and
            not row.get('retentionError') and not row.get('originalError'))


def persist_final(result, original_save, original_guard, final_checkpoint):
    """Retain provisional primary plus terminal, then enforce actual post-write limits."""
    require(ROOT.is_dir(), 'one established Native11 evidence root')
    computed = result['status']
    result['computedOutcome'] = computed
    result['status'] = 'PROVISIONAL_NATIVE117_REQUIRES_EXACT_FINAL_RETENTION_GATE'
    result['terminalReceiptQualified'] = False
    result['requiresQualifiedControllerStdoutAndTerminal'] = True
    final_checkpoint()
    original_guard(final=True)
    raw = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+'\n').encode()
    require(len(raw) < 16*MIB, 'unchanged bounded primary receipt size')
    fs = os.statvfs(ROOT)
    block = max(fs.f_bsize, fs.f_frsize, 4096)
    require(block <= 65536, 'bounded receipt allocation granularity')
    rounded = lambda size: ((size+block-1)//block)*block
    reserve = rounded(len(raw))+2*rounded(65536)+65536
    before = allocated(ROOT, transient=False)
    free = fs.f_bavail*fs.f_frsize
    require(before+reserve < EVIDENCE_CAP and free > DEV_FLOOR+reserve,
            'actual encoded primary plus terminal/failure/directory reserve within original caps')
    original_save(ROOT/'receipt.json', result)
    primary = {'path': str(ROOT/'receipt.json'), 'bytes': len(raw),
               'sha256': hashlib.sha256(raw).hexdigest()}
    read_control(ROOT/'receipt.json', 16*MIB, primary)
    final_checkpoint()
    original_guard(final=True)
    terminal_value = {'schema': 'pinkha-native117-retention-terminal-candidate-v1',
                      'status': 'TERMINAL_CANDIDATE_REQUIRES_SUCCESSFUL_CONTROLLER_STDOUT',
                      'computedOutcome': computed, 'primary': primary,
                      'terminalReceiptQualified': False,
                      'requiresQualifiedControllerStdout': True,
                      'evidenceBytesAfterPrimary': allocated(ROOT),
                      'allOwnedGroupsPositivelyAbsent': result['allOwnedGroupsPositivelyAbsent'],
                      'controller': result['immutableInputManifest'].get(str(PREP/'qualify_native117_native11.py'))}
    terminal = write_exclusive(ROOT/'terminal-candidate.json', canonical(terminal_value), 65536)
    final_checkpoint()
    original_guard(final=True)
    after = allocated(ROOT)
    require(after < EVIDENCE_CAP, 'complete post-readback evidence allocation')
    final_checkpoint()
    return {'status': computed, 'primary': primary, 'terminalCandidate': terminal,
            'terminalReceiptQualified': True, 'evidenceBytesAfterFinalReceipts': after,
            'encodedPrimaryAndTerminalReservationBytes': reserve,
            'nativeAcceptanceFromPrimaryOrTerminalAlone': False}


def bounded_failure_diagnostics(result):
    """Retain only fixed-label scalar observations; these never qualify a phase."""
    require(type(result) is dict, 'failure diagnostics source is the owned result')
    def nonnegative(value):
        return value if type(value) is int and 0 <= value < (1 << 63) else None
    def boolean(value):
        return value if type(value) is bool else None
    def length(value):
        return len(value) if type(value) is list else None
    commands = result.get('commands')
    commands = commands if type(commands) is list else []
    rows = []
    for index, item in enumerate(commands[:len(COMMANDS)]):
        if type(item) is not dict:
            rows.append({'index': index, 'label': COMMANDS[index]['label'], 'malformed': True})
            continue
        code = item.get('exitCode')
        signals = item.get('signals')
        signals = signals if type(signals) is list else []
        rows.append({'index': index, 'label': COMMANDS[index]['label'],
            'pid': nonnegative(item.get('pid')), 'pgid': nonnegative(item.get('pgid')),
            'exitCode': code if type(code) is int and -255 <= code <= 255 else None,
            'processGroupAbsent': boolean(item.get('processGroupAbsent')),
            'forcedCleanup': boolean(item.get('forcedCleanup')),
            'signals': [value for value in signals[:4] if type(value) is int and 0 < value <= 64],
            'signalEntriesOmitted': max(0, len(signals)-4),
            'cleanupErrorCount': length(item.get('cleanupErrors'))})
    resources = result.get('commandResourceObservations')
    resources = resources if type(resources) is dict else {}
    phases = {}
    number_keys = ('buildBeforeBytes', 'buildLastObservedBytes', 'buildPeakBytes',
                   'evidenceBeforeBytes', 'evidenceLastObservedBytes', 'evidencePeakBytes',
                   'sharedCacheGrowthBeforeBytes', 'sharedCacheGrowthLastObservedBytes',
                   'sharedCacheGrowthPeakBytes', 'ownedCommandsRecorded')
    for command in COMMANDS:
        row = resources.get(command['label'])
        if type(row) is dict:
            phases[command['label']] = {key: nonnegative(row.get(key)) for key in number_keys}
            phases[command['label']]['normalClosureObserved'] = boolean(row.get('normalClosureObserved'))
    def event_counts(key, labels):
        source = result.get(key)
        source = source if type(source) is dict else {}
        counts = {}
        for label in labels:
            row = source.get(label)
            if type(row) is not dict:
                continue
            events = row.get('events')
            events = events if type(events) is dict else {}
            counts[label] = {'runCount': length(events.get('run')),
                             'passCount': length(events.get('pass')),
                             'topLevelCount': length(row.get('topLevelMethods')),
                             'skips': nonnegative(row.get('skips')),
                             'failures': nonnegative(row.get('failures'))}
        return counts
    check_keys = ('allOwnedGroupsPositivelyAbsent', 'allRecordedInputsUnchanged',
                  'buildCacheOwnerUnchanged', 'completeAdmittedPublicModuleUnchanged',
                  'completeOriginalProducerSourceUnchanged', 'completePreviousProducerSourceUnchanged',
                  'completeClipboardProducerSourceUnchanged', 'completeNativeSourceUnchanged',
                  'completeEffectiveOverlaySourceUnchanged', 'secretLogScanPassed')
    peak_keys = ('sampledBuildPeakBytes', 'sampledEvidencePeakBytes',
                 'sampledSharedCacheGrowthPeakBytes', 'minimumObservedMemAvailableBytes')
    value = {
        'schema': 'pinkha-native117-bounded-failure-diagnostics-v1',
        'status': 'OBSERVATIONS_ONLY_NOT_PHASE_OR_NATIVE_ACCEPTANCE',
        'commandRowsSeen': len(commands), 'commandRowsOmitted': max(0, len(commands)-len(COMMANDS)),
        'commands': rows, 'phaseResources': phases,
        'newRecordedTestCounts': event_counts('actualTestEvents', [row['label'] for row in COMMANDS]),
        'retainedRecordedTestCounts': event_counts('retainedTestEvents', ('unit-torahops', 'unit-anystorage')),
        'finalInputAndClosureChecks': {key: boolean(result.get(key)) for key in check_keys},
        'overallResourceObservations': {key: nonnegative(result.get(key)) for key in peak_keys},
        'errorCount': length(result.get('errors')), 'completionErrorCount': length(result.get('completionErrors')),
        'rawLogsArgvAccountKeysOrRecordBodiesIncluded': False,
        'currentProcessOrCacheProbes': 0, 'replayOrAcceptanceAuthority': False}
    require(len(canonical(value)) <= 32768, 'bounded scalar-only failure diagnostic payload')
    return value


def retain_terminal_failure(error, primary, final_checkpoint, result):
    final_checkpoint()
    value = {'schema': 'pinkha-native117-retention-failure-v1', 'status': 'FAIL',
             'terminalReceiptQualified': False, 'primary': primary,
             'error': {'type': type(error).__name__, 'message': str(error)[:4096]},
             'diagnostics': bounded_failure_diagnostics(result)}
    raw = canonical(value)
    require(len(raw) <= 65536 and allocated(ROOT)+len(raw)+65536 < EVIDENCE_CAP,
            'bounded remaining failure-retention allocation')
    live_disks(len(raw)+65536)
    pin = write_exclusive(ROOT/'terminal-failure.json', raw, 65536)
    final_checkpoint()
    require(allocated(ROOT) < EVIDENCE_CAP, 'post-readback failure evidence allocation')
    live_disks()
    return pin

def logical_argv(command, tools):
    python = tools['python']['path']
    if command['kind'] == 'unit':
        selector = '^('+'|'.join(command['methods'])+')$'
        return [GO, 'test', '-json', '-count=1', '-timeout=540s', '-run='+selector,
                '-vet=off', '-mod=readonly', '-p', '1', '-tags=',
                '-overlay='+str(ROOT/'source-overlay.json'),
                '-exec='+python+' -B '+str(UNIT), command['package']]
    if command['kind'] == 'build':
        return [GO, 'test', '-c', '-mod=readonly', '-p', '1', '-tags='+TAGS,
                '-overlay='+str(ROOT/'source-overlay.json'),
                '-o', str(BUILD/'binaries'/command['binary']), command['package']]
    selector = '^('+'|'.join(command['methods'])+')$'
    return [GO, 'tool', 'test2json', '-t', '-p', 'final-engine-'+command['label'],
            tools['unshare']['path'], '--net', '--', python, '-B', OFFLINE,
            str(BUILD/'binaries'/command['binary']), '-test.v', '-test.count=1',
            '-test.timeout=540s', '-test.run='+selector]


def private_mount(row):
    return not any(item.startswith(('shared:', 'master:', 'propagate_from:'))
                   for item in row['optionalFields'])


def parent_source_mount(path, rows):
    selected = [row for row in rows if path == row['mountPoint'] or
                path.startswith(row['mountPoint'].rstrip('/')+'/')]
    require(selected, 'existing source-containing parent mount')
    return max(selected, key=lambda row: len(row['mountPoint']))


def expected_bind_root(path, source):
    tail = path[len(source['mountPoint'].rstrip('/')):].lstrip('/')
    return source['root'].rstrip('/')+'/'+tail


def public_environment_keys(command):
    keys = ['GOMODCACHE', 'GOROOT', 'GOCACHE', 'GOTMPDIR', 'TMPDIR', 'GOPROXY',
            'GOSUMDB', 'GOTOOLCHAIN', 'GOENV', 'GOMAXPROCS', 'GOMEMLIMIT',
            'CGO_ENABLED', 'GOFLAGS', 'GOEXPERIMENT', 'GOWORK', 'CGO_LDFLAGS',
            'PINKHA_NATIVE_RUN_PYTHON', 'PINKHA_NATIVE_RUN_UNSHARE']
    if command['kind'] == 'unit':
        keys += ['PINKHA_UNIT_EXEC_SHA256', 'PINKHA_UNIT_GO', 'PINKHA_UNIT_BUILD_ROOT',
                 'PINKHA_UNIT_OWNER_RECORD', 'PINKHA_UNIT_BUILD_CWD',
                 'PINKHA_UNIT_TEST_SELECTOR', 'PINKHA_UNIT_OFFLINE_RUNNER',
                 'PINKHA_UNIT_PACKAGE_CWD', 'PINKHA_UNIT_RECEIPT_ROOT']
    return keys


COMMANDS = json.loads("[{\"index\":0,\"label\":\"unit-application\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./core/application\",\"methods\":[\"TestPinkhaAccountRunRotatesSameAppAndRejectsOldBinding\",\"TestPinkhaAccountRunPendingRetirementCannotRepublish\",\"TestPinkhaAccountRunSupersessionAndClosePreserveOnlyNewestPending\",\"TestPinkhaAccountRunFailedActivationStaysRetiredUntilExplicitSuccess\",\"TestPinkhaAccountSelectionCaptureClaimsOnlyItsOriginalInvocation\",\"TestPinkhaAccountSelectionLateFailureRetiresOnlyItsOwnActivation\",\"TestPinkhaAccountRunAdmittedLeaseDrainsBeforeReplacement\",\"TestPinkhaAccountRunRejectsMalformedCancelledAndUnpublishedBindings\",\"TestPinkhaAppLeaseExcludesStopAndReleasesOnce\",\"TestPinkhaAppLeaseRejectsCancelledContextWithoutLock\",\"TestService_AccountSelect\",\"TestService_AccountStop\",\"TestService_AccountStopRemoveData\",\"TestStartFailure\"]},{\"index\":1,\"label\":\"unit-clipboard\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./core/block/editor/clipboard\",\"methods\":[\"TestPinkhaClipboard_TransportModelsDetachReservedMarks\",\"TestPinkhaClipboard_CopyDetachesFullPartialAndMultipleRanges\",\"TestPinkhaClipboard_CutUndoRedoPreservesOriginalIdentity\",\"TestPinkhaClipboard_PasteAnyStripsSuppliedAnchorsWithoutChangingSource\",\"TestPinkhaClipboard_PasteMalformedTextAndMarksUsesOriginalSanitizer\",\"TestPinkhaClipboard_PasteHTMLStripsReservedHrefKeepsOrdinaryLink\",\"TestPinkhaClipboard_CodeHTMLRoundTripPreservesLiteralText\"]},{\"index\":2,\"label\":\"unit-core\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./core\",\"methods\":[\"TestPinkhaTorahSpaceIndexWireRequestRefusesInvalidAndVersionedInput\",\"TestPinkhaTorahSpaceIndexWireRoundTripAndIncompleteProjection\",\"TestPinkhaTorahSpaceIndexWireRejectsUncorrelatedOrContradictorySnapshot\",\"TestPinkhaTorahSpaceIndexWireWithholdsAllSnapshotAfterJoinedAuthorityError\",\"TestPinkhaNativeRequestIdentityBindsScopeOperationAndExactBytes\",\"TestPinkhaNativeRunWireRefusesBeforeOriginalInvocation\",\"TestPinkhaNativeRunWireErrorNeverPublishesNativePrivateText\"]},{\"index\":3,\"label\":\"unit-indexer\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./core/indexer\",\"methods\":[\"TestPinkhaIndexerEveryTransactionFailureSettlesAcceptedTasks\",\"TestPinkhaIndexerPerTaskFailureDoesNotPoisonCommittedNeighbor\",\"TestPinkhaIndexerCanceledCallerCannotBlockTransactionWorker\"]},{\"index\":4,\"label\":\"unit-service\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./clientlibrary/service\",\"methods\":[\"TestPinkhaTorahSpaceIndexGeneratedByteBoundary\",\"TestPinkhaNativeRunOriginalGeneratedByteBoundaryRefusesBeforeInvoke\"]},{\"index\":5,\"label\":\"unit-spaceindex\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./pkg/lib/localstore/objectstore/spaceindex\",\"methods\":[\"TestPinkhaNativeMetadataHeadsAndAdmissionShareTheOriginalTransaction\",\"TestPinkhaTerminalAdmissionRequiresOriginalTombstoneAndPreservesDeletionAudit\",\"TestPinkhaCollectionBoundNeverSucceedsWithPrefix\"]},{\"index\":6,\"label\":\"unit-spaceloader\",\"kind\":\"unit\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./space/internal/components/spaceloader\",\"methods\":[\"TestPinkhaReadinessLoadedFenceDoesNotStartOrWait\",\"TestPinkhaReadinessLoadedFenceBusyAndRetirement\",\"TestPinkhaReadinessCloseDuringNativeLoading\"]},{\"index\":7,\"label\":\"compile-core-acceptance\",\"kind\":\"build\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./core\",\"binary\":\"core-acceptance.test\"},{\"index\":8,\"label\":\"compile-service-acceptance\",\"kind\":\"build\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt2/source/heart\",\"package\":\"./clientlibrary/service\",\"binary\":\"service-acceptance.test\"},{\"index\":9,\"label\":\"fullspace-prepare\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaTorahSpaceIndexActualNativeTransitions\"],\"binary\":\"core-acceptance.test\"},{\"index\":10,\"label\":\"fullspace-cold\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaTorahSpaceIndexActualColdProcess\"],\"binary\":\"core-acceptance.test\"},{\"index\":11,\"label\":\"fullspace-read-wire\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaTorahSpaceIndexActualGeneratedRPCAndByteColdSnapshot\"],\"binary\":\"service-acceptance.test\"},{\"index\":12,\"label\":\"fullspace-failed-index-wire\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaTorahCutoverGeneratedRPCAndByteRetainIndexFailure\"],\"binary\":\"service-acceptance.test\"},{\"index\":13,\"label\":\"native-run-prepare\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaNativeRunActualQueuedWriteActivationAndDrain\"],\"binary\":\"core-acceptance.test\"},{\"index\":14,\"label\":\"native-run-cold\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaNativeRunActualColdProcessRejectsPreviousBindings\"],\"binary\":\"core-acceptance.test\"},{\"index\":15,\"label\":\"native-run-byte-copy\",\"kind\":\"native\",\"cwd\":\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/source/heart\",\"methods\":[\"TestPinkhaNativeRunActualGeneratedBytesColdCopy\"],\"binary\":\"service-acceptance.test\"}]")

class PrivateCacheOwner:
    def __init__(self, origin_pin, failed_lower, tools, guard, keep):
        lifecycle_checkpoint()
        require(callable(guard) and callable(keep), 'original parent resource/source controls')
        self.guard, self.keep = guard, keep
        self.origin_pin = pin_part(origin_pin)
        require(self.origin_pin['path'] == str(PREP/'cache-origin-admission.json'),
                'one explicit separately qualified plain-copy admission receipt')
        read_control(self.origin_pin['path'], 32768, self.origin_pin)
        require(type(failed_lower) is dict and
                set(failed_lower) == {'receipt', 'manifest', 'root', 'rootOwner'},
                'closed separately qualified ordinary-copy lower and actual owner')
        lower_owner = failed_lower['rootOwner']
        require(failed_lower['root'] == FAILED_LOWER and
                type(lower_owner) is list and len(lower_owner) == 5 and
                all(type(value) is int and 0 <= value < 2**63 for value in lower_owner) and
                lower_owner[0] == 2049 and lower_owner[1] > 0 and
                lower_owner[2:] == [16832, 0, 0],
                'actual qualified destination identity distinct from the original failed upper')
        self.failed_lower = {key: pin_part(failed_lower[key]) for key in ('receipt', 'manifest')}
        self.failed_lower.update(root=FAILED_LOWER, rootOwner=list(lower_owner))
        self.roles = tuple((name, path, list(lower_owner) if path == FAILED_LOWER else list(expected), executable)
                           for name, path, expected, executable in ROLES)
        for key, path, maximum in (('receipt', FAILED_RECEIPT, 32768),
                                   ('manifest', FAILED_MANIFEST, 4*MIB)):
            item = self.failed_lower[key]
            require(item == failed_lower[key] and item['path'] == str(path),
                    'exact fixed ordinary-copy lower '+key)
            read_control(item['path'], maximum, item)
            self.keep(Path(item['path']), item['sha256'])
        self.tools = {name: pin_part(tools[name]) for name in
                      ('driver', 'python', 'unshare', 'unitShim', 'wrapperSource')}
        require(self.tools['driver']['path'] == GO and self.tools['driver']['sha256'] == GO_SHA and
                self.tools['unitShim']['path'] == str(UNIT) and self.tools['unitShim']['sha256'] == UNIT_SHA and
                self.tools['wrapperSource']['path'] == str(WRAPPER) and
                self.tools['wrapperSource']['sha256'] == WRAPPER_SHA,
                'same pinned driver and reviewed explicit wrapper/v2 shim')
        self.keep(Path(self.origin_pin['path']), self.origin_pin['sha256'])
        for row in self.tools.values():
            self.keep(Path(row['path']), row['sha256'])
        self.parent_mnt, self.parent_net = namespace('mnt'), namespace('net')
        self.directories = [ROOT, BUILD, ROOT/'cache-requests', ROOT/'cache-receipts',
                            BUILD/'cache-view', BUILD/'cache-upper', BUILD/'cache-work',
                            BUILD/'temporary', BUILD/'binaries']
        self.guard()
        for path in self.directories[2:7]:
            require(not os.path.lexists(path), 'fresh exclusive private-cache role')
            os.mkdir(path, 0o700)
            fd = os.open(path, DIR_FLAGS)
            try:
                os.fchown(fd, 0, 0)
                os.fchmod(fd, 0o700)
                os.fsync(fd)
            finally:
                os.close(fd)
            fsync_directory(path.parent)
        self.owners = {str(path): directory_identity(path) for path in self.directories}
        require(len({tuple(row[:2]) for row in self.owners.values()}) == len(self.directories) and
                all(row[0] == 2064 and row[3] == 0 and not (stat.S_IMODE(row[2]) & 0o077)
                    for row in self.owners.values()), 'distinct private current owned role identities')
        self.audit, self.next_index, self.active = [], 0, None
        self.check_parent()
        self.guard()

    def check_parent(self):
        lifecycle_checkpoint()
        require(namespace('mnt') == self.parent_mnt and namespace('net') == self.parent_net,
                'actual parent mount and network namespaces unchanged')
        for path, expected in self.owners.items():
            require(directory_identity(path) == expected, 'same exact owned cache role')
        rows = mount_rows()
        require(not any(row['mountPoint'] == str(root) or
                        row['mountPoint'].startswith(str(root)+'/')
                        for row in rows for root in (ROOT, BUILD)),
                'no child cache/source mount leaked into parent-owned roots')
        for _, path, expected, _ in self.roles:
            require(directory_identity(path) == expected and
                    not any(row['mountPoint'] == path or row['mountPoint'].startswith(path+'/')
                            for row in rows), 'same original unmounted source role in parent')
        fd = os.open(BUILD/'cache-view', DIR_FLAGS)
        try:
            with os.scandir(fd) as iterator:
                require(next(iterator, None) is None, 'unmounted underlying parent view remains empty')
        finally:
            os.close(fd)

    def prepare(self, label, argv, cwd, environment):
        lifecycle_checkpoint()
        require(self.active is None and self.next_index < len(COMMANDS) and
                len(self.audit) == self.next_index, 'one finite cache command at a time')
        command = COMMANDS[self.next_index]
        require(command['label'] == label and command['cwd'] == str(cwd),
                'exact original command order and source cwd')
        require(argv == logical_argv(command, self.tools), 'complete unchanged logical command selector and flags')
        require(type(argv) is list and all(type(x) is str for x in argv) and
                argv[0] == GO and sum(len(x) for x in argv) <= 16384,
                'bounded original logical Go command')
        require(type(environment) is dict and all(type(k) is str and type(v) is str
                for k, v in environment.items()) and len(environment) <= 256 and
                len(canonical(environment)) <= 128*1024 and
                all(k not in environment for k in POST_ENV_KEYS) and
                environment['GOCACHE'] == str(BUILD/'cache-view'),
                'exact parent environment before five explicit READY additions')
        self.guard()
        self.check_parent()
        name = '%02d-%s.json' % (command['index'], label)
        request_path, ready_path = ROOT/'cache-requests'/name, ROOT/'cache-receipts'/name
        require(not os.path.lexists(request_path) and not os.path.lexists(ready_path),
                'one immutable request and READY per exact command')
        before = allocated(ROOT)
        require(before+REQUEST_CAP+READY_CAP+65536 < EVIDENCE_CAP,
                'reserve complete request/READY/metadata inside original evidence budget')
        live_disks(REQUEST_CAP+READY_CAP+65536)
        previous = None
        if self.next_index:
            old = self.audit[-1]
            require(old['status'] == 'QUALIFIED_NORMAL_COMMAND_AND_CACHE_BOUNDARY',
                    'prior normal closure before upper reuse')
            previous = {key: old[key] for key in ('request', 'ready', 'result')}
        request = {'schema': 'pinkha-native97-private-cache-request-v1',
                   'commandIndex': command['index'], 'label': label,
                   'originalGoArgv': list(argv), 'cwd': str(cwd),
                   'cwdIdentity': directory_identity(cwd),
                   'environmentSHA256': hashlib.sha256(canonical(environment)).hexdigest(),
                   **self.tools, 'parentMountNamespace': self.parent_mnt,
                   'ownedDirectoryIdentities': self.owners, 'cacheOrigin': self.origin_pin,
                   'failedCacheLower': self.failed_lower,
                   'previous': previous,
                   'receipt': {'path': str(ready_path), 'schema': 'pinkha-native97-private-cache-ready-v1',
                               'maximumBytes': READY_CAP, 'postEnvironmentKeys': list(POST_ENV_KEYS)},
                   'reservation': {'requestBytes': REQUEST_CAP, 'receiptBytes': READY_CAP,
                                   'evidenceAllocatedBeforeRequestBytes': before,
                                   'evidenceCapBytes': EVIDENCE_CAP, 'buildCapBytes': BUILD_CAP,
                                   'sharedCacheGrowthCapBytes': SHARED_GROWTH_CAP,
                                   'rootLiveFloorBytes': ROOT_FLOOR,
                                   'developmentLiveFloorBytes': DEV_FLOOR}}
        request_pin = write_exclusive(request_path, canonical(request), REQUEST_CAP)
        self.keep(request_path, request_pin['sha256'])
        wrapped = [self.tools['python']['path'], '-I', '-B', str(WRAPPER),
                   str(request_path), str(ready_path)]
        record = {'status': 'PENDING_ACTUAL_COMMAND_AND_CACHE_BOUNDARY',
                  'commandIndex': command['index'], 'label': label,
                  'originalGoArgv': list(argv), 'actualWrapperArgv': wrapped,
                  'request': request_pin, 'readyPath': str(ready_path)}
        self.audit.append(record)
        self.active = {'command': command, 'request': request, 'record': record,
                       'environment': dict(environment)}
        self.guard()
        return wrapped


    def finish(self, label, row):
        lifecycle_checkpoint()
        require(self.active is not None and self.active['command']['label'] == label and
                normally_closed(row), 'actual normal f9 closure precedes cache admission')
        command, request, record = (self.active[k] for k in ('command', 'request', 'record'))
        environment = self.active['environment']
        require(row['argv'] == record['actualWrapperArgv'] and row['cwd'] == command['cwd'] and
                type(row['pid']) is int and row['pid'] > 1 and row['pgid'] == row['pid'],
                'same exact actual f9 wrapper command and group')
        raw_request, request_observed = read_control(record['request']['path'], REQUEST_CAP, record['request'])
        require(parse(raw_request) == request, 'immutable original request body unchanged')
        raw_ready, ready_pin = read_control(record['readyPath'], READY_CAP)
        ready = parse(raw_ready)
        require(ready['schema'] == 'pinkha-native97-private-cache-ready-v1' and
                ready['status'] == 'READY_PRIVATE_READONLY_CACHE_BEFORE_GO_EXEC_NOT_NATIVE_ACCEPTANCE' and
                ready['stage'] == 'verified-before-ready' and
                ready['commandIndex'] == command['index'] and ready['label'] == label and
                ready['root'] == str(ROOT) and ready['buildRoot'] == str(BUILD) and
                ready['cwd'] == command['cwd'] and ready['cwdIdentity'] == request['cwdIdentity'] and
                ready['originalGoArgv'] == request['originalGoArgv'] and
                ready['request'] == request_observed and ready['receiptPath'] == record['readyPath'] and
                type(ready['execCountAtReceipt']) is int and ready['execCountAtReceipt'] == 0,
                'complete matching pre-exec READY/request/current command')
        owner = ready['selfOwner']
        require(type(owner) is dict and set(owner) == {'pid', 'pgid', 'sid', 'startTicks'} and
                all(type(value) is int and value > 0 for value in owner.values()) and
                owner['pid'] == owner['pgid'] == owner['sid'] == row['pid'],
                'same actual owned f9 child in pre-exec record')
        require(ready['originalNamespace'] == self.parent_mnt and
                ready['originalNetNamespace'] == self.parent_net and
                ready['isolatedNamespace'] != self.parent_mnt and
                set(ready['isolatedNamespace']) == {'device', 'inode'} and
                all(type(v) is int and v > 0 for v in ready['isolatedNamespace'].values()),
                'child-only mount namespace and original network identity')
        require(ready['ownedDirectoryIdentities'] == self.owners and
                ready['parentQualifiedCacheOriginReceipt'] == self.origin_pin and
                ready['parentQualifiedFailedCacheLower'] == self.failed_lower == request['failedCacheLower'] and
                ready['parentReservation'] == request['reservation'] and
                ready['environmentBeforePostReceiptAdditionsSHA256'] == request['environmentSHA256'] and
                ready['requiredEnvironment'] ==
                    {key: environment[key] for key in public_environment_keys(command)} and
                ready['postReceiptEnvironmentKeys'] == list(POST_ENV_KEYS),
                'same original environment, explicit origin and unchanged resource reservation')
        tool_after = {}
        for name, expected in self.tools.items():
            before_tool = ready[name]['metadata']
            after_tool = metadata(Path(expected['path']).lstat())
            require(pin_part(ready[name]) == expected and set(before_tool) == set(after_tool) and
                    all(before_tool[key] == after_tool[key] for key in before_tool
                        if key != 'atimeNS') and
                    (name != 'driver' or before_tool == after_tool),
                    'same exact tool bytes and non-access metadata; Go remains NOATIME: '+name)
            self.keep(Path(expected['path']), expected['sha256'])
            tool_after[name] = {'before': before_tool, 'after': after_tool,
                               'onlyPossibleMetadataDifference': 'atimeNS',
                               'readerOrExecAttributionClaim': False}
        require(ready['offlineHelper']['path'] == OFFLINE and
                ready['offlineHelper']['sha256'] == OFFLINE_SHA,
                'unchanged original network-isolation helper')
        self.keep(Path(OFFLINE), OFFLINE_SHA)
        flags = ('namespaceChangedBeforeMount', 'propagationMadePrivateRecursively',
                 'canonicalModulePathPreserved', 'canonicalGoRootPathPreserved',
                 'sharedT2CacheReadOnly', 'sourceRootMetadataUnchangedBeforeExec',
                 'upperReuseRequiresImmediatePriorPositiveGroupClosure',
                 'originalSourceDescriptorsClosedBeforeExec', 'noChildBeforeSoleExec',
                 'noCleanupDeletionOrFallback', 'parentMustPostReadbackRecountAndVerifyInputsAfterPositiveGroupClosure',
                 'plainCopiesAreNewOriginsNotRestoredOverlayHandles', 'plainCopyContentAdmissionOwnedByParent',
                 'failedCacheLowerIsReadOnlyNotMutableResume', 'failedCacheContentAdmissionOwnedByParent')
        require(all(ready[key] is True for key in flags), 'all exact private-cache boundary flags')
        false_flags = ('goBuildExecutionClaim', 'testExecutionClaim', 'nativeAcceptanceClaim',
                       'generalFilesystemSandboxClaim', 'cacheHitOrBuildFitClaim',
                       'wholeSharedCacheContentClaim', 'parentNamespaceUnchangedClaim',
                       'plainCopyContentHashesReexecutedByWrapper', 'originalCopyXattrsAppliedByThisWrapper',
                        'failedNative10AcceptanceClaim', 'failedCacheContentHashesReexecutedByWrapper')
        require(all(ready[key] is False for key in false_flags), 'no unsupported READY acceptance claims')
        require(ready['wrapperDeadlineSeconds'] == 10.0 and ready['receiptMaximumBytes'] == READY_CAP and
                type(ready['wrapperElapsedSecondsBeforeReceipt']) in (int, float) and
                0 <= ready['wrapperElapsedSecondsBeforeReceipt'] < 10 and
                ready['privateUpperChargedToUnchangedBuildCapBytes'] == BUILD_CAP and
                ready['sharedCacheGrowthCapUnchangedBytes'] == SHARED_GROWTH_CAP and
                ready['lowerPrecedence'] == list(LOWER_PATHS) and
                ready['firstCommandUpperAndWorkEmpty'] is (command['index'] == 0),
                'unchanged exact cache policy, bounds and ordered source roles')
        parent_rows = mount_rows()
        sources = ready['verifiedReadOnlySources']
        require(set(sources) == {r[0] for r in self.roles}, 'all and only seven read-only roles')
        for name, path, expected, executable in self.roles:
            source = sources[name]
            before, after, mount = source['before'], source['after'], source['mount']
            options = {'ro', 'nosuid', 'nodev', 'noatime'} | (set() if executable else {'noexec'})
            identity = [before[key] for key in ('device', 'inode', 'mode', 'uid', 'gid')]
            current_mount = parent_source_mount(path, parent_rows)
            require(source['path'] == path and source['expectedIdentity'] == expected == identity and
                    source['stReadonly'] is True and source['executable'] is executable and
                    before == after == metadata(Path(path).lstat()) and
                    set(source['requiredOptions']) == options and
                    mount['mountPoint'] == path and options.issubset(set(mount['options'])) and
                    'rw' not in mount['options'] and (not executable or 'noexec' not in mount['options']) and
                    mount['majorMinor'] == current_mount['majorMinor'] and
                    mount['fileSystemType'] == current_mount['fileSystemType'] and
                    mount['root'] == expected_bind_root(path, current_mount) and private_mount(mount),
                    'actual exact read-only source view and unchanged original: '+name)

        overlay = ready['verifiedCacheOverlay']
        mount, view = overlay['mount'], overlay['view']
        wanted_options = 'lowerdir='+':'.join(LOWER_PATHS)+',upperdir='+str(BUILD/'cache-upper')+\
                         ',workdir='+str(BUILD/'cache-work')+',index=off,metacopy=off,redirect_dir=nofollow'
        flags = {'rw', 'nosuid', 'nodev', 'noexec', 'noatime'}
        require(overlay['stReadonly'] is False and overlay['lowers'] == list(LOWER_PATHS) and
                overlay['upper'] == str(BUILD/'cache-upper') and
                overlay['work'] == str(BUILD/'cache-work') and
                overlay['requestedOptions'] == wanted_options and
                set(overlay['requiredMountOptions']) == flags and
                mount['mountPoint'] == str(BUILD/'cache-view') and
                mount['root'] == '/' and mount['fileSystemType'] == mount['mountSource'] == 'overlay' and
                flags.issubset(set(mount['options'])) and 'ro' not in mount['options'] and
                private_mount(mount) and stat.S_ISDIR(view['mode']) and view['uid'] == 0 and
                not (stat.S_IMODE(view['mode']) & 0o077) and
                mount['majorMinor'] == '%d:%d' % (os.major(view['device']), os.minor(view['device'])),
                'actual private owned overlay and original ordered lower roles')
        super_options = {}
        for item in mount['superOptions']:
            if '=' in item:
                key, value = item.split('=', 1)
                require(key not in super_options, 'unique recorded overlay option')
                super_options[key] = value
        require(super_options.get('lowerdir') == ':'.join(LOWER_PATHS) and
                super_options.get('upperdir') == str(BUILD/'cache-upper') and
                super_options.get('workdir') == str(BUILD/'cache-work') and
                all(key not in super_options or super_options[key] == value for key, value in
                    [('index', 'off'), ('metacopy', 'off'), ('redirect_dir', 'nofollow')]),
                'exact source/output mount options without contradictory kernel policy')
        previous = ready['previousNormalClosedCommand']
        require(previous['previousOwnedGroupProbed'] is False and
                previous['firstCommand'] is (command['index'] == 0), 'no historical process probe')
        if command['index']:
            require(previous['previousCommandIndex'] == command['index']-1 and
                    previous['previousLabel'] == COMMANDS[command['index']-1]['label'] and
                    previous['normalPositiveAbsenceFromQualifiedF9Result'] is True and
                    all(pin_part(previous['inputs'][key]) == request['previous'][key]
                        for key in ('request', 'ready', 'result')),
                    'immediate original positively closed predecessor before cache reuse')
        stdio = ready['standardDescriptors']
        log_path = ROOT/'commands'/label/'original.log'
        log_info = log_path.lstat()
        require(stdio['stdin'] == 'DEVNULL' and stdio['stdoutAndStderr'] == str(log_path) and
                stdio['additionalOriginalInputDescriptorsTransferred'] is False and
                (stdio['logDevice'], stdio['logInode']) == (log_info.st_dev, log_info.st_ino),
                'same original owned regular command log')
        raw_started, started_pin = read_control(ROOT/'commands'/label/'started.json', 65536)
        started = parse(raw_started)
        require(started['argv'] == record['actualWrapperArgv'] and
                started['cwd'] == command['cwd'] and started['pid'] == row['pid'],
                'exact original actual f9 started journal')
        raw_result, result_pin = read_control(ROOT/'commands'/label/'result.json', 65536)
        require(parse(raw_result) == row, 'exact complete actual f9 terminal row')
        self.check_parent()
        self.guard()
        for pin in (ready_pin, started_pin, result_pin):
            self.keep(Path(pin['path']), pin['sha256'])
        record.update({'status': 'QUALIFIED_NORMAL_COMMAND_AND_CACHE_BOUNDARY',
                       'ready': pin_part(ready_pin), 'result': pin_part(result_pin),
                       'started': pin_part(started_pin), 'readyMetadata': ready_pin['metadata'],
                       'readyOwner': owner, 'isolatedNamespace': ready['isolatedNamespace'],
                       'originalNamespace': ready['originalNamespace'],
                       'originalNetNamespace': ready['originalNetNamespace'],
                       'readyRequest': ready['request'], 'readyWrapperSource': ready['wrapperSource'],
                       'readyDriver': ready['driver'], 'toolMetadataClosure': tool_after,
                       'actualParentNamespacesUnchanged': True,
                       'actualParentCacheViewUnmounted': True,
                       'allDeclaredReadOnlyRolesJoined': True,
                       'actualCompleteOwnedGroupNormallyAbsent': True,
                       'nativeAcceptanceFromReadyAlone': False})
        self.active = None
        self.next_index += 1
        return record

    def qualify_unit(self, execution, label):
        lifecycle_checkpoint()
        require(self.next_index > 0 and self.active is None, 'closed current cache unit command')
        record = self.audit[-1]
        require(record['label'] == label and label.startswith('unit-') and
                execution['protocol'] == 'pinkha-go-temporary-unit-exec-private-cache-v2' and
                execution['shimSHA256'] == UNIT_SHA, 'only explicit new v2 unit proof')
        proof = execution['privateCacheOwnerAttestation']
        require(proof['schema'] == 'pinkha-current-cache-wrapped-go-unit-owner-v2' and
                proof['request'] == record['readyRequest'] and
                pin_part(proof['readyReceipt']) == record['ready'] and
                proof['readyReceipt']['metadata'] == record['readyMetadata'] and
                proof['wrapperSource'] == record['readyWrapperSource'] and
                proof['unitShim'] == self.tools['unitShim'] and
                proof['failedCacheLower'] == self.failed_lower and
                proof['originalGoArgv'] == record['originalGoArgv'] and
                proof['actualStartedArgv'] == record['actualWrapperArgv'] and
                proof['ownerJournalSHA256'] == record['started']['sha256'] and
                proof['wrapperOwnerBeforeExec'] == record['readyOwner'] and
                pin_part(proof['liveGoExecutable']) == self.tools['driver'] and
                proof['liveGoExecutable']['metadata'] == record['readyDriver']['metadata'] and
                proof['liveGoExecutable']['sameLiveOwnerExecutable'] is True and
                proof['isolatedMountNamespace'] == record['isolatedNamespace'] and
                proof['originalNetworkNamespace'] == record['originalNetNamespace'] and
                proof['logicalCommandAndActualLiveOwnerJoined'] is True and
                proof['historicalProcessProbes'] == 0 and
                proof['historicalV1EvidenceReinterpreted'] is False,
                'whole actual v2 live owner/driver/namespace/request/READY admission')
        require({key: execution['owner'][key] for key in ('pid', 'pgid', 'sid', 'startTicks')} ==
                record['readyOwner'], 'same original owner in preserved temporary-binary proof')
        record['unitV2OwnerAndNamespaceJoined'] = True

    def verify_final(self):
        lifecycle_checkpoint()
        require(self.next_index == len(self.audit) == len(COMMANDS) == 16 and self.active is None and
                all(row['status'] == 'QUALIFIED_NORMAL_COMMAND_AND_CACHE_BOUNDARY'
                    for row in self.audit) and
                all(row.get('unitV2OwnerAndNamespaceJoined') is True for row in self.audit[:7]),
                'all sixteen actual cache boundaries and seven explicit v2 unit owners')
        for row in self.audit:
            for key in ('request', 'ready', 'result', 'started'):
                read_control(row[key]['path'], READY_CAP, row[key])
        self.check_parent()
        self.guard(final=True)
        return {'commands': 16, 'unitV2Owners': 7, 'actualParentNamespacesUnchanged': True,
                'cacheHitsOrBuildFitClaimed': False, 'testOrNativeAcceptanceFromReadyOnly': False}
