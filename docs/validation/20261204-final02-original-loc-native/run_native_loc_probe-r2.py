import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

payload = json.loads(sys.argv[1])
root = Path('/Users/m1/builds/pinkha-final02-loc-native-1e6cf9e5-20261204')
donor = Path('/Users/m1/builds/pinkha-final02-20261203')
products = donor / 'DerivedData/Build/Products/Release-Anytype-iphonesimulator'
device = 'CBF415CA-4D61-45A2-A369-459399962F94'
developer = '/Applications/Xcode_27.2.app/Contents/Developer'
env = os.environ.copy()
env['DEVELOPER_DIR'] = developer
for key in ['PACKAGE_RESOURCE_BUNDLE_PATH', 'PACKAGE_RESOURCE_BUNDLE_URL']:
    env.pop(key, None)


def digest(path):
    data = path.read_bytes()
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def inventory(path):
    return [{'path': str(p.relative_to(path)), **digest(p)}
            for p in sorted(path.rglob('*')) if p.is_file()]


def execute(command, timeout, prefix):
    started = time.time()
    try:
        result = subprocess.run(command, cwd=root, env=env, capture_output=True,
                                timeout=timeout)
        code = result.returncode
        stdout, stderr = result.stdout, result.stderr
        timed_out = False
    except subprocess.TimeoutExpired as error:
        code = None
        stdout, stderr = error.stdout or b'', error.stderr or b''
        timed_out = True
    (root / 'evidence' / (prefix + '.stdout')).write_bytes(stdout)
    (root / 'evidence' / (prefix + '.stderr')).write_bytes(stderr)
    record = {'command': command, 'exitCode': code, 'timedOut': timed_out,
              'startedAt': started, 'finishedAt': time.time(),
              'stdout': digest(root / 'evidence' / (prefix + '.stdout')),
              'stderr': digest(root / 'evidence' / (prefix + '.stderr'))}
    (root / 'evidence' / (prefix + '.json')).write_text(json.dumps(record, indent=2) + '\n')
    return record, stdout


assert not root.exists(), 'The private output path already exists; do not overwrite a run'
# Root explicitly authorized a one-compiler, no-boot concurrent probe after a
# normal-pressure capacity check. This is scheduling, not product acceptance.
processes = subprocess.run(['ps', '-axo', 'pid,ppid,rss,etime,comm'],
                           text=True, capture_output=True, check=True, timeout=5).stdout
compilers = [p for p in processes.splitlines() if any(
    name in p for name in ['/xcodebuild', '/swiftc', '/swift-frontend', '/swift-build', '/swift-test', '/clang'])]
pressure = subprocess.run(['/usr/bin/memory_pressure', '-Q'],
                         text=True, capture_output=True, check=True, timeout=5).stdout
memory_state = subprocess.run(['/usr/sbin/sysctl', 'hw.memsize', 'vm.swapusage',
                              'kern.memorystatus_vm_pressure_level'],
                              text=True, capture_output=True, check=True, timeout=5).stdout
assert 'kern.memorystatus_vm_pressure_level: 1' in memory_state, (
    'Memory pressure elevated; preserve other owners: ' + memory_state)
capacity = {'observedAt': time.time(), 'memoryPressure': pressure,
            'memoryState': memory_state, 'compilerProcessesAndRSSKiB': compilers,
            'decision': 'NORMAL_PRESSURE_SINGLE_SOURCE_LINK_NO_SIMULATOR_BOOT',
            'authorization': 'Parent root authorized bounded concurrent original Loc probe; peer jobs untouched',
            'originalR1PreflightRefusalRetained': True,
            'productAssertionsChanged': False}
devices = json.loads(subprocess.run(['/usr/bin/xcrun', 'simctl', 'list', 'devices', '--json'],
    env=env, text=True, capture_output=True, check=True, timeout=10).stdout)
owned = [d for ds in devices['devices'].values() for d in ds if d['udid'] == device]
assert len(owned) == 1 and owned[0]['state'] == 'Shutdown'
assert digest(products / 'Loc.o')['sha256'] == 'b43d4782c070f6c255f7a4ea26b517c608969ad3a37cf1587ada2730ff0effa9'
assert digest(products / 'Loc.swiftmodule/arm64-apple-ios-simulator.swiftmodule')['sha256'] == '9ae41af670b0bfc28cef534e8b57bc323d1d4db9d4983d7963980b78a3ed0eed'
source_expected = {
    'Package.swift': 'd8d5b0394426f93196f1e87615fe1270b519b925',
    'Sources/Loc/Generated/Strings.swift': '59734004d96d3f55be78513515413aaa108bb608',
    'Sources/Loc/Resources/Auth.xcstrings': '86c6301edc3c17fe01eb563bb045161eb397c8f2',
    'Sources/Loc/Resources/UI.xcstrings': 'e439720df26033c7dd4a0ba18d09ebfb3ceb81d2',
    'Sources/Loc/Resources/Workspace.xcstrings': '88765ebbd7b5f66cbfa3746235c5d7922c73fb36'
}
source = []
for relative, expected in source_expected.items():
    path = donor / 'source/Modules/Loc' / relative
    data = path.read_bytes()
    actual = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
    assert actual == expected, relative
    source.append({'path': relative, 'gitBlob': actual, **digest(path)})
original_bundle = inventory(products / 'Loc_Loc.bundle')
original_module = inventory(products / 'Loc.swiftmodule')
root.mkdir()
(root / 'evidence').mkdir()
(root / 'products').mkdir()
probe_bytes = payload['source'].encode()
assert hashlib.sha256(probe_bytes).hexdigest() == payload['sourceSHA256']
(root / 'NativeLocProbe.swift').write_bytes(probe_bytes)
(root / 'source-inputs.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n')
shutil.copy2(products / 'Loc.o', root / 'products/Loc.o')
shutil.copytree(products / 'Loc.swiftmodule', root / 'products/Loc.swiftmodule')
shutil.copytree(products / 'Loc_Loc.bundle', root / 'Loc_Loc.bundle')
assert inventory(root / 'Loc_Loc.bundle') == original_bundle
assert inventory(root / 'products/Loc.swiftmodule') == original_module
admission = {'createdAt': time.time(), 'donor': str(donor), 'source': source,
             'device': owned[0], 'freeBytes': shutil.disk_usage(root).free,
             'compilerProcesses': compilers, 'capacity': capacity, 'bundleInventory': original_bundle,
             'moduleInventory': original_module, 'object': digest(root / 'products/Loc.o'),
             'completeBundleCopiedByteExactly': True, 'resourceOverrideUsed': False}
(root / 'evidence/admission.json').write_text(json.dumps(admission, ensure_ascii=False, indent=2) + '\n')
command = [developer + '/Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc',
           '-swift-version', '6', '-parse-as-library', '-j1',
           '-target', 'arm64-apple-ios17.0-simulator',
           '-sdk', developer + '/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.2.sdk',
           '-module-cache-path', str(root / 'ModuleCache'),
           '-I', str(root / 'products'), str(root / 'NativeLocProbe.swift'),
           str(root / 'products/Loc.o'), '-framework', 'Foundation',
           '-o', str(root / 'NativeLocProbe')]
compile_record, _ = execute(command, 120, 'compile-r2')
runs = []
if compile_record['exitCode'] == 0:
    for language, locale in [('he', 'he_IL'), ('en', 'en_US')]:
        command = ['/usr/bin/xcrun', 'simctl', 'spawn', '--standalone', device,
                   str(root / 'NativeLocProbe'), '-AppleLanguages', '(' + language + ')',
                   '-AppleLocale', locale, '--language', language]
        record, output = execute(command, 40, 'run-' + language + '-r2')
        try:
            result = json.loads(output)
            record['actualResult'] = result
        except (ValueError, UnicodeError):
            record['actualResult'] = None
        runs.append(record)
after_devices = json.loads(subprocess.run(['/usr/bin/xcrun', 'simctl', 'list', 'devices', '--json'],
    env=env, text=True, capture_output=True, check=True, timeout=10).stdout)
after_owned = [d for ds in after_devices['devices'].values() for d in ds if d['udid'] == device]
preserved = (inventory(products / 'Loc_Loc.bundle') == original_bundle and
             inventory(products / 'Loc.swiftmodule') == original_module and
             digest(products / 'Loc.o')['sha256'] == admission['object']['sha256'])
receipt = {'status': 'EXECUTED_ORIGINAL_LOC_PROBE_ONLY', 'compile': compile_record,
           'runs': runs, 'originalProductsUnchanged': preserved,
           'completeCopiedBundleUnchanged': inventory(root / 'Loc_Loc.bundle') == original_bundle,
           'deviceAfter': after_owned, 'deviceWasNotBootedOrErased': True,
           'probeBinary': digest(root / 'NativeLocProbe') if (root / 'NativeLocProbe').is_file() else None,
           'generatedStringsBlob': source_expected['Sources/Loc/Generated/Strings.swift'],
           'workspaceCatalogBlob': source_expected['Sources/Loc/Resources/Workspace.xcstrings'],
           'fullAppUIAcceptance': 'NOT_RUN', 'mountedVoiceOverAcceptance': 'NOT_RUN'}
(root / 'evidence/receipt-r2.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'root': str(root), 'compileExitCode': compile_record['exitCode'],
                 'runs': [{'exitCode': r['exitCode'], 'language': r['actualResult']['requestedLanguage'] if r['actualResult'] else None,
                           'observations': len(r['actualResult']['observations']) if r['actualResult'] else 0,
                           'failedCount': r['actualResult']['failedCount'] if r['actualResult'] else None} for r in runs],
                 'originalProductsUnchanged': preserved, 'deviceAfter': after_owned}, ensure_ascii=False))
