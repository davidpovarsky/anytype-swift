#!/usr/bin/env python3
"""Run the already-signed original Release consumer on its declared second Mac."""
import argparse
import copy
import json
import os
from pathlib import Path
import signal
import sys

sys.dont_write_bytecode = True
from application_release_cross_mac_runtime import (
    SCHEMA, SOURCE, FAILED, ANCHOR_SHA, anchor, canonical, capture_runtime,
    check_oracles, digest, make_runtime_execution, observe_checkout, pack,
    read, read_exact, reject_fallbacks, require, tree_inventory, unpack,
    validate_failure, validate_handoff, verify_control, write_new)
from release_contract import timestamp, write
from release_process import GROUPS, command, group_alive
from run_application_split_simulator_native_postbuild import (
    actual_resource_runs, preflight, cleanup_owned_simulator)


def execute(args, receipt):
    a = anchor()
    handoff = read_exact(args.handoff, args.handoff_sha256)
    contract = validate_handoff(handoff, a)
    control = verify_control(args.control_root, contract)
    root = args.root
    require(root.resolve(strict=True) == root and root.is_absolute(),
            'Receiver source must be a physical existing checkout')
    require(not any(os.environ.get(k) for k in
            ('GITHUB_SHA', 'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT',
             'OTZARIA_LOCAL_EXECUTION', 'OTZARIA_LOCAL_EXECUTION_SHA256')),
            'A cross-Mac runtime cannot borrow another execution environment')
    sys.path.insert(0, str(root / 'Tools/OriginalEditor'))
    sys.path.insert(0, str(root / 'Tools/OriginalEditor/SharedRuntime'))
    source_before = observe_checkout(root, contract, 'consumer')
    oracle = check_oracles(root, a)
    execution = make_runtime_execution(root, args.evidence, args.work, control,
                                       contract, args.handoff_sha256)
    args._execution = execution
    args._contract = contract
    args._control = control
    args._source_before = source_before
    write_new(args.evidence / 'runtime-source-before.json', source_before)
    write_new(args.evidence / 'HANDOFF.json', handoff)
    transport = read_exact(args.transport, handoff['transport_sha256'])
    require(transport['archive_sha256'] == handoff['archive_sha256'],
            'Runtime archive changed from its original packet')
    restored = unpack(args.archive, transport, args.work / 'received')
    write_new(args.evidence / 'transport-restored.json', restored)
    received = args.work / 'received'
    failed = validate_failure(a, received / 'proof')
    app = received / 'OriginalEditorConsumer.app'
    require(tree_inventory(app) == a['consumer_inventory'],
            'Received signed consumer differs from the exact actual Mac1 bytes/modes')
    for name, row in a['resource_files'].items():
        require(digest(received / 'source' / name) == row['sha256']
                and (received / 'source' / name).read_bytes() == (root / name).read_bytes(),
                'Transported and independently committed resource oracle differ')
    reject_fallbacks(contract)
    derived = Path(handoff['original_producer_derived'])
    require(derived == Path(a['original_work']) / 'producer-derived' and not derived.exists(),
            'Runtime fallback guard must retain the actual original compiler path')
    receipt.update(schema=SCHEMA, source_sha=SOURCE, source_tree=a['source_tree'],
        run_id=execution['execution_id'], run_attempt='1',
        runtime_execution=execution, compiled_owner=a['compiled_owner'],
        export_consumer_owner=a['export_consumer_owner'], failed_execution_sha256=FAILED,
        handoff_sha256=args.handoff_sha256, contract_sha256=canonical(contract),
        archive_sha256=transport['archive_sha256'],
        transport_sha256=handoff['transport_sha256'],
        consumer_inventory_sha256=canonical(a['consumer_inventory']),
        framework_builds=0, consumer_builds=0, exports_replayed=0,
        original_framework_build='PASS_RETAINED_ORIGINAL_MAC1',
        external_consumer_build='PASS_RETAINED_ORIGINAL_MAC1',
        native_editor_ui_tests=0, verified_runtime_observations=[])
    command(['codesign', '--verify', '--strict', str(app)], root, args.evidence,
            'transported-consumer-signature', 30)
    receipt['signature_verified'] = True
    checked = preflight(root, args.evidence, execution, 'iphonesimulator')
    require(all(checked[k] == failed['preflight'][k] for k in ('xcode', 'swift', 'sdk')),
            'Actual second-Mac toolchain differs from the compiled Release toolchain')
    receipt.update(preflight=checked, xcode=checked['xcode'], swift=checked['swift'], sdk=checked['sdk'],
                   phase='ACTUAL_RELEASE_EXTERNAL_RESOURCE_RUNTIME')
    write(args.evidence / 'execution.json', receipt)
    with capture_runtime(root, args.evidence, execution, control, checked, handoff) as capture:
        receipt['capture_identity'] = capture
        write(args.evidence / 'execution.json', receipt)
        actual_resource_runs(root, args.evidence, derived, app, checked, oracle, receipt)
    require(len(receipt['verified_runtime_observations']) == 2
            and {v['language'] for v in receipt['verified_runtime_observations']} == {'en', 'he'}
            and all(v['status'] == 'ACTUAL_IMPORT_LINK_RESOURCE_RUNTIME_PASS'
                    for v in receipt['verified_runtime_observations']),
            'Both original Release EN/HE observations are mandatory')
    receipt.update(status='ACTUAL_CROSS_MAC_RELEASE_RESOURCE_RUNTIME_PASS',
                   phase='RUNTIME_COMPLETE_FINALIZATION_REQUIRED',
                   SDK_qualification='NOT_GRANTED_REQUIRES_ORIGINAL_MAC1_OWNERSHIP_AND_PACKAGE')


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ('root', 'evidence', 'work', 'control-root', 'handoff', 'transport', 'archive'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--handoff-sha256', required=True)
    args = p.parse_args()
    receipt = {'schema': SCHEMA, 'status': 'FAIL', 'phase': 'SOURCE_AND_TRANSPORT_ADMISSION',
               'started_at': timestamp(), 'framework_builds': 0, 'consumer_builds': 0,
               'exports_replayed': 0, 'verified_runtime_observations': []}
    def interrupt(signum, frame):
        raise InterruptedError('Owned cross-Mac runtime signal ' + str(signum))
    signal.signal(signal.SIGTERM, interrupt)
    signal.signal(signal.SIGINT, interrupt)
    try:
        execute(args, receipt)
    except BaseException as error:
        receipt.update(status='FAIL', error_type=type(error).__name__, error=str(error))
    finally:
        if hasattr(args, '_execution'):
            try:
                cleanup = cleanup_owned_simulator(args.root, args.evidence, args._execution)
                write(args.evidence / 'owned-simulator-cleanup.json', cleanup)
                receipt['owned_simulator_cleanup'] = cleanup
            except BaseException as error:
                receipt.update(status='FAIL', cleanup_error=str(error))
            try:
                a = anchor()
                source_after = observe_checkout(args.root, args._contract, 'consumer')
                require(source_after == args._source_before
                        and verify_control(args.control_root, args._contract) == args._control,
                        'Original receiver source/controller changed')
                write_new(args.evidence / 'runtime-source-after.json', source_after)
                require(tree_inventory(args.work / 'received/OriginalEditorConsumer.app') == a['consumer_inventory'],
                        'Signed consumer changed during actual resource execution')
                reject_fallbacks(args._contract)
                require(all(not group_alive(g) for g in GROUPS),
                        'An owned runtime command group remains')
                receipt['owned_command_groups_drained'] = True
            except BaseException as error:
                receipt.update(status='FAIL', final_observation_error=str(error))
            receipt['finished_at'] = timestamp()
            write(args.evidence / 'execution.json', receipt)
    if receipt['status'] == 'ACTUAL_CROSS_MAC_RELEASE_RESOURCE_RUNTIME_PASS':
        try:
            require(receipt['owned_simulator_cleanup']['status'] == 'PASS'
                    and receipt['owned_simulator_cleanup']['owned_simulator_removed'] is True,
                    'The actual receiving-Mac simulator has not been removed')
            returned = pack(args.evidence, args.work / 'runtime-return.zip')
            write_new(args.work / 'RUNTIME-RETURN-TRANSPORT.json', returned)
        except BaseException as error:
            receipt.update(status='FAIL', phase='RETURN_PACKAGING',
                           error_type=type(error).__name__, error=str(error))
            write(args.evidence / 'execution.json', receipt)
    print(json.dumps({k: receipt.get(k) for k in
        ('status', 'phase', 'run_id', 'error', 'framework_builds', 'consumer_builds',
         'exports_replayed', 'finished_at')}, indent=2))
    return 0 if receipt['status'] == 'ACTUAL_CROSS_MAC_RELEASE_RESOURCE_RUNTIME_PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
