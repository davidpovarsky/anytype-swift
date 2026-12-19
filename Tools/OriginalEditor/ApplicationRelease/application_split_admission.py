"""Isolated compiler and consumer dispatch on one Mac around the unchanged original compiler/runtime gates."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import time
import uuid
import hashlib
import stat
import zipfile

from application_split_transport import (SCHEMA, canonical, digest, machine_identity,
    now, observe_checkout, pack, physical_file, read_exact, reject_fallbacks, require,
    tree_inventory, unpack, validate_contract, validate_phase_pair, write_new)

CONTRACT_ENV = 'OTZARIA_SPLIT_HOST_CONTRACT'
CONTRACT_DIGEST_ENV = 'OTZARIA_SPLIT_HOST_CONTRACT_SHA256'
CONTROL_PREFIX = 'Tools/OriginalEditor/ApplicationRelease/'


def contract_input():
    require(os.environ.get(CONTRACT_ENV) and os.environ.get(CONTRACT_DIGEST_ENV),
            'Both exact split-host contract path and digest are mandatory')
    return validate_contract(read_exact(os.environ[CONTRACT_ENV], os.environ[CONTRACT_DIGEST_ENV]))


def control_observation(root, contract):
    from release_contract import controller_observation
    from application_split_inverse import verify
    from application_split_native_inverse import verify as verify_native_profile
    result = controller_observation(root)
    verify(root)
    verify_native_profile(root, contract)
    expected = contract['controller']
    require({k: result[k] for k in ('sha', 'tree', 'files')} == expected,
            'Actual split-host controller differs from the reviewed complete closure')
    return result


def observe_control(root):
    contract = contract_input()
    control = control_observation(root, contract)
    runner = CONTROL_PREFIX + 'run_application_split_compiler.py'
    require(runner in control['files'], 'Missing exact compiler dispatch')
    return {'schema': SCHEMA, 'source_sha': contract['source']['sha'],
            'controller': {'repository': contract['repository'], **control},
            'actual_runner': {'path': runner, 'sha256': control['files'][runner]['sha256']},
            'actual_runtime_assertions_removed': False, 'native_abi_verifiers_changed': False,
            'retained_cache_grants_acceptance': False}


def admit_local_phase(args, role):
    contract = contract_input()
    require(str(args.root.resolve()) == contract[role]['root']
            and str(args.work.resolve()) == contract[role]['work']
            and str(args.evidence.resolve()) == contract[role]['evidence'],
            'Actual invocation differs from its owned split-host phase')
    before = observe_checkout(args.root.resolve(), contract, role)
    control = control_observation(args.control_root, contract)
    if role == 'consumer':
        from single_mac import assert_isolation
        assert_isolation(contract)
    require(not args.source_only, 'Split-host handoff cannot be created by a source-only run')
    return {'contract': contract, 'source': before, 'control': control}


def select_compiler_input(root, current, args, work):
    contract = contract_input()
    require(current['head_sha'] == contract['source']['sha']
            and current['run_id'] == contract['compiler']['execution_id']
            and args.compiler_input == 'fresh' and args.retained_build_evidence is None
            and args.retained_derived_data is None and not args.derived_cache_seed
            and not args.qualified_cache_seed,
            'New-source compiler cannot borrow the historical same-source cache admission')
    derived = Path(work) / 'producer-derived'
    require(not derived.exists() and not derived.is_symlink(), 'New compiler directory already exists')
    return derived, {'schema': SCHEMA, 'status': 'ORIGINAL_FRESH_BUILD_REQUIRED',
        'source_sha': current['head_sha'], 'current_execution_id': current['run_id'],
        'derived': str(derived), 'retained_cache_used': False,
        'gives_native_or_sdk_acceptance': False, 'actual_current_original_build_required': True,
        'original_framework_compile_timeout_seconds': 6000}


def validate_compiler_preflight(preflight, identity, inventory):
    require(preflight.get('status') == 'PREFLIGHT_PASS_UI_NOT_RUN'
            and preflight.get('source_sha') == identity['source_sha']
            and preflight.get('run_id') == identity['run_id'] and preflight.get('run_attempt') == '1'
            and preflight.get('producer_kind') == 'local-mac'
            and preflight.get('local_execution_sha256') == identity['local_execution_sha256']
            and preflight.get('xcode') == 'Xcode 27.2\nBuild version 27B52'
            and preflight.get('host_architecture') == 'arm64'
            and preflight.get('developer_dir') == '/Applications/Xcode_27.2.app/Contents/Developer'
            and set(preflight.get('selected', {})) == {'ipad', 'iphone'},
            'The original compiler preparer identity/toolchain or owned device pair differs')
    ids = set()
    for kind, selected in preflight['selected'].items():
        expected_name = 'Pinkha-UI27-' + identity['run_id'] + '-' + kind
        runtime = selected['runtime']['identifier']
        require(runtime == 'com.apple.CoreSimulator.SimRuntime.iOS-27-2'
                and selected['runtime']['version'] == '27.2' and selected['name'] == expected_name,
                'Original compiler preflight selects a different runtime or owner')
        observed = [v for v in inventory['devices'].get(runtime, []) if v.get('udid') == selected['udid']]
        require(len(observed) == 1 and observed[0]['name'] == expected_name
                and observed[0]['deviceTypeIdentifier'] == selected['device']['identifier']
                and observed[0]['state'] == 'Shutdown' and observed[0].get('isAvailable') is True
                and selected['udid'] not in ids, 'Actual original compiler-owned simulator changed')
        ids.add(selected['udid'])
    return preflight


def prepare_compiler_preflight(args, before, command):
    contract = contract_input()
    identity = before['execution_identity']
    require(identity['producer_kind'] == 'local-mac'
            and identity['source_sha'] == contract['source']['sha']
            and identity['run_id'] == contract['compiler']['execution_id']
            and identity['local_execution']['host'] == contract['compiler']['host'],
            'New original compiler local identity differs')
    # The unchanged original local producer entrypoint already creates this
    # preflight. Authenticate that exact owner rather than create a second pair.
    path = args.evidence / 'preflight/preflight.json'
    require(path.is_file() and not path.is_symlink(), 'Original producer preflight is missing')
    preflight = json.loads(path.read_bytes())
    observed = json.loads(command(['xcrun', 'simctl', 'list', '--json'], args.root, args.evidence,
                                  'compiler-preflight-live-inventory', 30))
    validate_compiler_preflight(preflight, identity, observed)
    write_new(args.evidence / 'split-execution.json', {
        'schema': SCHEMA, 'role': 'compiler', 'compiler': contract['compiler'],
        'intended_consumer': contract['consumer'], 'contract_sha256': canonical(contract),
        'original_local_execution': identity, 'original_preflight_sha256': digest(path),
        'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'})
    return preflight


def compiler_physical_inputs(evidence, derived, preserved, before):
    collection = json.loads((evidence / 'compiler-symbolgraph-collection.json').read_bytes())
    require(collection['source_sha'] == before['head_sha'] and collection['run_id'] == before['run_id']
            and collection['all_emitted_graphs_copied_without_filtering'] is True
            and collection['standalone_extractor_invocations'] == 0
            and collection['minimum_access_level'] == 'public' and collection['include_spi_symbols'] is True,
            'Actual original compiler graph closure is incomplete')
    expected_names = {'AnytypeOriginalEditor' + suffix + '.symbols.json' for suffix in (
        '', '@Cache', '@Combine', '@CoreFoundation', '@Foundation', '@ProtobufMessages',
        '@SecureService', '@Services', '@SwiftUI', '@SwiftUICore', '@UIKit')}
    require(len(collection['graphs']) == 11
            and {Path(x['source']).name for x in collection['graphs']} == expected_names,
            'The original eleven graph identities changed and require a new source review')
    rows = []
    for item in collection['graphs']:
        original = Path(item['source'])
        require(original.is_relative_to(derived), 'Compiler graph is outside its genuine owner')
        actual = preserved / original.relative_to(derived)
        row = physical_file(actual)
        require(row['bytes'] == item['bytes'] and row['sha256'] == item['sha256']
                and row['mtime_ns'] == item['source_mtime_ns']
                and digest(item['collected']) == row['sha256'],
                'Physical compiler graph differs from the actual emitted input')
        rows.append({'role': 'symbol-graph', 'original_path': str(original), **row})
    argv = collection['compiler_arguments']
    require(argv.count('-emit-module-path') == 1, 'Actual original module output is ambiguous')
    original = Path(argv[argv.index('-emit-module-path') + 1])
    require(original.is_relative_to(derived) and original.name == 'AnytypeOriginalEditor.swiftmodule',
            'Actual compiler module is outside its genuine owner')
    rows.append({'role': 'swiftmodule', 'original_path': str(original),
                 **physical_file(preserved / original.relative_to(derived))})
    require(len({(v['device'], v['inode']) for v in rows}) == 12,
            'Original compiler inputs do not have twelve distinct physical identities')
    return rows


def verify_physical_inputs(rows):
    require(len(rows) == 12 and [x['role'] for x in rows].count('symbol-graph') == 11
            and [x['role'] for x in rows].count('swiftmodule') == 1,
            'Incomplete retained compiler inputs')
    for row in rows:
        actual = physical_file(row['path'])
        require(actual == {k: v for k, v in row.items() if k not in {'role', 'original_path'}},
                'Original compiler input was replaced, altered or retimed')
        require(not Path(row['original_path']).exists(), 'Original build-path fallback was recreated')


def seal_compiler_handoff(args, receipt, before, profile, control, installation,
                          hanlin_before, derived, exported, exported_proof, dynamic,
                          clang_identity, oracle):
    from application_framework_profile import source_observation
    from application_hanlin_input import verify as verify_hanlin
    from application_native_sdk_input import verify as verify_import_abi
    from application_framework_products import copy_product_file, inventory
    context = admit_local_phase(args, 'compiler')
    contract = context['contract']
    require(receipt['original_framework_build'] == 'PASS'
            and receipt['external_consumer_build'] == 'NOT_RUN'
            and receipt.get('verified_runtime_observations', []) == []
            and before['run_id'] == contract['compiler']['execution_id']
            and before['execution_identity']['local_execution']['host'] == contract['compiler']['host'],
            'Compiler handoff must retain its real new framework owner')
    require(source_observation(args.root) == before and verify_hanlin(args.root / 'Dependencies/Hanlin') == hanlin_before,
            'Actual source/Hanlin closure changed during the compiler stage')
    require(verify_import_abi(args.root, args.import_abi_receipt, args.import_abi_sha256, before) == installation,
            'Original native adoption changed during the actual compiler stage')
    require(observe_control(args.control_root) == control, 'Compiler controller changed')
    work, evidence = args.work.resolve(), args.evidence.resolve()
    preserved = work / 'producer-derived-preserved'
    require(not preserved.exists(), 'New compiler quarantine already exists')
    derived.rename(preserved)
    reject_fallbacks(contract)
    write_new(evidence / 'producer-build-path-absent.json', {
        'original': str(derived), 'preserved_at': str(preserved), 'original_path_exists': False, 'deleted': False})
    physical = compiler_physical_inputs(evidence, derived, preserved, before)
    write_new(evidence / 'compiler-physical-inputs.json', physical)
    payload = work / 'handoff-payload'
    require(not payload.exists() and not (exported / 'QUALIFICATION.json').exists(),
            'The new handoff cannot borrow a qualified or previous payload')
    payload.mkdir()
    shutil.copytree(exported, payload / 'distribution', symlinks=True, copy_function=copy_product_file)
    require(inventory(payload / 'distribution') == exported_proof['files'], 'Export changed in handoff staging')
    proof_dir = payload / 'proof'
    proof_dir.mkdir()
    names = ['local-execution.json', 'source-before.json', 'original-native-adoption.json',
        'import-abi-before.json', 'original-hanlin-snapshot.json', 'framework-distribution.json',
        'compiler-symbolgraph-collection.json', 'actual-public-surface.json', 'clang-declaration-export.json',
        'independent-original-resource-oracles.json', 'framework-build.command.json',
        'framework-build.stdout.log', 'framework-build.stderr.log', 'compiler-physical-inputs.json',
        'producer-build-path-absent.json', 'actual-framework-source-inputs.json']
    proofs = {}
    for name in names:
        original = evidence / name
        require(original.is_file() and not original.is_symlink(), 'Missing genuine compiler proof: ' + name)
        shutil.copyfile(original, proof_dir / name)
        proofs[name] = {'bytes': original.stat().st_size, 'sha256': digest(original)}
        require(digest(proof_dir / name) == proofs[name]['sha256'], 'Compiler receipt changed during transport')
    probe = args.root / 'Tools/OriginalEditor/Consumer/ConsumerApp.swift'
    shutil.copyfile(probe, payload / 'ConsumerApp.swift')
    handoff = {'schema': SCHEMA, 'status': 'COMPILER_EXPORT_READY_RUNTIME_NOT_RUN',
        'contract_sha256': canonical(contract), 'compiler': contract['compiler'],
        'intended_consumer': contract['consumer'], 'source': contract['source'],
        'controller': control, 'compiler_execution': dict(receipt),
        'compiled_owner': before['execution_identity'], 'source_before_sha256': digest(evidence / 'source-before.json'),
        'compiler_physical_inputs': physical, 'proof_files': proofs,
        'distribution_inventory': tree_inventory(exported), 'original_distribution': exported_proof,
        'dynamic_frameworks': dynamic, 'clang_identity': clang_identity, 'resource_oracles': oracle,
        'consumer_probe_sha256': digest(probe), 'sdk': receipt['sdk'], 'swift': receipt['swift'],
        'native_stageb_qualified': False, 'physical_inputs_stay_on_compiler': True, 'created_at': now()}
    write_new(payload / 'handoff.json', handoff)
    write_new(evidence / 'compiler-handoff.json', handoff)
    archive = work / 'compiler-handoff.zip'
    transport = pack(payload, archive)
    write_new(evidence / 'compiler-transport.json', transport)
    verify_physical_inputs(physical)
    require(source_observation(args.root) == before and inventory(exported) == exported_proof['files'],
            'Compiler source or export changed while sealed for the independent consumer')
    receipt.update(status=handoff['status'], phase='WAITING_EXTERNAL_CONSUMER',
        split_host_handoff={'schema': SCHEMA, 'path': str(evidence / 'compiler-handoff.json'),
                            'sha256': digest(evidence / 'compiler-handoff.json'),
                            'archive': str(archive), 'archive_sha256': transport['archive_sha256'],
                            'transport': str(evidence / 'compiler-transport.json'),
                            'transport_sha256': digest(evidence / 'compiler-transport.json')},
        sdk_qualified=False)


def prepare_runtime(root, evidence, owner, command):
    """Original select_pairs/create assertions, with the real consumer identity."""
    sys.path.insert(0, str(Path(root) / 'Tools/PinkhaSimulatorGate'))
    from preflight import select_pairs
    directory = Path(evidence) / 'preflight'
    directory.mkdir()
    observed = json.loads(command(['xcrun', 'simctl', 'list', '--json'], root, evidence, 'preflight-simulator-inventory', 30))
    write_new(directory / 'simulator-inventory.json', observed)
    runtime, devices = select_pairs({**observed, 'runtimes': [
        v for v in observed['runtimes'] if v.get('identifier') == 'com.apple.CoreSimulator.SimRuntime.iOS-27-2'
        and v.get('version') == '27.2']})
    record = {'status': 'FAIL', 'phase': 'PREFLIGHT', 'ui_tests_executed': 0,
        'source_sha': owner['source_sha'], 'run_id': owner['run_id'], 'run_attempt': owner['run_attempt'],
        'producer_kind': 'local-mac', 'local_execution_sha256': owner['local_execution_sha256'],
        'selected': {}, 'xcode': command(['xcodebuild', '-version'], root, evidence, 'preflight-xcode', 30).strip(),
        'host_architecture': platform.machine(), 'python': sys.version, 'started_at': now(),
        'split_execution_sha256': digest(Path(evidence) / 'split-execution.json')}
    require(record['xcode'] == 'Xcode 27.2\nBuild version 27B52' and platform.machine() == 'arm64',
            'Original actual Xcode27.2 Apple silicon route differs')
    try:
        for kind, device in devices.items():
            name = 'Pinkha-UI27-' + owner['run_id'] + '-' + kind
            require(not any(d.get('name') == name for a in observed['devices'].values() for d in a),
                    'Original named simulator is still live')
            udid = command(['xcrun', 'simctl', 'create', name, device['identifier'], runtime['identifier']],
                           root, evidence, 'preflight-create-' + kind, 30).strip()
            require(str(uuid.UUID(udid)).upper() == udid.upper(), 'Invalid new owned simulator UUID')
            record['selected'][kind] = {'udid': udid, 'device': device, 'runtime': runtime, 'name': name}
        record.update(status='PREFLIGHT_PASS_UI_NOT_RUN',
            swift=command(['xcrun', 'swiftc', '--version'], root, evidence, 'preflight-swift', 30).strip(),
            sdks=command(['xcodebuild', '-showsdks'], root, evidence, 'preflight-sdks', 30).strip(),
            developer_dir=os.environ['DEVELOPER_DIR'])
    finally:
        record['finished_at'] = now()
        write_new(directory / 'preflight.json', record)
    return record


def prepare_consumer(args, receipt, command):
    from application_framework_profile import read_manifest
    from application_framework_products import original_oracles, inventory
    context = admit_local_phase(args, 'consumer')
    from application_fresh_runtime_input import user_session
    session = user_session()
    require(os.environ.get('DEVELOPER_DIR') == '/Applications/Xcode_27.2.app/Contents/Developer',
            'Original runtime toolchain changed')
    contract = context['contract']
    work, evidence, root = args.work.resolve(), args.evidence.resolve(), args.root.resolve()
    require(not work.exists(), 'Independent consumer work already exists')
    work.mkdir()
    transport = read_exact(args.transport, args.transport_sha256)
    received = work / 'received'
    restore = unpack(args.archive, transport, received)
    write_new(evidence / 'transport-restored.json', restore)
    handoff = read_exact(received / 'handoff.json', args.handoff_sha256)
    require(handoff.get('schema') == SCHEMA and handoff.get('status') == 'COMPILER_EXPORT_READY_RUNTIME_NOT_RUN'
            and handoff.get('contract_sha256') == canonical(contract)
            and handoff.get('compiler') == contract['compiler']
            and handoff.get('intended_consumer') == contract['consumer']
            and handoff.get('source') == contract['source'] and handoff.get('native_stageb_qualified') is False,
            'Received framework owner/source does not match this actual independent consumer')
    for name, row in handoff['proof_files'].items():
        require(Path(name).name == name and (received / 'proof' / name).stat().st_size == row['bytes']
                and digest(received / 'proof' / name) == row['sha256'], 'Received original compiler proof differs')
    compiler_before = json.loads((received / 'proof/source-before.json').read_bytes())
    require(compiler_before['execution_identity'] == handoff['compiled_owner']
            and compiler_before['head_sha'] == contract['source']['sha']
            and compiler_before['run_id'] == contract['compiler']['execution_id'],
            'Transported compiler identity was relabelled')
    exported = received / 'distribution'
    require(tree_inventory(exported) == handoff['distribution_inventory']
            and inventory(exported) == handoff['original_distribution']['files']
            and not (exported / 'QUALIFICATION.json').exists(), 'Received SDK export differs or claims acceptance')
    probe = root / 'Tools/OriginalEditor/Consumer/ConsumerApp.swift'
    require(digest(probe) == digest(received / 'ConsumerApp.swift') == handoff['consumer_probe_sha256'],
            'Independent original compiled API probe differs')
    profile = read_manifest()
    oracle = original_oracles(root, profile)
    require(oracle == handoff['resource_oracles'], 'Original independent resource oracles differ')
    write_new(evidence / 'independent-original-resource-oracles.json', oracle)
    reject_fallbacks(contract, consumer=True)
    require(not (work / 'producer-derived').exists(), 'Independent consumer has an unowned producer fallback')
    descriptor = {'schema': SCHEMA, 'role': 'consumer', 'source': contract['source'],
        'execution_id': contract['consumer']['execution_id'], 'compiler': contract['compiler'],
        'consumer': contract['consumer'], 'host': machine_identity(), 'controller': context['control'],
        'user_session': session,
        'contract_sha256': canonical(contract), 'handoff_sha256': canonical(handoff),
        'argv': list(sys.orig_argv), 'started_at': now(), 'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'}
    write_new(evidence / 'split-execution.json', descriptor)
    owner = {'source_sha': contract['source']['sha'], 'run_id': contract['consumer']['execution_id'],
        'run_attempt': '1', 'producer_kind': 'local-mac', 'local_execution': descriptor,
        'local_execution_sha256': digest(evidence / 'split-execution.json')}
    write_new(evidence / 'consumer-source-before.json', context['source'])
    preflight = prepare_runtime(root, evidence, owner, command)
    sdk = command(['xcrun', '--sdk', 'iphonesimulator', '--show-sdk-version'], root, evidence, 'actual-simulator-sdk', 30).strip()
    swift = command(['xcrun', 'swiftc', '--version'], root, evidence, 'actual-swift', 30).strip()
    require(sdk == handoff['sdk'] and swift == handoff['swift'], 'Consumer toolchain differs from actual compiler')
    receipt.update(schema=SCHEMA, source_sha=contract['source']['sha'], compiler=contract['compiler'],
        consumer=contract['consumer'], contract_sha256=canonical(contract), handoff_sha256=canonical(handoff),
        execution_identity=owner, split_execution=descriptor, native_stageb_qualified=False,
        original_framework_build='PASS_RETAINED_ACTUAL_MAC1_COMPILER', external_consumer_build='NOT_RUN',
        preflight=preflight, sdk=sdk, swift=swift)
    return {**context, 'handoff': handoff, 'exported': exported, 'preflight': preflight,
        'oracle': oracle, 'profile': profile, 'owner': owner, 'received': received}


def retain_split_consumer(app, root, evidence, work, context):
    from application_framework_products import inventory
    from runtime_continuation_observation import retain_signed_consumer
    actual = json.loads((evidence / 'external-consumer-signature.command.json').read_bytes())
    require(actual['command'] == ['codesign', '--verify', '--strict', str(app)]
            and actual['returncode'] == 0 and actual['timed_out'] is False
            and digest(evidence / 'external-consumer-signature.stdout.log') == actual['stdout_sha256']
            and digest(evidence / 'external-consumer-signature.stderr.log') == actual['stderr_sha256'],
            'Real signature command did not finish successfully')
    # This is a lossless field mapping of the finished real command into the
    # historical retention API, whose build/signature/byte predicates still run.
    signature = {'label': 'external-consumer-signature', 'argv': actual['command'],
        'status': 'TERMINAL', 'returncode': actual['returncode'], 'effective_returncode': actual['returncode'],
        'timed_out': actual['timed_out'], 'original_command': actual,
        'original_command_sha256': digest(evidence / 'external-consumer-signature.command.json')}
    value = retain_signed_consumer(app, inventory(app), signature, work / 'retained-consumer',
        context['owner'], context['handoff']['compiled_owner'],
        digest(root / 'Tools/OriginalEditor/Consumer/ConsumerApp.swift'),
        digest(evidence / 'consumer-source-inputs.json'), time.time() + 180)
    require(value['consumer_producer'] != value['framework_producer'],
            'Independent consumer cannot replace the original compiler identity')
    return value


def consumer_end(args, context, receipt):
    from application_framework_products import inventory, original_oracles
    from application_fresh_runtime_input import user_session
    require(user_session() == receipt['split_execution']['user_session'],
            'Actual consumer login bootstrap context changed')
    require(observe_checkout(args.root.resolve(), context['contract'], 'consumer') == context['source']
            and control_observation(args.control_root, context['contract']) == context['control'],
            'Actual consumer source/controller changed')
    require(tree_inventory(context['exported']) == context['handoff']['distribution_inventory']
            and inventory(context['exported']) == context['handoff']['original_distribution']['files']
            and original_oracles(args.root, context['profile']) == context['oracle'],
            'Transported binary or original source oracle changed during consumer qualification')
    reject_fallbacks(context['contract'], consumer=True)
    write_new(args.evidence / 'consumer-source-after.json', observe_checkout(args.root, context['contract'], 'consumer'))
    receipt.update(status='CONSUMER_RUNTIME_PASS_COMPILER_FINALIZATION_REQUIRED',
        phase='CONSUMER_GATES_COMPLETE_PENDING_CLEANUP', signature_verified=True, cleanup_complete=False,
        native_stageb_qualified=False, compiler_physical_inputs_verified_here=False,
        original_43_component_tests='NOT_RERUN', native_editor_ui_tests=0,
        editable_mount='API_COMPILED_NATIVE_UI_NOT_RUN')


def cleanup_consumer(args, receipt):
    """Only this genuine consumer UUID's newly created devices can be touched."""
    evidence = args.evidence.resolve()
    path = evidence / 'preflight/preflight.json'
    if not path.exists():
        return False
    preflight = json.loads(path.read_bytes())
    contract = contract_input()
    owner = contract['consumer']
    require(machine_identity() == owner['host']
            and preflight.get('source_sha') == contract['source']['sha']
            and preflight.get('run_id') == owner['execution_id'], 'Cleanup belongs to a different consumer')
    cleanup, owned = [], []
    for kind, selected in preflight.get('selected', {}).items():
        udid = selected.get('udid', '')
        require(kind in {'ipad', 'iphone'} and re.fullmatch(r'[0-9A-Fa-f-]{36}', udid)
                and selected.get('name') == 'Pinkha-UI27-' + owner['execution_id'] + '-' + kind,
                'Cleanup includes an unowned simulator')
        owned.append(udid)
        for operation in ['shutdown', 'delete']:
            try:
                result = subprocess.run(['xcrun', 'simctl', operation, udid], capture_output=True, timeout=60)
                cleanup.append({'operation': operation, 'udid': udid, 'returncode': result.returncode,
                    'stdout': result.stdout.decode(errors='replace'), 'stderr': result.stderr.decode(errors='replace')})
            except BaseException as error:
                cleanup.append({'operation': operation, 'udid': udid, 'error_type': type(error).__name__, 'error': str(error)})
    write_new(evidence / 'owned-simulator-cleanup.json', cleanup)
    after = json.loads(subprocess.check_output(['xcrun', 'simctl', 'list', 'devices', '--json'], timeout=30))
    write_new(evidence / 'owned-simulator-cleanup-after.json', after)
    still_present = {v['udid'] for group in after['devices'].values() for v in group} & set(owned)
    require(not still_present, 'Owned consumer simulator cleanup is incomplete')
    receipt['cleanup_complete'] = True
    return True


def seal_consumer_return(args, receipt):
    """Retain the real remote result; only the compiler may finalize the SDK."""
    from application_framework_products import copy_product_file
    contract = contract_input()
    observe_checkout(args.root.resolve(), contract, 'consumer')
    control_observation(args.control_root, contract)
    handoff = read_exact(args.work / 'received/handoff.json', args.handoff_sha256)
    validate_phase_pair(handoff, receipt, contract)
    payload = args.work / 'consumer-return-payload'
    require(not payload.exists(), 'Consumer return payload already exists')
    payload.mkdir()
    output = payload / 'proof'
    output.mkdir()
    names = ['execution.json', 'split-execution.json', 'transport-restored.json',
        'consumer-source-before.json', 'consumer-source-after.json', 'consumer-source-inputs.json',
        'consumer-install-names.json', 'retained-consumer.json', 'owned-simulator-cleanup.json',
        'owned-simulator-cleanup-after.json', 'independent-original-resource-oracles.json',
        'preflight/preflight.json', 'preflight/simulator-inventory.json',
        'consumer-en-observation.json', 'consumer-he-observation.json']
    # Every finished original command binds both raw streams. Include the full
    # command cohort, so boot deadlines, build flags, nonces and failures remain
    # independently reviewable after crossing the phase boundary.
    for path in sorted(args.evidence.glob('*.command.json')):
        actual = json.loads(path.read_bytes())
        label = path.name[:-len('.command.json')]
        require(digest(args.evidence / (label + '.stdout.log')) == actual['stdout_sha256']
                and digest(args.evidence / (label + '.stderr.log')) == actual['stderr_sha256'],
                'Actual consumer command output changed')
        names.extend([path.name, label + '.stdout.log', label + '.stderr.log'])
    proofs = {}
    for name in sorted(set(names)):
        source = args.evidence / name
        target = output / name
        require(source.is_file() and not source.is_symlink(), 'Missing actual consumer proof: ' + name)
        target.parent.mkdir(parents=True, exist_ok=True)
        copy_product_file(source, target)
        proofs[name] = {'bytes': source.stat().st_size, 'sha256': digest(source)}
        require(digest(target) == proofs[name]['sha256'], 'Consumer proof changed during retention')
    retained = args.work / 'retained-consumer'
    shutil.copytree(retained, payload / 'retained-consumer', copy_function=copy_product_file, symlinks=True)
    result = {'schema': SCHEMA, 'status': receipt['status'],
        'contract_sha256': canonical(contract), 'compiler': contract['compiler'], 'consumer': contract['consumer'],
        'handoff_sha256': canonical(handoff), 'native_stageb_qualified': False,
        'external_consumer_build': receipt['external_consumer_build'], 'signature_verified': receipt['signature_verified'],
        'cleanup_complete': receipt['cleanup_complete'], 'verified_runtime_observations': receipt['verified_runtime_observations'],
        'execution_sha256': digest(args.evidence / 'execution.json'), 'proof_files': proofs,
        'retained_signed_consumer': receipt['retained_signed_consumer'], 'finished_at': now()}
    validate_phase_pair(handoff, result, contract)
    write_new(payload / 'consumer-result.json', result)
    write_new(args.evidence / 'consumer-result.json', result)
    archive = args.work / 'consumer-return.zip'
    transport = pack(payload, archive)
    write_new(args.evidence / 'consumer-return-transport.json', transport)
    write_new(args.evidence / 'consumer-return-delivery.json', {
        'schema': SCHEMA, 'archive': str(archive), 'archive_sha256': transport['archive_sha256'],
        'transport': str(args.evidence / 'consumer-return-transport.json'),
        'transport_sha256': digest(args.evidence / 'consumer-return-transport.json'),
        'result': str(args.evidence / 'consumer-result.json'),
        'result_sha256': digest(args.evidence / 'consumer-result.json'), 'native_stageb_qualified': False})


def verify_returned_command(proof, label, seconds, expected=None):
    actual = json.loads((proof / (label + '.command.json')).read_bytes())
    require(actual['returncode'] == 0 and actual['timed_out'] is False
            and actual['timeout_seconds'] == seconds and actual.get('started_at') and actual.get('finished_at')
            and digest(proof / (label + '.stdout.log')) == actual['stdout_sha256']
            and digest(proof / (label + '.stderr.log')) == actual['stderr_sha256'],
            'Returned original command did not genuinely pass: ' + label)
    if expected is not None:
        require(actual['command'] == expected, 'Returned original command differs: ' + label)
    return actual


def verify_retained_consumer(directory, expected):
    """The historical retention archive's exact byte/mode assertions, read back."""
    receipt = json.loads((directory / 'consumer-app-retention.json').read_bytes())
    require(receipt == expected and receipt['runtime_qualified'] is False
            and receipt['restore_as_original_sdk_allowed'] is False,
            'Signed consumer retention was relabelled as SDK acceptance')
    archive_path = directory / receipt['archive_name']
    inventory_path = directory / 'consumer-app-inventory.json'
    require(digest(archive_path) == receipt['archive_sha256']
            and archive_path.stat().st_size == receipt['archive_bytes']
            and digest(inventory_path) == receipt['consumer_inventory_sha256'],
            'Retained signed consumer archive or inventory changed in transport')
    expected_inventory = json.loads(inventory_path.read_bytes())
    modes, directories = receipt['file_modes'], receipt['directories']
    require(set(modes) == set(expected_inventory) and len(modes) == receipt['consumer_files'],
            'Retained consumer file or mode inventory differs')
    with zipfile.ZipFile(archive_path) as retained:
        expected_names = {'OriginalEditorConsumer.app' + ('/' + key if key != '.' else '') + '/' for key in directories}
        expected_names |= {'OriginalEditorConsumer.app/' + key for key in expected_inventory}
        require(set(retained.namelist()) == expected_names and len(retained.namelist()) == len(expected_names),
                'Retained consumer membership differs')
        for relative, mode in directories.items():
            name = 'OriginalEditorConsumer.app' + ('/' + relative if relative != '.' else '') + '/'
            entry = retained.getinfo(name)
            require(entry.is_dir() and stat.S_IMODE(entry.external_attr >> 16) == mode,
                    'Retained consumer directory mode differs')
        for relative, original in expected_inventory.items():
            entry = retained.getinfo('OriginalEditorConsumer.app/' + relative)
            with retained.open(entry) as stream:
                actual = hashlib.file_digest(stream, 'sha256').hexdigest()
            require(entry.file_size == original['bytes'] and actual == original['sha256']
                    and stat.S_IMODE(entry.external_attr >> 16) == modes[relative],
                    'Retained signed consumer byte/mode differs')
    return receipt


def materialize_consumer_for_ownership(directory, retained, work, evidence, contract):
    """Restore exact signed bytes solely for the unchanged local nm/owner gate.

    This is a new inspection copy. Its receipt retains the actual remote build
    and runtime owner; no compiler or runtime is executed or attributed here.
    """
    from application_framework_products import inventory
    from application_split_transport import safe_name
    directory, work, evidence = map(Path, (directory, work, evidence))
    require(str(work) == contract['compiler']['work']
            and work.resolve(strict=True) == work and not work.is_symlink(),
            'Unowned consumer inspection copy')
    branch = work / 'consumer-derived'
    require(not branch.exists() and not branch.is_symlink(), 'Consumer inspection output already exists')
    consumer = branch / 'Build/Products/Debug-iphonesimulator/OriginalEditorConsumer.app'
    expected = json.loads((directory / 'consumer-app-inventory.json').read_bytes())
    require(digest(directory / retained['archive_name']) == retained['archive_sha256']
            and digest(directory / 'consumer-app-inventory.json') == retained['consumer_inventory_sha256'],
            'Authentic retained consumer changed before local inspection')
    directories, modes = retained['directories'], retained['file_modes']
    require('.' in directories and set(modes) == set(expected), 'Incomplete consumer inspection membership')
    for relative in set(directories) - {'.'} | set(expected):
        safe_name(relative)
    require(all(not int(mode) & ~0o777 for mode in [*directories.values(), *modes.values()]),
            'Special consumer inspection permission bits')
    consumer.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(directory / retained['archive_name']) as archive:
        for relative, mode in sorted(directories.items(), key=lambda item: (len(Path(item[0]).parts), item[0])):
            if relative != '.':
                (consumer / relative).mkdir(exist_ok=False)
        for relative, row in expected.items():
            output = consumer / relative
            require(output.parent.is_dir() and output.parent.resolve(strict=True).is_relative_to(consumer),
                    'Consumer inspection parent is absent or aliased')
            with archive.open('OriginalEditorConsumer.app/' + relative) as source, output.open('xb') as target:
                shutil.copyfileobj(source, target, 1024 * 1024)
            os.chmod(output, modes[relative])
            require(output.stat().st_size == row['bytes'] and digest(output) == row['sha256'],
                    'Restored signed consumer byte identity differs')
    for relative, mode in directories.items():
        os.chmod(consumer / relative, mode)
    require(inventory(consumer) == expected
            and all(stat.S_IMODE((consumer / path).stat().st_mode) == mode for path, mode in modes.items())
            and all(stat.S_IMODE((consumer / path).stat().st_mode) == mode for path, mode in directories.items()),
            'Signed inspection copy differs from the authentic independent consumer')
    inspecting_host = machine_identity()
    consumer_on_host = inspecting_host == contract['consumer']['host']
    value = {'schema': SCHEMA, 'status': 'TRANSPORTED_CONSUMER_FOR_LOCAL_INSPECTION_ONLY',
        'path': str(consumer), 'actual_consumer_owner': contract['consumer'],
        'actual_compiler_owner': contract['compiler'], 'inspecting_host': inspecting_host,
        'source_archive_sha256': retained['archive_sha256'],
        'consumer_inventory_sha256': retained['consumer_inventory_sha256'],
        'compiled_on_inspection_host': consumer_on_host, 'runtime_on_inspection_host': consumer_on_host,
        'runtime_identity_transferred': False, 'sdk_qualification_granted': False}
    write_new(evidence / 'transported-consumer-local-inspection.json', value)
    return value


def prepare_finalization(args, receipt):
    from application_framework_profile import source_observation
    from application_framework_products import verify_observation, inventory
    from application_hanlin_input import verify as verify_hanlin
    from application_native_sdk_input import verify as verify_import_abi
    contract = contract_input()
    require(str(args.root.resolve()) == contract['compiler']['root']
            and str(args.work.resolve()) == contract['compiler']['work']
            and args.evidence.resolve().is_relative_to(args.root.resolve() / 'build')
            and str(args.evidence.resolve()) != contract['compiler']['evidence'],
            'Finalization must retain the actual compiler and use separate fresh evidence')
    observe_checkout(args.root.resolve(), contract, 'compiler')
    control_observation(args.control_root, contract)
    original = Path(contract['compiler']['evidence'])
    handoff = read_exact(original / 'compiler-handoff.json', args.handoff_sha256)
    require(handoff['physical_inputs_stay_on_compiler'] is True, 'Compiler custody was moved')
    compiled = json.loads((original / 'execution.json').read_bytes())
    require(compiled['status'] == 'COMPILER_EXPORT_READY_RUNTIME_NOT_RUN'
            and compiled['phase'] == 'WAITING_EXTERNAL_CONSUMER' and compiled.get('finished_at')
            and compiled['original_framework_build'] == 'PASS' and compiled['external_consumer_build'] == 'NOT_RUN',
            'The real compiler phase is not closed or was relabelled')
    for name, row in handoff['proof_files'].items():
        require((original / name).stat().st_size == row['bytes'] and digest(original / name) == row['sha256'],
                'Original compiler evidence changed during consumer execution')
    verify_physical_inputs(handoff['compiler_physical_inputs'])
    reject_fallbacks(contract)
    before = json.loads((original / 'source-before.json').read_bytes())
    require(source_observation(args.root) == before
            and json.loads((original / 'source-after.json').read_bytes()) == before,
            'Original compiler source no longer matches its actual build')
    require(args.import_abi_receipt.resolve() == original / 'original-native-adoption.json'
            and digest(args.import_abi_receipt) == args.import_abi_sha256,
            'Finalization cannot replace the original actual native adoption')
    installation = verify_import_abi(args.root, args.import_abi_receipt, args.import_abi_sha256, before)
    require(installation == handoff['compiler_execution']['heart'], 'Native ABI ownership changed')
    hanlin_before = json.loads((original / 'original-hanlin-snapshot.json').read_bytes())
    require(verify_hanlin(args.root / 'Dependencies/Hanlin') == hanlin_before,
            'New canonical Hanlin source/native closure changed during remote execution')
    transport = read_exact(args.transport, args.transport_sha256)
    returned = args.work / 'returned-consumer'
    restore = unpack(args.archive, transport, returned)
    write_new(args.evidence / 'consumer-return-restored.json', restore)
    result = read_exact(returned / 'consumer-result.json', args.result_sha256)
    validate_phase_pair(handoff, result, contract)
    proof = returned / 'proof'
    for name, row in result['proof_files'].items():
        from application_split_transport import safe_name
        safe_name(name)
        require((proof / name).stat().st_size == row['bytes'] and digest(proof / name) == row['sha256'],
                'Returned actual consumer proof changed')
    require(digest(proof / 'execution.json') == result['execution_sha256'], 'Consumer execution bytes differ')
    executed = json.loads((proof / 'execution.json').read_bytes())
    validate_phase_pair(handoff, executed, contract)
    before_consumer = json.loads((proof / 'consumer-source-before.json').read_bytes())
    after_consumer = json.loads((proof / 'consumer-source-after.json').read_bytes())
    require(before_consumer == after_consumer and before_consumer['owner'] == contract['consumer']
            and before_consumer['source'] == contract['source'], 'Actual independent consumer source changed')
    preflight = json.loads((proof / 'preflight/preflight.json').read_bytes())
    require(preflight['status'] == 'PREFLIGHT_PASS_UI_NOT_RUN'
            and preflight['source_sha'] == contract['source']['sha']
            and preflight['run_id'] == contract['consumer']['execution_id']
            and preflight['xcode'] == 'Xcode 27.2\nBuild version 27B52', 'Returned original preflight differs')
    udid = preflight['selected']['ipad']['udid']
    remote_root, remote_work, remote_evidence = (Path(contract['consumer'][key]) for key in ('root', 'work', 'evidence'))
    build_argv = ['xcodebuild', 'build', '-project', str(remote_work / 'external-consumer/OriginalEditorConsumer.xcodeproj'),
        '-scheme', 'OriginalEditorConsumer', '-configuration', 'Debug', '-destination', 'platform=iOS Simulator,id=' + udid,
        '-derivedDataPath', str(remote_work / 'consumer-derived'), '-resultBundlePath', str(remote_evidence / 'consumer-build.xcresult'),
        'ONLY_ACTIVE_ARCH=YES', 'ARCHS=arm64']
    verify_returned_command(proof, 'external-consumer-build', 600, build_argv)
    app = remote_work / 'consumer-derived/Build/Products/Debug-iphonesimulator/OriginalEditorConsumer.app'
    verify_returned_command(proof, 'external-consumer-signature', 30, ['codesign', '--verify', '--strict', str(app)])
    verify_returned_command(proof, 'boot-status', 600, ['xcrun', 'simctl', 'bootstatus', udid, '-b'])
    bundle_id = 'org.otzaria.acceptance.original-editor'
    verify_returned_command(proof, 'actual-consumer-app-container', 30,
        ['xcrun', 'simctl', 'get_app_container', udid, bundle_id, 'app'])
    installed = (proof / 'actual-consumer-app-container.stdout.log').read_text().strip()
    require(Path(installed).is_absolute() and udid in Path(installed).parts
            and Path(installed).name == 'OriginalEditorConsumer.app', 'Actual remote container identity differs')
    observations, nonces = [], set()
    for language in ['en', 'he']:
        launch = verify_returned_command(proof, 'consumer-' + language + '-launch', 30)
        argv = launch['command']
        require(argv.count('--original-editor-nonce') == 1, 'Actual launch nonce is ambiguous')
        nonce = argv[argv.index('--original-editor-nonce') + 1]
        require(str(uuid.UUID(nonce)).upper() == nonce.upper() and nonce not in nonces,
                'Original independent consumer nonce was reused or malformed')
        nonces.add(nonce)
        suffix = [udid, bundle_id, '--original-editor-nonce', nonce, '-AppleLanguages', '(' + language + ')',
                  '-AppleLocale', 'he_IL' if language == 'he' else 'en_US']
        require(argv[-len(suffix):] == suffix, 'Actual EN/HE launch or owned simulator differs')
        raw = json.loads((proof / ('consumer-' + language + '-observation.json')).read_bytes())
        observations.append(verify_observation(raw, nonce, language, installed, handoff['resource_oracles']))
        verify_returned_command(proof, 'consumer-' + language + '-terminate', 30,
            ['xcrun', 'simctl', 'terminate', udid, bundle_id])
    require(observations == result['verified_runtime_observations'] == executed['verified_runtime_observations'],
            'Returned runtime summary differs from both original raw observation predicates')
    after_devices = json.loads((proof / 'owned-simulator-cleanup-after.json').read_bytes())
    owned = {v['udid'] for v in preflight['selected'].values()}
    require(not owned & {v['udid'] for group in after_devices['devices'].values() for v in group},
            'Original consumer-owned simulator cleanup is incomplete')
    retained = verify_retained_consumer(returned / 'retained-consumer', result['retained_signed_consumer'])
    require(retained['framework_producer'] == before['execution_identity']
            and retained['consumer_producer'] == executed['execution_identity']
            and executed['execution_identity']['run_id'] == contract['consumer']['execution_id'],
            'Signed consumer retention replaced either genuine producer owner')
    inspection = materialize_consumer_for_ownership(returned / 'retained-consumer', retained,
        args.work, args.evidence, contract)
    exported = args.work / 'distribution'
    require(tree_inventory(exported) == handoff['distribution_inventory']
            and inventory(exported) == handoff['original_distribution']['files']
            and not (exported / 'QUALIFICATION.json').exists(), 'Original compiler export changed or was already finalized')
    receipt.update(handoff['compiler_execution'])
    receipt.update(status='FAIL', phase='ORIGINAL_COMPILER_FINALIZATION', external_consumer_build='PASS',
        verified_runtime_observations=observations, actual_consumer_install_names=executed['actual_consumer_install_names'],
        public_host_api=executed['public_host_api'], compiled_consumer_api_probe_sha256=executed['compiled_consumer_api_probe_sha256'],
        retained_signed_consumer=retained, transported_consumer_local_inspection=inspection,
        split_host_execution={'schema': SCHEMA,
            'contract': contract, 'contract_raw_sha256': os.environ[CONTRACT_DIGEST_ENV],
            'compiler_handoff_sha256': args.handoff_sha256, 'consumer_result_sha256': args.result_sha256,
            'compiler': contract['compiler'], 'consumer': contract['consumer'],
            'consumer_execution': executed['split_execution'], 'consumer_receipt': result,
            'compiler_physical_inputs': handoff['compiler_physical_inputs'],
            'compiler_physical_identity_transferred': False, 'finalization_execution_id': 'local-' + str(uuid.uuid4()),
            'finalization_host': machine_identity(), 'finalization_evidence': str(args.evidence.resolve()),
            'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'})
    write_new(args.evidence / 'original-compiler-source-before.json', before)
    # The unchanged standalone ownership verifier reads this exact original
    # snapshot. Its producer identity remains the compiler's original identity.
    shutil.copyfile(original / 'original-hanlin-snapshot.json', args.evidence / 'original-hanlin-snapshot.json')
    require(digest(args.evidence / 'original-hanlin-snapshot.json') == digest(original / 'original-hanlin-snapshot.json'),
            'Original compiler Hanlin snapshot changed during ownership transport')
    verify_physical_inputs(handoff['compiler_physical_inputs'])
    return {'before': before, 'control': handoff['controller'], 'installation': installation,
            'hanlin_before': hanlin_before, 'exported': exported, 'exported_proof': handoff['original_distribution']}


def verify_release_debug_split(qualification, before):
    """Read the completed original split execution proof; never replay or reassign it."""
    split = qualification.get('split_host_execution')
    require(isinstance(split, dict) and split.get('schema') == SCHEMA
            and split.get('acceptance') == 'PROVENANCE_ONLY_NOT_ACCEPTANCE'
            and split.get('compiler_physical_identity_transferred') is False,
            'Release requires completed original split provenance')
    contract = validate_contract(split.get('contract', {}))
    local = before['execution_identity']['local_execution']
    require(contract['configuration'] == 'Debug-Anytype'
            and contract['source']['sha'] == before['head_sha'] == qualification.get('source_sha')
            and contract['source']['tree'] == local['source_tree']
            and contract['source']['branch'] == local['head_branch']
            and split.get('compiler') == contract['compiler']
            and split.get('consumer') == contract['consumer']
            and contract['compiler']['execution_id'] == before['run_id'] == local['execution_id']
            and contract['compiler']['host'] == local['host'] == split.get('finalization_host')
            and contract['compiler']['root'] == local['root']
            and contract['compiler']['work'] == local['work_root']
            and contract['compiler']['evidence'] == local['evidence_root'],
            'Release cannot substitute the qualified split source or either owner')
    root = Path(local['root'])
    evidence = Path(contract['compiler']['evidence'])
    handoff_path = evidence / 'compiler-handoff.json'
    before_path = evidence / 'source-before.json'
    require(handoff_path.resolve(strict=True) == handoff_path
            and before_path.resolve(strict=True) == before_path
            and evidence.is_relative_to(root / 'build'),
            'Release split evidence is aliased or outside its compiler owner')
    handoff = read_exact(handoff_path, split.get('compiler_handoff_sha256'))
    result = split.get('consumer_receipt')
    require(isinstance(result, dict), 'Release split consumer receipt is missing')
    validate_phase_pair(handoff, result, contract)
    # The original consumer exporter stores execution identity in the returned
    # proof, not in consumer-result.json. Read that exact serialized authority.
    returned = Path(contract['compiler']['work']) / 'returned-consumer'
    proof = returned / 'proof'
    require(returned.is_dir() and proof.is_dir()
            and returned.resolve(strict=True) == returned and proof.resolve(strict=True) == proof
            and returned.is_relative_to(root / 'build'),
            'Release consumer proof is missing, aliased or outside its original compiler owner')
    returned_result = read_exact(returned / 'consumer-result.json', split.get('consumer_result_sha256'))
    require(returned_result == result, 'Release consumer receipt differs from the actual returned bytes')
    proofs = {}
    for name in ('execution.json', 'split-execution.json'):
        row = result.get('proof_files', {}).get(name, {})
        path = proof / name
        proofs[name] = read_exact(path, row.get('sha256'))
        require(path.stat().st_size == row.get('bytes'), 'Release consumer proof byte count differs')
    require(result.get('execution_sha256') == result['proof_files']['execution.json']['sha256'],
            'Release consumer execution digest differs from its original proof')
    executed = proofs['execution.json']
    validate_phase_pair(handoff, executed, contract)
    require(handoff.get('source') == contract['source']
            and handoff.get('compiled_owner') == before['execution_identity']
            and handoff.get('source_before_sha256') == digest(before_path)
            and json.loads(before_path.read_bytes()) == before
            and qualification.get('execution_identity') == before['execution_identity']
            and qualification.get('status') == 'ACTUAL_ORIGINAL_FRAMEWORK_EXTERNAL_IMPORT_LINK_RESOURCES_PASS'
            and qualification.get('phase') == 'COMPLETE'
            and qualification.get('original_framework_build') == 'PASS'
            and qualification.get('external_consumer_build') == 'PASS'
            and qualification.get('verified_runtime_observations') == result['verified_runtime_observations'],
            'Release requires the completed genuine compiler and EN/HE consumer proof')
    observation = qualification.get('execution_control', {})
    original_control = handoff.get('controller', {})
    controller = original_control.get('controller', {}) if isinstance(original_control, dict) else {}
    require(isinstance(observation, dict) and isinstance(original_control, dict)
            and isinstance(controller, dict) and observation == original_control
            and observation.get('schema') == SCHEMA
            and observation.get('source_sha') == before['head_sha']
            and set(controller) == {'repository', 'root', 'sha', 'tree', 'files'}
            and controller.get('repository') == contract['repository']
            and isinstance(controller.get('root'), str) and Path(controller['root']).is_absolute()
            and observation.get('controller') == {'repository': contract['repository'], **controller}
            and {key: controller.get(key) for key in ('sha', 'tree', 'files')} == contract['controller']
            and qualification.get('control_sha') == controller.get('sha')
            and observation.get('actual_runtime_assertions_removed') is False
            and observation.get('native_abi_verifiers_changed') is False
            and observation.get('retained_cache_grants_acceptance') is False,
            'Release split controller is not the original qualified controller')
    runner = CONTROL_PREFIX + 'run_application_split_compiler.py'
    require(runner in contract['controller']['files']
            and observation.get('actual_runner') == {
                'path': runner, 'sha256': contract['controller']['files'][runner]['sha256']},
            'Release split compiler dispatch differs')
    retained = qualification.get('retained_signed_consumer', {})
    consumer = retained.get('consumer_producer', {})
    consumer_local = consumer.get('local_execution', {})
    require(retained == result.get('retained_signed_consumer') == executed.get('retained_signed_consumer')
            and retained.get('framework_producer') == before['execution_identity']
            and consumer == executed.get('execution_identity')
            and consumer_local == executed.get('split_execution') == split.get('consumer_execution')
                == proofs['split-execution.json']
            and consumer.get('local_execution_sha256')
                == result['proof_files']['split-execution.json']['sha256']
            and consumer.get('producer_kind') == 'local-mac'
            and consumer.get('run_id') == contract['consumer']['execution_id']
            and consumer.get('source_sha') == before['head_sha']
            and consumer_local.get('schema') == SCHEMA
            and consumer_local.get('role') == 'consumer'
            and consumer_local.get('host') == contract['consumer']['host']
            and consumer_local.get('execution_id') == contract['consumer']['execution_id']
            and consumer_local.get('source') == contract['source']
            and consumer_local.get('controller') == {**contract['controller'], 'root': controller['root']}
            and consumer_local.get('compiler') == contract['compiler']
            and consumer_local.get('consumer') == contract['consumer']
            and consumer_local.get('contract_sha256') == canonical(contract)
            and consumer_local.get('handoff_sha256') == canonical(handoff)
            and consumer != before['execution_identity'],
            'Release cannot relabel the independent signed consumer')
    return {'status': 'ORIGINAL_COMPLETED_SPLIT_DEBUG_INPUT_VERIFIED',
            'source_sha': before['head_sha'], 'compiler': contract['compiler'],
            'consumer': contract['consumer'], 'new_native_or_release_acceptance': False}
