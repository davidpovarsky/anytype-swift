#!/usr/bin/env python3
"""Source-pinned Apple two-device fixture with explicit owned paths; never SDK acceptance."""
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import struct
import sys
import zipfile

sys.dont_write_bytecode = True
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source-root', required=True)
parser.add_argument('--work-dir', required=True)
parser.add_argument('--evidence-dir', required=True)
parser.add_argument('--libssh2-archive', required=True)
parser.add_argument('--openssl-archive', required=True)
parser.add_argument('--existing-pure-proof')
parser.add_argument('--owned-path', action='append', default=[],
                    help='Additional already-owned files/directories counted in the unchanged 128MiB scope')
args = parser.parse_args()
ROOT = Path(args.source_root).resolve(strict=True)
TOOLS = ROOT / 'Tools/OriginalEditor'
WORK = Path(args.work_dir).absolute()
OUT = Path(args.evidence_dir).absolute()
ARCHIVE_PATHS = {
    'libssh2.framework': Path(args.libssh2_archive).resolve(strict=True),
    'openssl.framework': Path(args.openssl_archive).resolve(strict=True),
}
OWNED_PATHS = [WORK, OUT] + [Path(value).absolute() for value in args.owned_path]
RESERVE = 2 * 1024**3
BUDGET = 128 * 1024**2
PINS = {
    'hosted_native_device_export.py': '34a4c553191c0c0302aa431bb1b30c6503ec6656a5a9f8a399345761a0a8a9a1',
    'HostedSDK/native-device-exports.json': '192fdd22d2027a86860f024fef212a1c952bc49146aeb2b2c532670b4b1213b9',
    'hosted_libssh2_bitcode.py': '27048f09af1cb590d808d5afbb8b00219a3f5cf3cab0429f7d2e1233e219fcd0',
    'hosted_native_simulator_signing.py': '64df0a4624ecf0a04fb1a6fe2d025eedad596d13cf7e1454022bf1f5487cbec2',
    'HostedRelease/release_signing.py': 'da2933575783c6e5c620b24aaf0629be5e03e96a9235d77fdc69f559109f55ec',
    'HostedRelease/release_process.py': '26cd7d8d713d5c84c21a5b35afca3d5c7bd00dab796cc13a5a9510457162d503',
}

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def require(value, message):
    if not value:
        raise AssertionError(message)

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
            'required_free_bytes': RESERVE + max(0, BUDGET-owned),
            'admissible': owned <= BUDGET and free >= RESERVE + max(0, BUDGET-owned)}

def capacity(additional_bytes=0):
    require(type(additional_bytes) is int and additional_bytes >= 0,
            'Invalid projected fixture allocation')
    value = measure_capacity()
    require(value['combined_owned_bytes'] <= BUDGET, 'Combined newly scoped fixture budget exceeded')
    require(value['combined_owned_bytes'] + additional_bytes <= BUDGET,
            'Projected complete fixture or copy phase exceeds the combined newly scoped budget')
    require(value['admissible'], 'Measured Mac/Apple-host reserve reached')
    value.update(reserved_next_write_bytes=additional_bytes,
                 projected_owned_bytes=value['combined_owned_bytes'] + additional_bytes)
    return value

SOURCE_PATHS = set('Tools/OriginalEditor/'+name for name in PINS)
SOURCE_PATHS.update('Tools/OriginalEditor/'+name for name in [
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
        path = ROOT/name
        require(path.is_file() and not path.is_symlink()
                and path.resolve().is_relative_to(ROOT), 'Missing/aliased same-source helper: '+name)
        values[name] = {'bytes': path.stat().st_size, 'sha256': sha(path)}
    return values

build = (ROOT/'build').resolve(strict=True)
require(WORK.resolve().is_relative_to(build) and OUT.resolve().is_relative_to(build)
        and not WORK.resolve().is_relative_to(OUT.resolve())
        and not OUT.resolve().is_relative_to(WORK.resolve()),
        'Work/evidence must be separate original-source build children')
for path in [WORK, OUT]:
    current = path
    while current != ROOT:
        require(not current.is_symlink() and current.parent != current,
                'Fixture output has an aliased parent')
        current = current.parent
require(not WORK.exists() and not OUT.exists(), 'Exclusive fixture work/evidence already exists')
require(sys.version_info >= (3, 11), 'Existing Python3.11+ required by original helpers')
require(all(sha(TOOLS/name) == pin for name, pin in PINS.items()), 'Reviewed fixture source differs')
budget_profiles = json.loads((TOOLS/'HostedSDK/native-device-exports.json').read_bytes())['profiles']
framework_bytes = {name: sum(row['bytes'] for row in profile['files'].values())
                   for name, profile in budget_profiles.items()}
require(framework_bytes == {'libssh2.framework': 2100579, 'openssl.framework': 4212713},
        'Pinned framework allocation inventory differs')
# Each positive has two framework copies and four retained states. The three
# negative pairs and final dangling-output copy add seven libssh2 copies.
# Selected/stripped states are smaller than the original framework bound. The
# separate 12 MiB allowance covers strip output, signatures, profile clones,
# source inventories, command logs, JSON receipts, and the final result.
allocation = {'original_framework_bytes': framework_bytes,
              'positive_copy_or_retention_count_per_framework': 6,
              'negative_libssh2_copy_count': 7,
              'framework_copy_bound_bytes': 6 * sum(framework_bytes.values())
                  + 7 * framework_bytes['libssh2.framework'],
              'strip_signature_and_evidence_allowance_bytes': 12 * 1024**2}
allocation['complete_fixture_reservation_bytes'] = (
    allocation['framework_copy_bound_bytes']
    + allocation['strip_signature_and_evidence_allowance_bytes'])
initial_capacity = capacity(allocation['complete_fixture_reservation_bytes'])
WORK.mkdir(parents=True)
OUT.mkdir(parents=True)
result = {'scope': 'TWO_SOURCE_PINNED_DEVICE_EXPORT_FIXTURES_ONLY', 'started_at': now(),
          'python': sys.executable, 'python_version': sys.version, 'helper_hashes': PINS,
          'runner_sha256': sha(Path(__file__)), 'source_root': str(ROOT),
          'work_dir': str(WORK), 'evidence_dir': str(OUT),
          'counted_owned_paths': list(map(str, OWNED_PATHS)),
          'capacity_before': initial_capacity, 'pre_output_allocation': allocation,
          'sdk_qualified': False, 'release_accepted': False, 'consumer_executed': False,
          'compiler_executed': False, 'simulator_executed': False, 'testflight_uploaded': False,
          'positives': [], 'negative_controls': [], 'status': 'STARTED'}
try:
    initial_sources = sources()
    write(OUT/'SOURCE_INPUTS.json', initial_sources)
    sys.path.insert(0, str(TOOLS))
    sys.path.insert(0, str(TOOLS/'HostedRelease'))
    import hosted_native_device_export as device
    import hosted_libssh2_bitcode as bitcode
    from framework_products import framework_closure
    from release_process import command as original_command

    def command(arguments, cwd, evidence, name, timeout):
        capacity()
        return original_command(arguments, cwd, evidence, name, timeout)

    contract = device.read_profiles(ROOT)
    result['actual_source_binding'] = device.source_identity(ROOT, contract)
    if args.existing_pure_proof:
        prior_proof = Path(args.existing_pure_proof).resolve(strict=True)
        require(sha(prior_proof) == 'a3469e3ef6209905e64ef70b1571c88a57af2ef926212f9928bf20117ed0e7b4',
                'Reused actual pure-verifier receipt differs')
        proof = json.loads(prior_proof.read_bytes())
        require(proof['status'] == 'EXACT_LLVM_REMOVAL_RUNTIME_AND_LINKEDIT_PRESERVED_UNSEALED'
                and proof['before']['sha256'] == bitcode.BEFORE_SHA256
                and proof['after']['sha256'] == bitcode.AFTER_SHA256
                and proof['signing_executed'] is False and proof['sdk_qualified'] is False,
                'Reused pure receipt belongs to another operation')
        result['prior_actual_pure_proof'] = {
            'source_receipt': str(prior_proof), 'sha256': sha(prior_proof),
            'same_verifier_sha256': PINS['hosted_libssh2_bitcode.py'],
            'status': proof['status'], 'reused_without_execution': True}
    original_thin = observed_stripped = positive_tool_path = None
    archives = {}
    archive_inputs = {}
    for name, profile in contract['profiles'].items():
        short = profile['executable']
        archive = ARCHIVE_PATHS[name]
        require(sha(archive) == profile['artifact']['checksum'], 'Retained upstream device archive differs')
        archives[name] = archive
        archive_inputs[str(archive)] = {'bytes': archive.stat().st_size, 'sha256': sha(archive)}
    write(OUT/'ORIGINAL_ARCHIVE_INPUTS.json', archive_inputs)

    def extract_original(name, target):
        capacity(framework_bytes[name])
        profile = contract['profiles'][name]
        short = profile['executable']
        identifier = 'ios-arm64_arm64e' if short == 'libssh2' else 'ios-arm64'
        prefix = short+'.xcframework/'+identifier+'/'+name+'/'
        with zipfile.ZipFile(archives[name]) as archive:
            entries = [entry for entry in archive.infolist() if entry.filename.startswith(prefix)]
            require(entries, 'Missing original device framework')
            target.mkdir(parents=True)
            for entry in entries:
                relative = entry.filename[len(prefix):]
                require(not PurePosixPath(relative).is_absolute() and '..' not in PurePosixPath(relative).parts,
                        'Unexpected upstream member path')
                path = target/relative if relative else target
                mode = stat.S_IMODE(entry.external_attr >> 16)
                if entry.is_dir():
                    path.mkdir(parents=True, exist_ok=True)
                    os.chmod(path, mode)
                else:
                    require(stat.S_ISREG(entry.external_attr >> 16), 'Unexpected original alias')
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open('xb') as stream:
                        stream.write(archive.read(entry))
                    os.chmod(path, mode)

    def pair(folder, name, copy_from=None):
        capacity(2 * framework_bytes[name])
        products, exported, evidence = folder/'products', folder/'distribution', OUT/folder.name
        products.mkdir(parents=True)
        (exported/'Frameworks').mkdir(parents=True)
        evidence.mkdir()
        for target in [products/name, exported/'Frameworks'/name]:
            if copy_from is None:
                extract_original(name, target)
            else:
                shutil.copytree(copy_from, target, copy_function=shutil.copy2)
        return products, exported, evidence

    positive_sources = {}
    positive_source_metadata = {}
    for name in ['libssh2.framework', 'openssl.framework']:
        short = contract['profiles'][name]['executable']
        products, exported, evidence = pair(WORK/('positive-'+short), name)
        original = products/name
        positive_sources[name] = original
        positive_source_metadata[name] = framework_closure(original)
        capacity(4 * framework_bytes[name] + 3 * 1024**2)
        receipt = device.prepare_native_device_export(ROOT, products, exported, evidence, name, command)
        require(receipt['status'] == 'PASS_CONSTRAINED_ORIGINAL_NATIVE_DEVICE_EXPORT'
                and receipt['original_producer_unchanged'] is True
                and receipt['native_post_signature'] == 'PASS', 'Unexpected positive export status')
        if name == 'libssh2.framework':
            selected = contract['profiles'][name]['selected_arm64']
            original_fat = (original/'libssh2').read_bytes()
            original_thin = original_fat[selected['offset']:selected['offset']+selected['bytes']]
            observed_stripped = (evidence/'native-device-libssh2-apple-stripped-arm64.bin').read_bytes()
            positive_tool_path = receipt['device_packaging']['apple_tool']['path']
            proof_path = OUT/'ACTUAL_CURRENT_BITCODE_PRESERVATION.json'
            write(proof_path, receipt['device_packaging']['runtime_preservation'])
            result['current_actual_bitcode_proof'] = {
                'source_receipt': str(proof_path), 'sha256': sha(proof_path),
                'performed_inside_actual_device_export': True}
        receipt_path = evidence/('native-device-'+short+'-export.json')
        result['positives'].append({'framework': name, 'status': receipt['status'],
            'receipt_path': str(receipt_path), 'receipt_sha256': sha(receipt_path),
            'original_producer_unchanged': True, 'original_release_sealer_unchanged': True})

    # These controls execute only pure validators or pre-write refusal paths.
    # Actual Apple commands above are not replaced or simulated.
    def refused(label, operation, expected):
        capacity()
        try:
            operation()
        except (ValueError, RuntimeError) as error:
            require(expected in str(error), 'Unexpected refusal for '+label+': '+str(error))
            result['negative_controls'].append({'case': label, 'status': 'PASS_EXPECTED_REFUSAL',
                'error_type': type(error).__name__, 'error': str(error), 'native_invocations': 0})
        else:
            raise AssertionError('Negative control unexpectedly accepted: '+label)

    def changed(raw, offset, replacement):
        value = bytearray(raw)
        value[offset:offset+len(replacement)] = replacement
        return bytes(value)

    refused('runtime-code-mutation', lambda: bitcode.verify(original_thin,
        changed(observed_stripped, 30476, bytes([observed_stripped[30476]^1]))),
        'Runtime code/data or retained header/segment padding changed')
    refused('vacated-command-padding', lambda: bitcode.verify(original_thin,
        changed(observed_stripped, 1624, b'\x01')), 'Vacated command padding contains new data')
    refused('wrong-fixup-segment-count', lambda: bitcode.verify(original_thin,
        changed(observed_stripped, 262144+32, struct.pack('<I', 5))),
        'Fixups do not match actual segment membership')
    refused('changed-import-string', lambda: bitcode.verify(original_thin,
        changed(observed_stripped, 262144+812, bytes([observed_stripped[262144+812]^1]))),
        'Chained runtime starts, targets, imports, or strings changed')
    refused('wrong-relocated-table-offset', lambda: bitcode.verify(original_thin,
        changed(observed_stripped, 1104+8, struct.pack('<I', 262148))),
        'Changed load command outside exact LINKEDIT offsets')
    old_info = bitcode.parse(original_thin, original=True)
    old_tables = bitcode.tables(original_thin, old_info)
    old_chains = bitcode.chained_fixups(original_thin, old_info, old_tables['chained_fixups']['raw'])
    for label, is_bind, expected in [
        ('paired-invalid-bind-ordinal', True, 'Invalid chained bind reserved bits/import index'),
        ('paired-rebase-into-removed-llvm', False, 'Rebase refers to removed LLVM')]:
        pointer = next(value for value in old_chains['pointers'] if value['bind'] == is_bind)
        offset = old_info['by_segment'][pointer['segment']]['fileoff'] + pointer['offset']
        word = pointer['word']
        if is_bind:
            word = (word & ~0xFFFFFF) | 177
        else:
            word = (word & ~((1 << 44)-1)) | 262144
        replacement = struct.pack('<Q', word)
        bad_before, bad_after = changed(original_thin, offset, replacement), changed(observed_stripped, offset, replacement)
        refused(label, lambda a=bad_before,b=bad_after: bitcode.verify(a,b), expected)

    def no_native(*args, **kwargs):
        raise AssertionError('Pre-write refusal unexpectedly attempted a native command')

    good_products = WORK/'positive-libssh2/products'
    good_exported = WORK/'positive-libssh2/distribution'
    good_evidence = OUT/'positive-libssh2'
    refused('unreviewed-device-name', lambda: device.prepare_native_device_export(
        ROOT, good_products, good_exported, good_evidence, 'unreviewed.framework', no_native),
        'Unreviewed original native device framework')

    invalid_module = WORK/'negative-profile/Tools/OriginalEditor/hosted_native_device_export.py'
    capacity((TOOLS/'hosted_native_device_export.py').stat().st_size
             + (TOOLS/'HostedSDK/native-device-exports.json').stat().st_size + 1)
    invalid_module.parent.mkdir(parents=True)
    invalid_module.write_bytes((TOOLS/'hosted_native_device_export.py').read_bytes())
    invalid_profile = invalid_module.parent/'HostedSDK/native-device-exports.json'
    invalid_profile.parent.mkdir()
    invalid_profile.write_bytes((TOOLS/'HostedSDK/native-device-exports.json').read_bytes()+b' ')
    spec = importlib.util.spec_from_file_location('negative_device_profile', invalid_module)
    alternative = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(alternative)
    refused('unreviewed-profile-bytes', lambda: alternative.read_profiles(ROOT), 'Device export profile differs')

    profile = contract['profiles']['libssh2.framework']
    original_fat = (positive_sources['libssh2.framework']/'libssh2').read_bytes()
    refused('unreviewed-original-fat-alignment', lambda: device.select_original_arm64(
        changed(original_fat, 24, struct.pack('>I', 15)), profile), 'Original device FAT architecture')
    refused('modified-original-device-slice', lambda: device.select_original_arm64(
        changed(original_fat, 16384+30476, bytes([original_fat[16384+30476]^1])), profile),
        'Original device slice bytes or header differ')

    for label in ['modified-resource', 'hard-linked-export', 'dangling-export-receipt']:
        products, exported, evidence = pair(WORK/('negative-'+label), 'libssh2.framework',
                                          positive_sources['libssh2.framework'])
        target = exported/'Frameworks/libssh2.framework'
        external = None
        if label == 'modified-resource':
            header = target/'Headers/libssh2.h'
            require(header.is_file(), 'Expected original libssh2 header absent')
            header.write_bytes(header.read_bytes()+b' ')
            expected = 'Pinned native framework bytes or permissions differ'
        elif label == 'hard-linked-export':
            (target/'libssh2').unlink()
            os.link(products/'libssh2.framework/libssh2', target/'libssh2')
            expected = 'Device export differs from or hard-links its original producer'
        else:
            external = WORK/'MUST_NOT_CREATE_RECEIPT_TARGET'
            require(not external.exists() and not external.is_symlink(), 'Alias-control target is not fresh')
            (evidence/'native-device-libssh2-export.json').symlink_to(external)
            expected = 'Device export evidence already exists'
        before = framework_closure(target)
        refused(label, lambda p=products,e=exported,v=evidence: device.prepare_native_device_export(
            ROOT,p,e,v,'libssh2.framework',no_native), expected)
        require(framework_closure(target) == before, 'Pre-write refusal mutated export input')
        if external:
            require(not external.exists() and not external.is_symlink(), 'Dangling receipt target was created')

    # Focused normalize boundary: only xcrun path lookup is an explicit response
    # double; no native command/strip/signature is permitted in this refusal.
    folder = WORK/'negative-dangling-strip-output'
    target = folder/'distribution/Frameworks/libssh2.framework'
    evidence = OUT/'negative-dangling-strip-output'
    capacity(framework_bytes['libssh2.framework'])
    target.parent.mkdir(parents=True)
    evidence.mkdir()
    shutil.copytree(positive_sources['libssh2.framework'], target, copy_function=shutil.copy2)
    (target/'libssh2').write_bytes(original_thin)
    external = WORK/'MUST_NOT_CREATE_STRIP_TARGET'
    require(not external.exists() and not external.is_symlink(), 'Strip alias-control target is not fresh')
    (evidence/'native-device-libssh2-apple-stripped-arm64.bin').symlink_to(external)
    tool_path = positive_tool_path
    require(isinstance(tool_path, str) and Path(tool_path).is_absolute(), 'No authenticated positive Apple tool path')
    lookups = []
    def lookup_only(arguments, cwd, directory, name, timeout):
        require(arguments == ['xcrun','--find','bitcode_strip'], 'Dangling output reached a native strip/sign call')
        lookups.append({'arguments': arguments, 'kind': 'EXPLICIT_TOOL_PATH_RESPONSE_DOUBLE'})
        return tool_path+'\n'
    before = framework_closure(target)
    refused('dangling-strip-output', lambda: device.normalize_libssh2(
        ROOT,target,evidence,profile,original_thin,lookup_only), 'Device bitcode output is not fresh')
    require(len(lookups) == 1 and framework_closure(target) == before
            and not external.exists() and not external.is_symlink(), 'Dangling output refusal changed a target')
    result['negative_controls'][-1]['explicit_tool_lookup_double'] = lookups
    require(sources() == initial_sources, 'Fixture source inputs changed')
    require(all(framework_closure(path) == positive_source_metadata[name]
                for name,path in positive_sources.items()), 'An original positive producer changed')
    require(all(sha(Path(path)) == row['sha256'] for path,row in archive_inputs.items()),
            'An original upstream archive changed')
    require(len(result['positives']) == 2 and len(result['negative_controls']) == 15,
            'Required bounded case inventory differs')
    result.update(status='PASS_TWO_ACTUAL_DEVICE_EXPORTS_AND_FIFTEEN_REFUSALS',
                  negative_control_count=len(result['negative_controls']),
                  original_archives_unchanged=True, original_producers_unchanged=True,
                  source_inputs_unchanged=True)
except BaseException as error:
    result.update(status='FAIL_PRESERVED_DEVICE_FIXTURE', error_type=type(error).__name__, error=str(error))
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
        # Never replace the original fixture failure. A late capacity failure
        # after otherwise passing cases is a distinct failure, never exit zero.
        if result['status'] == 'PASS_TWO_ACTUAL_DEVICE_EXPORTS_AND_FIFTEEN_REFUSALS':
            completion_failure = RuntimeError('Final fixture capacity guard is inadmissible')
            result.update(status='FAIL_COMPLETION_CAPACITY_GUARD',
                          error_type=type(completion_failure).__name__, error=str(completion_failure))
    write(OUT/'RESULT.json', result)
    print(json.dumps(result, indent=2, sort_keys=True), flush=True)
    if completion_failure is not None:
        raise completion_failure
