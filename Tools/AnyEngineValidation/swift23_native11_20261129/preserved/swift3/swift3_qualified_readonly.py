#!/usr/bin/env python3
"""Qualify only the fixed Swift3 original job, provisional primary and terminal.

Importing this module performs no I/O. Independently pinned actual artifacts,
the exact reviewed controller source and a finite caller checkpoint are mandatory.
No controller import, owner construction, process/cache/account read, write or
replay occurs. The original swift object remains untouched; qualifiedOutcome is
separate. Consumers retain every original23/source/history/Native117/release gate.
"""
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import signal
import stat
import time

MIB = 1024**2
ROOT = Path('/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt3')
BUILD = Path('/mnt/development/projects/caches/pinkha-e-final-engine-swift-attempt3-20261127')
PREP = Path('/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1')
MAIN_PATH = str(PREP/'qualify_swift23_native10.py')
JOB_PATH = str(PREP/'swift3-original-job.json')
PRIMARY_PATH = str(ROOT/'receipt.json')
TERMINAL_PATH = str(ROOT/'terminal-candidate.json')
CONTROLLER_SOURCE = {'path': MAIN_PATH, 'gitBlob': '9fb2df5953d05a0964230eeb6a4fcc1707a7ccc9',
    'bytes': 129498, 'sha256': '8ef67c2972532ffdcb31326c5768049d185583b8f5055e5d3e20577baff170a6'}
PASS = 'PASS_TWENTYTHREE_ACTUAL_FINAL_SWIFT_OWNER_PROTOCOL_AND_NATIVE_FRAME_METHODS_NOT_APPLE'
PRIMARY_STATUS = 'PROVISIONAL_SWIFT23_REQUIRES_EXACT_FINAL_RETENTION_GATE'
TERMINAL_SCHEMA = 'pinkha-swift23-retention-terminal-candidate-v1'
STDOUT_SCHEMA = 'pinkha-swift23-native10-qualified-controller-stdout-v1'
HOST = 'host_299cf75f6b338ecd'
BUILD_CAP, EVIDENCE_CAP = 384*MIB, 64*MIB
ROOT_FLOOR, DEV_FLOOR = 2*1024**3, 512*MIB
METADATA_FIELDS = ('device', 'inode', 'mode', 'uid', 'gid', 'nlink', 'size',
                   'blocks', 'atimeNS', 'mtimeNS', 'ctimeNS')
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC | os.O_NONBLOCK
TRACK_SIGNALS = {signal.SIGTERM, signal.SIGINT, signal.SIGALRM, signal.SIGXCPU}

def require(value, message):
    if not value:
        raise RuntimeError(message)


def exact_keys(value, keys, purpose):
    require(type(value) is dict and set(value) == set(keys), purpose)


def integer(value, minimum=0, maximum=(1 << 63)-1):
    return type(value) is int and minimum <= value <= maximum


def finite(value, minimum=0, maximum=3160):
    return type(value) in (int, float) and math.isfinite(value) and minimum <= value <= maximum


def hex_value(value, length=64):
    return type(value) is str and re.fullmatch('[0-9a-f]{%d}' % length, value) is not None


def absolute(value):
    require(type(value) is str and '\x00' not in value and len(value) <= 4096 and
            value.startswith('/') and value != '/' and str(Path(value)) == value and
            '..' not in Path(value).parts, 'one exact normalized absolute file path')
    return value


def pin_part(row, path=None, maximum=256*MIB):
    require(type(row) is dict and {'path', 'bytes', 'sha256'} <= set(row),
            'whole exact artifact pin')
    result = {key: row[key] for key in ('path', 'bytes', 'sha256')}
    absolute(result['path'])
    require(integer(result['bytes'], 1, maximum) and hex_value(result['sha256']) and
            (path is None or result['path'] == path), 'bounded artifact path/bytes/SHA256')
    return result


def strict_pin(row, path, maximum):
    exact_keys(row, ('path', 'bytes', 'sha256'), 'closed caller artifact pin')
    return pin_part(row, path, maximum)


def source_pin(row, path, maximum):
    exact_keys(row, ('path', 'bytes', 'sha256', 'gitBlob'), 'independently pinned reviewed source')
    result = dict(pin_part(row, path, maximum), gitBlob=row['gitBlob'])
    require(hex_value(result['gitBlob'], 40), 'exact reviewed Git source identity')
    return result


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                       allow_nan=False)+'\n').encode('ascii')


def parse(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'duplicate original JSON key')
            result[key] = value
        return result
    def reject(value):
        raise ValueError('non-finite original JSON token '+value)
    return json.loads(raw.decode('utf-8', 'strict'), object_pairs_hook=unique,
                      parse_constant=reject)


def metadata(info):
    return {'device': info.st_dev, 'inode': info.st_ino, 'mode': info.st_mode,
            'uid': info.st_uid, 'gid': info.st_gid, 'nlink': info.st_nlink,
            'size': info.st_size, 'blocks': info.st_blocks,
            'atimeNS': info.st_atime_ns, 'mtimeNS': info.st_mtime_ns, 'ctimeNS': info.st_ctime_ns}


def valid_metadata(value):
    exact_keys(value, METADATA_FIELDS, 'complete eleven-field recorded metadata')
    require(all(integer(value[key]) for key in METADATA_FIELDS),
            'lossless nonnegative recorded metadata integers')


def directory_identity(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid]


class _Reader:
    """Exact known-file reads only. No directory enumeration or process access."""
    def __init__(self, checkpoint):
        require(callable(checkpoint), 'caller finite lifecycle checkpoint required')
        self.checkpoint = checkpoint
        self.started = time.monotonic()
        self.total_bytes = 0
        self.records = {}
        self.descriptors = []

    def guard(self):
        require(self.checkpoint() is None, 'caller checkpoint returns None or raises')
        require(time.monotonic()-self.started < 60 and
                self.total_bytes <= 64*MIB and len(self.records) <= 4 and
                len(self.descriptors) <= 64, 'bounded read-only qualification')
 
    def _open(self, name, flags, parent=None):
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, TRACK_SIGNALS)
        try:
            require(len(self.descriptors) < 64, 'finite owned reader descriptor count before open')
            fd = os.open(name, flags) if parent is None else os.open(name, flags, dir_fd=parent)
            try:
                self.descriptors.append(fd)
            except BaseException:
                os.close(fd)
                raise
            return fd
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def _close_to(self, count):
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, TRACK_SIGNALS)
        try:
            while len(self.descriptors) > count:
                fd = self.descriptors.pop()
                os.close(fd)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)

    def _read(self, pin, private):
        self.guard()
        absolute(pin['path'])
        start = time.monotonic()
        old_count = len(self.descriptors)
        directories = []
        try:
            fd = self._open('/', DIR_FLAGS)
            root_identity = directory_identity(os.fstat(fd))
            directories.append((fd, None, '/', root_identity))
            for name in Path(pin['path']).parts[1:-1]:
                self.guard()
                parent = fd
                before = os.stat(name, dir_fd=parent, follow_symlinks=False)
                require(stat.S_ISDIR(before.st_mode), 'physical directory ancestor')
                fd = self._open(name, DIR_FLAGS, parent)
                wanted = directory_identity(before)
                require(directory_identity(os.fstat(fd)) == wanted,
                        'same opened directory ancestor')
                directories.append((fd, parent, name, wanted))
            parent = fd
            name = Path(pin['path']).name
            before = os.stat(name, dir_fd=parent, follow_symlinks=False)
            require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and
                    before.st_dev == 2064 and before.st_size == pin['bytes'] and
                    not (stat.S_IMODE(before.st_mode) & 0o022),
                    'one ordinary bounded retained control on the admitted device')
            if private:
                require(before.st_uid == before.st_gid == 0 and
                        stat.S_IMODE(before.st_mode) == 0o600, 'private retained artifact')
            fd = self._open(name, FILE_FLAGS, parent)
            observed = metadata(before)
            require(metadata(os.fstat(fd)) == observed, 'exact file descriptor identity')
            raw = bytearray()
            while len(raw) <= pin['bytes']:
                self.guard()
                require(time.monotonic()-start < 5, 'bounded exact control read')
                part = os.read(fd, min(65536, pin['bytes']+1-len(raw)))
                if not part:
                    break
                self.total_bytes += len(part)
                require(self.total_bytes <= 64*MIB, 'whole read-only byte budget')
                raw.extend(part)
            require(len(raw) == pin['bytes'] and hashlib.sha256(raw).hexdigest() == pin['sha256'],
                    'complete exact retained artifact bytes')
            require(metadata(os.fstat(fd)) == observed ==
                    metadata(os.stat(name, dir_fd=parent, follow_symlinks=False)),
                    'all eleven metadata fields unchanged throughout read')
            for directory_fd, parent_fd, component, expected in reversed(directories):
                require(directory_identity(os.fstat(directory_fd)) == expected,
                        'opened ancestor remains exact')
                current = os.stat('/', follow_symlinks=False) if parent_fd is None else \
                    os.stat(component, dir_fd=parent_fd, follow_symlinks=False)
                require(directory_identity(current) == expected, 'same physical ancestor path')
            self.guard()
            return bytes(raw), dict(pin, metadata=observed)
        finally:
            self._close_to(old_count)

    def raw(self, pin, maximum, private=True):
        pin = pin_part(pin, maximum=maximum)
        require(pin['path'] not in self.records and len(self.records) < 4,
                'one explicitly selected record per pathname')
        raw, observed = self._read(pin, private)
        self.records[pin['path']] = {'pin': pin, 'metadata': observed['metadata'], 'private': private}
        return raw, observed

    def json(self, pin, maximum, private=True):
        raw, observed = self.raw(pin, maximum, private)
        return parse(raw), observed

    def source(self, pin):
        raw, observed = self.raw(pin, 262144, False)
        require(hashlib.sha1(b'blob '+str(len(raw)).encode('ascii')+b'\0'+raw).hexdigest() ==
                pin['gitBlob'], 'whole independently supplied Git source identity')
        return observed

    def finish(self):
        require(not self.descriptors, 'all initial reader descriptors closed')
        for item in self.records.values():
            _, observed = self._read(item['pin'], item['private'])
            require(observed['metadata'] == item['metadata'],
                    'all selected control metadata remains exact at final whole readback')
        self.guard()
        require(not self.descriptors, 'all final reader descriptors closed')
        return {'schema': 'pinkha-swift3-readonly-artifact-audit-v1',
                'artifactCount': len(self.records), 'wholeReadPassesPerArtifact': 2,
                'totalBytesRead': self.total_bytes,
                'elapsedSeconds': time.monotonic()-self.started,
                'maximumSeconds': 60, 'maximumBytes': 64*MIB, 'maximumArtifacts': 4,
                'allWholeHashesAndElevenFieldMetadataExact': True,
                'directoryEnumeration': False, 'processProbes': 0, 'children': 0,
                'writes': 0, 'cachePayloadBytesRead': 0,
                'controlPins': [dict(v['pin'], metadata=v['metadata'])
                                for v in self.records.values()]}

    def close(self):
        self._close_to(0)


def expected_source(expected_job):
    exact_keys(expected_job, ('id', 'timeoutSeconds', 'controllerSource'),
               'closed independently supplied original Swift3 job expectation')
    require(type(expected_job['id']) is str and
            re.fullmatch(r'[A-Za-z0-9_-]{1,128}', expected_job['id']) is not None and
            type(expected_job['timeoutSeconds']) is int and expected_job['timeoutSeconds'] == 1350,
            'independent original job ID and unchanged1350-second outer bound')
    control = source_pin(expected_job['controllerSource'], MAIN_PATH, 262144)
    require(control == CONTROLLER_SOURCE, 'independently supplied exact reviewed Swift3 controller')
    return control


def qualify_job(value, expected):
    exact_keys(value, ('ok', 'job'), 'original notifications_get envelope')
    require(value['ok'] is True, 'original notification retrieval succeeded')
    job = value['job']
    exact_keys(job, ('id', 'type', 'source', 'severity', 'tool', 'host', 'status',
                    'exit_code', 'created_at', 'started_at', 'finished_at', 'duration_s',
                    'error', 'output_truncated', 'timeout_s', 'read', 'notified',
                    'notify_spec', 'output'), 'whole original background job shape')
    require(job['id'] == expected['id'] and job['type'] == 'job_result' and
            job['source'] == 'script_run@'+HOST and job['severity'] == 'info' and
            job['tool'] == 'script_run' and job['host'] == HOST and
            job['status'] == 'succeeded' and type(job['exit_code']) is int and
            job['exit_code'] == 0 and job['error'] is None and
            job['output_truncated'] is False and type(job['timeout_s']) is int and
            job['timeout_s'] == expected['timeoutSeconds'] == 1350,
            'actual successful zero-exit nontruncated original Swift3 job')
    require(type(job['read']) is bool and type(job['notified']) is dict and
            type(job['notify_spec']) is dict and finite(job['created_at'], 0, 1e12) and
            finite(job['duration_s'], 0, 1350), 'original tool metadata; read is not acceptance')
    stamps = []
    for field in ('started_at', 'finished_at'):
        require(type(job[field]) is str and len(job[field]) <= 64, 'bounded original UTC stamp')
        stamp = datetime.datetime.fromisoformat(job[field].replace('Z', '+00:00'))
        require(stamp.tzinfo is not None and stamp.utcoffset() == datetime.timedelta(0),
                'original UTC timestamp')
        stamps.append(stamp)
    require(stamps[1] >= stamps[0], 'original job completion follows its start')
    output = job['output']
    require(type(output) is str and '\x00' not in output and
            0 < len(output.encode('utf-8')) <= 65537, 'bounded complete original Swift stdout')
    lines = output.splitlines()
    require(len(lines) == 1 and lines[0] and len(lines[0].encode('utf-8')) <= 65536,
            'one exact final Swift record without readiness or other preamble')
    final = parse(lines[0].encode('utf-8'))
    require(type(final) is dict, 'original final JSON object')
    return final, {'id': job['id'], 'status': job['status'], 'exitCode': job['exit_code'],
        'outputTruncated': False, 'timeoutSeconds': job['timeout_s'],
        'outputBytes': len(output.encode('utf-8')),
        'outputSHA256': hashlib.sha256(output.encode('utf-8')).hexdigest(),
        'originalReadFlag': job['read'], 'readFlagIsAcceptance': False}


def qualify_terminal(swift, terminal, stdout, primary_pin, terminal_pin, source):
    exact_keys(stdout, ('schema', 'status', 'receipt', 'errors', 'completionErrors',
                       'ownedOutputCreated', 'ownedBuildCreated', 'allOwnedGroupsPositivelyAbsent',
                       'terminalGate', 'primaryReceiptAloneIsAcceptance', 'terminalRetentionFailure'),
               'closed original Swift final stdout')
    require(stdout['schema'] == STDOUT_SCHEMA and stdout['status'] == PASS and
            stdout['receipt'] == primary_pin['path'] and stdout['errors'] == [] and
            stdout['completionErrors'] == [] and stdout['ownedOutputCreated'] is True and
            stdout['ownedBuildCreated'] is True and stdout['allOwnedGroupsPositivelyAbsent'] is True and
            stdout['primaryReceiptAloneIsAcceptance'] is False and
            stdout['terminalRetentionFailure'] is None, 'original Swift qualified terminal success')
    gate = stdout['terminalGate']
    exact_keys(gate, ('status', 'primary', 'terminalCandidate', 'terminalReceiptQualified',
                     'evidenceBytesAfterFinalReceipts', 'freeBytesAfterFinalReceipts',
                     'encodedPrimaryAndTerminalReservationBytes',
                     'swiftAcceptanceFromPrimaryOrTerminalAlone'), 'closed original Swift final retention gate')
    exact_keys(gate['freeBytesAfterFinalReceipts'], ('/', '/mnt/development'),
               'complete recorded post-write disk floors')
    require(gate['status'] == PASS and gate['primary'] == primary_pin and
            gate['terminalCandidate'] == terminal_pin and gate['terminalReceiptQualified'] is True and
            gate['swiftAcceptanceFromPrimaryOrTerminalAlone'] is False and
            integer(gate['evidenceBytesAfterFinalReceipts'], 0, EVIDENCE_CAP-1) and
            integer(gate['encodedPrimaryAndTerminalReservationBytes'],
                    primary_pin['bytes']+3*65536, 17*MIB-1) and
            integer(gate['freeBytesAfterFinalReceipts']['/'], ROOT_FLOOR) and
            integer(gate['freeBytesAfterFinalReceipts']['/mnt/development'], DEV_FLOOR+1),
            'whole primary/terminal pins and original actual post-write qualification')
    exact_keys(terminal, ('schema', 'status', 'computedOutcome', 'primary',
                         'terminalReceiptQualified', 'requiresQualifiedControllerStdout',
                         'evidenceBytesAfterPrimary', 'allOwnedGroupsPositivelyAbsent',
                         'controller', 'native10Qualification'), 'closed original Swift terminal candidate')
    source_row = {key: source[key] for key in ('bytes', 'sha256')}
    require(terminal['schema'] == TERMINAL_SCHEMA and
            terminal['status'] == 'TERMINAL_CANDIDATE_REQUIRES_SUCCESSFUL_CONTROLLER_STDOUT' and
            terminal['computedOutcome'] == PASS and terminal['primary'] == primary_pin and
            terminal['terminalReceiptQualified'] is False and
            terminal['requiresQualifiedControllerStdout'] is True and
            terminal['allOwnedGroupsPositivelyAbsent'] is True and
            integer(terminal['evidenceBytesAfterPrimary'], 0, EVIDENCE_CAP-1) and
            terminal['controller'] == source_row,
            'terminal remains provisional and joins exact reviewed executing controller')
    require(type(swift) is dict and swift['status'] == PRIMARY_STATUS and
            swift['computedOutcome'] == PASS and swift['terminalReceiptQualified'] is False and
            swift['requiresQualifiedControllerStdoutAndTerminal'] is True and
            swift['protocol'] == 'pinkha-heart-final-engine-swift23-v1' and
            swift['errors'] == swift['completionErrors'] == [] and
            swift['ownedOutputCreated'] is True and swift['ownedBuildCreated'] is True and
            swift['allOwnedGroupsPositivelyAbsent'] is True and swift['buildRoot'] == str(BUILD) and
            swift['immutableInputManifest'][MAIN_PATH] == source_row and
            terminal['native10Qualification'] == swift['native10ReadonlyQualification'],
            'unchanged provisional Swift primary with joined source and qualified native artifact identity')
    exact_keys(swift['native10ReadonlyQualification'], ('bytes', 'sha256'),
               'exact retained native qualification artifact row')
    require(integer(swift['native10ReadonlyQualification']['bytes'], 1, 16*MIB-1) and
            hex_value(swift['native10ReadonlyQualification']['sha256']),
            'bounded recorded native qualification row; consumer owns complete native admission')
    return gate


def qualify_swift3(primary_pin, terminal_pin, original_job_pin, expected_job, checkpoint):
    """Return original provisional swift and separately qualified original-job outcome.

    All three artifact pins are independently supplied closed {path,bytes,sha256}.
    expected_job is closed {id,timeoutSeconds:1350,controllerSource:{path,bytes,sha256,gitBlob}}.
    The caller independently verifies this module before import and retains its
    original23/package255/source/history/Native117 and explicit release predicates.
    """
    source = expected_source(expected_job)
    primary_pin = strict_pin(primary_pin, PRIMARY_PATH, 16*MIB-1)
    terminal_pin = strict_pin(terminal_pin, TERMINAL_PATH, 65536)
    original_job_pin = strict_pin(original_job_pin, JOB_PATH, 262144)
    reader = _Reader(checkpoint)
    try:
        envelope, _ = reader.json(original_job_pin, 262144)
        stdout, original_job = qualify_job(envelope, expected_job)
        swift, _ = reader.json(primary_pin, 16*MIB-1)
        terminal, _ = reader.json(terminal_pin, 65536)
        observed_source = reader.source(source)
        gate = qualify_terminal(swift, terminal, stdout, primary_pin, terminal_pin, source)
        require(len(reader.records) == 4, 'exact original job, primary, terminal and controller source')
        audit = reader.finish()
        qualified = {'schema': 'pinkha-swift3-original-job-qualified-outcome-v1', 'status': PASS,
            'originalJob': original_job_pin, 'primary': primary_pin, 'terminalCandidate': terminal_pin,
            'controllerSource': source, 'jobID': original_job['id'],
            'originalJobStatus': original_job['status'], 'originalJobExitCode': original_job['exitCode'],
            'originalJobOutputTruncated': False, 'primaryStatusPreserved': PRIMARY_STATUS,
            'terminalReceiptQualified': True, 'qualifiedByOriginalSuccessfulJobAndLastStdout': True,
            'swiftAcceptanceFromPrimaryOrTerminalAlone': False,
            'evidenceBytesAfterFinalReceipts': gate['evidenceBytesAfterFinalReceipts'],
            'consumerFullSourceNativeAndReleaseChecksRequired': True,
            'currentProcessOrCacheAdmissionConferred': False}
        return {'swift': swift, 'qualifiedOutcome': qualified, 'originalJobQualification': original_job,
                'qualifiedStdout': stdout, 'terminalCandidate': terminal,
                'observedControllerSource': observed_source, 'readonlyAudit': audit}
    finally:
        reader.close()
