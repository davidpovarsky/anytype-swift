"""Derive the six-method owner; this script never imports or invokes candidates."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

HERE = Path(__file__).resolve().parent
SOURCE = HERE / 'shared-application-adapter-prepared1'
OUTPUT = HERE / 'shared-application-components-offline6-control1'
ACTUAL = HERE / 'shared-application-components-offline6-actual1'
PRIOR = HERE / 'receiver-scoped-transport-offline6-control1/run_pure_boundaries.py'


def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'gitBlob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def write(name, raw):
    path = OUTPUT / name
    with path.open('xb') as stream:
        stream.write(raw)
    return {'file': name, **identity(raw)}


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + '\n').encode()


def main():
    assert not OUTPUT.exists() and not ACTUAL.exists()
    before = PRIOR.read_bytes()
    assert identity(before) == {'bytes': 17325,
        'sha256': 'eb3d42979d6886bf431d905df86e27e5593550214b2ef2b08d0dba9e5962463e',
        'gitBlob': '260f93efaed194ff590dd526e2c1e729c7327c99'}
    plan_path = SOURCE / 'validation/validation-plan.json'
    plan_raw = plan_path.read_bytes()
    plan = json.loads(plan_raw)
    assert identity(plan_raw)['gitBlob'] == '39d3a9ec0ee11a58ce08b6bcc85340df964baf60'
    frozen = {name: str(SOURCE / row['source']['file']) for name, row in plan['stagedInputs'].items()}
    pins = {name: row['identity'] for name, row in plan['stagedInputs'].items()}
    for name, row in (('fixture-inputs.json', plan['fixtureInputMap']),
                      ('tests/test_application_component_boundaries.py', plan['testSource'])):
        frozen[name] = str(SOURCE / row['file'])
        pins[name] = {key: row[key] for key in ('bytes', 'sha256', 'gitBlob')}
    assert len(pins) == 11
    for name, path in frozen.items():
        assert identity(Path(path).read_bytes()) == pins[name]
    expected_limits = {'wallSeconds': 60, 'cpuSeconds': 30, 'addressSpaceBytes': 512*1024**2,
                       'singleFileBytes': 8*1024**2, 'ownedAllowanceBytes': 16*1024**2}
    assert plan['limits'] == expected_limits and plan['ready'] is False

    text = before.decode()
    replacements = []
    def replace(old, new):
        nonlocal text
        assert text.count(old) == 1, old[:120]
        text = text.replace(old, new, 1)
        replacements.append({'before': old, 'after': new})
    replace('One local, same-process invocation of six newly authored scoped transport boundaries.',
            'One local, same-process invocation of six newly authored Application component boundaries.')
    start = text.index('ROOT = Path(')
    stop = text.index('POLICY = ', start)
    replace(text[start:stop], 'ROOT = Path(' + repr(str(ACTUAL)) + ')\n'
        + 'FROZEN = ' + repr(frozen) + '\nPLAN = Path(' + repr(str(plan_path)) + ')\n'
        + 'PLAN_PIN = ' + repr(identity(plan_raw)) + '\nPINS = ' + repr(pins) + '\n'
        + 'METHODS = ' + repr(plan['methods']) + '\n')
    replace("'wallSeconds':30, 'cpuSeconds':20, 'addressSpaceBytes':256*1024**2",
            "'wallSeconds':60, 'cpuSeconds':30, 'addressSpaceBytes':512*1024**2")
    replace("'schema':'pinkha-scoped-transport-offline-six-actual-v1'",
            "'schema':'pinkha-application-components-offline-six-actual-v1'")
    replace('Six new pure capability/expiry/origin/refusal fixtures only; no real secrets, downloads, Darwin, original journeys or product acceptance.',
            'Six new pure source-lineage and NativeUI archive/identity refusal boundaries only; synthetic tiny tar only; no downloads, Darwin, original journeys or product acceptance.')
    old = "        require(selected_plan['methods']==METHODS and len(METHODS)==6,\n                'Exact sealed six-method validation plan')"
    new = old + "\n        require(selected_plan['limits']=={\n            'wallSeconds':POLICY['wallSeconds'],'cpuSeconds':POLICY['cpuSeconds'],\n            'addressSpaceBytes':POLICY['addressSpaceBytes'],'singleFileBytes':POLICY['fileBytes'],\n            'ownedAllowanceBytes':POLICY['ownedBytes']},'Exact reviewed resource profile')"
    replace(old, new)
    replace("        for name in ('source','source/tests','tmp'): (ROOT/name).mkdir(mode=0o700)",
            "        for name in ('inputs','tmp'): (ROOT/name).mkdir(mode=0o700)")
    replace("            write(ROOT/'source'/name,raw)\n            staged_before[name]=original(ROOT/'source'/name,pin)[0]",
            "            target=ROOT/'inputs'/name\n            target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)\n            write(target,raw)\n            staged_before[name]=original(target,pin)[0]")
    replace("        sys.path.insert(0,str(ROOT/'source'))\n        os.environ['PINKHA_TRANSPORT_SOURCE_ROOT']=str(ROOT/'source')",
            "        sys.path.insert(0,str(ROOT/'inputs/candidate'))\n        os.environ['PINKHA_APPLICATION_COMPONENT_FIXTURE_ROOT']=str(ROOT)")
    replace("        test_path=ROOT/'source/tests/test_scoped_artifact_capability.py'",
            "        test_path=ROOT/'inputs/tests/test_application_component_boundaries.py'")
    replace("and n.name=='ScopedArtifactCapabilityBoundaries'", "and n.name=='ApplicationComponentBoundaryTests'")
    replace("spec_from_file_location('test_scoped_artifact_capability',test_path)",
            "spec_from_file_location('test_application_component_boundaries',test_path)")
    replace('module.ScopedArtifactCapabilityBoundaries(name)', 'module.ApplicationComponentBoundaryTests(name)')
    replace("'test_scoped_artifact_capability.ScopedArtifactCapabilityBoundaries.'+n",
            "'test_application_component_boundaries.ApplicationComponentBoundaryTests.'+n")
    replace("'PASS_SIX_NEW_PURE_SCOPED_TRANSPORT_BOUNDARIES_ONLY'",
            "'PASS_SIX_NEW_PURE_APPLICATION_COMPONENT_BOUNDARIES_ONLY'")
    replace("staged_after={name:original(ROOT/'source'/name,pin)[0] for name,pin in PINS.items()}",
            "staged_after={name:original(ROOT/'inputs'/name,pin)[0] for name,pin in PINS.items()}")
    replace("scaffold=ROOT/'tmp/tmp'", "scaffold=ROOT/'temporary'")
    after = text.encode()
    old_tree, new_tree = ast.parse(before), ast.parse(after)
    old_defs = {n.name: ast.get_source_segment(before.decode(), n).encode()
                for n in old_tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    new_defs = {n.name: ast.get_source_segment(text, n).encode()
                for n in new_tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert set(old_defs) == set(new_defs)
    unchanged = {name: identity(body) for name, body in old_defs.items() if name != 'main'}
    assert all(old_defs[name] == new_defs[name] for name in unchanged)
    operations = []
    for tag, a, b, c, d in difflib.SequenceMatcher(None, before, after, autojunk=False).get_opcodes():
        if tag != 'equal':
            operations.append({'beforeStart': a, 'beforeEnd': b, 'afterStart': c, 'afterEnd': d,
                               'before': before[a:b].decode(), 'after': after[c:d].decode()})
    forward = before
    for op in reversed(operations):
        assert forward[op['beforeStart']:op['beforeEnd']] == op['before'].encode()
        forward = forward[:op['beforeStart']] + op['after'].encode() + forward[op['beforeEnd']:]
    reverse = after
    for op in reversed(operations):
        assert reverse[op['afterStart']:op['afterEnd']] == op['after'].encode()
        reverse = reverse[:op['afterStart']] + op['before'].encode() + reverse[op['afterEnd']:]
    assert forward == after and reverse == before

    OUTPUT.mkdir(mode=0o700)
    artifacts = []
    artifacts.append(write('run_pure_boundaries.before.py', before))
    artifacts.append(write('run_pure_boundaries.py', after))
    inverse = {'schema': 'pinkha-common-components-six-owner-whole-inverse-v1',
        'before': identity(before), 'after': identity(after), 'logicalReplacements': replacements,
        'operations': operations, 'forwardPASS': True, 'reversePASS': True,
        'unchangedDeclarations': unchanged, 'candidateExecuted': False}
    artifacts.append(write('full-owner-inverse.json', json_bytes(inverse)))
    owner_plan = {'schema': 'pinkha-common-components-six-owner-plan-v1', 'ready': False,
        'status': 'NOT_RUN_ROOT_REVIEW_REQUIRED', 'caller': identity(after),
        'sourceHandoff': '09968e832d875fc6a99c185ad0fc2ad52f8485e3',
        'sourceIndex': 'e2b80e89dd72fe3590698cf3ed72dca757c0a12a',
        'priorActualOwner': identity(before), 'selectedValidationPlan': identity(plan_raw),
        'exactMethods': plan['methods'], 'inputs': {
            name: {'path': frozen[name], **pin} for name, pin in pins.items()},
        'inputCount': len(pins), 'inputBytes': sum(x['bytes'] for x in pins.values()),
        'limits': expected_limits,
        'freshFreeBytes': 1024**3 + 128*1024**2 + 16*1024**2,
        'liveFreeBytes': 1024**3 + 128*1024**2,
        'ownedRoot': str(ACTUAL),
        'invocation': ['python3', '-B', str(OUTPUT/'run_pure_boundaries.py')],
        'environment': {'platform': 'linux', 'pythonVersion': '3.12.14'},
        'candidateChildProcesses': 0, 'networkOperations': 0, 'productInvocations': 0,
        'resourceLimitsInheritedByNoChild': True,
        'closure': ['Exact eleven input source and stat before/after',
                    'All six ordered starts and passes, no skips/failures/errors',
                    'Same-process audit refuses subprocess/fork/spawn/network and outside-root writes',
                    'Positive waitid ECHILD before and after, no fabricated process census',
                    'Original temporary-directory cleanups, only exact empty scaffold closed',
                    'Whole log/result/receipt/controller/exit/before/after retained'],
        'previousSuitesReplayed': False, 'candidateImportsDuringPreparation': 0,
        'testsExecutedDuringPreparation': 0}
    artifacts.append(write('owner-plan.json', json_bytes(owner_plan)))
    artifacts.append(write('derive_owner.py', Path(__file__).read_bytes()))
    index = {'schema': 'pinkha-common-components-six-owner-index-v1',
        'repository': 'davidpovarsky/anytype-swift', 'rows': artifacts,
        'count': len(artifacts), 'bytes': sum(x['bytes'] for x in artifacts),
        'testsExecuted': 0, 'runtimeActivation': False}
    index_ref = write('source-index.json', json_bytes(index))
    handoff = {'schema': 'pinkha-common-components-six-owner-handoff-v1',
        'status': 'FROZEN_SOURCE_NOT_RUN_ROOT_REVIEW_REQUIRED', 'index': index_ref,
        'caller': artifacts[1], 'inverse': artifacts[2], 'plan': artifacts[3],
        'methods': 6, 'inputCount': len(pins), 'inputBytes': owner_plan['inputBytes'],
        'unchangedOriginalDeclarations': len(unchanged), 'logicalReplacementCount': len(replacements),
        'mechanicalSpliceCount': len(operations),
        'candidateImports': 0, 'testsExecuted': 0, 'productInvocations': 0,
        'rootSoleExecutionOwner': True, 'actualRootCreated': False}
    handoff_ref = write('handoff.json', json_bytes(handoff))
    print(json.dumps({'handoff': handoff_ref, 'index': index_ref, 'caller': artifacts[1],
                     'inverse': artifacts[2], 'plan': artifacts[3], 'unchanged': len(unchanged),
                     'operations': len(operations), 'inputs': len(pins), 'inputBytes': owner_plan['inputBytes']}))


if __name__ == '__main__':
    main()
