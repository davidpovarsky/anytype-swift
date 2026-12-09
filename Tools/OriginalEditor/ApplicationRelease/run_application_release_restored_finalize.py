#!/usr/bin/env python3
"""Finish the original Mac1 Release gates after its real second-Mac runtime.

The completed framework, export and independent consumer are never rebuilt.
The exact original shared-implementation and archive gates run on their owner.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

sys.dont_write_bytecode = True
from application_release_cross_mac_runtime import read, require, digest
from application_release_restored_finalize import prepare_finalize, verify_end
from release_contract import (
    SIMULATOR_PASS, admit_original_owner, controller_observation, current_build_context,
    timestamp, validate_execution, verify_original_helpers, write)
from release_process import GROUPS, group_alive
from run_application_split_simulator_native_postbuild import package


def execute(args, receipt, execution, descriptor):
    root, work, evidence = args.root, args.work, args.evidence
    source_tools = root / 'Tools/OriginalEditor'
    sys.path.insert(0, str(source_tools))
    receipt['source_reader_modules'] = {}
    for name in ('application_framework_profile', 'application_local_execution',
                 'application_control_adaptation', 'application_source_transition'):
        relative = 'Tools/OriginalEditor/' + name + '.py'
        path = root / relative
        module = __import__(name)
        require(path.is_file() and not path.is_symlink() and path.resolve(strict=True) == path
                and Path(getattr(module, '__file__', '')) == path,
                'Release source reader came from a different source root or cached module: ' + name)
        raw = path.read_bytes()
        require(raw == subprocess.check_output(
                    ['git', '--no-replace-objects', '-C', str(root), 'show',
                     args.sdk_source + ':' + relative], timeout=60),
                'Release source reader differs from the exact committed SDK source: ' + name)
        receipt['source_reader_modules'][name] = {
            'path': str(path), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
    from application_framework_profile import source_observation
    from application_native_sdk_input import verify as verify_abi
    from application_split_archived_packet_inputs import debug_control_binding
    from application_split_release_ownership import verify_ownership
    from product_inventory import inventory
    receipt['reused_original_controls'] = verify_original_helpers(root, args.control_root)
    before, installation, original_environment = admit_original_owner(
        root, args.abi_execution, args.abi_execution_sha256, args.abi_source_before,
        args.abi_receipt, args.abi_sha256, args.simulator_qualification,
        args.simulator_qualification_sha256, args.sdk_source)
    require(before == read(evidence / 'source-before.json')
            and installation == receipt['heart'],
            'Finalization source or original qualified ABI differs from the retained compiler')
    require(debug_control_binding(args.simulator_qualification,
                args.simulator_qualification_sha256, before) == receipt['debug_execution_control'],
            'Original qualified Debug control changed during cross-Mac runtime')
    os.environ.update({key: original_environment[key] for key in
                       ['OTZARIA_LOCAL_EXECUTION', 'OTZARIA_LOCAL_EXECUTION_SHA256']})
    context = current_build_context(before, execution, descriptor)
    require(context == read(evidence / 'current-build-source-context.json'),
            'Retained original compiler context was relabelled during finalization')
    write(evidence / 'import-abi-before.json', installation)
    sys.path.insert(0, str(root / 'Tools/Hanlin'))
    from application_hanlin_input import verify as verify_hanlin
    hanlin = verify_hanlin(root / 'Dependencies/Hanlin')
    require(hanlin == read(evidence / 'original-hanlin-snapshot.json'),
            'Original Hanlin source/installation changed during cross-Mac runtime')
    exported = work / 'distribution'
    exported_proof = read(evidence / 'framework-distribution.json')
    require(inventory(exported) == exported_proof['files'],
            'Completed original Release export differs before final ownership')
    require(len(receipt['verified_runtime_observations']) == 2
            and {v['language'] for v in receipt['verified_runtime_observations']} == {'en', 'he'}
            and all(v['status'] == 'ACTUAL_IMPORT_LINK_RESOURCE_RUNTIME_PASS'
                    for v in receipt['verified_runtime_observations'])
            and receipt['owned_simulator_cleanup']['status'] == 'PASS'
            and receipt['owned_simulator_cleanup']['owned_simulator_removed'] is True,
            'Actual original EN/HE runtime and receiving-Mac cleanup are mandatory')
    receipt['phase'] = 'ACTUAL_RELEASE_SHARED_IMPLEMENTATION_OWNERSHIP'
    write(evidence / 'execution.json', receipt)
    receipt['shared_runtime_ownership'] = verify_ownership(root, evidence, work, receipt, context, before, args.platform)
    require(source_observation(root) == before, 'Original source changed during Release execution')
    require(verify_hanlin(root / 'Dependencies/Hanlin') == hanlin, 'Canonical Hanlin changed during Release execution')
    after_abi = verify_abi(root, args.abi_receipt, args.abi_sha256, before)
    require(after_abi == installation, 'Original qualified Import ABI changed during Release execution')
    write(evidence / 'import-abi-after.json', after_abi)
    require(inventory(exported) == exported_proof['files'], 'Release distribution changed during acceptance')
    receipt.update(status=SIMULATOR_PASS, phase='COMPLETE', distribution=str(exported),
        same_toolchain_only=True, original_43_component_tests='NOT_RERUN', native_editor_ui_tests=0,
        editable_mount='API_COMPILED_NATIVE_UI_NOT_RUN', device_runtime='NOT_RUN')


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('root', 'work', 'evidence', 'control-root', 'handoff', 'return-archive', 'return-transport'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('handoff-sha256', 'return-transport-sha256'):
        parser.add_argument('--' + name, required=True)
    request = parser.parse_args()
    require(request.root.is_absolute() and request.root.resolve(strict=True) == request.root,
            'Finalization requires the genuine physical original source')
    require(not any(os.environ.get(key) for key in
                    ('GITHUB_SHA', 'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT',
                     'OTZARIA_LOCAL_EXECUTION', 'OTZARIA_LOCAL_EXECUTION_SHA256')),
            'Original finalization cannot borrow another live execution environment')
    sys.path.insert(0, str(request.root / 'Tools/OriginalEditor'))
    sys.path.insert(0, str(request.root / 'Tools/OriginalEditor/SharedRuntime'))
    args, receipt, execution, descriptor, control = prepare_finalize(request)
    compiled_control = controller_observation(Path(execution['control_root']))
    require(compiled_control == receipt['resumed_from']['compiled_control'],
            'Original compiled controller changed before finalization')

    def interrupt(signum, frame):
        raise InterruptedError('Owned cross-Mac finalization signal ' + str(signum))
    signal.signal(signal.SIGTERM, interrupt)
    signal.signal(signal.SIGINT, interrupt)
    try:
        execute(args, receipt, execution, descriptor)
    except BaseException as error:
        receipt.update(status='FAIL', error_type=type(error).__name__, error=str(error))
    finally:
        try:
            from application_framework_profile import source_observation
            after = source_observation(args.root)
            write(args.evidence / 'source-after.json', after)
            require(read(args.evidence / 'source-before.json') == after,
                    'Source differs at final Release observation')
            require(controller_observation(Path(execution['control_root'])) == compiled_control,
                    'Original compiled controller changed during finalization')
            validate_execution(execution, args.root, compiled_control, args.platform)
            require(read(descriptor) == execution
                    and digest(descriptor) == receipt['execution_identity']['local_execution_sha256'],
                    'Original Release compiler descriptor changed during finalization')
            verify_end(args)
            require(all(not group_alive(group) for group in GROUPS),
                    'Owned finalization command group remains')
            receipt['owned_command_groups_drained'] = True
        except BaseException as error:
            receipt.update(status='FAIL', final_observation_error=str(error))
        receipt['finished_at'] = timestamp()
        write(args.evidence / 'execution.json', receipt)
    if receipt['status'] == SIMULATOR_PASS:
        try:
            package(args, receipt, descriptor)
            verify_end(args, qualification_sha=digest(Path(receipt['distribution']) / 'QUALIFICATION.json'))
        except BaseException as error:
            receipt.update(status='FAIL', phase='PACKAGING', error_type=type(error).__name__, error=str(error))
            write(args.evidence / 'execution.json', receipt)
            qualification = Path(receipt['distribution']) / 'QUALIFICATION.json'
            if qualification.exists():
                write(qualification, receipt)
    print(json.dumps({'status': receipt['status'], 'phase': receipt['phase'],
        'platform': args.platform, 'compiled_run_id': receipt['run_id'],
        'runtime_run_id': receipt['runtime_continuation']['runtime_result']['run_id'],
        'finalization_run_id': args._runtime_finalization['execution_id'],
        'evidence': str(args.evidence), 'new_framework_builds': 0,
        'new_consumer_builds': 0, 'native_reexports': 0,
        'error': receipt.get('error'), 'native_editor_ui_tests': 0}, indent=2))
    return 0 if receipt['status'] == SIMULATOR_PASS else 1


if __name__ == '__main__':
    try:
        exit_code = main()
    except Exception as error:
        print(json.dumps({'status': 'FAIL', 'phase': 'UNHANDLED_FINALIZER_EXCEPTION',
                          'error_type': type(error).__name__, 'error': str(error)}), flush=True)
        raise
    raise SystemExit(exit_code)
