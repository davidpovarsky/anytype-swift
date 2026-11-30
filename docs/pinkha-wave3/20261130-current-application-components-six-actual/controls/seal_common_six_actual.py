"""Qualify and preserve the one already-completed pure run; never rerun it."""
from pathlib import Path
import hashlib
import json
import os
import re
import stat

BASE = Path(__file__).resolve().parent
ROOT = BASE / 'shared-application-components-offline6-actual1'
CONTROL = BASE / 'shared-application-components-offline6-control1'
SOURCE = BASE / 'shared-application-adapter-prepared1'
PREFIX = 'docs/pinkha-wave3/20261130-current-application-components-six-actual'
META = ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')


def identity(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def read(path):
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and not path.is_symlink()
    raw = path.read_bytes()
    after = path.lstat()
    assert all(getattr(before, k) == getattr(after, k) for k in META)
    return raw


def write(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False)+'\n').encode()
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return identity(raw)


def main():
    names = ['receipt.json','original.log','result.json','process-exit.json',
             'source-before.json','source-after.json','policy.json','controller.original.py',
             'provider.original.json']
    originals = {name: read(ROOT/name) for name in names}
    receipt = json.loads(originals['receipt.json'])
    result = json.loads(originals['result.json'])
    exited = json.loads(originals['process-exit.json'])
    provider = json.loads(originals['provider.original.json'])
    plan_raw = read(SOURCE/'validation/validation-plan.json')
    plan = json.loads(plan_raw)
    assert identity(plan_raw)['gitBlob'] == '39d3a9ec0ee11a58ce08b6bcc85340df964baf60'
    assert identity(originals['controller.original.py'])['gitBlob'] == '8706049539a1e652b260c2cead84498f67a56abe'
    assert originals['controller.original.py'] == read(CONTROL/'run_pure_boundaries.py')
    assert {k:receipt['controllerOriginal'][k] for k in ('bytes','sha256','gitBlob')} == identity(originals['controller.original.py'])
    assert {k:receipt['validationPlan'][k] for k in ('bytes','sha256','gitBlob')} == identity(plan_raw)
    assert receipt['status'] == 'PASS_SIX_NEW_PURE_APPLICATION_COMPONENT_BOUNDARIES_ONLY'
    assert receipt['exitCode'] == provider['exit_code'] == exited['exitCode'] == 0
    assert receipt['selectedMethods'] == plan['methods'] and len(plan['methods']) == 6
    assert result['testsRun'] == 6 and result['successful'] is True
    assert not any(result[key] for key in ('failures','errors','skipped','expectedFailures','unexpectedSuccesses'))
    expected = ['test_application_component_boundaries.ApplicationComponentBoundaryTests.'+n for n in plan['methods']]
    assert result['events'] and len(result['events']) == 12
    assert [r['id'] for r in result['events'] if r['event']=='started'] == expected
    assert [r['id'] for r in result['events'] if r['event']=='passed'] == expected
    assert exited['actualMethods'] == 6 and exited['children'] == []
    assert receipt['childrenBefore'] == receipt['childrenAfter'] == []
    assert len(receipt['childObservations']) == 2
    assert all(r['status']=='NO_CHILDREN_ECHILD' and r['errno']==10 and r['reapingRequested'] is False
               for r in receipt['childObservations'])
    assert receipt['audit']['processAttempts'] == receipt['audit']['networkAttempts'] == 0
    assert receipt['audit']['denied'] == [] and receipt['fixtureDirectoriesRemaining'] == []
    assert receipt['sourceUnchanged'] is True
    assert not any(k in receipt for k in ('failure','closureFailure'))
    assert originals['source-before.json'] == originals['source-after.json']
    snapshots = json.loads(originals['source-before.json'])
    assert set(snapshots) == {'frozen','staged'} and len(snapshots['frozen']) == len(snapshots['staged']) == 11
    for name, before in snapshots['staged'].items():
        path = ROOT/'inputs'/name
        assert str(path) == before['path']
        raw = read(path)
        assert identity(raw) == {k:before[k] for k in ('bytes','sha256','gitBlob')}
        assert {k:getattr(path.lstat(),k) for k in META} == before['metadata']
        frozen = snapshots['frozen'][name]
        frozen_path = Path(frozen['path'])
        assert read(frozen_path) == raw
        assert {k:getattr(frozen_path.lstat(),k) for k in META} == frozen['metadata']
    policy = receipt['policy']
    assert policy == json.loads(originals['policy.json'])
    assert policy['wallSeconds'] == 60 and policy['cpuSeconds'] == 30
    assert policy['addressSpaceBytes'] == 512*1024**2 and policy['fileBytes'] == 8*1024**2
    assert policy['ownedBytes'] == 16*1024**2 and policy['liveFreeBytes'] == 1024**3+128*1024**2
    assert policy['freshFreeBytes'] == policy['liveFreeBytes']+16*1024**2
    assert receipt['freeBefore'] >= policy['freshFreeBytes'] and receipt['freeAfter'] >= policy['liveFreeBytes']
    assert receipt['owned']['allocatedBytes'] <= policy['ownedBytes'] and receipt['durationSeconds'] < policy['wallSeconds']
    terminal = json.loads(provider['output'])
    assert terminal['status'] == receipt['status'] and terminal['exitCode'] == 0 and terminal['actualMethods'] == 6
    assert {k:terminal['receipt'][k] for k in ('bytes','sha256','gitBlob')} == identity(originals['receipt.json'])
    log = originals['original.log'].decode()
    elapsed = re.search(r'Ran 6 tests in ([0-9.]+)s\n\nOK\n$', log)
    assert elapsed and all(log.count(name+' (') == 1 for name in plan['methods'])
    refs = {name:identity(raw) for name,raw in originals.items()}
    qualification = {
        'schema':'pinkha-common-components-six-actual-qualification-v1',
        'status':'PASS_SIX_NEW_PURE_SOURCE_BOUNDARIES_ONLY',
        'sourceHandoff':'09968e832d875fc6a99c185ad0fc2ad52f8485e3',
        'sourceIndex':'e2b80e89dd72fe3590698cf3ed72dca757c0a12a',
        'ownerHandoff':'82a75a6a18bd1c98f77365449ce7b427f7a6703f',
        'ownerIndex':'af361b52cb26e5a4f5da448108dcbe02c8689725',
        'wholeOriginals':refs,'validationPlan':identity(plan_raw),
        'executions':1,'methods':plan['methods'],'started':6,'passed':6,'failed':0,'errors':0,'skipped':0,
        'literalLogSeconds':float(elapsed.group(1)),'ownerSeconds':receipt['durationSeconds'],
        'exactInputCount':11,'exactInputBytes':sum(r['bytes'] for r in snapshots['staged'].values()),
        'wholeFrozenAndStagedBytesAndMetadataEqual':True,'policy':policy,
        'actualOwnedAllocation':receipt['owned'],'freeBefore':receipt['freeBefore'],'freeAfter':receipt['freeAfter'],
        'audit':receipt['audit'],'childObservations':receipt['childObservations'],
        'closureScope':'Positive same-process waitid ECHILD before/after; no host-wide process-tree claim',
        'priorSuitesReplayed':False,'swiftTests':0,'simulatorTests':0,'networkOperations':0,
        'productAcceptance':False,'nativeUIProductBuilt':False,'runtimeActivation':False,
        'preparedNotRunHistoryRewritten':False,'additionalTestInvocationDuringSealing':False}
    write(ROOT/'qualification.json',qualification)
    payloads = []
    def add(role,path,normal):
        payloads.append({'path':normal,'localPath':str(path),'mode':'100644','role':role,**identity(read(path))})
    for name in names:
        add('literal-execution-original',ROOT/name,'actual/'+name)
    for name in snapshots['staged']:
        add('literal-executed-staged-input',ROOT/'inputs'/name,'actual/inputs/'+name)
    add('actual-original-qualification',ROOT/'qualification.json','qualification.json')
    add('unchanged-frozen-plan',SOURCE/'validation/validation-plan.json','prepared/validation-plan.json')
    add('source-only-custody-controller',Path(__file__).resolve(),'controls/seal_common_six_actual.py')
    index={'schema':'pinkha-common-components-six-actual-index-v1','repository':'davidpovarsky/anytype-swift',
           'normalEvidencePrefix':PREFIX,'rows':payloads,'count':len(payloads),'bytes':sum(x['bytes'] for x in payloads)}
    index_ref=write(ROOT/'source-index.json',index)
    handoff={'schema':'pinkha-common-components-six-actual-handoff-v1','status':qualification['status'],
             'index':index_ref,'qualification':identity(read(ROOT/'qualification.json')),
             'receipt':refs['receipt.json'],'originalLog':refs['original.log'],'originalResult':refs['result.json'],
             'originalSourceBefore':refs['source-before.json'],'originalSourceAfter':refs['source-after.json'],
             'originalExit':refs['process-exit.json'],'provider':refs['provider.original.json'],
             'actualMethods':6,'actualInvocations':1,'allInputsWhole':11,'candidateChildren':0,
             'networkOperations':0,'productAcceptance':False,'runtimeActivation':False,
             'normalEvidencePrefix':PREFIX,'rootSolePublicationOwner':True}
    handoff_ref=write(ROOT/'handoff.json',handoff)
    print(json.dumps({'handoff':handoff_ref,'index':index_ref,'qualification':identity(read(ROOT/'qualification.json')),
                      'rows':len(payloads),'bytes':index['bytes'],'actualInvocations':1,'testsNow':0}))


if __name__=='__main__':
    main()
