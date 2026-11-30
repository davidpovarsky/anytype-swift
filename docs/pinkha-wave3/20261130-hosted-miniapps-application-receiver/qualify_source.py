"""Finite static whole-source qualification; never imports candidate modules."""
from pathlib import Path
import ast
import difflib
import hashlib
import json
import resource
import time

resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))
resource.setrlimit(resource.RLIMIT_CPU, (45, 45))
started = time.monotonic()
ROOT = Path(__file__).resolve().parent
PREFIX = 'Tools/PinkhaHostedMiniApps/'
BASE = ROOT.parent / 'hosted-mini8/prepared1'

def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'gitBlob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def write(name, value):
    (ROOT / name).write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n')

def declaration_map(text, tree):
    lines = text.splitlines(True)
    result = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            start = min([node.lineno] + [d.lineno for d in node.decorator_list]) - 1
            result[node.name] = ''.join(lines[start:node.end_lineno]).encode()
    return result

def assignments(tree):
    result = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    result[target.id] = ast.dump(node.value, include_attributes=False)
    return result

def splices(before, after):
    a, b = before.decode().splitlines(True), after.decode().splitlines(True)
    offsets_a, offsets_b = [0], [0]
    for line in a: offsets_a.append(offsets_a[-1] + len(line.encode()))
    for line in b: offsets_b.append(offsets_b[-1] + len(line.encode()))
    ops = []
    for tag, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag != 'equal':
            ops.append({'beforeOffset': offsets_a[i], 'afterOffset': offsets_b[k],
                        'before': ''.join(a[i:j]), 'after': ''.join(b[k:l])})
    forward = before
    for op in reversed(ops):
        off, old, new = op['beforeOffset'], op['before'].encode(), op['after'].encode()
        assert forward[off:off+len(old)] == old
        forward = forward[:off] + new + forward[off+len(old):]
    assert forward == after
    reverse = after
    for op in reversed(ops):
        off, old, new = op['afterOffset'], op['after'].encode(), op['before'].encode()
        assert reverse[off:off+len(old)] == old
        reverse = reverse[:off] + new + reverse[off+len(old):]
    assert reverse == before
    return ops

def json_changes(before, after, pointer=''):
    if type(before) is not type(after): return [pointer]
    if isinstance(before, dict):
        result = []
        for key in sorted(set(before) | set(after)):
            escaped = str(key).replace('~', '~0').replace('/', '~1')
            path = pointer + '/' + escaped
            result += [path] if key not in before or key not in after else json_changes(before[key], after[key], path)
        return result
    if isinstance(before, list):
        if len(before) != len(after): return [pointer]
        return [p for i, (a, b) in enumerate(zip(before, after)) for p in json_changes(a, b, pointer + '/' + str(i))]
    return [] if before == after else [pointer]

base_index = json.loads((BASE / 'source-index.json').read_text())
base_rows = {row['path']: row for row in base_index['files']}
assert identity((BASE / 'source-index.json').read_bytes())['gitBlob'] == '66525b0c9e49d3df1a28b63d2b3e3ac69e757633'
expected_changes = {
    'current_mounted_admission.py': {'admit', 'companion'},
    'current_file_isolation_admission.py': {'admit', 'companion'},
    'hosted_context.py': {'request_input'},
    'hosted_inputs.py': {'materialize'},
    'run_hosted_mounted.py': {'run_hosted'},
    'run_hosted_files.py': {'run_hosted'},
}
inverse, declarations, ast_rows, selected = [], [], [], []
for after_path in sorted((ROOT / 'after').rglob('*')):
    if not after_path.is_file(): continue
    relative = after_path.relative_to(ROOT / 'after').as_posix()
    after = after_path.read_bytes()
    before_path = ROOT / 'before' / relative
    before = before_path.read_bytes() if before_path.exists() else None
    selected.append({'path': relative, 'mode': '100644', 'type': 'blob', 'sha': identity(after)['gitBlob']})
    if before is not None:
        row = base_rows['after/' + relative]
        assert row['mode'] == '100644' and identity(before) == {key: row[key] for key in ('bytes', 'sha256', 'gitBlob')}
        ops = splices(before, after)
        inverse.append({'path': relative, 'modeBefore': '100644', 'modeAfter': '100644',
                        'before': {'packetPath': 'before/' + relative, **identity(before)},
                        'after': {'packetPath': 'after/' + relative, **identity(after)}, 'operations': ops,
                        'wholeForwardEqual': True, 'wholeReverseEqual': True})
    else:
        inverse.append({'path': relative, 'modeBefore': None, 'modeAfter': '100644', 'before': None,
                        'after': {'packetPath': 'after/' + relative, **identity(after)},
                        'inverse': 'Remove only this exact new path/body/mode from the prepared successor.'})
    if after_path.suffix == '.py':
        new_text = after.decode()
        new_tree = ast.parse(new_text, filename=relative)
        ast_rows.append({'path': relative, **identity(after), 'status': 'AST_PARSE_PASS', 'imported': False})
        if before is not None:
            old_text = before.decode()
            old_tree = ast.parse(old_text, filename='before/' + relative)
            old_defs, new_defs = declaration_map(old_text, old_tree), declaration_map(new_text, new_tree)
            changed = {name for name in old_defs if name not in new_defs or old_defs[name] != new_defs[name]}
            added, removed = set(new_defs) - set(old_defs), set(old_defs) - set(new_defs)
            assert changed == expected_changes[after_path.name] and not removed, (relative, changed, removed)
            assert added == ({'verify_fixture_source'} if 'admission.py' in relative else set()), (relative, added)
            before_assign, after_assign = assignments(old_tree), assignments(new_tree)
            assert all(after_assign[name] == value for name, value in before_assign.items()), relative
            declarations.append({'path': relative, 'changed': sorted(changed), 'added': sorted(added),
                'removed': [], 'unchangedWholeDeclarations': {name: identity(raw) for name, raw in old_defs.items() if name not in changed},
                'allOriginalTopLevelAssignmentsUnchanged': True,
                'addedAssignments': sorted(set(after_assign) - set(before_assign))})
    else:
        json.loads(after)

assert len(selected) == 15 and len(ast_rows) == 9 and len(declarations) == 6
assert sum(row['before'] is not None for row in inverse) == 9
assert sum(row['before'] is None for row in inverse) == 6

profile_proof = []
for before_path in sorted((ROOT / 'before' / PREFIX / 'profiles').glob('*.json')):
    relative = before_path.relative_to(ROOT / 'before')
    before = json.loads(before_path.read_text())
    legacy = json.loads((ROOT / 'after' / relative).read_text())
    changed = json_changes(before, legacy)
    assert len(changed) == 24, (relative, len(changed))
    assert all((path.startswith('/controlFiles/') or path.startswith('/productContract/controls/'))
               and path.rsplit('/', 1)[-1] in ('bytes', 'sha256', 'gitBlob') for path in changed)
    app_path = ROOT / 'after' / relative.parent / before_path.name.replace('.ready-false.json', '.application-v1.ready-false.json')
    app = json.loads(app_path.read_text())
    for value in (legacy, app):
        c = value['productContract']
        assert value['ready'] is c['ready'] is False and value['rootWindow'] is None
        assert value['resources'] == before['resources'] == c['resources']
        assert c['methods'] == before['productContract']['methods']
        assert c['execution'] == before['productContract']['execution']
        assert value['inputs'] == before['inputs'] and value['companionTransport'] == before['companionTransport']
        assert c['native'] == before['productContract']['native'] and c['swift'] == before['productContract']['swift']
        for name, pin in value['controlFiles'].items():
            raw_path = ROOT / 'after' / name
            if not raw_path.exists(): raw_path = BASE / ('after/' + name if (BASE / 'after' / name).exists() else 'original-controls/' + name)
            assert identity(raw_path.read_bytes()) == pin, name
    assert len(legacy['controlFiles']) == 22 and len(app['controlFiles']) == 25
    assert app['appSource'] == app['productContract']['app']['source'] == {'commit': None, 'tree': None}
    assert app['productContract']['app']['moduleTrees'] is None
    assert app['productContract']['app']['application']['inputSpecification'] is None
    assert app['productContract']['app']['application']['sourceContract'] is None
    assert app['productContract']['app']['application']['sourceWitnesses'] is None
    assert app['productContract']['sourceCompatibilityProof'] is None
    assert app['productContract']['sourceCompatibilityInstallerFollower'] is None
    assert len(app['productContract']['compatibilityPrimarySources']) == 2
    assert all(value is None for value in app['productContract']['compatibilityPrimarySources'].values())
    assert app['productContract']['companion']['manifest'] is None
    assert app['productContract']['app']['receipt'] is None
    profile_proof.append({'profile': before['profile'], 'legacyChangedPointers': changed,
                          'unchangedMethods': before['productContract']['methods'],
                          'legacyControls': 22, 'applicationControls': 25,
                          'originalResourcesInputsTransportAndNativeSwiftExact': True,
                          'actualGraphModuleRootsProductRefsAndAllocationUnbound': True})

copied = ROOT / 'after' / PREFIX / 'application_stage_custody.py'
assert identity(copied.read_bytes()) == {'bytes': 7366,
    'sha256': '07e1d1075c9d1bf3ae1d8af4b3ab3a7322820f3d7f4239930aeeaf9a78cef53e',
    'gitBlob': '29455de5e20aadd8b488e62f0115d93d7191d815'}
actual_source_rows = []
for source in sorted((ROOT / 'current-journey-originals').rglob('*.swift')):
    actual_source_rows.append({'path': source.relative_to(ROOT / 'current-journey-originals').as_posix(),
                              **identity(source.read_bytes()), 'sourceCommit': 'd717abdddce3f5e05b04d305d57a1934d99eb2a4'})
write('whole-source-data-inverse.json', {'schema': 'pinkha-receiver-whole-prepared-source-inverse-v1',
    'baselineIndexGit': '66525b0c9e49d3df1a28b63d2b3e3ac69e757633', 'pairs': inverse,
    'scope': 'Prepared hosted65 successor only. No final repository tree or reference was changed.',
    'wholePairs': 9, 'exactAdditions': 6, 'allForwardReverse': True})
write('changed-declarations.json', {'schema': 'pinkha-receiver-changed-declarations-v1', 'files': declarations,
    'originalOwnerConsumerHelpersAndChildTimeoutsChanged': False, 'candidateCodeImported': False})
write('selected-operational-tree-elements.json', selected)
write('static-qualification.json', {'schema': 'pinkha-receiver-application-static-qualification-v1',
    'status': 'PASS_STATIC_WHOLE_SOURCE_INVERSE_AND_AST_RUNTIME_NOT_RUN',
    'baselineIndexGit': '66525b0c9e49d3df1a28b63d2b3e3ac69e757633',
    'wholeModifiedPairs': 9, 'newFiles': 6,
    'inverseOperations': sum(len(row.get('operations', [])) for row in inverse),
    'actualAST': ast_rows, 'astParsesOfFinalPythonBodies': 9, 'profiles': profile_proof,
    'currentJourneyPrimaryRows': actual_source_rows,
    'original29455SixCopyVerifierUnchanged': True,
    'candidateImports': 0, 'functionalTests': 0, 'sourceOrNativeBuilds': 0,
    'artifactReadsOrDownloads': 0, 'hostOrSimulatorCalls': 0,
    'refsChanged': 0, 'actualProductsBound': False,
    'elapsedSeconds': time.monotonic() - started})
print(json.dumps({'status': 'PASS_STATIC_ONLY', 'modifiedPairs': 9, 'additions': 6,
                  'wholeInverseOperations': sum(len(row.get('operations', [])) for row in inverse),
                  'actualAST': 9, 'tests': 0, 'candidateImports': 0,
                  'elapsedSeconds': time.monotonic() - started}, sort_keys=True))
