"""Continue only the original consumer after the exact closed Device02 export.

The original compiler e259 and sealed-export a1a identities are retained. This
controller materializes the unchanged original consumer source and owns only
the still-unexecuted consumer, shared ownership and final packaging.
"""
import argparse
import copy
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import stat
import subprocess
import uuid

import application_release_device_postbuild as compiled

HERE = Path(__file__).resolve().parent
ANCHOR = HERE / 'release-device02-consumer-inputs.json.gz'
ANCHOR_SHA256 = 'cf18225c04929d83e3361b64531e8c5ed46a9b78c4c366e1c808c0508ef889f0'
EXPORT_CONTROL = 'a1a373af962ffe940dcb971e3d28a3a67104e9ca'
EXPORT_OWNER = 'local-a9919e24-b943-45b7-b9a2-96f35727508f'
PRESERVED_EMPTY = 'external-consumer-postbuild01-empty-preserved'
RESOURCE = 'Tools/OriginalEditor/DeviceRelease/ReleaseConsumer.swift'
RESOURCE_SHA256 = '34b38a1804d7d8c0b70f2b4e50007182836d94591afc593897baac65f05e2df8'
SCHEMA = 'otzaria.original-editor.release-device-consumer-continuation/1'
require, digest, read, snapshot = compiled.require, compiled.digest, compiled.read, compiled.snapshot


def resource(root):
    path = Path(root) / RESOURCE
    require(path.is_file() and not path.is_symlink() and path.resolve(strict=True) == path
            and path.stat().st_size == 8149 and digest(path) == RESOURCE_SHA256,
            'Original production consumer resource is missing or changed')
    for revision in (compiled.SOURCE, compiled.COMPILED_CONTROL, EXPORT_CONTROL):
        require(path.read_bytes() == subprocess.check_output(
            ['git', '--no-replace-objects', '-C', str(root), 'show', revision + ':' + RESOURCE]),
            'Consumer resource differs from its actual original source')
    return path


def read_anchor():
    require(ANCHOR.is_file() and not ANCHOR.is_symlink() and digest(ANCHOR) == ANCHOR_SHA256,
            'Exact closed export custody changed')
    value = json.loads(gzip.decompress(ANCHOR.read_bytes()))
    require(value['schema'] == 'otzaria.original-release-device02-consumer-inputs/1'
            and value['source_sha'] == compiled.SOURCE
            and value['compiled_owner']['run_id'] == compiled.COMPILED_OWNER
            and value['export_owner']['execution_id'] == EXPORT_OWNER
            and value['export_owner']['controller']['sha'] == EXPORT_CONTROL
            and value['original_compiler_anchor_sha256'] == compiled.ANCHOR_SHA256
            and value['native_compiles'] == 0 and value['native_reexports'] == 0
            and value['qualification_transferred'] is False,
            'Unreviewed consumer continuation input scope')
    return value


def empty_identity(path):
    path = Path(path)
    require(path.is_dir() and not path.is_symlink() and not list(path.iterdir()),
            'Closed original consumer directory is not empty')
    st = path.lstat()
    return {'mode': stat.S_IMODE(st.st_mode), 'uid': st.st_uid, 'gid': st.st_gid,
            'mtime_ns': st.st_mtime_ns, 'inode': st.st_ino, 'device': st.st_dev}


def validate_terminal(anchor, previous):
    require(previous['status'] == 'FAIL'
            and previous['phase'] == 'CONTINUATION_ORIGINAL_RELEASE_COMPILED_OUTPUTS'
            and previous['error_type'] == 'FileNotFoundError'
            and previous['error'] == "[Errno 2] No such file or directory: '/Users/m1/builds/otz-release-bitcode-control-492f9042/Tools/OriginalEditor/DeviceRelease/ReleaseConsumer.swift'"
            and previous['source_sha'] == compiled.SOURCE
            and previous['control_sha'] == compiled.COMPILED_CONTROL
            and previous['run_id'] == compiled.COMPILED_OWNER
            and previous['execution_identity'] == anchor['compiled_owner']
            and previous['resumed_from'] == anchor['export_owner']
            and previous['original_framework_build'] == 'PASS'
            and previous['external_consumer_build'] == 'NOT_RUN'
            and previous['current_framework_builds'] == 0
            and previous['owned_command_groups_drained'] is True
            and previous['owned_simulator_cleanup']['status'] == 'NO_OWNED_SIMULATOR_CREATED'
            and previous.get('finished_at')
            and not previous.get('cleanup_error') and not previous.get('final_observation_error'),
            'Only the exact terminal missing-consumer-resource failure may continue')
    require(previous['owned_export_signing']['count'] == len(anchor['dynamic_frameworks']) == 41
            and previous['owned_export_signing']['status'] == 'OWNED_ADHOC_PREREQUISITE_ONLY'
            and previous['actual_framework_install_name']['status'] == 'ACTUAL_FRAMEWORK_INSTALL_NAME_PASS',
            'The original native export did not complete its actual verification')


def verify_generated():
    compiled.verify_generated()
    value = read(HERE / 'RELEASE_DEVICE_CONSUMER_INVERSE.json')
    require(value['original_controller'] == EXPORT_CONTROL, 'Wrong original export controller')
    root = HERE.parents[2]
    for row in value['files']:
        before = subprocess.check_output(['git', '--no-replace-objects', '-C', str(root),
                                          'show', EXPORT_CONTROL + ':' + row['original_path']])
        after = (root / row['derived_path']).read_bytes()
        require(hashlib.sha256(before).hexdigest() == row['original_sha256']
                and hashlib.sha256(after).hexdigest() == row['derived_sha256'],
                'Original consumer continuation driver changed')
        text = after.decode()
        for patch in reversed(row['patches']):
            require(text.count(patch['after']) == 1, 'Ambiguous original consumer inverse')
            text = text.replace(patch['after'], patch['before'], 1)
        require(text.encode() == before, 'Consumer continuation changed another original gate')


def prepare(request):
    from release_contract import controller_observation, validate_execution, timestamp
    verify_generated()
    resource(request.control_root)
    anchor = read_anchor()
    old, exported_from, work = [Path(anchor[name]) for name in
                               ('original_evidence', 'export_evidence', 'original_work')]
    require(request.root == Path(anchor['compiled_owner']['local_execution']['root'])
            and request.root.resolve(strict=True) == request.root
            and old.parent == exported_from.parent == work.parent == request.root / 'build'
            and request.evidence.parent == request.root / 'build'
            and request.evidence.resolve() == request.evidence
            and not os.path.lexists(request.evidence)
            and request.control_root == HERE.parents[2]
            and request.control_root.resolve(strict=True) == request.control_root,
            'Consumer continuation must preserve the original physical source and fresh evidence')
    require(digest(exported_from / 'execution.json') == anchor['export_terminal_sha256']
            and digest(exported_from / 'postbuild-execution.json') == anchor['export_descriptor_sha256'],
            'Closed export receipt or descriptor changed')
    previous = read(exported_from / 'execution.json')
    validate_terminal(anchor, previous)
    require(snapshot(exported_from, request.root) == anchor['export_evidence_files']
            and snapshot(work / 'distribution', request.root) == anchor['sealed_export_files']
            and empty_identity(work / 'external-consumer') == anchor['empty_consumer_directory']
            and not (work / PRESERVED_EMPTY).exists()
            and not (work / 'consumer-derived').exists()
            and not (work / 'producer-derived-preserved').exists(),
            'Actual closed export inputs changed or another consumer has advanced')
    descriptor = old / 'release-execution.json'
    execution = read(descriptor)
    compiled_control = controller_observation(Path(execution['control_root']))
    validate_execution(execution, request.root, compiled_control, 'iphoneos')
    require(previous['execution_identity'] == anchor['compiled_owner']
            and execution == anchor['compiled_owner']['local_execution']
            and digest(descriptor) == anchor['compiled_owner']['local_execution_sha256']
            and execution['host'] == {'system': platform.system(),
                                      'architecture': platform.machine(), 'hostname': platform.node()},
            'Original compiler descriptor or host changed')
    export_control = controller_observation(Path(anchor['export_owner']['controller']['root']))
    require(export_control == anchor['export_owner']['controller'], 'Original sealed-export controller changed')
    control = controller_observation(request.control_root)
    require(control['sha'] not in {compiled.COMPILED_CONTROL, EXPORT_CONTROL},
            'Consumer continuation must retain a distinct committed controller')
    raw_args = execution['controller_argv'][1:]
    require(len(raw_args) % 2 == 0 and len(set(raw_args[::2])) == len(raw_args[::2]),
            'Ambiguous original compiler invocation')
    values = {k.removeprefix('--').replace('-', '_'): v for k, v in zip(raw_args[::2], raw_args[1::2])}
    for name in ('root', 'evidence', 'work', 'abi_execution', 'abi_source_before', 'abi_receipt',
                 'simulator_qualification', 'archived_component', 'archived_verification',
                 'control_root', 'package_cache_seed'):
        if values.get(name) is not None:
            values[name] = Path(values[name])
    require(values['root'] == request.root and values['work'] == work and values['evidence'] == old
            and values['platform'] == 'iphoneos' and values['sdk_source'] == compiled.SOURCE,
            'Original consumer inputs do not match their actual compiler')
    values.update(evidence=request.evidence, control_root=request.control_root,
                  build_evidence=old, export_evidence=exported_from,
                  compiled_control_root=Path(execution['control_root']))
    args = argparse.Namespace(**values)
    args._postbuild_anchor = compiled.read_anchor()
    args._postbuild_previous = read(old / 'execution.json')
    args._consumer_anchor = anchor
    args._export_previous = previous
    compiled.verify_end(args)
    if request.check_only:
        return {'status': 'ACTUAL_SEALED_EXPORT_CONSUMER_INPUTS_ADMITTED_READ_ONLY',
                'compiler_control_sha': compiled.COMPILED_CONTROL, 'export_control_sha': EXPORT_CONTROL,
                'consumer_control_sha': control['sha'], 'anchor_sha256': ANCHOR_SHA256,
                'original_consumer_sha256': RESOURCE_SHA256, 'new_framework_builds': 0,
                'native_reexports': 0, 'original_mutations': 0}
    continuation = {'schema': SCHEMA, 'execution_id': 'local-' + str(uuid.uuid4()),
        'started_at': timestamp(), 'source_sha': compiled.SOURCE,
        'compiled_owner': copy.deepcopy(anchor['compiled_owner']),
        'export_owner': copy.deepcopy(anchor['export_owner']), 'controller': control,
        'original_inputs_sha256': ANCHOR_SHA256,
        'original_terminal_sha256': anchor['export_terminal_sha256'],
        'original_evidence': str(exported_from), 'original_work': str(work),
        'root': str(request.root), 'evidence_root': str(request.evidence), 'work_root': str(work),
        'consumer_source': {'path': RESOURCE, 'bytes': 8149, 'sha256': RESOURCE_SHA256},
        'new_framework_builds': 0, 'native_reexports': 0,
        'original_failed_execution_preserved': True, 'original_export_evidence_reused': True,
        'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'}
    request.evidence.mkdir()
    compiled.write_new(request.evidence / 'consumer-continuation.json', continuation)
    receipt = copy.deepcopy(previous)
    for name in ('error', 'error_type', 'finished_at'):
        receipt.pop(name, None)
    receipt.update(status='FAIL', phase='ORIGINAL_CONSUMER_CONTINUATION_ADMISSION',
                   consumer_continuation=continuation, current_native_reexports=0)
    return args, receipt, execution, descriptor, control, compiled_control


def resume_export(args, receipt, before, checked, profile):
    from run_framework_acceptance import source_file_proof, dependency_proof
    from application_split_release_package_cache import clone_file
    previous, anchor = args._export_previous, args._consumer_anchor
    require(before == read(args.export_evidence / 'source-before.json')
            and all(checked[k] == previous['preflight'][k]
                    for k in ('xcode', 'swift', 'sdk', 'sdk_path', 'platform')),
            'Consumer continuation source or actual toolchain changed')
    derived, exported = args.work / 'producer-derived', args.work / 'distribution'
    require(source_file_proof(args.root, derived, before, args.evidence) == previous['actual_source_closure']
            and dependency_proof(args.root, derived, profile, args.evidence) == previous['dependencies'],
            'Actual original compiler/dependency inputs changed')
    require(snapshot(exported, args.root) == anchor['sealed_export_files'],
            'Verified native export changed before consumer generation')
    names = ('framework-build.command.json', 'framework-build.stdout.log', 'framework-build.stderr.log',
             'framework-distribution.json', 'compiler-symbolgraph-collection.json',
             'actual-public-surface.json', 'clang-declaration-export.json',
             'owned-export-signing.json', 'independent-original-resource-oracles.json',
             'original-failed-export-preserved.json',
             'native-device-libssh2-export.json', 'native-device-openssl-export.json',
             'native-device-Python-export.json')
    for name in names:
        source, target = args.export_evidence / name, args.evidence / name
        require(not target.exists(), 'Retained export evidence destination is not fresh')
        clone_file(source, target)
        require(digest(source) == digest(target), 'Retained original export evidence changed')
    proof = read(args.evidence / 'framework-distribution.json')
    clang = read(args.evidence / 'clang-declaration-export.json')
    clang_identity = {k: clang[k] for k in ('source_sha', 'run_id', 'run_attempt', 'original_package_lock_sha256')}
    clang_identity['manifest_sha256'] = previous['original_clang_declarations']['manifest_sha256']
    oracle = read(args.evidence / 'independent-original-resource-oracles.json')
    original_empty, preserved = args.work / 'external-consumer', args.work / PRESERVED_EMPTY
    require(empty_identity(original_empty) == anchor['empty_consumer_directory']
            and not preserved.exists(), 'Original empty consumer path changed')
    original_empty.rename(preserved)
    require(empty_identity(preserved) == anchor['empty_consumer_directory'] and not original_empty.exists(),
            'Original empty consumer preservation changed its metadata')
    compiled.write_new(args.evidence / 'original-empty-consumer-preserved.json',
                       {'original': str(original_empty), 'preserved_at': str(preserved),
                        'anchor_sha256': ANCHOR_SHA256, 'bytes_deleted': 0})
    receipt['phase'] = 'ORIGINAL_SEALED_EXPORT_CONSUMER_CONTINUATION'
    return derived, exported, proof, clang_identity, list(anchor['dynamic_frameworks']), oracle


def verify_end(args):
    from release_contract import controller_observation
    compiled.verify_end(args)
    anchor = args._consumer_anchor
    require(snapshot(args.export_evidence, args.root) == anchor['export_evidence_files'],
            'Original export evidence changed during consumer continuation')
    current = snapshot(args.work / 'distribution', args.root)
    # Only the original package() function may append this final qualification.
    current.pop('QUALIFICATION.json', None)
    require(current == anchor['sealed_export_files'], 'Original sealed SDK bytes or metadata changed')
    empty = args.work / PRESERVED_EMPTY
    if not empty.exists():
        empty = args.work / 'external-consumer'
    require(empty_identity(empty) == anchor['empty_consumer_directory'],
            'Original empty consumer custody changed')
    require(controller_observation(Path(anchor['export_owner']['controller']['root'])) ==
            anchor['export_owner']['controller'], 'Original sealed-export controller changed')
    resource(args.control_root)
