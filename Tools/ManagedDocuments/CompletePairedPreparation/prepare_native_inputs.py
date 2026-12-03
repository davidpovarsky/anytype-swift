#!/usr/bin/env python3
"""Future root-only static preparation. No process, service, SSH or native launch."""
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

G = Path('/mnt/development/projects/evidence/pro02-structural-complete-status-drain-http-20261202')
L = Path('/mnt/development/projects/evidence/pro02-structural-complete-loopback-plan-20261202')
OUT = G / 'native-runtime-r1-input'
NATIVE = '884f17a5450f3d2a384a9572fafb6a0f2a36ad61'
SWIFT = '6843cf2a012940d9048c97e52dbc99b5640eb812'
REQUEST = 'pro02-root-native-input-preparation-request-v1'
RECEIPT = 'pro02-root-native-input-preparation-receipt-v1'
MAX = 128 << 10
STOP = None

SOURCES = {
    'runner': (G / 'native-private-role-path-source-r1/draft/run_native_paired_bridge.py', 43899, '4c400bd9467f40bdd19960a365f885f494815e4ad50af335163478a90e16eed2'),
    'helper': (G / 'paired-direct-admission-preparation-source-r1/frozen/private_io.py', 15715, '9ff044fc5f47817e396271961042c89f8328c472f04b7aea39a62685657a5cf1'),
    'input': (G / 'native-private-role-path-source-r1/draft/runtime-input.template.json', 7014, '0cffb097a856a7ed65b7e4179da3e16642096b554f718cffe5d70fe9b2e67074'),
    'root': (G / 'native-private-role-path-source-r1/draft/root-admission.template.json', 1784, '45d8214be4a258c8f275c8229aa26ed8241b9f8758d430bb19b0fc29896656d0'),
    'swiftQualification': (G / 'swift-precompile-actual-r7-root-qualification-r1/root-compile-qualification.json', 3196, '290d04a509de100d0665317d7e6feb23ab9441276e54533d2c67134164d114e5'),
    'pairReview': (L / 'paired-private-role-path-root-source-review-r1/review.json', 3961, '301314e4c1bfe0df585823bd302a4c4e3480996614a14ea32da5977afd65e6e2'),
    'staticStage': (G / 'paired-direct-static-stage-actual-r1/original-mac-static-stage-receipt.json', 23624, '739ea5a5e3cbb186835d702f8f471482af1857b695077abe89c5a144f3e91c36'),
}


class Refused(Exception):
    pass


def need(value, code):
    if not value:
        raise Refused(code)


def budget():
    need(STOP is None or time.monotonic() < STOP, 'preparation-deadline-expired')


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


def fixed(row):
    return {'path': str(row[0]), 'bytes': row[1], 'sha256': row[2]}


def directory(path, private):
    need(path.is_absolute() and path.resolve() == path, 'canonical-directory-required')
    s = path.lstat()
    need(stat.S_ISDIR(s.st_mode) and s.st_uid == 1000, 'owned-directory-required')
    if private:
        need(not s.st_mode & 0o077, 'private-directory-required')
    else:
        # Original fixed shared evidence parent; never chmod or generalize this exception.
        need(path == G and stat.S_IMODE(s.st_mode) == 0o2775, 'original-evidence-parent-changed')


def read(row, private=False):
    budget()
    need(type(row) is dict and set(row) == {'path', 'bytes', 'sha256'} and
         type(row['bytes']) is int and 0 < row['bytes'] <= MAX and
         type(row['sha256']) is str and re.fullmatch('[0-9a-f]{64}', row['sha256']), 'closed-file-pin')
    p = Path(row['path'])
    need(p.is_absolute() and p.resolve() == p, 'canonical-file-required')
    if private:
        directory(p.parent, True)
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        need(stat.S_ISREG(before.st_mode) and before.st_uid == 1000 and before.st_nlink == 1 and
             before.st_size == row['bytes'] and not before.st_mode & (0o077 if private else 0o022),
             'owned-file-required')
        with os.fdopen(os.dup(fd), 'rb') as f:
            raw = f.read(MAX + 1)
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
    directory(path.parent, True)
    absent(path)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(fd, 'wb') as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    row = pin(path, raw)
    need(read(row, True) == raw, 'exclusive-write-readback')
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
    need(sys.platform.startswith('linux') and os.getuid() == os.geteuid() == 1000, 'original-ubuntu-owner-required')
    os.umask(0o077)
    STOP = time.monotonic() + 30
    self_row = {'path': str(Path(__file__).resolve()), 'bytes': Path(__file__).stat().st_size, 'sha256': a.self_sha256}
    read(self_row)
    request_row = {'path': a.request, 'bytes': Path(a.request).lstat().st_size, 'sha256': a.request_sha256}
    q = decode(read(request_row, True))
    need(type(q) is dict and set(q) == {'contract', 'state', 'controlSHA256', 'issuedUTC',
         'preparationDeadlineUTC', 'nativeOuterDeadlineUTC', 'sharedGateNotAfterUTC', 'minimumResources',
         'sourceReview', 'rootFreshPreflightReceipt', 'rootMacWindowReceipt', 'ownerCoordinationReceipt'}, 'closed-preparation-request')
    need(q['contract'] == REQUEST and q['state'] == 'ROOT_AUTHORIZED_ONE_STATIC_PREPARATION' and
         q['controlSHA256'] == a.self_sha256, 'explicit-root-preparation-required')
    now = datetime.now(timezone.utc)
    issued, expires, outer = (utc(q[k]) for k in ('issuedUTC', 'preparationDeadlineUTC', 'nativeOuterDeadlineUTC'))
    need(issued <= now < expires <= issued + timedelta(seconds=300) and
         485 < (outer - now).total_seconds() <= 1200, 'one-original-outer-window-required')
    STOP = min(STOP, time.monotonic() + (expires - now).total_seconds())
    not_after = q['sharedGateNotAfterUTC']
    if not_after is not None:
        need(now + timedelta(seconds=295) < utc(not_after) <= outer, 'precommitted-gate-bound')
    minimum = q['minimumResources']
    need(type(minimum) is dict and set(minimum) == {'freeDiskBytes', 'memoryAvailableKiB'} and
         type(minimum['freeDiskBytes']) is int and minimum['freeDiskBytes'] >= 2 << 30 and
         type(minimum['memoryAvailableKiB']) is int and minimum['memoryAvailableKiB'] >= 2 << 20,
         'original-resource-minimums-required')
    for role in ('sourceReview', 'rootFreshPreflightReceipt', 'rootMacWindowReceipt', 'ownerCoordinationReceipt'):
        need(type(decode(read(q[role]))) is dict, 'root-proof-object-required')
    bodies = {name: read(fixed(row)) for name, row in SOURCES.items()}
    stage = decode(bodies['staticStage'])
    need(stage['state'] == 'STATIC_FILES_STAGED_RETAINED_PROOFS_VERIFIED_NO_RUNTIME_ADMISSION' and
         stage['actualAdmissionFilesWritten'] == 0 and stage['runtimeCapacityAdmission'] is False,
         'static-stage-is-not-runtime-admission')
    inp, root = decode(bodies['input']), decode(bodies['root'])
    gate = {
        'contract': 'pro02-root-paired-one-attempt-custody-v1', 'state': 'FROZEN_INPUT_NOT_RUNTIME_RESULT',
        'nativeSourceCommit': NATIVE, 'swiftSourceCommit': SWIFT,
        'nativeController': fixed(SOURCES['runner']),
        'relaySHA256': 'a4abf04ad8ea23efc4569f4a956d59eb305c9c48d43518e1a8a52e9f1da61d37',
        'darwinSHA256': '938ebb68bb22f5b165d1627c2c37071117852e38e8e33906d602fe9c0940748a',
        'privateIOSHA256': SOURCES['helper'][2],
        'guardSHA256': 'a82b4be9d0a9f7d696f39d5ec93bcd6e84bff644b81bb64dbad073b83f38198f',
        'nativeCompiledPins': inp['compiledPins'], 'swiftCompileQualification': fixed(SOURCES['swiftQualification']),
        'pairSourceReview': fixed(SOURCES['pairReview']), 'macStaticStageReceipt': fixed(SOURCES['staticStage']),
        'preparationRequestSHA256': a.request_sha256,
        'rootProofs': {k: q[k] for k in ('sourceReview', 'rootFreshPreflightReceipt', 'rootMacWindowReceipt', 'ownerCoordinationReceipt')},
        'timing': {'nativeLaunchBoundSeconds': 360, 'nativeOuterDeadlineUTC': q['nativeOuterDeadlineUTC'],
                   'notAfterUTC': not_after, 'wholeDarwinSeconds': 120, 'strictRemainingSeconds': 295,
                   'postStartTargetSeconds': 60, 'automaticNinetyFallback': False, 'deadlineReset': False},
        'runtimeQualified': False, 'productionActivation': False,
    }
    gate_raw = data(gate)
    gate_pin = pin(OUT / 'shared-gate-input.json', gate_raw)
    inp.update(deadlineUTC=q['nativeOuterDeadlineUTC'], minimumResources=minimum, gateInput=gate_pin,
               rootFreshPreflightReceipt=q['rootFreshPreflightReceipt'],
               pairedSwiftArtifactQualification=fixed(SOURCES['swiftQualification']),
               pairedRelaySourceReview=fixed(SOURCES['pairReview']))
    inp['environment']['PINKHA_STRUCTURAL_COMPLETE_SWIFT_GATE_INPUT_SHA256'] = gate_pin['sha256']
    input_raw = data(inp)
    root.update(state='ADMITTED_ONE_NATIVE_PAIRED_SELECTOR', testInvocationsAuthorized=1,
                deadlineUTC=inp['deadlineUTC'], gateInputSHA256=gate_pin['sha256'], inputSHA256=sha(input_raw))
    root_raw = data(root)
    outputs = {
        'run_native_paired_bridge.py': bodies['runner'], 'private_io.py': bodies['helper'],
        'shared-gate-input.json': gate_raw, 'runtime-input.json': input_raw, 'root-admission.json': root_raw,
    }
    directory(G, False)
    for path in (OUT, G / 'native-runtime-r1', G / 'native-runtime-r1-private'):
        absent(path)
    need(not Path(request_row['path']).is_relative_to(OUT), 'request-must-precede-fresh-input-root')
    budget()
    OUT.mkdir(mode=0o700)
    directory(OUT, True)
    written = {}
    for name in ('run_native_paired_bridge.py', 'private_io.py', 'shared-gate-input.json', 'runtime-input.json'):
        written[name] = write(OUT / name, outputs[name])
    # This copy is static preparation custody, never a native input/start/result.
    receipt = {'contract': RECEIPT, 'state': 'STATIC_INPUTS_CREATED_REQUIRES_ROOT_DISPATCH',
               'createdUTC': datetime.now(timezone.utc).isoformat(), 'control': self_row, 'request': request_row,
               'staticInput': inp, 'sharedGate': gate, 'files': {**written, 'root-admission.json': pin(OUT / 'root-admission.json', root_raw)},
               'nativeInvocations': 0, 'runtimeQualification': False,
               'rootAdmissionWrittenLast': True, 'requiresZeroExitAndAllFileReadback': True}
    receipt_pin = write(OUT / 'pre-native-preparation.json', data(receipt))
    # Native admission is last. Any failure retains this attempt; never repair/reuse it automatically.
    budget()
    write(OUT / 'root-admission.json', root_raw)
    print(json.dumps({'state': 'STATIC_INPUTS_PREPARED_NO_NATIVE_LAUNCH', 'receipt': receipt_pin,
                      'nativeInvocations': 0, 'runtimeQualified': False}, sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        code = str(error) if isinstance(error, Refused) else 'preparation-refused'
        print(json.dumps({'state': 'REFUSED_NO_RETRY', 'code': code}), file=sys.stderr)
        raise SystemExit(1)
