"""Device-only preparation reuse from the exact closed current simulator.

No historical resume flag is enabled. The simulator receipt and its failed
preparation ancestor remain original records. Device source is independently
materialized and checked; only fixed tools, proof files and native libraries
are copied. Workspace/graph source prefixes are rebound with whole inverses.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import stat

ROOT = Path('/Users/m1/development/anytype-d-active-20261125/native64-apple-20261128/pinkha-dual-native-v1-e30582913f15-device')
DONOR_ROOT = ROOT.with_name(ROOT.name.removesuffix('-device') + '-simulator')
HERE = Path(__file__).resolve().parent
INPUTS_SHA = 'a4a6a6d40270768f67d97ebe7c99f1af3b6bc80695aebbe22be09f0d7be3fd43'
INPUTS_BYTES = 194934
PRIOR_SHA = 'e6cdff1f58cc7909ec6608bef505cb80af07fe0a5a4f6c63787d4501c58d1735'
PRIOR_STATUS = 'SOURCE_VERIFIED_SINGLE_GO_RUNTIME_APPLE_SLICE_BUILT_NOT_ACCEPTED'
PRIOR_WRAPPER = Path('/Users/m1/builds/pinkha-native64-simulator-owner-resource-20261129-3/receipt.json')
PRIOR_WRAPPER_SHA = 'afa1fc84bb15c4c148478cc68bc81aa65ae86a438e2fb1650bdd344363574d77'
MANIFEST = 'e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07'
EVIDENCE = ROOT / 'evidence-device-continuation-1'
WORKSPACE = ROOT / 'workspace-device-continuation-1'
TEMPORARY = ROOT / 'tmp/device-continuation-1'
PREPARATION_ALLOWANCE_BYTES = 97443840
ESTIMATED_INCREMENT_BYTES = 4768817152
NAMES = ['go-version','xcode-version','iphoneos-version','iphonesimulator-version',
         'mobile-gateway-build','mobile-gateway-original-json','combined-gomobile-bind',
         'tantivy-repack-ios-arm64-sim','symbols-ios-arm64-simulator',
         'slice-sdk-path','generated-actual-swift-entry-typecheck']
PREPARATION_NAMES = ['go-version','xcode-version','iphoneos-version','iphonesimulator-version',
         'tantivy-ios-arm64-original-symbols','tantivy-ios-arm64-native-symbols',
         'tantivy-ios-arm64-sim-original-symbols','tantivy-ios-arm64-sim-native-symbols',
         'module-graph','install-bind-tools','gomobile-init']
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

def absent_output(path):
    path = Path(path)
    require(path.is_relative_to(ROOT) and str(path) == os.path.normpath(str(path)),
            'device_output_not_canonical_inside_root')
    current = ROOT
    require(physical(current).is_dir(), 'physical_device_materialization_root_required')
    for name in path.relative_to(ROOT).parts[:-1]:
        current = current/name
        try:
            value = current.lstat()
        except FileNotFoundError:
            return path
        require(stat.S_ISDIR(value.st_mode) and value.st_uid == 501,
                'device_output_ancestor_not_owned_physical')
    require(not path.exists() and not path.is_symlink(), 'device_output_already_exists:' + str(path))
    return path

def load(plan, window, root):
    expected = {'schema':'native-device-from-closed-simulator-v1',
        'inputManifest':{'path':str(HERE/'closed-preparation-inputs.json'),
                         'bytes':INPUTS_BYTES,'sha256':INPUTS_SHA},
        'predecessorReceiptSHA256':PRIOR_SHA,'predecessorStatus':PRIOR_STATUS,
        'freshEvidence':str(EVIDENCE),'freshWorkspace':str(WORKSPACE),
        'freshTemporary':str(TEMPORARY),'firstCompilerCommand':'combined-gomobile-bind',
        'historicalResumeFlagsAllowed':False,'seedWritesAllowed':False}
    require(root == ROOT and plan.get('preparationContinuation')
            == window.get('preparationContinuation') == expected,
            'exact_device_simulator_reuse_grant_required')
    _, raw = read(expected['inputManifest'], lambda:None, True)
    data = json.loads(raw)
    require(data['schema'] == 'native-device-from-closed-simulator-inputs-v1'
            and data['sourceManifestSHA256'] == MANIFEST
            and data['donorRoot'] == str(DONOR_ROOT) and data['deviceRoot'] == str(ROOT)
            and data['priorReceipt']['path'] == str(DONOR_ROOT/'evidence-preparation-continuation-2/receipt.json')
            and data['priorReceipt']['sha256'] == PRIOR_SHA
            and data['priorWrapperReceipt']['path'] == str(PRIOR_WRAPPER)
            and data['priorWrapperReceipt']['sha256'] == PRIOR_WRAPPER_SHA
            and len(data['protectedOriginals']) == 213 and len(data['authenticatedCacheBytes']) == 8
            and data['donorActualCommandNames'] == NAMES
            and data['stageFileCount'] == 42 and data['stageLogicalBytes'] == 96285300
            and data['stageRounded4096Bytes'] == 96395264
            and data['stageDirectoryAllowanceBytes'] == 1048576
            and data['maximumCreatedDirectories'] == 64
            and data['devicePreparationAllowanceBytes'] == PREPARATION_ALLOWANCE_BYTES
            and data['measuredSimulatorSampledPositiveGrowthBytes'] == 4671373312
            and data['estimatedDeviceIncrementBytes'] == ESTIMATED_INCREMENT_BYTES,
            'complete_exact_device_reuse_inputs_required')
    require(data['sourceMaterialization']['device'] == plan['materializationReceipt']
            and data['sourceMaterialization']['device']['sha256']
                == 'fa8b68067ede834272202eba63995e755b9afe1acd924f1158c513d6ad5cb3f7',
            'actual_independent_device_materialization_required')
    _, raw = read(data['priorReceipt'], lambda:None, True)
    prior = json.loads(raw)
    require(prior['status'] == PRIOR_STATUS and prior['sourceManifestSHA256'] == MANIFEST
            and prior['sourceUnchanged'] is True and prior['sourceFilesVerified'] == 4930
            and prior['slicePhase'] == 'simulator'
            and prior['controllerCommit'] == '32262729132b843cf50fe83283d5c9bd9f5028f8'
            and prior['controllerSHA256'] == '987e37c84f754d0f80a3ce34c152544a177f6adf12ad8c7c9248b0e47cd3622f'
            and prior['sourceMaterializationReceiptSHA256'] == data['sourceMaterialization']['donorSHA256']
            and prior['firstFailure'] is None and prior['secondaryErrors'] == []
            and prior['allKnownGroupsClosed'] is True and prior['commandCustodyBlocked'] is False
            and set(prior['ownedGroups']) == set(prior['positivelyAbsentGroups'])
            and len(prior['ownedGroups']) == len(set(prior['ownedGroups'])) == 11
            and prior['applicationBuilds'] == prior['nativeAcceptanceTestsExecuted'] == prior['appleTestsExecuted'] == 0
            and prior['currentNative64AppleRuntimeAccepted'] is False
            and prior['preparationContinuationCustodyBefore'] == prior['preparationContinuationCustodyAfter'],
            'only_exact_closed_simulator_production_may_supply_device_inputs')
    require([c['name'] for c in prior['commands']] == NAMES
            and [c['name'] for c in prior['reusedPreparationCommands']] == PREPARATION_NAMES
            and prior['reusedPreparationCommands'] == data['reusedPreparationCommands'],
            'exact_current_and_historical_command_census_required')
    for command in prior['commands'] + prior['reusedPreparationCommands']:
        result = command['originalOwnerResult']
        require(command['status'] == 'PASS_EXIT_0' and command['exitCode'] == 0
                and result['status'] == 'PASS_COMMAND' and result['exitCode'] == 0
                and result['ownedGroupObservationStatus'] == 'ABSENT_ESRCH'
                and result['cleanupErrors'] == [] and result['termination'] == [],
                'original_completed_outcome_not_qualified')
    require(prior['originalCurrentPreparationFailureSHA256'] == data['priorCurrentFailureSHA256']
            == 'd979edb98292e9d8257ba6cb428a03fb702fa9291d77950f10abfcdaaeaf4576',
            'original_failed_preparation_record_must_remain_distinct')
    _, raw = read(data['priorWrapperReceipt'], lambda:None, True)
    wrapper = json.loads(raw)
    require(wrapper['status'] == 'PASS_RUNTIME18_NATIVE_WRAPPER_NOT_ACCEPTED'
            and wrapper['allKnownGroupsClosed'] is True and wrapper['firstFailure'] is None
            and wrapper['secondaryErrors'] == [] and wrapper['originalNativeReceipt']['sha256'] == PRIOR_SHA,
            'actual_simulator_wrapper_positive_closure_required')
    initref = data['initializedGoStateOriginal']
    require(initref['path'] == str(HERE/'simulator-preparation-products.original.json')
            and initref['sha256'] == 'f6e4233f4a398ecd303737ac4049f9aa190579a4111230ba8edf0a10a17fa48b',
            'original_initialized_go_state_observation_required')
    _, raw = read(initref, lambda:None, True)
    original_products = json.loads(raw)
    initialized = original_products['trees'][0]
    require(original_products['status'] == 'PASS_FIXED_PRODUCTS_READ_ONLY_NOT_CONTINUATION_ADMISSION'
            and initialized['path'] == str(DONOR_ROOT/'go-state/pkg/gomobile')
            and initialized['files'] == [] and len(initialized['directories']) == 1,
            'reproduce_only_original_observed_empty_initialized_go_state')
    for name in data['futureOutputs']:
        absent_output(name)
    stage = data['stageFiles']
    require(len(stage) == len({r['relativeTarget'] for r in stage}) == 42
            and sum(r['bytes'] for r in stage) == 96285300,
            'fixed_device_preparation_copy_census_required')
    workspace = next(r for r in stage if r['relativeTarget'] == str(WORKSPACE.relative_to(ROOT)/'go.work'))
    graph = next(r for r in stage if r['relativeTarget'] == str(EVIDENCE.relative_to(ROOT)/'module-graph.log'))
    return {'data':data,'prior':prior,'workspaceSHA256':workspace['sha256'],
            'moduleGraphSHA256':graph['sha256']}

def verify(value, pulse, before=None):
    data, prior = value['data'], value['prior']
    rows = data['protectedOriginals']
    require(len(rows) == len({r['path'] for r in rows}) == 213,
            'exact_donor_original_census_required')
    files = []
    for row in rows:
        path = Path(row['path'])
        require(path.is_relative_to(DONOR_ROOT) or path in (
                    PRIOR_WRAPPER,
                    Path('/Users/m1/builds/pinkha-native64-simulator-owner-resource-20261129-1/receipt.json')),
                'donor_original_outside_fixed_protected_roots')
        item, _ = read(row, pulse)
        files.append(item)
    authenticated = []
    for row in data['authenticatedCacheBytes']:
        require(row['path'].startswith('/Users/m1/caches/anytapy-go-mod/cache/download/'),
                'exact_authenticated_module_metadata_root_required')
        item, _ = read(row, pulse)
        authenticated.append({k:item[k] for k in ('path','bytes','sha256')})
    identities = []
    for d in data['originalDirectoryIdentities']:
        path = physical(d['path']); pulse(); s = path.lstat()
        require(path.is_relative_to(DONOR_ROOT) and stat.S_ISDIR(s.st_mode) and s.st_uid == 501,
                'original_preparation_directory_not_physical_owned')
        identity = {k:str(getattr(s,k)) for k in ('st_dev','st_ino','st_mode','st_uid','st_gid')}
        require(all(identity[k] == d[k] for k in identity), 'original_preparation_directory_replaced')
        identities.append({'path':str(path),**identity})
    if before is None:
        for name in data['futureOutputs']:
            path = Path(name); pulse()
            if path == EVIDENCE:
                require(path.is_dir() and stat.S_IMODE(path.lstat().st_mode) == 0o700,
                        'fresh_device_evidence_directory_required')
                continue
            absent_output(path)
        for command in prior['commands']:
            path = DONOR_ROOT/'evidence-preparation-continuation-2/owned-commands'/command['name']/'result.json'
            row = next(r for r in rows if r['path'] == str(path))
            _, raw = read(row, pulse, True)
            require(json.loads(raw) == command['originalOwnerResult'], 'original_owned_outcome_join_changed')
    answer = {'files':files,'originalDirectoryIdentities':identities,
              'authenticatedCacheBytes':authenticated,'predecessorReceiptSHA256':PRIOR_SHA,
              'predecessorStatus':PRIOR_STATUS,'originalPreparationFailureSHA256':data['priorCurrentFailureSHA256'],
              'reusedPreparationCommands':11,'reusedGatewayMethods':3,'newSeedWrites':0,
              'noHistoricalProcessProbe':True}
    if before is not None:
        require(answer == before, 'device_donor_originals_changed')
    return answer

def stage(value, evidence, pulse):
    data = value['data']
    require(evidence == EVIDENCE and evidence.is_dir() and evidence.resolve() == evidence,
            'fresh_device_evidence_required')
    created = []
    def directory(path):
        path = Path(path)
        require(path.is_relative_to(ROOT) and str(path) == os.path.normpath(str(path)),
                'device_copy_directory_outside_root')
        if path == ROOT:
            require(physical(path).is_dir(), 'existing_device_materialization_required')
            return
        directory(path.parent)
        try:
            s = path.lstat()
        except FileNotFoundError:
            pulse()
            require(len(created) < data['maximumCreatedDirectories'], 'device_preparation_directory_bound')
            path.mkdir(mode=0o700)
            created.append(str(path))
            s = path.lstat()
        require(stat.S_ISDIR(s.st_mode) and s.st_uid == 501, 'device_copy_parent_not_owned_physical')
    for path in (WORKSPACE, TEMPORARY, ROOT/'tools', ROOT/'go-state/pkg/gomobile'):
        directory(path)
    copied = []
    for row in data['stageFiles']:
        relative = Path(row['relativeTarget'])
        require(not relative.is_absolute() and all(x not in ('','.','..') for x in relative.parts)
                and '\\' not in row['relativeTarget'], 'fixed_device_copy_target_required')
        target = ROOT/relative
        directory(target.parent)
        source = physical(row['source']['path'])
        require(source.is_relative_to(DONOR_ROOT), 'device_copy_source_outside_donor')
        transformed = row['transformation'] == 'SOURCE_PREFIX_ONLY'
        require(transformed or row['transformation'] == 'IDENTICAL', 'unknown_copy_transformation')
        source_row = next(r for r in data['protectedOriginals'] if r['path'] == str(source))
        require(source_row['bytes'] == row['source']['bytes']
                and source_row['sha256'] == row['source']['sha256'], 'device_copy_source_pin_changed')
        _, body = read(source_row, pulse, transformed)
        if transformed:
            require(relative in (WORKSPACE.relative_to(ROOT)/'go.work',
                                 EVIDENCE.relative_to(ROOT)/'module-graph.log'),
                    'source_prefix_rebinding_scope')
            old, new = str(DONOR_ROOT/'source').encode(), str(ROOT/'source').encode()
            expected_count = 4 if relative.name == 'go.work' else 8
            require(body.count(old) == expected_count and new not in body,
                    'original_source_prefix_occurrences_changed')
            original = body
            body = body.replace(old,new)
            require(body.replace(new,old) == original and str(DONOR_ROOT).encode() not in body
                    and len(body) == row['bytes']
                    and hashlib.sha256(body).hexdigest() == row['sha256'],
                    'only_exact_whole_source_prefix_rebinding_allowed')
        fd = os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,row['mode'])
        with os.fdopen(fd,'wb') as outgoing:
            os.fchmod(outgoing.fileno(),row['mode'])
            if transformed:
                outgoing.write(body)
            else:
                incoming = os.open(source,os.O_RDONLY|os.O_NOFOLLOW)
                try:
                    original_stat = os.fstat(incoming)
                    require(all(str(getattr(original_stat,k)) == v
                                for k,v in source_row['metadata'].items()),
                            'device_copy_source_changed_before_open')
                    h, count = hashlib.sha256(),0
                    while True:
                        pulse()
                        block = os.read(incoming,1024**2)
                        if not block: break
                        count += len(block)
                        require(count <= row['bytes'], 'device_copy_input_grew')
                        h.update(block);outgoing.write(block)
                    require(count == row['bytes'] and h.hexdigest() == row['sha256']
                            and metadata(original_stat) == metadata(os.fstat(incoming))
                            == metadata(source.lstat()), 'device_copy_input_changed')
                finally:
                    os.close(incoming)
            outgoing.flush();os.fsync(outgoing.fileno())
        out,_ = read({'path':str(target),'bytes':row['bytes'],
                      'sha256':row['sha256'],'mode':row['mode']},pulse)
        copied.append(out)
    require(len(copied) == 42 and sum(r['bytes'] for r in copied) == 96285300
            and not any((ROOT/'go-state/pkg/gomobile').iterdir()),
            'exact_device_copies_and_observed_initialized_state_required')
    return {'files':copied,'createdDirectories':created,'logicalBytes':96285300,
            'rounded4096FileAllowanceBytes':96395264,'directoryAllowanceBytes':1048576,
            'initializedGoState':'REPRODUCED_ORIGINAL_OBSERVED_EMPTY_TREE_NO_NEW_INIT_COMMAND',
            'sourceGraphPrefixReboundOnly':True,'donorFilesModified':False}
