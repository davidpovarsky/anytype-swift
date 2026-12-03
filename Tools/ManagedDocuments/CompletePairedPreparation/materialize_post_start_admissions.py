#!/usr/bin/env python3
"""Future root-only serializer after a real native start; never launches a process."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import time

M = Path('/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor')
I, C = M / 'complete-direct-mac-r2-input', M / 'complete-direct-mac-r1-control'
G = Path('/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202')
GI = G / 'native-runtime-r2-input'
PRIVATE = M / 'complete-direct-mac-r2-private'
EXPORT = I / 'google-host-admission-export'
MAX = 128 << 10
STOP = None
PRE_CONTROL = (12494, 'cca5e6730d23fcf9ff41f4a184a74fdd9ffb7f8f488efc484ea09730d4a098b7')
NATIVE = '884f17a5450f3d2a384a9572fafb6a0f2a36ad61'
SWIFT = '6843cf2a012940d9048c97e52dbc99b5640eb812'
TEMPLATES = {
    'nativeRoot': (1784, 'c4a28667c4421d7bdec3e0680f83e721250ed0758fc236d79cc9a78c9533c493'),
    'googleHost': (736, 'b637f8c6438255ca5657baa05bc0ee5059255a34a4ecdeecc517e3fede67c8c1'),
    'darwinHost': (666, 'ba0cac5c8c83ba6a4dfab0392479725b10380555634c5f3369b22b336371e64c'),
    'darwinRuntime': (3310, 'dd251fc15a30af0a6c3092760656cb8efe3a2eac080fa30c86e3c322ecb32fdb'),
    'relay': (3500, '1c20ae9259a4491142af459393793d07b8cf217f5d16c8a5c9fb614fd9b49057'),
}
CONTROLS = {
    'relay_darwin_one_hop.py': (44693, '00c1196a6a2ac9700562e86558ae222013c9a3e7153077264d4e339093d17aa3'),
    'run_precompiled_darwin.py': (42333, '6d86c308fb0791162622afe08d9386c4c42a9bbc29e9d58e451b84fa07d21136'),
    'private_io.py': (15715, '9ff044fc5f47817e396271961042c89f8328c472f04b7aea39a62685657a5cf1'),
    'owned_producer_guard.py': (25482, 'a82b4be9d0a9f7d696f39d5ec93bcd6e84bff644b81bb64dbad073b83f38198f'),
}
# Append-only control/template aliases; original C/I files remain untouched.
CONTROL_FILENAMES = {
    'relay_darwin_one_hop.py': 'relay_darwin_one_hop_r2.py',
    'run_precompiled_darwin.py': 'run_precompiled_darwin_r2.py',
}
TEMPLATE_FILENAMES = {
    'darwinRuntime': 'darwinRuntime.r2.template.json',
    'relay': 'relay.r2.template.json',
}
# This is the unchanged historical 17-written/42-retained stage receipt.
# New aliases are checked directly below; it is not new-stage evidence.
STAGE = {'path': str(M / 'complete-direct-mac-r1-input/static-stage-receipt.json'), 'bytes': 23624,
         'sha256': '739ea5a5e3cbb186835d702f8f471482af1857b695077abe89c5a144f3e91c36'}


class Refused(Exception):
    pass


def need(value, code):
    if not value:
        raise Refused(code)


def budget():
    need(STOP is None or time.monotonic() < STOP, 'post-start-preparation-window-exhausted')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def data(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def decode(raw):
    def unique(rows):
        result = {}
        for key, value in rows:
            need(key not in result, 'duplicate-json-key')
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(Refused('nonfinite-json')))


def pin(path, raw):
    return {'path': str(path), 'bytes': len(raw), 'sha256': sha(raw)}


def directory(path, private=True):
    need(path.is_absolute() and path.resolve() == path, 'canonical-directory-required')
    s = path.lstat()
    need(stat.S_ISDIR(s.st_mode) and s.st_uid == 501 and
         not s.st_mode & (0o077 if private else 0o022), 'owned-directory-required')
    return {'path': str(path), 'uid': s.st_uid, 'mode': oct(stat.S_IMODE(s.st_mode)),
            'device': s.st_dev, 'inode': s.st_ino}


def read(row, owner=501, private=True, maximum=MAX):
    budget()
    need(type(row) is dict and set(row) == {'path', 'bytes', 'sha256'} and
         type(row['bytes']) is int and 0 < row['bytes'] <= maximum and
         type(row['sha256']) is str and re.fullmatch('[0-9a-f]{64}', row['sha256']), 'closed-file-pin')
    p = Path(row['path'])
    need(p.is_absolute() and p.resolve() == p, 'canonical-file-required')
    if private:
        directory(p.parent)
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        need(stat.S_ISREG(before.st_mode) and before.st_uid == owner and before.st_nlink == 1 and
             before.st_size == row['bytes'] and not before.st_mode & (0o077 if private else 0o022),
             'owned-file-required')
        with os.fdopen(os.dup(fd), 'rb') as f:
            raw = f.read(maximum + 1)
        after = os.fstat(fd)
        names = ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns', 'st_ctime_ns', 'st_nlink', 'st_mode', 'st_uid')
        need(all(getattr(before, k) == getattr(after, k) for k in names) and
             len(raw) == row['bytes'] and sha(raw) == row['sha256'], 'file-changed')
        budget()
        return raw
    finally:
        os.close(fd)


def absent(path):
    need(not path.exists() and not path.is_symlink(), 'exclusive-destination-required')


def write(path, raw):
    budget()
    need(0 < len(raw) <= MAX, 'output-size-bound')
    directory(path.parent)
    absent(path)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(fd, 'wb') as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    row = pin(path, raw)
    need(read(row) == raw, 'exclusive-write-readback')
    dfd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(dfd)
    finally:
        os.close(dfd)
    return row


def utc(value):
    need(type(value) is str and len(value) <= 64, 'explicit-utc-required')
    d = datetime.fromisoformat(value)
    need(d.tzinfo is not None and d.utcoffset() == timedelta(0), 'utc-offset-required')
    return d


def main():
    global STOP
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--request', required=True)
    p.add_argument('--request-sha256', required=True)
    p.add_argument('--self-sha256', required=True)
    a = p.parse_args()
    need(sys.platform == 'darwin' and os.getuid() == os.geteuid() == 501, 'normal-m1-owner-required')
    os.umask(0o077)
    sys.dont_write_bytecode = True
    STOP = time.monotonic() + 30
    self_row = {'path': str(Path(__file__).resolve()), 'bytes': Path(__file__).stat().st_size, 'sha256': a.self_sha256}
    read(self_row)
    request_row = {'path': a.request, 'bytes': Path(a.request).lstat().st_size, 'sha256': a.request_sha256}
    q = decode(read(request_row))
    need(type(q) is dict and set(q) == {'contract', 'state', 'controlSHA256', 'issuedUTC', 'preparationDeadlineUTC',
         'sourceReview', 'preNativePreparationReceipt', 'nativeInput', 'nativeStart', 'ownerCoordinationReceipt',
         'rootMacWindowReceipt', 'incrementalDiskBytes', 'systemMarginBytes', 'remainingPeerGrowthBytes'}, 'closed-post-start-request')
    need(q['contract'] == 'pro02-root-post-start-preparation-request-v1' and
         q['state'] == 'ROOT_AUTHORIZED_ONE_POST_START_MATERIALIZATION' and
         q['controlSHA256'] == a.self_sha256, 'explicit-post-start-root-authorization-required')
    now = datetime.now(timezone.utc)
    issued, expires = utc(q['issuedUTC']), utc(q['preparationDeadlineUTC'])
    need(issued <= now < expires <= issued + timedelta(seconds=300), 'fresh-root-preparation-request-required')
    STOP = min(STOP, time.monotonic() + (expires - now).total_seconds())
    for key in ('sourceReview', 'ownerCoordinationReceipt', 'rootMacWindowReceipt'):
        need(type(decode(read(q[key], private=False))) is dict, 'root-proof-object-required')
    need(type(q['incrementalDiskBytes']) is int and q['incrementalDiskBytes'] == 512 << 20 and
         type(q['systemMarginBytes']) is int and q['systemMarginBytes'] == 5 << 30 and
         type(q['remainingPeerGrowthBytes']) is int and q['remainingPeerGrowthBytes'] == 2 << 30,
         'original-explicit-cap-floor-and-peer-bounds-required')
    for key, name in (('preNativePreparationReceipt', 'pre-native-preparation.json'),
                      ('nativeInput', 'native-input.json'), ('nativeStart', 'native-start.json')):
        need(type(q[key]) is dict and q[key].get('path') == str(I / name), 'fixed-actual-copy-role')
    pre = decode(read(q['preNativePreparationReceipt']))
    need(type(pre) is dict and set(pre) == {'contract', 'state', 'createdUTC', 'control', 'request', 'staticInput',
         'sharedGate', 'files', 'nativeInvocations', 'runtimeQualification', 'rootAdmissionWrittenLast',
         'requiresZeroExitAndAllFileReadback'} and
         pre['contract'] == 'pro02-root-native-input-preparation-receipt-v1' and
         pre['state'] == 'STATIC_INPUTS_CREATED_REQUIRES_ROOT_DISPATCH' and
         pre['nativeInvocations'] == 0 and pre['runtimeQualification'] is False and
         pre['rootAdmissionWrittenLast'] is True and pre['requiresZeroExitAndAllFileReadback'] is True and
         (pre['control']['bytes'], pre['control']['sha256']) == PRE_CONTROL, 'original-preparation-custody-required')
    stage = decode(read(STAGE))
    need(stage['state'] == 'STATIC_FILES_STAGED_RETAINED_PROOFS_VERIFIED_NO_RUNTIME_ADMISSION' and
         stage['runtimeCapacityAdmission'] is False and stage['actualAdmissionFilesWritten'] == 0 and
         len(stage['writtenFiles']) == 17 and len(stage['retainedReadOnlyFiles']) == 42,
         'original-static-custody-required')
    templates = {name: decode(read({'path': str(I / 'templates-non-admitted' / TEMPLATE_FILENAMES.get(name, name + '.template.json')),
                 'bytes': row[0], 'sha256': row[1]})) for name, row in TEMPLATES.items()}
    control_raw = {name: read({'path': str(C / CONTROL_FILENAMES.get(name, name)), 'bytes': row[0], 'sha256': row[1]})
                   for name, row in CONTROLS.items()}
    relay, runtime = templates['relay'], templates['darwinRuntime']
    native_root = templates['nativeRoot']
    gate, static = pre['sharedGate'], pre['staticInput']
    need(type(gate) is dict and gate['contract'] == 'pro02-root-paired-one-attempt-custody-v1' and
         gate['state'] == 'FROZEN_INPUT_NOT_RUNTIME_RESULT' and gate['nativeSourceCommit'] == NATIVE and
         gate['swiftSourceCommit'] == SWIFT and gate['runtimeQualified'] is False and
         gate['productionActivation'] is False and gate['preparationRequestSHA256'] == pre['request']['sha256'],
         'same-original-root-gate-required')
    need(set(gate['timing']) == {'nativeLaunchBoundSeconds', 'nativeOuterDeadlineUTC', 'notAfterUTC',
         'wholeDarwinSeconds', 'strictRemainingSeconds', 'postStartTargetSeconds', 'automaticNinetyFallback', 'deadlineReset'} and
         gate['timing']['nativeLaunchBoundSeconds'] == 360 and gate['timing']['wholeDarwinSeconds'] == 120 and
         gate['timing']['strictRemainingSeconds'] == 295 and gate['timing']['postStartTargetSeconds'] == 60 and
         gate['timing']['automaticNinetyFallback'] is False and gate['timing']['deadlineReset'] is False,
         'same-precommitted-timing-required')
    gate_pin = pin(GI / 'shared-gate-input.json', data(gate))
    need(static['gateInput'] == gate_pin and static['deadlineUTC'] == gate['timing']['nativeOuterDeadlineUTC'] and
         static['contract'] == 'pro02-complete-paired-native-runtime-preparation-v1' and
         static['runtimeDispatchAuthorized'] is False and static['testInvocationsAuthorized'] == 0,
         'same-static-preparation-input')
    native_root.update(state='ADMITTED_ONE_NATIVE_PAIRED_SELECTOR', testInvocationsAuthorized=1,
                       deadlineUTC=static['deadlineUTC'], gateInputSHA256=gate_pin['sha256'], inputSHA256=sha(data(static)))
    expected_files = {
        'run_native_paired_bridge.py': {'path': str(GI / 'run_native_paired_bridge.py'),
            'bytes': 43899, 'sha256': '6578f6fd9d24fe7cc91fe4475d66530b476c6fb26b508d22f036d4ad7abb2b21'},
        'private_io.py': {'path': str(GI / 'private_io.py'), 'bytes': CONTROLS['private_io.py'][0],
            'sha256': CONTROLS['private_io.py'][1]},
        'shared-gate-input.json': gate_pin,
        'runtime-input.json': pin(GI / 'runtime-input.json', data(static)),
        'root-admission.json': pin(GI / 'root-admission.json', data(native_root)),
    }
    need(pre['files'] == expected_files, 'preparation-file-closure')
    start_raw, input_raw = read(q['nativeStart']), read(q['nativeInput'])
    start, actual = decode(start_raw), decode(input_raw)
    original_end = utc(start['nativeDeadlineUTC'])
    effective = start['nativeDeadlineUTC']
    if gate['timing']['notAfterUTC'] is not None and utc(gate['timing']['notAfterUTC']) < original_end:
        effective = gate['timing']['notAfterUTC']
    end, launched = utc(effective), utc(start['startedUTC'])
    relay.update(state='ADMITTED_RUNTIME_ONCE', nativeStart=q['nativeStart'], nativeInput=q['nativeInput'],
                 nativeDeadlineUTC=start['nativeDeadlineUTC'], deadlineUTC=effective,
                 nativeGateInputSHA256=gate_pin['sha256'], ownerCoordinationReceipt=q['ownerCoordinationReceipt'])
    # At future admitted preparation only: load immutable definitions, call ONLY the original pure join.
    # No relay main/load, process owner, transport, helper, runtime or native main is called here.
    ns = {'__name__': 'original_b593_pure_launch_custody', '__file__': str(C / CONTROL_FILENAMES['relay_darwin_one_hop.py'])}
    exec(compile(control_raw['relay_darwin_one_hop.py'], ns['__file__'], 'exec'), ns)
    ns['verify_native_launch'](start_raw, input_raw, relay)
    extra = {'createdUTC', 'sourceBefore', 'processes', 'sameSelectorGuard', 'privateInputFenceBefore',
             'resourcesBefore', 'realUserData'}
    expected = {**static, 'contract': 'pro02-original-complete-paired-native-runtime-input-v1',
                'testInvocationsAuthorized': 1, 'runtimeDispatchAuthorized': True,
                'recompileAuthorized': False, 'serviceMutationAuthorized': False, 'realUserData': False}
    need(set(actual) == set(static) | extra and all(data(actual[k]) == data(v) for k, v in expected.items()),
         'actual-dispatched-input-must-preserve-whole-static-input')
    need(end <= utc(static['deadlineUTC']) - timedelta(seconds=125), 'same-native-outer-reserve')
    now = datetime.now(timezone.utc)
    age, left = (now - launched).total_seconds(), (end - now).total_seconds()
    need(0 <= age <= 60 and left > 295, 'strict-useful-post-start-window-required')
    STOP = min(STOP, time.monotonic() + 60 - age, time.monotonic() + left - 295)
    for name in ('python', 'ssh'):
        row = stage[name]
        value = {k: row[k] for k in ('path', 'bytes', 'sha256')}
        read(value, owner=row['uid'], private=False, maximum=512 << 20)
        relay['mac'][name] = value
    need(Path(sys.executable).resolve() == Path(relay['mac']['python']['path']) and
         Path('/usr/bin/ssh').resolve() == Path(relay['mac']['ssh']['path']), 'same-original-python-ssh')
    relay['google']['aliasMetadata'] = stage['aliasMetadata']
    read(relay['nativeCompileQualification'])
    read(runtime['rootCompileQualification'])
    read(runtime['artifactManifest'])
    runtime.update(state='ADMITTED_RUNTIME_ONCE', nativeGateInputSHA256=gate_pin['sha256'])
    runtime['reservation'].update(deadlineUTC=effective, incrementalDiskBytes=q['incrementalDiskBytes'],
                                  systemMarginBytes=q['systemMarginBytes'],
                                  remainingPeerGrowthBytes=q['remainingPeerGrowthBytes'],
                                  ownerCoordinationReceipt=q['ownerCoordinationReceipt'])
    needed = q['incrementalDiskBytes'] + q['systemMarginBytes'] + q['remainingPeerGrowthBytes']
    free = os.statvfs(M)
    free_bytes = free.f_bavail * free.f_frsize
    need(free_bytes >= needed, 'current-disk-does-not-cover-root-peer-reservation')
    for name in ('googleHost', 'darwinHost'):
        templates[name].update(state='ADMITTED_RUNTIME_ONCE', deadlineUTC=effective, gateInputSHA256=gate_pin['sha256'])
    google_raw, host_raw, runtime_raw = (data(templates[name]) for name in ('googleHost', 'darwinHost', 'darwinRuntime'))
    google_final_pin = pin(GI / 'google-host-admission.json', google_raw)
    relay['google']['hostAdmission'] = google_final_pin
    relay['mac']['hostAdmission'] = pin(I / 'darwin-host-admission.json', host_raw)
    relay['darwin']['runtimeAdmission'] = pin(I / 'darwin-runtime-admission.json', runtime_raw)
    relay_raw = data(relay)
    payloads = [(EXPORT / 'google-host-admission.json', google_raw),
                (I / 'darwin-host-admission.json', host_raw),
                (I / 'darwin-runtime-admission.json', runtime_raw), (I / 'relay-admission.json', relay_raw)]
    directory(I)
    directory(M, False)
    receipt_path = I / 'post-start-preparation-receipt.json'
    for path in (PRIVATE, EXPORT, M / 'complete-direct-mac-r2-evidence', M / 'complete-status-drain-runtime-r2',
                 receipt_path, *(path for path, _ in payloads)):
        absent(path)
    budget()
    PRIVATE.mkdir(mode=0o700)
    private_created = directory(PRIVATE)
    need(not any(PRIVATE.iterdir()), 'fresh-private-root-must-be-empty')
    EXPORT.mkdir(mode=0o700)
    directory(EXPORT)
    outputs = [write(path, raw) for path, raw in payloads]
    budget()
    now = datetime.now(timezone.utc)
    need(0 <= (now - launched).total_seconds() <= 60 and (end - now).total_seconds() > 295,
         'strict-window-lost-during-materialization')
    need(not any(PRIVATE.iterdir()), 'private-protocol-files-must-remain-absent')
    receipt = {
        'contract': 'pro02-root-post-start-preparation-receipt-v1',
        'state': 'MATERIALIZED_REQUIRES_GOOGLE_COPY_READBACK_AND_ROOT_RELAY_DISPATCH',
        'createdUTC': now.isoformat(), 'control': self_row, 'request': request_row,
        'preNativePreparationReceipt': q['preNativePreparationReceipt'], 'nativeStart': q['nativeStart'],
        'nativeInput': q['nativeInput'], 'gateInputSHA256': gate_pin['sha256'],
        'nativeStartedUTC': start['startedUTC'], 'nativeDeadlineUTC': start['nativeDeadlineUTC'],
        'effectiveDeadlineUTC': effective, 'remainingSecondsAtReceipt': (end - now).total_seconds(),
        'elapsedSinceNativeStartSeconds': (now - launched).total_seconds(), 'outputs': outputs,
        'googleHostAdmissionCopy': {'localExport': outputs[0], 'requiredGoogleDestination': google_final_pin,
            'installedOrReadBackOnGoogle': False}, 'createdEmptyPrivateRoot': private_created,
        'observedFreeDiskBytes': free_bytes, 'requiredDiskBytes': needed,
        'reservation': runtime['reservation'],
        'rootSourceReview': q['sourceReview'], 'rootMacWindowReceipt': q['rootMacWindowReceipt'],
        'ownerCoordinationReceipt': q['ownerCoordinationReceipt'], 'staticStageReceipt': STAGE,
        'nativeInvocations': 0, 'relayInvocations': 0, 'SwiftInvocations': 0,
        'privateProtocolBytesRead': 0, 'runtimeQualified': False,
        'remainingGateScope': 'Strict >295 here only; root rechecks before dispatch. Frozen b593 independently uses >=295 immediately before Darwin.',
    }
    receipt_pin = write(receipt_path, data(receipt))
    print(json.dumps({'state': receipt['state'], 'receipt': receipt_pin,
                      'googleHostAdmissionCopy': receipt['googleHostAdmissionCopy'],
                      'nativeDeadlineUTC': receipt['nativeDeadlineUTC'], 'effectiveDeadlineUTC': effective,
                      'runtimeQualified': False}, sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        code = str(error) if isinstance(error, Refused) else 'post-start-preparation-refused'
        print(json.dumps({'state': 'REFUSED_NO_RETRY', 'code': code}), file=sys.stderr)
        raise SystemExit(1)
