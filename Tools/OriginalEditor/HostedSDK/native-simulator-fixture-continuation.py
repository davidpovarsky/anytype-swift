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
import struct
import sys
import traceback

sys.dont_write_bytecode = True
BASE = Path('/Users/m1/builds/otzaria-retained-sdk-signatures-20261129-65d60')
OLD_ROOT = BASE / 'fixture-source'
ROOT = BASE / 'fixture-source-attempt2'
TOOLS = ROOT / 'Tools/OriginalEditor'
OUT = ROOT / 'build/actual-fixture-attempt2'
RESERVE = 2 * 1024**3
BUDGET = 320 * 1024**2
HELPER_SHA = '64df0a4624ecf0a04fb1a6fe2d025eedad596d13cf7e1454022bf1f5487cbec2'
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

def record_sources(root=ROOT):
    return {p.relative_to(root).as_posix(): {'bytes': p.stat().st_size, 'sha256': sha256(p)}
            for top in ('Tools', 'Dependencies') for p in sorted((root/top).rglob('*')) if p.is_file()}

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
    # Continue only read-only validation of the Python result that f2ff6ccd
    # actually signed. The failed first invocation and its source remain intact.
    previous = OLD_ROOT/'build/actual-fixture-attempt1/positive-Python'
    original, target = previous/'products/Python.framework', previous/'distribution/Frameworks/Python.framework'
    previous_receipt = previous/'evidence/native-Python-simulator-signing.json'
    previous_value = json.loads(previous_receipt.read_bytes())
    require(previous_value['status'] == 'FAIL'
            and previous_value['error'] == 'Native FAT architecture, alignment, bounds or padding differ'
            and previous_value['profile_sha256'] == PROFILE_SHA, 'First failed Python receipt differs')
    previous_inputs = json.loads((OLD_ROOT/'build/actual-fixture-attempt1/SOURCE_INPUTS.json').read_bytes())
    require(record_sources(OLD_ROOT) == previous_inputs
            and previous_inputs['Tools/OriginalEditor/hosted_native_simulator_signing.py']['sha256']
                == 'f2ff6ccd0b42c201c83080cff6d5b2eaba078bd8011330a46e3b047b30858d58',
            'Original Python signing source changed')
    require(native.source_identity(OLD_ROOT, contract) == previous_value['source_proof'], 'Original Hanlin binding changed')
    profile = contract['profiles']['Python.framework']
    source_metadata, before_files = native.observe_original(original, profile)
    after_metadata = framework_closure(target)
    require(source_metadata == previous_value['before_source_metadata']
            and after_metadata == previous_value['after_export_metadata'], 'Retained Python preimage/output changed')
    require(original.resolve().is_relative_to((OLD_ROOT/'build').resolve())
            and target.resolve().is_relative_to((OLD_ROOT/'build').resolve())
            and original.resolve() != target.resolve(), 'Retained Python ownership changed')
    after_files = {p.relative_to(target).as_posix():p.read_bytes() for p in target.rglob('*') if p.is_file()}
    before_metadata = previous_value['before_export_metadata']
    require(set(after_metadata) == set(before_metadata) | {'_CodeSignature', native.SEAL}
            and set(after_files) == set(before_files) | {native.SEAL}
            and {k for k in before_files if before_files[k] != after_files[k]} == {'Python'}
            and all((target/k).stat().st_nlink == 1 for k in after_files), 'Retained Python resource/link closure differs')
    for name, previous_metadata in before_metadata.items():
        require({k:v for k,v in after_metadata[name].items() if k not in {'bytes','sha256'}}
                == {k:v for k,v in previous_metadata.items() if k not in {'bytes','sha256'}},
                'Retained Python metadata changed')
    sign_label = 'native-Python-export-adhoc-sign'
    signed_command_path = previous/'evidence'/(sign_label+'.command.json')
    signed_command = json.loads(signed_command_path.read_bytes())
    require(signed_command['command'] == ['codesign','--force','--sign','-','--timestamp=none','--identifier',profile['identifier'],str(target)]
            and signed_command['returncode'] == 0 and signed_command['timed_out'] is False
            and signed_command['timeout_seconds'] == 60 and signed_command['cwd'] == str(OLD_ROOT)
            and signed_command['stdout_sha256'] == sha256(previous/'evidence'/(sign_label+'.stdout.log'))
            and signed_command['stderr_sha256'] == sha256(previous/'evidence'/(sign_label+'.stderr.log')),
            'Original Python actual signing command proof differs')
    for suffix,path in [('original',original),('export-before',target)]:
        observed = previous_value[suffix+'_strict_failure']
        label = 'native-Python-'+suffix+'-strict-signature'
        require(observed['command'] == ['codesign','--verify','--strict',str(path)]
                and observed['returncode'] == 1 and observed['timed_out'] is False
                and observed['stderr_sha256'] == sha256(previous/'evidence'/(label+'.stderr.log'))
                and (previous/'evidence'/(label+'.stderr.log')).read_text().strip()
                    == str(path)+': code object is not signed at all', 'Original unsigned Python evidence differs')
    evidence = OUT/'Python-continuation';evidence.mkdir()
    preservation = native.executable_preservation(before_files, after_files, profile)
    debug_command(['codesign','--verify','--strict',str(target)], OLD_ROOT, evidence, 'retained-Python-final-strict', 30)
    details = debug_command(['codesign','-d','--verbose=4',str(target)], OLD_ROOT, evidence, 'retained-Python-final-identity', 30)
    details += (evidence/'retained-Python-final-identity.stderr.log').read_text()
    require('Signature=adhoc' in details and 'Authority=' not in details
            and 'Identifier='+profile['identifier']+'\n' in details, 'Unexpected Python signing authority')
    require(framework_closure(original) == source_metadata and framework_closure(target) == after_metadata,
            'Python continuation modified its original or signed output')
    proof = {'status':'PASS_RETAINED_PYTHON_SIGNATURE_CONTINUATION','original_failed_receipt':str(previous_receipt),
             'original_failed_receipt_sha256':sha256(previous_receipt),'original_signing_command_sha256':sha256(signed_command_path),
             'original_signing_helper_sha256':'f2ff6ccd0b42c201c83080cff6d5b2eaba078bd8011330a46e3b047b30858d58',
             'continuation_verifier_sha256':HELPER_SHA,'profile_sha256':PROFILE_SHA,'signing_repeated':False,
             'source_proof':previous_value['source_proof'],'before_metadata':source_metadata,'after_metadata':after_metadata,
             'mach_o_preservation':preservation,'original_operation_root':str(OLD_ROOT),
             'continuation_verifier_root':str(ROOT),'sdk_qualified':False,'consumer_executed':False}
    exclusive_json(evidence/'CONTINUATION.json',proof)
    result['positives'].append({'framework':'Python.framework','status':proof['status'],'signing_repeated':False,
                               'original_signing_helper_sha256':proof['original_signing_helper_sha256'],
                               'continuation_verifier_sha256':HELPER_SHA,'receipt_path':str(evidence/'CONTINUATION.json'),
                               'receipt_sha256':sha256(evidence/'CONTINUATION.json')})
    positive_paths['Python.framework'] = (previous/'products', previous/'distribution', evidence)
    original_preimages['Python.framework'] = source_metadata
    for short, callback in [('libssh2', release_command), ('openssl', debug_command)]:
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
    actual_after_files = {p.relative_to(target).as_posix():p.read_bytes() for p in target.rglob('*') if p.is_file()}
    bad = dict(actual_after_files);data = bytearray(bad['libssh2']);data[48] = 1;bad['libssh2'] = bytes(data)
    refuse('post-seal-nonzero-FAT-gap', lambda: native.executable_preservation(original_files, bad, profile), calls)
    bad = dict(actual_after_files);data = bytearray(bad['libssh2']);struct.pack_into('>I', data, 24, 13);bad['libssh2'] = bytes(data)
    refuse('post-seal-unreviewed-FAT-alignment', lambda: native.executable_preservation(original_files, bad, profile), calls)
    require(not calls, 'Negative controls executed an external command')
    require(record_sources(OLD_ROOT) == previous_inputs, 'Original failed-attempt source changed')
    require(sha256(previous_receipt) == proof['original_failed_receipt_sha256'], 'Original failed-attempt receipt changed')
    require(record_sources() == sources_before, 'Fixture modified original source/helper inputs')
    for name, values in positive_paths.items():
        require(framework_closure(values[0]/name) == original_preimages[name], 'Original fixture changed after controls')
    result.update(status='PASS_THREE_MAC_FIXTURES_WITH_RETAINED_PYTHON_CONTINUATION',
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
