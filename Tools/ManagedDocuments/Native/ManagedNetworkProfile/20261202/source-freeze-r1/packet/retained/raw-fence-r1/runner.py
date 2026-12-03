import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import traceback


WORKTREE = Path('/mnt/development/projects/pro02-managed-network-authorization-20261202')
EVIDENCE = Path('/mnt/development/projects/evidence/pro02-managed-network-authorization-20261202/raw-fence-r1')
COMMIT = '3a5f43baab4f7dd63b9898e29196b32cf298ce66'
MANIFEST_SHA256 = '25883a39fd8c7001e2004b5ac5eb44f91c3e612db14b0cf698b1573f118304fe'
GO = Path('/home/ubuntu/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64/bin/go')
GO_SHA256 = 'de0ae3e082ce7599eae4fb69fa2ef1e43b8f31ffd3fce62cdf81930aa9005050'
SELECTOR = '^TestManagedTreeNativeTransportACLDeliveryFences$'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=WORKTREE, text=True).strip()


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def write_json(name, value):
    path = EVIDENCE / name
    with path.open('x') as stream:
        json.dump(value, stream, sort_keys=True, ensure_ascii=True, indent=2)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())


assert git('rev-parse', 'HEAD') == COMMIT
assert not git('status', '--porcelain')
assert sha(EVIDENCE / 'source-manifest.json') == MANIFEST_SHA256
assert sha(GO) == GO_SHA256
manifest = json.loads((EVIDENCE / 'source-manifest.json').read_text())
for item in manifest['files']:
    assert item['present'] and sha(WORKTREE / item['path']) == item['sha256'], item['path']

environment = os.environ.copy()
environment.update({
    'GOTOOLCHAIN': 'local',
    'GOPATH': '/home/ubuntu/go',
    'GOMODCACHE': '/home/ubuntu/go/pkg/mod',
    'GOCACHE': '/home/ubuntu/.cache/go-build',
    'GOMAXPROCS': '2',
})
assert subprocess.check_output([str(GO), 'env', 'GOWORK'], cwd=WORKTREE / 'sync',
                               env=environment, text=True).strip() == str(WORKTREE / 'go.work')

command = [str(GO), 'test', '-race', '-mod=readonly', '-p=2', '-count=1',
           '-timeout=5m', '-run', SELECTOR, '-v', './commonspace/sync/objectsync']
started = now()
write_json('RUNNING.json', {'pid': os.getpid(), 'startedAt': started, 'sourceCommit': COMMIT})
write_json('input.json', {
    'schema': 'pro02-managed-native-raw-fence-input-v1',
    'sourceCommit': COMMIT,
    'sourceTree': git('rev-parse', 'HEAD^{tree}'),
    'sourceManifestSHA256': MANIFEST_SHA256,
    'runnerSHA256': sha(Path(__file__)),
    'command': command,
    'cwd': str(WORKTREE / 'sync'),
    'selectedTests': [SELECTOR],
    'environmentOverrides': {key: environment[key] for key in
                             ['GOTOOLCHAIN', 'GOPATH', 'GOMODCACHE', 'GOCACHE', 'GOMAXPROCS']},
    'startedAt': started,
    'managedProductionPolicyEnabled': False,
    'scope': 'original native raw delivery / local signed ACL / original stream queue',
    'excluded': ['transport19 replay', 'live coordinator consensus', 'SDK source bootstrap',
                 'node responsibility/configuration admission', 'Apple', 'production activation'],
})

start = time.monotonic()
code = None
controller_error = None
with (EVIDENCE / 'test.log').open('xb') as log:
    try:
        completed = subprocess.run(command, cwd=WORKTREE / 'sync', env=environment,
                                   stdout=log, stderr=subprocess.STDOUT, timeout=1800)
        code = completed.returncode
    except Exception as error:
        controller_error = type(error).__name__
        log.write(traceback.format_exc().encode())

changed = []
for item in manifest['files']:
    path = WORKTREE / item['path']
    if not path.is_file() or sha(path) != item['sha256']:
        changed.append(item['path'])
head_after = git('rev-parse', 'HEAD')
status_after = git('status', '--porcelain')
text = (EVIDENCE / 'test.log').read_text(errors='replace')
test_pass = '--- PASS: TestManagedTreeNativeTransportACLDeliveryFences (' in text
passed = code == 0 and test_pass and not changed and head_after == COMMIT and not status_after
result = {
    'schema': 'pro02-managed-native-raw-fence-result-v1',
    'status': 'PASS' if passed else 'FAIL_OR_NOT_EXECUTED',
    'sourceCommit': COMMIT,
    'startedAt': started,
    'endedAt': now(),
    'wallSeconds': round(time.monotonic() - start, 6),
    'exitCode': code,
    'controllerErrorType': controller_error,
    'selectedTestPassed': test_pass,
    'sourceUnchanged': not changed and head_after == COMMIT and not status_after,
    'changedPaths': changed,
    'headAfter': head_after,
    'gitStatusAfter': status_after,
    'logSHA256': sha(EVIDENCE / 'test.log'),
    'inputSHA256': sha(EVIDENCE / 'input.json'),
    'runnerSHA256': sha(Path(__file__)),
    'sourceManifestSHA256': MANIFEST_SHA256,
    'productionManagedPolicyEnabled': False,
}
write_json('result.json', result)
print(json.dumps(result, sort_keys=True, ensure_ascii=True))
raise SystemExit(0 if passed else 1)
