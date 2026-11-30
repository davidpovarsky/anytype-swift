#!/usr/bin/env python3
"""One source-pinned actual Mac two-device export fixture, never SDK acceptance."""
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
BASE = Path('/Users/m1/builds/otzaria-retained-sdk-signatures-20261129-65d60')
ROOT = BASE / 'device-fixture-source'
TOOLS = ROOT / 'Tools/OriginalEditor'
OUT = ROOT / 'build/actual-device-fixture-1'
RESERVE = 2 * 1024**3
BUDGET = 128 * 1024**2
PINS = {
    'hosted_native_device_export.py': 'afee3ec09cac5cdb4eb20e44675cc7e9e43402abe6c050d0e7fcc260d882479e',
    'HostedSDK/native-device-exports.json': '15240d6783790deeae1e1ab80db892b76d83ab22ffbe1ca8a79c281868172e6b',
    'hosted_libssh2_bitcode.py': '27048f09af1cb590d808d5afbb8b00219a3f5cf3cab0429f7d2e1233e219fcd0',
    'hosted_native_simulator_signing.py': '64df0a4624ecf0a04fb1a6fe2d025eedad596d13cf7e1454022bf1f5487cbec2',
    'HostedRelease/release_signing.py': '8225c25377750d9b8f369fe005efb2c4da94323e0378d4c911cf194ecfe59cd1',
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

def capacity():
    roots = [ROOT, BASE/'device-libssh2-bitcode-observation-1', BASE/'inputs/ios-system-device-v305']
    owned = sum(p.stat().st_size for root in roots for p in root.rglob('*')
                if p.is_file() and not p.is_symlink())
    free = shutil.disk_usage(BASE).free
    require(owned <= BUDGET, 'Combined newly scoped fixture budget exceeded')
    require(free >= RESERVE + (BUDGET-owned), 'Measured Mac reserve reached')
    return {'combined_owned_bytes': owned, 'free_bytes': free}

def sources():
    return {p.relative_to(ROOT).as_posix(): {'bytes': p.stat().st_size, 'sha256': sha(p)}
            for top in ['Tools', 'Dependencies'] for p in sorted((ROOT/top).rglob('*')) if p.is_file()}

require(sys.version_info >= (3, 11), 'Existing Python3.11+ required by original helpers')
require(not OUT.exists(), 'Exclusive device evidence already exists')
OUT.mkdir(parents=True)
result = {'scope': 'TWO_SOURCE_PINNED_DEVICE_EXPORT_FIXTURES_ONLY', 'started_at': now(),
          'python': sys.executable, 'python_version': sys.version, 'helper_hashes': PINS,
          'sdk_qualified': False, 'release_accepted': False, 'consumer_executed': False,
          'compiler_executed': False, 'simulator_executed': False, 'testflight_uploaded': False,
          'positives': [], 'negative_controls': [], 'status': 'STARTED'}
try:
    require(all(sha(TOOLS/name) == pin for name, pin in PINS.items()), 'Reviewed fixture source differs')
    result['capacity_before'] = capacity()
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
    old_observation = BASE/'device-libssh2-bitcode-observation-1'
    original_thin = (old_observation/'original/arm64/libssh2.framework/libssh2').read_bytes()
    observed_stripped = (old_observation/'observed/libssh2.after-bitcode-strip').read_bytes()
    pure_proof = bitcode.verify(original_thin, observed_stripped)
    write(OUT/'ACTUAL_RETAINED_BITCODE_PRESERVATION.json', pure_proof)
    result['retained_actual_bitcode_proof'] = {'status': pure_proof['status'],
        'sha256': sha(OUT/'ACTUAL_RETAINED_BITCODE_PRESERVATION.json'),
        'new_native_invocations': 0}
    archives = {}
    archive_inputs = {}
    for name, profile in contract['profiles'].items():
        short = profile['executable']
        archive = BASE/'inputs/upstream-bindings'/(short+'-dynamic.xcframework.zip')
        require(sha(archive) == profile['artifact']['checksum'], 'Retained upstream device archive differs')
        archives[name] = archive
        archive_inputs[str(archive)] = {'bytes': archive.stat().st_size, 'sha256': sha(archive)}
    write(OUT/'ORIGINAL_ARCHIVE_INPUTS.json', archive_inputs)

    def extract_original(name, target):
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
        capacity()
        products, exported, evidence = folder/'products', folder/'distribution', folder/'evidence'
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
        products, exported, evidence = pair(OUT/('positive-'+short), name)
        original = products/name
        positive_sources[name] = original
        positive_source_metadata[name] = framework_closure(original)
        receipt = device.prepare_native_device_export(ROOT, products, exported, evidence, name, command)
        require(receipt['status'] == 'PASS_CONSTRAINED_ORIGINAL_NATIVE_DEVICE_EXPORT'
                and receipt['original_producer_unchanged'] is True
                and receipt['native_post_signature'] == 'PASS', 'Unexpected positive export status')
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

    good_products = OUT/'positive-libssh2/products'
    good_exported = OUT/'positive-libssh2/distribution'
    good_evidence = OUT/'positive-libssh2/evidence'
    refused('unreviewed-device-name', lambda: device.prepare_native_device_export(
        ROOT, good_products, good_exported, good_evidence, 'unreviewed.framework', no_native),
        'Unreviewed original native device framework')

    invalid_module = OUT/'negative-profile/Tools/OriginalEditor/hosted_native_device_export.py'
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
        products, exported, evidence = pair(OUT/('negative-'+label), 'libssh2.framework',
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
            external = ROOT/'MUST_NOT_CREATE_RECEIPT_TARGET'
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
    folder = OUT/'negative-dangling-strip-output'
    target = folder/'distribution/Frameworks/libssh2.framework'
    evidence = folder/'evidence'
    target.parent.mkdir(parents=True)
    evidence.mkdir()
    shutil.copytree(positive_sources['libssh2.framework'], target, copy_function=shutil.copy2)
    (target/'libssh2').write_bytes(original_thin)
    external = ROOT/'MUST_NOT_CREATE_STRIP_TARGET'
    require(not external.exists() and not external.is_symlink(), 'Strip alias-control target is not fresh')
    (evidence/'native-device-libssh2-apple-stripped-arm64.bin').symlink_to(external)
    tool_path = '/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/bitcode_strip'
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
    result['capacity_after'] = capacity()
    write(OUT/'RESULT.json', result)
    print(json.dumps(result, indent=2, sort_keys=True), flush=True)
