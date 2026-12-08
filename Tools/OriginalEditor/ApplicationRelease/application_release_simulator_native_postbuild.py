"""Continue the exact Simulator01/9593 failures; no framework compilation.

The successful compiler keeps its original descriptor, controller and UUID.
The new controller owns only re-export, the still-required independent consumer,
ownership verification and packaging. The original failed evidence is immutable.
"""
import argparse
import copy
from datetime import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import stat
import subprocess
import sys
import uuid

HERE = Path(__file__).resolve().parent
ANCHOR = HERE / 'release-simulator01-postbuild02-inputs.json.gz'
ANCHOR_SHA256 = 'e5b370fc87a82e3a8b9d9ad3d58cff59e6575774dffce2c36e2b5f11deca0e99'
SOURCE = '917570b6e00a86235f62261ea31e4f0277f0a42d'
COMPILED_CONTROL = '2ff00bdb0cadbf629cbfb63eeeebeaa394e48504'
COMPILED_OWNER = 'local-3113bf2f-ff1a-48a7-a387-22d6fddb26d5'
PRIOR_CONTROL = '9593ca1c09d0e22e81f7b0b49fd02edff76cae58'
PRIOR_OWNER = 'local-9c0eb569-5622-4ffc-bab4-7812e95a99f6'
PRESERVED_EXPORT = 'distribution-simulator01-postbuild01-failed-preserved'
SCHEMA = 'otzaria.original-editor.release-simulator-postbuild-execution/1'


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def write_new(path, value):
    path = Path(path)
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write('\n')


def read_anchor():
    require(ANCHOR.is_file() and not ANCHOR.is_symlink()
            and digest(ANCHOR) == ANCHOR_SHA256, 'Actual failed-compiler anchor changed')
    value = json.loads(gzip.decompress(ANCHOR.read_bytes()))
    require(value['schema'] == 'otzaria.original-release-simulator01-postbuild02-inputs/1'
            and value['source_sha'] == SOURCE and value['compiled_control_sha'] == COMPILED_CONTROL
            and value['compiled_execution_identity']['run_id'] == COMPILED_OWNER
            and value['qualification_transferred'] is False
            and value['compiler_inputs_recreated'] is False and value['native_compiles'] == 0
            and value['original_anchor_sha256'] ==
                '9a7a388f9427843e5a59f455ce530b0850b686d37b1c6bab275ef2950b75684f'
            and value['prior_postbuild_control_sha'] == PRIOR_CONTROL
            and value['prior_postbuild_execution_id'] == PRIOR_OWNER
            and value['prior_postbuild_terminal_sha256'] ==
                '9610ffb88ae18970a22fcf97a05a8a7dc7aa7dfd18b9d3267c057d416deacf61',
            'Unreviewed failed-compiler custody scope')
    return value


def snapshot(root, source_root):
    rows = {}
    for path in sorted(Path(root).rglob('*')):
        st = path.lstat()
        row = {'mode': stat.S_IMODE(st.st_mode), 'uid': st.st_uid, 'gid': st.st_gid,
               'mtime_ns': st.st_mtime_ns, 'inode': st.st_ino, 'device': st.st_dev}
        if path.is_symlink():
            require(path.resolve().is_relative_to(source_root), 'Retained product alias escapes its source')
            row.update(kind='symlink', target=os.readlink(path))
        elif path.is_file():
            row.update(kind='file', bytes=st.st_size, sha256=digest(path))
        else:
            require(path.is_dir(), 'Special file in retained compiler custody')
            row.update(kind='directory')
        rows[path.relative_to(root).as_posix()] = row
    return rows


def validate_terminal(anchor, previous, before, after, build, descriptor):
    require(before == after and before['head_sha'] == SOURCE
            and previous['source_sha'] == SOURCE
            and previous['control_sha'] == COMPILED_CONTROL
            and previous['run_id'] == COMPILED_OWNER
            and previous['execution_identity'] == anchor['compiled_execution_identity']
            and previous['execution_identity']['local_execution'] == descriptor,
            'Original Release compiler/source/ABI owner differs')
    require(previous.get('status') == 'FAIL'
            and previous.get('phase') == 'ORIGINAL_RELEASE_FRAMEWORK_BUILD'
            and previous.get('error_type') == 'RuntimeError'
            and previous.get('error') == 'Unreviewed universal framework signing transform'
            and previous.get('configuration') == 'Release-Anytype'
            and previous.get('platform') == 'iphonesimulator'
            and previous.get('original_framework_build') == 'PASS'
            and previous.get('external_consumer_build') == 'NOT_RUN'
            and previous.get('verified_runtime_observations') == []
            and previous.get('strict_dependency_resolution') == 'PASS_EXACT_COMMITTED_LOCK_UNCHANGED'
            and previous.get('owned_command_groups_drained') is True
            and previous.get('owned_simulator_cleanup') == {
                'status': 'PASS', 'owned_simulator_removed': True,
                'name': 'OriginalEditor-Release-' + COMPILED_OWNER + '-ipad',
                'udid': 'A8026A66-AF92-47FD-ACC7-8AA64FD417F0'}
            and previous.get('preflight', {}).get('run_id') == COMPILED_OWNER
            and previous['preflight']['selected']['ipad']['udid'] ==
                previous['owned_simulator_cleanup']['udid']
            and previous['preflight']['selected']['ipad']['name'] ==
                previous['owned_simulator_cleanup']['name']
            and previous.get('finished_at')
            and not previous.get('final_observation_error') and not previous.get('cleanup_error'),
            'Only the exact closed Simulator01 export failure may continue')
    require(build.get('returncode') == 0 and type(build['returncode']) is int
            and build.get('timed_out') is False and build.get('timeout_seconds') == 6000
            and build.get('owned_group_drained') is True
            and build.get('unexpected_children_after_parent_exit') is False,
            'The genuine original framework compile did not finish successfully')
    surface = previous.get('actual_public_surface', {})
    require(surface.get('status') == 'ACTUAL_TARGET_PUBLIC_SURFACE_INSPECTED'
            and surface.get('public_host_scope_verified') is True
            and surface.get('qualification_spi_scope_verified') is True
            and surface.get('reviewed_host_and_spi_requirements_observed') == 276
            and surface.get('debug_qualification_requirements_absent') == 22
            and not surface.get('debug_qualification_symbols_observed'),
            'Original Release public/SPI compiler acceptance is incomplete')


def verify_generated():
    repository = HERE.parents[2]
    for filename, expected in [
        ('RELEASE_SIMULATOR_POSTBUILD_INVERSE.json', COMPILED_CONTROL),
        ('RELEASE_SIMULATOR_NATIVE_POSTBUILD_INVERSE.json', PRIOR_CONTROL),
    ]:
        value = read(HERE / filename)
        require(value['original_controller'] == expected,
                'Postbuild derivative uses another actual controller')
        for row in value['files']:
            original = subprocess.check_output(['git', '--no-replace-objects', '-C', str(repository),
                'show', expected + ':' + row['original_path']])
            current = (repository / row['derived_path']).read_bytes()
            require(hashlib.sha256(original).hexdigest() == row['original_sha256']
                    and hashlib.sha256(current).hexdigest() == row['derived_sha256'],
                    'Original/generated postbuild driver bytes changed')
            text = current.decode()
            for change in reversed(row['patches']):
                require(text.count(change['after']) == 1, 'Ambiguous original postbuild inverse')
                text = text.replace(change['after'], change['before'], 1)
            require(text.encode() == original, 'Postbuild derivative changed another original gate')
    native = read(HERE / 'NATIVESCRIPT_PRESERVED_SEALS_INVERSE.json')
    helper = HERE / 'application_split_expo_preserved_seals.py'
    current = helper.read_text()
    original = subprocess.check_output(['git', '--no-replace-objects', '-C', str(repository),
        'show', PRIOR_CONTROL + ':Tools/OriginalEditor/ApplicationRelease/' + helper.name])
    require(native['original_controller'] == PRIOR_CONTROL
            and digest(helper) == native['current_helper_sha256']
            == 'bb989af1c6de64acc1ddb6ff41d0a0a276b0565be2ed75c89c4804479a3ec9b3'
            and hashlib.sha256(original).hexdigest() == native['original_helper_sha256']
            and native['generic_signer_changed'] is False
            and native['preservation_body_changed'] is False,
            'Reviewed original native preservation source changed')
    for change in reversed(native['patches']):
        require(current.count(change['after']) == 1, 'Ambiguous original native preservation inverse')
        current = current.replace(change['after'], change['before'], 1)
    require(current.encode() == original, 'Native preservation changed another original predicate')
    profile_path = HERE / 'application-split-expo-preserved-seals.json'
    require(digest(profile_path) == native['current_profile_sha256']
            == '421fd0da6c43e441aea51d820a9a30f5b06c7857fbfe42a0187b7d4817735ab5',
            'Reviewed three-native profile changed')
    prior_raw = subprocess.check_output(['git', '--no-replace-objects', '-C', str(repository),
        'show', PRIOR_CONTROL + ':Tools/OriginalEditor/ApplicationRelease/' + profile_path.name])
    require(hashlib.sha256(prior_raw).hexdigest() == native['original_profile_sha256'],
            'Original seven-framework profile changed')
    prior, current_profile = json.loads(prior_raw), read(profile_path)
    require(all(current_profile['profiles'].get(name) == row for name, row in prior['profiles'].items())
            and set(current_profile['profiles']) - set(prior['profiles']) ==
                {'NSCWinterTC.framework', 'NativeScript.framework', 'TKLiveSync.framework'},
            'Native successor replaced an old row or added an unreviewed framework')
    for relative, expected in {
        'Tools/OriginalEditor/DeviceRelease/ReleaseConsumer.swift': '34b38a1804d7d8c0b70f2b4e50007182836d94591afc593897baac65f05e2df8',
        'Tools/OriginalEditor/HostedSDK/native-simulator-signing.json': 'cc3146e24bfd3d8a5e049443c8533607d388ca5149f8ddf1d74912e30fd3f421',
    }.items():
        target = repository / relative
        require(target.is_file() and not target.is_symlink() and digest(target) == expected
                and target.read_bytes() == subprocess.check_output(
                    ['git', '--no-replace-objects', '-C', str(repository),
                     'show', COMPILED_CONTROL + ':' + relative]),
                'Exact original consumer/runtime asset is not materialized: ' + relative)
def validate_prior_postbuild(anchor):
    """Retain the real closed9593 failure and its separate owned runtime."""
    prior = Path(anchor['prior_postbuild_evidence'])
    root = Path(anchor['original_root'])
    require(prior.parent == root / 'build' and prior.resolve(strict=True) == prior
            and digest(prior / 'execution.json') == anchor['prior_postbuild_terminal_sha256']
            and digest(prior / 'release-execution.json') == anchor['prior_postbuild_descriptor_sha256']
            and digest(prior / 'postbuild-execution.json') == anchor['prior_postbuild_continuation_sha256'],
            'Prior actual postbuild receipts changed or have another owner')
    value = read(prior / 'execution.json')
    continuation = read(prior / 'postbuild-execution.json')
    runtime = read(prior / 'release-execution.json')
    require(value['status'] == 'FAIL'
            and value['phase'] == 'CONTINUATION_ORIGINAL_RELEASE_COMPILED_OUTPUTS'
            and value['error_type'] == 'RuntimeError'
            and value['error'] == 'Unreviewed universal framework signing transform'
            and value['source_sha'] == SOURCE and value['control_sha'] == COMPILED_CONTROL
            and value['run_id'] == COMPILED_OWNER
            and value['execution_identity'] == anchor['compiled_execution_identity']
            and value['original_framework_build'] == 'PASS'
            and value['original_framework_build_control'] == COMPILED_CONTROL
            and value['original_framework_build_origin'] == anchor['original_evidence']
            and value['external_consumer_build'] == 'NOT_RUN'
            and value['verified_runtime_observations'] == []
            and 'capture_identity' not in value
            and value['current_framework_builds'] == 0
            and value['owned_command_groups_drained'] is True
            and not value.get('final_observation_error') and not value.get('cleanup_error')
            and value.get('finished_at'),
            'Only the exact closed9593 pre-consumer export failure may continue')
    require(value['resumed_from'] == continuation == anchor['prior_postbuild_continuation']
            and continuation['schema'] == SCHEMA
            and continuation['compiled_owner'] == anchor['compiled_execution_identity']
            and continuation['compiled_control']['sha'] == COMPILED_CONTROL
            and continuation['controller']['sha'] == PRIOR_CONTROL
            and continuation['execution_id'] == PRIOR_OWNER
            and continuation['original_inputs_sha256'] == anchor['original_anchor_sha256']
            and continuation['original_terminal_sha256'] == anchor['original_terminal_sha256']
            and continuation['original_evidence'] == anchor['original_evidence']
            and continuation['root'] == anchor['original_root']
            and continuation['work_root'] == continuation['original_work'] == anchor['original_work']
            and continuation['evidence_root'] == str(prior)
            and continuation['new_framework_builds'] == 0
            and continuation['original_failed_execution_preserved'] is True
            and continuation['original_public_api_evidence_reused'] is True
            and continuation['acceptance'] == 'PROVENANCE_ONLY_NOT_ACCEPTANCE'
            and runtime == continuation['runtime_execution']
            and runtime['execution_id'] == PRIOR_OWNER
            and runtime['control_sha'] == PRIOR_CONTROL
            and runtime['evidence_root'] == str(prior)
            and runtime['compiled_execution_id'] == COMPILED_OWNER
            and runtime['compiled_execution_sha256'] ==
                anchor['compiled_execution_identity']['local_execution_sha256']
            and continuation['runtime_execution_path'] == str(prior / 'release-execution.json')
            and continuation['runtime_execution_sha256'] == anchor['prior_postbuild_descriptor_sha256'],
            'Prior actual postbuild/compiler/runtime identity chain changed')
    selected = value['preflight']['selected']['ipad']
    require(value['preflight']['run_id'] == PRIOR_OWNER
            and value['preflight']['source_sha'] == SOURCE
            and selected['udid'] == '97AB04D9-94AF-43B1-9455-B048809CD6E4'
            and selected['name'] == 'OriginalEditor-Release-' + PRIOR_OWNER + '-ipad'
            and value['owned_simulator_cleanup'] == {
                'status': 'PASS', 'owned_simulator_removed': True,
                'udid': selected['udid'], 'name': selected['name']},
            'Prior postbuild owned simulator was not actually removed')
    require((prior / 'source-before.json').read_bytes()
            == (prior / 'source-after.json').read_bytes()
            == (Path(anchor['original_evidence']) / 'source-before.json').read_bytes(),
            'Prior postbuild changed the original source or ABI owner')
    return value, runtime, continuation


def inspect_original(root):
    anchor = read_anchor()
    root = Path(root)
    old, work = Path(anchor['original_evidence']), Path(anchor['original_work'])
    require(str(root) == anchor['original_root'] and root.resolve(strict=True) == root
            and old.parent == work.parent == root / 'build',
            'Postbuild must retain the physical original source owner')
    require(digest(old / 'execution.json') == anchor['original_terminal_sha256']
            and digest(old / 'release-execution.json') == anchor['original_descriptor_sha256'],
            'Pinned failed Release receipt or descriptor changed')
    previous, descriptor = read(old / 'execution.json'), read(old / 'release-execution.json')
    before, after, build = [read(old / name) for name in
        ('source-before.json', 'source-after.json', 'framework-build.command.json')]
    validate_terminal(anchor, previous, before, after, build, descriptor)
    validate_prior_postbuild(anchor)
    require(not (work / PRESERVED_EXPORT).exists()
            and not (work / 'producer-derived-preserved').exists()
            and not (work / 'external-consumer').exists()
            and not (work / 'consumer-derived').exists(),
            'Original postbuild owner is already active or has advanced')
    require(snapshot(old, root) == anchor['original_evidence_files']
            and snapshot(work / 'producer-derived/Build/Products/Release-Anytype-iphonesimulator', root)
                == anchor['compiler_product_files']
            and snapshot(work / 'distribution', root) == anchor['partial_export_files']
            and snapshot(Path(anchor['prior_postbuild_evidence']), root) ==
                anchor['prior_postbuild_evidence_files']
            and snapshot(work / anchor['original_failed_export'], root) ==
                anchor['original_failed_export_files'],
            'Actual failed evidence, successful compiler products or partial export changed')
    require(digest(old / 'framework-build.stdout.log') == build['stdout_sha256']
            and (old / 'framework-build.stdout.log').read_bytes().rstrip().endswith(b'** BUILD SUCCEEDED **'),
            'Original successful compiler output differs')
    for name in ('source_before', 'source_after'):
        require((old / (name.replace('_', '-') + '.json')).read_bytes()
                == (old / 'source-before.json').read_bytes(), 'Original source bytes differ')
    return anchor, previous, descriptor, before


def runtime_execution(execution, control, args, continuation):
    """Describe only this actual continuation's new owned consumer runtime."""
    from release_contract import CONFIGURATION, REPOSITORY, SCHEMA as RELEASE_SCHEMA, validate_execution
    require(continuation['execution_id'] not in {COMPILED_OWNER, PRIOR_OWNER}
            and str(uuid.UUID(continuation['execution_id'][6:])) == continuation['execution_id'][6:]
            and continuation['compiled_owner'] == args._postbuild_previous['execution_identity']
            and control == continuation['controller'] and control['sha'] not in {COMPILED_CONTROL, PRIOR_CONTROL}
            and continuation['prior_postbuild'] == args._postbuild_anchor['prior_postbuild_continuation']
            and continuation['prior_postbuild_terminal_sha256'] ==
                args._postbuild_anchor['prior_postbuild_terminal_sha256']
            and continuation['prior_postbuild_descriptor_sha256'] ==
                args._postbuild_anchor['prior_postbuild_descriptor_sha256']
            and execution == args._postbuild_previous['execution_identity']['local_execution']
            and execution['execution_id'] == COMPILED_OWNER
            and args.evidence != args.build_evidence and args.work == Path(execution['work_root']),
            'Runtime continuation cannot borrow or relabel the actual compiler')
    value = {'schema': RELEASE_SCHEMA, 'repository': REPOSITORY,
        'execution_id': continuation['execution_id'], 'source_sha': execution['source_sha'],
        'source_tree': execution['source_tree'], 'root': str(args.root),
        'control_sha': control['sha'], 'control_tree': control['tree'],
        'control_root': control['root'], 'control_files': control['files'],
        'configuration': CONFIGURATION, 'platform': 'iphonesimulator',
        'architectures': ['arm64'],
        'host': {'system': platform.system(), 'architecture': platform.machine(), 'hostname': platform.node()},
        'evidence_root': str(args.evidence), 'work_root': str(args.work),
        'controller_argv': list(sys.argv), 'started_at': continuation['started_at'],
        'owner': 'ChatGPT/OTZ-RELEASE-FIRST-RECOVERY-PRO/simulator-postbuild',
        'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE',
        'purpose': 'ACTUAL_ORIGINAL_RELEASE_SIMULATOR_POSTBUILD_NOT_COMPILER',
        'compiled_execution_id': COMPILED_OWNER,
        'compiled_execution_sha256': args._postbuild_previous['execution_identity']['local_execution_sha256'],
        'original_inputs_sha256': ANCHOR_SHA256}
    validate_execution(value, args.root, control, 'iphonesimulator')
    require(value['host'] == execution['host'], 'Runtime continuation changed the original physical host')
    return value


def verify_runtime(args, receipt):
    from release_contract import validate_execution
    value, path, control = (args._postbuild_runtime_execution,
        args._postbuild_runtime_descriptor, args._postbuild_runtime_control)
    continuation = receipt['resumed_from']
    require(path == args.evidence / 'release-execution.json'
            and path.is_file() and not path.is_symlink()
            and read(path) == value and value == continuation['runtime_execution']
            and digest(path) == continuation['runtime_execution_sha256']
            and continuation['runtime_execution_path'] == str(path)
            and value == runtime_execution(
                args._postbuild_previous['execution_identity']['local_execution'],
                control, args, continuation),
            'Actual postbuild runtime identity or descriptor changed')
    validate_execution(value, args.root, control, 'iphonesimulator')


def prepare(request):
    from release_contract import controller_observation, validate_execution, timestamp
    verify_generated()
    anchor, previous, execution, before = inspect_original(request.root)
    root, old, work = request.root, Path(anchor['original_evidence']), Path(anchor['original_work'])
    require(request.evidence.parent == root / 'build'
            and request.evidence.resolve() == request.evidence and not os.path.lexists(request.evidence)
            and request.evidence not in (old, work)
            and request.control_root.resolve(strict=True) == request.control_root
            and request.control_root == HERE.parents[2],
            'Postbuild evidence must be fresh, physical and outside every original input')
    old_control = controller_observation(Path(execution['control_root']))
    validate_execution(execution, root, old_control, 'iphonesimulator')
    require(old_control['sha'] == COMPILED_CONTROL
            and execution['host']['system'] == platform.system() == 'Darwin'
            and execution['host']['architecture'] == platform.machine() == 'arm64'
            and execution['host']['hostname'] == platform.node(),
            'Actual original compiler host or controller differs')
    control = controller_observation(request.control_root)
    require(control['sha'] not in {COMPILED_CONTROL, PRIOR_CONTROL},
            'Postbuild needs its distinct published controller')
    prior_value, prior_runtime, prior_continuation = validate_prior_postbuild(anchor)
    prior_control_root = Path(prior_continuation['controller']['root'])
    prior_control = controller_observation(prior_control_root)
    require(prior_control == prior_continuation['controller'] and prior_control['sha'] == PRIOR_CONTROL,
            'Prior actual9593 postbuild controller changed')
    validate_execution(prior_runtime, root, prior_control, 'iphonesimulator')
    raw_args = execution['controller_argv'][1:]
    require(len(raw_args) % 2 == 0 and len(set(raw_args[::2])) == len(raw_args[::2]),
            'Ambiguous genuine compiler invocation')
    values = {key.removeprefix('--').replace('-', '_'): value
              for key, value in zip(raw_args[::2], raw_args[1::2])}
    for name in ('root', 'evidence', 'work', 'abi_execution', 'abi_source_before', 'abi_receipt',
                 'simulator_qualification', 'archived_component', 'archived_verification',
                 'control_root', 'package_cache_seed'):
        if values.get(name) is not None:
            values[name] = Path(values[name])
    require(values['root'] == root and values['work'] == work and values['evidence'] == old
            and values['platform'] == 'iphonesimulator' and values['sdk_source'] == SOURCE,
            'Original Release invocation does not match its actual owner')
    values.update(evidence=request.evidence, control_root=request.control_root,
                  build_evidence=old, compiled_control_root=Path(execution['control_root']),
                  prior_control_root=prior_control_root)
    args = argparse.Namespace(**values)
    args._prior_postbuild_control = prior_control
    descriptor = old / 'release-execution.json'
    require(digest(descriptor) == previous['execution_identity']['local_execution_sha256'],
            'Original Release descriptor digest changed')
    continuation = {'schema': SCHEMA, 'execution_id': 'local-' + str(uuid.uuid4()),
        'started_at': timestamp(), 'source_sha': SOURCE,
        'compiled_owner': copy.deepcopy(previous['execution_identity']),
        'compiled_control': old_control, 'controller': control,
        'original_inputs_sha256': ANCHOR_SHA256,
        'original_evidence': str(old), 'original_work': str(work),
        'original_terminal_sha256': anchor['original_terminal_sha256'],
        'root': str(root), 'evidence_root': str(request.evidence), 'work_root': str(work),
        'new_framework_builds': 0, 'original_failed_execution_preserved': True,
        'original_public_api_evidence_reused': True, 'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'}
    continuation.update(prior_postbuild=copy.deepcopy(prior_continuation),
        prior_postbuild_evidence=anchor['prior_postbuild_evidence'],
        prior_postbuild_terminal_sha256=anchor['prior_postbuild_terminal_sha256'],
        prior_postbuild_descriptor_sha256=anchor['prior_postbuild_descriptor_sha256'],
        prior_postbuild_continuation_sha256=anchor['prior_postbuild_continuation_sha256'])
    require(datetime.fromisoformat(continuation['started_at']) >=
            datetime.fromisoformat(prior_value['finished_at']),
            'New postbuild cannot precede the actual prior failure')
    if request.check_only:
        return {'status': 'EXACT_ORIGINAL_SIMULATOR_POSTBUILD02_INPUTS_ADMITTED_READ_ONLY',
                'compiled_run_id': COMPILED_OWNER, 'compiled_control_sha': COMPILED_CONTROL,
                'controller_sha': control['sha'], 'anchor_sha256': ANCHOR_SHA256,
                'new_framework_builds': 0, 'original_mutations': 0}
    args._postbuild_anchor = anchor
    args._postbuild_previous = previous
    runtime = runtime_execution(execution, control, args, continuation)
    request.evidence.mkdir()
    runtime_descriptor = request.evidence / 'release-execution.json'
    write_new(runtime_descriptor, runtime)
    continuation.update(runtime_execution=runtime,
        runtime_execution_path=str(runtime_descriptor),
        runtime_execution_sha256=digest(runtime_descriptor))
    write_new(request.evidence / 'postbuild-execution.json', continuation)
    args._postbuild_runtime_execution = runtime
    args._postbuild_runtime_descriptor = runtime_descriptor
    args._postbuild_runtime_control = control
    receipt = copy.deepcopy(previous)
    for name in ('error', 'error_type', 'finished_at'):
        receipt.pop(name, None)
    receipt.update(status='FAIL', phase='ORIGINAL_SIMULATOR_POSTBUILD02_ADMISSION',
                   resumed_from=continuation, current_framework_builds=0)
    args._postbuild_anchor = anchor
    args._postbuild_previous = previous
    return args, receipt, execution, descriptor, control, old_control


def enter(args, receipt, before, checked):
    from release_contract import timestamp
    anchor, previous = args._postbuild_anchor, args._postbuild_previous
    require(before == read(args.build_evidence / 'source-before.json')
            and all(checked[key] == previous['preflight'][key]
                    for key in ('xcode', 'swift', 'sdk', 'sdk_path', 'platform')),
            'Postbuild source/toolchain differs from the actual compiler')
    require(snapshot(args.work / 'distribution', args.root) == anchor['partial_export_files']
            and not (args.work / PRESERVED_EXPORT).exists(),
            'Original failed export changed before preservation')
    preserved = args.work / PRESERVED_EXPORT
    (args.work / 'distribution').rename(preserved)
    require(snapshot(preserved, args.root) == anchor['partial_export_files']
            and not (args.work / 'distribution').exists(),
            'Original failed export preservation changed bytes or metadata')
    write_new(args.evidence / 'original-failed-export-preserved.json', {
        'original': str(args.work / 'distribution'), 'preserved_at': str(preserved),
        'anchor_sha256': ANCHOR_SHA256, 'bytes_deleted': 0, 'qualification_transferred': False})
    receipt.update(original_framework_build='PASS',
        original_framework_build_origin=str(args.build_evidence),
        original_framework_build_control=previous['execution_identity']['local_execution']['control_sha'],
        current_framework_builds=0,
        strict_dependency_resolution=previous['strict_dependency_resolution'],
        actual_source_closure=copy.deepcopy(previous['actual_source_closure']),
        dependencies=copy.deepcopy(previous['dependencies']),
        phase='CONTINUATION_ORIGINAL_RELEASE_COMPILED_OUTPUTS')
    # Keep the genuine original compiler command/graphs; no extractor is invoked.
    return args.work / 'producer-derived'


def reused_compiler_evidence(args, receipt):
    from application_split_release_package_cache import clone_file
    original, evidence = args.build_evidence, args.evidence
    names = ('framework-build.command.json', 'framework-build.stdout.log', 'framework-build.stderr.log',
             'compiler-symbolgraph-collection.json', 'actual-public-surface.json')
    for name in names:
        source, target = original / name, evidence / name
        require(not target.exists(), 'Original compiler evidence destination already exists')
        clone_file(source, target)
        require(digest(source) == digest(target), 'Copied original compiler receipt differs')
    source_graphs, target_graphs = original / 'actual-public-symbol-graphs', evidence / 'actual-public-symbol-graphs'
    require(not target_graphs.exists(), 'Compiler graph destination is not fresh')
    shutil.copytree(source_graphs, target_graphs, copy_function=clone_file)
    collection = read(original / 'compiler-symbolgraph-collection.json')
    require(collection['source_sha'] == SOURCE and collection['run_id'] == COMPILED_OWNER
            and collection['platform'] == 'iphonesimulator' and collection['configuration'] == 'Release-Anytype'
            and collection['standalone_extractor_invocations'] == 0
            and collection['all_emitted_graphs_copied_without_filtering'] is True,
            'Original actual compiler graphs are incomplete or from another owner')
    for row in collection['graphs']:
        source = Path(row['collected'])
        require(source.parent == source_graphs and digest(source) == row['sha256']
                and source.stat().st_size == row['bytes']
                and digest(target_graphs / source.name) == row['sha256'],
                'Original actual compiler graph changed during retention')
    receipt['actual_public_surface'] = read(original / 'actual-public-surface.json')
    require(receipt['actual_public_surface'] == args._postbuild_previous['actual_public_surface'],
            'Original verified public API surface changed')
    return collection


def verify_end(args):
    anchor = args._postbuild_anchor
    require(snapshot(args.build_evidence, args.root) == anchor['original_evidence_files'],
            'Original failed compiler evidence changed during postbuild')
    partial = args.work / PRESERVED_EXPORT
    if not partial.exists():
        partial = args.work / 'distribution'
    require(snapshot(partial, args.root) == anchor['partial_export_files'],
            'Original partial distribution changed')
    original = args.work / 'producer-derived'
    hidden = args.work / 'producer-derived-preserved'
    derived = hidden if hidden.exists() else original
    require(not (hidden.exists() and original.exists())
            and snapshot(derived / 'Build/Products/Release-Anytype-iphonesimulator', args.root)
                == anchor['compiler_product_files'],
            'Original compiled Products changed during postbuild/quarantine')

    from release_contract import controller_observation
    validate_prior_postbuild(anchor)
    require(snapshot(Path(anchor['prior_postbuild_evidence']), args.root) ==
                anchor['prior_postbuild_evidence_files']
            and snapshot(args.work / anchor['original_failed_export'], args.root) ==
                anchor['original_failed_export_files'],
            'A prior failed execution or its original preserved export changed')
    require(controller_observation(args.prior_control_root) == args._prior_postbuild_control,
            'Prior actual9593 postbuild controller changed during continuation')
