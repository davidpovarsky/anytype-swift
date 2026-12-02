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
SOURCE = '5e1067b06e7ad5f9e274bca7af7aea8f0e73ee63'
ARCHIVE_SHA = 'a59e5200cffd0f8bee83771c5fe6cc9b60a4d560812513454f7d2059238370a8'
MANIFEST_SHA = '94ee70f04c5e3dc8a95bcd971f353cb77e1f07fd3e98968e153cb29e34b4468b'
R1_SHA = '0790a48f3eeb5915fd4c22a0dce57a9ac8a50df1a5e69cc252c61826e45cb7f2'
R2_SHA = '7a70935b6bca5cb17660ffa6bdf1a421b8383f64d86c5e132f5a2f3e6c3ee275'
OLD_CORE = '414e0d3e95d53509381d233a23fcdd28ef24167a'
CORE = '6da2de8fdc8eb8961f7b331d5ffbb3cf2737b5de'
ROOTS = ('Modules/PinkhaAnyEngine/', 'Modules/PinkhaAnyIntegration/',
         'Modules/PinkhaAnyHost/', 'Modules/PinkhaKit/')
LOCK = 'Modules/PinkhaAnyIntegration/Package.resolved'
ROLES = ('beforeRead', 'captureRequest', 'capture', 'prepared', 'stored', 'read', 'collisionRead')
EXPORTER = 'TestTorahQuoteNativeSourceReaderDowngradeAndRevocation'
COMPLETE_EXPORTER = 'TestStructuralEditorCompleteActualANYStoreEditingAfterQuote'
COMPLETE_ROLES = ('beforeRead', 'request', 'proposal', 'prepared', 'stored', 'read',
                  'statusAfterReopen', 'replayed', 'readAfterReopen')
COMPLETE_KINDS = ('creation-v2', 'source-v1')
DEPENDENCIES = {'swift-asn1': '917b472dbe53ba699cbb0495f9a95a084bc6364d',
                'swift-crypto': 'e8d6eba1fef23ae5b359c46b03f7d94be2f41fed',
                'TorahInspectorKit': CORE}
MAX_RECEIPT_BYTES = 8 * 1024 * 1024
RECEIPT_RESERVE_BYTES = 2 * MAX_RECEIPT_BYTES
MEASUREMENT_TIMEOUT = 12  # Same bounded du observation as the retained Mac read.
DRAIN_RESERVE_SECONDS = 125  # Three <=27s observations, TERM20/KILL10, final receipt margin.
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
    ('host-seven', 'PinkhaAnyHost', 'xctest', (
        'NativeTorahQuoteContractTests/testCaptureUsesOriginalLiteralDirectionAndUTF16Selection',
        'NativeTorahQuoteContractTests/testCompleteReadJoinsNativeOutcomesAndFinalBirths',
        'NativeTorahQuoteJournalTests/testFirstIntentAndACKRemainImmutableAcrossProtectedReopen',
        'AnyStructuralCompleteWindowContractTests/testNativeCompleteProposalUsesOriginalV2RecordAndFullWindow',
        'AnyStructuralCompleteWindowJournalTests/testOriginalColdBoundariesAndTerminalHistoryStayImmutable',
        'AnyStructuralIntentJournalTests/testWholeInputAndEffectErrorSurviveColdJournalOpenWithoutASecondOperation',
        'AnyStructuralIntentJournalTests/testFirstInputAndTerminalDecisionCannotBeRewritten')))


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def remaining(deadline, maximum):
    seconds = deadline - time.time() - DRAIN_RESERVE_SECONDS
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
    body = (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode()
    require(len(body) <= MAX_RECEIPT_BYTES, 'bounded-receipt-too-large')
    with path.open('xb') as f:
        f.write(body); f.flush(); os.fsync(f.fileno())
    path.chmod(0o600)


class OwnedDiskBudget:
    """One sampled allocation baseline for cache, four source roots and evidence."""
    def __init__(self, reservation, evidence):
        self.deadline = datetime.fromisoformat(reservation['deadlineUTC']).timestamp()
        self.cap = reservation['incrementalDiskBytes']
        self.floor = reservation['systemMarginBytes'] + reservation['remainingPeerGrowthBytes']
        self.evidence = evidence
        candidates = [WORKSPACE / '.build-sdk', *(WORKSPACE / r for r in ROOTS), evidence]
        self.paths = []
        for p in candidates:
            if any(p == kept or kept in p.parents for kept in self.paths):
                continue
            self.paths = [kept for kept in self.paths if p not in kept.parents]
            self.paths.append(p)
        self.baseline = None

    def observe(self, reason):
        # Measurement failure is DATA retained in the receipt. It cannot escape
        # a caller's finally and erase an earlier process error or violation.
        result = {'reason': reason, 'atUTC': utc(), 'incrementalDiskBytes': self.cap,
                  'systemAndPeerFloorBytes': self.floor, 'receiptReserveBytes': RECEIPT_RESERVE_BYTES,
                  'scopedPaths': [str(p) for p in self.paths]}
        try:
            require(all(p.resolve() == p and p.is_dir() and p.stat().st_uid == 501 for p in self.paths),
                    'owned-budget-path-missing-symlink-or-owner-change')
            output = subprocess.check_output(['/usr/bin/du', '-sk', *(str(p) for p in self.paths)],
                text=True, stderr=subprocess.PIPE, timeout=MEASUREMENT_TIMEOUT)
            current = {}
            for line in output.splitlines():
                count, path = line.split('\t', 1)
                require(count.isdecimal() and path in result['scopedPaths'] and path not in current,
                        'owned-budget-du-output-mismatch')
                current[path] = int(count) * 1024
            require(set(current) == set(result['scopedPaths']), 'owned-budget-incomplete-measurement')
            if self.baseline is None:
                self.baseline = dict(current)
                # The new evidence directory is charged in full, including its
                # initial directory allocation and every output written later.
                self.baseline[str(self.evidence)] = 0
            free = shutil.disk_usage('/System/Volumes/Data').free
            growth = max(0, sum(current.values()) - sum(self.baseline.values()))
            violations = []
            if growth + RECEIPT_RESERVE_BYTES > self.cap:
                violations.append('owned-scope-incremental-disk-exceeded')
            if free < self.floor + RECEIPT_RESERVE_BYTES:
                violations.append('system-or-peer-disk-margin-crossed')
            result.update(state='VIOLATION' if violations else 'WITHIN_ADMITTED_BOUNDS',
                allocatedBytesByPath=current, baselineAllocatedBytesByPath=dict(self.baseline),
                ownedGrowthBytes=growth, growthIncludingReceiptReserveBytes=growth + RECEIPT_RESERVE_BYTES,
                freeDiskBytes=free, requiredFreeBytes=self.floor + RECEIPT_RESERVE_BYTES,
                violations=violations)
        except BaseException as error:
            result.update(state='MEASUREMENT_UNAVAILABLE',
                          measurementError={'type': type(error).__name__, 'message': str(error)[:1200]})
        return result


def observed_resources(resource_reader, budget, reason):
    try:
        result = resource_reader()
    except BaseException as error:
        result = {'originalResourceReaderError': {'type': type(error).__name__, 'message': str(error)[:1200]}}
    result['ownedDiskBudget'] = budget.observe(reason)
    return result


def require_resource_observation(value):
    require('originalResourceReaderError' not in value and
            value['ownedDiskBudget']['state'] == 'WITHIN_ADMITTED_BOUNDS',
            'owned-resource-observation-refused')


def load_original(name, path, expected):
    require(sha(read_file(path)) == expected, 'original-controller-changed')
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # Original __main__ guard prevents dispatch.
    return module


def native_corpus(admission):
    """Join the exact successful DATA producer and both genuine public exports.

    Earlier failed or reused cohorts are not promoted to PASS here. The root's
    separate review may qualify this finite DATA selection while leaving the
    aggregate-budget or other product gates unresolved; it grants no activation.
    """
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
    require(len(expected) == len(set(expected)) and
            {EXPORTER, COMPLETE_EXPORTER}.issubset(expected), 'native-exporters-not-selected')
    planned_methods = [name for phase in i['phases'] for name in phase['selections']]
    require(sorted(planned_methods) == sorted(expected), 'native-planned-phase-closure-mismatch')
    require(r['state'] == 'PASS_REQUIRES_ROOT_REVIEW' and r['exactSelectionPassed'] is True and
            r['sourceAndAllTenLocksUnchanged'] is True and not r['unexecutedPhases'] and
            not r['failedMethods'] and not r['skippedMethods'] and
            r['allFailureAndSkipMarkersAbsent'] is True and not r['allFailureMarkers'] and
            not r['allSkipMarkers'], 'native-gate-not-successful')
    require(sorted(r['startedMethods']) == sorted(r['passedMethods']) == sorted(expected),
            'native-selection-incomplete')
    require(len(r['phases']) == len(i['phases']), 'native-phase-closure-incomplete')
    for actual, planned in zip(r['phases'], i['phases']):
        require(actual['id'] == planned['id'] and actual['state'] == 'PASS' and
                actual['exitCode'] == 0 and actual['exactSelectionPassed'] is True and
                actual['sourceAndLocksUnchanged'] is True and not actual['timedOut'] and
                actual['ownedGroupDrain']['drained'] is True and not actual['dataRaceReported'],
                'native-phase-not-qualified')
        require(sorted(actual['startedMethods']) == sorted(actual['passedMethods']) ==
                sorted(planned['selections']) and not actual['failedMethods'] and
                not actual['skippedMethods'], 'native-phase-selection-incomplete')
        children = planned.get('requiredSubtests', [])
        require(len(children) == len(set(children)) and actual['requiredSubtests'] == children and
                actual['requiredSubtestsPassed'] is True and actual['exactSubtestScopePassed'] is True and
                actual['allFailureAndSkipMarkersAbsent'] is True and
                not actual['allFailureMarkers'] and not actual['allSkipMarkers'],
                'native-nested-outcomes-incomplete')
        require(all(actual['startedSubtests'].count(name) == actual['passedSubtests'].count(name) == 1
                    for name in children), 'native-required-child-not-observed-once')
        if COMPLETE_EXPORTER in planned['selections']:
            require({COMPLETE_EXPORTER + '/' + kind for kind in COMPLETE_KINDS}.issubset(children),
                    'native-complete-root-cases-not-required')
        if 'exactSubtests' in planned:
            require(sorted(actual['startedSubtests']) == sorted(actual['passedSubtests']) ==
                    sorted(planned['exactSubtests']), 'native-exact-child-scope-mismatch')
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
    complete = complete_native_corpus(native, i, r)
    return m, complete


def complete_native_corpus(native, gate_input, gate_result):
    """Check the original c8 public export schema; do not decode or invent DTOs."""
    manifest_bytes = pinned(native['completeVectorsManifest'], 64 * 1024)
    m = json.loads(manifest_bytes)
    spec = gate_input['completeVectors']
    require(set(m) == {'contract', 'sourceCommit', 'sourceManifestSHA256', 'gateInputSHA256',
                       'selection', 'cases'}, 'complete-native-manifest-fields')
    require(m['contract'] == 'pinkha-structural-complete-window-native-vectors-v1' and
            m['sourceCommit'] == gate_input['source'] and
            m['sourceManifestSHA256'] == spec['sourceManifestSHA256'] and
            re.fullmatch('[0-9a-f]{64}', m['sourceManifestSHA256']) is not None and
            m['gateInputSHA256'] == native['input']['sha256'] and
            m['selection'] == spec['selection'] == [COMPLETE_EXPORTER] and
            spec['roles'] == list(COMPLETE_ROLES) and spec['cases'] == list(COMPLETE_KINDS),
            'complete-native-scope-mismatch')
    require(type(m['cases']) is list and len(m['cases']) == 2 and
            [case['rootKind'] for case in m['cases']] == list(COMPLETE_KINDS),
            'complete-native-root-case-closure')
    root = Path(native['completeVectorsManifest']['path']).parent
    allowed = {kind + '-' + role + '.json' for kind in COMPLETE_KINDS for role in COMPLETE_ROLES}
    require({p.name for p in root.iterdir()} == allowed | {'manifest.json'},
            'unexpected-complete-native-vector-file')
    total = 0
    for case in m['cases']:
        require(set(case) == {'rootKind', 'testName', 'binding', 'epochCID', 'files'} and
                case['testName'] == COMPLETE_EXPORTER + '/' + case['rootKind'],
                'complete-native-case-fields')
        binding = case['binding']
        require(type(binding) is dict and
                set(binding) == {'StoreID', 'AccountID', 'SpaceID', 'ObjectID', 'OperationID'},
                'complete-native-binding-fields')
        for key, value in binding.items():
            require(type(value) is str and 0 < len(value.encode()) <= 8192 and '\0' not in value,
                    'complete-native-binding-value')
            if key in ('StoreID', 'OperationID'):
                require(re.fullmatch('[0-9a-f]{64}', value) is not None, 'complete-native-binding-id')
        require(type(case['epochCID']) is str and 0 < len(case['epochCID'].encode()) <= 8192 and
                '\0' not in case['epochCID'], 'complete-native-epoch')
        require(type(case['files']) is list and len(case['files']) == 9 and
                [row['role'] for row in case['files']] == list(COMPLETE_ROLES),
                'complete-native-role-closure')
        for row in case['files']:
            require(set(row) == {'role', 'path', 'bytes', 'sha256'} and
                    row['path'] == case['rootKind'] + '-' + row['role'] + '.json' and
                    type(row['bytes']) is int and row['bytes'] > 0 and
                    type(row['sha256']) is str and re.fullmatch('[0-9a-f]{64}', row['sha256']) is not None,
                    'complete-native-role-fields')
            b = pinned({'path': str(root / row['path']), 'bytes': row['bytes'], 'sha256': row['sha256']},
                       12 * 1024 * 1024)
            total += len(b)
    require(total <= 64 * 1024 * 1024, 'complete-native-corpus-too-large')
    observed = gate_result['completeVectors']
    require(observed['state'] ==
            'NATIVE_TWO_CASE_MANIFEST_AND_EIGHTEEN_FILES_VERIFIED_REQUIRES_GATE_RESULT_REVIEW' and
            observed['manifestSHA256'] == sha(manifest_bytes) and
            observed['manifestBytes'] == len(manifest_bytes) and observed['DTOBytes'] == total and
            all(observed[key] == m[key] for key in
                ('sourceCommit', 'sourceManifestSHA256', 'gateInputSHA256', 'selection')),
            'native-result-complete-export-mismatch')
    return m


def source_packet(admission):
    b = pinned(admission['sourceManifest'], 1024 * 1024)
    z = pinned(admission['sourceArchive'], 4 * 1024 * 1024)
    require(sha(b) == MANIFEST_SHA and sha(z) == ARCHIVE_SHA, 'wrong-swift-source-packet')
    m = json.loads(b)
    require(m['sourceCommit'] == SOURCE and tuple(m['roots']) == ROOTS and
            m['entryCount'] == 496 and m['sourceBytes'] == 5667423, 'swift-source-closure-mismatch')
    rows = {x['path']: x for x in m['entries']}
    require(len(rows) == 496, 'duplicate-swift-source-path')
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
    return {'sourceCommit': SOURCE, 'verifiedFiles': 496,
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


def wait_owned_process(command, evidence, name, environment, timeout, resource_reader, budget):
    """Original R1 owned group, including drainage after errors or leader exit."""
    log = evidence / (name + '.log')
    samples, timed_out, termination, execution_errors = [], False, [], []
    began = time.monotonic()
    command_began = None
    command_timeout = None
    child = None
    pgid = None

    def sample(reason):
        value = observed_resources(resource_reader, budget, reason)
        samples.append(value)
        require_resource_observation(value)

    def retain_error(stage, error):
        execution_errors.append({'stage': stage, 'type': type(error).__name__, 'message': str(error)[:1200]})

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
            sample('before-launch')
            # Measurement is part of total phase wall time. The command gets
            # its own maximum, bounded again by the actual admission deadline.
            command_timeout = min(timeout, budget.deadline - time.time() - DRAIN_RESERVE_SECONDS)
            require(command_timeout > 0, 'owned-command-deadline-exhausted-before-launch')
            command_began = time.monotonic()
            child = subprocess.Popen(command, cwd=WORKSPACE, env=environment, stdout=output,
                                     stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
            pgid = child.pid  # Popen created this new session before returning.
            require(os.getpgid(child.pid) == pgid, 'owned-child-group-missing')
            next_sample = time.monotonic() + 10
            while child.poll() is None:
                now = time.monotonic()
                if now - command_began > command_timeout:
                    timed_out = True
                    break
                if now >= next_sample:
                    sample('during-owned-phase')
                    next_sample = time.monotonic() + 10
                time.sleep(min(0.2, max(0, command_timeout - (time.monotonic() - command_began))))
        except BaseException as error:
            retain_error('owned-phase', error)
        finally:
            try:
                group_gone = drain_owned_group()
            except BaseException as error:
                group_gone = False
                retain_error('owned-group-drain', error)
            try:
                sample('after-owned-group-drain')
            except BaseException as error:
                retain_error('post-drain-observation', error)
            try:
                output.flush(); os.fsync(output.fileno())
            except BaseException as error:
                retain_error('private-log-flush', error)
    result = {'command': command, 'pid': child.pid if child is not None else None, 'processGroup': pgid,
              'exitCode': child.returncode if child is not None else None,
              'timedOut': timed_out, 'termination': termination,
              'executionError': execution_errors[0] if execution_errors else None,
              'executionErrors': execution_errors,
              'ownedGroupGone': group_gone, 'seconds': time.monotonic() - began,
              'commandStartOffsetSeconds': command_began - began if command_began is not None else None,
              'admittedCommandTimeoutSeconds': command_timeout,
              'logSHA256': sha(log.read_bytes()), 'logBytes': log.stat().st_size, 'resources': samples}
    write_json(evidence / (name + '-process.json'), result)
    require(result['exitCode'] == 0 and not timed_out and group_gone and not execution_errors and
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
    corpus, complete_corpus = native_corpus(a)  # Before source staging or any resolver/compiler.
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
              'nativeQualificationScope': 'DATA_CORPORA_ONLY_NO_PRODUCT_ACTIVATION',
              'nativeResultSHA256': a['native']['result']['sha256'],
              'nativeRootReviewSHA256': a['native']['rootReview']['sha256'],
              'quoteVectorsManifestSHA256': a['native']['vectorsManifest']['sha256'],
              'completeVectorsManifestSHA256': a['native']['completeVectorsManifest']['sha256'],
              'sourceArchiveSHA256': ARCHIVE_SHA, 'sourceManifestSHA256': MANIFEST_SHA,
              'toolchain': toolchain,
              'runnerSHA256': sha(Path(__file__).read_bytes())}
    budget = OwnedDiskBudget(reservation, evidence)
    try:
        result['resourcesBefore'] = observed_resources(r1.resources, budget, 'invocation-baseline')
        require_resource_observation(result['resourcesBefore'])
        write_json(evidence / 'admission.json', a)
        environment = os.environ.copy()
        for key in ('PINKHA_MANAGED_STRUCTURAL_NATIVE_ACCEPTANCE', 'PINKHA_ANY_NATIVE_ARTIFACT'):
            environment.pop(key, None)
        (evidence / 'source-manifest.json').write_bytes(pinned(a['sourceManifest'], 1024 * 1024))
        for name in ('input', 'result', 'rootReview', 'vectorsManifest', 'completeVectorsManifest'):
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
                environment, 300, r1.resources, budget)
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
            environment.update(
                PINKHA_STRUCTURAL_COMPLETE_NATIVE_VECTORS=a['native']['completeVectorsManifest']['path'],
                PINKHA_STRUCTURAL_COMPLETE_NATIVE_VECTORS_SHA256=a['native']['completeVectorsManifest']['sha256'],
                PINKHA_STRUCTURAL_COMPLETE_NATIVE_SOURCE_COMMIT=complete_corpus['sourceCommit'],
                PINKHA_STRUCTURAL_COMPLETE_NATIVE_SOURCE_MANIFEST_SHA256=complete_corpus['sourceManifestSHA256'],
                PINKHA_STRUCTURAL_COMPLETE_NATIVE_GATE_INPUT_SHA256=complete_corpus['gateInputSHA256'],
                PINKHA_STRUCTURAL_COMPLETE_NATIVE_RESULT_SHA256=a['native']['result']['sha256'],
                PINKHA_STRUCTURAL_COMPLETE_ROOT_QUALIFICATION_SHA256=a['native']['rootReview']['sha256'])
            for name, package, kind, selectors in PHASES:
                selector = '(?:' + '|'.join(re.escape(x) for x in selectors) + r')(?:\(\))?$'
                command = ['/usr/bin/xcrun', 'swift', 'test', '--package-path', str(WORKSPACE / 'Modules' / package),
                    '--scratch-path', str(WORKSPACE / '.build-sdk'), '--jobs', '1', '--skip-update',
                    '--force-resolved-versions', '--filter', selector]
                text, phase = wait_owned_process(command, evidence, name, environment,
                    remaining(end, 1200), r1.resources, budget)
                phase['selection'] = selected_results(text, kind, selectors)
                phase['sourceAfter'] = verify_source(rows, derived)
                write_json(evidence / (name + '-result.json'), phase); result['phases'].append(phase)
            common = ['/usr/bin/xcrun', 'swift', 'build', '--package-path', str(WORKSPACE / 'Modules/PinkhaAnyEngine'),
                '--scratch-path', str(WORKSPACE / '.build-sdk'), '--jobs', '1', '--skip-update', '--force-resolved-versions']
            _, result['probeBuild'] = wait_owned_process(common + ['--product', 'PinkhaAnyEngineProbe'],
                evidence, 'original-engine-probe', environment, remaining(end, 1200), r1.resources, budget)
            path_output, result['probePathProcess'] = wait_owned_process(common + ['--show-bin-path'],
                evidence, 'original-engine-probe-bin-path', environment, remaining(end, 30), r1.resources, budget)
            candidates = [line for line in path_output.splitlines()
                          if line.startswith(str(WORKSPACE / '.build-sdk') + '/')]
            require(len(candidates) == 1, 'original-probe-bin-path-missing-or-ambiguous')
            bin_path = Path(candidates[0])
            require(bin_path.is_absolute() and bin_path.resolve() == bin_path and bin_path.is_dir() and
                    bin_path.is_relative_to(WORKSPACE / '.build-sdk'), 'original-probe-bin-path-not-canonical')
            binary = bin_path / 'PinkhaAnyEngineProbe'
            require(binary.resolve().is_relative_to((WORKSPACE / '.build-sdk').resolve()) and binary.is_file(),
                    'original-probe-not-in-owned-cache')
            result['probeSHA256'] = sha(binary.read_bytes())
            fixture = WORKSPACE / 'Modules/PinkhaAnyEngine/Tests/Fixtures/check_sse_transport.py'
            command = ['/usr/bin/python3', str(fixture), '--probe', str(binary),
                       '--scenario', 'normal', '--scenario', 'redirect', '--scenario', 'generation']
            text, result['sseProcess'] = wait_owned_process(command, evidence, 'original-sse-three', environment,
                remaining(end, 180), r1.resources, budget)
            proof = json.loads(text)
            require(proof['status'] == 'PASS_REAL_HTTP_SSE_BOUNDARIES' and
                    proof['checks'] == ['normal', 'redirect', 'generation'], 'original-sse-selection-mismatch')
            result['sse'] = proof
            objects = []
            for name in ('ExternalTorahQuoteCompileFixture.swift.o', 'ExternalStructuralHostScopeCompileFixture.swift.o',
                         'ExternalStructuralCompleteWindowCompileFixture.swift.o',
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
            result['state'] = 'PASS_SIXTEEN_COMPONENTS_THREE_SSE_REQUIRES_ROOT_REVIEW'
    except Exception as error:
        result['state'] = 'FAIL_RETAINED_NO_RETRY'
        result['failure'] = {'type': type(error).__name__, 'message': str(error)[:1200]}
    finally:
        result['finishedUTC'] = utc()
        result['resourcesAfter'] = observed_resources(r1.resources, budget, 'final-before-result-receipt')
        try:
            require_resource_observation(result['resourcesAfter'])
        except BaseException as error:
            result['stateBeforeFinalObservationRefusal'] = result['state']
            result['state'] = 'FAIL_RETAINED_NO_RETRY'
            result['finalObservationError'] = {'type': type(error).__name__, 'message': str(error)[:1200]}
        try:
            write_json(evidence / 'result.json', result)
        finally:
            os.close(lockfd)
    return 0 if result['state'].startswith(('RESOLVER_COMPLETE', 'PASS_SIXTEEN')) else 1


if __name__ == '__main__':
    raise SystemExit(main())
