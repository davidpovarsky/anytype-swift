#!/usr/bin/env python3
"""Attest one Go-owned temporary test executable, then enter the pinned namespace runner.

The unchanged f9de supervisor owns the Go leader and this complete descendant
group. This shim creates no subprocess, probes no historical process, and sends
no signal. It deliberately keeps the attested executable descriptor across the
two exec calls so the original namespace runner executes that same open file.
"""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import time


def require(value, message):
    if not value:
        raise RuntimeError(message)


def physical(path, directory=False):
    require(path.is_absolute() and path.resolve() == path and not path.is_symlink(), "physical owned path required")
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode), "unexpected owned path kind")
    return info


def bounded_bytes(path, maximum):
    before = physical(path)
    require(before.st_size <= maximum, "bounded public input")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC)
    try:
        data = bytearray()
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            data.extend(chunk)
            require(len(data) <= maximum, "bounded public input")
        require(os.fstat(fd) == before == path.lstat(), "public input changed")
        return bytes(data)
    finally:
        os.close(fd)


def proc(pid):
    raw = (Path('/proc') / str(pid) / 'stat').read_bytes()
    require(len(raw) <= 16384, "bounded live process identity")
    tail = raw[raw.rfind(b')')+2:].split()
    require(len(tail) >= 20, "complete live process identity")
    return {'pid': pid, 'ppid': int(tail[1]), 'pgid': int(tail[2]),
            'sid': int(tail[3]), 'startTicks': int(tail[19])}



CACHE_PREP = Path('/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1')
CACHE_ROOT = Path('/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt11')
CACHE_BUILD = Path('/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt11-20261127')
CACHE_GO = '/mnt/development/toolchains/go1.27.4/go/bin/go'
CACHE_GO_SHA = '59c65090beeda377c09007eb8fae1c6aadf0a7b551e65ee13d461092d29e8005'
CACHE_PHASES = ('unit-application', 'unit-clipboard', 'unit-core', 'unit-indexer',
                'unit-service', 'unit-spaceindex', 'unit-spaceloader')
POST_ENV_KEYS = ('PINKHA_GO_CACHE_REQUEST', 'PINKHA_GO_CACHE_REQUEST_SHA256',
                 'PINKHA_GO_CACHE_READY_RECEIPT', 'PINKHA_GO_CACHE_READY_BYTES',
                 'PINKHA_GO_CACHE_READY_SHA256')


def exact_metadata(info):
    return {'device': info.st_dev, 'inode': info.st_ino, 'mode': info.st_mode,
            'uid': info.st_uid, 'gid': info.st_gid, 'nlink': info.st_nlink,
            'size': info.st_size, 'blocks': info.st_blocks,
            'atimeNS': info.st_atime_ns, 'mtimeNS': info.st_mtime_ns,
            'ctimeNS': info.st_ctime_ns}


def strict_json(raw):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            require(key not in value, 'duplicate current cache control member')
            value[key] = item
        return value
    def reject(value):
        raise ValueError('non-finite current cache control '+value)
    return json.loads(raw.decode('utf-8', 'strict'), object_pairs_hook=unique,
                      parse_constant=reject)


def pin_fields(value):
    require(type(value) is dict and all(key in value for key in ('path', 'bytes', 'sha256')),
            'complete current cache file pin')
    pin = {key: value[key] for key in ('path', 'bytes', 'sha256')}
    require(type(pin['path']) is str and Path(pin['path']).is_absolute() and
            type(pin['bytes']) is int and 0 < pin['bytes'] <= 256*1024**2 and
            type(pin['sha256']) is str and len(pin['sha256']) == 64 and
            all(ch in '0123456789abcdef' for ch in pin['sha256']),
            'bounded exact current cache file pin')
    return pin


def control_bytes(path, maximum, private=False):
    info = physical(path)
    require(info.st_nlink == 1 and not (stat.S_IMODE(info.st_mode) & 0o022),
            'independent nonwritable current cache control')
    if private:
        require(info.st_uid == 0 and stat.S_IMODE(info.st_mode) == 0o600,
                'private parent-owned current cache control')
    before = exact_metadata(info)
    raw = bounded_bytes(path, maximum)
    require(exact_metadata(path.lstat()) == before, 'all current control metadata unchanged')
    return raw, {'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
                 'metadata': before}


def process_bytes(pid, name, maximum):
    require(name in ('cmdline',), 'one bounded current-process byte field')
    fd = os.open('/proc/'+str(pid)+'/'+name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        result = bytearray()
        while len(result) <= maximum:
            part = os.read(fd, min(4096, maximum+1-len(result)))
            if not part:
                break
            result.extend(part)
            require(len(result) <= maximum, 'bounded live owner command line')
        return bytes(result)
    finally:
        os.close(fd)


def current_namespace(pid, name):
    require(name in ('mnt', 'net'), 'one current namespace role')
    fd = os.open('/proc/'+str(pid)+'/ns/'+name, os.O_RDONLY | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        return {'device': info.st_dev, 'inode': info.st_ino}
    finally:
        os.close(fd)


def live_go_pin(owner, expected, ready_driver):
    require(expected == pin_fields(expected) and expected['path'] == CACHE_GO and
            expected['sha256'] == CACHE_GO_SHA and pin_fields(ready_driver) == expected,
            'original exact parent/wrapper Go driver')
    path = Path(expected['path'])
    named_before = physical(path)
    require(named_before.st_nlink == 1 and named_before.st_mode & 0o111 and
            named_before.st_size == expected['bytes'] and
            not (stat.S_IMODE(named_before.st_mode) & 0o6022),
            'exact ordinary non-setid nonwritable live Go ELF')
    before = exact_metadata(named_before)
    require(before == ready_driver['metadata'], 'complete original read-only driver metadata')
    link = '/proc/'+str(owner)+'/exe'
    require(os.readlink(link) == str(path) and exact_metadata(os.stat(link)) == before,
            'the still-live owner executes that exact Go inode')
    # This deliberate procfs magic-link follow is restricted to the still-live
    # proved ancestor; ordinary input paths remain nofollow and physical.
    fd = os.open(link, os.O_RDONLY | os.O_CLOEXEC | os.O_NOATIME)
    try:
        require(exact_metadata(os.fstat(fd)) == before, 'same live executable descriptor')
        digest = hashlib.sha256()
        count = 0
        magic = b''
        while count <= expected['bytes']:
            part = os.read(fd, min(65536, expected['bytes']+1-count))
            if not part:
                break
            if not magic:
                magic = part[:4]
            count += len(part)
            require(count <= expected['bytes'], 'bounded whole actual Go executable')
            digest.update(part)
        require(magic == b'\x7fELF' and count == expected['bytes'] and
                digest.hexdigest() == expected['sha256'] and
                exact_metadata(os.fstat(fd)) == before ==
                    exact_metadata(path.lstat()) == exact_metadata(os.stat(link)) and
                os.readlink(link) == str(path),
                'whole current Go executable hash and all metadata remain exact')
    finally:
        os.close(fd)
    return {**expected, 'metadata': before, 'sameLiveOwnerExecutable': True}


def cache_owner_admission(started, started_raw, owner_identity, own_bytes, phase, expected_cwd):
    require(phase in CACHE_PHASES, 'only seven new private-cache unit groups')
    index = CACHE_PHASES.index(phase)
    name = '%02d-%s.json' % (index, phase)
    request_path = CACHE_ROOT/'cache-requests'/name
    ready_path = CACHE_ROOT/'cache-receipts'/name
    wrapper_path = CACHE_PREP/'readonly_go_cache_native11.py'
    require(os.environ['PINKHA_GO_CACHE_REQUEST'] == str(request_path) and
            os.environ['PINKHA_GO_CACHE_READY_RECEIPT'] == str(ready_path),
            'fixed parent-owned request and READY locators')
    request_raw, request_pin = control_bytes(request_path, 65536, True)
    require(request_pin['sha256'] == os.environ['PINKHA_GO_CACHE_REQUEST_SHA256'],
            'post-wrapper exact request digest')
    request = strict_json(request_raw)
    require(type(request) is dict and set(request) == {
        'schema', 'commandIndex', 'label', 'originalGoArgv', 'cwd', 'cwdIdentity',
        'environmentSHA256', 'driver', 'python', 'unshare', 'unitShim',
        'wrapperSource', 'parentMountNamespace', 'ownedDirectoryIdentities',
        'cacheOrigin', 'failedCacheLower', 'previous', 'receipt', 'reservation'} and
        request['schema'] == 'pinkha-native97-private-cache-request-v1' and
        type(request['commandIndex']) is int and request['commandIndex'] == index and
        request['label'] == phase and request['cwd'] == expected_cwd,
        'closed current wrapper request schema and exact phase')
    failed_lower = request['failedCacheLower']
    require(type(failed_lower) is dict and
            set(failed_lower) == {'receipt', 'manifest', 'root', 'rootOwner'},
            'closed independently admitted ordinary-copy lower and actual owner')
    lower_owner = failed_lower['rootOwner']
    require(failed_lower['root'] == '/var/lib/pinkha-e-failed-native10-plain-copy-20261129-attempt1' and
            type(lower_owner) is list and len(lower_owner) == 5 and
            all(type(value) is int and 0 <= value < 2**63 for value in lower_owner) and
            lower_owner[0] == 2049 and lower_owner[1] > 0 and
            lower_owner[2:] == [16832, 0, 0],
            'complete qualified destination owner, never the old upper inode')
    for key, basename, maximum in (
            ('receipt', 'failed-native10-plain-lower-admission.json', 32768),
            ('manifest', 'failed-native10-plain-lower-manifest.json', 4*1024**2)):
        item = failed_lower[key]
        require(item == pin_fields(item) and item['path'] == str(CACHE_PREP/basename) and
                item['bytes'] <= maximum, 'fixed exact ordinary-copy lower '+key)
    own_pin = {'path': str(CACHE_PREP/'go_unit_exec_cache_native11_v2.py'),
               'bytes': len(own_bytes), 'sha256': hashlib.sha256(own_bytes).hexdigest()}
    require(str(Path(__file__)) == own_pin['path'] and request['unitShim'] == own_pin,
            'explicit current v2 shim source is exactly parent-admitted')
    require(request['driver'] == pin_fields(request['driver']) and
            request['driver']['path'] == CACHE_GO == os.environ['PINKHA_UNIT_GO'] and
            request['python'] == pin_fields(request['python']) and
            request['python']['path'] == sys.executable == os.environ['PINKHA_NATIVE_RUN_PYTHON'] and
            request['unshare'] == pin_fields(request['unshare']) and
            request['unshare']['path'] == os.environ['PINKHA_NATIVE_RUN_UNSHARE'],
            'original declared tools without substituted launcher')
    expected_started = [request['python']['path'], '-I', '-B', str(wrapper_path),
                        str(request_path), str(ready_path)]
    require(started['argv'] == expected_started and started['cwd'] == expected_cwd and
            started['pid'] == owner_identity['pid'],
            'exact six-argument original f9 wrapper journal')
    argv = request['originalGoArgv']
    selector = os.environ['PINKHA_UNIT_TEST_SELECTOR']
    package_cwd = Path(os.environ['PINKHA_UNIT_PACKAGE_CWD'])
    package = './'+package_cwd.relative_to(Path(expected_cwd)).as_posix()
    wanted = [CACHE_GO, 'test', '-json', '-count=1', '-timeout=540s',
              '-run='+selector, '-vet=off', '-mod=readonly', '-p', '1', '-tags=',
              '-overlay='+str(CACHE_ROOT/'source-overlay.json'),
              '-exec='+request['python']['path']+' -B '+own_pin['path'], package]
    require(argv == wanted and all(type(arg) is str for arg in argv) and
            sum(len(arg) for arg in argv) <= 16384,
            'complete original uncached unit Go argv with only the explicit v2 shim')
    ready_raw, ready_pin = control_bytes(ready_path, 65536, True)
    count = os.environ['PINKHA_GO_CACHE_READY_BYTES']
    require(count.isdecimal() and 1 <= int(count) <= 65536 and
            int(count) == ready_pin['bytes'] and
            ready_pin['sha256'] == os.environ['PINKHA_GO_CACHE_READY_SHA256'],
            'exact whole READY byte count and digest exported by wrapper')
    ready = strict_json(ready_raw)
    require(ready['schema'] == 'pinkha-native97-private-cache-ready-v1' and
            ready['status'] == 'READY_PRIVATE_READONLY_CACHE_BEFORE_GO_EXEC_NOT_NATIVE_ACCEPTANCE' and
            type(ready['execCountAtReceipt']) is int and ready['execCountAtReceipt'] == 0 and
            ready['commandIndex'] == index and ready['label'] == phase and
            ready['root'] == str(CACHE_ROOT) and ready['buildRoot'] == str(CACHE_BUILD) and
            ready['cwd'] == expected_cwd and ready['originalGoArgv'] == argv and
            ready['request'] == request_pin and ready['receiptPath'] == str(ready_path) and
            ready['parentQualifiedFailedCacheLower'] == failed_lower,
            'exact current preexec READY and original request join')
    require(request['receipt'] == {
        'path': str(ready_path), 'schema': 'pinkha-native97-private-cache-ready-v1',
        'maximumBytes': 65536, 'postEnvironmentKeys': list(POST_ENV_KEYS)} and
        ready['postReceiptEnvironmentKeys'] == list(POST_ENV_KEYS) and
        ready['environmentBeforePostReceiptAdditionsSHA256'] == request['environmentSHA256'],
        'non-circular exact wrapper environment handoff')
    for key in ('driver', 'python', 'unshare', 'unitShim', 'wrapperSource'):
        require(pin_fields(ready[key]) == request[key], 'READY exact declared '+key)
    wrapper_raw, wrapper_pin = control_bytes(wrapper_path, 98304)
    require(pin_fields(wrapper_pin) == request['wrapperSource'] and
            wrapper_pin == ready['wrapperSource'], 'whole wrapper source and all metadata unchanged')
    wanted_owner = {key: owner_identity[key] for key in ('pid', 'pgid', 'sid', 'startTicks')}
    require(ready['selfOwner'] == wanted_owner and
            ready['originalNamespace'] == request['parentMountNamespace'] and
            ready['isolatedNamespace'] != ready['originalNamespace'] and
            current_namespace(owner_identity['pid'], 'mnt') ==
                current_namespace(os.getpid(), 'mnt') == ready['isolatedNamespace'] and
            current_namespace(owner_identity['pid'], 'net') ==
                current_namespace(os.getpid(), 'net') == ready['originalNetNamespace'] and
            os.environ['PINKHA_CUTOVER_PARENT_NET_NAMESPACE'] ==
                'net:[%d]' % ready['originalNetNamespace']['inode'],
            'same proved live Go leader and inherited private mount/original network namespaces')
    for key in ('sharedT2CacheReadOnly', 'namespaceChangedBeforeMount',
                'propagationMadePrivateRecursively', 'noChildBeforeSoleExec',
                'originalSourceDescriptorsClosedBeforeExec',
                'plainCopiesAreNewOriginsNotRestoredOverlayHandles',
                'failedCacheLowerIsReadOnlyNotMutableResume', 'failedCacheContentAdmissionOwnedByParent'):
        require(ready[key] is True, 'required original READY boundary '+key)
    for key in ('goBuildExecutionClaim', 'testExecutionClaim', 'nativeAcceptanceClaim',
                'cacheHitOrBuildFitClaim', 'wholeSharedCacheContentClaim',
                'failedNative10AcceptanceClaim', 'failedCacheContentHashesReexecutedByWrapper'):
        require(ready[key] is False, 'READY is not execution or acceptance '+key)
    require(process_bytes(owner_identity['pid'], 'cmdline', 32768) ==
                b'\0'.join(arg.encode('utf-8') for arg in argv)+b'\0',
            'currently live owner command line is the exact original Go test')
    driver = live_go_pin(owner_identity['pid'], request['driver'], ready['driver'])
    require(proc(owner_identity['pid']) == owner_identity,
            'same original owner identity after all wrapper/driver joins')
    return {'schema': 'pinkha-current-cache-wrapped-go-unit-owner-v2',
            'request': request_pin, 'readyReceipt': ready_pin, 'failedCacheLower': failed_lower,
            'wrapperSource': wrapper_pin, 'unitShim': own_pin,
            'originalGoArgv': argv, 'actualStartedArgv': expected_started,
            'ownerJournalSHA256': hashlib.sha256(started_raw).hexdigest(),
            'wrapperOwnerBeforeExec': wanted_owner, 'liveGoExecutable': driver,
            'isolatedMountNamespace': ready['isolatedNamespace'],
            'originalNetworkNamespace': ready['originalNetNamespace'],
            'logicalCommandAndActualLiveOwnerJoined': True,
            'historicalProcessProbes': 0, 'historicalV1EvidenceReinterpreted': False}


def recheck_cache_owner(attestation, owner_identity):
    for key in ('request', 'readyReceipt', 'wrapperSource'):
        row = attestation[key]
        require(exact_metadata(physical(Path(row['path']))) == row['metadata'],
                'all fixed cache control metadata retained before test exec')
    driver = attestation['liveGoExecutable']
    require(exact_metadata(physical(Path(driver['path']))) == driver['metadata'] and
            os.readlink('/proc/'+str(owner_identity['pid'])+'/exe') == driver['path'] and
            exact_metadata(os.stat('/proc/'+str(owner_identity['pid'])+'/exe')) == driver['metadata'],
            'same live exact Go executable before test exec')
    require(process_bytes(owner_identity['pid'], 'cmdline', 32768) ==
                b'\0'.join(arg.encode('utf-8') for arg in attestation['originalGoArgv'])+b'\0' and
            current_namespace(owner_identity['pid'], 'mnt') ==
                current_namespace(os.getpid(), 'mnt') == attestation['isolatedMountNamespace'] and
            current_namespace(owner_identity['pid'], 'net') ==
                current_namespace(os.getpid(), 'net') == attestation['originalNetworkNamespace'],
            'live exact logical command and namespace join remain unchanged')


def main():
    if sys.flags.optimize:
        raise RuntimeError("qualification guards must remain enabled")
    require(os.geteuid() == 0 and os.uname().nodename == 'torah-social', "authorized Oracle host")
    own = Path(__file__)
    own_bytes = bounded_bytes(own, 32768)
    require(hashlib.sha256(own_bytes).hexdigest() == os.environ['PINKHA_UNIT_EXEC_SHA256'], "pinned shim source")
    require(len(sys.argv) >= 2, "one Go temporary executable required")
    build = Path(os.environ['PINKHA_UNIT_BUILD_ROOT'])
    receipt_root = Path(os.environ['PINKHA_UNIT_RECEIPT_ROOT'])
    started_path = Path(os.environ['PINKHA_UNIT_OWNER_RECORD'])
    expected_cwd = os.environ['PINKHA_UNIT_BUILD_CWD']
    phase = os.environ['PINKHA_CUTOVER_CRASH_PHASE']
    require(phase in ['unit-anystorage', 'unit-application', 'unit-clipboard', 'unit-core',
                      'unit-indexer', 'unit-service', 'unit-spaceindex', 'unit-spaceloader'], "fixed unit phase")
    physical(build, True)
    physical(receipt_root, True)
    require(started_path.parent.name == phase and started_path.name == 'started.json', "exact owned command journal")
    actual_cwd = Path.cwd()
    physical(actual_cwd, True)
    require(str(actual_cwd) == os.environ['PINKHA_UNIT_PACKAGE_CWD'], "original Go per-package test directory")
    # f9de retains its Go child unreaped throughout this execution. A still-live
    # ancestor in this same group/session proves the journal PID is not reused.
    started_raw = bounded_bytes(started_path, 65536)
    started = strict_json(started_raw)
    owner = started['pid']
    require(type(owner) is int and owner > 1 and started['cwd'] == expected_cwd,
            "original owned current wrapper command")
    owner_identity = proc(owner)
    require(owner_identity['pgid'] == owner_identity['sid'] == owner, "live Go leader owns this session")
    self_identity = proc(os.getpid())
    require(self_identity['pgid'] == self_identity['sid'] == owner and
            self_identity['startTicks'] >= owner_identity['startTicks'], "same live owned command group")
    cursor, ancestors = self_identity, []
    for _ in range(32):
        ancestors.append(cursor['pid'])
        if cursor['pid'] == owner:
            break
        require(cursor['ppid'] > 1, "Go owner must remain a live ancestor")
        cursor = proc(cursor['ppid'])
    require(ancestors[-1] == owner and proc(owner) == owner_identity, "stable live owner ancestry")
    require(build == CACHE_BUILD and receipt_root == CACHE_ROOT/'private/unit-executions' and
            started_path == CACHE_ROOT/'commands'/phase/'started.json',
            'exact fresh Native10 owned roots and journal')
    cache_attestation = cache_owner_admission(started, started_raw, owner_identity,
                                              own_bytes, phase, expected_cwd)
    binary = Path(sys.argv[1])
    info = physical(binary)
    require(binary.is_relative_to(build/'temporary') and binary.name.endswith('.test') and
            info.st_uid == os.geteuid() and info.st_mode & 0o111 and 0 < info.st_size <= 256*1024**2,
            "bounded Go-owned temporary test executable")
    selector = os.environ['PINKHA_UNIT_TEST_SELECTOR']
    require(not any(arg.startswith('--') for arg in sys.argv[2:]), "only original Go single-dash test arguments")
    selection = {key: [arg for arg in sys.argv[2:] if arg.split('=', 1)[0] == key]
                 for key in ['-test.run', '-test.count', '-test.timeout']}
    require(selection['-test.run'] == ['-test.run='+selector] and
            selection['-test.count'] == ['-test.count=1'] and
            selection['-test.timeout'] in [['-test.timeout=9m0s'], ['-test.timeout=540s']] and
            not any(arg.split('=', 1)[0] in ['-test.list', '-test.bench', '-test.fuzz', '-test.shuffle', '-test.skip']
                    for arg in sys.argv[2:]),
            "exact selected uncached test method invocation")
    fd = os.open(binary, os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME)
    try:
        digest = hashlib.sha256()
        count = 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            digest.update(chunk)
            count += len(chunk)
            require(count <= 256*1024**2, "bounded temporary executable hash")
        require(os.fstat(fd) == info == binary.lstat() and count == info.st_size, "temporary executable remained exact")
        os.lseek(fd, 0, os.SEEK_SET)
        os.set_inheritable(fd, True)
        proof = {'protocol': 'pinkha-go-temporary-unit-exec-private-cache-v2', 'phase': phase,
                 'pid': os.getpid(), 'owner': owner_identity, 'self': self_identity,
                 'ancestorPIDs': ancestors, 'ownerJournalSHA256': hashlib.sha256(started_raw).hexdigest(),
                 'controllerOwnedGroup': True, 'originalExecutable': str(binary),
                 'executable': {'bytes': count, 'sha256': digest.hexdigest(),
                                'mode': stat.S_IMODE(info.st_mode), 'uid': info.st_uid, 'gid': info.st_gid},
                 'executableDescriptor': fd, 'descriptorRetainedThroughOriginalNamespaceRunner': True,
                 'workingDirectory': str(actual_cwd),
                 'argv': sys.argv[1:], 'atMonotonicNS': time.monotonic_ns(),
                 'shimSHA256': hashlib.sha256(own_bytes).hexdigest(), 'signalsSent': 0,
                 'privateCacheOwnerAttestation': cache_attestation}
        raw = (json.dumps(proof, sort_keys=True, indent=2)+'\n').encode()
        require(len(raw) <= 16384, "bounded execution witness")
        with (receipt_root/(phase+'.json')).open('xb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        directory = os.open(receipt_root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        require(proc(owner) == owner_identity and proc(os.getpid()) == self_identity,
                "owned process identities remain live before exec")
        recheck_cache_owner(cache_attestation, owner_identity)
        argv = [os.environ['PINKHA_NATIVE_RUN_UNSHARE'], '--net', '--',
                os.environ['PINKHA_NATIVE_RUN_PYTHON'], '-B', os.environ['PINKHA_UNIT_OFFLINE_RUNNER'],
                '/proc/self/fd/'+str(fd), *sys.argv[2:]]
        os.execv(argv[0], argv)
    finally:
        os.close(fd)


if __name__ == '__main__':
    main()
