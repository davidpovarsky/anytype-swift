import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import time
import sys

ROOT = Path('/Users/m1/builds/pinkha-final02-stock-ipad-7f4-ce20bf8d-20261204')
SESSION = sys.argv.pop(1)
assert re.fullmatch('stock-[0-9a-f]{32}', SESSION)
UDID = json.loads((ROOT / 'evidence/ipad-device-preparation.json').read_text())['deviceUDID']
parser = argparse.ArgumentParser()
parser.add_argument('operation', choices=['send', 'read'])
parser.add_argument('id')
parser.add_argument('--command')
args = parser.parse_args()
assert re.fullmatch('[0-9]{3}-[a-z0-9-]+', args.id)
registry = json.loads((ROOT / 'evidence' / (SESSION + '-container.json')).read_text())
container = Path(registry['containerRoot'])
assert registry['session'] == SESSION and registry['ready']['targetBundle'] == 'io.anytype.app.dev'
assert str(container).startswith('/Users/m1/Library/Developer/CoreSimulator/Devices/' + UDID + '/data/Containers/Data/Application/')
result_file = container / 'results' / (args.id + '.json')
if args.operation == 'send':
    command = json.loads(args.command)
    assert command['action'] in ['inspect', 'tap', 'tapPoint', 'type', 'typeFocused', 'drag', 'swipeUp', 'swipeDown', 'backgroundAndReturn', 'relaunch', 'finish']
    target = container / 'pending' / (args.id + '.json')
    assert not any((container / folder / target.name).exists() for folder in ['pending', 'delivered', 'results'])
    temporary = target.with_suffix('.staged')
    command_evidence = ROOT / 'evidence' / (SESSION + '-commands')
    command_evidence.mkdir(exist_ok=True)
    command_copy = command_evidence / target.name
    assert not command_copy.exists(), 'Do not repeat a dispatched command'
    command_bytes = json.dumps(command, ensure_ascii=False).encode('utf-8')
    command_copy.write_bytes(command_bytes)
    temporary.write_bytes(command_bytes)
    os.replace(temporary, target)
deadline = time.monotonic() + 8
while not result_file.exists() and time.monotonic() < deadline:
    time.sleep(0.2)
if not result_file.exists():
    print(json.dumps({'id': args.id, 'result': 'PENDING', 'delivered': (container / 'delivered' / result_file.name).exists()}))
    raise SystemExit(0)
out = ROOT / 'evidence' / (SESSION + '-observations')
out.mkdir(exist_ok=True)
result = json.loads(result_file.read_text())
def preserve(source):
    dest = out / source.name
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if dest.exists():
        assert hashlib.sha256(dest.read_bytes()).hexdigest() == digest
    else:
        shutil.copy2(source, dest)
    return {'path': str(dest), 'sha256': digest, 'bytes': dest.stat().st_size}
receipt = {'nativeResult': preserve(result_file)}
if result.get('nativeScreenshot'):
    screenshot = container / 'results' / result['nativeScreenshot']
    assert screenshot.parent == result_file.parent and screenshot.suffix == '.png'
    receipt['nativeScreenshot'] = preserve(screenshot)
tree = result.pop('accessibilityTree', '')
controls = [line.strip() for line in tree.splitlines() if any(word in line for word in ['Button,', 'StaticText,', 'TextView,', 'TextField,', 'Switch,', 'Slider,', 'Cell,', 'NavigationBar,', 'Menu,', 'Alert,', 'Keyboard,'])]
print(json.dumps({'observation': result, 'evidence': receipt, 'controls': controls}, ensure_ascii=False))
