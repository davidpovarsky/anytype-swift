#!/usr/bin/env python3
"""Finite source-only binding verification; no subprocess, host, Git or native calls."""
from pathlib import Path
import ast
import datetime
import difflib
import hashlib
import json
import re

BASE = Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
OUT = BASE / 'pdf-numbered-root-original-reference-native-plan-r1'
INPUT = BASE / 'pdf-numbered-root-original-reference-native-binding-inputs-r1'
SOURCE = BASE / 'pdf-numbered-root-original-reference-source-stage-r3'
TEMPLATE = INPUT / 'numbered-cooperative-final-r2'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def exact(path, expected):
    raw = path.read_bytes()
    assert digest(raw) == expected, str(path)
    return raw


def row(path):
    raw = path.read_bytes()
    return {'path': str(path), 'bytes': len(raw), 'sha256': digest(raw),
            'gitBlob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def functions(text):
    return {n.name: ast.get_source_segment(text, n) for n in ast.walk(ast.parse(text))
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}


def reverse_unified(new, patch):
    lines, diff = new.splitlines(True), patch.splitlines(True)
    assert diff[0].startswith('--- ') and diff[1].startswith('+++ ')
    cursor, index, restored = 0, 2, []
    while index < len(diff):
        m = re.fullmatch(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n', diff[index])
        assert m, repr(diff[index])
        old_count = int(m.group(2) or 1)
        new_start, new_count = int(m.group(3)), int(m.group(4) or 1)
        position = new_start - 1 if new_count else new_start
        assert cursor <= position <= len(lines)
        restored.extend(lines[cursor:position]); cursor = position
        index += 1; before, after = [], []
        while index < len(diff) and not diff[index].startswith('@@ '):
            line = diff[index]; assert line[:1] in {' ', '+', '-'}
            if line[:1] in {' ', '-'}: before.append(line[1:])
            if line[:1] in {' ', '+'}: after.append(line[1:])
            index += 1
        assert len(before) == old_count and len(after) == new_count
        assert lines[cursor:cursor + new_count] == after
        cursor += new_count; restored.extend(before)
    restored.extend(lines[cursor:])
    return ''.join(restored)


def put(name, raw):
    if isinstance(raw, str): raw = raw.encode()
    path = OUT / name
    with path.open('xb') as f: f.write(raw)
    assert path.read_bytes() == raw
    return row(path)


old_files = {
    'spec': ('baseline-r1-final-spec-cooperative-r2.json', '1fd6b139eeb6a56f96cf355c5d9028ce9ed740367b19ec148ba934332a4d3008'),
    'wrapper': ('run-baseline-r1-cooperative-final-r2.py', '400e9f980846a08673a3b86934f43d9391ce148b22d01df559a7242b5a717fe2'),
    'remote': ('baseline-r1-remote-cooperative-final-r2.py', '31f6cf26ef172eb13e1bc67a75969edb2cc6b428835edbaf713ea7c6164f6013'),
    'ssh': ('baseline-r1-strict-ssh-cooperative-final-r2.py', 'd71c70421182f846cb606cdefe21a284de1d4241cad3e22bfe15419d1b1d0f3f'),
}
bindings_raw = exact(OUT / 'native-bindings.json', '83516fa66e6bc436b3af26f549724652818c438bf5564ebb98eef3564878a6b5')
bindings = json.loads(bindings_raw)
assert bindings['status'] == 'SOURCE_ONLY_NATIVE_UNALLOCATED_UNEXECUTED'
assert bindings['source'] == '0434644ea14d526e5e4583237deaa2022a9332f9'
assert bindings['packageTrackedInputs'] == 292 and bindings['nativeInvocations'] == 0
proof = {'schema': 'pinkha-original-reference-source-binding-verification/1',
         'at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
         'status': 'SOURCE_BINDINGS_VERIFIED_ONLY', 'nativeInvocations': 0,
         'originalBaselineOutcome': '0 PASS / 2 FAIL / 8 failed assertions / 0 unexpected',
         'currentSourceAllocation': {'diskBytes': 160 * 1024**2, 'memoryBytes': 256 * 1024**2},
         'nativeAllocationGranted': False, 'currentHeadingAllocationRequiresClosureBeforePDFGrant': True,
         'wholeFileInverses': {}, 'functionEquality': {}}
for role, (name, expected) in old_files.items():
    old = exact(TEMPLATE / name, expected).decode()
    entry = bindings['bindings'][role]
    new = exact(OUT / entry['file'], entry['sha256']).decode()
    delta = exact(OUT / (role + '-bindings.diff'), bindings['bindingDiffs'][role]['sha256']).decode()
    expected_delta = ''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                           fromfile='actual-baseline-' + role, tofile='original-reference-' + role))
    assert delta == expected_delta
    inverse = reverse_unified(new, delta)
    assert inverse == old and digest(inverse.encode()) == expected
    proof['wholeFileInverses'][role] = {'oldSHA256': expected, 'newSHA256': entry['sha256'],
                                      'inverseSHA256': digest(inverse.encode()), 'exact': True}
    if role != 'spec':
        left, right = functions(old), functions(new)
        assert left.keys() == right.keys()
        changed = [key for key in left if left[key] != right[key]]
        if role == 'remote':
            assert changed == ['reconcile']
            corrected = right['reconcile'].replace('original-context-reference-r1-launch-result.json', 'baseline-r1-launch-result.json').replace("BASE/'original-context-reference'", "BASE/'baseline'")
            assert corrected == left['reconcile']
        else: assert not changed
        proof['functionEquality'][role] = {'functions': len(left), 'changed': changed}
original_controller = exact(TEMPLATE / 'baseline-controller-cooperative-r2.py', '2348056b7ffbb1d22f36f7a3667cfd009b290d52a19e72bef445f65305cc2f3a')
capture_controller = exact(OUT / 'original-numbered-root-reference-controller-r1.py', 'a09d9629435394b1017d30a143153c397fb03fc8daf3fccce29f1a0712b099bc')
assert functions(original_controller.decode()) == functions(capture_controller.decode())
assert len(functions(capture_controller.decode())) == 18
proof['functionEquality']['controller'] = {'functions': 18, 'changed': []}
freeze_raw = exact(SOURCE / 'source-freeze-r3.json', '4984f9e774a9f6957649c8ecc36cf8e7934b23ec21b04bc98dff31eb9abbb7d5')
closure_raw = exact(SOURCE / 'source-stage-r3-independent-closure.json', '2beaed49355e52a9fcad572b15c4fd554680692a7fca03dac0d36d981c66f456')
stage_raw = exact(SOURCE / 'source-stage-r3-raw-receipt.json', '23f648ada891b258c81f414bd3ec26415d2a0828a1dc401f36b8bb0b168ff3b2')
freeze, stage = json.loads(freeze_raw), json.loads(stage_raw)
spec = json.loads((OUT / bindings['bindings']['spec']['file']).read_bytes())
assert spec['sourceFreeze'] == freeze == bindings['sourceFreeze']
assert stage['status'] == 'SOURCE_NORMAL_MERGE_PUBLISHED' and stage['ownActiveCount'] == 0
assert stage['allOwnChildGroupsClosed'] and len(stage['sourceManifest']) == spec['sourceFreeze']['packageTrackedInputCount'] == 292
assert stage['rootBefore'] == stage['rootAfter'] and stage['baselineBefore'] == stage['baselineAfter']
assert stage['baselinePackageBefore'] == stage['baselinePackageAfter'] and len(stage['baselinePackageBefore']) == 289
assert spec['methods'] == ['testCaptureImmutableOriginalNumberedRootOracle']
assert spec['filter'] == 'PinkhaPDFNumberedRootContextTests/testCaptureImmutableOriginalNumberedRootOracle'
assert spec['captureOriginalNumberedRootOracle'] is True
assert all(spec[k] is False for k in ('captureOriginalBodyOracle', 'captureOriginalFootnoteOracle', 'captureOriginalStyledOracle'))
assert spec['writerSHA256'] == 'fa65771d932849f2d17dec2388672b03b12f793a20a704d3c8e30b57c7140e79'
assert spec['fixtureSHA256'] == '68d2dfe689139678fb49cb97115206ffecea8fd24bb1567214aac93f64688abc'
assert spec['diskBytes'] == 1024**3 and spec['memoryBytes'] == int(1.5 * 1024**3)
proof['nativeBudgetProposal'] = {'diskBytes': spec['diskBytes'], 'memoryBytes': spec['memoryBytes'],
                               'sourceSeparate': True, 'grantRequired': True}
proof['bindings'] = bindings['bindings']
proof['sourceReceipt'] = row(SOURCE / 'source-stage-r3-raw-receipt.json')
proof['sourceFreeze'] = put('source-freeze-r3.json', freeze_raw)
proof['independentSourceClosure'] = put('source-stage-r3-independent-closure.json', closure_raw)
proof['generator'] = row(INPUT / 'prepare-native-bindings-after-source-stage.py')
proof['currentPeerInputs'] = put('current-peers.json', (INPUT / 'current-peers.json').read_bytes())
proof['limitations'] = ['Source verification only; no reference capture executed',
                       'No candidate execution or product acceptance',
                       'Historical baseline two failures/eight assertions preserved',
                       'Copy804, color69, dynamic first-note, full-PDF painting and App gates remain open']
result = put('source-binding-verification.json', json.dumps(proof, indent=2) + '\n')
print(json.dumps({'status': proof['status'], 'proof': result, 'nativeInvocations': 0}))
