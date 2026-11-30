#!/usr/bin/env python3
"""Run the original complete SDK acceptance with explicit hosted provenance."""
import importlib.util
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import subprocess
import sys
import time
import zipfile

from hosted_private_transport import (REPOSITORY, api, archive_current, asset_present,
    download, private_release, require, restore_native, sha, upload, write)
from hosted_framework_profile import HOSTED_BRANCH, HOSTED_WORKFLOW, git
from hosted_native_sdk_input import NATIVE_SOURCE, NATIVE_TREE, NATIVE_RUN
from HostedSDK.runner_route import observe_runner, route_fields, validate_environment

BASE = 'c8ebfb37bf153e15f02d1d8f6e399e2cb5d8496a'
HEART = 'b18e6733605deb4086ee95aa4cf755404746cf51'
HEART_TREE = '94805c1b5ac644d3ef4e12f554b9326d54286aeb'
HANLIN = '9bcdecfc829d446a773a78b249e894e204b1bcaa'
OBSERVED_DEBUG_DISTRIBUTION_BYTES = 1315033088
OS_MARGIN = 2 * 1024**3


def run(argv, root, control, name, timeout, *, private_access=False, watch_space=False):
    environment = dict(os.environ)
    if not private_access:
        for key in ('GH_TOKEN', 'GITHUB_TOKEN', 'ACTIONS_RUNTIME_TOKEN', 'ACTIONS_ID_TOKEN_REQUEST_TOKEN'):
            environment.pop(key, None)
    command = {'argv': list(map(str, argv)), 'cwd': str(root), 'started_unix': time.time(),
               'timeout_seconds': timeout, 'private_token_available': private_access,
               'returncode': None, 'timed_out': False, 'capacity_refusal': False}
    stdout, stderr = control / (name + '.stdout.log'), control / (name + '.stderr.log')
    process = None
    try:
        with stdout.open('xb') as out, stderr.open('xb') as err:
            process = subprocess.Popen(command['argv'], cwd=root, env=environment, stdout=out, stderr=err)
            deadline, next_capacity = time.monotonic() + timeout, time.monotonic()
            while process.poll() is None:
                if time.monotonic() >= deadline:
                    command['timed_out'] = True
                    raise RuntimeError('Owned SDK command exceeded its deadline: ' + name)
                if watch_space and time.monotonic() >= next_capacity:
                    free = shutil.disk_usage(root).free
                    with (control / 'CAPACITY.jsonl').open('a') as log:
                        log.write(json.dumps({'observed_unix': time.time(), 'phase': name, 'free_bytes': free}) + '\n')
                    if free < OS_MARGIN:
                        command['capacity_refusal'] = True
                        raise RuntimeError('Measured free space reached the owned build OS margin')
                    next_capacity = time.monotonic() + 30
                time.sleep(0.25)
            command['returncode'] = process.returncode
    finally:
        if process is not None and process.poll() is None:
            # The original driver's signal handler drains its own compiler group.
            process.send_signal(signal.SIGTERM)
            try:
                process.wait(timeout=60)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=20)
            command['returncode'] = process.returncode
        command['finished_unix'] = time.time()
        command['stdout_sha256'] = sha(stdout) if stdout.is_file() else None
        command['stderr_sha256'] = sha(stderr) if stderr.is_file() else None
        write(control / (name + '.command.json'), command)
    require(command['returncode'] == 0, 'Actual original SDK command did not pass: ' + name)
    return command


def verify_adapters(root, control):
    manifest = json.loads((root / 'Tools/OriginalEditor/HostedSDK/CONTROL_ADAPTATION.json').read_bytes())
    require(manifest['schema'] == 'otzaria.hosted-sdk-control-adaptation/1'
            and manifest['original_base'] == BASE and manifest['hosted_branch'] == HOSTED_BRANCH
            and manifest['native_product_changes'] is False and manifest['original_validation_removals'] is False,
            'Explicit hosted SDK control adaptation differs')
    for name, entry in manifest['files'].items():
        original = root / entry['original_path']
        adapted = root / name
        require(sha(original) == entry['original_sha256'] and sha(adapted) == entry['adapted_sha256']
                and original.read_bytes() == subprocess.check_output(['git', '-C', str(root), 'show', BASE + ':' + entry['original_path']]),
                'An original framework validation changed outside the explicit new adapter')
        inverse = adapted.read_text()
        for edit in reversed(entry['edits']):
            require(inverse.count(edit['after']) == 1, 'Ambiguous hosted SDK adapter inverse')
            inverse = inverse.replace(edit['after'], edit['before'], 1)
        require(inverse.encode() == original.read_bytes(), 'Original framework adapter inverse differs')
    write(control / 'CONTROL_ADAPTATION.json', {'status': 'EXACT_ORIGINAL_DRIVER_INVERSE_PASS',
        'manifest_sha256': sha(root / 'Tools/OriginalEditor/HostedSDK/CONTROL_ADAPTATION.json'),
        'adapted_files': sorted(manifest['files']), 'native_acceptance_granted': False})


def admit(root, control, *, job_id='original-editor-framework', job_name='original-editor-framework'):
    require(os.environ.get('GITHUB_ACTIONS') == 'true'
            and os.environ.get('GITHUB_REPOSITORY') == REPOSITORY
            and os.environ.get('GITHUB_REF') == 'refs/heads/' + HOSTED_BRANCH
            and os.environ.get('GITHUB_WORKFLOW_REF') == REPOSITORY + '/' + HOSTED_WORKFLOW + '@refs/heads/' + HOSTED_BRANCH
            and os.environ.get('GITHUB_RUN_ATTEMPT') == '1'
            and os.environ.get('GITHUB_JOB') == job_id
            and os.environ.get('GITHUB_SHA') == git(root, 'rev-parse', 'HEAD')
            and git(root, 'branch', '--show-current') == HOSTED_BRANCH
            and platform.system() == 'Darwin' and platform.machine() == 'arm64'
            and not os.environ.get('OTZARIA_LOCAL_EXECUTION'), 'Actual isolated hosted SDK execution required')
    validate_environment(root)
    value = api('repos/' + REPOSITORY + '/actions/runs/' + os.environ['GITHUB_RUN_ID'])
    require(value['head_sha'] == os.environ['GITHUB_SHA'] and value['head_branch'] == HOSTED_BRANCH
            and value['path'] == HOSTED_WORKFLOW and value['event'] == 'push' and value['run_attempt'] == 1,
            'Current hosted SDK GitHub run metadata differs')
    jobs = api('repos/' + REPOSITORY + '/actions/runs/' + os.environ['GITHUB_RUN_ID'] + '/jobs')['jobs']
    selected = [job for job in jobs if job['name'] == job_name]
    require(len(selected) == 1 and selected[0]['run_id'] == int(os.environ['GITHUB_RUN_ID'])
            and selected[0]['status'] == 'in_progress',
            'Current SDK job must use the actual existing hosted Apple runner')
    runner_route = observe_runner(root, selected[0], job_name=job_name,
        repository_id=value.get('repository', {}).get('id'))
    write(control / 'GITHUB_RUN.json', value)
    write(control / 'GITHUB_JOB.json', selected[0])
    free = shutil.disk_usage(root).free
    require(free > OBSERVED_DEBUG_DISTRIBUTION_BYTES + OS_MARGIN,
            'Actual free space cannot fit even the measured historical distribution and OS margin')
    write(control / 'CAPACITY_ADMISSION.json', {'observed_free_bytes': free,
        'historical_debug_distribution_allocated_bytes': OBSERVED_DEBUG_DISTRIBUTION_BYTES,
        'historical_distribution_source': '75a98ba98d6455eefc2c98113fa744b0f3c2e7bf',
        'historical_distribution_is_peak_build_bound': False, 'peak_compilation_bytes_known': False,
        'owned_command_space_monitor_interval_seconds': 30, 'os_margin_bytes': OS_MARGIN})
    verify_adapters(root, control)
    baseline = root / 'build/reviewed-sdk-base'
    require(not baseline.exists(), 'SDK baseline must be a fresh isolated original checkout')
    run(['git', '-C', str(root), 'worktree', 'add', '--detach', str(baseline), BASE],
        root, control, 'original-source-baseline', 180)
    os.environ['OTZARIA_REVIEWED_SDK_BASELINE'] = str(baseline)
    return selected[0], runner_route


def prepare_native(root, control):
    manifest_path = root / 'Tools/OriginalEditor/HostedSDK/native-producer.json'
    manifest = json.loads(manifest_path.read_bytes())
    require(manifest['schema'] == 'otzaria.reviewed-private-native-producer/1'
            and manifest['source_sha'] == NATIVE_SOURCE and manifest['source_tree'] == NATIVE_TREE
            and manifest['run_id'] == NATIVE_RUN and manifest['run_attempt'] == 1
            and manifest['reviewed_status'] == 'PASS_NATIVE_ABI_COMPLETE_PRIVATE_RETENTION'
            and manifest['full_sdk_accepted'] is False and manifest['editor_ui_accepted'] is False,
            'The exact completed native producer must be pinned before dispatching the SDK')
    actual = api('repos/' + REPOSITORY + '/actions/runs/' + NATIVE_RUN)
    require(actual['head_sha'] == NATIVE_SOURCE and actual['run_attempt'] == 1
            and actual['head_branch'] == 'codex/otzaria-wave1-hosted-abi-retention-20261129'
            and actual['path'] == '.github/workflows/otzaria-current-native-abi.yml'
            and actual['status'] == 'completed' and actual['conclusion'] == 'success',
            'Actual pinned native GitHub execution did not finish successfully')
    write(control / 'NATIVE_GITHUB_RUN.json', actual)
    native = root.parent
    require(native == Path(os.environ['GITHUB_WORKSPACE']).resolve()
            and root.name == 'candidate' and not (native / '.git').exists(),
            'Original native absolute root and separate SDK checkout layout differ')
    run(['git', 'init', '-q', str(native)], root, control, 'native-source-init', 30)
    run(['git', '-C', str(native), 'fetch', '--depth=3', 'https://github.com/' + REPOSITORY + '.git', NATIVE_SOURCE],
        root, control, 'native-source-fetch', 300)
    run(['git', '-C', str(native), 'checkout', '-q', '--detach', NATIVE_SOURCE],
        root, control, 'native-source-checkout', 180)
    native_control = native / 'build/hosted-controller'
    native_control.mkdir(parents=True)
    final = download(manifest['final'], native_control / 'PINNED_FINAL.json')
    retention_file = download(manifest['retention'], native_control / 'PINNED_RETENTION.json')
    terminal = json.loads(final.read_bytes())
    retention = json.loads(retention_file.read_bytes())
    require(terminal['status'] == 'PASS_NATIVE_ABI' and terminal['native_result_sha256'] == manifest['native_result_sha256']
            and terminal['private_retention_asset'] == manifest['retention']
            and retention['parts'] == manifest['parts'] and retention['index_sha256'] == manifest['index_sha256'],
            'Pinned private native final/retention/parts binding differs')
    from HostedSDK.xcode_toolchain_mapping import for_current_route
    physical_reads = for_current_route(root, retention, control)
    restored = restore_native(retention, native, root, control, physical_reads=physical_reads)
    write(control / 'NATIVE_RESTORE.json', restored)
    heart = native / 'build/hosted-heart'
    require(not (heart / '.git').exists(), 'Private native source must not import Git configuration')
    run(['git', 'init', '-q', str(heart)], root, control, 'heart-source-init', 30)
    with (native_control / 'inputs/native-objects.pack').open('rb') as source:
        subprocess.run(['git', '-C', str(heart), 'index-pack', '--stdin'], stdin=source,
                       stdout=subprocess.DEVNULL, check=True, timeout=120)
    (heart / '.git/shallow').write_text(HEART + '\n')
    run(['git', '-C', str(heart), 'checkout', '-q', '--force', '--detach', HEART],
        root, control, 'heart-source-checkout', 120)
    require(git(heart, 'rev-parse', 'HEAD^{tree}') == HEART_TREE
            and not git(heart, 'diff', '--name-only', 'HEAD'), 'Exact original private Heart source restoration differs')
    lib = root / 'Dependencies/Middleware/Lib.xcframework'
    require(not lib.exists(), 'SDK cannot reuse an unqualified existing Lib directory')
    shutil.copytree(native / 'Dependencies/Middleware/Lib.xcframework', lib)
    receipt = control / 'NATIVE_DONOR_INPUT.json'
    write(receipt, {'schema': 'otzaria.hosted-original-native-sdk-adoption/1',
        'consumer_source_sha': os.environ['GITHUB_SHA'], 'native_source_sha': NATIVE_SOURCE,
        'native_run_id': NATIVE_RUN, 'native_root': str(native),
        'native_manifest_sha256': sha(manifest_path), 'native_receipts_modified': False,
        'native_builds_replayed': 0, 'full_sdk_accepted': False, 'editor_ui_accepted': False})
    return receipt


def prepare_hanlin(root, control):
    source = root / 'build/hanlin-source'
    require(not source.exists(), 'Canonical Hanlin source must be fresh')
    run(['git', 'init', '-q', str(source)], root, control, 'hanlin-init', 30)
    run(['git', '-C', str(source), 'fetch', '--depth=1', 'https://github.com/davidpovarsky/hanlin-ai.git', HANLIN],
        root, control, 'hanlin-fetch', 300)
    run(['git', '-C', str(source), 'checkout', '-q', '--detach', HANLIN], root, control, 'hanlin-checkout', 180)
    run([sys.executable, str(root / 'Tools/Hanlin/prepare_sdk.py'), '--source', str(source)],
        root, control, 'prepare-original-hanlin', 180)
    run([sys.executable, str(root / 'Tools/Hanlin/prepare_sdk.py'), '--check'],
        root, control, 'verify-original-hanlin', 180)


def retained_files(*folders):
    return [path for folder in folders for path in folder.rglob('*') if path.is_file() and not path.is_symlink()]


def retain_distribution_packet(root, control, evidence, work, prefix, result):
    """Retain a directly consumable exact ZIP and its original raw prerequisites."""
    distribution = work / 'distribution'
    assets, errors = {}, []
    if distribution.is_dir():
        archive_path = control / 'framework.zip'
        try:
            with zipfile.ZipFile(archive_path, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
                for path in sorted(distribution.rglob('*')):
                    require(path.resolve() == path and not path.is_symlink(), 'Distribution ZIP refuses an aliased member')
                    archive.write(path, path.relative_to(distribution).as_posix())
            assets['framework_archive'] = upload(archive_path, prefix + '-framework.zip')
        except BaseException as error:
            errors.append({'input': 'framework_archive', 'error': str(error)})
    for name, path in (
        ('framework_distribution', evidence / 'framework-distribution.json'),
        ('qualification', distribution / 'QUALIFICATION.json'),
        ('original_source', distribution / 'SourceProvenance/OriginalSource.json'),
        ('hanlin_source', evidence / 'original-hanlin-snapshot.json'),
        ('source_before', evidence / 'source-before.json'),
        ('source_after', evidence / 'source-after.json'),
        ('public_host_contract', root / 'Tools/OriginalEditor/public_host_contract.json')):
        if path.is_file() and not path.is_symlink():
            try:
                assets[name] = upload(path, prefix + '-' + name + '.json')
            except BaseException as error:
                errors.append({'input': name, 'error': str(error)})
    return assets, errors


def main():
    root = Path(__file__).resolve().parents[2]
    control, evidence, work = (root / 'build' / name for name in
                              ('hosted-sdk-controller', 'hosted-sdk-evidence', 'hosted-sdk-work'))
    require(not any(path.exists() for path in (control, evidence, work)), 'SDK controller refuses stale mutable outputs')
    control.mkdir(parents=True)
    result = {'schema': 'otzaria.hosted-original-sdk-controller/1', 'status': 'FAIL', 'phase': 'ADMISSION',
        'source_sha': os.environ.get('GITHUB_SHA'), 'run_id': os.environ.get('GITHUB_RUN_ID'),
        'run_attempt': 1, 'started_unix': time.time(), 'native_tests_replayed': 0,
        'configuration': 'Debug-Anytype', 'platform': 'iphonesimulator',
        'full_sdk_accepted': False, 'release_device_accepted': False, 'editor_ui_accepted': False}
    macro = evidence / 'macro-trust'
    try:
        job, runner_route = admit(root, control)
        result.update(route_fields(runner_route))
        run([sys.executable, str(root / 'Tools/OriginalEditor/HostedSDK/test_private_transport.py'),
             '--evidence', str(control / 'PRIVATE_TRANSPORT_GUARD_FIXTURES.json')],
            root, control, 'private-transport-guard-fixtures', 120)
        run([sys.executable, str(root / 'Tools/OriginalEditor/HostedSDK/test_current_release_surface.py'),
             '--root', str(root), '--evidence', str(control / 'CURRENT_RELEASE_SURFACE_GUARD_FIXTURES.json')],
            root, control, 'current-release-surface-guard-fixtures', 120)
        run([sys.executable, str(root / 'Tools/OriginalEditor/HostedSDK/test_pasteboard_compiler_source.py')],
            root, control, 'pasteboard-source-guard-fixtures', 120)
        run([sys.executable, str(root / 'Tools/OriginalEditor/HostedSDK/verify_pasteboard_apple_options.py'),
             '--root', str(root), '--evidence', str(control / 'pasteboard-apple-options')],
            root, control, 'actual-pasteboard-read-options-apple-control', 300)
        driver = root / 'Tools/OriginalEditor/run_hosted_framework_acceptance.py'
        common = [sys.executable, str(driver), '--root', str(root), '--evidence', str(evidence), '--work', str(work)]
        run(common + ['--source-only'], root, control, 'original-source-admission', 300)
        result['phase'] = 'ACTUAL_PINNED_DEVICE_EXPORT_PREFLIGHT'
        write(control / 'RESULT.json', result)
        prepare_hanlin(root, control)
        from hosted_device_export_preflight import run_preflight as device_export_preflight
        result['device_export_preflight'] = device_export_preflight(root, control, run,
            fixture_sha256='99f625fb398b0dd046fbafa6d9e74f89081a92fdbc81ecd3b4078da0e40fd791')
        result['phase'] = 'ACTUAL_PINNED_PYTHON_DEVICE_EXPORT_PREFLIGHT'
        write(control / 'RESULT.json', result)
        from hosted_python_device_preflight import run_preflight as python_device_export_preflight
        result['python_device_export_preflight'] = python_device_export_preflight(root, control, run,
            fixture_sha256='1d157fb343835623bb84a381aa946389cc7b0ca1014923bdd5973d7fc4190585')
        result['phase'] = 'EXACT_NATIVE_DONOR_RESTORE'
        write(control / 'RESULT.json', result)
        native = prepare_native(root, control)
        run([sys.executable, str(root / 'Tools/PinkhaSimulatorGate/preflight.py'), '--evidence', str(evidence / 'preflight')],
            root, control, 'actual-original-simulator-preflight', 180)
        run([sys.executable, str(root / 'Tools/OriginalEditor/hosted_prepare_reviewed_macro.py'),
             '--root', str(root), '--evidence', str(macro)], root, control, 'original-reviewed-macro', 180, private_access=True)
        result['phase'] = 'ORIGINAL_FULL_FRAMEWORK_AND_EXTERNAL_CONSUMER'
        write(control / 'RESULT.json', result)
        print('Exact native donor and SDK414 source admitted; starting original full framework acceptance.', flush=True)
        run(common + ['--import-abi-receipt', str(native), '--import-abi-sha256', sha(native)],
            root, control, 'original-framework-acceptance', 7800, watch_space=True)
        run([sys.executable, str(root / 'Tools/OriginalEditor/HostedSDK/verify_hosted_framework_ownership.py'),
             '--root', str(root), '--evidence', str(evidence), '--work', str(work)],
            root, control, 'original-shared-runtime-ownership', 600, watch_space=True)
        qualification = json.loads((work / 'distribution/QUALIFICATION.json').read_bytes())
        require(qualification['status'] == 'ACTUAL_ORIGINAL_FRAMEWORK_EXTERNAL_IMPORT_LINK_RESOURCES_PASS'
                and qualification['phase'] == 'COMPLETE' and qualification['source_sha'] == os.environ['GITHUB_SHA']
                and qualification['shared_runtime_ownership']['status'] == 'PASS_OBSERVED_SINGLE_SHARED_IMPLEMENTATIONS'
                and {v['language'] for v in qualification['verified_runtime_observations']} == {'en', 'he'}
                and len(qualification['verified_runtime_observations']) == 2,
                'Original full SDK qualification is incomplete')
        result.update(status='PASS_ORIGINAL_DEBUG_SDK', phase='COMPLETE', full_sdk_accepted=True,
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
        prefix = 'original-sdk-debug-' + os.environ['GITHUB_RUN_ID'] + '-' + os.environ['GITHUB_SHA'][:12]
        # Terminal receipts are durable before any archive inventory/qualification parsing.
        terminal = []
        for name, path in (('controller-RESULT.json', control / 'RESULT.json'),
                           ('execution.json', evidence / 'execution.json'),
                           ('QUALIFICATION.json', work / 'distribution/QUALIFICATION.json')):
            if path.is_file():
                try:
                    terminal.append(upload(path, prefix + '-terminal-' + name))
                except BaseException as error:
                    result.setdefault('terminal_upload_errors', []).append({'name': name, 'error': str(error)})
        result['terminal_assets'] = terminal
        packet_assets, packet_errors = retain_distribution_packet(root, control, evidence, work, prefix, result)
        result['distribution_packet_assets'] = packet_assets
        if packet_errors:
            result.update(status='FAIL_PACKET_RETENTION', full_sdk_accepted=False, packet_retention_errors=packet_errors)
        try:
            # Even a failed original compiler retains its real products without acceptance.
            folders = [control, evidence, work / 'distribution', work / 'retained-consumer']
            if not (work / 'distribution').exists():
                folders.append(work / 'producer-derived/Build/Products')
            files = [path for path in retained_files(*folders) if path != control / 'framework.zip']
            transport = archive_current(control, files, prefix,
                'ACTUAL_ORIGINAL_DEBUG_SDK_OUTPUTS_WITH_SEPARATE_QUALIFICATION')
            write(control / 'RETENTION.json', transport)
            result['private_retention_asset'] = upload(control / 'RETENTION.json', prefix + '-RETENTION.json')
        except BaseException as error:
            result.update(status='FAIL_PRIVATE_RETENTION', retention_error=str(error), full_sdk_accepted=False)
        try:
            required = {'framework_archive', 'framework_distribution', 'qualification', 'original_source',
                        'hanlin_source', 'source_before', 'source_after', 'public_host_contract'}
            require(result['status'] != 'PASS_ORIGINAL_DEBUG_SDK' or set(packet_assets) == required,
                    'A qualified SDK packet lacks an original admission input')
            packet = {'schema': 'otzaria.private-qualified-original-sdk/1', 'status': result['status'],
                'scope': 'DEBUG_SIMULATOR_ORIGINAL_FRAMEWORK_PREREQUISITES_ONLY',
                'producer_kind': 'github-actions', 'artifact_kind': 'private-release-asset',
                'repository': REPOSITORY, 'source_sha': os.environ['GITHUB_SHA'],
                'source_tree': git(root, 'rev-parse', 'HEAD^{tree}'), 'head_branch': HOSTED_BRANCH,
                'workflow_path': HOSTED_WORKFLOW, 'run_id': int(os.environ['GITHUB_RUN_ID']),
                'run_attempt': 1, 'job_name': 'original-editor-framework',
                'configuration': 'Debug-Anytype', 'platform': 'iphonesimulator',
                'job': json.loads((control / 'GITHUB_JOB.json').read_bytes()),
                'release_id': private_release()['id'], 'draft': True,
                'archive_format': 'zip', 'archive_root': '.', 'inputs': packet_assets,
                'raw_output_retention': result.get('private_retention_asset'),
                'native_source_sha': NATIVE_SOURCE, 'native_run_id': NATIVE_RUN,
                'full_sdk_accepted': result['full_sdk_accepted'],
                'release_device_accepted': False, 'editor_ui_accepted': False,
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
        if result['status'] == 'PASS_ORIGINAL_DEBUG_SDK':
            # These immutable private metadata values admit dependent jobs only
            # after this actual Debug job has itself completed successfully.
            packet_asset = result['private_packet_asset']
            require(os.environ.get('GITHUB_OUTPUT'), 'Missing actual SDK step output file')
            with Path(os.environ['GITHUB_OUTPUT']).open('a') as output:
                output.write('packet_asset_id=' + str(packet_asset['id']) + '\n')
                output.write('packet_sha256=' + packet_asset['digest'].removeprefix('sha256:') + '\n')
        print(json.dumps({key: result[key] for key in ('status', 'source_sha', 'run_id', 'full_sdk_accepted', 'editor_ui_accepted')}), flush=True)
    return 0 if result['status'] == 'PASS_ORIGINAL_DEBUG_SDK' else 1


if __name__ == '__main__':
    raise SystemExit(main())
