"""Root whole-byte/source qualification. Does not import the Release candidates."""
from pathlib import Path
import ast, copy, hashlib, json

ROOT = Path(__file__).parent
AUTHOR = ROOT.parent / 'apple_release/release-existing-route-review1'
PACKET = AUTHOR / 'packet'
INDEX = json.loads((ROOT / 'primary-index.json').read_text())
PRIMARY = json.loads((ROOT / 'primary-bodies.json').read_text())
BASIS = json.loads((ROOT / 'primary-basis.json').read_text())

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'gitBlob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def check(raw, expected):
    actual = pin(raw)
    assert all(actual[k] == expected[k] for k in ('bytes', 'sha256', 'gitBlob'))
    return actual

assert BASIS['ref']['object']['sha'] == INDEX['basisCommit'] == '9b2d9f1e49812fb3cbdb64fac7dd2d7cfd7148bd'
assert BASIS['commit']['tree']['sha'] == INDEX['basisTree'] == 'a5998e6b3f9e05973287788dec2b99ea27030361'
matched = []
for row in INDEX['rows']:
    raw = (PACKET / row['path']).read_bytes()
    assert raw == PRIMARY[row['git']].encode('utf-8')
    actual = check(raw, {**row, 'gitBlob': row['git']})
    matched.append({'path': row['path'], **actual, 'primaryWholeMatch': True})
assert len(matched) == 36 and sum(r['bytes'] for r in matched) == 785693
assert len(set(r['gitBlob'] for r in matched)) == 34

directory = {r['path']: r for r in BASIS['directory']}
for row in INDEX['operationalChanges']:
    check((AUTHOR / 'after' / row['path']).read_bytes(), row['after'])
    if row['before'] is None:
        assert row['path'] not in directory
    else:
        assert directory[row['path']]['sha'] == row['before']['gitBlob']
        assert directory[row['path']]['size'] == row['before']['bytes']
assert len(INDEX['operationalChanges']) == 6

inverse = json.loads((PACKET / 'full-source-inverse.json').read_text())
literal_count = 0
for pair in inverse['pairs']:
    old = (AUTHOR / 'originals' / Path(pair['path']).name).read_bytes()
    new = (AUTHOR / 'after' / pair['path']).read_bytes()
    check(old, pair['before']); check(new, pair['after'])
    value = old.decode()
    for op in pair['operations']:
        assert value.count(op['before']) == 1
        value = value.replace(op['before'], op['after'], 1)
        literal_count += 1
    assert value.encode() == new
    for op in reversed(pair['operations']):
        assert value.count(op['after']) == 1
        value = value.replace(op['after'], op['before'], 1)
    assert value.encode() == old
assert literal_count == 18

def typed(value, operations, reverse=False):
    value = copy.deepcopy(value)
    for op in reversed(operations) if reverse else operations:
        parent = value
        for part in op['path'][:-1]: parent = parent[part]
        key = op['path'][-1]
        action = op['operation']
        if reverse: action = {'add': 'remove', 'remove': 'add', 'replace': 'replace'}[action]
        old, new = ('after', 'before') if reverse else ('before', 'after')
        if action == 'add':
            assert key not in parent
            parent[key] = copy.deepcopy(op[new])
        elif action == 'remove':
            assert parent[key] == op[old]
            del parent[key]
        else:
            assert parent[key] == op[old]
            parent[key] = copy.deepcopy(op[new])
    return value

data = json.loads((PACKET / 'inactive-data-derivations.json').read_text())
typed_count = 0
for pair in data['derivations']:
    name = 'native-ui-compiler-application-input.original.json' if pair.get('selectionPointer') else Path(pair['beforePath']).name
    old_raw = (AUTHOR / 'originals' / name).read_bytes()
    new_raw = (AUTHOR / 'after' / pair['afterPath']).read_bytes()
    check(old_raw, pair['before']); check(new_raw, pair['after'])
    old, new = json.loads(old_raw), json.loads(new_raw)
    for part in pair.get('selectionPointer', []): old = old[part]
    assert typed(old, pair['operations']) == new
    assert typed(new, pair['operations'], True) == old
    typed_count += len(pair['operations'])
assert typed_count == 39

def declarations(raw):
    lines = raw.splitlines(keepends=True)
    tree = ast.parse(raw.decode())
    return {n.name: (n, b''.join(lines[n.lineno-1:n.end_lineno])) for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}

preserved = {}
for name in ('run_owner_release.py', 'asc_internal_delivery.py'):
    old = declarations((AUTHOR / 'originals' / name).read_bytes())
    new = declarations((AUTHOR / 'after/Tools/OwnerRelease' / name).read_bytes())
    preserved[name] = [key for key in old if key in new and old[key][1] == new[key][1]]
    if name == 'run_owner_release.py':
        assert {'Budget', 'closure', 'source_snapshot', 'archive_command', 'verify_bundle', 'qualify_prior', 'asc_command', 'complete_internal_delivery'} <= set(preserved[name])
    else:
        assert set(old) - {'release_binding'} == set(preserved[name])

runner = declarations((AUTHOR / 'after/Tools/OwnerRelease/run_owner_release.py').read_bytes())
asc = declarations((AUTHOR / 'after/Tools/OwnerRelease/asc_internal_delivery.py').read_bytes())
assert [ast.dump(x) for x in runner['binding'][0].body] == [ast.dump(x) for x in asc['release_binding'][0].body]
helper = (AUTHOR / 'after/Tools/OwnerRelease/release_application_inputs.py').read_bytes()
ast.parse(helper.decode())
requests = [json.loads((AUTHOR / 'after/Tools/OwnerRelease' / n).read_text()) for n in ('request.application.inactive.json', 'request.application.internal-delivery.inactive.json')]
assert requests[0]['controls'] == requests[1]['controls']
for request in requests:
    assert request['ready'] is False and all(v is False for v in request['authorization'].values())
    assert request['version'] is None and request['build'] is None
    assert all(v is None for v in request['ownerDecision']['bundleIDs'].values())
    assert request['qualifiedProducts']['contract'] is None
    assert all(not r['qualified'] and not r['installed'] for r in request['profiles'].values())
    assert request['sourceMode'] == 'application-v1'
contracts = pin((AUTHOR / 'originals/release_contracts.py').read_bytes())
assert contracts['gitBlob'] == directory['Tools/OwnerRelease/release_contracts.py']['sha'] == 'f3e51b6567a5624deb026deb5505937c5b89bb2b'
result = {'schema': 'root-owner-release-application-whole-source-review-v1',
    'status': 'PASS_SOURCE_ONLY', 'basisCommit': INDEX['basisCommit'], 'basisTree': INDEX['basisTree'],
    'payloads': matched, 'payloadCount': len(matched), 'payloadBytes': sum(r['bytes'] for r in matched),
    'operationalChanges': INDEX['operationalChanges'], 'literalPairs': 2, 'literalOperations': literal_count,
    'typedDataDerivations': len(data['derivations']), 'typedDataOperations': typed_count,
    'forwardAndInverseWhole': True, 'unchangedTopLevelDeclarations': preserved,
    'wholeOriginalContracts': contracts, 'bindingBodiesASTEqual': True, 'phaseControlsWholeEqual': True,
    'candidateImports': 0, 'runtimeTests': 0, 'sourceASTOnly': True,
    'allRequestsInactive': True, 'actualProducts': None, 'archiveOrSigningAcceptance': False,
    'originalRelease18Replayed': False, 'observedCompletionClock': None,
    'clockQualification': 'No review completion timestamp sampled; original publication/provider clocks remain separate.'}
(ROOT / 'source-review.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({k: result[k] for k in ('status','payloadCount','payloadBytes','literalOperations','typedDataOperations','bindingBodiesASTEqual','phaseControlsWholeEqual','candidateImports','runtimeTests')}))
