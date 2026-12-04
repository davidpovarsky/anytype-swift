import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

payload = json.loads(sys.argv[1])
root = Path('/Users/m1/builds/pinkha-final02-loc-native-main-resources-1e6cf9e5-20261204')
products = Path('/Users/m1/builds/pinkha-final02-loc-native-1e6cf9e5-20261204/products')
device = 'CBF415CA-4D61-45A2-A369-459399962F94'
developer = '/Applications/Xcode_27.2.app/Contents/Developer'
env = os.environ.copy()
env['DEVELOPER_DIR'] = developer
for key in ['PACKAGE_RESOURCE_BUNDLE_PATH', 'PACKAGE_RESOURCE_BUNDLE_URL']:
    env.pop(key, None)


def digest(path):
    b = path.read_bytes()
    return {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


def inventory(path):
    return [{'path': str(p.relative_to(path)), **digest(p)}
            for p in sorted(path.rglob('*')) if p.is_file()]


def device_state():
    r = subprocess.run(['/usr/bin/xcrun', 'simctl', 'list', 'devices', '--json'],
                       env=env, capture_output=True, text=True, check=True, timeout=10)
    rows = [d for ds in json.loads(r.stdout)['devices'].values() for d in ds if d['udid'] == device]
    assert len(rows) == 1 and rows[0]['state'] == 'Shutdown'
    return rows[0]


def execute(command, timeout, name):
    started = time.time()
    try:
        r = subprocess.run(command, cwd=root, env=env, capture_output=True, timeout=timeout)
        code, stdout, stderr, timed_out = r.returncode, r.stdout, r.stderr, False
    except subprocess.TimeoutExpired as error:
        code, stdout, stderr, timed_out = None, error.stdout or b'', error.stderr or b'', True
    prefix = root / 'evidence' / name
    assert not prefix.with_suffix('.json').exists()
    prefix.with_suffix('.stdout').write_bytes(stdout)
    prefix.with_suffix('.stderr').write_bytes(stderr)
    record = {'command': command, 'startedAt': started, 'finishedAt': time.time(),
              'exitCode': code, 'timedOut': timed_out,
              'stdout': digest(prefix.with_suffix('.stdout')),
              'stderr': digest(prefix.with_suffix('.stderr'))}
    prefix.with_suffix('.json').write_text(json.dumps(record, indent=2) + '\n')
    return record, stdout


assert not (root / 'NativeLocIsolationProbe.swift').exists()
before_device = device_state()
memory_state = subprocess.run(['/usr/sbin/sysctl', 'hw.memsize', 'vm.swapusage',
                              'kern.memorystatus_vm_pressure_level'],
                             capture_output=True, text=True, check=True, timeout=5).stdout
pressure = subprocess.run(['/usr/bin/memory_pressure', '-Q'], capture_output=True,
                          text=True, check=True, timeout=5).stdout
processes = subprocess.run(['ps', '-axo', 'pid,ppid,rss,etime,comm'], capture_output=True,
                          text=True, check=True, timeout=5).stdout
compilers = [p for p in processes.splitlines() if any(n in p for n in
             ['/xcodebuild', '/swiftc', '/swift-frontend', '/swift-build', '/swift-test', '/clang'])]
assert 'kern.memorystatus_vm_pressure_level: 1' in memory_state, memory_state
assert digest(products / 'Loc.o')['sha256'] == 'b43d4782c070f6c255f7a4ea26b517c608969ad3a37cf1587ada2730ff0effa9'
assert digest(products / 'Loc.swiftmodule/arm64-apple-ios-simulator.swiftmodule')['sha256'] == '9ae41af670b0bfc28cef534e8b57bc323d1d4db9d4983d7963980b78a3ed0eed'
before_bundle = inventory(root / 'Loc_Loc.bundle')
before_main_resources = [{ 'path': str(p.relative_to(root)), **digest(p)}
                         for p in sorted(root.glob('*.lproj/InfoPlist.strings'))]
assert len(before_main_resources) == 17
source = payload['source'].encode()
assert hashlib.sha256(source).hexdigest() == '4670e400deb6460ff20904cccb1f2f080a8f05d0e6f588ca65212200aa6e87a7'
(root / 'NativeLocIsolationProbe.swift').write_bytes(source)
admission = {'memoryState': memory_state, 'memoryPressure': pressure,
             'compilerProcessesAndRSSKiB': compilers, 'observedAt': time.time(),
             'decision': 'NORMAL_PRESSURE_ONE_SOURCE_LINK_NO_BOOT',
             'onlyFourAffectedCasesPerLocale': True,
             'unchangedOriginalSourceBinaryResourcesAndHost': True,
             'priorFailedAssertionsAndOutputsRetained': True,
             'mainResources': before_main_resources, 'bundleInventory': before_bundle}
(root / 'evidence/admission-r4.json').write_text(json.dumps(admission, ensure_ascii=False, indent=2) + '\n')
command = [developer + '/Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc',
           '-swift-version', '6', '-parse-as-library', '-j1',
           '-target', 'arm64-apple-ios17.0-simulator', '-sdk',
           developer + '/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.2.sdk',
           '-module-cache-path', str(root / 'ModuleCache-r4'), '-I', str(products),
           str(root / 'NativeLocIsolationProbe.swift'), str(products / 'Loc.o'),
           '-framework', 'Foundation', '-o', str(root / 'NativeLocIsolationProbe')]
compile_record, _ = execute(command, 120, 'compile-r4')
runs = []
if compile_record['exitCode'] == 0:
    for language, locale in [('he', 'he_IL'), ('en', 'en_US')]:
        command = ['/usr/bin/xcrun', 'simctl', 'spawn', '--standalone', device,
                   str(root / 'NativeLocIsolationProbe'), '-AppleLanguages', '(' + language + ')',
                   '-AppleLocale', locale, '--language', language]
        record, output = execute(command, 40, 'run-' + language + '-r4')
        try:
            record['actualResult'] = json.loads(output)
        except (ValueError, UnicodeError):
            record['actualResult'] = None
        runs.append(record)
after_main = [{'path': str(p.relative_to(root)), **digest(p)}
              for p in sorted(root.glob('*.lproj/InfoPlist.strings'))]
receipt = {'status': 'EXECUTED_AFFECTED_ORIGINAL_LOC_ISOLATION_CASES_ONLY',
           'compile': compile_record, 'runs': runs,
           'deviceBefore': before_device, 'deviceAfter': device_state(),
           'originalBundleAndMainResourcesUnchanged': before_bundle == inventory(root / 'Loc_Loc.bundle') and before_main_resources == after_main,
           'originalLocObjectUnchanged': digest(products / 'Loc.o')['sha256'] == 'b43d4782c070f6c255f7a4ea26b517c608969ad3a37cf1587ada2730ff0effa9',
           'probeBinary': digest(root / 'NativeLocIsolationProbe') if (root / 'NativeLocIsolationProbe').exists() else None,
           'original86PassingObservationsNotRerun': True,
           'previousFailuresAndTestSourceRetained': True,
           'fullAppUIAcceptance': 'NOT_RUN', 'mountedVoiceOverAcceptance': 'NOT_RUN'}
(root / 'evidence/receipt-r4.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'root': str(root), 'compileExitCode': compile_record['exitCode'],
                 'runs': [{'exitCode': r['exitCode'],
                           'language': r['actualResult']['requestedLanguage'] if r['actualResult'] else None,
                           'observations': len(r['actualResult']['observations']) if r['actualResult'] else 0,
                           'failedCount': r['actualResult']['failedCount'] if r['actualResult'] else None,
                           'localeMatches': r['actualResult']['localeMatches'] if r['actualResult'] else None,
                           'resourceSelectionMatches': r['actualResult']['resourceSelectionMatches'] if r['actualResult'] else None}
                          for r in runs],
                 'resourcesUnchanged': receipt['originalBundleAndMainResourcesUnchanged']}, ensure_ascii=False))
