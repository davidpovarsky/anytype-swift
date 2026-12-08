"""Return the real second-Mac runtime to the unchanged original Mac1 SDK gates."""
import argparse
import copy
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
from application_release_cross_mac_runtime import (
    ANCHOR_SHA, FAILED, SCHEMA, SOURCE, anchor, canonical, digest,
    observe_checkout, read, read_exact, require, unpack, validate_handoff,
    verify_control, verify_mac1, write_new)
from release_contract import CONFIGURATION, REPOSITORY, timestamp, validate_execution


def validate_return(directory, handoff, handoff_sha, a, source_root):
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
            and selected['udid'] != read(Path(a['original_evidence']) / 'execution.json')
                                      ['preflight']['selected']['ipad']['udid'],
            'Actual new runtime simulator cleanup or ownership changed')
    old = read(Path(a['original_evidence']) / 'execution.json')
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
    a = anchor()
    root = request.root
    require(root == Path(a['source_root']) and request.evidence.parent == root / 'build'
            and not request.evidence.exists(), 'Finalization requires its original Mac and fresh evidence')
    previous = verify_mac1(a)
    control = verify_control(request.control_root)
    handoff = read_exact(request.handoff, request.handoff_sha256)
    contract = validate_handoff(handoff, a)
    verify_control(request.control_root, contract)
    original = previous['execution_identity']['local_execution']
    original_descriptor = Path(original['evidence_root']) / 'release-execution.json'
    require(read(original_descriptor) == original
            and digest(original_descriptor) == previous['execution_identity']['local_execution_sha256'],
            'Original Release compiler descriptor changed')
    raw_args = original['controller_argv'][1:]
    require(len(raw_args) % 2 == 0 and len(set(raw_args[::2])) == len(raw_args[::2]),
            'Ambiguous original compiler arguments')
    values = {key.removeprefix('--').replace('-', '_'): value for key, value in zip(raw_args[::2], raw_args[1::2])}
    for name in ('root', 'evidence', 'work', 'abi_execution', 'abi_source_before', 'abi_receipt',
                 'simulator_qualification', 'archived_component', 'archived_verification',
                 'control_root', 'package_cache_seed'):
        if values.get(name) is not None:
            values[name] = Path(values[name])
    require(values['root'] == root and str(values['work']) == a['original_work']
            and values['sdk_source'] == SOURCE and values['platform'] == 'iphonesimulator',
            'Original compiler argument custody changed')
    values.update(evidence=request.evidence, control_root=request.control_root)
    args = argparse.Namespace(**values)
    request.evidence.mkdir()
    return_transport = read_exact(request.return_transport, request.return_transport_sha256)
    restored = unpack(request.return_archive, return_transport, request.evidence / 'returned-runtime')
    write_new(request.evidence / 'runtime-return-restored.json', restored)
    returned = validate_return(request.evidence / 'returned-runtime', handoff,
                               request.handoff_sha256, a, root)
    finalization = {
        'schema': 'otzaria.original-editor.release-execution/1', 'repository': REPOSITORY,
        'execution_id': 'local-' + str(uuid.uuid4()), 'source_sha': SOURCE, 'source_tree': a['source_tree'],
        'root': str(root), 'host': original['host'], 'control_sha': control['sha'],
        'control_tree': control['tree'], 'control_root': control['root'], 'control_files': control['files'],
        'configuration': CONFIGURATION, 'platform': 'iphonesimulator', 'architectures': ['arm64'],
        'evidence_root': str(request.evidence), 'work_root': a['original_work'],
        'controller_argv': list(sys.orig_argv), 'started_at': timestamp(),
        'owner': 'ChatGPT/OTZ-RELEASE-FIRST-RECOVERY-PRO/rn_expo_producer',
        'purpose': 'ACTUAL_ORIGINAL_MAC1_RELEASE_OWNERSHIP_AND_PACKAGE_ONLY',
        'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'}
    validate_execution(finalization, root, control, 'iphonesimulator')
    write_new(request.evidence / 'finalization-execution.json', finalization)
    for name in ('source-before.json', 'original-hanlin-snapshot.json', 'framework-distribution.json',
                 'current-build-source-context.json', 'consumer-source-inputs.json',
                 'independent-original-resource-oracles.json'):
        source = Path(a['original_evidence']) / name
        with (request.evidence / name).open('xb') as target:
            target.write(source.read_bytes())
    continuation = {
        'schema': SCHEMA, 'failed_mac1_execution_sha256': FAILED,
        'failed_mac1_execution': previous, 'anchor_sha256': ANCHOR_SHA,
        'handoff_sha256': request.handoff_sha256, 'handoff': handoff,
        'return_transport_sha256': request.return_transport_sha256,
        'return_archive_sha256': return_transport['archive_sha256'],
        'runtime_result_sha256': digest(request.evidence / 'returned-runtime/execution.json'),
        'runtime_result': returned, 'finalization_execution': finalization,
        'new_framework_builds': 0, 'new_consumer_builds': 0, 'native_reexports': 0,
        'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'}
    write_new(request.evidence / 'runtime-continuation.json', continuation)
    receipt = copy.deepcopy(previous)
    for name in ('error', 'error_type', 'finished_at', 'cleanup_error', 'final_observation_error'):
        receipt.pop(name, None)
    receipt.update(status='FAIL', phase='ORIGINAL_MAC1_RELEASE_FINALIZATION_ADMISSION',
        runtime_continuation=continuation, current_framework_builds=0, current_consumer_builds=0,
        current_native_reexports=0, preflight=returned['preflight'],
        capture_identity=returned['capture_identity'], verified_runtime_observations=returned['verified_runtime_observations'],
        owned_simulator_cleanup=returned['owned_simulator_cleanup'])
    args._runtime_anchor = a
    args._runtime_handoff = handoff
    args._runtime_handoff_sha = request.handoff_sha256
    args._runtime_return = returned
    args._runtime_control = control
    args._runtime_finalization = finalization
    return args, receipt, original, original_descriptor, control


def verify_end(args, qualification_sha=None):
    a = args._runtime_anchor
    verify_mac1(a, qualification_sha=qualification_sha)
    require(verify_control(args.control_root, args._runtime_handoff['contract']) == args._runtime_control
            and read(args.evidence / 'finalization-execution.json') == args._runtime_finalization,
            'Finalization controller or identity changed')
    require(validate_return(args.evidence / 'returned-runtime', args._runtime_handoff,
                            args._runtime_handoff_sha, a, args.root) == args._runtime_return,
            'Actual receiving-Mac result changed during original finalization')
