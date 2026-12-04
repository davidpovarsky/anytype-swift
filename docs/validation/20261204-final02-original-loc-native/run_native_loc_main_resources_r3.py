import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

payload = json.loads(sys.argv[1])
previous = Path('/Users/m1/builds/pinkha-final02-loc-native-1e6cf9e5-20261204')
source = Path('/Users/m1/builds/pinkha-final02-20261203/source')
root = Path('/Users/m1/builds/pinkha-final02-loc-native-main-resources-1e6cf9e5-20261204')
device = 'CBF415CA-4D61-45A2-A369-459399962F94'
env = os.environ.copy()
env['DEVELOPER_DIR'] = '/Applications/Xcode_27.2.app/Contents/Developer'
for key in ['PACKAGE_RESOURCE_BUNDLE_PATH', 'PACKAGE_RESOURCE_BUNDLE_URL']:
    env.pop(key, None)


def digest(path):
    b = path.read_bytes()
    return {'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


def inventory(path):
    return [{'path': str(p.relative_to(path)), **digest(p)}
            for p in sorted(path.rglob('*')) if p.is_file()]


def owned_device():
    result = subprocess.run(['/usr/bin/xcrun', 'simctl', 'list', 'devices', '--json'],
                            env=env, capture_output=True, text=True, check=True, timeout=10)
    rows = [d for ds in json.loads(result.stdout)['devices'].values()
            for d in ds if d['udid'] == device]
    assert len(rows) == 1 and rows[0]['state'] == 'Shutdown'
    return rows[0]


assert not root.exists(), 'Never overwrite previous evidence'
before_device = owned_device()
assert digest(previous / 'NativeLocProbe')['sha256'] == '6b2026f9595f7c78d3c3cd08efad61767fc17d9f0ee9abd8e1bc0262a6172e00'
assert digest(previous / 'NativeLocProbe.swift')['sha256'] == 'ef6ff502114c806cc86f52df35d3e174a235d69e2e8555b835ff21ef267c3960'
bundle_inventory = inventory(previous / 'Loc_Loc.bundle')
project = source / 'Anytype.xcodeproj/project.pbxproj'
parsed = json.loads(subprocess.run(['/usr/bin/plutil', '-convert', 'json', '-o', '-', str(project)],
                                  capture_output=True, text=True, check=True, timeout=10).stdout)
objects = parsed['objects']
group = objects['03A46A42231417D6009AC10C']
actual_paths = ['Anytype/Resources/Strings/' + objects[c]['path'] for c in group['children']]
assert actual_paths == [r['path'] for r in payload['originalResourceMembers']]
for record in payload['originalResourceMembers']:
    assert digest(source / record['path'])['sha256'] == record['sha256']
root.mkdir()
(root / 'evidence').mkdir()
shutil.copy2(previous / 'NativeLocProbe', root / 'NativeLocProbe')
shutil.copytree(previous / 'Loc_Loc.bundle', root / 'Loc_Loc.bundle')
for record in payload['originalResourceMembers']:
    original = source / record['path']
    destination = root / original.parent.name / original.name
    destination.parent.mkdir(exist_ok=True)
    shutil.copy2(original, destination)
    assert digest(destination)['sha256'] == record['sha256']
(root / 'evidence/original-main-resource-membership.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n')
runs = []
for language, locale in [('he', 'he_IL'), ('en', 'en_US')]:
    command = ['/usr/bin/xcrun', 'simctl', 'spawn', '--standalone', device,
               str(root / 'NativeLocProbe'), '-AppleLanguages', '(' + language + ')',
               '-AppleLocale', locale, '--language', language]
    started = time.time()
    try:
        result = subprocess.run(command, cwd=root, env=env, capture_output=True, timeout=40)
        code, stdout, stderr, timed_out = result.returncode, result.stdout, result.stderr, False
    except subprocess.TimeoutExpired as error:
        code, stdout, stderr, timed_out = None, error.stdout or b'', error.stderr or b'', True
    prefix = root / 'evidence' / ('run-' + language + '-r3')
    prefix.with_suffix('.stdout').write_bytes(stdout)
    prefix.with_suffix('.stderr').write_bytes(stderr)
    try:
        output = json.loads(stdout)
    except (ValueError, UnicodeError):
        output = None
    record = {'command': command, 'startedAt': started, 'finishedAt': time.time(),
              'exitCode': code, 'timedOut': timed_out,
              'stdout': digest(prefix.with_suffix('.stdout')),
              'stderr': digest(prefix.with_suffix('.stderr')), 'actualResult': output}
    prefix.with_suffix('.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n')
    runs.append(record)
receipt = {'status': 'EXECUTED_ORIGINAL_LOC_WITH_ORIGINAL_MAIN_LANGUAGE_RESOURCES',
           'noCompilerOrSimulatorBoot': True, 'deviceBefore': before_device,
           'deviceAfter': owned_device(), 'probeBytesAndAssertionsUnchanged': True,
           'probeBinary': digest(root / 'NativeLocProbe'),
           'originalAndCopiedBundleUnchanged': inventory(previous / 'Loc_Loc.bundle') == bundle_inventory == inventory(root / 'Loc_Loc.bundle'),
           'mainResourceMembers': payload, 'noBundleOrLanguageOverride': True,
           'runs': runs, 'fullAppUIAcceptance': 'NOT_RUN', 'mountedVoiceOverAcceptance': 'NOT_RUN'}
(root / 'evidence/receipt-r3.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'root': str(root), 'runs': [{'exitCode': r['exitCode'],
                  'language': r['actualResult']['requestedLanguage'] if r['actualResult'] else None,
                  'localeMatches': r['actualResult']['localeMatches'] if r['actualResult'] else None,
                  'resourceSelectionMatches': r['actualResult']['resourceSelectionMatches'] if r['actualResult'] else None,
                  'failedCount': r['actualResult']['failedCount'] if r['actualResult'] else None} for r in runs],
                  'copiedBundleUnchanged': receipt['originalAndCopiedBundleUnchanged']}, ensure_ascii=False))
