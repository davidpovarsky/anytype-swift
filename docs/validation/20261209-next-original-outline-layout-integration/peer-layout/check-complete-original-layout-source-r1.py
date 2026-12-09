#!/usr/bin/env python3
"""Independent byte/inverse/target checks only. Does not invoke Swift, Git writes or tests."""
import base64, collections, datetime, hashlib, json, pathlib, re, xml.etree.ElementTree as ET

E = pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/research-original-layout-source-peer-r1')
BASE = '371e34edfcc7fb66072a44a0444850750700f5f2'
SOURCE = '73c6b2c81d08206fbab8c97c01dff870a9e42fc0'
CHECKPOINT = '0c6f51954b9e4f7b30483ed30b2833b7c87a3f28'
LEAF = '354c818f71dee0d8ad983a462e68a3d23475e679'
REGISTER = 'docs/architecture/UPSTREAM_EXCEPTION_REGISTER.md'

def sha(b):
    return hashlib.sha256(b).hexdigest()

def blob(b):
    return hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()

def readj(p):
    return json.loads(p.read_bytes())

def meta(p):
    b = p.read_bytes()
    return {'path': str(p), 'bytes': len(b), 'sha256': sha(b)}

def unwrap(r):
    if 'encoding' not in r and 'structuredContent' in r:
        return r['structuredContent']
    return r

def decoded(r):
    r = unwrap(r)
    assert r['encoding'] == 'base64'
    b = base64.b64decode(r['content'], validate=False)
    assert blob(b) == r['sha']
    return b

def json_response(r):
    return json.loads(unwrap(r)['content'])

def verify(d, b):
    assert len(b) == d['bytes'], d['path']
    assert sha(b) == d['sha256'], d['path']
    assert blob(b) == d['gitBlob'], d['path']

facts = []
def add_public(ref, path, r, local_ref=None, descriptor=None):
    b = decoded(r)
    assert b == (E / 'inputs' / (local_ref or ref) / path).read_bytes(), path
    d = {'path': path, 'bytes': len(b), 'sha256': sha(b), 'gitBlob': blob(b)}
    if descriptor is not None:
        verify(descriptor, b)
    facts.append({'ref': ref, **d, 'fullDecodedPublicBodyExact': True})
    return b

proof = readj(E / 'inputs/author-proof/COMPLETE_LOCAL_SOURCE_PROOF_R2.json')
source_packet = readj(E / 'private/COMPLETE_FOUR_FIXED_PUBLIC_SOURCE_RESPONSES_R1.private.json')
contract_packet = readj(E / 'private/COMPLETE_FIXED_CONTRACT_BASELINE_REGISTER_RESPONSE_PACKET_R1.private.json')
target_packet = readj(E / 'private/COMPLETE_CURRENT_CANONICAL_TARGET_RESPONSES_R1.private.json')
checkpoint_packet = readj(E / 'private/COMPLETE_CHECKPOINT_VIEW_RESPONSE_R1.private.json')
final_packet = readj(E / 'private/COMPLETE_FIXED_FINAL_DOCS_AND_CURRENT_AUTHORITY_R1.private.json')
source_desc = {d['path']: d for d in proof['sourceFiles']}
assert len(source_desc) == 4
current = {}
for row in source_packet['files']:
    path = row['path']
    current[path] = add_public(SOURCE, path, row['result'], descriptor=source_desc[path])
assert set(current) == set(source_desc)
assert sum(map(len, current.values())) == 75362

contracts = []
for row in contract_packet['contracts']:
    d = row['descriptor']
    b = add_public(SOURCE, d['path'], row['response'], local_ref=BASE, descriptor=d)
    contracts.append({**d, 'currentEqualsRetainedOriginal': True})
assert len(contracts) == 18 and sum(d['bytes'] for d in contracts) == 132661

originals = {}
for row in contract_packet['baseline']:
    originals[row['path']] = add_public(BASE, row['path'], row['response'])
assert len(originals) == 2
base_register = add_public(BASE, REGISTER, contract_packet['registerBase'])
current_register = add_public(SOURCE, REGISTER, contract_packet['registerCurrent'])
assert current_register.startswith(base_register)
register_desc = proof['appendOnlyRegister']
verify(register_desc, current_register)
assert len(base_register) == register_desc['prefixBytes'] == 147488
assert sha(base_register) == register_desc['prefixSHA256']
append = current_register[len(base_register):]
assert len(append) == register_desc['appendBytes'] == 4649
assert sha(append) == register_desc['appendSHA256']

inverses = []
for chain in proof['completeForwardInverse']:
    path = chain['path']
    old = originals[path]
    new = current[path]
    verify(chain['before'], old)
    verify(chain['after'], new)
    old_lines = old.decode().splitlines(keepends=True)
    new_lines = new.decode().splitlines(keepends=True)
    old_at = new_at = 0
    forward = []
    reverse = []
    kinds = collections.Counter()
    for op in chain['operations']:
        assert op['oldStart'] == old_at and op['newStart'] == new_at, path
        assert op['oldEnd'] >= old_at and op['newEnd'] >= new_at, path
        assert ''.join(old_lines[op['oldStart']:op['oldEnd']]) == op['old'], path
        assert ''.join(new_lines[op['newStart']:op['newEnd']]) == op['new'], path
        kind = op['kind']
        assert kind in {'equal', 'replace', 'insert', 'delete'}
        if kind == 'equal':
            assert op['old'] == op['new']
        elif kind == 'insert':
            assert not op['old'] and op['new']
        elif kind == 'delete':
            assert op['old'] and not op['new']
        else:
            assert op['old'] and op['new'] and op['old'] != op['new']
        forward.append(op['new'])
        reverse.append(op['old'])
        old_at, new_at = op['oldEnd'], op['newEnd']
        kinds[kind] += 1
    assert old_at == len(old_lines) and new_at == len(new_lines)
    assert ''.join(forward).encode() == new
    assert ''.join(reverse).encode() == old
    inverses.append({'path': path, 'before': chain['before'], 'after': chain['after'],
                     'wholeOperations': len(chain['operations']), 'operationKinds': dict(kinds),
                     'changedOperations': sum(v for k, v in kinds.items() if k != 'equal'),
                     'fullForwardAndReverseExact': True})

view_path = next(p for p in current if p.endswith('/ObjectLayoutPicker.swift'))
checkpoint_view = add_public(CHECKPOINT, view_path, checkpoint_packet)
old_binding = b'isSelected: layout == viewModel.selectedLayout'
new_binding = b'isSelected: viewModel.hasLiveDetails && layout == viewModel.selectedLayout'
assert checkpoint_view.count(old_binding) == 1
assert checkpoint_view.replace(old_binding, new_binding) == current[view_path]
assert current[view_path].replace(new_binding, old_binding) == checkpoint_view
correction = {'path': view_path, 'beforeRef': CHECKPOINT, 'afterRef': SOURCE,
              'beforeBytes': len(checkpoint_view), 'afterBytes': len(current[view_path]),
              'beforeSHA256': sha(checkpoint_view), 'afterSHA256': sha(current[view_path]),
              'singleWholeForwardAndReverseExact': True,
              'oldBinding': old_binding.decode(), 'newBinding': new_binding.decode()}

fixtures = []
for expected in proof['fixtureInventory']:
    b = current[expected['path']]
    text = b.decode()
    names = re.findall(r'^\s*func\s+(test[A-Za-z0-9_]+)\s*\(', text, re.M)
    assert names == expected['methods']
    assert len(names) == len(set(names)) == expected['methodCount']
    assert '@testable import Anytype' in text and 'import XCTest' in text
    class_names = re.findall(r'\bclass\s+(\w+)\s*:\s*XCTestCase\b', text)
    assert len(class_names) == 1
    fixtures.append({'path': expected['path'], 'class': class_names[0],
                     'bytes': len(b), 'sha256': sha(b), 'gitBlob': blob(b),
                     'methods': names, 'methodCount': len(names), 'execution': 'NOT_RUN'})
assert [f['methodCount'] for f in fixtures] == [35, 23]
assert sum(f['methodCount'] for f in fixtures) == 58

compare = json_response(contract_packet['compare'])
expected_paths = set(current) | {REGISTER}
assert {f['filename'] for f in compare['files']} == expected_paths
assert compare['total_commits'] == 2 and compare['ahead_by'] == 2 and compare['behind_by'] == 0
assert [c['sha'] for c in compare['commits']] == [CHECKPOINT, SOURCE]
ledger_path = E / 'inputs/author-proof/ACTUAL_ORIGINAL151_SOURCE_LEDGER_R1.json'
ledger_bytes = ledger_path.read_bytes()
assert len(ledger_bytes) == 43333 and sha(ledger_bytes) == 'a5812d2c80efa5a9edf87d35db4fd540707c00ea2f19e083f1b825df7f25d0b7'
ledger = json.loads(ledger_bytes)
assert ledger['actualCommit'] == BASE and ledger['bodyCount'] == 151 and ledger['bytes'] == 2943475
assert len(ledger['sources']) == 151
assert len({d['path'] for d in ledger['sources']}) == 151
assert sum(d['bytes'] for d in ledger['sources']) == ledger['bytes']
assert not ({d['path'] for d in ledger['sources']} & expected_paths)

config_expected = {
    'Anytype.xcodeproj/project.pbxproj': (166737, '16ea0510d7e29e5b35cb603e668d76697ae084ad0579e54828fc86a9d5ccdad6', '88772019f5aa881432cc6b1bea1fc4bb2a63c108'),
    'AnytypeTests/AnytypeTests.xctestplan': (1173, 'cf1ae794248a66f594f7d0930b64a2d09222f1fdb61c0ad2464ca189f4cfb636', 'e13d96dd74abdde06ee747ee5c496964101da477'),
    'Anytype.xcodeproj/xcshareddata/xcschemes/Anytype.xcscheme': (3715, 'a6af0495e3f0aef0a90c4293019fb45c73e0872ab6106c756b8d78e018808c1d', '9196de621e7c3b17dcf84e76d91e8407cf3967f9')
}
configs = {}
for row in target_packet:
    path = row['path']
    b = add_public(SOURCE, path, row['response'])
    size, digest, oid = config_expected[path]
    assert (len(b), sha(b), blob(b)) == (size, digest, oid)
    configs[path] = b
assert set(configs) == set(config_expected)
pbx = configs['Anytype.xcodeproj/project.pbxproj'].decode()
def pbx_object(oid):
    matches = list(re.finditer(r'^\s*' + re.escape(oid) + r' /\*.*?\*/ = \{', pbx, re.M))
    assert len(matches) == 1, oid
    start = matches[0].start()
    brace = pbx.index('{', matches[0].start())
    depth = 0
    for i in range(brace, len(pbx)):
        depth += (pbx[i] == '{') - (pbx[i] == '}')
        if depth == 0:
            return pbx[start:i+1]
    raise AssertionError(oid)
target_id = '03C5C53F22DFD90C00DD91DE'
group_id = '3D0DC0E12DFC9BC000E555FD'
exception_id = '3D0DC1052DFC9BC000E555FD'
target = pbx_object(target_id)
group = pbx_object(group_id)
exception = pbx_object(exception_id)
assert 'isa = PBXNativeTarget;' in target and 'name = AnytypeTests;' in target
assert group_id in target and 'fileSystemSynchronizedGroups' in target
assert 'isa = PBXFileSystemSynchronizedRootGroup;' in group and 'path = AnytypeTests;' in group
assert exception_id in group and target_id in exception
exclusions = re.search(r'membershipExceptions = \((.*?)\);', exception, re.S).group(1)
assert all(pathlib.PurePosixPath(f['path']).name not in exclusions for f in fixtures)
plan = json.loads(configs['AnytypeTests/AnytypeTests.xctestplan'])
assert sum(t['target']['identifier'] == target_id for t in plan['testTargets']) == 1
scheme = ET.fromstring(configs['Anytype.xcodeproj/xcshareddata/xcschemes/Anytype.xcscheme'])
action = scheme.find('TestAction')
assert action.attrib['buildConfiguration'] == 'Debug'
assert any(r.attrib['reference'] == 'container:AnytypeTests/AnytypeTests.xctestplan'
           for r in action.findall('./TestPlans/TestPlanReference'))

final_ref = json_response(final_packet['ref'])
final_commit = json_response(final_packet['commit'])
final_compare = json_response(final_packet['compare'])
assert final_ref['object']['sha'] == LEAF
assert final_commit['sha'] == LEAF and [p['sha'] for p in final_commit['parents']] == [SOURCE]
assert final_commit['tree']['sha'] == 'c72d71ad2b50ba7eb74cb374fab46c17c96fe105'
for row in final_packet['docs']:
    d = row['descriptor']
    add_public(LEAF, d['path'], row['response'], descriptor=d)
doc_paths = {r['descriptor']['path'] for r in final_packet['docs']}
assert len(doc_paths) == 7
assert {f['filename'] for f in final_compare['files']} == doc_paths
assert all(f['status'] == 'added' for f in final_compare['files'])
assert final_compare['total_commits'] == 1 and final_compare['ahead_by'] == 1 and final_compare['behind_by'] == 0
assert [c['sha'] for c in final_compare['commits']] == [LEAF]
assert len(facts) == 37 and sum(d['bytes'] for d in facts) == 784215

report = {
    'schema': 'research-original-layout-independent-mechanical-review/1',
    'atUTC': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'verdict': 'COMPLETE_SOURCE_BYTE_INVERSE_AND_TARGET_CHECKS_PASS',
    'base': BASE, 'checkpoint': CHECKPOINT, 'source': SOURCE, 'leaf': LEAF,
    'sourceFiles': proof['sourceFiles'], 'fullSourceBytes': 75362,
    'independentlyDecodedFixedPublicBodies': facts,
    'fixedPublicBodyCount': len(facts), 'fixedPublicBodyBytes': sum(d['bytes'] for d in facts),
    'wholeInverseChains': inverses, 'liveSelectionCorrection': correction,
    'contracts': contracts, 'protectedOriginalContractBytes': 132661,
    'actualSourceChangedOnly': sorted(expected_paths),
    'original151Conservation': {
        'ledger': meta(ledger_path), 'trackedBodies': 151, 'trackedBytes': 2943475,
        'actualComparedBase': BASE, 'overlap': [],
        'method': 'Complete actual Git compare confines changes to four new-to-ledger paths plus append-only register; all 151 tracked source leaf identities therefore remain unchanged. This is not a fresh full-body read of those 151 files.',
        'ledgerPendingRefTextRetained': ledger['publicationState'],
        'freshActualRootRefConfirmedSeparatelyInPrivateClaim': True,
        'cumulativeTrackedBodies': 155, 'cumulativeTrackedBytes': 2943475 + 75362
    },
    'appendOnlyRegister': register_desc,
    'fixtureInventory': fixtures, 'actualAppMethodCount': 58,
    'targetMapping': {
        'target': target_id, 'targetName': 'AnytypeTests', 'synchronizedGroup': group_id,
        'exceptionSet': exception_id, 'newFixturesExcluded': False,
        'testPlan': 'AnytypeTests/AnytypeTests.xctestplan',
        'scheme': 'Anytype.xcodeproj/xcshareddata/xcschemes/Anytype.xcscheme',
        'fullOriginalTargetObjectSHA256': sha(target.encode()),
        'fullOriginalSynchronizedGroupSHA256': sha(group.encode()),
        'fullOriginalExceptionObjectSHA256': sha(exception.encode()),
        'configuration': 'Debug', 'compilerDiscovery': 'NOT_RUN'
    },
    'finalLeafOnlySevenSafeDocs': True,
    'runtimeExecuted': False, 'productModified': False, 'gitRefsModified': False,
    'acceptance': {k: 'NOT_RUN' for k in ['App58','SwiftParse','SwiftTypecheck','Native','MountedUI','RTL','Accessibility','Device','TestFlight']}
}
output = E / 'whole-original-layout-source-and-fixture-mechanical-review-r1.json'
with output.open('xb') as f:
    f.write((json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode())
print(json.dumps({'output': meta(output), 'inverseChangedOperations': [c['changedOperations'] for c in inverses],
                  'fullInverseOperations': [c['wholeOperations'] for c in inverses],
                  'fixedPublicBodies': len(facts), 'fixedPublicBytes': sum(d['bytes'] for d in facts),
                  'fixtures': [f['methodCount'] for f in fixtures], 'sourceRuntime': 'NOT_RUN'}, sort_keys=True))
