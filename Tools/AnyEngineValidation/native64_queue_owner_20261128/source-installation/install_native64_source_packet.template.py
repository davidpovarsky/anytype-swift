#!/usr/bin/env python3
"""Install one exact 54-file N source packet and parse five Python controls only.

No target import, compiler, test, native/account process, cache access, network,
subprocess, deletion or timestamp restoration. Partial owned output is retained.
"""
import sys
sys.dont_write_bytecode = True
import ast
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import resource
import signal
import stat
import time
import zlib

sys.dont_write_bytecode = True
MIB = 1024**2
ROOT = Path('/mnt/development/projects/evidence/pinkha-n-native64-queue-preparation-20261128-attempt2')
RECEIPT = ROOT/'SOURCE_INSTALLATION_RESULT.json'
ROOT_FLOOR, DEV_FLOOR = 2*1024**3, 512*MIB
OUTPUT_CAP, RECEIPT_RESERVE = 8*MIB, 128*1024
MAIN_SECONDS, FINAL_SECONDS = 90, 30
PACKET_BYTES = __PACKET_BYTES__
PACKET_SHA256 = '__PACKET_SHA__'
ENCODED_SHA256 = '__ENCODED_SHA__'
ENCODED = '__PACKET_ENCODED__'
ACTIVE_PYTHON = ('qualify_native64_queue.py', 'native24_inputs.py',
                 'native64_selected.py', 'native64_release.py', 'accepted_queue_inputs.py')
resource.setrlimit(resource.RLIMIT_AS, (256*MIB, 256*MIB))
resource.setrlimit(resource.RLIMIT_CPU, (45, 75))
resource.setrlimit(resource.RLIMIT_FSIZE, (8*MIB, 8*MIB))
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
os.umask(0o077)
started = time.monotonic()
final_deadline = None
signals = []
owned = False
owned_directories = {}
written = {}
errors = []
completion_errors = []
result = {'schema': 'pinkha-native64-source-installation-result-v1',
          'status': 'PROVISIONAL_SOURCE_ONLY_NO_RUNTIME_ACCEPTANCE',
          'root': str(ROOT), 'packetBytes': PACKET_BYTES, 'packetSHA256': PACKET_SHA256,
          'sourceOnly': True, 'compilerProcesses': 0, 'testMethodsRun': 0,
          'nativeProcesses': 0, 'accountsOpened': 0, 'cacheAccess': False,
          'targetImportsOrExecution': False, 'errors': errors, 'completionErrors': completion_errors,
          'signals': signals, 'children': [], 'sourceFiles': {}, 'pythonSyntaxOnly': {}}

def need(value, message):
    if not value:
        raise RuntimeError(message)

def interrupted(signum, frame):
    signals.append(signum)

for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGXCPU):
    signal.signal(sig, interrupted)

def identity(info):
    return [getattr(info, key) for key in ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid',
            'st_nlink', 'st_size', 'st_blocks', 'st_atime_ns', 'st_mtime_ns', 'st_ctime_ns')]

def owner_identity(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid]

def physical(path, directory=False):
    need(path.is_absolute() and path.resolve() == path and not path.is_symlink(), 'physical no-alias path')
    info = path.lstat()
    need(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode), 'exact regular input kind')
    return info

def clock():
    now = time.monotonic()
    if final_deadline is None:
        need(now-started < MAIN_SECONDS and not signals, 'source preparation stopped or main deadline')
    else:
        need(now < final_deadline, 'bounded source finalization deadline')

def budget(admission=False):
    clock()
    root_stat = os.statvfs('/')
    root_free = root_stat.f_bavail * root_stat.f_frsize
    dev_stat = os.statvfs('/mnt/development')
    dev_free = dev_stat.f_bavail * dev_stat.f_frsize
    need(root_free >= ROOT_FLOOR + (32*MIB if admission else 0), 'unchanged ROOT floor for source preparation')
    need(dev_free >= DEV_FLOOR + (16*MIB if admission else 0), 'finite source-only development reserve')
    if admission:
        memory = next(int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines()
                      if line.startswith('MemAvailable:'))
        need(memory >= 1024**3, 'source-only memory admission')
        result['memoryAvailableBefore'] = memory
    return {'rootFreeBytes': root_free, 'developmentFreeBytes': dev_free}

def immutable(path, maximum):
    clock()
    before = physical(path)
    need(before.st_nlink == 1 and 0 <= before.st_size <= maximum, 'bounded independent file')
    before_id = identity(before)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC)
    try:
        need(identity(os.fstat(fd)) == before_id, 'same immutable descriptor')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read(before.st_size+1)
        need(identity(os.fstat(fd)) == before_id and identity(path.lstat()) == before_id,
             'unchanged immutable source identity')
        need(len(raw) == before.st_size, 'whole immutable file')
    finally:
        os.close(fd)
    return raw, before_id

def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

def owned_directory(path):
    global owned
    clock()
    need(path == ROOT or ROOT in path.parents, 'only fixed owned preparation descendants')
    need(not path.exists() and not path.is_symlink(), 'exclusive fresh source directory')
    if path != ROOT:
        need(owner_identity(physical(path.parent, True)) == owned_directories[str(path.parent)],
             'same opened source parent owner')
    old_mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM, signal.SIGINT, signal.SIGXCPU})
    try:
        os.mkdir(path, 0o700)
        if path == ROOT:
            owned = True
        info = path.lstat()
        owned_directories[str(path)] = owner_identity(info)
        os.chmod(path, 0o700, follow_symlinks=False)
        info = physical(path, True)
        need(info.st_uid == os.geteuid() and stat.S_IMODE(info.st_mode) == 0o700,
             'private owned source directory')
        owned_directories[str(path)] = owner_identity(info)
        sync_directory(path)
        sync_directory(path.parent)
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, old_mask)

def write_new(path, raw):
    clock()
    need(path.parent.as_posix() in owned_directories, 'owned exact parent before file')
    need(owner_identity(physical(path.parent, True)) == owned_directories[str(path.parent)],
         'same private parent before exclusive source write')
    fd = None
    try:
        old_mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM, signal.SIGINT, signal.SIGXCPU})
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
            written[str(path)] = {'intendedBytes': len(raw), 'complete': False}
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, old_mask)
        with os.fdopen(fd, 'wb', closefd=False) as stream:
            need(stream.write(raw) == len(raw), 'whole exclusive source write')
            stream.flush()
            os.fchmod(fd, 0o600)
            os.fsync(fd)
        sync_directory(path.parent)
        current, info = immutable(path, max(1, len(raw)))
        need(current == raw and stat.S_IMODE(info[2]) == 0o600 and info[3] == os.geteuid(),
             'complete private source readback')
        written[str(path)] = {'intendedBytes': len(raw), 'complete': True, 'identity': info}
    finally:
        if fd is not None:
            os.close(fd)

def namespace(expected_files):
    clock()
    files, directories, allocated, stack, count = {}, {}, 0, [ROOT], 0
    scan_deadline = time.monotonic()+5
    while stack:
        clock()
        directory = stack.pop()
        info = physical(directory, True)
        need(owner_identity(info) == owned_directories[str(directory)], 'same owned source directory identity')
        directories[str(directory)] = owner_identity(info)
        allocated += info.st_blocks*512
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC)
        try:
            names = []
            with os.scandir(fd) as entries:
                for entry in entries:
                    count += 1
                    need(count <= 256 and time.monotonic() < scan_deadline, 'bounded source namespace census')
                    names.append(entry.name)
        finally:
            os.close(fd)
        for name in sorted(names):
            child = directory/name
            info = child.lstat()
            allocated += info.st_blocks*512
            if stat.S_ISDIR(info.st_mode):
                allocated -= info.st_blocks*512
                stack.append(child)
            else:
                need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and
                     stat.S_IMODE(info.st_mode) == 0o600 and info.st_uid == os.geteuid(),
                     'only private regular source files')
                relative = child.relative_to(ROOT).as_posix()
                need(relative in expected_files, 'no undeclared source output')
                files[relative] = identity(info)
    need(set(files) == set(expected_files) and set(directories) == set(owned_directories),
         'complete exact owned namespace')
    need(allocated <= OUTPUT_CAP, 'finite source namespace allocation cap')
    return {'fileCount': len(files), 'directoryCount': len(directories), 'allocatedBytes': allocated}

try:
    need(os.geteuid() == 0, 'established source preparation owner')
    need(len(sys.argv) == 2 and len(sys.argv[1]) == 64, 'caller-pinned installer source')
    own_raw, own_id = immutable(Path(__file__).absolute(), 2*MIB)
    need(hashlib.sha256(own_raw).hexdigest() == sys.argv[1], 'exact executing installer')
    result['executingInstaller'] = {'bytes': len(own_raw), 'sha256': sys.argv[1]}
    result['resourceAdmission'] = budget(True)
    need(len(ENCODED) <= 2*MIB and hashlib.sha256(ENCODED.encode('ascii')).hexdigest() == ENCODED_SHA256,
         'exact bounded encoded source packet')
    packed = base64.b64decode(ENCODED, validate=True)
    decoder = zlib.decompressobj(-15)
    raw = decoder.decompress(packed, PACKET_BYTES+1)
    need(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail and
         len(raw) == PACKET_BYTES and hashlib.sha256(raw).hexdigest() == PACKET_SHA256,
         'whole bounded standard-deflate inverse before output')
    packet = json.loads(raw)
    need(packet['schema'] == 'pinkha-native64-source-installation-line-packet-v1' and
         packet['preparation'] == str(ROOT), 'exact source packet namespace')
    lines = packet['lines']
    need(isinstance(lines, list) and len(lines) == 14559 and
         all(isinstance(line, str) and len(line.encode('utf-8')) <= MIB for line in lines) and
         sum(len(line.encode('utf-8')) for line in lines) == 854181,
         'exact finite source line table')
    members = packet['files']
    need(len(members) == 54 and sum(len(row['lines']) for row in members.values()) == 77803,
         'exact54 source assets and bounded line references')
    decoded = {}
    for name, row in members.items():
        clock()
        rel = PurePosixPath(name)
        need(name and not rel.is_absolute() and str(rel) == name and '..' not in rel.parts and
             '\\' not in name and len(rel.parts) <= 12 and name != RECEIPT.name,
             'closed source relative path')
        need(isinstance(row['lines'], list) and len(row['lines']) <= 20000 and
             all(type(index) is int and 0 <= index < len(lines) for index in row['lines']),
             'closed source line-table indexes')
        body = ''.join(lines[index] for index in row['lines']).encode('utf-8')
        need(row['mode'] == 0o600 and 0 < len(body) == row['bytes'] <= MIB and
             hashlib.sha256(body).hexdigest() == row['sha256'] and
             hashlib.sha1(b'blob '+str(len(body)).encode('ascii')+b'\0'+body).hexdigest() == row['gitBlob'],
             'every complete source body and Git/SHA identity before output')
        decoded[name] = body
    need(sum(map(len, decoded.values())) == 3481944, 'exact whole packet source bytes')
    for name in ACTIVE_PYTHON:
        clock()
        tree = ast.parse(decoded[name], filename=name)
        result['pythonSyntaxOnly'][name] = {'status': 'AST_PARSE_ONLY',
            'sha256': members[name]['sha256'], 'nodes': sum(1 for _ in ast.walk(tree)),
            'targetImportedOrExecuted': False}
    physical(ROOT.parent, True)
    need(not ROOT.exists() and not ROOT.is_symlink(), 'fresh fixed source namespace only')
    budget()
    owned_directory(ROOT)
    for name in sorted(decoded):
        budget()
        path = ROOT/name
        for parent in reversed(path.parents):
            if parent == ROOT or ROOT in parent.parents:
                if str(parent) not in owned_directories:
                    owned_directory(parent)
        write_new(path, decoded[name])
        row = members[name]
        result['sourceFiles'][name] = {'bytes': row['bytes'], 'sha256': row['sha256'],
                                     'gitBlob': row['gitBlob'], 'mode': 0o600}
        current = namespace({Path(value).relative_to(ROOT).as_posix(): True for value in written})
        need(current['allocatedBytes'] <= OUTPUT_CAP-RECEIPT_RESERVE,
             'live owned source allocation and final receipt reserve')
    result['namespaceBeforeReceipt'] = namespace(decoded)
    need(result['namespaceBeforeReceipt']['allocatedBytes'] <= OUTPUT_CAP-RECEIPT_RESERVE,
         'terminal receipt reserve after all source outputs')
except BaseException as exc:
    errors.append(type(exc).__name__+': '+str(exc))
finally:
    final_deadline = time.monotonic()+FINAL_SECONDS
    cpu = resource.getrusage(resource.RUSAGE_SELF)
    result['mainCPUSeconds'] = cpu.ru_utime+cpu.ru_stime
    if result['mainCPUSeconds'] >= 45 and not errors:
        errors.append('source preparation main CPU limit reached')
    if signals and not errors:
        errors.append('source preparation interrupted')
    result['ownedOutput'] = owned
    if owned:
        try:
            for name, row in result['sourceFiles'].items():
                clock()
                body, info = immutable(ROOT/name, row['bytes'])
                need(len(body) == row['bytes'] and hashlib.sha256(body).hexdigest() == row['sha256'] and
                     info == written[str(ROOT/name)]['identity'], 'all completed source bytes/metadata unchanged')
            result['allCompletedSourceInputsUnchanged'] = True
            result['namespaceBeforeReceipt'] = namespace({Path(path).relative_to(ROOT).as_posix(): True
                                                         for path in written})
            result['freeBeforeReceipt'] = budget()
        except BaseException as exc:
            completion_errors.append(type(exc).__name__+': '+str(exc))
    result['completedSourceFiles'] = len(result['sourceFiles'])
    result['all54SourcesAndFiveSyntaxParses'] = (len(result['sourceFiles']) == 54 and
                                               len(result['pythonSyntaxOnly']) == 5)
    result['allOwnedGroupsPositivelyAbsent'] = True
    result['elapsedSeconds'] = time.monotonic()-started
    result['computedSourceOutcome'] = 'PASS' if (not errors and not completion_errors and
                                                result['all54SourcesAndFiveSyntaxParses']) else 'FAIL'
    receipt_identity = None
    if owned:
        try:
            raw = (json.dumps(result, indent=2, sort_keys=True)+'\n').encode('utf-8')
            need(len(raw) <= 64*1024, 'finite source preparation receipt')
            write_new(RECEIPT, raw)
            receipt_identity = {'path': str(RECEIPT), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
            namespace({Path(path).relative_to(ROOT).as_posix(): True for path in written})
            budget()
        except BaseException as exc:
            completion_errors.append('receipt retention: '+type(exc).__name__+': '+str(exc))
    if signals and not errors:
        errors.append('source preparation interrupted during bounded finalization')
    qualified = bool(receipt_identity and not errors and not completion_errors and not signals and
                     result['all54SourcesAndFiveSyntaxParses'])
    summary = {'status': 'PASS_SOURCE_INSTALLATION54_AND_PYTHON_AST5_NOT_NATIVE' if qualified else 'FAIL_SOURCE_INSTALLATION_PRESERVED',
               'sourceOnly': True, 'receipt': receipt_identity, 'ownedOutput': owned,
               'completedFiles': result['completedSourceFiles'], 'pythonASTFiles': len(result['pythonSyntaxOnly']),
               'errors': errors, 'completionErrors': completion_errors, 'signals': signals, 'children': [],
               'compilerProcesses': 0, 'nativeProcesses': 0, 'cacheAccess': False,
               'elapsedSeconds': time.monotonic()-started}
    print(json.dumps(summary, sort_keys=True), flush=True)
    sys.exit(0 if qualified else 1)
