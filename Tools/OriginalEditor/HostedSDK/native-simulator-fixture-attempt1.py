#!/usr/bin/env python3
"""One bounded actual-Mac fixture of three exact export-only signature profiles."""
import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import traceback

sys.dont_write_bytecode = True
BASE = Path('/Users/m1/builds/otzaria-retained-sdk-signatures-20261129-65d60')
ROOT = BASE / 'fixture-source'
TOOLS = ROOT / 'Tools/OriginalEditor'
OUT = ROOT / 'build/actual-fixture-attempt1'
RESERVE = 2 * 1024**3
BUDGET = 320 * 1024**2
HELPER_SHA = 'f2ff6ccd0b42c201c83080cff6d5b2eaba078bd8011330a46e3b047b30858d58'
PROFILE_SHA = 'cc3146e24bfd3d8a5e049443c8533607d388ca5149f8ddf1d74912e30fd3f421'

def sha256(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def require(value, message):
    if not value:
        raise ValueError(message)

def exclusive_json(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write('\n')

def capacity():
    owned = sum(p.stat().st_size for p in ROOT.rglob('*') if p.is_file())
    require(owned <= BUDGET, 'Owned fixture output allowance reached')
    require(shutil.disk_usage(ROOT).free >= RESERVE + (BUDGET-owned), 'Measured capacity reserve reached')
    return {'owned_bytes': owned, 'free_bytes': shutil.disk_usage(ROOT).free}

def record_sources():
    return {p.relative_to(ROOT).as_posix(): {'bytes': p.stat().st_size, 'sha256': sha256(p)}
            for top in ('Tools', 'Dependencies') for p in sorted((ROOT/top).rglob('*')) if p.is_file()}

require(sys.version_info >= (3, 11), 'Original helper requires Python3.11+ hashlib.file_digest')
require(not OUT.exists(), 'Fixture output already exists')
OUT.mkdir()
result = {'started_at': datetime.now(timezone.utc).isoformat(), 'scope': 'RETAINED_SOURCE65_EXPORT_FIXTURE_ONLY',
          'source_sha': '65d60dfdcf876f0bdc529fcfdb19708d9b1e3f44', 'producer_run_id': 46277782420,
          'archive_asset_id': 808916857, 'helper_sha256': HELPER_SHA, 'profile_sha256': PROFILE_SHA,
          'python': sys.executable, 'python_version': sys.version, 'compiler_executed': False,
          'consumer_executed': False, 'sdk_qualified': False, 'release_accepted': False,
          'positives': [], 'negative_controls': []}
try:
    require(sha256(TOOLS/'hosted_native_simulator_signing.py') == HELPER_SHA, 'Helper bytes differ from freeze')
    require(sha256(TOOLS/'HostedSDK/native-simulator-signing.json') == PROFILE_SHA, 'Profile differs from freeze')
    sources_before = record_sources()
    exclusive_json(OUT/'SOURCE_INPUTS.json', sources_before)
    result['capacity_before'] = capacity()
    sys.path.insert(0, str(TOOLS))
    sys.path.insert(0, str(TOOLS/'HostedRelease'))
    import hosted_native_simulator_signing as native
    from framework_products import framework_closure
    from release_process import command as release_command
    original_driver = BASE/'source-reference/run_hosted_framework_acceptance.py'
    nodes = [n for n in ast.parse(original_driver.read_text()).body
             if isinstance(n, ast.FunctionDef) and n.name in {'write', 'timestamp', 'command'}]
    require({n.name for n in nodes} == {'write', 'timestamp', 'command'}, 'Original Debug helper missing')
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(original_driver), 'exec'), globals())
    debug_command = command
    result['debug_command_source_sha256'] = sha256(original_driver)
    result['release_command_source_sha256'] = sha256(TOOLS/'HostedRelease/release_process.py')
    contract = native.read_profiles()
    result['actual_source_binding'] = native.source_identity(ROOT, contract)

    def pair(folder, name):
        products, distribution, evidence = folder/'products', folder/'distribution', folder/'evidence'
        products.mkdir(parents=True)
        (distribution/'Frameworks').mkdir(parents=True)
        evidence.mkdir()
        source = BASE/'retained-export/Frameworks'/name
        shutil.copytree(source, products/name, copy_function=shutil.copy2)
        shutil.copytree(source, distribution/'Frameworks'/name, copy_function=shutil.copy2)
        return products, distribution, evidence

    positive_paths = {}
    original_preimages = {}
    for short, callback in [('Python', debug_command), ('libssh2', release_command), ('openssl', debug_command)]:
        capacity()
        name = short+'.framework'
        products, distribution, evidence = pair(OUT/('positive-'+short), name)
        original_preimages[name] = framework_closure(products/name)
        receipt = native.prepare_native_simulator_export(ROOT, products, distribution, evidence, name, callback)
        require(receipt['status'] == 'PASS_CONSTRAINED_NATIVE_SIMULATOR_EXPORT_SIGNATURE', 'Positive helper did not pass')
        require(framework_closure(products/name) == original_preimages[name], 'Positive changed its original fixture')
        positive_paths[name] = (products, distribution, evidence)
        row = {'framework': name, 'status': receipt['status'],
               'command_wrapper': 'ORIGINAL_RELEASE_DRAINED' if callback is release_command else 'ORIGINAL_DEBUG',
               'receipt_path': str(evidence/('native-'+short+'-simulator-signing.json')),
               'receipt_sha256': sha256(evidence/('native-'+short+'-simulator-signing.json')),
               'original_producer_unchanged': receipt['original_producer_unchanged'],
               'nonsignature_executable_unchanged': receipt['nonsignature_executable_unchanged']}
        result['positives'].append(row)
        exclusive_json(OUT/('POSITIVE_'+short+'.json'), row)

    def refuse(label, operation, calls):
        before = len(calls)
        try:
            operation()
        except (ValueError, RuntimeError) as error:
            require(len(calls) == before, 'Negative admission invoked a native command: '+label)
            result['negative_controls'].append({'case': label, 'status': 'PASS_REFUSED_BEFORE_NATIVE_COMMAND',
                                               'error_type': type(error).__name__, 'error': str(error)})
        else:
            raise AssertionError('Negative admission accepted: '+label)

    calls = []
    def no_command(*arguments, **keywords):
        calls.append(str(arguments[0]))
        raise AssertionError('A negative control reached native execution')

    products, distribution, evidence = positive_paths['libssh2.framework']
    refuse('unknown-framework', lambda: native.prepare_native_simulator_export(
        ROOT, products, distribution, evidence, 'Unreviewed.framework', no_command), calls)

    original_profile_path = native.PROFILE
    altered = OUT/'altered-profile.json'
    altered.write_bytes(original_profile_path.read_bytes()+b'\n')
    try:
        native.PROFILE = altered
        refuse('profile-bytes-tampered', native.read_profiles, calls)
    finally:
        native.PROFILE = original_profile_path

    def source_copy(label):
        root = OUT/label/'root'
        shutil.copytree(ROOT/'Tools/Hanlin', root/'Tools/Hanlin')
        shutil.copytree(ROOT/'Dependencies/Hanlin', root/'Dependencies/Hanlin')
        (root/'build').mkdir()
        return root

    root = source_copy('wrong-source')
    package = root/'Dependencies/Hanlin/Packages/IOSSystemLite/Package.swift'
    package.write_bytes(package.read_bytes()+b'\n')
    refuse('prepared-source-bytes-tampered', lambda: native.source_identity(root, contract), calls)
    root = source_copy('wrong-marker')
    marker = root/'Dependencies/Hanlin/.pinkha-source.json'
    value = json.loads(marker.read_bytes());value['revision'] = '0'*40
    marker.write_text(json.dumps(value))
    refuse('source-marker-tampered', lambda: native.source_identity(root, contract), calls)

    for label in ('resource-tamper', 'code-tamper', 'alias', 'hard-link'):
        capacity()
        products, distribution, evidence = pair(OUT/('negative-'+label), 'libssh2.framework')
        target = distribution/'Frameworks/libssh2.framework'
        binary = target/'libssh2'
        if label == 'resource-tamper':
            path = target/'Info.plist'
            path.write_bytes(path.read_bytes()+b'\n')
        elif label == 'code-tamper':
            data = bytearray(binary.read_bytes());data[20000] ^= 1;binary.write_bytes(data)
        elif label == 'alias':
            binary.unlink();binary.symlink_to(products/'libssh2.framework/libssh2')
        else:
            binary.unlink();os.link(products/'libssh2.framework/libssh2', binary)
        refuse(label, lambda: native.prepare_native_simulator_export(
            ROOT, products, distribution, evidence, 'libssh2.framework', no_command), calls)

    products, distribution, _ = positive_paths['libssh2.framework']
    profile = contract['profiles']['libssh2.framework']
    original_files = {n:(products/'libssh2.framework'/n).read_bytes() for n in profile['files']}
    target = distribution/'Frameworks/libssh2.framework'
    after_files = {p.relative_to(target).as_posix():p.read_bytes() for p in target.rglob('*') if p.is_file()}
    layout = native.fat_layout(after_files['libssh2'], profile)
    data = bytearray(after_files['libssh2'])
    offset = layout[0]['offset']+layout[0]['layout']['first_file_backed_section']
    data[offset] ^= 1
    after_files['libssh2'] = bytes(data)
    refuse('post-seal-nonsignature-code-tamper', lambda: native.executable_preservation(original_files, after_files, profile), calls)
    require(not calls, 'Negative controls executed an external command')
    require(record_sources() == sources_before, 'Fixture modified original source/helper inputs')
    for name, values in positive_paths.items():
        require(framework_closure(values[0]/name) == original_preimages[name], 'Original fixture changed after controls')
    result.update(status='PASS_THREE_CONSTRAINED_MAC_SIGNATURE_FIXTURES',
                  negative_control_count=len(result['negative_controls']),
                  source_inputs_unchanged=True, original_preimages_unchanged=True)
except BaseException as error:
    result.update(status='FAIL_STOPPED_AT_FIRST_FIXTURE_MISMATCH', error_type=type(error).__name__, error=str(error),
                  traceback=traceback.format_exc())
    raise
finally:
    result['finished_at'] = datetime.now(timezone.utc).isoformat()
    result['capacity_after'] = capacity()
    exclusive_json(OUT/'RESULT.json', result)
    print(json.dumps(result, indent=2, sort_keys=True), flush=True)
