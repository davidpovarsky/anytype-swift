#!/usr/bin/env python3
"""Qualify retained original data; no candidate/test invocation."""
from pathlib import Path
import ast,difflib,hashlib,json

BASE=Path(__file__).resolve().parent
ACTUAL=BASE.parent/'offline5-actual1'
def identity(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def read(path):return path.read_bytes()
def js(path):return json.loads(read(path))
def write(path,value):
    raw=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    with path.open('xb') as f:f.write(raw)
    return identity(raw)
before=read(BASE/'run_pure_boundaries.before-proc-refusal.py')
after=read(BASE/'run_pure_boundaries.py')
assert read(ACTUAL/'controller.original.py')==after
left,right=before.decode().splitlines(keepends=True),after.decode().splitlines(keepends=True)
ops=[]
for tag,a,b,c,d in difflib.SequenceMatcher(None,left,right,autojunk=False).get_opcodes():
    if tag!='equal':ops.append({'beforeStart':a,'beforeEnd':b,'afterStart':c,'afterEnd':d,
                               'before':''.join(left[a:b]),'after':''.join(right[c:d])})
forward,reverse=list(left),list(right)
for op in reversed(ops):
    assert ''.join(forward[op['beforeStart']:op['beforeEnd']])==op['before']
    forward[op['beforeStart']:op['beforeEnd']]=op['after'].splitlines(keepends=True)
    assert ''.join(reverse[op['afterStart']:op['afterEnd']])==op['after']
    reverse[op['afterStart']:op['afterEnd']]=op['before'].splitlines(keepends=True)
assert ''.join(forward).encode()==after and ''.join(reverse).encode()==before
inverse={'schema':'pure-owner-observer-correction-whole-inverse-v1','before':identity(before),'after':identity(after),
         'operations':ops,'wholeForward':True,'wholeReverse':True,
         'scope':'Only errno/child-observation state, the optional-procfs replacement with actual non-reaping waitid, and its receipt. No candidate source, test, resource bound or audit refusal change.'}
inv=write(BASE/'owner-full-inverse.json',inverse)
receipt=js(ACTUAL/'receipt.json');result=js(ACTUAL/'result.json');provider=js(BASE/'actual.provider.json')
methods=receipt['selectedMethods']
assert len(methods)==len(set(methods))==5
expected=['test_current_file_isolation_results.CurrentFileIsolationResultBoundaries.'+v for v in methods]
assert receipt['status']=='PASS_FIVE_NEW_PURE_RECEIPT_BOUNDARIES_ONLY' and receipt['exitCode']==provider['exit_code']==0
assert receipt['sourceUnchanged'] is True and receipt['productAcceptance'] is False
assert receipt['swiftTests']==receipt['simulatorTests']==receipt['remoteCalls']==0
assert result['testsRun']==5 and result['successful'] is True
assert result['failures']==result['errors']==result['skipped']==[]
assert result['expectedFailures']==result['unexpectedSuccesses']==0
assert [e['id'] for e in result['events'] if e['event']=='started']==expected
assert [e['id'] for e in result['events'] if e['event']=='passed']==expected
log=read(ACTUAL/'original.log').decode()
assert 'Ran 5 tests in 0.068s\n\nOK\n' in log
assert all(log.count(m+' ('+expected[i]+') ... ok\n')==1 for i,m in enumerate(methods))
assert read(ACTUAL/'source-before.json')==read(ACTUAL/'source-after.json')
snap=js(ACTUAL/'source-before.json')
for role in ('frozen','staged'):
    assert set(snap[role])=={'current_file_isolation_results.py','test_current_file_isolation_results.py'}
    for name,row in snap[role].items():
        raw=read(Path(row['path']))
        assert identity(raw)=={k:row[k] for k in ('bytes','sha256','gitBlob')}
assert {v['gitBlob'] for v in snap['staged'].values()}=={'659d35a7685f4abed32b4bed4f11247fc3f70360','f74ca7cfe4744e10d68c4c6ca784007c37ec07a0'}
assert receipt['audit']['denied']==[] and receipt['audit']['processAttempts']==receipt['audit']['networkAttempts']==0
assert receipt['childrenBefore']==receipt['childrenAfter']==receipt['fixtureDirectoriesRemaining']==[]
assert len(receipt['childObservations'])==2
assert all(r['status']=='NO_CHILDREN_ECHILD' and r['errno']==10 and r['reapingRequested'] is False for r in receipt['childObservations'])
assert js(ACTUAL/'process-exit.json')['actualMethods']==5
assert receipt['result']['sha256']==identity(read(ACTUAL/'result.json'))['sha256']
refusal=js(BASE/'pre-admission-refusal.provider.json')
prior=json.loads(refusal['output'])
assert refusal['exit_code']==1 and prior['status']=='FAIL' and prior['failure']['type']=='FileNotFoundError'
assert '/proc/self/task/2/children' in prior['failure']['message']
assert prior['controllerOriginal']['sha256']==identity(before)['sha256']
assert 'result' not in prior
assert receipt['policy']==prior['policy']==js(ACTUAL/'policy.json')
owner_ast=ast.parse(after)
test_ast=ast.parse(read(ACTUAL/'source/test_current_file_isolation_results.py'))
test_class=next(n for n in test_ast.body if isinstance(n,ast.ClassDef) and n.name=='CurrentFileIsolationResultBoundaries')
assert [n.name for n in test_class.body if isinstance(n,ast.FunctionDef) and n.name.startswith('test')]==methods
proof={'schema':'fresh-file-isolation-offline-five-qualification-v1','status':'PASS_FIVE_NEW_PURE_BOUNDARIES_ONLY',
       'preparedSourceHandoff':'7582b3617e095585bdd08d4d86c9a1d564e4bf00',
       'preparedSourceIndex':'b0432e51dc580ac798922d969b055b4e2c690b46',
       'actualInvocations':1,'actualMethods':5,'receipt':identity(read(ACTUAL/'receipt.json')),
       'log':identity(read(ACTUAL/'original.log')),'result':identity(read(ACTUAL/'result.json')),
       'sourceBefore':identity(read(ACTUAL/'source-before.json')),'sourceAfter':identity(read(ACTUAL/'source-after.json')),
       'provider':identity(read(BASE/'actual.provider.json')),'owner':identity(after),'ownerInverse':inv,
       'originalPreAdmissionRefusal':identity(read(BASE/'pre-admission-refusal.provider.json')),
       'initialRefusalScope':'Literal process exit1 before mkdir, candidate import or method invocation. Optional procfs children file unavailable; it was not an actual test failure.',
       'observerCorrection':'Retains actual procfs inspection. Actual non-reaping waitid interface was observed, then used before/after; ECHILD errno10 recorded twice. No process was signaled or reaped.',
       'policyUnchanged':True,'sourceAndSelectedMetadataWholeUnchanged':True,
       'pureAudit':receipt['audit'],'childObservations':receipt['childObservations'],
       'unittestSeconds':0.068,'ownerSeconds':receipt['durationSeconds'],'maximumRSSKiB':receipt['rusage']['maximumRSSKiB'],
       'ownedBeforeReceipt':receipt['owned'],'freeBefore':receipt['freeBefore'],'freeAfter':receipt['freeAfter'],
       'priorPreparedNOTRUNPreserved':True,'previousMacOrMini8TestsReplayed':False,
       'runtimeAcceptance':False,'productRefsRemainNull':True,
       'limits':['Synthetic receipt-boundary fixtures only; no genuine Bridge, native HTTP, App, simulator, Swift or companion operation.',
                 'No unobserved process-tree claim. Python audit refusal and the two actual non-reaping ECHILD observations are the explicit process evidence.',
                 'The original fixture tearDown removed only its owned synthetic cases. Inline exact fixture source remains preserved; no real user data was involved.']}
print(json.dumps({'qualification':write(BASE/'qualification.json',proof),'inverse':inv,'methods':5,
                  'originalOwnerObserverSplices':len(ops),'status':proof['status']}))
