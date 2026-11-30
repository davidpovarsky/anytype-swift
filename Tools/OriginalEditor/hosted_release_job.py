#!/usr/bin/env python3
"""Compile a genuine Release SDK after this immutable workflow's Debug job.

The original native build is restored and reverified, never rerun. Every Release
platform runs its original compiler, external consumer and ownership checks in
its own actual hosted job. All receipts and products stay in the private draft.
"""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import time

from hosted_private_transport import (REPOSITORY, api, archive_current,
    asset_present, download, private_release, require, sha, upload, write)
from hosted_framework_profile import HOSTED_BRANCH, HOSTED_WORKFLOW, git
from hosted_native_sdk_input import NATIVE_SOURCE, NATIVE_RUN
from hosted_sdk_job import admit, prepare_native, prepare_hanlin, retained_files, run
from HostedSDK.runner_route import route_fields, validate_recorded_route

DEBUG_PASS = 'ACTUAL_ORIGINAL_FRAMEWORK_EXTERNAL_IMPORT_LINK_RESOURCES_PASS'
DEVICE_PASS = 'ACTUAL_ORIGINAL_RELEASE_DEVICE_BUILD_LINK_API_PLATFORM_PASS'


def debug_producer(root, control, packet_id, packet_sha256):
    require(re.fullmatch(r'[1-9][0-9]*', packet_id or '')
            and re.fullmatch(r'[a-f0-9]{64}', packet_sha256 or ''),
            'Dependent Release requires the exact private Debug packet output')
    assets = [row for row in private_release()['assets'] if row['id'] == int(packet_id)]
    require(len(assets) == 1 and assets[0]['digest'] == 'sha256:' + packet_sha256,
            'Dependent Debug packet identity or digest differs')
    expected = {key: assets[0][key] for key in ('id', 'name', 'size', 'digest', 'state')}
    packet_path = download(expected, control / 'DEBUG_PACKET.json')
    packet = json.loads(packet_path.read_bytes())
    require(packet['schema'] == 'otzaria.private-qualified-original-sdk/1'
            and packet['status'] == 'PASS_ORIGINAL_DEBUG_SDK'
            and packet['scope'] == 'DEBUG_SIMULATOR_ORIGINAL_FRAMEWORK_PREREQUISITES_ONLY'
            and packet['producer_kind'] == 'github-actions' and packet['artifact_kind'] == 'private-release-asset'
            and packet['repository'] == REPOSITORY and packet['source_sha'] == os.environ['GITHUB_SHA']
            and packet['source_tree'] == git(root, 'rev-parse', 'HEAD^{tree}')
            and packet['head_branch'] == HOSTED_BRANCH and packet['workflow_path'] == HOSTED_WORKFLOW
            and packet['run_id'] == int(os.environ['GITHUB_RUN_ID']) and packet['run_attempt'] == 1
            and packet['job_name'] == 'original-editor-framework'
            and packet['configuration'] == 'Debug-Anytype' and packet['platform'] == 'iphonesimulator'
            and packet['release_id'] == private_release()['id'] and packet['draft'] is True
            and packet['full_sdk_accepted'] is True and packet['release_device_accepted'] is False
            and packet['editor_ui_accepted'] is False,
            'Debug prerequisite is not this actual qualified source/workflow/platform')
    jobs = api('repos/' + REPOSITORY + '/actions/runs/' + os.environ['GITHUB_RUN_ID'] + '/jobs')['jobs']
    matches = [row for row in jobs if row['name'] == packet['job_name']]
    require(len(matches) == 1 and matches[0]['id'] == packet['job']['id']
            and matches[0]['run_id'] == packet['run_id'] and matches[0]['status'] == 'completed'
            and matches[0]['conclusion'] == 'success' and matches[0]['completed_at'],
            'Release may start only after the real Debug SDK job completed successfully')
    runner_route = validate_recorded_route(root, packet, matches[0], job_name=packet['job_name'])
    write(control / 'DEBUG_COMPLETED_JOB.json', matches[0])
    # Verify private retention exists independently of qualification parsing.
    raw_path = download(packet['raw_output_retention'], control / 'DEBUG_RAW_RETENTION.json')
    raw = json.loads(raw_path.read_bytes())
    require(raw['schema'] == 'otzaria.private-original-sdk-transport/1'
            and raw['scope'] == 'ACTUAL_ORIGINAL_DEBUG_SDK_OUTPUTS_WITH_SEPARATE_QUALIFICATION'
            and raw['source_sha'] == packet['source_sha'] and str(raw['run_id']) == str(packet['run_id'])
            and raw['release_id'] == packet['release_id'] and raw['draft'] is True
            and raw['acceptance_inferred'] is False and raw['file_count'] > 0 and raw['parts'],
            'Actual Debug raw retention closure is absent')
    for part in raw['parts']:
        asset_present(part)
    for asset in packet['inputs'].values():
        asset_present(asset)
    paths = {}
    for role in ('source_before', 'source_after', 'qualification'):
        paths[role] = download(packet['inputs'][role], control / ('debug-' + role + '.json'))
    require(paths['source_before'].read_bytes() == paths['source_after'].read_bytes(),
            'Actual qualified Debug source changed during acceptance')
    validate_recorded_route(root, packet, matches[0], job_name=packet['job_name'],
        source_inputs=json.loads(paths['source_before'].read_bytes()).get('source_inputs', {}))
    context = {'schema': 'otzaria.actual-hosted-debug-sdk-producer/1',
        'source_sha': packet['source_sha'], 'run_id': packet['run_id'], 'run_attempt': 1,
        'job': matches[0], 'packet_status': packet['status'], 'packet_asset': expected,
        'source_before_sha256': sha(paths['source_before']),
        'qualification_sha256': sha(paths['qualification']),
        'raw_retention_sha256': sha(raw_path), 'native_tests_replayed': 0,
        **route_fields(runner_route)}
    path = control / 'DEBUG_PRODUCER_CONTEXT.json'
    write(path, context)
    return path, paths


def retain_packet_inputs(root, control, evidence, work, prefix):
    distribution = work / 'distribution'
    assets, errors = {}, []
    roles = {
        'framework_archive': evidence / 'Release-SDK.zip',
        'framework_distribution': evidence / 'framework-distribution.json',
        'qualification': distribution / 'QUALIFICATION.json',
        'original_source': distribution / 'SourceProvenance/OriginalSource.json',
        'hanlin_source': evidence / 'original-hanlin-snapshot.json',
        'source_before': evidence / 'source-before.json',
        'source_after': evidence / 'source-after.json',
        'public_host_contract': root / 'Tools/OriginalEditor/public_host_contract.json',
        'production_input': evidence / 'production-input.json',
        'release_execution': evidence / 'release-execution.json',
        'debug_producer_context': control / 'DEBUG_PRODUCER_CONTEXT.json',
        'debug_qualification': control / 'debug-qualification.json',
        'native_adoption': control / 'NATIVE_DONOR_INPUT.json',
    }
    for role, path in roles.items():
        if path.is_file() and not path.is_symlink():
            try:
                suffix = '.zip' if role == 'framework_archive' else '.json'
                assets[role] = upload(path, prefix + '-' + role + suffix)
            except BaseException as error:
                errors.append({'input': role, 'error': str(error)})
    return assets, errors, set(roles)


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--platform', required=True, choices=('iphoneos', 'iphonesimulator'))
    args = parser.parse_args()
    platform_name = args.platform
    root = Path(__file__).resolve().parents[2]
    prefix_root = 'hosted-release-' + platform_name
    control, evidence, work = (root / 'build' / (prefix_root + suffix)
                               for suffix in ('-controller', '-evidence', '-work'))
    require(not any(path.exists() for path in (control, evidence, work)),
            'Release controller refuses stale mutable output paths')
    control.mkdir(parents=True)
    job_name = 'original-editor-release-' + platform_name
    pass_status = 'PASS_ORIGINAL_RELEASE_' + ('DEVICE' if platform_name == 'iphoneos' else 'SIMULATOR') + '_SDK'
    result = {'schema': 'otzaria.hosted-original-release-controller/1', 'status': 'FAIL',
        'phase': 'ADMISSION', 'source_sha': os.environ.get('GITHUB_SHA'),
        'run_id': os.environ.get('GITHUB_RUN_ID'), 'run_attempt': 1, 'job_name': job_name,
        'configuration': 'Release-Anytype', 'platform': platform_name,
        'started_unix': time.time(), 'native_tests_replayed': 0,
        'full_sdk_accepted': False, 'release_device_accepted': False,
        'release_simulator_accepted': False, 'editor_ui_accepted': False}
    macro = control / 'macro-trust'
    try:
        job, runner_route = admit(root, control, job_id='original-editor-release', job_name=job_name)
        result.update(route_fields(runner_route))
        context = control / 'ACTUAL_RELEASE_JOB_CONTEXT.json'
        write(context, {'source_sha': os.environ['GITHUB_SHA'],
            'run_id': int(os.environ['GITHUB_RUN_ID']), 'platform': platform_name,
            'workflow_path': HOSTED_WORKFLOW, 'job': job, **route_fields(runner_route)})
        os.environ['OTZARIA_HOSTED_RELEASE_JOB_CONTEXT'] = str(context)
        os.environ['OTZARIA_HOSTED_RELEASE_JOB_CONTEXT_SHA256'] = sha(context)
        debug, paths = debug_producer(root, control, os.environ.get('OTZARIA_DEBUG_PACKET_ASSET_ID'),
                                      os.environ.get('OTZARIA_DEBUG_PACKET_SHA256'))
        result['phase'] = 'EXACT_NATIVE_DONOR_RESTORE'
        write(control / 'RESULT.json', result)
        native = prepare_native(root, control)
        prepare_hanlin(root, control)
        run([sys.executable, str(root / 'Tools/OriginalEditor/hosted_prepare_reviewed_macro.py'),
             '--root', str(root), '--evidence', str(macro)], root, control,
             'original-reviewed-macro', 180, private_access=True)
        result['phase'] = 'ORIGINAL_RELEASE_FRAMEWORK_AND_EXTERNAL_CONSUMER'
        write(control / 'RESULT.json', result)
        argv = [sys.executable, str(root / 'Tools/OriginalEditor/HostedRelease/run_release.py'),
            '--root', str(root), '--control-root', str(root), '--evidence', str(evidence), '--work', str(work),
            '--abi-execution', str(debug), '--abi-execution-sha256', sha(debug),
            '--abi-source-before', str(paths['source_before']), '--abi-receipt', str(native),
            '--abi-sha256', sha(native), '--simulator-qualification', str(paths['qualification']),
            '--simulator-qualification-sha256', sha(paths['qualification']),
            '--sdk-source', os.environ['GITHUB_SHA'], '--platform', platform_name]
        if platform_name == 'iphoneos':
            argv.extend(['--signing-team-id', 'NA6HPWARQ2'])
        print('Completed Debug prerequisite admitted; starting actual original Release ' + platform_name + '.', flush=True)
        run(argv, root, control, 'original-release-acceptance', 9600, watch_space=True)
        qualification = json.loads((work / 'distribution/QUALIFICATION.json').read_bytes())
        configuration = json.loads((evidence / 'production-input.json').read_bytes())
        require(qualification['status'] == (DEVICE_PASS if platform_name == 'iphoneos' else DEBUG_PASS)
                and qualification['phase'] == 'COMPLETE' and qualification['source_sha'] == os.environ['GITHUB_SHA']
                and qualification['configuration'] == 'Release-Anytype' and qualification['platform'] == platform_name
                and qualification['owned_command_groups_drained'] is True
                and qualification['shared_runtime_ownership']['status'] == 'PASS_OBSERVED_SINGLE_SHARED_IMPLEMENTATIONS'
                and configuration['status'] == 'QUALIFIED_HOSTED_RELEASE_SDK_INPUT_REQUIRES_COMMITTED_ADMISSION'
                and configuration['producer_kind'] == 'github-actions'
                and configuration['archive_sha256'] == sha(evidence / 'Release-SDK.zip'),
                'Original actual Release SDK qualification or exact package is incomplete')
        if platform_name == 'iphonesimulator':
            require(len(qualification['verified_runtime_observations']) == 2
                    and {row['language'] for row in qualification['verified_runtime_observations']} == {'en', 'he'},
                    'Original Release simulator resources were not actually run in both languages')
        result.update(status=pass_status, phase='COMPLETE', full_sdk_accepted=True,
            release_device_accepted=platform_name == 'iphoneos',
            release_simulator_accepted=platform_name == 'iphonesimulator',
            qualification_sha256=sha(work / 'distribution/QUALIFICATION.json'))
    except BaseException as error:
        result.update(error_type=type(error).__name__, error=str(error))
    finally:
        if (macro / 'owned-trust-state.json').is_file():
            try:
                run([sys.executable, str(root / 'Tools/OriginalEditor/hosted_prepare_reviewed_macro.py'),
                    '--root', str(root), '--evidence', str(macro), '--restore'],
                    root, control, 'restore-owned-macro-trust', 120)
            except BaseException as error:
                result.update(status='FAIL_MACRO_RESTORATION', macro_restoration_error=str(error), full_sdk_accepted=False)
        result['finished_unix'] = time.time()
        write(control / 'RESULT.json', result)
        prefix = 'original-sdk-release-' + platform_name + '-' + os.environ['GITHUB_RUN_ID'] + '-' + os.environ['GITHUB_SHA'][:12]
        terminal = []
        # Actual terminal receipts survive before qualification parsing and inventory.
        for name, path in (('controller-RESULT.json', control / 'RESULT.json'),
                           ('execution.json', evidence / 'execution.json'),
                           ('QUALIFICATION.json', work / 'distribution/QUALIFICATION.json')):
            if path.is_file():
                try:
                    terminal.append(upload(path, prefix + '-terminal-' + name))
                except BaseException as error:
                    result.setdefault('terminal_upload_errors', []).append({'name': name, 'error': str(error)})
        result['terminal_assets'] = terminal
        packet_assets, errors, required = retain_packet_inputs(root, control, evidence, work, prefix)
        result['distribution_packet_assets'] = packet_assets
        if errors:
            result.update(status='FAIL_PACKET_RETENTION', packet_retention_errors=errors, full_sdk_accepted=False)
        try:
            folders = [control, evidence, work / 'distribution', work / 'consumer-derived/Build/Products']
            if not (work / 'distribution').exists():
                folders.append(work / 'producer-derived/Build/Products')
            files = [path for path in retained_files(*folders) if path != evidence / 'Release-SDK.zip']
            retention = archive_current(control, files, prefix,
                'ACTUAL_ORIGINAL_RELEASE_SDK_OUTPUTS_WITH_SEPARATE_QUALIFICATION')
            write(control / 'RETENTION.json', retention)
            result['private_retention_asset'] = upload(control / 'RETENTION.json', prefix + '-RETENTION.json')
        except BaseException as error:
            result.update(status='FAIL_PRIVATE_RETENTION', retention_error=str(error), full_sdk_accepted=False)
        try:
            require(result['status'] != pass_status or set(packet_assets) == required,
                    'A qualified Release packet lacks an original admission input')
            accepted = result['status'] == pass_status
            result.update(release_device_accepted=accepted and platform_name == 'iphoneos',
                          release_simulator_accepted=accepted and platform_name == 'iphonesimulator')
            packet = {'schema': 'otzaria.private-qualified-original-sdk/1', 'status': result['status'],
                'scope': 'RELEASE_' + platform_name.upper() + '_ORIGINAL_FRAMEWORK_PREREQUISITES_ONLY',
                'producer_kind': 'github-actions', 'artifact_kind': 'private-release-asset',
                'repository': REPOSITORY, 'source_sha': os.environ['GITHUB_SHA'],
                'source_tree': git(root, 'rev-parse', 'HEAD^{tree}'), 'head_branch': HOSTED_BRANCH,
                'workflow_path': HOSTED_WORKFLOW, 'run_id': int(os.environ['GITHUB_RUN_ID']), 'run_attempt': 1,
                'job_name': job_name, 'job': json.loads((control / 'GITHUB_JOB.json').read_bytes()),
                'configuration': 'Release-Anytype', 'platform': platform_name,
                'release_id': private_release()['id'], 'draft': True,
                'archive_format': 'zip', 'archive_root': '.', 'inputs': packet_assets,
                'raw_output_retention': result.get('private_retention_asset'),
                'native_source_sha': NATIVE_SOURCE, 'native_run_id': NATIVE_RUN,
                'full_sdk_accepted': result['full_sdk_accepted'],
                'release_device_accepted': result['release_device_accepted'],
                'release_simulator_accepted': result['release_simulator_accepted'], 'editor_ui_accepted': False,
                **route_fields(result.get('runner_route'))}
            write(control / 'PACKET.json', packet)
            result['private_packet_asset'] = upload(control / 'PACKET.json', prefix + '-PACKET.json')
        except BaseException as error:
            result.update(status='FAIL_PACKET_MANIFEST', packet_error=str(error), full_sdk_accepted=False)
        write(control / 'FINAL.json', result)
        try:
            upload(control / 'FINAL.json', prefix + '-FINAL.json')
        except BaseException as error:
            result.update(status='FAIL_FINAL_UPLOAD', final_upload_error=str(error), full_sdk_accepted=False)
        print(json.dumps({key: result[key] for key in ('status', 'source_sha', 'run_id', 'platform',
            'full_sdk_accepted', 'release_device_accepted', 'release_simulator_accepted', 'editor_ui_accepted')}), flush=True)
    return 0 if result['status'] == pass_status else 1


if __name__ == '__main__':
    raise SystemExit(main())
