"""Reuse only the fully retained C4 preparation; the interrupted gateway must run.

This is an explicit current-predecessor admission, not any historical resume
flag. It creates only a fresh workspace/temporary child and a graph evidence
copy. Old commands, generated tools, source, checksums and failure stay intact.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import stat

ROOT = Path('/Users/m1/development/anytype-d-active-20261125/native64-apple-20261128/pinkha-dual-native-v1-e30582913f15-simulator')
HERE = Path(__file__).resolve().parent
INPUTS_SHA = '4617c11283e407722293be58690f2d3b6819c881d280dd7b1c53d301a020a98d'
INPUTS_BYTES = 61726
PRIOR_SHA = 'd979edb98292e9d8257ba6cb428a03fb702fa9291d77950f10abfcdaaeaf4576'
PRIOR_WRAPPER = Path('/Users/m1/builds/pinkha-native64-simulator-owner-resource-20261129-1/receipt.json')
PRIOR_WRAPPER_SHA = 'c63223786374dd49e756fedadb446b9bd5fd4c5a10eeb3029d71224d7de2a1fb'
MANIFEST = 'e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07'
EVIDENCE = ROOT / 'evidence-preparation-continuation-2'
WORKSPACE = ROOT / 'workspace-preparation-continuation-2'
TEMPORARY = ROOT / 'tmp/preparation-continuation-2'
# Keep the genuine historical observation unchanged; rebind only the three
# consumed fresh-output roles before performing current absence checks.
FRESH_OUTPUT_REBINDINGS = {
    str(ROOT / 'evidence-preparation-continuation-1'): EVIDENCE,
    str(ROOT / 'workspace-preparation-continuation-1'): WORKSPACE,
    str(ROOT / 'tmp/preparation-continuation-1'): TEMPORARY,
}
NAMES = ['go-version', 'xcode-version', 'iphoneos-version', 'iphonesimulator-version',
         'tantivy-ios-arm64-original-symbols', 'tantivy-ios-arm64-native-symbols',
         'tantivy-ios-arm64-sim-original-symbols', 'tantivy-ios-arm64-sim-native-symbols',
         'module-graph', 'install-bind-tools', 'gomobile-init']
KEYS = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_size',
        'st_mtime_ns', 'st_ctime_ns', 'st_nlink')

def require(ok, why):
    if not ok: raise RuntimeError(why)

def metadata(s):
    return {k: str(getattr(s, k)) for k in KEYS}

def physical(path):
    path = Path(path)
    require(path.is_absolute() and str(path) == os.path.normpath(str(path)),
            'continuation_input_path_not_canonical')
    for parent in reversed(path.parents):
        require(stat.S_ISDIR(parent.lstat().st_mode), 'continuation_input_parent_not_physical')
    return path

def read(row, pulse, retain=False):
    path = physical(row['path'])
    pulse()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_uid == 501 and before.st_nlink == 1
                and before.st_size <= 512 * 1024**2,
                'continuation_input_not_bounded_owned_regular_file:' + str(path))
        if 'bytes' in row: require(before.st_size == row['bytes'], 'continuation_input_length_changed')
        if 'mode' in row: require(stat.S_IMODE(before.st_mode) == row['mode'], 'continuation_input_mode_changed')
        if 'metadata' in row:
            require(all(str(getattr(before, k)) == v for k, v in row['metadata'].items()),
                    'continuation_original_metadata_changed:' + str(path))
        require(not retain or before.st_size <= 1024**2, 'continuation_retained_body_bound')
        h, count, chunks = hashlib.sha256(), 0, []
        while True:
            pulse()
            block = os.read(fd, 1024**2)
            if not block: break
            count += len(block)
            require(count <= before.st_size, 'continuation_input_grew')
            h.update(block)
            if retain: chunks.append(block)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    require(metadata(before) == metadata(after) == metadata(path.lstat())
            and count == before.st_size and h.hexdigest() == row['sha256'],
            'continuation_input_identity_or_hash_changed:' + str(path))
    return {'path': str(path), 'bytes': count, 'sha256': h.hexdigest(),
            'metadata': metadata(before)}, b''.join(chunks)

def load(plan, window, root):
    expected = {'schema': 'native-current-closed-preparation-continuation-v1',
                'inputManifest': {'path': str(HERE / 'closed-preparation-inputs.json'),
                                  'bytes': INPUTS_BYTES, 'sha256': INPUTS_SHA},
                'predecessorReceiptSHA256': PRIOR_SHA,
                'freshEvidence': str(EVIDENCE), 'freshWorkspace': str(WORKSPACE),
                'freshTemporary': str(TEMPORARY), 'firstUncompletedCommand': 'mobile-gateway-build',
                'historicalResumeFlagsAllowed': False, 'seedWritesAllowed': False}
    require(root == ROOT and plan.get('preparationContinuation') == window.get('preparationContinuation') == expected,
            'exact_current_preparation_continuation_grant_required')
    _, raw = read(expected['inputManifest'], lambda: None, True)
    data = json.loads(raw)
    require(data['schema'] == 'native-current-closed-preparation-inputs-v1'
            and data['sourceManifestSHA256'] == MANIFEST
            and data['priorReceipt']['path'] == str(ROOT / 'evidence/receipt.json')
            and data['priorReceipt']['sha256'] == PRIOR_SHA
            and data['priorWrapperReceipt']['path'] == str(PRIOR_WRAPPER)
            and data['priorWrapperReceipt']['sha256'] == PRIOR_WRAPPER_SHA
            and data['reusedCompletedCommandNames'] == NAMES
            and len(data['protectedOriginals']) == 78,
            'exact_retained_preparation_originals_required')
    _, raw = read(data['priorReceipt'], lambda: None, True)
    prior = json.loads(raw)
    require(prior['status'] == 'FAIL' and prior['sourceManifestSHA256'] == MANIFEST
            and prior['sourceFilesVerified'] == 4930 and prior['slicePhase'] == 'simulator'
            and prior['controllerCommit'] == '2616224181db5d1be8d1a98a568270fdf64b5209'
            and prior['controllerSHA256'] == '572325f8f8ee3859345f15c55b4a80f6e28928ec5205b2164558edb656e213dd'
            and prior['firstFailure'] == {'type':'RuntimeError', 'message':'native_remaining_estimate_and_live_reserve_unavailable'}
            and prior['allKnownGroupsClosed'] is True and prior['commandCustodyBlocked'] is False
            and set(prior['ownedGroups']) == set(prior['positivelyAbsentGroups'])
            and len(prior['ownedGroups']) == len(set(prior['ownedGroups'])) == 12
            and prior['applicationBuilds'] == prior['nativeAcceptanceTestsExecuted'] == prior['appleTestsExecuted'] == 0
            and prior['currentNative64AppleRuntimeAccepted'] is False,
            'only_exact_closed_current_preparation_failure_may_continue')
    require([c['name'] for c in prior['commands']] == NAMES + ['mobile-gateway-build'],
            'exact_eleven_completed_steps_and_interrupted_gateway_required')
    for command in prior['commands'][:-1]:
        result = command['originalOwnerResult']
        require(command['status'] == 'PASS_EXIT_0' and command['exitCode'] == 0
                and result['status'] == 'PASS_COMMAND' and result['exitCode'] == 0
                and result['ownedGroupObservationStatus'] == 'ABSENT_ESRCH'
                and result['cleanupErrors'] == [] and result['termination'] == [],
                'completed_preparation_outcome_not_qualified')
    failed = prior['commands'][-1]['lastOriginalOwnerOutcome']
    require(prior['commands'][-1]['status'] == 'FAIL' and failed['exitCode'] == -15
            and failed['ownedGroupObservationStatus'] == 'ABSENT_ESRCH'
            and failed['cleanupErrors'] == [] and failed['interruption'] == prior['firstFailure']
            and len(failed['termination']) == 1
            and failed['termination'][0]['waitStatus'] == 'CHILD_REAPED',
            'original_gateway_failure_and_positive_closure_required')
    _, raw = read(data['priorWrapperReceipt'], lambda: None, True)
    wrapper = json.loads(raw)
    require(wrapper['status'] == 'FAIL' and wrapper['allKnownGroupsClosed'] is True
            and wrapper['originalNativeReceipt']['sha256'] == PRIOR_SHA
            and wrapper['firstFailure'] == prior['firstFailure'],
            'original_wrapper_failure_must_remain_closed_and_unqualified')
    require(data['productsObservation']['path'] == str(HERE / 'closed-preparation-products.original.json'),
            'fixed_products_observation_path_required')
    _, raw = read(data['productsObservation'], lambda: None, True)
    products = json.loads(raw)
    require(products['schema'] == 'native-closed-preparation-products-observation-v1'
            and products['status'] == 'PASS_FIXED_PRODUCTS_READ_ONLY_NOT_CONTINUATION_ADMISSION'
            and products['firstFailure'] is None and products['childrenStarted'] == products['compilerInvocations'] == 0
            and products['root'] == str(ROOT)
            and [r['path'] for r in products['files']] == [str(ROOT/'tools'/n) for n in ('go','gomobile','gobind')]
            and products['trees'][0]['path'] == str(ROOT/'go-state/pkg/gomobile')
            and products['trees'][0]['files'] == [] and len(products['trees'][0]['directories']) == 1
            and products['trees'][1]['path'] == str(ROOT/'mobile-gateway-fixture')
            and len(products['trees'][1]['directories']) == 3 and len(products['trees'][1]['files']) == 1,
            'complete_fixed_products_observation_required')
    for row in products['futureOutputs']:
        path = physical(FRESH_OUTPUT_REBINDINGS.get(row['path'], row['path']))
        require(row['exists'] is False and not path.exists() and not path.is_symlink(),
                'continuation_future_output_already_exists:' + str(path))
    return {'data': data, 'prior': prior, 'products': products}

def verify(value, pulse, before=None):
    data, prior, products = value['data'], value['prior'], value['products']
    rows = data['protectedOriginals'] + data['authenticatedProofCopies'] + products['files'] + products['trees'][1]['files']
    for item in prior['authenticatedMetadataCacheSeeds']['files']:
        rows.append({k:item[k] for k in ('path','bytes','sha256')})
    rows += [{'path':str(ROOT/'source/heart/deps/libs'/lib['platform']/'libtantivy_go.a'),
              'sha256':lib['nativeLibrarySHA256']} for lib in prior['nativeDependencies']['libraries']]
    require(len(rows) == len({row['path'] for row in rows}) == 126,
            'exact_finite_continuation_input_census_required')
    files, authenticated_cache_bytes = [], []
    for row in rows:
        path = Path(row['path'])
        require(path == PRIOR_WRAPPER or path.is_relative_to(ROOT)
                or str(path).startswith('/Users/m1/caches/anytapy-go-mod/cache/download/'),
                'continuation_input_outside_fixed_original_roots')
        item, _ = read(row, pulse)
        if str(path).startswith('/Users/m1/caches/anytapy-go-mod/cache/download/'):
            # Go's owned module cache is mutable. Preserve its authenticated
            # bytes without pretending its inode/timestamps are immutable proof.
            authenticated_cache_bytes.append({k:item[k] for k in ('path','bytes','sha256')})
        else:
            files.append(item)
    directory_identities = []
    for tree in products['trees']:
        expected_names = {r['path'] for r in tree['directories'] + tree['files']}
        if before is None:
            actual = {str(Path(tree['path']))}
            for d in tree['directories']:
                path = physical(d['path']); pulse()
                actual.update(str(path/name) for name in os.listdir(path))
            require(actual == expected_names, 'unexecuted_preparation_tree_inventory_changed')
        for d in tree['directories']:
            path = physical(d['path']); pulse(); s = path.lstat()
            require(stat.S_ISDIR(s.st_mode) and s.st_uid == 501,
                    'original_preparation_directory_not_physical_owned')
            identity = {k:str(getattr(s,k)) for k in ('st_dev','st_ino','st_mode','st_uid','st_gid')}
            require(all(identity[k] == d['metadata'][k] for k in identity),
                    'original_preparation_directory_replaced')
            directory_identities.append({'path':str(path), **identity})
    if before is None:
        for row in products['futureOutputs']:
            path = physical(FRESH_OUTPUT_REBINDINGS.get(row['path'], row['path'])); pulse()
            if path == EVIDENCE:
                require(path.is_dir() and stat.S_IMODE(path.lstat().st_mode) == 0o700,
                        'exclusive_continuation_evidence_directory_required')
                continue
            require(row['exists'] is False and not path.exists() and not path.is_symlink(),
                    'continuation_future_output_already_exists:' + str(path))
        for command in prior['commands']:
            expected = command.get('originalOwnerResult', command.get('lastOriginalOwnerOutcome'))
            path = ROOT/'evidence/owned-commands'/command['name']/'result.json'
            row = next(x for x in rows if x['path'] == str(path))
            _, raw = read(row, pulse, True)
            require(json.loads(raw) == expected, 'original_owned_outcome_join_changed')
    answer = {'files':files, 'originalDirectoryIdentities':directory_identities,
              'authenticatedCacheBytes':authenticated_cache_bytes,
              'predecessorReceiptSHA256':PRIOR_SHA, 'predecessorStatus':'FAIL',
              'reusedCompletedCommands':11, 'newSeedWrites':0,
              'noHistoricalProcessProbe':True}
    if before is not None: require(answer == before, 'continued_preparation_originals_changed')
    return answer

def stage(value, evidence, pulse):
    require(evidence == EVIDENCE and evidence.is_dir() and evidence.resolve() == evidence,
            'fresh_continuation_evidence_required')
    WORKSPACE.mkdir(mode=0o700)
    TEMPORARY.mkdir(mode=0o700)
    copied = []
    for source, target in ((ROOT/'workspace/go.work',WORKSPACE/'go.work'),
                           (ROOT/'workspace/go.work.sum',WORKSPACE/'go.work.sum'),
                           (ROOT/'evidence/module-graph.log',evidence/'module-graph.log')):
        row = next(r for r in value['data']['protectedOriginals'] if r['path'] == str(source))
        _, body = read(row, pulse, True)
        fd = os.open(target, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd,'wb') as f:
            f.write(body); f.flush(); os.fsync(f.fileno())
        out, _ = read({'path':str(target),'bytes':len(body),'sha256':row['sha256'],'mode':0o600},pulse)
        copied.append(out)
    require(sum(r['bytes'] for r in copied[:2]) == 28557 and copied[2]['bytes'] == 264413,
            'exact_small_workspace_and_graph_copies_required')
    return copied
