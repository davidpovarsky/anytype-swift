import ast
import hashlib
import json
from pathlib import Path

ROOT = Path('/workspace/scratch/ae335eba85e3/apple_release/dedicated-runner-delta1')
data = json.loads((ROOT / 'inspection-input.json').read_text())

def identity(body):
    raw = body.encode()
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def declarations(body):
    return {n.name: ast.dump(n, include_attributes=False)
            for n in ast.parse(body).body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}

def constants(body):
    return {n.targets[0].id: ast.dump(n.value, include_attributes=False)
            for n in ast.parse(body).body
            if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}

producer = declarations(data['sourceRoute'])
consumer = declarations(data['consumerRoute'])
names = ['require', 'positive', 'labels', 'validate_runner_descriptor', 'validate_runner_identity']
functions = {name: producer[name] == consumer[name] for name in names}
assert all(functions.values())
pc, cc = constants(data['sourceRoute']), constants(data['consumerRoute'])
shared = {name: pc[name] == value for name, value in cc.items()}
assert all(shared.values())
rows = {row['path']: row for row in data['primaryRows']}
source_ids = {}
for role, path in [('sourceRoute', 'Tools/OriginalEditor/HostedSDK/runner_route.py'),
                   ('workflow', '.github/workflows/otzaria-current-original-sdk.yml')]:
    item = identity(data[role])
    assert item['git'] == rows[path]['git'] and item['bytes'] == rows[path]['bytes']
    assert item['sha256'] == data['sourceReview']['code_hashes'][path]
    source_ids[role] = {'path': path, **item}
source_ids['consumerRoute'] = {'repository': 'davidpovarsky/Maktabah',
    'commit': 'e0745937815bf323ae42497c212afac5cdf555fb',
    'path': 'Scripts/CI/original_sdk_runner_route.py', **identity(data['consumerRoute'])}

assert data['sourceMeta']['parents'][0]['sha'] == data['sourceDelta']['base']
assert data['evidenceMeta']['parents'][0]['sha'] == data['sourceMeta']['sha']
assert data['latestMeta']['parents'][0]['sha'] == data['evidenceMeta']['sha']
assert len(data['sourceDelta']['files']) == 9
assert len(data['bootstrapDelta']['files']) == 2
assert all(row['status'] == 'added' for row in data['bootstrapDelta']['files'])
assert data['canonicalRef']['object']['sha'] == data['sourceDelta']['base']
assert data['reviewRef']['object']['sha'] == data['latestMeta']['sha']
assert data['bootstrapManifest']['status'] == 'PLAN_ONLY_NOT_EXECUTED'
assert all(value is False for value in data['bootstrapManifest']['actions_performed_by_this_plan'].values())

result = {
    'schema': 'pinkha.external-original-sdk-runner-delta-source-inspection/1',
    'status': 'PASS_FINITE_SOURCE_COMPATIBILITY_ONLY',
    'observedUTC': data['reportObservedUTC'],
    'task': data['taskSnapshot'],
    'source': {'commit': data['sourceMeta']['sha'], 'tree': data['sourceMeta']['tree']['sha'],
               'parent': data['sourceMeta']['parents'][0]['sha'],
               'files': data['sourceDelta']['files']},
    'evidence': {'commit': data['evidenceMeta']['sha'], 'tree': data['evidenceMeta']['tree']['sha']},
    'liveReviewHead': {'commit': data['latestMeta']['sha'], 'tree': data['latestMeta']['tree']['sha'],
                      'date': data['latestMeta']['committer']['date'],
                      'files': data['bootstrapDelta']['files']},
    'canonicalProducer': data['canonicalRef'],
    'reviewRef': data['reviewRef'],
    'primarySourceIdentities': source_ids,
    'newSourcePathRows': data['primaryRows'],
    'sharedFiveFunctionASTEquality': functions,
    'sharedConstantsASTEquality': shared,
    'bodyScope': 'One already-reviewed downstream pure helper only; the original seven-file consumer review was not repeated.',
    'historicalOwnerSourceQualification': {'status': data['sourceReview']['status'],
        'componentCasesEachReported': 20, 'fullHostedIdentityExecuted': False,
        'sdkAcceptance': False, 'nativeAcceptance': False},
    'bootstrapReportedCapacity': data['bootstrapManifest']['owner_reported_capacity'],
    'bootstrapPlanning': data['bootstrapManifest']['planning'],
    'bootstrapReportedArchive': data['bootstrapManifest']['owner_reported_archive'],
    'integrationRequiredNow': False,
    'availableRunnerEstablished': False,
    'capacityHandbackEstablished': False,
    'inspectorActions': {'candidateImports': 0, 'tests': 0, 'hostActions': 0, 'jobReads': 0,
        'artifactReads': 0, 'dispatches': 0, 'refWrites': 0, 'cleanup': 0, 'archiveTransfers': 0},
    'limitations': [
        'No live repository variable, server registration, host, lease, allocation or capacity probe was performed.',
        'The exact committed descriptor is absent from the reviewed source; actual registration and independently pinned consumer descriptor remain prerequisites.',
        'All source/compiler/native/runtime/SDK acceptance remains owned by the existing producer and consumer routes.',
        'Owner-reported archive totals are not a lease release or measured net capacity gain; no archive receipt was independently read in this delta.'
    ]
}
(ROOT / 'source-inspection.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
print(json.dumps({'status': result['status'], 'primarySourceIdentities': source_ids,
                  'sharedFunctions': functions, 'sharedConstants': len(shared),
                  'output': str(ROOT / 'source-inspection.json')}))
