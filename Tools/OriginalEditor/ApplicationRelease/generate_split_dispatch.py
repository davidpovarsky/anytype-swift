"""Derive split dispatch from the reviewed original runner without editing it."""
import hashlib
import json
from pathlib import Path

BASE = '4a8049283c41cd72d08f22b66b58f0c2066b0c02'
ORIGINAL = 'Tools/OriginalEditor/ApplicationRelease/run_application_debug_requalification.py'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def generate(original_path, destination):
    raw = Path(original_path).read_bytes()
    original = raw.decode()
    start = original.index('def execute(args, receipt):')
    end = original.index('\n\ndef main():', start)
    header, body, main = original[:start], original[start:end], original[end:]
    consumer_at = body.index("    consumer = work / 'external-consumer'\n")
    quarantine_at = body.index('    # Preserve all real products/evidence but remove the original absolute path\n')
    build_at = body.index("    receipt['phase'] = 'EXTERNAL_BINARY_CONSUMER_BUILD'\n")
    final_at = body.index("    require(source_observation(root) == before, 'Tracked source closure changed during actual framework execution')\n")
    compiler = body[:consumer_at]
    replacements = [
        ("    root, evidence, work = args.root.resolve(), args.evidence.resolve(), args.work.resolve()\n",
         "    root, evidence, work = args.root.resolve(), args.evidence.resolve(), args.work.resolve()\n"
         "    from application_split_admission import admit_local_phase, prepare_compiler_preflight\n"
         "    admit_local_phase(args, 'compiler')\n"),
        ('    from application_debug_cache import observe_control\n',
         '    from application_split_admission import observe_control\n'),
        ('    from application_debug_cache import select_compiler_input\n',
         '    from application_split_admission import select_compiler_input\n'),
        ("    preflight = json.loads((evidence / 'preflight/preflight.json').read_text())\n",
         "    prepare_compiler_preflight(args, before, command)\n"
         "    preflight = json.loads((evidence / 'preflight/preflight.json').read_text())\n"),
    ]
    for before, after in replacements:
        assert compiler.count(before) == 1
        compiler = compiler.replace(before, after, 1)
    compiler += """    from application_split_admission import seal_compiler_handoff
    seal_compiler_handoff(args, receipt, before, profile, control, installation,
                         hanlin_before, derived, exported, exported_proof, dynamic,
                         clang_identity, oracle)
"""
    compiler_main = main.replace("'ACTUAL_ORIGINAL_FRAMEWORK_EXTERNAL_IMPORT_LINK_RESOURCES_PASS'} else 1",
                                 "'COMPILER_EXPORT_READY_RUNTIME_NOT_RUN'} else 1")
    assert compiler_main != main
    compiler_header_edits = [
        ('from application_clang_product_closure import ',
         'from application_split_clang_product_closure import '),
        ('from application_hanlin_clang import ',
         'from application_split_hanlin_clang import '),
        ('from application_native_simulator_signing import ',
         'from application_split_native_simulator_signing import '),
        ('from application_additional_native_seals import ',
         'from application_split_additional_native_seals import '),
    ]
    compiler_header = header
    for before, after in compiler_header_edits:
        assert compiler_header.count(before) == 1
        compiler_header = compiler_header.replace(before, after, 1)
    compiler_text = compiler_header + compiler + compiler_main

    consumer_setup = """def execute(args, receipt):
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
"""
    consumer_body = body[consumer_at:quarantine_at] + body[build_at:final_at]
    old_retain = "    receipt['retained_signed_consumer'] = retain_built_consumer(app, root, evidence, work, before)\n"
    new_retain = "    receipt['retained_signed_consumer'] = retain_split_consumer(app, root, evidence, work, context)\n"
    assert consumer_body.count(old_retain) == 1
    consumer_body = consumer_body.replace(old_retain, new_retain, 1)
    consumer_main = """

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
"""
    consumer_text = header + consumer_setup + consumer_body + '    consumer_end(args, context, receipt)\n' + consumer_main
    finalizer_setup = """def execute(args, receipt):
    root, evidence, work = args.root.resolve(), args.evidence.resolve(), args.work.resolve()
    from application_split_admission import prepare_finalization, observe_control
    from application_hanlin_input import verify as verify_hanlin
    from application_native_sdk_input import verify as verify_import_abi
    context = prepare_finalization(args, receipt)
    before, control = context['before'], context['control']
    installation, hanlin_before = context['installation'], context['hanlin_before']
    exported, exported_proof = context['exported'], context['exported_proof']
"""
    finalizer_main = """

def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ['root', 'evidence', 'work', 'control-root', 'archive', 'transport', 'import-abi-receipt']:
        parser.add_argument('--' + name, required=True, type=Path)
    for name in ['transport-sha256', 'handoff-sha256', 'result-sha256', 'import-abi-sha256']:
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    args.evidence.mkdir(parents=True, exist_ok=False)
    receipt = {'schema': 1, 'status': 'FAIL', 'phase': 'COMPILER_FINALIZATION_ADMISSION',
               'finalization_started_at': timestamp()}
    def interrupt(signum, frame):
        raise InterruptedError('CI signal ' + str(signum))
    signal.signal(signal.SIGTERM, interrupt)
    signal.signal(signal.SIGINT, interrupt)
    try:
        execute(args, receipt)
    except BaseException as error:
        receipt.update(status='FAIL', error_type=type(error).__name__, error=str(error))
    finally:
        receipt['finished_at'] = timestamp()
        write(args.evidence / 'execution.json', receipt)
        if receipt.get('distribution') and receipt['status'] == 'ACTUAL_ORIGINAL_FRAMEWORK_EXTERNAL_IMPORT_LINK_RESOURCES_PASS':
            write(Path(receipt['distribution']) / 'QUALIFICATION.json', receipt)
    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0 if receipt['status'] == 'ACTUAL_ORIGINAL_FRAMEWORK_EXTERNAL_IMPORT_LINK_RESOURCES_PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
"""
    finalizer_text = header + finalizer_setup + body[final_at:] + finalizer_main
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    (destination / 'run_application_split_compiler.py').write_text(compiler_text)
    (destination / 'run_application_split_consumer.py').write_text(consumer_text)
    (destination / 'run_application_split_finalize.py').write_text(finalizer_text)
    manifest = {'schema': 'otzaria.original-editor.split-dispatch-inverse/1',
        'original_source': BASE, 'original_path': ORIGINAL, 'original_sha256': sha(raw),
        'historical_frontends_modified': False, 'original_compiler_assertions_removed': False,
        'original_consumer_runtime_assertions_removed': False,
        'moved_to_compiler_finalization': body[final_at:],
        'compiler': {'sha256': sha(compiler_text.encode()), 'prefix_edits': [list(x) for x in replacements],
                     'native_profile_import_edits': [list(x) for x in compiler_header_edits],
                     'original_prefix_end': consumer_at, 'original_main_sha256': sha(main.encode())},
        'consumer': {'sha256': sha(consumer_text.encode()), 'retention_dispatch': [old_retain, new_retain],
                     'source_ranges': [[consumer_at, quarantine_at], [build_at, final_at]]},
        'finalizer': {'sha256': sha(finalizer_text.encode()), 'original_final_assertions_sha256': sha(body[final_at:].encode())},
        'unchanged_helper_prefix_sha256': sha(header.encode()),
        'original_execute_sha256': sha(body.encode()),
        'original_runtime_suffix_sha256': sha(body[body.index("    receipt['phase'] = 'ACTUAL_EXTERNAL_RESOURCE_RUNTIME'\n"):final_at].encode())}
    (destination / 'SPLIT_DISPATCH_INVERSE.json').write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
    return manifest


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--original', required=True, type=Path)
    p.add_argument('--destination', required=True, type=Path)
    args = p.parse_args()
    value = generate(args.original, args.destination)
    print(json.dumps({k: value[k] for k in ('schema', 'original_source', 'original_sha256',
                                        'original_runtime_suffix_sha256')}, indent=2))
