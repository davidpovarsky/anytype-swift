#!/usr/bin/env python3
"""Prepare source only after an actual, closed isolated source-stage receipt.

This builder never contacts a host, invokes Git, or runs generated launchers.
Its inputs must be the actual source freeze and current reviewed peer budgets.
All generated files use create-only writes and remain unallocated source.
"""
from pathlib import Path
import argparse
import ast
import copy
import difflib
import hashlib
import json
import re

P = Path(__file__).parent
BASE = '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a'
GCP = '/mnt/development/projects/evidence/pinkha-next-255b921a'
DOCS = 'docs/validation/20261206-next-pdf-long-numbered-root-footnote/'
OLD_SOURCE = '27759903b7abe28c75f732c30aea1fcfbc585099'
REFERENCE_PARENT = 'ac53601c045a6397fe72853d0942fa7a7c8c024d'
QUALIFIED_ROOT = '065c3e893bdcf9765ab3890e5bb2236a33393aff'
PHASE = 'original-context-reference-r1'
CONTROLLER_SHA = 'a09d9629435394b1017d30a143153c397fb03fc8daf3fccce29f1a0712b099bc'
FIXTURE_SHA = '3c93085c44b68e8468d33b70bd18a998ad5d7f9374bcbc8ad91ade6e2031c5ab'
METHOD = 'testCaptureImmutableOriginalNumberedRootOracle'
TEMPLATE = P / 'numbered-cooperative-final-r2'


def sha(value):
    return hashlib.sha256(value).hexdigest()


def read_exact(path, digest):
    value = path.read_bytes()
    assert sha(value) == digest, (str(path), 'source digest mismatch')
    return value


def replace_once(text, before, after):
    assert text.count(before) == 1, (before, text.count(before))
    return text.replace(before, after)


def functions(text):
    tree = ast.parse(text)
    return {n.name: ast.get_source_segment(text, n)
            for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-freeze', type=Path, required=True)
    parser.add_argument('--source-stage-receipt', type=Path, required=True)
    parser.add_argument('--current-peers', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()

    freeze = json.loads(args.source_freeze.read_bytes())
    assert freeze['qualifiedRoot'] == QUALIFIED_ROOT
    assert freeze['parents'] == [REFERENCE_PARENT, QUALIFIED_ROOT]
    source = freeze['source']
    assert re.fullmatch(r'[0-9a-f]{40}', source) and source not in freeze['parents']
    assert freeze['repository'] == BASE + '/original-context-reference'
    assert freeze['receipt'] == BASE + '/coordination/original-context-reference-source-stage-r3.json'
    assert freeze['nativeAcceptanceNotInferred'] is True
    assert freeze['independentClosureVerified'] is True
    file_rows = freeze['files']
    assert file_rows and len({row['path'] for row in file_rows}) == len(file_rows)
    for row in file_rows:
        assert row['path'].startswith(BASE + '/coordination/') or row['path'].startswith('/Users/m1/.local/state/mac-storage/leases/')
        assert isinstance(row['bytes'], int) and row['bytes'] > 0
        assert re.fullmatch(r'[0-9a-f]{64}', row['sha256'])
    stage_row = next(row for row in file_rows if row['path'] == freeze['receipt'])
    stage_raw = args.source_stage_receipt.read_bytes()
    assert len(stage_raw) == stage_row['bytes'] and sha(stage_raw) == stage_row['sha256']
    stage = json.loads(stage_raw)
    assert stage['status'] == 'SOURCE_NORMAL_MERGE_PUBLISHED'
    assert stage['newSource'] == source and stage['parents'] == freeze['parents']
    assert stage['nativeExecuted'] is False and stage['resolverExecuted'] is False and stage['cacheMutation'] is False
    assert stage['allOwnChildGroupsClosed'] is True and stage['ownActiveCount'] == 0
    assert stage['rootAfter'] == stage['rootBefore'] and stage['baselineAfter'] == stage['baselineBefore']
    assert stage['baselinePackageAfter'] == stage['baselinePackageBefore']
    assert stage['testedBaselineSource'] == OLD_SOURCE
    count = len(stage['sourceManifest'])
    assert count == stage['sourceCount'] == freeze['packageTrackedInputCount']
    assert stage['exactProtectedHashes']['Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFNumberedRootContextTests.swift'] == FIXTURE_SHA

    peers = json.loads(args.current_peers.read_bytes())
    assert len(peers) == 3 and len({(r['agent_id'], r['conversation_id']) for r in peers}) == 3
    for row in peers:
        assert row['conversation_id'] == 'conv-255b921ab603498188a57fe1ea49dfdb'
        assert isinstance(row['diskBytes'], int) and row['diskBytes'] >= 0
        assert isinstance(row['memoryBytes'], int) and row['memoryBytes'] > 0
        assert isinstance(row['reason'], str) and row['reason']

    old_spec_raw = read_exact(TEMPLATE / 'baseline-r1-final-spec-cooperative-r2.json', '1fd6b139eeb6a56f96cf355c5d9028ce9ed740367b19ec148ba934332a4d3008')
    old_spec = json.loads(old_spec_raw)
    proposal = json.loads((P / 'original-numbered-root-reference-phase-proposal.json').read_bytes())
    spec = copy.deepcopy(old_spec)
    spec.update(source=source, repository=freeze['repository'], phase=PHASE,
                classes=['PinkhaPDFNumberedRootContextTests'], methods=[METHOD],
                filter='PinkhaPDFNumberedRootContextTests/' + METHOD,
                contextFixtureSHA256=FIXTURE_SHA, captureOriginalNumberedRootOracle=True,
                sourceFreeze=freeze, peers=peers, previous=proposal['previous'],
                retainedTestedBaselineSourceFreeze=old_spec['sourceFreeze'],
                productAcceptance='NOT_ASSERTED', originalReferenceCaptureOnly=True)
    assert spec['additionalInputFiles'] == {}
    assert all(spec[key] is False for key in ('captureOriginalBodyOracle', 'captureOriginalFootnoteOracle', 'captureOriginalStyledOracle'))
    assert spec['diskBytes'] == 1024**3 and spec['memoryBytes'] == int(1.5 * 1024**3)

    args.output.mkdir(exist_ok=False)
    records = {}

    def put(name, value):
        if isinstance(value, str):
            value = value.encode()
        if name.endswith('.py'):
            ast.parse(value)
        with (args.output / name).open('xb') as out:
            out.write(value)
        row = {'file': name, 'bytes': len(value), 'sha256': sha(value),
               'gitBlob': hashlib.sha1(b'blob ' + str(len(value)).encode() + b'\0' + value).hexdigest()}
        return row

    spec_name = PHASE + '-spec.json'
    records['spec'] = put(spec_name, json.dumps(spec, indent=2) + '\n')
    records['spec']['macPath'] = BASE + '/' + spec_name
    controller = read_exact(P / 'original-numbered-root-reference-controller-r1.py', CONTROLLER_SHA)
    actual_controller = read_exact(TEMPLATE / 'baseline-controller-cooperative-r2.py', '2348056b7ffbb1d22f36f7a3667cfd009b290d52a19e72bef445f65305cc2f3a')
    assert functions(controller.decode()) == functions(actual_controller.decode())
    assert len(functions(controller.decode())) == 18
    records['controller'] = put('original-numbered-root-reference-controller-r1.py', controller)
    records['controller']['macPath'] = BASE + '/coordination/' + records['controller']['file']

    old_wrapper = read_exact(TEMPLATE / 'run-baseline-r1-cooperative-final-r2.py', '400e9f980846a08673a3b86934f43d9391ce148b22d01df559a7242b5a717fe2').decode()
    wrapper = old_wrapper
    substitutions = [
        ('baseline-r1-final-spec-cooperative-r2.json', spec_name),
        ('1fd6b139eeb6a56f96cf355c5d9028ce9ed740367b19ec148ba934332a4d3008', records['spec']['sha256']),
        ("freeze['source']==spec['source']=='" + OLD_SOURCE + "'", "freeze['source']==spec['source']=='" + source + "'"),
        ("freeze['packageTrackedInputCount']==289", "freeze['packageTrackedInputCount']==" + str(count)),
        ("sourceStage['sourceCount']==289", "sourceStage['sourceCount']==" + str(count)),
        ("priorNoDispatch['source']==spec['previous']['source']", "priorNoDispatch['source']==spec['retainedReservationQualification']['nativeSource']"),
        ('baseline-controller-cooperative-r2.py', records['controller']['file']),
        ('2348056b7ffbb1d22f36f7a3667cfd009b290d52a19e72bef445f65305cc2f3a', CONTROLLER_SHA),
    ]
    for before, after in substitutions:
        wrapper = replace_once(wrapper, before, after)
    # These three output basenames occur twice each and are uniquely scoped.
    for suffix in ('controller.stdout', 'controller.stderr', 'launch-result.json'):
        before = 'baseline-r1-' + suffix
        assert wrapper.count(before) == 2, before
        wrapper = wrapper.replace(before, PHASE + '-' + suffix)
    assert functions(wrapper) == functions(old_wrapper)
    assert len(functions(wrapper)) == 4
    records['wrapper'] = put('run-' + PHASE + '.py', wrapper)
    records['wrapper']['macPath'] = BASE + '/coordination/' + records['wrapper']['file']

    old_remote = read_exact(TEMPLATE / 'baseline-r1-remote-cooperative-final-r2.py', '31f6cf26ef172eb13e1bc67a75969edb2cc6b428835edbaf713ea7c6164f6013').decode()
    remote = old_remote
    replacements = [
        (OLD_SOURCE, source),
        ('coordination/run-baseline-r1-cooperative-final-r2.py', 'coordination/' + records['wrapper']['file']),
        ('400e9f980846a08673a3b86934f43d9391ce148b22d01df559a7242b5a717fe2', records['wrapper']['sha256']),
        ('baseline-r1-final-spec-cooperative-r2.json', spec_name),
        ('1fd6b139eeb6a56f96cf355c5d9028ce9ed740367b19ec148ba934332a4d3008', records['spec']['sha256']),
        ('coordination/baseline-controller-cooperative-r2.py', 'coordination/' + records['controller']['file']),
        ('2348056b7ffbb1d22f36f7a3667cfd009b290d52a19e72bef445f65305cc2f3a', CONTROLLER_SHA),
    ]
    for before, after in replacements:
        remote = replace_once(remote, before, after)
    assert remote.count('baseline-r1') == 5
    remote = remote.replace('baseline-r1', PHASE)
    assert remote.count("BASE/'baseline'") == 2
    remote = remote.replace("BASE/'baseline'", "BASE/'original-context-reference'")
    old_functions = functions(old_remote)
    new_functions = functions(remote)
    assert old_functions.keys() == new_functions.keys()
    assert len(old_functions) == 13
    assert {k:v for k,v in old_functions.items() if k != 'reconcile'} == {k:v for k,v in new_functions.items() if k != 'reconcile'}
    assert new_functions['reconcile'].replace(PHASE + '-launch-result.json', 'baseline-r1-launch-result.json').replace("BASE/'original-context-reference'", "BASE/'baseline'") == old_functions['reconcile']
    records['remote'] = put(PHASE + '-remote.py', remote)
    records['remote']['macPath'] = BASE + '/coordination/' + records['remote']['file']
    records['remote']['gcpPath'] = GCP + '/pdf-numbered-root-' + records['remote']['file']

    old_ssh = read_exact(TEMPLATE / 'baseline-r1-strict-ssh-cooperative-final-r2.py', 'd71c70421182f846cb606cdefe21a284de1d4241cad3e22bfe15419d1b1d0f3f').decode()
    ssh = old_ssh
    for before, after in [
        ('coordination/baseline-r1-remote-cooperative-final-r2.py', 'coordination/' + records['remote']['file']),
        ('31f6cf26ef172eb13e1bc67a75969edb2cc6b428835edbaf713ea7c6164f6013', records['remote']['sha256']),
        ('REMOTE_BYTES=12373', 'REMOTE_BYTES=' + str(records['remote']['bytes'])),
        (OLD_SOURCE, source),
        ('1fd6b139eeb6a56f96cf355c5d9028ce9ed740367b19ec148ba934332a4d3008', records['spec']['sha256']),
        ('400e9f980846a08673a3b86934f43d9391ce148b22d01df559a7242b5a717fe2', records['wrapper']['sha256']),
        ('pdf-numbered-root-baseline-r1-remote-cooperative-final-r2.py', 'pdf-numbered-root-' + records['remote']['file']),
    ]:
        ssh = replace_once(ssh, before, after)
    assert ssh.count('baseline-r1') == 4
    ssh = ssh.replace('baseline-r1', PHASE)
    assert functions(ssh) == functions(old_ssh)
    assert len(functions(ssh)) == 9
    records['ssh'] = put(PHASE + '-strict-ssh.py', ssh)
    records['ssh']['gcpPath'] = GCP + '/pdf-numbered-root-' + records['ssh']['file']

    differences = {}
    for role, before, after in [('spec', old_spec_raw.decode(), json.dumps(spec, indent=2) + '\n'),
                                ('wrapper', old_wrapper, wrapper), ('remote', old_remote, remote), ('ssh', old_ssh, ssh)]:
        delta = ''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True), fromfile='actual-baseline-' + role, tofile='original-reference-' + role))
        differences[role] = put(role + '-bindings.diff', delta)
    for row in records.values():
        row['publicPath'] = DOCS + 'original-reference-r1/' + row['file']
    record = {
        'schema':'pinkha-numbered-root-original-reference-native-bindings/1',
        'status':'SOURCE_ONLY_NATIVE_UNALLOCATED_UNEXECUTED',
        'source':source, 'packageTrackedInputs':count, 'sourceFreeze':freeze,
        'bindings':records, 'bindingDiffs':differences,
        'original18ControllerFunctionsUnchanged':True,
        'original4WrapperFunctionsUnchanged':True,
        'remoteLifecycleFunctionsUnchanged':True,
        'remoteReconcileBindingChangesOnly':['launch-result basename','actual reference repository'],
        'original9SSHFunctionsUnchanged':True,
        'nativeInvocations':0, 'methods':[METHOD],
        'testOnlyOriginalReference':True, 'candidateExecution':False,
        'bounds':{'resolveSeconds':180,'testSeconds':480,'remoteNormalSeconds':840,'cooperativeGraceSeconds':40,'remoteHardSeconds':900,'transportSeconds':930},
        'previousActualOutcome':'0 PASS / 2 FAIL / 8 failed assertions / 0 unexpected',
        'productAcceptance':'NOT_ASSERTED','copy804':'OPEN','color69':'OPEN',
        'dynamicFirstNoteFullPDFAndApp':'NOT_ASSERTED'
    }
    put('native-bindings.json', json.dumps(record, indent=2) + '\n')
    print(json.dumps({'status':record['status'], 'source':source, 'packageTrackedInputs':count,
                      'bindings':records, 'nativeInvocations':0}, indent=2))


if __name__ == '__main__':
    main()
