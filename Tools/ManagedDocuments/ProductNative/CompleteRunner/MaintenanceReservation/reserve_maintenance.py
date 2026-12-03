#!/usr/bin/env python3
"""Finite hold-only control. It never invokes a producer or grants phase admission."""
import ctypes
import datetime as dt
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import stat
import sys
import time


BASE = Path('/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor')
LEGACY_LOCK = Path('/Users/m1/caches/.scaleway-cache-maintenance.lock')
CAP = 4 * (1 << 30)
SYSTEM_MARGIN = 4 * (1 << 30)
PEER_ALLOWANCE = 2 * (1 << 30)
RECEIPT_RESERVE = 16 * (1 << 20)
MAX_SECONDS = 300
ACQUIRE_SECONDS = 20
FINAL_SECONDS = 3
CAPACITY_INTERVAL = 2
POLL_SECONDS = 0.25
MAX_JSON_BYTES = 256 * 1024
MAX_RECORD_BYTES = 2 * (1 << 20)
PHASES = ('observer', 'qualifier', 'preparer', 'dispatcher')
ORIGINAL_ROOT = '/Users/m1/builds/notebook-managed-complete-v1-9b78060c-20261202-r3'
ORIGINAL_INPUT = str(BASE / 'managed-complete-884-producer-input-r5')
LAUNCH_BARRIERS = (str(BASE / 'managed-complete-884-producer-r5'),
                   ORIGINAL_INPUT + '/root-dispatch.json', ORIGINAL_ROOT + '/slices/simulator')
REASONS = ('phase_failed', 'capacity_refused', 'root_cancelled',
           'attempt_abandoned', 'root_reviewed_release')


class Refused(Exception):
    pass


class Expired(Refused):
    pass


def require(value, message):
    if not value:
        raise Refused(message)


def utc():
    return dt.datetime.now(dt.timezone.utc)


def parse_utc(value):
    require(isinstance(value, str), 'UTC string required')
    parsed = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
    require(parsed.tzinfo is not None and parsed.utcoffset() == dt.timedelta(0),
            'explicit UTC required')
    return parsed


def digest(body):
    return hashlib.sha256(body).hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def file_identity(value):
    return dict(device=value.st_dev, inode=value.st_ino, uid=value.st_uid,
                gid=value.st_gid, mode=stat.S_IMODE(value.st_mode), nlink=value.st_nlink)


def read_regular(path, uid, *, private=False, limit=MAX_JSON_BYTES):
    """No-follow, bounded read, with identity/size/times stable across the read."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_uid == uid
                and before.st_nlink == 1, 'record owner/type/link count')
        allowed = (0o600,) if private else (0o600, 0o644)
        require(stat.S_IMODE(before.st_mode) in allowed and before.st_size <= limit,
                'record mode/size bound')
        body = bytearray()
        while len(body) <= limit:
            part = os.read(fd, min(65536, limit + 1 - len(body)))
            if not part:
                break
            body.extend(part)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    current = os.lstat(path)
    for item in (after, current):
        require(file_identity(item) == file_identity(before)
                and (item.st_size, item.st_mtime_ns, item.st_ctime_ns)
                == (before.st_size, before.st_mtime_ns, before.st_ctime_ns),
                'record changed during read')
    require(len(body) == before.st_size and len(body) <= limit, 'record byte bound')
    return bytes(body)


def read_pin(value, uid):
    require(isinstance(value, dict) and set(value) == {'path', 'bytes', 'sha256'},
            'closed pin fields required')
    path = Path(value['path'])
    require(path.is_absolute() and path.is_relative_to(BASE)
            and path.resolve() == path, 'proof outside original private evidence root')
    body = read_regular(path, uid)
    require(type(value['bytes']) is int and len(body) == value['bytes']
            and digest(body) == value['sha256'], 'proof pin mismatch')
    return json.loads(body)


def self_identity():
    """Read only this PID through Apple's published libproc ABI; never spawn ps."""
    require(sys.platform == 'darwin', 'Darwin holder only')

    class BSDInfo(ctypes.Structure):
        _fields_ = [(name, ctypes.c_uint32) for name in (
            'flags', 'status', 'xstatus', 'pid', 'ppid', 'uid', 'gid', 'ruid',
            'rgid', 'svuid', 'svgid', 'reserved')]
        _fields_ += [('comm', ctypes.c_char * 16), ('name', ctypes.c_char * 32)]
        _fields_ += [(name, ctypes.c_uint32) for name in (
            'nfiles', 'pgid', 'pjobc', 'ttydev', 'ttypgid')]
        _fields_ += [('nice', ctypes.c_int32), ('start_sec', ctypes.c_uint64),
                    ('start_usec', ctypes.c_uint64)]

    require(ctypes.sizeof(BSDInfo) == 136 and BSDInfo.start_sec.offset == 120,
            'unsupported libproc layout')
    library = ctypes.CDLL('/usr/lib/libproc.dylib', use_errno=True)
    call = library.proc_pidinfo
    call.argtypes = (ctypes.c_int, ctypes.c_int, ctypes.c_uint64,
                     ctypes.c_void_p, ctypes.c_int)
    call.restype = ctypes.c_int
    value = BSDInfo()
    count = call(os.getpid(), 3, 0, ctypes.byref(value), ctypes.sizeof(value))
    require(count == ctypes.sizeof(value) and value.pid == os.getpid()
            and value.uid == os.getuid() and value.start_sec > 0
            and value.start_usec < 1000000, 'self libproc identity unavailable')
    return {'pid': value.pid, 'uid': value.uid,
            'kernelStartSeconds': value.start_sec,
            'kernelStartMicroseconds': value.start_usec,
            'source': 'libproc PROC_PIDTBSDINFO for self only'}


def capacity(required_free):
    value = os.statvfs(BASE)
    free = value.f_bavail * value.f_frsize
    sample = {'observedUTC': utc().isoformat(), 'freeBytes': free,
              'requiredFreeBytes': required_free, 'fits': free >= required_free}
    require(sample['fits'], 'capacity no longer fits: ' + json.dumps(sample))
    return sample


class Records:
    """Exclusive per-run records; empty commit markers prevent partial-read admission."""
    def __init__(self, output, uid):
        self.output = output
        self.uid = uid
        self.total = 0
        output.mkdir(mode=0o700)

    def write(self, name, value):
        require(Path(name).name == name and name.endswith('.json'), 'record leaf required')
        body = encoded(value)
        require(len(body) <= MAX_JSON_BYTES and self.total + len(body) <= MAX_RECORD_BYTES,
                'holder evidence bound')
        path = self.output / name
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
        require(read_regular(path, self.uid, private=True) == body, 'record readback mismatch')
        marker = path.with_suffix('.commit')
        fd = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        self.total += len(body)
        return {'path': str(path), 'bytes': len(body), 'sha256': digest(body)}


def committed_request(input_dir, stem, uid):
    marker = input_dir / (stem + '.commit')
    if not os.path.lexists(marker):
        return None
    require(read_regular(marker, uid, private=True, limit=0) == b'', 'nonempty commit marker')
    path = input_dir / (stem + '.json')
    body = read_regular(path, uid, private=True)
    return json.loads(body), {'path': str(path), 'bytes': len(body), 'sha256': digest(body)}


def validate_capacity_evidence(admission, now, required):
    """Join original observation fields, never an admission's refreshed wrapper time."""
    operands = admission['capacity']
    proof = read_pin(operands['rootEvidence'], 501)
    peers = read_pin(operands['peerEvidence'], 501)
    require(proof['schema'] == 'pro02-maintenance-sh-root-preflight-v1'
            and proof['state'] == 'ROOT_OBSERVED_PREFLIGHT_ONLY_NOT_NATIVE_ADMISSION'
            and proof['observedUTC'] == operands['observedUTC']
            and proof['holderSourceSHA256'] == admission['sourceSHA256']
            and proof['originalRootDeadlineUTC'] == admission['originalRootDeadlineUTC']
            and proof['maintenanceLockIdentity'] == admission['lockIdentity']
            and proof['peerEvidence'] == operands['peerEvidence'], 'root preflight proof join')
    require(0 <= (now - parse_utc(proof['observedUTC'])).total_seconds() <= 30,
            'root original observation is stale')
    require(all(type(proof[k]) is int for k in ('incrementalDiskBytes', 'systemMarginBytes',
            'remainingPeerGrowthBytes', 'initialChargedROOTAndInputBytes', 'requiredFreeBytes', 'freeBytes'))
            and proof['incrementalDiskBytes'] == CAP and proof['systemMarginBytes'] == SYSTEM_MARGIN
            and proof['remainingPeerGrowthBytes'] == PEER_ALLOWANCE
            and proof['initialChargedROOTAndInputBytes'] == operands['initialChargedROOTAndInputBytes']
            and proof['requiredFreeBytes'] == required and type(proof['freeBytes']) is int
            and proof['freeBytes'] >= required, 'root original capacity operands differ')
    charged = proof['allocatedBytesByPath']
    require(set(charged) == {ORIGINAL_ROOT, ORIGINAL_INPUT}
            and all(type(x) is int and x >= 0 for x in charged.values())
            and sum(charged.values()) == operands['initialChargedROOTAndInputBytes'],
            'original ROOT/input allocation sum differs')
    output = str(BASE / ('maintenance-reservation-' + admission['runID']))
    require(proof['holderOutput'] == {'path': output, 'exists': False}
            and proof['launchBarriers'] == [{'path': p, 'exists': False} for p in LAUNCH_BARRIERS]
            and proof['staticStagingComplete'] is True, 'root fresh barriers/static staging missing')
    require(peers['schema'] == 'pro02-managed-complete-r5-current-peer-reconciliation-v1'
            and peers['state'] == 'ROOT_RECONCILED_CURRENT_PEER_ALLOCATION'
            and peers['remainingPeerGrowthBytes'] == PEER_ALLOWANCE
            and peers['cacheExclusiveUseReconciled'] is True and peers['pairAllocationClosed'] is True
            and peers['uncertaintyAllowanceNotGlobalIdleness'] is True,
            'original fixed 2 GiB peer reconciliation required')
    require(peers['observedUTC'] == proof['peerObservedUTC']
            and 0 <= (now - parse_utc(peers['observedUTC'])).total_seconds() <= 30,
            'original peer observation is stale; restamping admission does not renew it')
    require(isinstance(peers['coordinationReference'], str) and peers['coordinationReference']
            and proof['coordinationReference'] == peers['coordinationReference'],
            'current owner/window coordination reference mismatch')
    window = proof['peerWindowReview']
    require(window['state'] == 'ROOT_RECONCILED_KNOWN_OWNER_GROWTH_FOR_THIS_WINDOW'
            and window['observedUTC'] == peers['observedUTC']
            and parse_utc(window['validThroughUTC']) >= parse_utc(admission['expiresUTC'])
            and type(window['knownOwnerRemainingGrowthBytes']) is int
            and type(window['unallocatedAllowanceBytes']) is int
            and 0 <= window['knownOwnerRemainingGrowthBytes'] <= PEER_ALLOWANCE
            and window['unallocatedAllowanceBytes'] == PEER_ALLOWANCE - window['knownOwnerRemainingGrowthBytes'],
            'known owner growth does not fit the unchanged peer window')
    require(isinstance(window['ownerEvidence'], list) and 1 <= len(window['ownerEvidence']) <= 16,
            'bounded actual owner evidence required')
    for pin in window['ownerEvidence']:
        read_pin(pin, 501)
    require(not os.path.lexists(output), 'holder output already consumed')


def validate_admission(admission, path, own_sha, now):
    expected = {'schema', 'state', 'runID', 'sourceSHA256', 'issuedUTC', 'expiresUTC',
                'acquireDeadlineUTC', 'originalRootDeadlineUTC', 'existingInventoryObservedUTC',
                'lockIdentity', 'capacity', 'sourceReview'}
    require(set(admission) == expected and admission['schema'] == 'pro02-maintenance-sh-admission-v1'
            and admission['state'] == 'ROOT_ADMITTED_FINITE_MAINTENANCE_SH_ONLY', 'not an admission')
    run = admission['runID']
    require(isinstance(run, str) and re.fullmatch(r'r[1-9][0-9]{0,3}', run), 'finite run ID')
    require(path == BASE / ('maintenance-reservation-input-' + run) / 'admission.json'
            and path.parent.resolve() == path.parent, 'unexpected admission path')
    parent = path.parent.stat()
    require(parent.st_uid == 501 and parent.st_gid == 20
            and stat.S_IMODE(parent.st_mode) == 0o700, 'private root input directory required')
    require(admission['sourceSHA256'] == own_sha, 'holder source hash mismatch')
    issued = parse_utc(admission['issuedUTC'])
    expires = parse_utc(admission['expiresUTC'])
    acquire = parse_utc(admission['acquireDeadlineUTC'])
    root_end = parse_utc(admission['originalRootDeadlineUTC'])
    require(0 <= (now - issued).total_seconds() <= 30, 'stale holder admission')
    require(FINAL_SECONDS < (expires - now).total_seconds()
            and expires <= issued + dt.timedelta(seconds=MAX_SECONDS)
            and expires <= root_end, 'finite absolute expiry required')
    require(now < acquire <= min(expires - dt.timedelta(seconds=FINAL_SECONDS),
                                issued + dt.timedelta(seconds=ACQUIRE_SECONDS)),
            'finite acquisition deadline required')
    observed = admission['existingInventoryObservedUTC']
    if observed is not None:
        observed = parse_utc(observed)
        require(observed <= now and expires <= observed + dt.timedelta(seconds=900),
                'existing inventory freshness cannot be extended')
    lock = admission['lockIdentity']
    require(set(lock) == {'path', 'device', 'inode', 'uid', 'gid', 'mode', 'nlink'}
            and lock['path'] == str(LEGACY_LOCK) and lock['uid'] == 501
            and lock['gid'] == 20 and lock['mode'] == 0o644 and lock['nlink'] == 1,
            'exact original lock identity required')
    require(all(type(lock[k]) is int and lock[k] > 0 for k in ('device', 'inode')),
            'fresh lock device/inode required')
    operands = admission['capacity']
    require(set(operands) == {'incrementalDiskBytes', 'systemMarginBytes',
            'remainingPeerGrowthBytes', 'initialChargedROOTAndInputBytes',
            'observedUTC', 'rootEvidence', 'peerEvidence'}, 'capacity operand fields')
    require(operands['incrementalDiskBytes'] == CAP
            and operands['systemMarginBytes'] == SYSTEM_MARGIN
            and type(operands['remainingPeerGrowthBytes']) is int
            and operands['remainingPeerGrowthBytes'] == PEER_ALLOWANCE,
            'original 4 GiB own / 4 GiB OS / 2 GiB peer policy required')
    initial = operands['initialChargedROOTAndInputBytes']
    require(type(initial) is int and 0 <= initial and initial + RECEIPT_RESERVE <= CAP,
            'original initial charged bound')
    require(0 <= (now - parse_utc(operands['observedUTC'])).total_seconds() <= 30,
            'fresh original capacity operands required')
    source_review = read_pin(admission['sourceReview'], 501)
    require(source_review['schema'] == 'pro02-maintenance-sh-root-source-review-v1'
            and source_review['state'] == 'ROOT_REVIEWED_SOURCE_ONLY_NOT_RUNTIME_ADMISSION'
            and source_review['sourceSHA256'] == own_sha, 'source review subject mismatch')
    required = SYSTEM_MARGIN + operands['remainingPeerGrowthBytes'] + max(RECEIPT_RESERVE, CAP - initial)
    validate_capacity_evidence(admission, now, required)
    return required, expires, acquire


def run_holder(admission, admission_pin, input_dir, output, required_free,
               end, acquire_end, identity, stopped):
    """The only lock acquired here is a separate SH descriptor on the supplied exact inode.

    Production main fixes every path and owner. Tests call this core on synthetic files;
    there is no production CLI option to alter the legacy path, UID, caps, or clocks.
    """
    uid = identity['uid']
    lock_path = Path(admission['lockIdentity']['path'])
    expected = {k: v for k, v in admission['lockIdentity'].items() if k != 'path'}
    records = Records(output, uid)
    start_mono = time.monotonic()
    release_by = end - FINAL_SECONDS
    release_utc = parse_utc(admission['expiresUTC']) - dt.timedelta(seconds=FINAL_SECONDS)
    fd = None
    held = False
    ready = None
    samples = 0
    phase_number = 0
    seen_requests = {}
    seen_nonces = set()
    state = 'FAILED'
    error = None
    release_pin = None
    acquired_utc = None
    released_utc = None

    def guard():
        if stopped['signal'] is not None:
            raise Refused('root signal ' + str(stopped['signal']))
        if time.monotonic() >= release_by or utc() >= release_utc:
            raise Expired('fixed reservation expiry reached; no renewal')
        if fd is not None:
            value = os.fstat(fd)
            current = os.lstat(lock_path)
            require(stat.S_ISREG(value.st_mode) and stat.S_ISREG(current.st_mode)
                    and file_identity(value) == expected == file_identity(current),
                    'legacy maintenance pathname/inode changed')
            require(not os.get_inheritable(fd), 'keeper FD became inheritable')

    def check_capacity(label):
        nonlocal samples
        guard()
        sample = capacity(required_free)
        guard()
        samples += 1
        require(samples <= 160, 'bounded capacity sample count')
        records.write(f'capacity-{samples:03d}.json', {'phase': label, **sample})
        return sample

    try:
        records.write('start.json', {'schema': 'pro02-maintenance-sh-start-v1',
                      'runID': admission['runID'], 'sourceSHA256': admission['sourceSHA256'],
                      'admission': admission_pin,
                      'holder': identity, 'startedUTC': utc().isoformat(),
                      'expiresUTC': admission['expiresUTC'], 'requiredFreeBytes': required_free,
                      'producerInvocations': 0, 'nativeHandoffVerified': False})
        check_capacity('before-acquire')
        fd = os.open(lock_path, os.O_RDONLY | os.O_NOFOLLOW)
        os.set_inheritable(fd, False)
        guard()
        while True:
            guard()
            require(time.monotonic() < acquire_end, 'maintenance acquisition expired')
            try:
                fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
                held = True
                acquired_utc = utc().isoformat()
                break
            except OSError as exc:
                if exc.errno not in (errno.EACCES, errno.EAGAIN):
                    raise
                time.sleep(min(POLL_SECONDS, max(0, acquire_end - time.monotonic())))
        after = check_capacity('after-acquire')
        ready = records.write('ready.json', {'schema': 'pro02-maintenance-sh-ready-v1',
                              'runID': admission['runID'], 'sourceSHA256': admission['sourceSHA256'],
                              'admission': admission_pin,
                              'holder': identity, 'lock': admission['lockIdentity'],
                              'descriptor': fd, 'descriptorInheritable': False, 'modeHeld': 'SH',
                              'acquiredUTC': acquired_utc, 'expiresUTC': admission['expiresUTC'],
                              'capacity': after, 'nativeAdmissionGranted': False,
                              'nativeHandoffVerified': False})
        next_sample = time.monotonic() + CAPACITY_INTERVAL
        while True:
            guard()
            if time.monotonic() >= next_sample:
                check_capacity('while-held')
                next_sample = time.monotonic() + CAPACITY_INTERVAL
            release = committed_request(input_dir, 'release-request', uid)
            if release is not None:
                request, release_pin = release
                require(set(request) == {'schema', 'runID', 'readySHA256', 'holder', 'review'}
                        and request['schema'] == 'pro02-maintenance-sh-release-request-v1'
                        and request['runID'] == admission['runID']
                        and request['readySHA256'] == ready['sha256']
                        and request['holder'] == identity, 'release does not own this holder')
                review_pin = request['review']
                require(review_pin['path'] == str(input_dir / 'root-release-review.json'),
                        'release review leaf')
                review_body = read_regular(Path(review_pin['path']), uid, private=True)
                require(len(review_body) == review_pin['bytes']
                        and digest(review_body) == review_pin['sha256'], 'release review pin')
                review = json.loads(review_body)
                require(review['schema'] == 'pro02-maintenance-sh-root-release-review-v1'
                        and review['state'] == 'ROOT_REVIEWED_RELEASE_ONLY'
                        and review['runID'] == admission['runID']
                        and review['readySHA256'] == ready['sha256']
                        and review['holder'] == identity and review['reason'] in REASONS
                        and review['nativeAcceptanceGranted'] is False,
                        'explicit root release review required')
                require(parse_utc(acquired_utc) <= parse_utc(review['issuedUTC']) <= utc(),
                        'release review time')
                guard()
                state = 'RELEASED_ON_EXPLICIT_ROOT_REVIEW'
                break
            for number, phase in enumerate(PHASES, 1):
                stem = f'phase-{number:02d}-{phase}'
                message = committed_request(input_dir, stem, uid)
                if message is None:
                    continue
                request, request_pin = message
                if stem in seen_requests:
                    require(request_pin == seen_requests[stem], 'immutable phase request changed')
                    continue
                require(number == phase_number + 1, 'phase request out of order')
                require(set(request) == {'schema', 'runID', 'phase', 'readySHA256', 'holder',
                                        'nonce', 'issuedUTC', 'expiresUTC'}
                        and request['schema'] == 'pro02-maintenance-sh-phase-request-v1'
                        and request['runID'] == admission['runID'] and request['phase'] == phase
                        and request['readySHA256'] == ready['sha256'] and request['holder'] == identity
                        and re.fullmatch('[0-9a-f]{64}', request['nonce']) is not None
                        and request['nonce'] not in seen_nonces,
                        'phase request not bound to this holder')
                issued = parse_utc(request['issuedUTC'])
                expires = parse_utc(request['expiresUTC'])
                require(parse_utc(acquired_utc) <= issued <= utc() < expires
                        and expires <= min(issued + dt.timedelta(seconds=15),
                                           parse_utc(admission['expiresUTC'])),
                        'phase request freshness expired')
                sample = check_capacity('phase-' + phase)
                guard()
                records.write('ack-' + stem + '.json', {
                    'schema': 'pro02-maintenance-sh-phase-ack-v1', 'runID': admission['runID'],
                    'phase': phase, 'request': request_pin, 'nonce': request['nonce'],
                    'holder': identity, 'lock': admission['lockIdentity'], 'descriptor': fd,
                    'descriptorInheritable': False, 'modeHeld': 'SH', 'capacity': sample,
                    'acknowledgedUTC': utc().isoformat(), 'requestExpiresUTC': request['expiresUTC'],
                    'reservationExpiresUTC': admission['expiresUTC'],
                    'phaseAdmissionGranted': False, 'phaseExecuted': False})
                seen_requests[stem] = request_pin
                seen_nonces.add(request['nonce'])
                phase_number = number
            time.sleep(min(POLL_SECONDS, max(0, release_by - time.monotonic())))
    except Expired as exc:
        state = 'EXPIRED_RELEASED'
        error = str(exc)
    except BaseException as exc:
        state = 'FAILED_RELEASED'
        error = type(exc).__name__ + ': ' + str(exc)
    finally:
        # Closing this independent, non-inherited FD releases only this holder's SH.
        # Never unlock a duplicate and never signal any other process.
        if fd is not None:
            os.close(fd)
            fd = None
        released_utc = utc().isoformat()
        held = False
    if stopped['signal'] is not None:
        state = 'FAILED_RELEASED'
        error = 'root signal ' + str(stopped['signal'])
    result = {'schema': 'pro02-maintenance-sh-result-v1', 'state': state,
              'runID': admission['runID'], 'holder': identity, 'ready': ready,
              'admission': admission_pin,
              'acquiredUTC': acquired_utc, 'releasedUTC': released_utc,
              'expiresUTC': admission['expiresUTC'], 'elapsedSeconds': time.monotonic() - start_mono,
              'phaseAcknowledgements': phase_number, 'capacitySamples': samples,
              'explicitRootReleaseRequest': release_pin, 'signal': stopped['signal'], 'error': error,
              'maintenanceSHStillHeld': held, 'descriptorClosed': fd is None,
              'nativeHandoffVerified': False, 'phaseInvocations': 0, 'producerInvocations': 0,
              'cacheOrProducerEXAcquired': False, 'leaseAPIChanges': False,
              'requiresExternalTerminalForRootClosure': True}
    require(time.monotonic() < end, 'final receipt budget exhausted after descriptor close')
    records.write('result.json', result)
    return result


def main():
    require(len(sys.argv) == 2 and sys.platform == 'darwin'
            and os.getuid() == 501 and os.getgid() == 20, 'normal m1 Darwin invocation required')
    # Anchor before any input/proof reads; their elapsed time cannot renew either cap.
    mono = time.monotonic()
    now = utc()
    require(0 <= time.monotonic() - mono <= 1, 'entry clock bracket exceeded one second')
    path = Path(sys.argv[1])
    body = read_regular(path, 501, private=True)
    admission = json.loads(body)
    admission_pin = {'path': str(path), 'bytes': len(body), 'sha256': digest(body)}
    own_body = read_regular(Path(__file__).resolve(), 501, limit=65536)
    required, expires, acquire = validate_admission(admission, path, digest(own_body), now)
    end = min(mono + MAX_SECONDS, mono + (expires - now).total_seconds())
    acquire_end = min(end - FINAL_SECONDS, mono + ACQUIRE_SECONDS,
                      mono + (acquire - now).total_seconds())
    current_mono = time.monotonic()
    require(end - current_mono > FINAL_SECONDS and acquire_end > current_mono,
            'window expired before identity')
    identity = self_identity()
    output = BASE / ('maintenance-reservation-' + admission['runID'])
    stopped = {'signal': None}

    def stop(signum, _frame):
        stopped['signal'] = signum

    def alarm(_signum, _frame):
        raise Expired('absolute release deadline alarm')

    for signum in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(signum, stop)
    signal.signal(signal.SIGALRM, alarm)
    signal.setitimer(signal.ITIMER_REAL, max(0.001, end - FINAL_SECONDS - time.monotonic()))
    try:
        result = run_holder(admission, admission_pin, path.parent, output, required,
                            end, acquire_end, identity, stopped)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    print(json.dumps(result, sort_keys=True), flush=True)
    return 0 if result['state'] == 'RELEASED_ON_EXPLICIT_ROOT_REVIEW' and stopped['signal'] is None else 1


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (Refused, OSError, ValueError, KeyError) as failure:
        print(json.dumps({'state': 'ROOT_HOLDER_REFUSED_OR_INCOMPLETE',
                          'error': type(failure).__name__ + ': ' + str(failure),
                          'producerInvocations': 0, 'nativeAdmissionGranted': False}), flush=True)
        raise SystemExit(1)
