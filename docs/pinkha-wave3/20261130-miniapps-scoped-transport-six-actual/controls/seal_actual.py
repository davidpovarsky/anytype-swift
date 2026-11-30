from pathlib import Path
import hashlib
import json

CONTROL = Path(__file__).resolve().parent
ROOT = CONTROL.parent / 'receiver-scoped-transport-offline6-actual1'
PREPARED = CONTROL.parent / 'receiver-scoped-transport-prepared1'


def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def emit(path,value):
    with path.open('x') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2);stream.write('\n')


receipt = json.loads((ROOT/'receipt.json').read_text())
result = json.loads((ROOT/'result.json').read_text())
plan = json.loads((PREPARED/'validation-plan.json').read_text())
provider = json.loads((ROOT/'provider.original.json').read_text())
methods = ['test_scoped_artifact_capability.ScopedArtifactCapabilityBoundaries.'+n for n in plan['methods']]
assert receipt['status']=='PASS_SIX_NEW_PURE_SCOPED_TRANSPORT_BOUNDARIES_ONLY'
assert receipt['exitCode']==provider['exit_code']==0
assert result['testsRun']==6 and result['successful']
assert not any(result[k] for k in ('failures','errors','skipped','expectedFailures','unexpectedSuccesses'))
assert [e['id'] for e in result['events'] if e['event']=='started']==methods
assert [e['id'] for e in result['events'] if e['event']=='passed']==methods
assert receipt['audit']['processAttempts']==receipt['audit']['networkAttempts']==0
assert receipt['audit']['denied']==[]
assert receipt['sourceUnchanged'] and receipt['fixtureDirectoriesRemaining']==[]
assert (ROOT/'source-before.json').read_bytes()==(ROOT/'source-after.json').read_bytes()
assert len(receipt['childObservations'])==2 and all(r['status']=='NO_CHILDREN_ECHILD' for r in receipt['childObservations'])
inverse = json.loads((CONTROL/'full-owner-inverse.json').read_text())
before = (CONTROL/'run_pure_boundaries.before.py').read_text()
after = (CONTROL/'run_pure_boundaries.py').read_text()
assert pin(before.encode())==inverse['before'] and pin(after.encode())==inverse['after']
s=before
for row in inverse['operations']:
    assert s.count(row['before'])==1;s=s.replace(row['before'],row['after'],1)
assert s==after
for row in reversed(inverse['operations']):
    assert s.count(row['after'])==1;s=s.replace(row['after'],row['before'],1)
assert s==before
assert (ROOT/'controller.original.py').read_bytes()==after.encode()
emit(ROOT/'qualification.json',{
    'schema':'pinkha-scoped-companion-six-pure-qualification-v1',
    'status':'PASS_SIX_NEW_SOURCE_BOUNDARIES_ONLY',
    'preparedHandoff':'f52929756829c5dd104a28463b4282757e47d648',
    'preparedSourceUnchanged':True,'plan':pin((PREPARED/'validation-plan.json').read_bytes()),
    'originalReceipt':pin((ROOT/'receipt.json').read_bytes()),'originalLog':pin((ROOT/'original.log').read_bytes()),
    'originalResult':pin((ROOT/'result.json').read_bytes()),'provider':pin((ROOT/'provider.original.json').read_bytes()),
    'actualUniqueStartedMethods':methods,'actualUniquePassedMethods':methods,
    'observedMethods':6,'skipped':0,'failures':0,'errors':0,
    'wholeOwnerInverse':{'operations':19,'forwardReverse':True,'before':inverse['before'],'after':inverse['after']},
    'sameFrozenAndStagedBytesAndMetadata':True,
    'closure':{'sameProcess':True,'auditProcessAttempts':0,'auditNetworkAttempts':0,'auditDenials':[],
        'actualWaitidBeforeAndAfter':'NO_CHILDREN_ECHILD','reapingRequested':False,'remainingFixtureDirectories':[]},
    'execution':{'providerExitCode':0,'ownerDurationSeconds':receipt['durationSeconds'],
        'unittestDurationFromOriginalLogSeconds':0.015,'maxRSSKiB':receipt['rusage']['maximumRSSKiB'],
        'ownedAllocatedBytesBeforeFinalReceipt':receipt['owned']['allocatedBytes']},
    'limitations':['Synthetic capability metadata only; no live credential was acquired or used.',
        'No real HTTP/archive/product/simulator/Darwin/Swift/native acceptance.',
        'All product references and activation flags remain unchanged and inactive.',
        'No previous12, other accepted pure suites or original mounted methods were replayed.']})

inputs=[]
for name in ('receipt.json','original.log','result.json','process-exit.json','source-before.json','source-after.json',
             'policy.json','controller.original.py','provider.original.json','qualification.json',
             'source/hosted_context.py','source/hosted_inputs.py','source/tests/test_scoped_artifact_capability.py'):
    inputs.append(('actual/'+name,ROOT/name))
for name in ('run_pure_boundaries.py','run_pure_boundaries.before.py','full-owner-inverse.json','seal_actual.py'):
    inputs.append(('controls/'+name,CONTROL/name))
for name in ('validation-plan.json','prepare_pure_owner.py'):
    inputs.append(('prepared/'+name,PREPARED/name))
rows=[{'path':name,'localPath':str(path),'mode':'100644',**pin(path.read_bytes())} for name,path in inputs]
emit(ROOT/'source-index.json',{'schema':'pinkha-scoped-companion-six-actual-index-v1',
    'repository':'davidpovarsky/anytype-swift','rows':rows,'fileCount':len(rows),'bytes':sum(r['bytes'] for r in rows)})
print(json.dumps({'status':'QUALIFIED_ORIGINAL_SIX_PASS_NO_REPLAY','payloadCount':len(rows),
    'bytes':sum(r['bytes'] for r in rows),'index':pin((ROOT/'source-index.json').read_bytes())}))
