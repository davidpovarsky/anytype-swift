"""Independently restore authenticated pre-event originals for original final gates.

The old same-path physical custody failure remains a failure with unknown cause.
No old inode identity is asserted, repaired, retimed, or transferred to this copy.
"""
import argparse
import copy
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

from application_release_cross_mac_runtime import (
    ANCHOR_SHA, FAILED, SCHEMA, SOURCE, anchor, canonical, digest, machine_identity,
    observe_checkout, read, read_exact, require, tree_inventory, unpack,
    validate_failure, validate_handoff, verify_control as verify_runtime_control, write_new)
from application_release_simulator_native_postbuild import snapshot
from release_contract import (
    CONFIGURATION, REPOSITORY, controller_observation, timestamp, validate_execution)

HERE = Path(__file__).resolve().parent
PROFILE = HERE / 'release-simulator01-restored-finalization-inputs.json'
PROFILE_SHA = 'ec88048584ee8db03ce03a28fdd75581bc253acfd242833b4eada492e3067a1f'
PARENT = '22f87ff681b0e858c2c9f8dc97c53d300cbe08fa'
RESTORED_SCHEMA = 'otzaria.original-editor.independent-restored-finalization/1'


def profile():
    p = read_exact(PROFILE, PROFILE_SHA)
    require(p['schema'] == RESTORED_SCHEMA.replace('/1', '-input/1')
            and p['source_sha'] == SOURCE and p['parent_control'] == PARENT
            and p['anchor_sha256'] == ANCHOR_SHA
            and p['physical_event_cause'] == 'UNKNOWN'
            and p['old_same_path_custody_status'] == 'FAILED_PRESERVED_NOT_READMITTED'
            and p['compiler_physical_identity_transferred'] is False
            and p['old_physical_identity_survived'] is False
            and p['new_framework_builds'] == p['new_consumer_builds']
                == p['native_reexports'] == p['new_runtime_runs'] == 0
            and p['acceptance'] == 'PROVENANCE_ONLY_NOT_ACCEPTANCE',
            'Unreviewed independent restoration scope')
    return p


def exact_file(path, row):
    path = Path(path)
    require(path.is_file() and not path.is_symlink() and path.resolve(strict=True) == path
            and ('bytes' not in row or path.stat().st_size == row['bytes'])
            and digest(path) == row['sha256'], 'Authenticated restoration input changed: ' + str(path))
    return path


def verify_prior_refusals(p):
    rows = []
    for row in p['prior_admission_files']:
        path = exact_file(row['path'], row)
        rows.append(dict(row, bytes=path.stat().st_size))
    results = [read(r['path']) for r in rows if r['role'] == 'closed-admission-result']
    require(len(results) == 2 and all(
        v['returncode'] == 1 and v['source'] == SOURCE and v['control'] == PARENT
        and datetime.fromisoformat(v['finished_at']) >= datetime.fromisoformat(v['started_at'])
        for v in results), 'Original failed finalization admissions are not terminal failures')
    second = results[1]
    require(second['status'] == 'FAIL'
            and second['phase'] == 'FINALIZATION_ADMISSION_BEFORE_QUALIFICATION'
            and second['prior_finalization_admission_sha256'] ==
                next(r['sha256'] for r in rows if r['role'] == 'closed-admission-result'),
            'The retained original physical-custody refusal was changed')
    return {'physical_event_cause': 'UNKNOWN',
            'old_same_path_custody_status': 'FAILED_PRESERVED_NOT_READMITTED',
            'files': rows, 'acceptance': 'NO_QUALIFICATION_GRANTED_BY_OLD_REFUSALS'}


def verify_controller(root, p):
    value = controller_observation(Path(root))
    require(value['sha'] != PARENT and value['root'] == str(root),
            'Restoration must have its own committed controller identity')
    inv = read(Path(root) / 'Tools/OriginalEditor/ApplicationRelease/RELEASE_RESTORED_FINALIZATION_INVERSE.json')
    require(inv['parent'] == PARENT and inv['profile_sha256'] == PROFILE_SHA,
            'Restoration inverse belongs to another source')
    for name, row in inv['unchanged_original_files'].items():
        path = Path(root) / name
        require(digest(path) == row['sha256'] and path.stat().st_size == row['bytes']
                and path.read_bytes() == subprocess.check_output(
                    ['git', '--no-replace-objects', '-C', str(root), 'show', PARENT + ':' + name]),
                'An original admission, runtime, ownership, transport or package helper changed')
    for name, row in inv['new_files'].items():
        exact_file(Path(root) / name, row)
    require(set(value['files']) == set(inv['unchanged_original_files']) | set(inv['new_files']) |
            {'Tools/OriginalEditor/ApplicationRelease/RELEASE_RESTORED_FINALIZATION_INVERSE.json'},
            'Undeclared restoration execution input')
    return value


def semantic_snapshot(rows):
    keys = {'file': ('kind', 'mode', 'bytes', 'sha256'),
            'directory': ('kind', 'mode'), 'symlink': ('kind', 'mode', 'target')}
    return {name: {key: row[key] for key in keys[row['kind']]} for name, row in rows.items()}


def original_args(root, a, previous, request):
    original = previous['execution_identity']['local_execution']
    descriptor = Path(original['evidence_root']) / 'release-execution.json'
    require(read(descriptor) == original
            and digest(descriptor) == previous['execution_identity']['local_execution_sha256'],
            'Original Release compiler descriptor changed')
    raw = original['controller_argv'][1:]
    require(len(raw) % 2 == 0 and len(set(raw[::2])) == len(raw[::2]),
            'Ambiguous retained original compiler arguments')
    values = {key.removeprefix('--').replace('-', '_'): value for key, value in zip(raw[::2], raw[1::2])}
    for name in ('root', 'evidence', 'work', 'abi_execution', 'abi_source_before', 'abi_receipt',
                 'simulator_qualification', 'archived_component', 'archived_verification',
                 'control_root', 'package_cache_seed'):
        if values.get(name) is not None:
            values[name] = Path(values[name])
    require(values['root'] == root and str(values['work']) == a['original_work']
            and values['sdk_source'] == SOURCE and values['platform'] == 'iphonesimulator',
            'Retained original compiler argument custody changed')
    values.update(evidence=request.evidence, work=request.work, control_root=request.control_root)
    return argparse.Namespace(**values), original, descriptor


def stage_original_owned_copies(args, p, a, restored):
    from product_inventory import inventory
    from application_split_release_package_cache import stage, clone_file
    work, evidence, root = args.work, args.evidence, args.root
    source_export = Path(a['original_work']) / 'distribution'
    expected = a['distribution_manifest']['files']
    require(len(expected) == p['original_distribution_members']
            and sum(v['bytes'] for v in expected.values()) == p['original_distribution_bytes']
            and inventory(source_export) == expected,
            'Retained SDK bytes differ from the authenticated pre-event full distribution manifest')
    export_tree = tree_inventory(source_export)
    shutil.copytree(source_export, work / 'distribution', symlinks=True, copy_function=clone_file)
    require(tree_inventory(work / 'distribution') == export_tree
            and tree_inventory(source_export) == export_tree
            and inventory(work / 'distribution') == expected,
            'Independent cloned SDK differs or changed its retained donor')
    consumer = work / 'consumer-derived/Build/Products/Release-iphonesimulator/OriginalEditorConsumer.app'
    consumer.parent.mkdir(parents=True)
    shutil.copytree(restored / 'OriginalEditorConsumer.app', consumer,
                    symlinks=True, copy_function=clone_file)
    consumer_physical = snapshot(consumer, root)
    require(semantic_snapshot(consumer_physical) == a['consumer_inventory'],
            'Independent restored signed consumer bytes, modes or membership differ')
    helper = HERE / 'application_split_release_package_cache.py'
    require(digest(helper) == p['cache_helper_sha256']
            and digest(HERE / 'application-split-release-package-cache.json') == p['cache_policy_sha256'],
            'The existing current917 private-cache authority changed')
    derived = work / 'producer-derived'
    cache = stage(root, args.package_cache_seed, derived, evidence, work,
                  read(restored / 'proof/source-before.json'),
                  args.simulator_qualification, args.simulator_qualification_sha256)
    require(cache['status'] == 'QUALIFIED_PRIVATE_PACKAGE_INPUTS_ONLY'
            and cache['source_donor_unchanged'] is True
            and cache['cloned_only_source_packages'] is True
            and cache['copied_compiler_outputs'] == 0
            and cache['clone_fallback_allowed'] is False
            and set(x.name for x in derived.iterdir()) == {'SourcePackages'},
            'Restoration cache copied compiler outputs or granted native acceptance')
    old_stat = derived.stat()
    quarantined = work / 'producer-derived-preserved'
    require(not os.path.lexists(quarantined), 'Existing restored private quarantine')
    derived.rename(quarantined)
    current = quarantined.stat()
    require(not os.path.lexists(derived)
            and (old_stat.st_dev, old_stat.st_ino) == (current.st_dev, current.st_ino),
            'Private source-only cache was copied instead of exactly quarantined')
    return consumer_physical, {
        'distribution_source': str(source_export), 'distribution_copy': str(work / 'distribution'),
        'distribution_manifest_sha256': p['original_distribution_manifest_sha256'],
        'distribution_files': len(expected), 'distribution_bytes': p['original_distribution_bytes'],
        'distribution_tree_sha256': canonical(export_tree),
        'consumer_copy': str(consumer), 'consumer_inventory_sha256': canonical(a['consumer_inventory']),
        'consumer_physical_inventory_sha256': canonical(consumer_physical),
        'package_cache': cache,
        'cache_quarantine': {'from': str(derived), 'to': str(quarantined),
                             'device': current.st_dev, 'inode': current.st_ino,
                             'copied_compiler_outputs': 0},
        'copy_method': 'ORIGINAL_NATIVE_APFS_CLONEFILE_NO_COPY_FALLBACK',
        'compiler_physical_identity_transferred': False,
        'old_physical_identity_survived': False}


def validate_return(directory, handoff, handoff_sha, a, source_root, restored_proof):
    directory = Path(directory)
    contract = validate_handoff(handoff, a)
    result = read(directory / 'execution.json')
    execution = read(directory / 'release-execution.json')
    before, after = [read(directory / n) for n in
                     ('runtime-source-before.json', 'runtime-source-after.json')]
    current_source = observe_checkout(source_root, contract, 'compiler')
    require(before == after and before['role'] == 'consumer'
            and before['source'] == current_source['source'] == contract['source']
            and before['owner'] == contract['consumer']
            and before['contract_sha256'] == canonical(contract)
            and before['execution_controls'] == current_source['execution_controls']
            and before['acceptance'] == 'PROVENANCE_ONLY_NOT_ACCEPTANCE',
            'The actual receiver and retained compiler have different source/control bytes')
    require(result['schema'] == SCHEMA
            and result['status'] == 'ACTUAL_CROSS_MAC_RELEASE_RESOURCE_RUNTIME_PASS'
            and result['phase'] == 'RUNTIME_COMPLETE_FINALIZATION_REQUIRED'
            and result['SDK_qualification'] == 'NOT_GRANTED_REQUIRES_ORIGINAL_MAC1_OWNERSHIP_AND_PACKAGE'
            and result['source_sha'] == SOURCE and result['source_tree'] == a['source_tree']
            and result['runtime_execution'] == execution
            and result['compiled_owner'] == a['compiled_owner']
            and result['export_consumer_owner'] == a['export_consumer_owner']
            and result['failed_execution_sha256'] == FAILED
            and result['handoff_sha256'] == handoff_sha
            and result['contract_sha256'] == canonical(contract)
            and read(directory / 'HANDOFF.json') == handoff
            and result['archive_sha256'] == handoff['archive_sha256']
            and result['transport_sha256'] == handoff['transport_sha256']
            and result['consumer_inventory_sha256'] == canonical(a['consumer_inventory'])
            and result['framework_builds'] == result['consumer_builds'] == result['exports_replayed'] == 0
            and result['native_editor_ui_tests'] == 0 and result['signature_verified'] is True
            and result['owned_command_groups_drained'] is True
            and not result.get('error') and not result.get('cleanup_error')
            and not result.get('final_observation_error'),
            'Actual returned runtime is incomplete, changed or grants premature SDK acceptance')
    receiver = contract['consumer']
    require(execution['schema'] == 'otzaria.original-editor.release-execution/1'
            and execution['repository'] == REPOSITORY
            and execution['execution_id'] == receiver['execution_id'] == result['run_id']
            and result['run_attempt'] == '1'
            and execution['source_sha'] == SOURCE and execution['source_tree'] == a['source_tree']
            and execution['root'] == receiver['root'] and execution['host'] == receiver['host']
            and execution['evidence_root'] == receiver['evidence']
            and execution['work_root'] == receiver['work']
            and execution['control_sha'] == contract['controller']['sha']
            and execution['control_tree'] == contract['controller']['tree']
            and execution['control_files'] == contract['controller']['files']
            and execution['configuration'] == CONFIGURATION
            and execution['platform'] == 'iphonesimulator' and execution['architectures'] == ['arm64']
            and execution['purpose'] == 'ACTUAL_CROSS_MAC_RELEASE_RESOURCE_RUNTIME_ONLY'
            and execution['compiled_execution_id'] == a['compiled_owner']['run_id']
            and execution['handoff_sha256'] == handoff_sha
            and execution['acceptance'] == 'PROVENANCE_ONLY_NOT_ACCEPTANCE'
            and execution['host'] != a['compiled_owner']['local_execution']['host']
            and execution['execution_id'] not in {
                a['compiled_owner']['run_id'], a['export_consumer_owner']['execution_id'],
                a['export_consumer_owner']['prior_postbuild']['execution_id']},
            'Actual cross-Mac descriptor was combined with a retained original owner')
    local = read(directory / 'cross-mac-capture-local-execution.json')
    import application_local_execution as original_local
    original_local.validate_record(local, Path(receiver['root']), SOURCE, a['source_tree'],
                                   a['source_branch'], receiver['host'])
    require(local['execution_id'] == execution['execution_id']
            and local['release_execution_sha256'] == digest(directory / 'release-execution.json')
            and local['release_control_sha'] == execution['control_sha']
            and local['handoff_sha256'] == handoff_sha
            and local['purpose'] == execution['purpose']
            and local['runner_sha256'] == digest(
                Path(source_root) / 'Tools/OriginalEditor/run_application_framework_acceptance.py'),
            'Original local reader did not retain the actual receiver/capture source')
    capture = result['capture_identity']
    require(capture['schema'] == SCHEMA and capture['scope'] == 'actual_resource_runs_only'
            and capture['execution_id'] == execution['execution_id']
            and capture['host'] == receiver['host']
            and capture['release_execution_sha256'] == digest(directory / 'release-execution.json')
            and capture['local_execution_sha256'] == digest(directory / 'cross-mac-capture-local-execution.json')
            and capture['original_local_reader_sha256'] ==
                digest(Path(source_root) / 'Tools/OriginalEditor/application_local_execution.py')
            and capture['retained_compiler'] == a['compiled_owner']
            and capture['retained_export_consumer'] == a['export_consumer_owner']
            and capture['acceptance'] == 'PROVENANCE_ONLY_NOT_ACCEPTANCE',
            'Actual runtime capture lost its independent receiver or original producer')
    checked = result['preflight']
    require(checked == read(directory / 'preflight.json')
            and checked['status'] == 'PREFLIGHT_PASS_UI_NOT_RUN'
            and checked['platform'] == 'iphonesimulator'
            and checked['source_sha'] == SOURCE and checked['run_id'] == receiver['execution_id']
            and checked['run_attempt'] == '1',
            'Actual runtime preflight is not the declared second-Mac execution')
    selected = checked['selected']['ipad']
    cleanup = result['owned_simulator_cleanup']
    require(selected['name'] == 'OriginalEditor-Release-' + receiver['execution_id'] + '-ipad'
            and cleanup == read(directory / 'owned-simulator-cleanup.json')
            and cleanup == {'name': selected['name'], 'udid': selected['udid'],
                            'status': 'PASS', 'owned_simulator_removed': True}
            and selected['udid'] != read(Path(restored_proof) / 'execution.json')
                                      ['preflight']['selected']['ipad']['udid'],
            'Actual new runtime simulator cleanup or ownership changed')
    old = read(Path(restored_proof) / 'execution.json')
    require(all(checked[k] == old['preflight'][k] == result[k] for k in ('xcode', 'swift', 'sdk')),
            'Actual receiving-Mac toolchain differs from the original compiled consumer')
    signature = read(directory / 'transported-consumer-signature.command.json')
    app = str(Path(receiver['work']) / 'received/OriginalEditorConsumer.app')
    require(signature['command'] == ['codesign', '--verify', '--strict', app]
            and signature['returncode'] == 0 and signature['timed_out'] is False
            and signature['cwd'] == receiver['root'],
            'Transported original signed consumer was not actually verified')
    for stream in ('stdout', 'stderr'):
        require(digest(directory / ('transported-consumer-signature.' + stream + '.log')) ==
                signature[stream + '_sha256'], 'Returned actual signature output changed')
    restored = read(directory / 'transport-restored.json')
    require(restored['status'] == 'EXACT_TRANSPORT_RESTORED_NOT_ACCEPTANCE'
            and restored['host'] == receiver['host']
            and restored['destination'] == str(Path(receiver['work']) / 'received')
            and restored['archive_sha256'] == handoff['archive_sha256'],
            'Actual original packet restore was performed on a different host')
    observations = result['verified_runtime_observations']
    require(len(observations) == 2 and {v['language'] for v in observations} == {'en', 'he'}
            and all(v['status'] == 'ACTUAL_IMPORT_LINK_RESOURCE_RUNTIME_PASS' for v in observations),
            'Both original actual Release resource observations are required')
    from framework_products import verify_observation
    installed = (directory / 'consumer-app-container.stdout.log').read_text().strip()
    require(selected['udid'] in Path(installed).parts, 'Actual installed consumer is not on the owned simulator')
    for language in ('en', 'he'):
        launch = read(directory / ('consumer-' + language + '-launch.command.json'))
        argv = launch['command']
        nonce = argv[argv.index('--original-editor-nonce') + 1]
        require(str(uuid.UUID(nonce)).upper() == nonce and selected['udid'] in argv
                and launch['returncode'] == 0 and not launch['timed_out'],
                'Actual language launch or nonce differs')
        raw = read(directory / ('consumer-' + language + '-observation.json'))
        observed = verify_observation(raw, nonce, language, installed, a['resource_oracles'])
        require(observed == next(v for v in observations if v['language'] == language),
                'Returned original resource result differs from its actual captured bytes')
    started, finished, closed = map(datetime.fromisoformat,
        (execution['started_at'], result['finished_at'], old['finished_at']))
    require(all(x.tzinfo is not None for x in (started, finished, closed))
            and finished >= started >= closed,
            'Returned runtime does not follow the actual closed original failure')
    return result


def prepare_finalize(request):
    started_at, finalization_id = timestamp(), 'local-' + str(uuid.uuid4())
    p, a = profile(), anchor()
    root = request.root
    require(str(root) == p['original_source_root'] == a['source_root']
            and root.resolve(strict=True) == root
            and machine_identity() == a['compiled_owner']['local_execution']['host']
            and request.work == root / p['new_work_relative']
            and request.evidence == root / p['new_evidence_relative']
            and request.work.parent == request.evidence.parent == root / 'build'
            and request.work.parent.resolve(strict=True) == request.work.parent
            and not os.path.lexists(request.work) and not os.path.lexists(request.evidence),
            'Independent restoration requires its original Mac and exact new owned destinations')
    require(request.handoff == root / p['handoff']['path']
            and request.handoff_sha256 == p['handoff']['sha256']
            and request.return_archive == root / p['return_archive']['path']
            and request.return_transport == root / p['return_transport']['path']
            and request.return_transport_sha256 == p['return_transport']['sha256'],
            'Restoration command selected a different authenticated packet')
    for key in ('handoff', 'forward_transport', 'forward_archive', 'return_transport', 'return_archive'):
        exact_file(root / p[key]['path'], p[key])
    prior = verify_prior_refusals(p)
    control = verify_controller(request.control_root, p)
    handoff = read(request.handoff)
    contract = validate_handoff(handoff, a)
    original_runtime_control = verify_runtime_control(Path(p['parent_control_root']), contract)
    require(original_runtime_control['sha'] == PARENT,
            'The completed Mac2 runtime controller was changed or relabelled')
    observe_checkout(root, contract, 'compiler')
    free_before = shutil.disk_usage(root).free
    require(free_before >= p['minimum_free_bytes'],
            'Original finalizer free-space admission is unavailable for independent restoration')
    request.work.mkdir()
    request.evidence.mkdir()
    pin = {'owner': p['execution_owner']['conversation_id'] + '/root',
           'agent_id': p['execution_owner']['agent_id'],
           'heartbeat_run': p['execution_owner']['heartbeat_run'],
           'source_author': p['execution_owner']['source_author'],
           'preserve': True, 'purpose': 'Independent exact restored SDK finalization and custody',
           'paths': [str(request.work), str(request.evidence)]}
    for destination in (request.work, request.evidence):
        write_new(destination / '.storage-pin', pin)
    restored = request.work / 'restored-forward'
    forward = read(root / p['forward_transport']['path'])
    restored_receipt = unpack(root / p['forward_archive']['path'], forward, restored)
    write_new(request.evidence / 'forward-transport-restored.json', restored_receipt)
    proof = restored / 'proof'
    previous = validate_failure(a, proof)
    require(digest(proof / 'framework-distribution.json') == p['original_distribution_manifest_sha256'],
            'Restored manifest differs from the pre-event SDK export authority')
    args, original, original_descriptor = original_args(root, a, previous, request)
    restored_return = unpack(request.return_archive, read(request.return_transport),
                             request.evidence / 'returned-runtime')
    write_new(request.evidence / 'runtime-return-restored.json', restored_return)
    returned = validate_return(request.evidence / 'returned-runtime', handoff,
                               request.handoff_sha256, a, root, proof)
    require(digest(request.evidence / 'returned-runtime/execution.json') == p['actual_runtime_sha256'],
            'A different real runtime return was selected')
    consumer_physical, copies = stage_original_owned_copies(args, p, a, restored)
    for name in ('source-before.json', 'original-hanlin-snapshot.json', 'framework-distribution.json',
                 'current-build-source-context.json', 'consumer-source-inputs.json',
                 'independent-original-resource-oracles.json'):
        with (request.evidence / name).open('xb') as target:
            target.write((proof / name).read_bytes())
    finalization = {
        'schema': 'otzaria.original-editor.release-execution/1', 'repository': REPOSITORY,
        'execution_id': finalization_id, 'source_sha': SOURCE, 'source_tree': a['source_tree'],
        'root': str(root), 'host': original['host'], 'control_sha': control['sha'],
        'control_tree': control['tree'], 'control_root': control['root'], 'control_files': control['files'],
        'configuration': CONFIGURATION, 'platform': 'iphonesimulator', 'architectures': ['arm64'],
        'evidence_root': str(request.evidence), 'work_root': str(request.work),
        'controller_argv': list(sys.orig_argv), 'started_at': started_at,
        'owner': 'ChatGPT/OTZ-RELEASE-FIRST-RECOVERY-PRO/root',
        'coordination_owner': p['execution_owner'],
        'purpose': 'ACTUAL_INDEPENDENT_RESTORED_RELEASE_OWNERSHIP_AND_PACKAGE_ONLY',
        'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'}
    validate_execution(finalization, root, control, 'iphonesimulator')
    require(finalization['execution_id'] not in {original['execution_id'],
                returned['runtime_execution']['execution_id'],
                a['export_consumer_owner']['execution_id']},
            'Independent finalization borrowed a retained execution identity')
    write_new(request.evidence / 'finalization-execution.json', finalization)
    custody = {'consumer': consumer_physical,
               'proof': snapshot(proof, root),
               'returned_runtime': snapshot(request.evidence / 'returned-runtime', root)}
    write_new(request.evidence / 'restored-copy-physical-inventory.json', custody)
    restoration = {
        'schema': RESTORED_SCHEMA, 'profile_sha256': PROFILE_SHA, 'profile': p,
        'old_anchor_sha256': ANCHOR_SHA, 'prior_failed_admissions': prior,
        'event_cause': 'UNKNOWN', 'old_same_path_custody_readmitted': False,
        'compiler_physical_identity_transferred': False, 'old_physical_identity_survived': False,
        'original_compiler': a['compiled_owner'], 'original_export_consumer': a['export_consumer_owner'],
        'completed_runtime_controller': original_runtime_control,
        'completed_runtime_result_sha256': p['actual_runtime_sha256'],
        'restoration_controller': control, 'restoration_execution': finalization,
        'new_work_root': str(request.work), 'new_evidence_root': str(request.evidence),
        'forward_restore': restored_receipt, 'return_restore': restored_return,
        'owned_copies': copies,
        'physical_inventory_sha256': digest(request.evidence / 'restored-copy-physical-inventory.json'),
        'free_bytes_before': free_before, 'free_bytes_after_copy': shutil.disk_usage(root).free,
        'new_framework_builds': 0, 'new_consumer_builds': 0, 'native_reexports': 0, 'new_runtime_runs': 0,
        'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'}
    write_new(request.evidence / 'independent-restoration.json', restoration)
    continuation = {
        'schema': SCHEMA, 'failed_mac1_execution_sha256': FAILED,
        'failed_mac1_execution': previous, 'anchor_sha256': ANCHOR_SHA,
        'handoff_sha256': request.handoff_sha256, 'handoff': handoff,
        'return_transport_sha256': request.return_transport_sha256,
        'return_archive_sha256': p['return_archive']['sha256'],
        'runtime_result_sha256': p['actual_runtime_sha256'], 'runtime_result': returned,
        'finalization_execution': finalization, 'restored_finalization': restoration,
        'new_framework_builds': 0, 'new_consumer_builds': 0, 'native_reexports': 0,
        'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'}
    write_new(request.evidence / 'runtime-continuation.json', continuation)
    receipt = copy.deepcopy(previous)
    for name in ('error', 'error_type', 'finished_at', 'cleanup_error', 'final_observation_error'):
        receipt.pop(name, None)
    receipt.update(status='FAIL', phase='INDEPENDENT_RESTORED_ORIGINAL_MAC1_FINALIZATION_ADMISSION',
        runtime_continuation=continuation, current_framework_builds=0, current_consumer_builds=0,
        current_native_reexports=0, preflight=returned['preflight'],
        capture_identity=returned['capture_identity'], verified_runtime_observations=returned['verified_runtime_observations'],
        owned_simulator_cleanup=returned['owned_simulator_cleanup'])
    args._runtime_anchor, args._restore_profile = a, p
    args._runtime_handoff, args._runtime_handoff_sha = handoff, request.handoff_sha256
    args._runtime_return, args._runtime_control = returned, control
    args._runtime_finalization, args._restore_custody = finalization, custody
    args._restoration, args._restored_proof = restoration, proof
    args._restore_previous = previous
    return args, receipt, original, original_descriptor, control


def verify_end(args, qualification_sha=None):
    a, p, proof = args._runtime_anchor, args._restore_profile, args._restored_proof
    require(profile() == p and verify_prior_refusals(p) == args._restoration['prior_failed_admissions'],
            'Frozen restoration scope or retained failed admissions changed')
    require(verify_controller(args.control_root, p) == args._runtime_control
            and verify_runtime_control(Path(p['parent_control_root']), args._runtime_handoff['contract']) ==
                args._restoration['completed_runtime_controller']
            and read(args.evidence / 'finalization-execution.json') == args._runtime_finalization,
            'Independent current finalizer or completed original runtime controller changed')
    for key in ('handoff', 'forward_transport', 'forward_archive', 'return_transport', 'return_archive'):
        exact_file(args.root / p[key]['path'], p[key])
    require(validate_failure(a, proof) == args._restore_previous,
            'Pre-event restored closed failure changed')
    require(validate_return(args.evidence / 'returned-runtime', args._runtime_handoff,
                args._runtime_handoff_sha, a, args.root, proof) == args._runtime_return,
            'Actual returned runtime changed after independent restoration')
    custody = {'consumer': snapshot(Path(args._restoration['owned_copies']['consumer_copy']), args.root),
               'proof': snapshot(proof, args.root),
               'returned_runtime': snapshot(args.evidence / 'returned-runtime', args.root)}
    require(custody == args._restore_custody
            and read(args.evidence / 'restored-copy-physical-inventory.json') == custody
            and digest(args.evidence / 'restored-copy-physical-inventory.json') ==
                args._restoration['physical_inventory_sha256'],
            'Independent restored copies were physically changed during finalization')
    from product_inventory import inventory
    actual = inventory(args.work / 'distribution')
    if qualification_sha is not None:
        require(actual.pop('QUALIFICATION.json')['sha256'] == qualification_sha,
                'New actual qualification differs from the independent restored export')
    require(actual == a['distribution_manifest']['files']
            and inventory(Path(a['original_work']) / 'distribution') == a['distribution_manifest']['files'],
            'Original or independent copied export changed outside actual qualification')
    quarantine = args._restoration['owned_copies']['cache_quarantine']
    path = Path(quarantine['to'])
    st = path.stat()
    require(path.resolve(strict=True) == path
            and st.st_dev == quarantine['device'] and st.st_ino == quarantine['inode']
            and not os.path.lexists(Path(quarantine['from']))
            and not os.path.lexists(Path(a['original_work']) / 'producer-derived'),
            'Private original cache quarantine or original producer fallback changed')
    require(read(args.evidence / 'independent-restoration.json') == args._restoration,
            'Independent restoration relation was altered')
