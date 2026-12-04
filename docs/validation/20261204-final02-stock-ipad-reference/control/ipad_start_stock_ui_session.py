import datetime
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys

ROOT = Path('/Users/m1/builds/pinkha-final02-stock-ipad-7f4-ce20bf8d-20261204')
PRODUCTS = ROOT / 'TestProducts'
ORIGINAL = PRODUCTS / 'StockReferenceUITests_iphonesimulator27.0-arm64.xctestrun'
DEVELOPER = '/Applications/Xcode.app/Contents/Developer'
device_preparation = json.loads((ROOT / 'evidence/ipad-device-preparation.json').read_text())
assert device_preparation['status'] == 'ORIGINAL_APP_INSTALLED_NO_XCTEST_DISPATCH'
UDID = device_preparation['deviceUDID']
(ROOT / 'control').mkdir(exist_ok=True)
(ROOT / 'control/ipad_start_stock_ui_session.py').write_bytes(Path(__file__).read_bytes())
session = sys.argv[1]
assert re.fullmatch('stock-[0-9a-f]{32}', session)
assert json.loads((ROOT / 'evidence/input-qualification.json').read_text())['status'] == 'INPUTS_QUALIFIED_NO_NATIVE_DISPATCH'
assert hashlib.sha256((ROOT / 'InputIdentity/StockReferenceUITests.swift').read_bytes()).hexdigest() == '08c06c9105be1941d54eae7edf96c7c5feeeeed52a1423ad9f4e78da501efed7'
assert hashlib.sha256(ORIGINAL.read_bytes()).hexdigest() == 'd76b8054524d9ba1a69e7cf159f73bc72df69e58adaa36b092980b5995fc5fa0'
ps = subprocess.check_output(['/bin/ps', '-axo', 'pid,comm'], text=True, timeout=10).splitlines()[1:]
assert not [p for p in ps if Path(p.split(None, 1)[-1]).name in ('xcodebuild',)]
descriptor = PRODUCTS / (session + '.xctestrun')
receipt_path = ROOT / 'evidence' / (session + '.json')
log_path = ROOT / 'evidence' / (session + '.log')
result_path = ROOT / 'evidence' / (session + '.xcresult')
assert not any(p.exists() for p in (descriptor, receipt_path, log_path, result_path))
data = plistlib.loads(ORIGINAL.read_bytes())
data['StockReferenceUITests']['EnvironmentVariables']['STOCK_REFERENCE_SESSION'] = session
descriptor.write_bytes(plistlib.dumps(data, sort_keys=True))
command = [DEVELOPER + '/usr/bin/xcodebuild', '-xctestrun', str(descriptor), '-destination', 'platform=iOS Simulator,id=' + UDID, '-destination-timeout', '90', '-jobs', '1', '-parallel-testing-enabled', 'NO', '-resultBundlePath', str(result_path), '-only-testing:StockReferenceUITests/StockReferenceUITests/testInteractiveSession', 'test-without-building']
receipt = {'session': session, 'startedUTC': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'source': '7f4faf14b1d14274564a182c223d408527ce028f', 'device': UDID, 'controllerPID': os.getpid(), 'status': 'RUNNING', 'command': command, 'testSourceSHA256': '08c06c9105be1941d54eae7edf96c7c5feeeeed52a1423ad9f4e78da501efed7', 'descriptorSHA256': hashlib.sha256(descriptor.read_bytes()).hexdigest(), 'scope': 'Transferred original stock App and byte-identical existing external public XCTest driver on an isolated iPad. Test without building. Only runner Documents command/results files writable by host', 'originalDescriptorSHA256': 'd76b8054524d9ba1a69e7cf159f73bc72df69e58adaa36b092980b5995fc5fa0', 'inputQualificationSHA256': hashlib.sha256((ROOT / 'evidence/input-qualification.json').read_bytes()).hexdigest()}
receipt_path.write_text(json.dumps(receipt, indent=2))
with log_path.open('wb') as log:
    process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env=dict(os.environ, DEVELOPER_DIR=DEVELOPER))
    receipt['xcodebuildPID'] = process.pid
    receipt_path.write_text(json.dumps(receipt, indent=2))
    try:
        code = process.wait(timeout=1320)
    except subprocess.TimeoutExpired:
        process.terminate()
        code = process.wait(timeout=30)
        receipt['ownedControllerTimeout'] = True
receipt.update(status='TERMINAL', exitCode=code, finishedUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(), logSHA256=hashlib.sha256(log_path.read_bytes()).hexdigest())
receipt_path.write_text(json.dumps(receipt, indent=2))
print(json.dumps(receipt))
raise SystemExit(code)
