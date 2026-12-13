#!/usr/bin/env python3
"""Build an inactive exact request and exercise only the original materializer.

This is a Linux source/custody check. It does not call hosted admission, invent
Apple/Actions identity, or execute any compiler, native phase, or simulator.
"""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import resource
import shutil
import stat
import subprocess
import sys
import time
import traceback

sys.dont_write_bytecode = True
ROOT = Path('/mnt/development/projects/pinkha-noga-native-lan-49d39a71/evidence/upstream-composition')
CI = ROOT / 'ci-producer01'
PREFIX = 'Tools/AnyEngineValidation/v3_unified_native_20261213'
ORIGINAL = 'Tools/AnyEngineValidation/w3_current_heart_native_hosted_20261129'
BARE = '/mnt/development/projects/pinkha-shira-v3-49d39a71.git'
SOURCE = '68d9c96c5799e698b6a196c42632b317978972fe'
CONSUMER = '4728c190ce6372abf673cd24cdbaf3549c01c282'
OUT = ROOT / 'source-materialization01'
MIB = 1024**2
GIB = 1024**3
started = time.monotonic()


def git(path):
    return subprocess.run(['git', '--git-dir', BARE, 'show', SOURCE + ':' + path],
                          capture_output=True, check=True, timeout=15).stdout


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def put(path, raw, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with path.open('xb') as f:
        os.fchmod(f.fileno(), mode)
        f.write(raw)
    assert path.read_bytes() == raw


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def ref(raw, path, mode=0o600):
    return {'bytes': len(raw), 'sha256': sha(raw), 'relativePath': path, 'mode': mode}


def source_function(raw, name):
    source = raw.decode()
    tree = ast.parse(source)
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    return ast.get_source_segment(source, node)


assert not OUT.exists() and shutil.disk_usage(ROOT).free >= GIB
OUT.mkdir(mode=0o700)
result = {'status': 'FAIL', 'scope': 'LINUX_SOURCE_MATERIALIZATION_ONLY',
          'nativeAdmission': False, 'appleCompilation': False, 'runtimeAcceptance': False,
          'sourcePublication': SOURCE, 'nativeSource': 'de1ac2132439604a3e62fe141f8a1f781181afc5',
          'environment': {'system': platform.system(), 'machine': platform.machine(),
                          'python': sys.version, 'executable': sys.executable,
                          'pid': os.getpid(), 'uid': os.getuid()},
          'limits': {'seconds': 120, 'maximumAllocatedBytes': 300*MIB,
                     'minimumFreeBytes': GIB, 'maximumRSSBytes': 512*MIB}}
last_sample = 0.0
max_allocated = 0


class SourceBudget:
    def check_live(self):
        global last_sample, max_allocated
        now = time.monotonic()
        assert now - started < 120, 'source_materialization_deadline'
        if now - last_sample < 0.5:
            return
        assert shutil.disk_usage(ROOT).free >= GIB, 'source_free_floor'
        assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 <= 512*MIB, 'source_RSS'
        allocated = sum(p.lstat().st_blocks * 512 for p in OUT.rglob('*'))
        max_allocated = max(max_allocated, allocated)
        assert allocated <= 300*MIB, 'source_allocation'
        last_sample = now


budget = SourceBudget()
try:
    original_request = git(ORIGINAL + '/request.json')
    request = json.loads(original_request)
    request['anytypeConsumerCommit'] = CONSUMER
    request['producerPublicationCommit'] = None
    request['readyToExecute'] = False
    request['rootWindow'] = None
    template = request['bindingTemplate']
    template['anytypeConsumerCommit'] = CONSUMER
    template['readyToExecute'] = False
    template['rootWindow'] = None
    template['workflowSourceCommit'] = None
    template['ownerRef'] = None
    template['controls'] = {}
    control_root = CI / PREFIX / 'controls'
    controls = {}
    for path in sorted(control_root.glob('*.py')):
        raw = path.read_bytes()
        ast.parse(raw)
        controls[path.name] = {'path': PREFIX + '/controls/' + path.name,
                               'bytes': len(raw), 'sha256': sha(raw), 'mode': 0o644}
    request['controls'] = controls
    template['requiredControlNames'] = sorted(controls)
    job_path = CI / PREFIX / 'hosted_native_job.py'
    job_raw = job_path.read_bytes()
    request['jobCaller'] = {'path': PREFIX + '/hosted_native_job.py', 'bytes': len(job_raw),
                            'sha256': sha(job_raw), 'mode': 0o644}
    job = module('noga_source_only_qualified_inputs', job_path)
    assert set(controls) == job.FIXED_CONTROLS

    inputs_raw = {name: git(PREFIX + '/inputs/' + name) for name in (
        'current-manifest.json', 'current-modes.json', 'current-delta-index.json',
        'current-delta.tar.gz', 'native-source-map.json', 'abi-contract.json')}
    manifest = json.loads(inputs_raw['current-manifest.json'])
    selection = template['source']
    selection['expectedFiles'] = 5199
    selection['componentCounts'] = {'any': 1745, 'heart': 2871, 'sync': 581, 'workspace': 2}
    selection['heartTree'] = 'a9b0538a149ab60eabc3c95361857566905e83e6'
    selection['sourceComposition'] = manifest['currentColdNativeSourceComposition']['sourceAuthority']
    del request['assets']['currentDeltaArchive']
    bindings = {
        'currentManifest': ('current-manifest.json', 'manifest'),
        'currentModes': ('current-modes.json', 'modes'),
        'currentDeltaIndex': ('current-delta-index.json', 'deltaIndex'),
        'currentDeltaArchive': ('current-delta.tar.gz', 'deltaArchive'),
        'abiContract': ('abi-contract.json', 'abiContract'),
    }
    request['repositoryInputs'] = {}
    for role, (name, key) in bindings.items():
        raw = inputs_raw[name]
        row = ref(raw, 'source/' + name)
        selection[key] = row
        request['repositoryInputs'][role] = dict(row, mode=0o644, path=PREFIX + '/inputs/' + name)
        request['inputBindings'][role] = 'source.' + key
    map_raw = inputs_raw['native-source-map.json']
    request['nativeSourceAuthority'] = {
        'publicationCommit': SOURCE, 'path': PREFIX + '/inputs/native-source-map.json',
        'gitBlob': hashlib.sha1(b'blob ' + str(len(map_raw)).encode() + b'\0' + map_raw).hexdigest(),
        'bytes': len(map_raw), 'sha256': sha(map_raw),
    }
    result['declaredQualifiedInputBytes'] = job.qualified_inputs(request, template)
    inactive_raw = encode(request)
    put(CI / PREFIX / 'request.inactive.json', inactive_raw, 0o644)
    result['inactiveRequest'] = {'path': str(CI / PREFIX / 'request.inactive.json'),
                                  'bytes': len(inactive_raw), 'sha256': sha(inactive_raw)}
    put(OUT / 'original-request.json', original_request)
    put(OUT / 'request.inactive.json', inactive_raw)

    materializer_path = control_root / 'hosted_native_inputs.py'
    materializer_raw = materializer_path.read_bytes()
    original_materializer = git(ORIGINAL + '/controls/hosted_native_inputs.py')
    preserved = ('materialize', 'verify_source', 'read_ref', 'file_ref', 'write_bytes', 'relative')
    assert all(source_function(original_materializer, n) == source_function(materializer_raw, n)
               for n in preserved), 'original_materialization_functions_changed'
    result['originalFunctionsByteExact'] = list(preserved)
    result['materializerSHA256'] = sha(materializer_raw)
    I = module('noga_original_source_materializer', materializer_path)
    context = {'runRoot': str(OUT), 'inputsRoot': str(OUT / 'inputs'),
               'sourceRoot': str(OUT / 'source'),
               'sourceManifestSHA256': selection['manifest']['sha256']}
    put(OUT / 'native-source-map.original.json', map_raw)
    for role, (name, key) in bindings.items():
        put(OUT / 'inputs' / selection[key]['relativePath'], inputs_raw[name])
    prior_assets = ROOT / 'original-assets01'
    asset_paths = {'baseArchive': prior_assets / 'baseArchive',
                   'baseManifest': prior_assets / 'baseManifest',
                   'e305Overlay': prior_assets / 'e305Overlay',
                   'e305Manifest': ROOT / 'e305-manifest.original.json'}
    old_pins = {}
    for role, path in asset_paths.items():
        before = I.file_ref(path, pulse=budget.check_live)
        expected = selection[role]
        assert all(before[k] == expected[k] for k in ('bytes', 'sha256'))
        raw = path.read_bytes()
        assert len(raw) == expected['bytes'] and sha(raw) == expected['sha256']
        put(OUT / 'inputs' / expected['relativePath'], raw)
        assert I.file_ref(path, pulse=budget.check_live) == before
        old_pins[role] = before
    output = OUT / 'materialization'
    output.mkdir(mode=0o700)
    budget.check_live()
    value = I.materialize(context, template, output, budget)
    assert value['sourceFilesVerified'] == 5199 and value['childrenStarted'] == 0
    full_receipt = I.write_json(output / 'SOURCE-MATERIALIZED.json', value)
    for role, path in asset_paths.items():
        assert I.file_ref(path, pulse=budget.check_live) == old_pins[role]
    I.verify_source(Path(context['sourceRoot']), manifest,
                    json.loads(inputs_raw['current-modes.json']), context['sourceManifestSHA256'],
                    pulse=budget.check_live)
    result.update(status='PASS_ORIGINAL_SOURCE_MATERIALIZATION_ONLY',
                  verification=value['sourceVerification'], receipt=full_receipt,
                  originalAssetsUnchanged=True, compilerInvocations=0, simulatorActions=0)
except BaseException as exc:
    result['error'] = type(exc).__name__ + ': ' + str(exc)
    result['traceback'] = traceback.format_exc()
finally:
    result['elapsedSeconds'] = time.monotonic() - started
    result['maxAllocatedBytesObserved'] = max_allocated
    result['peakRSSBytes'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    raw = encode(result)
    put(OUT / 'RESULT.json', raw)
    print(json.dumps({'path': str(OUT / 'RESULT.json'), 'bytes': len(raw), 'sha256': sha(raw),
                      'status': result['status'], 'error': result.get('error'),
                      'elapsedSeconds': result['elapsedSeconds'],
                      'inactiveRequest': result.get('inactiveRequest'),
                      'verification': result.get('verification')}))
if result['status'] != 'PASS_ORIGINAL_SOURCE_MATERIALIZATION_ONLY':
    raise SystemExit(1)
