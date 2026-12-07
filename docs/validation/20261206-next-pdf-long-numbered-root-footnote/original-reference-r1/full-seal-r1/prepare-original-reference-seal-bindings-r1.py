#!/usr/bin/env python3
"""Prepare immutable custody inputs on GCP only; never launch the Mac sealer."""
import ast, base64, difflib, hashlib, json, os, pathlib

P = pathlib.Path
B = P('/mnt/development/projects/evidence/pinkha-next-255b921a')
D = B / 'pdf-numbered-root-original-reference-full-seal-r1'
def sha(data):
    return hashlib.sha256(data).hexdigest()
def put(name, data):
    path = D / name
    with path.open('xb') as handle:
        handle.write(data)
    assert path.read_bytes() == data
    return {'file': name, 'bytes': len(data), 'sha256': sha(data)}
def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
def functions(text):
    return {x.name: ast.get_source_segment(text, x) for x in ast.parse(text).body if isinstance(x, ast.FunctionDef)}

seal = (D / 'original-reference-full-seal-r1.py').read_bytes()
assert len(seal) == 33443 and sha(seal) == '38c7fbc449fbc6eefd1dae6ec36b67676309918be81caf54e468a969fc90d2b6'
template = (D / 'accepted-file-backed-ssh-118b.py').read_text()
assert sha(template.encode()) == '118b4ec3869ec690e4706062f961e232cfd26ba0e82d9a81681bba9b09b39a8f'

paths = []
def include(directory, names):
    for name in names.split():
        paths.append((directory + '/' + name, B / directory / name))
include('pdf-numbered-root-original-reference-native-plan-r1', '''
README.md current-peers.json gcp-launch-source-files.json invoke-original-reference-native-r1.py
native-bindings.json original-context-reference-r1-remote.py original-context-reference-r1-spec.json
original-context-reference-r1-strict-ssh.py original-numbered-root-reference-controller-r1.py
public-readback.json root-native-allocation-r1.json root-native-source-review-r1.json
run-original-context-reference-r1.py single-native-invocation-r1.json source-binding-verification.json
source-freeze-r3.json source-stage-r3-independent-closure.json verify-original-reference-native-bindings-r1.py
''')
include('pdf-numbered-root-original-reference-native-postflight-r1', '''
original-reference-independent-observer-r1.py original-reference-independent-readback-r1-ssh.py
prepare-original-reference-native-postflight-r1.py source-binding.json
reference-native-independent-readback-r1.transport.json reference-native-independent-readback-r1.stdout
reference-native-independent-readback-r1.stderr
''')
include('pdf-numbered-root-reference-launch-copy-r1', '''
source-copy-handoff-r1.json root-copy-allocation-r1.json root-copy-source-review-r1.json
public-readback.json single-invocation-r1.json launch-copy-r1-transport.json
launch-copy-r1-transport.stdout launch-copy-r1-transport.stderr launch-copy-independent-closure-r1.transport.json
''')
include('pdf-numbered-root-original-reference-source-stage-r3', '''
PLAN.md derivation.json prior-source-pin-proof.json public-readback.json root-source-review-r1.json
root-source-stage-allocation-r3.json root-inverse-probe-failure-r1.json source-stage-r3-transport.json
source-stage-r3-transport.stdout source-stage-r3-transport.stderr source-success-readback-r1.transport.json
''')
for name in ['pdf-numbered-root-original-context-reference-r1-transport.json',
             'pdf-numbered-root-original-context-reference-r1-transport.stdout',
             'pdf-numbered-root-original-context-reference-r1-transport.stderr']:
    paths.append((name, B / name))
for name in ['source-derivation.json', 'full-seal-source.diff', 'prepare-original-reference-full-seal-r1.py',
             'prepare-original-reference-seal-bindings-r1.py', 'accepted-baseline-sealer-fcc035.py',
             'accepted-file-backed-ssh-118b.py']:
    paths.append(('custody-source/' + name, D / name))

files = {}
for name, path in paths:
    assert name not in files and path.is_file() and not path.is_symlink()
    raw = path.read_bytes()
    assert len(raw) <= 2 * 1024**2, (str(path), len(raw))
    files[name] = {'bytes': len(raw), 'sha256': sha(raw), 'base64': base64.b64encode(raw).decode()}

observations = []
for name in ['pdf-numbered-root-original-context-reference-r1-transport.json',
             'pdf-numbered-root-original-reference-native-postflight-r1/reference-native-independent-readback-r1.transport.json']:
    path = B / name
    raw = path.read_bytes()
    receipt = json.loads(raw)
    assert receipt['exitCode'] == 0 and receipt['allOwnedTransportProcessesClosed'] is True
    assert len(receipt['retired']) == 1
    retired = receipt['retired'][0]
    assert retired['retired'] and retired['wait4ReapedExactOwnPID'] and retired['futureSignalAuthority'] is False
    pid = retired['pid']
    current = {'numericPID': pid, 'numericPGID': pid, 'groupMembers': []}
    for p in P('/proc').iterdir():
        if not p.name.isdigit():
            continue
        try:
            text = (p / 'stat').read_text()
        except (FileNotFoundError, ProcessLookupError):
            continue
        suffix = text[text.rfind(')') + 2:].split()
        assert len(suffix) > 2
        if int(suffix[2]) == pid:
            current['groupMembers'].append(int(p.name))
    for key, fn in [('pidProbe', os.kill), ('groupProbe', os.killpg)]:
        try:
            fn(pid, 0)
            current[key] = 'PRESENT'
        except ProcessLookupError:
            current[key] = 'ESRCH'
        except PermissionError:
            current[key] = 'EPERM'
    assert current['pidProbe'] == current['groupProbe'] == 'ESRCH' and not current['groupMembers']
    observations.append({'path': str(path), 'bytes': len(raw), 'sha256': sha(raw),
                         'historicalOwnedClosure': retired, 'currentReadOnlyObservation': current})

payload = encoded({'files': files, 'gcpPriorSSHObservation': observations})
assert len(payload) <= 4 * 1024**2
payload_row = put('original-reference-full-seal-r1-payload.json', payload)
changes = [
    ('One finite create-only copy of frozen original-reference launch files; no native, cache or Git mutation.',
     'One finite immutable original-reference custody seal; no native, cache or Git mutation.'),
    ('pdf-numbered-root-reference-launch-copy-r1', 'pdf-numbered-root-original-reference-full-seal-r1'),
    ('original-reference-launch-copy-r1.py', 'original-reference-full-seal-r1.py'),
    ('original-reference-launch-copy-r1-payload.json', 'original-reference-full-seal-r1-payload.json'),
    ('62dd2f6c14f2a3e65d17b71a1216dab0449c8ebb306ac92677dd43d1ce8177ec', sha(seal)),
    ('e96d36516a6a214004b60846a6a52b444452f666d24a23a538b7f84aac6587a5', sha(payload)),
    ('launch-copy-r1-transport', 'full-seal-r1-transport'),
    ('pinkha-numbered-root-original-reference-source-ssh/1', 'pinkha-numbered-root-original-reference-full-seal-ssh/1'),
    ('REFERENCE.stat().st_size==24778', 'REFERENCE.stat().st_size==' + str(len(seal))),
    ('PAYLOAD.stat().st_size==75175', 'PAYLOAD.stat().st_size==' + str(len(payload))),
    ("['SOURCE_ONLY_STAGED_VERIFIED','SOURCE_NO_DISPATCH','SOURCE_STAGE_FAILED']",
     "['ORIGINAL_REFERENCE_FULL_PACKET_SEALED','CUSTODY_FAILED_RETAINED']"),
    ("(result['status']=='SOURCE_ONLY_STAGED_VERIFIED')", "(result['status']=='ORIGINAL_REFERENCE_FULL_PACKET_SEALED')"),
]
ssh = template
applied = []
for old, new in changes:
    count = ssh.count(old)
    assert count > 0 and new not in ssh, (old, count)
    ssh = ssh.replace(old, new)
    applied.append({'old': old, 'new': new, 'count': count})
assert functions(ssh) == functions(template)
inverse = ssh
for change in reversed(applied):
    assert inverse.count(change['new']) == change['count']
    inverse = inverse.replace(change['new'], change['old'])
assert inverse == template
ast.parse(ssh)
ssh_row = put('original-reference-full-seal-r1-ssh.py', ssh.encode())
diff = ''.join(difflib.unified_diff(template.splitlines(True), ssh.splitlines(True), fromfile='accepted-118b', tofile='reference-seal-ssh'))
diff_row = put('strict-ssh-binding.diff', diff.encode())
proof = {'schema': 'pinkha-original-reference-custody-source-binding/1', 'executed': False,
         'originalSource': '0434644ea14d526e5e4583237deaa2022a9332f9',
         'sealer': {'file': 'original-reference-full-seal-r1.py', 'bytes': len(seal), 'sha256': sha(seal)},
         'payload': payload_row, 'ssh': ssh_row, 'sshDelta': diff_row,
         'acceptedSSH': {'bytes': len(template.encode()), 'sha256': sha(template.encode())},
         'unchangedSSHFunctions': list(functions(ssh)), 'fullSSHInverseExact': True,
         'substitutions': applied, 'copiedInputFiles': {n: {k: v for k, v in row.items() if k != 'base64'} for n, row in files.items()},
         'combinedCustodyDiskBytes': 512 * 1024**2, 'memoryBytes': 256 * 1024**2,
         'remoteSeconds': 300, 'strictSSHSeconds': 340, 'nativeInvocations': 0,
         'knownNativePayloadMinimumBytes': 179132092, 'originalArtifacts': 37, 'originalArtifactBytes': 131937072,
         'originalOracleSHA256': '70a6183b05b8b9605ee6755094865cfdcf787a206c739ae9a5ef92831de13402',
         'productAcceptance': 'NOT_ASSERTED', 'copy804': 'OPEN', 'color69': 'OPEN'}
proof_row = put('custody-source-binding.json', encoded(proof))
print(json.dumps({'directory': str(D), 'payload': payload_row, 'ssh': ssh_row, 'binding': proof_row,
                  'delta': diff_row, 'inputFiles': len(files), 'executed': False}, sort_keys=True))
