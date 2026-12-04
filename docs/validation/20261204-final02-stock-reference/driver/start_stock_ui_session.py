import datetime
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys

ROOT = Path('/Users/m1/builds/pinkha-final02-stock-anytype-7f4faf14-20261204')
PRODUCTS = ROOT / 'UIAutomationSessionDerivedData/Build/Products'
ORIGINAL = PRODUCTS / 'StockReferenceUITests_iphonesimulator27.0-arm64.xctestrun'
DEVELOPER = '/Applications/Xcode.app/Contents/Developer'
UDID = 'E925ADC8-4E5F-498E-8DD8-6981C3BFC21C'
session = sys.argv[1]
assert re.fullmatch('stock-[0-9a-f]{32}', session)
assert json.loads((ROOT / 'evidence/stock-session-driver-build-r2.json').read_text())['exitCode'] == 0
assert hashlib.sha256((ROOT / 'control/UIAutomationSession/StockReferenceUITests.swift').read_bytes()).hexdigest() == '08c06c9105be1941d54eae7edf96c7c5feeeeed52a1423ad9f4e78da501efed7'
assert hashlib.sha256(ORIGINAL.read_bytes()).hexdigest() == 'd76b8054524d9ba1a69e7cf159f73bc72df69e58adaa36b092980b5995fc5fa0'
ps = subprocess.check_output(['/bin/ps', '-axo', 'pid,comm'], text=True, timeout=10).splitlines()[1:]
assert not [p for p in ps if Path(p.split(None, 1)[-1]).name in ('xcodebuild', 'swift-frontend', 'clang')]
descriptor = PRODUCTS / (session + '.xctestrun')
receipt_path = ROOT / 'evidence' / (session + '.json')
log_path = ROOT / 'evidence' / (session + '.log')
result_path = ROOT / 'evidence' / (session + '.xcresult')
assert not any(p.exists() for p in (descriptor, receipt_path, log_path, result_path))
data = plistlib.loads(ORIGINAL.read_bytes())
data['StockReferenceUITests']['EnvironmentVariables']['STOCK_REFERENCE_SESSION'] = session
descriptor.write_bytes(plistlib.dumps(data, sort_keys=True))
command = [DEVELOPER + '/usr/bin/xcodebuild', '-xctestrun', str(descriptor), '-destination', 'platform=iOS Simulator,id=' + UDID, '-destination-timeout', '90', '-jobs', '1', '-parallel-testing-enabled', 'NO', '-resultBundlePath', str(result_path), '-only-testing:StockReferenceUITests/StockReferenceUITests/testInteractiveSession', 'test-without-building']
receipt = {'session': session, 'startedUTC': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'source': '7f4faf14b1d14274564a182c223d408527ce028f', 'device': UDID, 'controllerPID': os.getpid(), 'status': 'RUNNING', 'command': command, 'testSourceSHA256': '08c06c9105be1941d54eae7edf96c7c5feeeeed52a1423ad9f4e78da501efed7', 'descriptorSHA256': hashlib.sha256(descriptor.read_bytes()).hexdigest(), 'scope': 'Continuous public XCUI interaction with unchanged installed stock App; only runner Documents command/results files are writable by host'}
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
