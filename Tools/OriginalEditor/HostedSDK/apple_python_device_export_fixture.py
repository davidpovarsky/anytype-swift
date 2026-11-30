#!/usr/bin/env python3
"""One actual prepared-source Python device export; never SDK acceptance."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source-root', required=True)
parser.add_argument('--work-dir', required=True)
parser.add_argument('--evidence-dir', required=True)
parser.add_argument('--owned-path', action='append', required=True,
                    help='Count all earlier fixture work and the shared private evidence root')
args = parser.parse_args()
ROOT = Path(args.source_root).resolve(strict=True)
TOOLS = ROOT / 'Tools/OriginalEditor'
WORK = Path(args.work_dir).absolute()
OUT = Path(args.evidence_dir).absolute()
OWNED_PATHS = [WORK, OUT] + [Path(value).absolute() for value in args.owned_path]
RESERVE = 2 * 1024**3
BUDGET = 128 * 1024**2
NAME = 'Python.framework'
PASS = 'PASS_ONE_ACTUAL_PYTHON_DEVICE_EXPORT'
PINS = {
    'hosted_python_device_export.py': '2ee65d10bde6a9e30c2dcc60a99605ac4360d583a9e82b9d0f2f3f5429c2b630',
    'HostedSDK/native-python-device-export.json': '9f7147cbb5f6f37581f0ec6b085bb7797319b0688a73ca29f98cb9bb45f900f4',
    'hosted_native_device_export.py': '34a4c553191c0c0302aa431bb1b30c6503ec6656a5a9f8a399345761a0a8a9a1',
    'hosted_native_simulator_signing.py': '64df0a4624ecf0a04fb1a6fe2d025eedad596d13cf7e1454022bf1f5487cbec2',
    'HostedRelease/release_signing.py': 'da2933575783c6e5c620b24aaf0629be5e03e96a9235d77fdc69f559109f55ec',
    'HostedRelease/release_process.py': '26cd7d8d713d5c84c21a5b35afca3d5c7bd00dab796cc13a5a9510457162d503',
}


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def require(value, message):
    if not value:
        raise AssertionError(message)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write('\n')


def measure_capacity():
    files = {}
    for root in OWNED_PATHS:
        candidates = [root] if root.is_file() else root.rglob('*') if root.exists() else []
        for path in candidates:
            if path.is_file() and not path.is_symlink():
                files[str(path.resolve())] = path.stat().st_size
    owned = sum(files.values())
    free = shutil.disk_usage(ROOT).free
    return {'combined_owned_bytes': owned, 'free_bytes': free,
            'required_free_bytes': RESERVE + max(0, BUDGET - owned),
            'admissible': owned <= BUDGET and free >= RESERVE + max(0, BUDGET - owned)}


def capacity(additional_bytes=0):
    require(type(additional_bytes) is int and additional_bytes >= 0,
            'Invalid projected Python fixture allocation')
    value = measure_capacity()
    require(value['combined_owned_bytes'] <= BUDGET,
            'Combined newly scoped device fixture budget exceeded')
    require(value['combined_owned_bytes'] + additional_bytes <= BUDGET,
            'Projected Python fixture or copy phase exceeds the combined device budget')
    require(value['admissible'], 'Measured Apple-host reserve reached')
    value.update(reserved_next_write_bytes=additional_bytes,
                 projected_owned_bytes=value['combined_owned_bytes'] + additional_bytes)
    return value


SOURCE_PATHS = set('Tools/OriginalEditor/' + name for name in PINS)
SOURCE_PATHS.update('Tools/OriginalEditor/' + name for name in [
    'amplitude_simulator_signing.py', 'amplitude_simulator_signing.json',
    'framework_products.py', 'framework_profile.py', 'pbx_source.py', 'product_inventory.py',
    'clang_product_closure.py', 'generated_import_source.py', 'local_execution.py',
    'HostedRelease/release_contract.py', 'HostedSDK/native-simulator-signing.json'])
SOURCE_PATHS.update([
    'Tools/Hanlin/source.json', 'Tools/Hanlin/prepare_sdk.py',
    'Tools/Hanlin/assistant_native_artifacts.json',
    'Dependencies/Hanlin/.pinkha-source.json',
    'Dependencies/Hanlin/Packages/IOSSystemLite/Package.swift'])


def sources():
    values = {}
    for name in sorted(SOURCE_PATHS):
        path = ROOT / name
        require(path.is_file() and not path.is_symlink()
                and path.resolve().is_relative_to(ROOT), 'Missing/aliased same-source helper: ' + name)
        values[name] = {'bytes': path.stat().st_size, 'sha256': sha(path)}
    return values


build = (ROOT / 'build').resolve(strict=True)
require(WORK.resolve().is_relative_to(build) and OUT.resolve().is_relative_to(build)
        and not WORK.resolve().is_relative_to(OUT.resolve())
        and not OUT.resolve().is_relative_to(WORK.resolve()),
        'Python work/evidence must be separate original-source build children')
for path in [WORK, OUT]:
    current = path
    while current != ROOT:
        require(not current.is_symlink() and current.parent != current,
                'Python fixture output has an aliased parent')
        current = current.parent
require(not WORK.exists() and not OUT.exists(), 'Exclusive Python fixture output already exists')
require(sys.version_info >= (3, 11), 'Existing Python3.11+ required by original helpers')
require(all(sha(TOOLS / name) == pin for name, pin in PINS.items()),
        'Reviewed Python fixture source differs')
budget_contract = json.loads((TOOLS / 'HostedSDK/native-python-device-export.json').read_bytes())
framework_bytes = sum(row['bytes'] for row in budget_contract['profile']['files'].values())
require(framework_bytes == 7903903 and len(budget_contract['profile']['files']) == 287,
        'Pinned Python framework allocation inventory differs')
# Two independent copies and four helper-retained states are each bounded by
# the complete original framework. The separate 8 MiB allowance covers the
# added signature, source/metadata inventories, command logs and all receipts.
allocation = {'original_framework_bytes': framework_bytes,
              'copy_or_retention_count': 6,
              'framework_copy_bound_bytes': 6 * framework_bytes,
              'signature_and_evidence_allowance_bytes': 8 * 1024**2,
              'complete_fixture_reservation_bytes': 6 * framework_bytes + 8 * 1024**2}
initial_capacity = capacity(allocation['complete_fixture_reservation_bytes'])
WORK.mkdir(parents=True)
OUT.mkdir(parents=True)
result = {'schema': 'otzaria.actual-prepared-python-device-export-fixture/1',
          'scope': 'ONE_SOURCE_PINNED_PYTHON_DEVICE_EXPORT_FIXTURE_ONLY',
          'status': 'STARTED', 'started_at': now(),
          'python': sys.executable, 'python_version': sys.version,
          'helper_hashes': PINS, 'runner_sha256': sha(Path(__file__)),
          'source_root': str(ROOT), 'work_dir': str(WORK), 'evidence_dir': str(OUT),
          'counted_owned_paths': list(map(str, OWNED_PATHS)),
          'capacity_before': initial_capacity, 'pre_output_allocation': allocation,
          'positives': [], 'positive_count': 0, 'negative_control_count': 0,
          'prior_two_device_fixture_replayed': False,
          'sdk_qualified': False, 'release_accepted': False, 'consumer_executed': False,
          'compiler_executed': False, 'simulator_executed': False, 'testflight_uploaded': False,
          'downloads_performed': 0, 'bitcode_transformations': 0, 'plist_changes': 0}
try:
    initial_sources = sources()
    write(OUT / 'SOURCE_INPUTS.json', initial_sources)
    sys.path.insert(0, str(TOOLS))
    sys.path.insert(0, str(TOOLS / 'HostedRelease'))
    import hosted_python_device_export as python_export
    from framework_products import copy_product, framework_closure
    from release_process import command as original_command

    contract = python_export.read_profile(ROOT)
    result['actual_source_binding'] = python_export.source_identity(ROOT, contract)
    prepared = ROOT / 'Dependencies/Hanlin' / contract['prepared_framework_path']
    require(prepared.resolve(strict=True).is_relative_to((ROOT / 'Dependencies/Hanlin').resolve(strict=True)),
            'Prepared Python framework escapes the genuine Hanlin snapshot')
    prepared_before = framework_closure(prepared)
    write(OUT / 'PREPARED_SOURCE_BEFORE.json', prepared_before)
    result['prepared_framework_path'] = str(prepared)
    result['prepared_source_before_sha256'] = sha(OUT / 'PREPARED_SOURCE_BEFORE.json')

    products, exported = WORK / 'products', WORK / 'distribution'
    original, target = products / NAME, exported / 'Frameworks' / NAME
    capacity(2 * framework_bytes)
    for destination in [original, target]:
        # The unchanged original copier materializes distinct owned files and
        # preserves the actual prepared directory metadata, not ZIP assumptions.
        copy_product(prepared, destination, ROOT / 'Dependencies/Hanlin')
    original_before = framework_closure(original)
    require(original_before == prepared_before and framework_closure(target) == prepared_before,
            'Actual prepared Python bytes or metadata differ after copying')
    write(OUT / 'ACTUAL_PRODUCT_INPUT.json', original_before)

    def command(arguments, cwd, evidence, name, timeout):
        capacity()
        return original_command(arguments, cwd, evidence, name, timeout)

    capacity(4 * framework_bytes + 4 * 1024**2)
    receipt = python_export.prepare_python_device_export(ROOT, products, exported, OUT, command)
    require(receipt['status'] == 'PASS_EXACT_PYTHON_DEVICE_CONTAINER_AND_ORIGINAL_SEAL'
            and receipt['original_producer_unchanged'] is True
            and receipt['complete_upstream_fat_retained'] is True
            and receipt['original_release_sealer_unchanged'] is True
            and receipt['native_post_signature'] == 'PASS'
            and receipt['bitcode_transformations'] == receipt['plist_changes'] == 0
            and all(receipt[name] is False for name in
                    ['sdk_qualification', 'consumer_qualification', 'app_store_acceptance']),
            'Actual Python device export did not complete the original assertions')
    receipt_path = OUT / 'native-device-Python-export.json'
    require(json.loads(receipt_path.read_bytes()) == json.loads(json.dumps(receipt)),
            'Returned Python receipt differs from retained JSON values')
    prepared_after = framework_closure(prepared)
    require(prepared_after == prepared_before, 'Actual prepared Python source changed during the fixture')
    require(framework_closure(original) == original_before, 'Actual original Python producer changed')
    require(sources() == initial_sources, 'Python fixture source inputs changed')
    write(OUT / 'PREPARED_SOURCE_AFTER.json', prepared_after)
    command_receipts = [
        {'path': str(path), 'bytes': path.stat().st_size, 'sha256': sha(path)}
        for path in sorted(OUT.glob('*.command.json'))]
    require(command_receipts, 'Actual original Release command receipts are absent')
    result.update(status=PASS, positive_count=1,
                  positives=[{'framework': NAME, 'status': receipt['status'],
                              'receipt_path': str(receipt_path), 'receipt_sha256': sha(receipt_path),
                              'original_release_sealer_unchanged': True}],
                  actual_command_receipts=command_receipts,
                  prepared_source_after_sha256=sha(OUT / 'PREPARED_SOURCE_AFTER.json'),
                  prepared_source_unchanged=True, original_producer_unchanged=True,
                  source_inputs_unchanged=True)
except BaseException as error:
    result.update(status='FAIL_PRESERVED_PYTHON_DEVICE_FIXTURE',
                  error_type=type(error).__name__, error=str(error))
    raise
finally:
    result['finished_at'] = now()
    completion_failure = None
    try:
        result['capacity_after'] = measure_capacity()
    except BaseException as error:
        result['capacity_after'] = {'admissible': False,
            'measurement_error_type': type(error).__name__, 'measurement_error': str(error)}
    if not result['capacity_after']['admissible']:
        result['completion_capacity_guard'] = 'FAILED_NO_FURTHER_EXECUTION_AUTHORIZED'
        if result['status'] == PASS:
            completion_failure = RuntimeError('Final Python fixture capacity guard is inadmissible')
            result.update(status='FAIL_COMPLETION_CAPACITY_GUARD',
                          error_type=type(completion_failure).__name__, error=str(completion_failure))
    write(OUT / 'RESULT.json', result)
    print(json.dumps(result, indent=2, sort_keys=True), flush=True)
    if completion_failure is not None:
        raise completion_failure
