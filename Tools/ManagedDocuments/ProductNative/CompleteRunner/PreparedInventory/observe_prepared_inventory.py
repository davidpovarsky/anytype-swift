#!/usr/bin/env python3
"""One separately admitted read-only observation of retained R4 preparation.

The original MAP, retirement, current-inventory and failure receipts are inputs.
This entry never calls their mutators, a source preparer, producer or compiler.
"""
from pathlib import Path
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import signal
import stat
import sys
import time

sys.dont_write_bytecode = True
BASE = Path('/Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor')
INPUT = BASE / 'managed-complete-884-producer-input-r5'
ROOT = Path('/Users/m1/builds/notebook-managed-complete-v1-9b78060c-20261202-r3')
RETAINED = ROOT / 'slices/simulator-r4-failed'
SLICE = ROOT / 'slices/simulator'
OUTPUT = BASE / 'r5-prepared-inventory-r4-evidence'
CONTROL = INPUT / 'root-controls/observe_prepared_inventory_r4.py'
ADMISSION = INPUT / 'root-controls/observe-prepared-inventory-r4.admission.json'
NEW_INVENTORY = INPUT / 'reuse-proofs/r4-preparation-current-inventory-r4.json'
OLD_INVENTORY = INPUT / 'reuse-proofs/r4-preparation-current-inventory-r3.json'
MAPPING = INPUT / 'reuse-proofs/root-r4-retention-mapping.json'
DONOR = BASE / 'r4-compiler-tmp-control-v3/retire_and_map_r4_tmp.py'
DONOR_BYTES = 37255
DONOR_SHA = '8dfed5a6a416a7cd3ad649fd05a8b0fd5a431140fd3781810ec7ff4899c6c14c'
SPEC = DONOR.with_name('source-spec.json')
SPEC_BYTES = 35838
SPEC_SHA = '76913217bfbe61f73d68bd0d058067a2ae9e2e2be26b574b36f74e1e5fc361a0'
RESERVE_SECONDS = 15
MAXIMUM_SECONDS = 120
MAXIMUM_AGE_SECONDS = 900


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def aware(value):
    parsed = datetime.datetime.fromisoformat(value)
    require(parsed.tzinfo is not None and parsed.utcoffset() == datetime.timedelta(0), 'aware-utc-required')
    return parsed.timestamp()


def load_donor():
    before = DONOR.lstat()
    require(DONOR.resolve() == DONOR and stat.S_ISREG(before.st_mode) and
            before.st_uid == 501 and before.st_nlink == 1 and before.st_size == DONOR_BYTES,
            'exact-owned-original-c1-donor-required')
    raw = DONOR.read_bytes()
    after = DONOR.lstat()
    require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns) ==
            (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns) and
            len(raw) == DONOR_BYTES and hashlib.sha256(raw).hexdigest() == DONOR_SHA,
            'original-donor-body-or-identity-changed')
    module_spec = importlib.util.spec_from_file_location('pinned_c1_read_only_inventory_helpers', DONOR)
    module = importlib.util.module_from_spec(module_spec)
    exec(compile(raw, str(DONOR), 'exec'), module.__dict__)
    return module


def validate_observation(result, spec, mapping_pin, previous_pin, now):
    """Pure DATA join used by the observer and separate post-terminal qualifier."""
    require(result.get('schema') == 'pro02-retained-preparation-observation-v1' and
            result.get('state') == 'OBSERVED_RETAINED_PREPARATION_REQUIRES_ROOT_REVIEW' and
            result.get('errors') == [] and result.get('controllerSignal') is None,
            'successful-read-only-observation-required')
    for key in ('mapInvocations', 'sourcePreparationInvocations', 'producerInvocations',
                'compilerInvocations', 'runtimeInvocations', 'unlinks', 'rmdirs', 'renames'):
        require(type(result.get(key)) is int and result[key] == 0, 'no-mutation-or-producer-credit:' + key)
    for key in ('originalFailureRewritten', 'originalMappingRewritten', 'previousInventoryRewritten',
                'r5Admitted', 'nativeArtifactQualified', 'rootQualificationGranted'):
        require(result.get(key) is False, 'no-rewrite-or-admission-credit:' + key)
    require(result.get('retentionMapping') == mapping_pin and
            result.get('previousPreparedInventory') == previous_pin and
            result.get('locksHeldThroughFinalReceipt') is True and
            result.get('heldLocks') == spec['locks'] and len(spec['locks']) == 3,
            'same-mapping-history-and-three-locks-required')
    protected = result['protectedAfter']
    require(result['protectedBefore'] == protected and result['sliceBefore'] == result['sliceAfter'],
            'protected-body-or-current-identity-fence-changed')
    require(len(protected['originalEvidence']) == len(spec['originalEvidence']) == 41,
            'forty-one-originals-required')
    for actual, expected in zip(protected['originalEvidence'], spec['originalEvidence']):
        meta = actual['metadata']
        require(actual['member'] == expected['member'] and actual['sha256'] == expected['sha256'] and
                meta['bytes'] == expected['bytes'] and meta['uid'] == expected['originalUID'] == 501 and
                meta['gid'] == expected['originalGID'] and meta['mode'] == int(expected['originalMode'], 8) and
                meta['kind'] == 'file' and meta['nlink'] == 1,
                'retained-original-evidence-mismatch:' + expected['member'])
    for key in ('beforeSafety', 'afterSafety'):
        safety = result[key]
        require(safety['handleScope'] == str(RETAINED) and
                safety['handleMode'] == 'EXACT_PATH_BATCHES_COMPLETE_SLICE' and
                safety['knownOriginalIdentities'] == spec['originalKnownProcessIdentityCount'] and
                safety['matchingLiveIdentities'] == [] and safety['completeMembershipAndIdentityFence'] is True and
                safety['membershipBeforeSHA256'] == safety['membershipAfterSHA256'] and
                safety['lsofExitCode'] == 1 and safety['stdoutBytes'] == safety['stderrBytes'] == 0,
                'complete-retained-slice-handle-fence-required')
        batches = safety['lsofBatches']
        require(batches and [b['batch'] for b in batches] == list(range(len(batches))) and
                sum(b['pathCount'] for b in batches) == safety['handlePathCount'] ==
                safety['fileCount'] + safety['directoryCountIncludingRoot'] <= 4599 and
                all(1 <= b['pathCount'] <= 80 and b['argvBytes'] <= 32768 and b['exitCode'] == 1 and
                    b['stdoutBytes'] == b['stderrBytes'] == 0 for b in batches),
                'closed-complete-handle-batches-required')
    require(result['beforeSafety']['membershipBeforeSHA256'] == result['afterSafety']['membershipAfterSHA256'],
            'retained-membership-changed-across-observation')
    candidate = result['preparedInventoryCandidate']
    require(set(candidate) == {'schema', 'state', 'observedUTC', 'uid', 'root', 'producerCommit',
            'nativeCommit', 'sourceManifestSHA256', 'sourceAfterSHA256', 'retentionMappingSHA256', 'files'},
            'closed-current-inventory-candidate-required')
    require(candidate['schema'] == 'pinkha-r4-prepared-reuse-current-inventory-v1' and
            candidate['state'] == 'UNQUALIFIED_REQUIRES_ROOT_REVIEW' and candidate['uid'] == 501 and
            candidate['root'] == str(ROOT) and candidate['retentionMappingSHA256'] == mapping_pin['sha256'] and
            candidate['sourceAfterSHA256'] == spec['knownProofs']['postFailureSource']['sha256'],
            'current-candidate-provenance-mismatch')
    for key in ('producerCommit', 'nativeCommit', 'sourceManifestSHA256'):
        require(candidate[key] == spec[key], 'source-identity-mismatch:' + key)
    require(candidate['files'] == protected['preparedFiles'] and
            set(candidate['files']) == set(spec['historicalPreparedFiles']) and len(candidate['files']) == 25,
            'exact-twenty-five-newly-observed-rows-required')
    for relative, row in candidate['files'].items():
        old = spec['historicalPreparedFiles'][relative]
        require(set(row) == {'path', 'bytes', 'sha256', 'mode', 'uid', 'gid', 'nlink'} and
                row['path'] == str(ROOT / relative) and row['uid'] == 501 and row['nlink'] == 1 and
                all(row[k] == old[k] for k in ('path', 'bytes', 'sha256', 'mode', 'uid')),
                'exact-original-prepared-input-required:' + relative)
    began, observed, finished = map(aware, (result['startedUTC'], candidate['observedUTC'], result['finishedUTC']))
    require(began <= observed <= finished <= now and 0 <= now - observed <= MAXIMUM_AGE_SECONDS and
            0 <= result['durationSeconds'] < MAXIMUM_SECONDS,
            'genuine-observation-interval-and-unchanged-nine-hundred-second-limit-required')
    return candidate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--admission-sha256', required=True)
    args = parser.parse_args()
    require(sys.platform == 'darwin' and os.getuid() == os.geteuid() == 501 and not sys.flags.optimize,
            'normal-m1-darwin-required')
    require(Path(__file__).resolve() == CONTROL, 'exact-new-observer-path-required')
    os.umask(0o077)
    started = time.monotonic()
    d = load_donor()
    raw_pin, unused = d.file_pin(ADMISSION, started + 5, 65536, True)
    require(raw_pin['sha256'] == args.admission_sha256, 'root-admission-hash-mismatch')
    admission = d.pinned_json(raw_pin, started + 5, ADMISSION, True)
    require(set(admission) == {'schema', 'state', 'createdUTC', 'expiresUTC', 'maximumSeconds', 'observer',
            'sourceSpec', 'rootSourceReview', 'independentSourceReview', 'retentionMapping',
            'previousPreparedInventory'} and admission['schema'] == 'pro02-retained-preparation-observation-admission-v1' and
            admission['state'] == 'ROOT_ADMITTED_ONE_RETAINED_PREPARATION_OBSERVATION', 'closed-one-use-observer-admission')
    now, paired_mono = time.time(), time.monotonic()
    remaining = aware(admission['expiresUTC']) - now
    require(0 <= now - aware(admission['createdUTC']) <= 60 and admission['maximumSeconds'] == MAXIMUM_SECONDS and
            RESERVE_SECONDS < remaining <= MAXIMUM_SECONDS, 'fresh-bounded-observer-grant-required')
    end = min(started + MAXIMUM_SECONDS, paired_mono + remaining)
    deadline = end - RESERVE_SECONDS
    require(admission['sourceSpec'] == {'path': str(SPEC), 'bytes': SPEC_BYTES, 'sha256': SPEC_SHA}, 'original-spec-only')
    spec = d.pinned_json(admission['sourceSpec'], deadline, SPEC, True)
    self_pin, unused = d.file_pin(CONTROL, deadline, 65536, True)
    require(self_pin == admission['observer'], 'new-observer-source-pin-required')
    for role, leaf in (('rootSourceReview', 'r5-inventory-observer-root-review-r4.json'),
                       ('independentSourceReview', 'r5-inventory-observer-independent-review-r4.json')):
        d.pinned_json(admission[role], deadline, INPUT / 'source-proofs' / leaf, True)
    mapping = d.pinned_json(admission['retentionMapping'], deadline, MAPPING, True)
    previous = d.pinned_json(admission['previousPreparedInventory'], deadline, OLD_INVENTORY, True)
    require(mapping['schema'] == 'pinkha-r4-prepared-reuse-retention-v1' and
            mapping['state'] == 'ROOT_QUALIFIED_R4_RETENTION_MAPPING' and mapping['root'] == str(ROOT) and
            mapping['originalSlice'] == str(SLICE) and mapping['retainedSlice'] == str(RETAINED) and
            mapping['temporaryDisposition'] == 'RETIRED_BY_SEPARATE_ROOT_QUALIFIED_ACTION' and
            mapping['retainedSliceFullyChargedInRoot'] is True and mapping['originalFailureRewritten'] is False and
            mapping['actualExitCode'] == 0 and mapping['r5Admitted'] is False,
            'existing-root-qualified-map-required-without-replay')
    require(previous['schema'] == 'pinkha-r4-prepared-reuse-current-inventory-v1' and
            previous['state'] == 'ROOT_QUALIFIED_R4_PREPARATION_CURRENT_INVENTORY' and
            previous['retentionMappingSHA256'] == admission['retentionMapping']['sha256'],
            'immutable-previous-inventory-provenance-required')
    # The previous observedUTC remains historical. It never supplies this observation's freshness.
    d.canonical(BASE, True)
    require(not os.path.lexists(OUTPUT) and not os.path.lexists(NEW_INVENTORY), 'fresh-output-and-revision-required')
    OUTPUT.mkdir(mode=0o700)
    result = {'schema': 'pro02-retained-preparation-observation-v1', 'state': 'FAIL_RETAINED_NO_RETRY',
              'startedUTC': d.utc(), 'observer': self_pin, 'donor': {'path': str(DONOR), 'bytes': DONOR_BYTES, 'sha256': DONOR_SHA},
              'sourceSpec': admission['sourceSpec'], 'admission': raw_pin,
              'retentionMapping': admission['retentionMapping'], 'previousPreparedInventory': admission['previousPreparedInventory'],
              'previousObservedUTC': previous['observedUTC'], 'errors': [], 'controllerSignal': None,
              'mapInvocations': 0, 'sourcePreparationInvocations': 0, 'producerInvocations': 0,
              'compilerInvocations': 0, 'runtimeInvocations': 0, 'unlinks': 0, 'rmdirs': 0, 'renames': 0,
              'originalFailureRewritten': False, 'originalMappingRewritten': False, 'previousInventoryRewritten': False,
              'retainedSliceFullyChargedInRoot': True, 'fullNativeSourceReverified': False,
              'r5Admitted': False, 'nativeArtifactQualified': False, 'rootQualificationGranted': False,
              'cooperativeDeadlineOnly': True, 'requiresActualOuterTerminalReview': True}
    held = []
    def receive(number, unused_frame):
        if d.STOP['signal'] is None:
            d.STOP['signal'] = number
    signal.signal(signal.SIGTERM, receive)
    signal.signal(signal.SIGINT, receive)
    try:
        held = d.hold_locks(spec, deadline)
        result['heldLocks'] = spec['locks']
        require(all(d.metadata(d.canonical(ROOT, True))[k] == v for k, v in spec['historicalRoot'].items()),
                'original-native-root-identity-changed')
        require(not os.path.lexists(SLICE) and not os.path.lexists(RETAINED / 'tmp') and
                not os.path.lexists(BASE / 'managed-complete-884-producer-r5'), 'no-producer-or-map-replay')
        known = d.known_failure(spec, deadline)
        result['protectedBefore'] = d.protected(spec, RETAINED, deadline)
        result['sliceBefore'] = d.slice_inventory(RETAINED, deadline)
        require(sorted(x['name'] for x in result['sliceBefore']['children']) == mapping['retainedSliceChildNames'],
                'qualified-retained-membership-changed')
        map_result = d.pinned_json(mapping['actualMappingResult'], deadline, BASE / 'r4-tmp-map-v3/result.json', True)
        require(map_result['state'] == 'MAPPED_ONLY_REQUIRES_ROOT_REVIEW' and map_result['renameCompleted'] is True and
                result['sliceBefore'] == map_result['sliceAfter'] and
                result['protectedBefore'] == map_result['protectedAfter'], 'original-mapped-identities-or-bodies-changed')
        result['beforeSafety'] = d.no_handles_and_lineage(known, RETAINED, deadline)
        result['protectedAfter'] = d.protected(spec, RETAINED, deadline)
        result['sliceAfter'] = d.slice_inventory(RETAINED, deadline)
        result['afterSafety'] = d.no_handles_and_lineage(known, RETAINED, deadline)
        d.verify_locks(held)
        require(d.pinned_json(admission['retentionMapping'], deadline, MAPPING, True) == mapping and
                d.pinned_json(admission['previousPreparedInventory'], deadline, OLD_INVENTORY, True) == previous,
                'historical-proof-changed-during-observation')
        result['preparedInventoryCandidate'] = {'schema': 'pinkha-r4-prepared-reuse-current-inventory-v1',
            'state': 'UNQUALIFIED_REQUIRES_ROOT_REVIEW', 'observedUTC': d.utc(), 'uid': 501, 'root': str(ROOT),
            'producerCommit': spec['producerCommit'], 'nativeCommit': spec['nativeCommit'],
            'sourceManifestSHA256': spec['sourceManifestSHA256'],
            'sourceAfterSHA256': spec['knownProofs']['postFailureSource']['sha256'],
            'retentionMappingSHA256': admission['retentionMapping']['sha256'],
            'files': result['protectedAfter']['preparedFiles']}
        result['state'] = 'OBSERVED_RETAINED_PREPARATION_REQUIRES_ROOT_REVIEW'
        d.check(deadline)
    except BaseException as error:
        result['state'] = 'FAIL_RETAINED_NO_RETRY'
        result['errors'].append({'type': type(error).__name__, 'message': str(error)[:2048]})
    finally:
        result['controllerSignal'] = d.STOP['signal']
        result['finishedUTC'] = d.utc()
        result['durationSeconds'] = time.monotonic() - started
        result['locksHeldThroughFinalReceipt'] = len(held) == 3
        if d.STOP['signal'] is not None or time.monotonic() >= deadline:
            result['state'] = 'FAIL_RETAINED_NO_RETRY'
        if result['state'] != 'FAIL_RETAINED_NO_RETRY':
            try:
                validate_observation(result, spec, admission['retentionMapping'], admission['previousPreparedInventory'], time.time())
                d.verify_locks(held)
            except BaseException as error:
                result['state'] = 'FAIL_RETAINED_NO_RETRY'
                result['errors'].append({'type': type(error).__name__, 'message': str(error)[:2048]})
        try:
            require(time.monotonic() < end, 'no-extra-final-receipt-budget')
            result_pin = d.write_new(OUTPUT / 'result.json', result)
        finally:
            for fd, unused in reversed(held):
                os.close(fd)
    print(json.dumps({'state': result['state'], 'result': result_pin, 'rootQualificationGranted': False}))
    return 0 if result['state'] != 'FAIL_RETAINED_NO_RETRY' and d.STOP['signal'] is None and time.monotonic() < end else 1


if __name__ == '__main__':
    raise SystemExit(main())
