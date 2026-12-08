"""Explicit transport of one closed Release consumer to a different real Mac.

The original compiler, export/consumer owner, three failures and same-host
controllers stay unchanged. Only the actual receiver may own its runtime UUID.
"""
from contextlib import contextmanager
from datetime import datetime
import argparse
import copy
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

from application_split_transport import (
    SCHEMA as TRANSPORT_SCHEMA, canonical, digest, machine_identity,
    observe_checkout, pack, read_exact, reject_fallbacks, require,
    tree_inventory, unpack, validate_contract, write_new)
from application_release_simulator_native_postbuild import snapshot
from release_contract import (
    CONFIGURATION, REPOSITORY, controller_observation, timestamp,
    validate_execution)

HERE = Path(__file__).resolve().parent
SOURCE = '917570b6e00a86235f62261ea31e4f0277f0a42d'
PARENT = 'ad748b8d2fa3c7d3f48fc8ea84692f5a1ab4549a'
FAILED = 'd807f78e440a6bf7c65f0785c55cdf98757351355d03c1c2d7c47fc00f3016ab'
ANCHOR = HERE / 'release-simulator01-runtime01-inputs.json.gz'
ANCHOR_SHA = 'c9ab71a077c48be46576152562e011c9f92972215544900bcee6910a6c08a545'
SCHEMA = 'otzaria.original-editor.release-cross-mac-runtime/1'
KEYS = ('OTZARIA_LOCAL_EXECUTION', 'OTZARIA_LOCAL_EXECUTION_SHA256')
RECEIVER_ROOT = '/Users/m1/builds/otz-sdk-split-consumer-492f9042/source'
RECEIVER_HOST = {'system': 'Darwin', 'architecture': 'arm64',
                 'hostname': 'b9c3396a-d75c-4700-870e-9cb7387c97ae'}


def read(path):
    path = Path(path)
    require(path.is_file() and not path.is_symlink() and path.resolve(strict=True) == path,
            'Missing or aliased original runtime proof')
    return json.loads(path.read_bytes())


def anchor():
    require(digest(ANCHOR) == ANCHOR_SHA, 'Closed Release runtime anchor changed')
    value = json.loads(gzip.decompress(ANCHOR.read_bytes()))
    require(value['schema'] == 'otzaria.original-editor.release-cross-mac-runtime-input/1'
            and value['source_sha'] == SOURCE and value['failed_execution_sha256'] == FAILED
            and value['native_compiles'] == value['consumer_compiles'] == value['exports_replayed'] == 0
            and value['acceptance'] == 'PROVENANCE_ONLY_NOT_ACCEPTANCE',
            'Different original runtime boundary')
    return value


def validate_failure(a, proof):
    proof = Path(proof)
    for name, row in a['proof_files'].items():
        require(Path(name).name == name, 'Proof path escaped its closed receipt directory')
        p = proof / name
        require(p.is_file() and not p.is_symlink() and p.stat().st_size == row['bytes']
                and digest(p) == row['sha256'], 'Closed Release proof changed: ' + name)
    q = read(proof / 'execution.json')
    require(digest(proof / 'execution.json') == FAILED
            and q['status'] == 'FAIL' and q['phase'] == 'ACTUAL_RELEASE_EXTERNAL_RESOURCE_RUNTIME'
            and q['error_type'] == 'TimeoutExpired'
            and q['original_framework_build'] == q['external_consumer_build'] == 'PASS'
            and q['verified_runtime_observations'] == []
            and q['owned_command_groups_drained'] is True
            and q['owned_simulator_cleanup']['status'] == 'PASS'
            and q['owned_simulator_cleanup']['owned_simulator_removed'] is True
            and not q.get('cleanup_error') and not q.get('final_observation_error')
            and q['execution_identity'] == a['compiled_owner']
            and q['resumed_from'] == a['export_consumer_owner'],
            'The original closed compiler/consumer/failed-runtime boundary changed')
    require(read(proof / 'postbuild-execution.json') == q['resumed_from']
            and read(proof / 'release-execution.json') == q['resumed_from']['runtime_execution']
            and (proof / 'source-before.json').read_bytes() == (proof / 'source-after.json').read_bytes(),
            'Actual old postbuild descriptor or source closure changed')
    old = q['resumed_from']
    require(old['controller']['sha'] == PARENT
            and old['compiled_owner'] == a['compiled_owner']
            and old['compiled_control']['sha'] == '2ff00bdb0cadbf629cbfb63eeeebeaa394e48504'
            and old['prior_postbuild_terminal_sha256'] ==
                '9610ffb88ae18970a22fcf97a05a8a7dc7aa7dfd18b9d3267c057d416deacf61'
            and old['original_terminal_sha256'] ==
                '405d848b1261ad3d7c1bb3dd4b87f0a9971a18b2d9231abceb1d48d54dad2ed6',
            'An actual earlier failed owner was lost or relabelled')
    build = read(proof / 'external-consumer-build.command.json')
    signed = read(proof / 'external-consumer-signature.command.json')
    boot = read(proof / 'owned-simulator-bootstatus.command.json')
    udid = q['preflight']['selected']['ipad']['udid']
    require(build['returncode'] == 0 and not build['timed_out']
            and build['cwd'] == str(Path(a['original_work']) / 'external-consumer')
            and build['command'][0:2] == ['xcodebuild', 'build']
            and build['command'][build['command'].index('-configuration') + 1] == 'Release'
            and build['command'][build['command'].index('-destination') + 1] ==
                'platform=iOS Simulator,id=' + udid
            and build['command'][build['command'].index('-derivedDataPath') + 1] ==
                str(Path(a['original_work']) / 'consumer-derived'),
            'Retained Release consumer did not actually compile under its original owner')
    for stem, value in [('external-consumer-build', build), ('external-consumer-signature', signed)]:
        for stream in ['stdout', 'stderr']:
            require(digest(proof / (stem + '.' + stream + '.log')) == value[stream + '_sha256'],
                    'Original consumer command output changed')
    require((proof / 'external-consumer-build.stdout.log').read_bytes().rstrip().endswith(b'** BUILD SUCCEEDED **')
            and signed['command'] == ['codesign', '--verify', '--strict', a['consumer_app']]
            and signed['returncode'] == 0 and not signed['timed_out']
            and boot['command'] == ['xcrun', 'simctl', 'bootstatus', udid, '-b']
            and boot['timed_out'] is True and boot['timeout_seconds'] == 600
            and q['error'] == str(subprocess.TimeoutExpired(boot['command'], 600))
            and q['owned_simulator_cleanup'] == read(proof / 'owned-simulator-cleanup.json'),
            'Only the actual closed 600-second boot failure may use this runtime route')
    require(read(proof / 'framework-distribution.json') == a['distribution_manifest']
            and read(proof / 'independent-original-resource-oracles.json') == a['resource_oracles'],
            'Actual signed distribution or independent resource oracle changed')
    return q


def verify_mac1(a, *, qualification_sha=None):
    root = Path(a['source_root'])
    require(machine_identity() == a['compiled_owner']['local_execution']['host']
            and root.resolve(strict=True) == root,
            'Final compiler custody is only available on the actual original Mac')
    q = validate_failure(a, Path(a['original_evidence']))
    require(snapshot(Path(a['original_evidence']), root) == a['closed_evidence_physical_inventory']
            and snapshot(Path(a['consumer_app']), root) == a['consumer_physical_inventory'],
            'Closed failure evidence or retained signed consumer physically changed')
    for path, row in a['original_failed_receipts'].items():
        require(Path(path).stat().st_size == row['bytes'] and digest(path) == row['sha256'],
                'A prior original failure was changed')
    from product_inventory import inventory
    exported = Path(a['original_work']) / 'distribution'
    rows = inventory(exported)
    if qualification_sha is not None:
        require(rows.pop('QUALIFICATION.json')['sha256'] == qualification_sha,
                'Final original qualification differs')
    require(rows == a['distribution_manifest']['files'],
            'The completed original export changed')
    require(not (Path(a['original_work']) / 'producer-derived').exists(),
            'Quarantined original compiler fallback returned')
    return q


def verify_control(root, contract=None):
    value = controller_observation(Path(root))
    require(value['sha'] != PARENT, 'Runtime continuation needs its own committed controller')
    if contract is not None:
        require({k: value[k] for k in ('sha', 'tree', 'files')} == contract['controller'],
                'Actual runtime controller differs from the published contract')
    inverse = read(Path(root) / 'Tools/OriginalEditor/ApplicationRelease/RELEASE_CROSS_MAC_RUNTIME_INVERSE.json')
    for relative, row in inverse['unchanged_original_files'].items():
        path = Path(root) / relative
        require(path.stat().st_size == row['bytes'] and digest(path) == row['sha256']
                and path.read_bytes() == subprocess.check_output(
                    ['git', '--no-replace-objects', '-C', str(root), 'show', PARENT + ':' + relative]),
                'An original transport, runtime, signing or ownership helper changed')
    for relative, row in inverse['new_files'].items():
        require(digest(Path(root) / relative) == row['sha256'],
                'Reviewed runtime continuation source changed')
    return value


def check_oracles(root, a):
    root = Path(root)
    profile_path = root / a['framework_profile']['path']
    require(digest(profile_path) == a['framework_profile']['sha256']
            and profile_path.read_bytes() == subprocess.check_output(
                ['git', '--no-replace-objects', '-C', str(root), 'show',
                 SOURCE + ':' + a['framework_profile']['path']]),
            'Original committed resource profile changed')
    require(read(profile_path)['resource_oracles'] == a['resource_profile'],
            'Original oracle declarations changed')
    for name, row in a['resource_files'].items():
        p = root / name
        require(p.is_file() and not p.is_symlink() and p.stat().st_size == row['bytes']
                and digest(p) == row['sha256']
                and p.read_bytes() == subprocess.check_output(
                    ['git', '--no-replace-objects', '-C', str(root), 'show', SOURCE + ':' + name]),
                'Original source oracle differs from its committed Git bytes')
    from framework_products import original_oracles
    observed = original_oracles(root, {'resource_oracles': a['resource_profile']})
    require(observed == a['resource_oracles'], 'Original independent resource values differ')
    return observed


def prepare_transfer(root, control_root, destination):
    a = anchor()
    require(Path(root) == Path(a['source_root']), 'Wrong real compiler source')
    q = verify_mac1(a)
    control = verify_control(control_root)
    destination = Path(destination)
    require(destination.is_relative_to(Path(root) / 'build') and not destination.exists()
            and destination.parent.resolve(strict=True) == destination.parent,
            'Runtime packet must be a fresh owned directory')
    destination.mkdir()
    receiver = Path(RECEIVER_ROOT)
    contract = {
        'schema': TRANSPORT_SCHEMA, 'repository': REPOSITORY,
        'configuration': CONFIGURATION, 'platform': 'iphonesimulator',
        'source': {'sha': SOURCE, 'tree': a['source_tree'], 'branch': a['source_branch']},
        'controller': {k: control[k] for k in ('sha', 'tree', 'files')},
        'compiler': {'execution_id': a['compiled_owner']['run_id'],
                     'host': a['compiled_owner']['local_execution']['host'],
                     'root': a['source_root'], 'work': a['original_work'],
                     'evidence': a['compiled_owner']['local_execution']['evidence_root']},
        'consumer': {'execution_id': 'local-' + str(uuid.uuid4()), 'host': RECEIVER_HOST,
                     'root': str(receiver), 'work': str(receiver / 'build/split-release-runtime01-work'),
                     'evidence': str(receiver / 'build/split-release-runtime01-evidence')},
        'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'}
    validate_contract(contract)
    payload = destination / 'payload'
    payload.mkdir()
    subprocess.run(['/bin/cp', '-c', '-p', '-R', a['consumer_app'],
                    str(payload / 'OriginalEditorConsumer.app')], check=True, timeout=120)
    require(tree_inventory(payload / 'OriginalEditorConsumer.app') == a['consumer_inventory'],
            'Private signed consumer copy changed original bytes/modes')
    proof = payload / 'proof'
    proof.mkdir()
    for name in a['proof_files']:
        shutil.copy2(Path(a['original_evidence']) / name, proof / name)
    for name in a['resource_files']:
        p = payload / 'source' / name
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(Path(root) / name, p)
    validate_failure(a, proof)
    transport = pack(payload, destination / 'runtime-consumer.zip')
    write_new(destination / 'TRANSPORT.json', transport)
    handoff = {'schema': SCHEMA, 'status': 'SIGNED_RELEASE_CONSUMER_READY_RUNTIME_NOT_QUALIFIED',
        'source_sha': SOURCE, 'anchor_sha256': ANCHOR_SHA,
        'failed_execution_sha256': FAILED, 'compiled_owner': a['compiled_owner'],
        'export_consumer_owner': a['export_consumer_owner'],
        'contract': contract, 'contract_sha256': canonical(contract),
        'transport_sha256': digest(destination / 'TRANSPORT.json'),
        'archive_sha256': transport['archive_sha256'],
        'consumer_inventory_sha256': canonical(a['consumer_inventory']),
        'original_producer_derived': str(Path(a['original_work']) / 'producer-derived'),
        'native_compiles': 0, 'consumer_compiles': 0, 'exports_replayed': 0,
        'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'}
    write_new(destination / 'HANDOFF.json', handoff)
    verify_mac1(a)
    return {'handoff': str(destination / 'HANDOFF.json'),
            'handoff_sha256': digest(destination / 'HANDOFF.json'),
            'transport': str(destination / 'TRANSPORT.json'),
            'transport_sha256': digest(destination / 'TRANSPORT.json'),
            'archive': str(destination / 'runtime-consumer.zip'),
            'archive_sha256': transport['archive_sha256'], 'archive_bytes': transport['archive_bytes'],
            'consumer': contract['consumer'], 'controller_sha': control['sha'],
            'native_builds': 0, 'status': handoff['status']}


def validate_handoff(value, a):
    contract = validate_contract(value['contract'])
    require(value['schema'] == SCHEMA
            and value['status'] == 'SIGNED_RELEASE_CONSUMER_READY_RUNTIME_NOT_QUALIFIED'
            and value['anchor_sha256'] == ANCHOR_SHA and value['failed_execution_sha256'] == FAILED
            and value['source_sha'] == SOURCE
            and value['acceptance'] == 'PROVENANCE_ONLY_NOT_ACCEPTANCE'
            and contract['configuration'] == CONFIGURATION
            and value['compiled_owner'] == a['compiled_owner']
            and value['export_consumer_owner'] == a['export_consumer_owner']
            and value['contract_sha256'] == canonical(contract)
            and contract['compiler']['execution_id'] == a['compiled_owner']['run_id']
            and contract['compiler']['host'] == a['compiled_owner']['local_execution']['host']
            and contract['compiler']['root'] == a['source_root']
            and contract['compiler']['work'] == a['original_work']
            and contract['source'] == {'sha': SOURCE, 'tree': a['source_tree'], 'branch': a['source_branch']}
            and contract['consumer']['root'] == RECEIVER_ROOT
            and contract['consumer']['host'] == RECEIVER_HOST
            and value['consumer_inventory_sha256'] == canonical(a['consumer_inventory'])
            and value['original_producer_derived'] == str(Path(a['original_work']) / 'producer-derived')
            and value['native_compiles'] == value['consumer_compiles'] == value['exports_replayed'] == 0,
            'Cross-Mac handoff changed an actual original owner, host, source or replay scope')
    return contract


def make_runtime_execution(root, evidence, work, control, contract, handoff_sha):
    require(not evidence.exists() and not work.exists()
            and str(root) == contract['consumer']['root']
            and str(evidence) == contract['consumer']['evidence']
            and str(work) == contract['consumer']['work']
            and machine_identity() == contract['consumer']['host'],
            'Runtime must begin in fresh directories on its exact actual receiving Mac')
    execution = {
        'schema': 'otzaria.original-editor.release-execution/1', 'repository': REPOSITORY,
        'execution_id': contract['consumer']['execution_id'], 'source_sha': SOURCE,
        'source_tree': contract['source']['tree'], 'root': str(root),
        'control_sha': control['sha'], 'control_tree': control['tree'],
        'control_root': control['root'], 'control_files': control['files'],
        'configuration': CONFIGURATION, 'platform': 'iphonesimulator', 'architectures': ['arm64'],
        'host': machine_identity(), 'evidence_root': str(evidence), 'work_root': str(work),
        'controller_argv': list(sys.orig_argv), 'started_at': timestamp(),
        'owner': 'ChatGPT/OTZ-RELEASE-FIRST-RECOVERY-PRO/rn_expo_producer',
        'purpose': 'ACTUAL_CROSS_MAC_RELEASE_RESOURCE_RUNTIME_ONLY',
        'compiled_execution_id': contract['compiler']['execution_id'],
        'handoff_sha256': handoff_sha, 'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'}
    validate_execution(execution, root, control, 'iphonesimulator')
    evidence.mkdir()
    work.mkdir()
    write_new(evidence / 'release-execution.json', execution)
    return execution


@contextmanager
def capture_runtime(root, evidence, execution, control, checked, handoff):
    """Use the actual Mac2 reader identity; the old Mac1 ABI remains history."""
    import application_local_execution as local
    from prepare_application_local_execution import write as original_write
    root, evidence = Path(root), Path(evidence)
    descriptor = evidence / 'release-execution.json'
    require(read(descriptor) == execution and execution['host'] == local.machine_identity()
            and execution['host'] != handoff['compiled_owner']['local_execution']['host']
            and execution['execution_id'] != handoff['compiled_owner']['run_id']
            and execution['execution_id'] != handoff['export_consumer_owner']['execution_id']
            and execution['purpose'] == 'ACTUAL_CROSS_MAC_RELEASE_RESOURCE_RUNTIME_ONLY',
            'Cross-host runtime cannot borrow an actual compiler or earlier runtime identity')
    validate_execution(execution, root, control, 'iphonesimulator')
    require({k: checked[k] for k in ('source_sha', 'run_id', 'run_attempt')} ==
            {'source_sha': SOURCE, 'run_id': execution['execution_id'], 'run_attempt': '1'}
            and checked['selected']['ipad']['name'] ==
                'OriginalEditor-Release-' + execution['execution_id'] + '-ipad',
            'Runtime capture differs from its newly created real simulator')
    branch = local.git(root, 'branch', '--show-current')
    record = {'schema': local.SCHEMA, 'repository': local.REPOSITORY,
        'execution_id': execution['execution_id'], 'source_sha': SOURCE,
        'source_tree': execution['source_tree'], 'head_branch': branch, 'root': str(root),
        'host': execution['host'], 'owner': execution['owner'], 'started_at': execution['started_at'],
        'evidence_root': str(evidence), 'work_root': execution['work_root'],
        'runner_sha256': local.sha(root / 'Tools/OriginalEditor/run_application_framework_acceptance.py'),
        'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE',
        'purpose': execution['purpose'], 'release_execution_sha256': digest(descriptor),
        'release_control_sha': control['sha'], 'handoff_sha256': execution['handoff_sha256'],
        'retained_compiler_execution_id': handoff['compiled_owner']['run_id'],
        'retained_consumer_execution_id': handoff['export_consumer_owner']['execution_id'],
        'new_framework_builds': 0, 'new_consumer_builds': 0}
    local.validate_record(record, root, SOURCE, execution['source_tree'], branch, local.machine_identity())
    path = evidence / 'cross-mac-capture-local-execution.json'
    original_write(path, record)
    environment = {KEYS[0]: str(path), KEYS[1]: digest(path)}
    actual = local.current_identity(dict(os.environ, **environment))
    require(actual['run_id'] == execution['execution_id'] and actual['source_sha'] == SOURCE,
            'Original local reader rejected the actual receiving-Mac runtime')
    saved = {key: os.environ.get(key) for key in KEYS}
    binding = {'schema': SCHEMA, 'scope': 'actual_resource_runs_only',
        'execution_id': execution['execution_id'], 'host': execution['host'],
        'release_execution_sha256': digest(descriptor), 'local_execution_sha256': digest(path),
        'original_local_reader_sha256': digest(Path(local.__file__)),
        'retained_compiler': handoff['compiled_owner'],
        'retained_export_consumer': handoff['export_consumer_owner'],
        'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'}
    try:
        os.environ.update(environment)
        from application_split_release_consumer_failure_capture import validate_producer
        validate_producer({k: checked[k] for k in ('source_sha', 'run_id', 'run_attempt')})
        yield binding
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--prepare', action='store_true', required=True)
    for name in ('root', 'control-root', 'destination'):
        p.add_argument('--' + name, type=Path, required=True)
    args = p.parse_args()
    sys.path.insert(0, str(args.root / 'Tools/OriginalEditor'))
    print(json.dumps(prepare_transfer(args.root, args.control_root, args.destination), indent=2))


if __name__ == '__main__':
    main()
