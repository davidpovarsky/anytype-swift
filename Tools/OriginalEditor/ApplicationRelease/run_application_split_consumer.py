#!/usr/bin/env python3
"""Build the genuine original framework and execute a separate binary consumer.

Only a real Xcode27/OS27 execution can produce the final PASS. The exported Host
and Debug Simulator SPI must compile and pass the full public-surface gate. This
driver does not mount a document, create an account, or claim editor UI tests.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import shutil
import shlex
import signal
import subprocess
import sys
import time
import uuid

from application_clang_product_closure import export_clang_declarations
from application_hanlin_clang import retain_actual_clang_inputs
from application_framework_profile import BRANCH, TARGET, blob, git, read_manifest, sha256, source_observation
from application_framework_products import consumer_project, export_products, inventory, original_oracles, verify_observation, verify_public_surface
from amplitude_simulator_signing import prepare_amplitude_simulator_export
from application_native_simulator_signing import (NAMES as NATIVE_SIMULATOR_NAMES,
                                              prepare_native_simulator_export)
from anycrypto_simulator_signing import (NAME as ANYCRYPTO_NAME, EXECUTABLE as ANYCRYPTO_EXECUTABLE,
                                        diagnose_generated_package_exports, prepare_anycrypto_simulator_export)
from hosted_package_simulator_signing import (PROFILES as OBSERVED_PACKAGE_PROFILES,
                                               prepare_observed_package_simulator_export)
from application_additional_native_seals import (NAMES as ADDITIONAL_NATIVE_NAMES,
    prepare_native_simulator_export as prepare_additional_native_export)
from pbx_source import require
from framework_install_names import verify_framework_install_name, verify_consumer_install_name
from application_consumer_failure_capture import prepare_launch_capture, combine_launch_help, read_regular
from application_framework_consumer_retention import retain_built_consumer
from application_local_execution import current_identity


def write(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def command(arguments, cwd, evidence, name, timeout):
    evidence = Path(evidence)
    result = {'command': [str(value) for value in arguments], 'cwd': str(cwd),
              'started_at': timestamp(), 'timeout_seconds': timeout, 'returncode': None, 'timed_out': False}
    stdout, stderr = evidence / (name + '.stdout.log'), evidence / (name + '.stderr.log')
    process = None
    try:
        with stdout.open('xb') as output, stderr.open('xb') as error:
            process = subprocess.Popen(arguments, cwd=cwd, stdout=output, stderr=error, start_new_session=True)
            try:
                result['returncode'] = process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                result['timed_out'] = True
                raise
    except BaseException:
        if process is not None and process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=10)
        if process is not None:
            result['returncode'] = process.returncode
        raise
    finally:
        result['finished_at'] = timestamp()
        result['stdout_sha256'] = sha256(stdout) if stdout.exists() else None
        result['stderr_sha256'] = sha256(stderr) if stderr.exists() else None
        write(evidence / (name + '.command.json'), result)
    require(result['returncode'] == 0, 'Actual command failed: ' + name)
    return stdout.read_text(errors='replace')


def symbolgraph_import_context(root, derived, products, sdk_path, evidence):
    """Reuse this build's actual import context without filtering its public API.

    The standalone extractor imports modules implicitly. Xcode's explicit Swift
    module cache is a different input from its Clang scanner/implicit cache;
    carry the latter using the extractor's supported module-cache option.
    """
    root, derived, products, evidence = map(Path, (root, derived, products, evidence))
    log = evidence / 'framework-build.stdout.log'
    build = json.loads((evidence / 'framework-build.command.json').read_text())
    require(build.get('returncode') == 0 and build.get('timed_out') is False
            and build.get('cwd') == str(root)
            and build.get('stdout_sha256') == sha256(log),
            'Symbol graph import context is not from the successful original build')
    candidates = []
    with log.open() as stream:
        for line in stream:
            if 'builtin-SwiftDriver --' not in line:
                continue
            arguments = shlex.split(line.strip())
            if '-module-name' in arguments and arguments[arguments.index('-module-name') + 1] == TARGET:
                candidates.append((line.rstrip('\n'), arguments))
    require(len(candidates) == 1, 'Missing or ambiguous original target compiler import context')
    line, arguments = candidates[0]

    def values(option):
        indices = [index for index, value in enumerate(arguments) if value == option]
        require(all(index + 1 < len(arguments) for index in indices), 'Missing compiler option value: ' + option)
        return [arguments[index + 1] for index in indices]

    require(values('-module-name') == [TARGET]
            and values('-target') == ['arm64-apple-ios27.0-simulator']
            and values('-sdk') == [str(sdk_path)]
            and values('-swift-version') == ['5'],
            'Original compiler target, SDK or language mode differs')
    implicit_cache = str(derived / 'ModuleCache.noindex')
    require(values('-clang-scanner-module-cache-path') == [implicit_cache]
            and implicit_cache in values('-module-cache-path'),
            'Original Clang scanner cache is not the owned producer cache')
    # Keep the driver's existing import paths and order. Append every additional
    # search path and each original Clang import argument, including module maps,
    # header maps and the SDK stat/VFS caches. Do not guess dependency paths.
    seen = {'-F': {str(products), str(products / 'PackageFrameworks')},
            '-I': {str(products), str(products / 'Modules')}}
    extra = []
    for option in ['-F', '-I']:
        for value in values(option):
            if value not in seen[option]:
                extra.extend([option, value])
                seen[option].add(value)
    clang_arguments = values('-Xcc')
    for value in clang_arguments:
        extra.extend(['-Xcc', value])
    result = ['-module-cache-path', implicit_cache, '-swift-version', '5', '-v', *extra]
    write(evidence / 'symbolgraph-import-context.json', {
        'source_build_stdout_sha256': sha256(log),
        'source_compiler_line_sha256': hashlib.sha256(line.encode()).hexdigest(),
        'source_compiler_arguments': arguments,
        'original_explicit_and_implicit_module_cache_options': values('-module-cache-path'),
        'extractor_cache_role': 'ORIGINAL_CLANG_SCANNER_IMPLICIT_CACHE',
        'original_clang_import_arguments': clang_arguments,
        'extractor_additional_arguments': result,
        'public_symbol_filtering_added': False,
        'status': 'ACTUAL_BUILD_IMPORT_CONTEXT_BOUND_EXTRACTION_NOT_YET_PASSED'})
    return result


def source_file_proof(root, derived, before, evidence):
    paths = [p for p in Path(derived).rglob('*.SwiftFileList') if TARGET + '.build' in p.parts]
    require(paths, 'Actual original framework compiler input lists are absent')
    expected = {(root / path).resolve() for path in before['source_files']
                if path != 'Anytype/Sources/ApplicationLayer/AppScene.swift'}
    expected.add(root / 'Anytype/Resources/AssetConstants.swift')
    expected.update(root / path for path in before['framework_facade_sources'])
    observed = set()
    retained = []
    for number, path in enumerate(sorted(paths)):
        raw = path.read_bytes()
        destination = evidence / ('framework-inputs-' + str(number) + '.SwiftFileList.txt')
        destination.write_bytes(raw)
        for line in raw.decode().splitlines():
            values = shlex.split(line)
            require(len(values) == 1, 'Malformed actual Swift source input')
            observed.add(Path(values[0]).resolve())
        retained.append({'path': str(path), 'evidence_path': destination.name,
                         'sha256': sha256(path), 'bytes': len(raw)})
    actual_original = {path for path in observed if path.is_relative_to(root)
                       and not path.is_relative_to(derived)}
    require(actual_original == expected, 'Actual framework source list is not the complete original source closure')
    require(all(path.is_relative_to(derived) for path in observed - expected),
            'Unexpected external Swift source compiled into the framework')
    require(not any(path.name == 'AppScene.swift' or 'AnytypeTests' in path.parts for path in observed),
            'An app entrypoint/test source was compiled into the framework')
    generated = []
    for path in sorted(Path(derived).rglob('resource_bundle_accessor.swift')):
        if any(name + '.build' in path.parts for name in ['Assets', 'Loc', 'DesignKit']):
            raw = path.read_bytes()
            name = next(name for name in ['Assets', 'Loc', 'DesignKit'] if name + '.build' in path.parts)
            require(name not in [row['module'] for row in generated], 'Ambiguous generated resource accessor')
            destination = evidence / ('original-generated-' + name + '-resource-accessor.swift.txt')
            destination.write_bytes(raw)
            generated.append({'module': name, 'path': str(path), 'evidence_path': destination.name,
                              'sha256': sha256(path), 'bytes': len(raw)})
    require({row['module'] for row in generated} == {'Assets', 'Loc', 'DesignKit'},
            'Original generated package bundle accessors are missing')
    value = {'complete_original_swift_input_count': len(expected), 'generated_swift_input_count': len(observed - expected),
             'lists': retained, 'generated_bundle_accessors': generated,
             'source_is_original': True, 'app_or_test_binary_repackaged': False}
    write(evidence / 'actual-framework-source-inputs.json', value)
    return value


def dependency_proof(root, derived, profile, evidence):
    pins = json.loads((root / profile['package_resolved_path']).read_text())['pins']
    expected = {row['identity'].lower(): row['state']['revision'] for row in pins}
    workspace = json.loads((derived / 'SourcePackages/workspace-state.json').read_text())
    actual = {}
    for dependency in workspace['object']['dependencies']:
        reference = dependency['packageRef']
        identity = reference['identity'].lower()
        state = dependency['state']
        if state.get('name') in {'local', 'fileSystem'}:
            location = Path(reference.get('location', '')).resolve()
            require(location.is_relative_to(root / 'Modules') or location.is_relative_to(root / 'Dependencies/Hanlin')
                    or location == root / 'Tools/OriginalEditor/SharedRuntime',
                    'Unreviewed local package source')
            continue
        require(identity in expected and identity not in actual, 'Unpinned or repeated dependency checkout')
        revision = state.get('checkoutState', {}).get('revision')
        require(revision == expected[identity], 'Resolved dependency changed: ' + identity)
        checkout = derived / 'SourcePackages/checkouts' / dependency['subpath']
        require(checkout.resolve().is_relative_to((derived / 'SourcePackages/checkouts').resolve()), 'Dependency checkout escapes cache')
        require(git(checkout, 'rev-parse', 'HEAD') == revision, 'Actual dependency Git HEAD differs: ' + identity)
        require(not git(checkout, 'diff', '--name-only', 'HEAD'), 'Actual dependency source was modified: ' + identity)
        # Generated compiler/accessor outputs belong to owned DerivedData, not
        # immutable source checkouts. Include Git-ignored additions: SwiftPM can
        # still compile them or copy them as resources. Do not clean either.
        untracked = [path for path in git(checkout, 'ls-files', '--others', '-z').split('\0') if path]
        require(not untracked, 'Untracked dependency inputs: ' + identity + ': ' + repr(untracked[:8]))
        actual[identity] = revision
    require({'torahinspectorkit', 'swift-ai-sdk'} <= set(actual), 'Canonical inspector/Hanlin dependency checkout missing')
    receipt = {'original_pin_count': len(expected), 'actual_checkout_revisions': actual,
               'locked_but_not_materialized': sorted(set(expected) - set(actual)),
               'all_checkout_files_tracked': True}
    write(evidence / 'dependency-checkouts.json', receipt)
    return receipt


def execute(args, receipt):
    root, evidence, work = args.root.resolve(), args.evidence.resolve(), args.work.resolve()
    from application_split_admission import prepare_consumer, retain_split_consumer, consumer_end
    context = prepare_consumer(args, receipt, command)
    before, profile = context['source'], context['profile']
    preflight, oracle = context['preflight'], context['oracle']
    exported = context['exported']
    exported_proof = context['handoff']['original_distribution']
    dynamic, clang_identity = context['handoff']['dynamic_frameworks'], context['handoff']['clang_identity']
    udid = preflight['selected']['ipad']['udid']
    destination = 'platform=iOS Simulator,id=' + udid
    derived = Path(context['contract']['compiler']['work']) / 'producer-derived'
    consumer = work / 'external-consumer'
    project = consumer_project(consumer, exported, root / 'Tools/OriginalEditor/Consumer/ConsumerApp.swift',
                               dynamic, clang_identity)
    write(evidence / 'consumer-source-inputs.json', inventory(consumer))
    receipt['phase'] = 'EXTERNAL_BINARY_CONSUMER_BUILD'
    write(evidence / 'execution.json', receipt)
    consumer_derived = work / 'consumer-derived'
    command(['xcodebuild', 'build', '-project', str(project), '-scheme', 'OriginalEditorConsumer',
             '-configuration', 'Debug', '-destination', destination, '-derivedDataPath', str(consumer_derived),
             '-resultBundlePath', str(evidence / 'consumer-build.xcresult'), 'ONLY_ACTIVE_ARCH=YES', 'ARCHS=arm64'],
            consumer, evidence, 'external-consumer-build', 600)
    require(not derived.exists() and inventory(exported) == exported_proof['files'], 'External build modified/recreated its producer inputs')
    app = consumer_derived / 'Build/Products/Debug-iphonesimulator/OriginalEditorConsumer.app'
    require(app.is_dir(), 'Actual external consumer app is missing')
    command(['codesign', '--verify', '--strict', str(app)], root, evidence, 'external-consumer-signature', 30)
    for name in dynamic:
        require(inventory(app / 'Frameworks' / name) == inventory(exported / 'Frameworks' / name),
                'The actual consumer did not embed the exact exported framework: ' + name)
    command(['otool', '-l', str(app / 'OriginalEditorConsumer')], root, evidence, 'consumer-main-load-commands', 30)
    if (app / 'OriginalEditorConsumer.debug.dylib').exists():
        command(['otool', '-l', str(app / 'OriginalEditorConsumer.debug.dylib')], root, evidence,
                'consumer-debug-load-commands', 30)
    receipt['actual_consumer_install_names'] = verify_consumer_install_name(app)
    write(evidence / 'consumer-install-names.json', receipt['actual_consumer_install_names'])
    receipt['external_consumer_build'] = 'PASS'
    receipt['public_host_api'] = 'EXPOSED_COMPILED_NATIVE_EDITOR_NOT_RUN'
    receipt['compiled_consumer_api_probe_sha256'] = sha256(root / 'Tools/OriginalEditor/Consumer/ConsumerApp.swift')
    receipt['phase'] = 'RETAIN_SIGNED_CONSUMER'
    write(evidence / 'execution.json', receipt)
    receipt['retained_signed_consumer'] = retain_split_consumer(app, root, evidence, work, context)
    write(evidence / 'retained-consumer.json', receipt['retained_signed_consumer'])
    receipt['phase'] = 'ACTUAL_EXTERNAL_RESOURCE_RUNTIME'
    receipt['verified_runtime_observations'] = []
    write(evidence / 'execution.json', receipt)
    bundle_id = 'org.otzaria.acceptance.original-editor'
    from hosted_consumer_install import boot_owned_consumer_simulator, install_signed_consumer
    boot_owned_consumer_simulator(root, evidence, udid, command,
                                  status_label='boot-status')
    install_signed_consumer(root, evidence, app, udid, command)
    container_kind = 'app'
    try:
        installed = command(['xcrun', 'simctl', 'get_app_container', udid, bundle_id, 'app'], root, evidence, 'actual-consumer-app-container', 30).strip()
        container_kind = 'data'
        data = Path(command(['xcrun', 'simctl', 'get_app_container', udid, bundle_id, 'data'], root, evidence, 'actual-consumer-data-container', 30).strip())
    except InterruptedError:
        raise
    except Exception:
        try:
            from HostedSDK.consumer_container_diagnostics import capture_container_failure
            capture_container_failure(root, evidence, preflight, udid, bundle_id,
                                      container_kind, command)
        except BaseException as diagnostic_error:
            receipt['consumer_container_diagnostics_error'] = {
                'type': type(diagnostic_error).__name__, 'message': str(diagnostic_error)}
        raise
    require(Path(installed).is_dir() and data.is_dir() and udid in Path(installed).parts and udid in data.parts,
            'Actual consumer containers are not in the owned simulator')
    launch_stdout = command(['xcrun', 'simctl', 'help', 'launch'], root, evidence, 'actual-simctl-launch-help', 15)
    launch_stderr, _ = read_regular(evidence / 'actual-simctl-launch-help.stderr.log', 65536)
    launch_help = combine_launch_help(launch_stdout, launch_stderr.decode(errors='replace'))
    for language in ['en', 'he']:
        nonce = str(uuid.uuid4()).upper()
        name = 'consumer-' + language
        output = data / 'Documents' / ('original-editor-' + nonce + '.json')
        require(not output.exists(), 'Stale consumer result')
        original_launch = ['xcrun', 'simctl', 'launch', '--terminate-running-process', udid, bundle_id,
                           '--original-editor-nonce', nonce, '-AppleLanguages', '(' + language + ')',
                           '-AppleLocale', 'he_IL' if language == 'he' else 'en_US']
        launch, capture_request = prepare_launch_capture(evidence, preflight, installed, original_launch, language, launch_help)
        try:
            command(launch, root, evidence, name + '-launch', 30)
            deadline = time.monotonic() + 20
            while not output.exists() and time.monotonic() < deadline:
                time.sleep(0.1)
            require(output.is_file() and not output.is_symlink() and 0 < output.stat().st_size <= 65_536,
                    'No bounded actual external consumer result: ' + language)
            raw = output.read_bytes()
            (evidence / (name + '-observation.json')).write_bytes(raw)
            value = verify_observation(json.loads(raw), nonce, language, installed, oracle)
            require(not derived.exists(), 'Producer fallback was recreated before runtime')
            receipt['verified_runtime_observations'].append(value)
            write(evidence / 'execution.json', receipt)
        except BaseException:
            try:
                command([sys.executable, str(args.control_root / 'Tools/OriginalEditor/ApplicationRelease/application_consumer_failure_capture.py'),
                         '--capture-failure', str(capture_request)], root, evidence, name + '-failure-capture', 15)
            except BaseException as diagnostic_error:
                try:
                    write(evidence / (name + '-failure-capture-error.json'),
                          {'error_type': type(diagnostic_error).__name__, 'error': str(diagnostic_error),
                           'primary_launch_or_observation_error_preserved': True})
                except BaseException:
                    # Unavailable diagnostic storage cannot replace the primary failure.
                    pass
            raise
        command(['xcrun', 'simctl', 'terminate', udid, bundle_id], root, evidence, name + '-terminate', 30)
    require(len(receipt['verified_runtime_observations']) == 2, 'Incomplete actual resource-language execution')
    consumer_end(args, context, receipt)


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ['root', 'evidence', 'work', 'control-root', 'archive', 'transport']:
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--transport-sha256', required=True)
    parser.add_argument('--handoff-sha256', required=True)
    parser.set_defaults(source_only=False)
    args = parser.parse_args()
    args.evidence.mkdir(parents=True, exist_ok=False)
    receipt = {'schema': 1, 'status': 'FAIL', 'phase': 'SOURCE_ADMISSION', 'started_at': timestamp(),
               'original_framework_build': 'NOT_RUN', 'external_consumer_build': 'NOT_RUN',
               'native_editor_ui_tests': 0, 'verified_runtime_observations': []}
    def interrupt(signum, frame):
        raise InterruptedError('CI signal ' + str(signum))
    signal.signal(signal.SIGTERM, interrupt)
    signal.signal(signal.SIGINT, interrupt)
    try:
        execute(args, receipt)
    except BaseException as error:
        receipt.update(status='FAIL', error_type=type(error).__name__, error=str(error))
    finally:
        from application_split_admission import cleanup_consumer, seal_consumer_return
        try:
            cleanup_consumer(args, receipt)
        except BaseException as error:
            receipt.update(status='FAIL', cleanup_error_type=type(error).__name__, cleanup_error=str(error))
        receipt['finished_at'] = timestamp()
        write(args.evidence / 'execution.json', receipt)
        if receipt['status'] == 'CONSUMER_RUNTIME_PASS_COMPILER_FINALIZATION_REQUIRED':
            try:
                seal_consumer_return(args, receipt)
            except BaseException as error:
                receipt.update(status='FAIL', return_error_type=type(error).__name__, return_error=str(error))
                write(args.evidence / 'execution.json', receipt)
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0 if receipt['status'] == 'CONSUMER_RUNTIME_PASS_COMPILER_FINALIZATION_REQUIRED' else 1


if __name__ == '__main__':
    raise SystemExit(main())
