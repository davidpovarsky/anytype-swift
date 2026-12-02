#!/usr/bin/env python3
"""SOURCE ONLY: finite Darwin Foundation successor of the original R1/R2 runners.

No default action, transfer, allocation, dependency update, or automatic retry.
Resolve and test are separately admitted invocations. The generated Integration
lock must be reviewed before a test admission can name its exact hash.
"""
from pathlib import Path, PurePosixPath
from datetime import datetime, timezone
import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
import platform
import pwd
import re
import shutil
import signal
import stat
import subprocess
import time
import zipfile

WORKSPACE = Path('/Users/m1/builds/pro02-unified-documents-sdk-20261201')
EVIDENCE_PARENT = Path('/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor')
SOURCE = 'b52798514458e719101e4b55402c782aedc6a84a'
ARCHIVE_SHA = 'b53eda6f574d894f5d1a571fbe7706b04f6b2d5bc9c8bf4987e513044bd48c56'
MANIFEST_SHA = 'dd6e0eb6394a61e4700c1a79f63611fed8c7d7a57b963c8fcf7a3071f735dadd'
R1_SHA = '0790a48f3eeb5915fd4c22a0dce57a9ac8a50df1a5e69cc252c61826e45cb7f2'
R2_SHA = '7a70935b6bca5cb17660ffa6bdf1a421b8383f64d86c5e132f5a2f3e6c3ee275'
OLD_CORE = '414e0d3e95d53509381d233a23fcdd28ef24167a'
CORE = '6da2de8fdc8eb8961f7b331d5ffbb3cf2737b5de'
ROOTS = ('Modules/PinkhaAnyEngine/', 'Modules/PinkhaAnyIntegration/',
         'Modules/PinkhaAnyHost/', 'Modules/PinkhaKit/')
LOCK = 'Modules/PinkhaAnyIntegration/Package.resolved'
ROLES = ('beforeRead', 'captureRequest', 'capture', 'prepared', 'stored', 'read', 'collisionRead')
EXPORTER = 'TestTorahQuoteNativeSourceReaderDowngradeAndRevocation'
DEPENDENCIES = {'swift-asn1': '917b472dbe53ba699cbb0495f9a95a084bc6364d',
                'swift-crypto': 'e8d6eba1fef23ae5b359c46b03f7d94be2f41fed',
                'TorahInspectorKit': CORE}
PHASES = (
    ('engine-four', 'PinkhaAnyEngine', 'xctest', (
        'AnyTorahQuoteWireTests/testExactSourceVariantsPreserveUTF8AndOpaqueBytes',
        'AnyTorahQuoteWireTests/testCompleteNativeEffectsRetainVariantsAndRejectBrokenClosure',
        'AnyAwaitedSSELifetimeTests/testCancelledObservationJoinsHeldCallbackAndClosesOriginalTransport',
        'AnyAwaitedSSELifetimeTests/testAccountChangedAtFrameDeliveryClosesTransportWithoutCallingConsumer')),
    ('integration-five', 'PinkhaAnyIntegration', 'swift-testing', (
        'AnyTorahTaggedListingTests/taggedListingPreservesAllCarriersAndRefusesLegacyReadAndMutation',
        'AnyTorahJoinedListingTests/movingReadinessRetriesWholeCaptureBeforePublishingCanonicalRecords',
        'AnyTorahJoinedListingTests/continuouslyMovingReadinessRefusesInsteadOfReturningPartialOrPolling',
        'AnyTorahJoinedListingTests/sameReadinessWithDifferentOriginalClosureIsRejected',
        'AnyTorahJoinedListingTests/incompleteCompoundReadCannotBecomeCanonicalOnlySuccess')),
    ('host-three', 'PinkhaAnyHost', 'xctest', (
        'NativeTorahQuoteContractTests/testCaptureUsesOriginalLiteralDirectionAndUTF16Selection',
        'NativeTorahQuoteContractTests/testCompleteReadJoinsNativeOutcomesAndFinalBirths',
        'NativeTorahQuoteJournalTests/testFirstIntentAndACKRemainImmutableAcrossProtectedReopen')))


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def remaining(deadline, maximum):
    # Preserve 30 seconds for the original TERM20/KILL10 child-group drain.
    seconds = deadline - time.time() - 35
    require(seconds > 0, 'owned-invocation-deadline-exhausted')
    return min(maximum, seconds)


def read_file(path, maximum=64 * 1024 * 1024):
    p = Path(path)
    require(p.is_absolute() and p.resolve() == p, 'noncanonical-input-path')
    s = p.lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_size <= maximum, 'invalid-input-file')
    return p.read_bytes()


def pinned(row, maximum=64 * 1024 * 1024):
    require(set(row) == {'path', 'bytes', 'sha256'}, 'invalid-pinned-file-role')
    b = read_file(row['path'], maximum)
    require(len(b) == row['bytes'] and sha(b) == row['sha256'], 'pinned-input-mismatch')
    return b


def write_json(path, value):
    with path.open('x', encoding='utf-8') as f:
        json.dump(value, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write('\n'); f.flush(); os.fsync(f.fileno())
    path.chmod(0o600)


def load_original(name, path, expected):
    require(sha(read_file(path)) == expected, 'original-controller-changed')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # Original __main__ guard prevents dispatch.
    return module


def native_corpus(admission):
    """Join actual native input/result/export; no invented successful corpus."""
    native = admission['native']
    i = json.loads(pinned(native['input']))
    r = json.loads(pinned(native['result']))
    # This is the separate exact root review artifact, not a capability or an
    # alternate native receipt. Its hash is explicitly named by root admission.
    pinned(native['rootReview'])
    require(native['rootReviewAccepted'] is True, 'native-root-review-missing')
    require(i['contract'] == 'pinkha-torah-native-gate-input-v1' and
            r['contract'] == 'pinkha-torah-native-gate-result-v1', 'unknown-native-gate-schema')
    require(r['source'] == i['source'] and r['inputSHA256'] == native['input']['sha256'] and
            r['runnerSHA256'] == i['runnerSHA256'], 'native-source-input-disagreement')
    expected = [x['selector'] for x in i['selections']]
    require(len(expected) == len(set(expected)) and EXPORTER in expected, 'native-exporter-not-selected')
    require(r['state'] == 'PASS_REQUIRES_ROOT_REVIEW' and r['exactSelectionPassed'] is True and
            r['sourceAndAllTenLocksUnchanged'] is True and not r['unexecutedPhases'] and
            not r['failedMethods'] and not r['skippedMethods'], 'native-gate-not-successful')
    require(sorted(r['startedMethods']) == sorted(r['passedMethods']) == sorted(expected),
            'native-selection-incomplete')
    require(len(r['phases']) == len(i['phases']), 'native-phase-closure-incomplete')
    for actual, planned in zip(r['phases'], i['phases']):
        require(actual['id'] == planned['id'] and actual['state'] == 'PASS' and
                actual['exitCode'] == 0 and actual['exactSelectionPassed'] is True and
                actual['sourceAndLocksUnchanged'] is True and not actual['timedOut'] and
                actual['ownedGroupDrain']['drained'] is True and not actual['dataRaceReported'],
                'native-phase-not-qualified')
    manifest_bytes = pinned(native['vectorsManifest'], 1024 * 1024)
    m = json.loads(manifest_bytes)
    require(set(m) == {'contract', 'sourceCommit', 'gateInputSHA256', 'selection', 'networkID', 'files'},
            'native-vector-manifest-fields')
    require(m['contract'] == 'pinkha-torah-swift-native-vectors-v1' and
            m['sourceCommit'] == i['source'] and m['gateInputSHA256'] == native['input']['sha256'] and
            m['selection'] == [EXPORTER] and [x['role'] for x in m['files']] == list(ROLES),
            'native-vector-scope-mismatch')
    require(r['publicVectors']['state'] ==
            'NATIVE_MANIFEST_AND_SEVEN_FILES_VERIFIED_REQUIRES_GATE_RESULT_REVIEW' and
            r['publicVectors']['manifestSHA256'] == sha(manifest_bytes), 'native-result-export-mismatch')
    root = Path(native['vectorsManifest']['path']).parent
    require({p.name for p in root.iterdir()} == {x + '.json' for x in ROLES} | {'manifest.json'},
            'unexpected-native-vector-file')
    total = 0
    for row in m['files']:
        require(set(row) == {'role', 'path', 'bytes', 'sha256'} and
                row['path'] == row['role'] + '.json', 'native-vector-role-path')
        b = pinned({'path': str(root / row['path']), 'bytes': row['bytes'], 'sha256': row['sha256']},
                   12 * 1024 * 1024)
        total += len(b)
    require(total <= 64 * 1024 * 1024, 'native-corpus-too-large')
    return m


def source_packet(admission):
    b = pinned(admission['sourceManifest'], 1024 * 1024)
    z = pinned(admission['sourceArchive'], 4 * 1024 * 1024)
    require(sha(b) == MANIFEST_SHA and sha(z) == ARCHIVE_SHA, 'wrong-swift-source-packet')
    m = json.loads(b)
    require(m['sourceCommit'] == SOURCE and tuple(m['roots']) == ROOTS and
            m['entryCount'] == 491 and m['sourceBytes'] == 5599857, 'swift-source-closure-mismatch')
    rows = {x['path']: x for x in m['entries']}
    require(len(rows) == 491, 'duplicate-swift-source-path')
    with zipfile.ZipFile(admission['sourceArchive']['path']) as archive:
        require(len(archive.namelist()) == len(rows) and set(archive.namelist()) == set(rows),
                'archive-path-closure-mismatch')
        for name, row in rows.items():
            p = PurePosixPath(name)
            require(not p.is_absolute() and '..' not in p.parts and name.startswith(ROOTS) and
                    row['mode'] in ('100644', '100755'), 'unsupported-source-entry')
            data = archive.read(name)
            require(len(data) == row['bytes'] and sha(data) == row['sha256'] and
                    hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == row['gitBlob'],
                    'source-body-or-original-git-blob-mismatch')
    return m, rows


def inventory():
    """Only the four owned package roots; no global app/cache inventory."""
    result = []
    for relative in ROOTS:
        base = WORKSPACE / relative
        require(base.is_dir() and base.resolve() == base, 'workspace-root-missing-or-symlink')
        for current, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d != '.swiftpm' and not d.startswith('.build')]
            require(all(not (Path(current) / d).is_symlink() for d in dirs), 'source-directory-symlink')
            for name in files:
                p = Path(current) / name
                s = p.lstat()
                require(p.resolve() == p and stat.S_ISREG(s.st_mode) and s.st_uid == 501,
                        'source-symlink-special-file-or-owner-change')
                data = p.read_bytes()
                result.append({'path': str(p.relative_to(WORKSPACE)), 'bytes': len(data), 'sha256': sha(data),
                               'mode': '100755' if s.st_mode & 0o111 else '100644'})
    return sorted(result, key=lambda x: x['path'])


def verify_source(rows, derived_lock=None):
    actual = {x['path']: x for x in inventory()}
    require(set(actual) == set(rows), 'unexpected-or-missing-owned-source-requires-review')
    for name, original in rows.items():
        wanted = derived_lock if name == LOCK and derived_lock is not None else original
        require(all(actual[name][key] == wanted[key] for key in ('bytes', 'sha256', 'mode')),
                'installed-source-drift:' + name)
    return {'sourceCommit': SOURCE, 'verifiedFiles': 491,
            'derivedIntegrationLockSHA256': derived_lock['sha256'] if derived_lock else None,
            'inventorySHA256': sha(json.dumps(list(actual.values()), sort_keys=True).encode())}


def materialize(admission, rows, evidence):
    baseline = json.loads(pinned(admission['workspaceBaseline'], 2 * 1024 * 1024))
    require(baseline['contract'] == 'pro02-torah-foundation-workspace-baseline-v1' and
            baseline['workspace'] == str(WORKSPACE) and tuple(baseline['roots']) == ROOTS,
            'missing-reviewed-workspace-baseline')
    current = inventory()
    require(current == baseline['entries'], 'workspace-preimage-changed')
    require(set(x['path'] for x in current).issubset(rows), 'owned-old-file-removal-not-authorized')
    with zipfile.ZipFile(admission['sourceArchive']['path']) as source, zipfile.ZipFile(
            evidence / 'previous-owned-source.zip', 'x', compression=zipfile.ZIP_DEFLATED) as backup:
        for name, row in rows.items():
            target = WORKSPACE / name
            require(target.resolve() == target, 'source-path-escape')
            data = source.read(name)
            if target.exists():
                before = target.read_bytes()
                if before == data and bool(target.stat().st_mode & 0o111) == (row['mode'] == '100755'):
                    continue
                backup.writestr(name, before)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            target.chmod(0o755 if row['mode'] == '100755' else 0o644)
    return verify_source(rows)


def validate_resolved_lock(before, after):
    a, b = json.loads(before), json.loads(after)
    expected = json.loads(before)
    require(set(a) == set(b) and a['version'] == b['version'], 'resolver-schema-drift')
    require(len(a['pins']) == 3 and len({p['identity'] for p in a['pins']}) == 3, 'resolver-original-pins')
    core = [p for p in expected['pins'] if p['identity'] == 'torahinspectorkit']
    require(len(core) == 1 and core[0]['state'] == {'revision': OLD_CORE}, 'resolver-preimage-not-original')
    core[0]['state']['revision'] = CORE
    # originHash is emitted by SwiftPM from the unchanged original manifests.
    # No other generated metadata, identity, location, kind, state or pin may drift.
    expected['originHash'] = b.get('originHash')
    require(re.fullmatch('[0-9a-f]{64}', b.get('originHash', '')) is not None and b == expected,
            'unrelated-resolver-pin-or-metadata-drift')


def dependency_inventory():
    result = []
    for name, revision in DEPENDENCIES.items():
        root = WORKSPACE / '.build-sdk/checkouts' / name
        require(root.resolve() == root and root.is_dir(), 'missing-original-dependency-checkout')
        def git(*args):
            return subprocess.check_output(['/usr/bin/git', '-C', str(root), *args], timeout=30)
        require(git('rev-parse', 'HEAD').decode().strip() == revision and
                not git('status', '--porcelain=v1', '--untracked-files=all').strip(),
                'dependency-revision-or-working-source-drift')
        checked = []
        for entry in git('ls-tree', '-rz', '--full-tree', 'HEAD').split(b'\0'):
            if not entry:
                continue
            header, raw_path = entry.split(b'\t', 1)
            mode, kind, blob = header.decode().split()
            p = root / os.fsdecode(raw_path)
            require(kind == 'blob' and mode in ('100644', '100755', '120000'), 'unexpected-dependency-entry')
            if mode == '120000':
                require(p.is_symlink(), 'dependency-link-changed'); data = os.fsencode(os.readlink(p))
            else:
                require(p.resolve() == p and p.is_file(), 'dependency-path-changed'); data = p.read_bytes()
                require(bool(p.stat().st_mode & 0o111) == (mode == '100755'), 'dependency-mode-changed')
            require(hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == blob,
                    'dependency-body-changed')
            checked.append({'path': os.fsdecode(raw_path), 'mode': mode, 'bytes': len(data), 'sha256': sha(data)})
        result.append({'name': name, 'revision': revision, 'files': len(checked),
                       'bodyModeInventorySHA256': sha(json.dumps(checked, sort_keys=True).encode())})
    return result


def wait_owned_process(command, evidence, name, environment, timeout, resource_reader):
    """Original R1 owned group, including drainage after errors or leader exit."""
    log = evidence / (name + '.log')
    samples, timed_out, termination, execution_error = [], False, [], None
    began = time.monotonic()
    child = None
    pgid = None

    def group_alive():
        if pgid is None:
            return False
        try:
            os.killpg(pgid, 0)
            return True
        except ProcessLookupError:
            return False

    def drain_owned_group():
        # Only this invocation's new session is eligible. Reap the leader while
        # waiting for the whole group; leader exit alone is not drain completion.
        for sig, seconds, label in ((signal.SIGTERM, 20, 'TERM'),
                                    (signal.SIGKILL, 10, 'KILL')):
            if child is not None:
                child.poll()
            if not group_alive():
                break
            try:
                os.killpg(pgid, sig)
                termination.append(label)
            except ProcessLookupError:
                break
            until = time.monotonic() + seconds
            while time.monotonic() < until:
                child.poll()
                if not group_alive():
                    break
                time.sleep(0.2)
        if child is not None:
            child.poll()
        return not group_alive() and (child is None or child.returncode is not None)

    with log.open('xb') as output:
        log.chmod(0o600)
        try:
            child = subprocess.Popen(command, cwd=WORKSPACE, env=environment, stdout=output,
                                     stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
            pgid = child.pid  # Popen created this new session before returning.
            require(os.getpgid(child.pid) == pgid, 'owned-child-group-missing')
            next_sample = began
            while child.poll() is None:
                now = time.monotonic()
                if now - began > timeout:
                    timed_out = True
                    break
                if now >= next_sample:
                    samples.append(resource_reader())
                    next_sample = time.monotonic() + 10
                time.sleep(min(0.2, max(0, timeout - (time.monotonic() - began))))
        except BaseException as error:
            execution_error = {'type': type(error).__name__, 'message': str(error)[:1200]}
        finally:
            group_gone = drain_owned_group()
            output.flush(); os.fsync(output.fileno())
    result = {'command': command, 'pid': child.pid if child is not None else None, 'processGroup': pgid,
              'exitCode': child.returncode if child is not None else None,
              'timedOut': timed_out, 'termination': termination, 'executionError': execution_error,
              'ownedGroupGone': group_gone, 'seconds': time.monotonic() - began,
              'logSHA256': sha(log.read_bytes()), 'logBytes': log.stat().st_size, 'resources': samples}
    write_json(evidence / (name + '-process.json'), result)
    require(result['exitCode'] == 0 and not timed_out and group_gone and execution_error is None and
            not termination, 'child-phase-failed:' + name)
    return log.read_text(errors='replace'), result


def selected_results(text, kind, selectors):
    xct = re.findall(r"Test Case '([^']+)' (started|passed|failed|skipped)", text)
    def normalized(value):
        match = re.fullmatch(r'-\[(?:[^.\s]+\.)?([^\s]+) ([^\s]+)\]', value)
        require(match is not None, 'unrecognized-xctest-result-format')
        return match.group(1) + '/' + match.group(2)
    xct_started = [normalized(n) for n, state in xct if state == 'started']
    xct_passed = [normalized(n) for n, state in xct if state == 'passed']
    swift_started = re.findall(r'(?m)^.*?Test ([A-Za-z_][A-Za-z_0-9]*)\(\) started\.$', text)
    swift_passed = re.findall(r'(?m)^.*?Test ([A-Za-z_][A-Za-z_0-9]*)\(\) passed after [^\n]+$', text)
    require(not any(state in ('failed', 'skipped') for _, state in xct), 'xctest-failure-or-skip')
    require(not re.search(r'(?im)^.*?Test .*(?:skipped|failed|recorded an issue)', text),
            'swift-testing-failure-or-skip')
    if kind == 'xctest':
        require(not swift_started and not swift_passed, 'unselected-swift-testing-method')
        expected, started, passed = list(selectors), xct_started, xct_passed
    else:
        require(not xct_started and not xct_passed and 'Testing Library Version:' in text,
                'integration-test-framework-mismatch')
        expected = [s.split('/')[1] for s in selectors]
        started, passed = swift_started, swift_passed
        require(re.search(r'Test run with 5 tests (?:in 2 suites )?passed after ', text) is not None,
                'missing-five-test-swift-testing-summary')
    require(sorted(started) == sorted(passed) == sorted(expected) and
            len(started) == len(set(started)) == len(expected), 'selected-method-closure-mismatch')
    return {'framework': kind, 'selectors': list(selectors), 'started': started, 'passed': passed,
            'failed': [], 'skipped': []}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', required=True, choices=('resolve', 'test'))
    parser.add_argument('--admission', required=True)
    parser.add_argument('--admission-sha256', required=True)
    args = parser.parse_args()
    require(platform.system() == 'Darwin' and os.getuid() == os.geteuid() == 501 and
            pwd.getpwuid(501).pw_name == 'm1', 'normal-original-darwin-owner-required')
    raw = read_file(args.admission, 2 * 1024 * 1024)
    require(sha(raw) == args.admission_sha256, 'admission-hash-mismatch')
    a = json.loads(raw)
    require(a['contract'] == 'pinkha-torah-foundation-admission-v1' and a['mode'] == args.mode and
            a['state'] == 'ROOT_ADMITTED_SINGLE_INVOCATION' and
            a['runnerSHA256'] == sha(Path(__file__).read_bytes()), 'source-plan-is-not-dispatch-admission')
    now = datetime.now(timezone.utc)
    reservation = a['reservation']
    require(datetime.fromisoformat(reservation['approvedUTC']) <= now <=
            datetime.fromisoformat(reservation['latestStartUTC']) and
            reservation['jobs'] == 1 and reservation['incrementalDiskBytes'] == 1536 * 1024**2 and
            reservation['memoryForecastBytes'] == 2 * 1024**3 and
            reservation['systemMarginBytes'] >= 10 * 1024**3 and
            reservation['remainingPeerGrowthBytes'] >= 0, 'fresh-capacity-admission-required')
    pinned(reservation['ownerCoordinationReceipt'])
    require(shutil.disk_usage('/System/Volumes/Data').free >= reservation['systemMarginBytes'] +
            reservation['incrementalDiskBytes'] + reservation['remainingPeerGrowthBytes'], 'current-disk-budget-refusal')
    end = datetime.fromisoformat(reservation['deadlineUTC']).timestamp()
    require(time.time() < end <= time.time() + 3600, 'bounded-owned-deadline-required')
    corpus = native_corpus(a)  # Before source staging or any resolver/compiler.
    manifest, rows = source_packet(a)
    swift_path = Path(subprocess.check_output(['/usr/bin/xcrun', '--find', 'swift'],
                                             text=True, timeout=10).strip()).resolve()
    swift_body = read_file(swift_path, 256 * 1024 * 1024)
    swift_version = subprocess.check_output(['/usr/bin/xcrun', 'swift', '--version'],
                                            text=True, timeout=10).strip()
    toolchain = {'path': str(swift_path), 'bytes': len(swift_body), 'sha256': sha(swift_body),
                 'version': swift_version}
    del swift_body
    require(toolchain == a['toolchain'], 'original-toolchain-drift')
    r1 = load_original('original_source_r1', WORKSPACE / 'run-source-swift-r1.py', R1_SHA)
    load_original('original_source_r2', WORKSPACE / 'run-source-swift-r2.py', R2_SHA)
    evidence = Path(a['evidencePath'])
    require(evidence.parent == EVIDENCE_PARENT and evidence.resolve() == evidence and
            re.fullmatch('torah-foundation-(?:resolver|components)-r[0-9]+', evidence.name) is not None and
            not evidence.exists(), 'fresh-owned-evidence-required')
    lock_path = WORKSPACE / 'pro02-source-component.lock'
    lockfd = os.open(lock_path, os.O_RDWR | os.O_NOFOLLOW)
    require(os.fstat(lockfd).st_uid == 501, 'original-lock-owner-changed')
    fcntl.flock(lockfd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    evidence.mkdir(mode=0o700)
    result = {'contract': 'pinkha-torah-foundation-result-v1', 'state': 'RUNNING',
              'sourceCommit': SOURCE, 'mode': args.mode, 'admissionSHA256': sha(raw),
              'startedUTC': utc(), 'nativeRuntimeInvocations': 0, 'nativeBuildInvocations': 0,
              'uiAcceptance': False, 'keyboardActivated': False, 'phases': [],
              'nativeInputSHA256': corpus['gateInputSHA256'], 'nativeSource': corpus['sourceCommit'],
              'sourceArchiveSHA256': ARCHIVE_SHA, 'sourceManifestSHA256': MANIFEST_SHA,
              'toolchain': toolchain,
              'runnerSHA256': sha(Path(__file__).read_bytes()), 'resourcesBefore': r1.resources()}
    write_json(evidence / 'admission.json', a)
    try:
        environment = os.environ.copy()
        for key in ('PINKHA_MANAGED_STRUCTURAL_NATIVE_ACCEPTANCE', 'PINKHA_ANY_NATIVE_ARTIFACT'):
            environment.pop(key, None)
        (evidence / 'source-manifest.json').write_bytes(pinned(a['sourceManifest'], 1024 * 1024))
        for name in ('input', 'result', 'rootReview', 'vectorsManifest'):
            (evidence / ('native-' + name + '.json')).write_bytes(pinned(a['native'][name]))
        if args.mode == 'resolve':
            (evidence / 'workspace-baseline.json').write_bytes(pinned(a['workspaceBaseline']))
            result['materialization'] = materialize(a, rows, evidence)
            before = (WORKSPACE / LOCK).read_bytes()
            # Exact original R2 command, now through the owned-group helper so
            # timeout or residual children cannot become a successful receipt.
            require(remaining(end, 300) == 300, 'insufficient-resolver-window')
            command = ['/usr/bin/xcrun', 'swift', 'package', '--package-path',
                       str(WORKSPACE / 'Modules/PinkhaAnyIntegration'), '--scratch-path',
                       str(WORKSPACE / '.build-sdk'), 'resolve']
            _, outcome = wait_owned_process(command, evidence, 'PinkhaAnyIntegration-resolve',
                environment, 300, r1.resources)
            outcome['beforeSHA256'] = sha(before)
            result['resolver'] = outcome
            after = (WORKSPACE / LOCK).read_bytes()
            outcome['afterSHA256'] = sha(after)
            outcome['pins'] = json.loads(after).get('pins', [])
            (evidence / 'Integration-Package.resolved').write_bytes(after)
            validate_resolved_lock(before, after)
            derived = {'path': LOCK, 'mode': '100644', 'bytes': len(after), 'sha256': sha(after)}
            result['derivedIntegrationLock'] = derived
            result['sourceAfter'] = verify_source(rows, derived)
            result['dependenciesAfter'] = dependency_inventory()
            result['state'] = 'RESOLVER_COMPLETE_REQUIRES_SEPARATE_ROOT_REVIEW'
        else:
            resolver_result = json.loads(pinned(a['resolverResult']))
            pinned(a['resolverRootReview'])
            require(resolver_result['state'] == 'RESOLVER_COMPLETE_REQUIRES_SEPARATE_ROOT_REVIEW' and
                    resolver_result['sourceCommit'] == SOURCE and resolver_result['toolchain'] == toolchain and
                    a['resolverRootReviewAccepted'] is True,
                    'generated-lock-not-reviewed')
            derived = resolver_result['derivedIntegrationLock']
            require(derived['path'] == LOCK, 'wrong-derived-lock')
            result['sourceBefore'] = verify_source(rows, derived)
            result['dependenciesBefore'] = dependency_inventory()
            result['derivedIntegrationLock'] = derived
            environment.update(PINKHA_TORAH_NATIVE_VECTORS=a['native']['vectorsManifest']['path'],
                PINKHA_TORAH_NATIVE_VECTORS_SHA256=a['native']['vectorsManifest']['sha256'],
                PINKHA_TORAH_NATIVE_SOURCE_COMMIT=corpus['sourceCommit'],
                PINKHA_TORAH_NATIVE_GATE_INPUT_SHA256=corpus['gateInputSHA256'])
            for name, package, kind, selectors in PHASES:
                selector = '(?:' + '|'.join(re.escape(x) for x in selectors) + r')(?:\(\))?$'
                command = ['/usr/bin/xcrun', 'swift', 'test', '--package-path', str(WORKSPACE / 'Modules' / package),
                    '--scratch-path', str(WORKSPACE / '.build-sdk'), '--jobs', '1', '--skip-update',
                    '--force-resolved-versions', '--filter', selector]
                text, phase = wait_owned_process(command, evidence, name, environment,
                    remaining(end, 1200), r1.resources)
                phase['selection'] = selected_results(text, kind, selectors)
                phase['sourceAfter'] = verify_source(rows, derived)
                write_json(evidence / (name + '-result.json'), phase); result['phases'].append(phase)
            common = ['/usr/bin/xcrun', 'swift', 'build', '--package-path', str(WORKSPACE / 'Modules/PinkhaAnyEngine'),
                '--scratch-path', str(WORKSPACE / '.build-sdk'), '--jobs', '1', '--skip-update', '--force-resolved-versions']
            _, result['probeBuild'] = wait_owned_process(common + ['--product', 'PinkhaAnyEngineProbe'],
                evidence, 'original-engine-probe', environment, remaining(end, 1200), r1.resources)
            require(remaining(end, 30) == 30, 'insufficient-probe-path-window')
            path = subprocess.check_output(common + ['--show-bin-path'], cwd=WORKSPACE, env=environment,
                                           text=True, timeout=30).strip()
            binary = Path(path) / 'PinkhaAnyEngineProbe'
            require(binary.resolve().is_relative_to((WORKSPACE / '.build-sdk').resolve()) and binary.is_file(),
                    'original-probe-not-in-owned-cache')
            result['probeSHA256'] = sha(binary.read_bytes())
            fixture = WORKSPACE / 'Modules/PinkhaAnyEngine/Tests/Fixtures/check_sse_transport.py'
            command = ['/usr/bin/python3', str(fixture), '--probe', str(binary),
                       '--scenario', 'normal', '--scenario', 'redirect', '--scenario', 'generation']
            text, result['sseProcess'] = wait_owned_process(command, evidence, 'original-sse-three', environment,
                remaining(end, 180), r1.resources)
            proof = json.loads(text)
            require(proof['status'] == 'PASS_REAL_HTTP_SSE_BOUNDARIES' and
                    proof['checks'] == ['normal', 'redirect', 'generation'], 'original-sse-selection-mismatch')
            result['sse'] = proof
            objects = []
            for name in ('ExternalTorahQuoteCompileFixture.swift.o', 'ExternalStructuralHostScopeCompileFixture.swift.o',
                         'AnyTorahQuoteWireTests.swift.o',
                         'AnyTorahTaggedListingTests.swift.o', 'AnyTorahJoinedListingTests.swift.o'):
                matches = sorted(set(p.resolve() for p in binary.parent.rglob(name)))
                require(len(matches) == 1, 'ordinary-import-object-missing-or-ambiguous:' + name)
                objects.append({'path': str(matches[0]), 'bytes': matches[0].stat().st_size,
                                'sha256': sha(matches[0].read_bytes())})
            result['ordinaryImportObjects'] = objects
            result['sourceAfter'] = verify_source(rows, derived)
            result['dependenciesAfter'] = dependency_inventory()
            require(result['dependenciesAfter'] == result['dependenciesBefore'], 'dependency-body-changed-during-tests')
            result['state'] = 'PASS_TWELVE_COMPONENTS_THREE_SSE_REQUIRES_ROOT_REVIEW'
    except Exception as error:
        result['state'] = 'FAIL_RETAINED_NO_RETRY'
        result['failure'] = {'type': type(error).__name__, 'message': str(error)[:1200]}
    finally:
        result['finishedUTC'] = utc(); result['resourcesAfter'] = r1.resources()
        write_json(evidence / 'result.json', result)
        os.close(lockfd)
    return 0 if result['state'].startswith(('RESOLVER_COMPLETE', 'PASS_TWELVE')) else 1


if __name__ == '__main__':
    raise SystemExit(main())
