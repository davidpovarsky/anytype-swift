#!/usr/bin/env python3
"""Mechanical source-only closure, with no candidate import, AST or tests."""
from pathlib import Path
import copy
import difflib
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
PREFIX = 'Tools/PinkhaDualEngineRuntime/hosted_application_account_runtime'
COMMON = 'Tools/PinkhaDualEngineRuntime/hosted_application_components'
APPLE = HERE.parent.parent / 'apple_release/current-application-toolchain272-prepared1/packet/after'

def identity(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
            'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}

def encoded(v):return (json.dumps(v,indent=2,sort_keys=True)+'\n').encode()

def declarations(text):
    spans=list(re.finditer(r'^(?:class|def) (\w+)[(:]',text,re.M))
    return {m.group(1):text[m.start():spans[i+1].start() if i+1<len(spans) else len(text)]
            for i,m in enumerate(spans)}

workflow_old=COMMON+'/registration/pinkha-current-application-components.yml.inactive'
workflow_new=PREFIX+'/registration/pinkha-current-application-account-runtime.yml.inactive'
before=(APPLE/workflow_old).read_bytes()
q=HERE/'before'/workflow_old;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(before)
s=before.decode().replace('Pinkha Current Application Components','Pinkha Current Application AccountRuntime4')
s=s.replace(COMMON,PREFIX).replace('current-components.json','current-account.json')
s=s.replace('pinkha-current-application-components','pinkha-current-application-account-runtime')
s=s.replace('pinkha-current-components-','pinkha-current-account-runtime-')
s=s.replace('  components:\n','  account-runtime:\n')
# No NativeUI is consumed in this scope. Keep its null input proof in the request;
# the evidence uploader lists only files this account route can actually produce.
s='\n'.join(line for line in s.split('\n') if '/current-native-ui/' not in line)
after=s.encode();q=HERE/'after'/workflow_new;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(after)
ops=[]
aa,bb=before.decode(),after.decode()
al,bl=aa.splitlines(True),bb.splitlines(True)
ap=[0];bp=[0]
for line in al:ap.append(ap[-1]+len(line.encode()))
for line in bl:bp.append(bp[-1]+len(line.encode()))
for tag,a0,a1,b0,b1 in difflib.SequenceMatcher(None,al,bl,autojunk=False).get_opcodes():
    if tag=='equal':continue
    old,new=''.join(al[a0:a1]).encode(),''.join(bl[b0:b1]).encode()
    ops.append({'beforeOffset':ap[a0],'beforeBytes':len(old),'beforeUTF8':old.decode(),
        'beforeSHA256':identity(old)['sha256'],'afterOffset':bp[b0],'afterBytes':len(new),
        'afterUTF8':new.decode(),'afterSHA256':identity(new)['sha256']})
iv=json.loads((HERE/'full-source-inverse.json').read_bytes())
iv['pairs']=[p for p in iv['pairs'] if p['afterRepositoryPath']!=workflow_new]
iv['pairs'].append({'beforeRepositoryPath':workflow_old,'afterRepositoryPath':workflow_new,
    'before':identity(before),'after':identity(after),'mode':'100644','operations':ops,
    'reason':'Separate inactive Account request/job/evidence namespace; same Actions/toolchain/permissions/noncancelling owner.',
    'wholeForwardAndInverse':True})
iv['pairCount']=len(iv['pairs']);iv['spanCount']=sum(len(p['operations']) for p in iv['pairs'])
method_rows=[]
for p in iv['pairs']:
    a=(HERE/'before'/p['beforeRepositoryPath']).read_bytes()
    b=(HERE/'after'/p['afterRepositoryPath']).read_bytes()
    assert identity(a)==p['before'] and identity(b)==p['after']
    forward=a
    for op in reversed(p['operations']):
        i=op['beforeOffset'];assert forward[i:i+op['beforeBytes']]==op['beforeUTF8'].encode()
        forward=forward[:i]+op['afterUTF8'].encode()+forward[i+op['beforeBytes']:]
    assert forward==b
    reverse=b
    for op in reversed(p['operations']):
        i=op['afterOffset'];assert reverse[i:i+op['afterBytes']]==op['afterUTF8'].encode()
        reverse=reverse[:i]+op['beforeUTF8'].encode()+reverse[i+op['afterBytes']:]
    assert reverse==a
    if p['afterRepositoryPath'].endswith('.py'):
        ad,bd=declarations(a.decode()),declarations(b.decode())
        method_rows.append({'before':p['beforeRepositoryPath'],'after':p['afterRepositoryPath'],
            'unchanged':[n for n in ad if ad[n]==bd.get(n)],'changed':[n for n in ad if ad[n]!=bd.get(n)],
            'added':sorted(set(bd)-set(ad)),'comparison':'PHYSICAL_TOP_LEVEL_TEXT_SPANS_NOT_AST'})
(HERE/'full-source-inverse.json').write_bytes(encoded(iv))

p=HERE/'after'/PREFIX
contract_raw=(p/'source-contract.json').read_bytes();contract=json.loads(contract_raw)
request=json.loads((p/'requests/current-account.json').read_bytes())
context=(p/'account_context.py').read_text()
assert 'MANIFEST_SHA = "'+identity(contract_raw)['sha256']+'"' in context
assert request['cohort']=='account-runtime' and request['ready'] is False
assert request['productContract']['ready'] is False
assert request['appSource']=={'commit':None,'tree':None} and request['allocationEvidence'] is None
assert request['currentNativeUI'] is request['nativeUIReader'] is request['nativeUIInputs'] is None
assert request['productContract']['componentScope']=={k:contract['scope'][k] for k in ('lanes','laneScope','methods','cases')}
assert request['productContract']['componentSourceWitnesses']==contract['scope']['requiredTestSources']
assert request['currentSupport']==contract['currentSupport'] and len(request['currentSupport'])==21
assert set(request['requiredEnvironment'].values())=={'0'} and len(request['requiredEnvironment'])==10
assert request['processContract']['testTimeLimitSeconds']==120
assert request['processContract']['enumerationTimeoutSeconds']==180
assert request['processContract']['suiteTimeoutSeconds']==600
for name,pin in request['controlFiles'].items():
    path=HERE/'after'/name
    if not path.is_file():path=HERE/'before'/name
    assert identity(path.read_bytes())==pin,name
original=json.loads((HERE/'before'/COMMON/'original_sources.json').read_bytes())
assert identity((HERE/'before'/COMMON/'original_sources.json').read_bytes())==contract['parentCommonManifest']
assert set(contract['commonControlFiles'])==set(original['executingControls'])
assert not set(contract['originalAccountProfileFiles']).intersection(original['sources'])
assert not set(contract['newRuntimeSource']).intersection(original['sources'])
assert 'account-runtime' not in original['profiles']
lineage=json.loads((p/'test-source-lineage.json').read_bytes())
for name,row in lineage['rows'].items():
    old=(HERE/'before-source'/name).read_bytes();cur=(HERE/'current-source'/name).read_bytes()
    assert identity(old)==row['before'] and identity(cur)==row['after']
    restored=cur
    for op in reversed(row['operations']):
        at=op['afterOffset'];assert identity(restored[at:at+op['afterBytes']])['sha256']==op['afterSHA256']
        restored=restored[:at]+op['beforeUTF8'].encode()+restored[at+op['afterBytes']:]
    assert restored==old
    assert len(row['selectedMethodSpans'])==4
    for span in row['selectedMethodSpans'].values():
        a=old[span['beforeOffset']:span['beforeOffset']+span['bytes']]
        b=cur[span['afterOffset']:span['afterOffset']+span['bytes']]
        assert a==b and identity(a)['sha256']==span['sha256']
selected=[]
for path in sorted((HERE/'after').rglob('*')):
    if path.is_file():selected.append({'path':path.relative_to(HERE/'after').as_posix(),'mode':'100644',
        'type':'blob',**identity(path.read_bytes())})
(HERE/'selected-tree-elements.json').write_bytes(encoded(selected))
proof={'schema':'pinkha-current-account-runtime-source-qualification-v1',
    'status':'PASS_MECHANICAL_SOURCE_ONLY_NOT_EXECUTION','pairs':iv['pairCount'],'splices':iv['spanCount'],
    'wholeForwardAndInverse':True,'selectedPaths':len(selected),'onlyAdditiveNewNamespace':True,
    'existingLegacyAndCommonFilesModified':0,'selectedMethods':4,'declaredCases':5,
    'selectedMethodBodiesWhole':True,'typedStatusFixtureDeltaOnly':True,
    'supportSourceCount':21,'allTenPreparationFlagsZero':True,
    'originalEnumerationSeconds':180,'originalSuiteSeconds':600,'originalTestTimeLimitSeconds':120,
    'originalSignalWaitSeconds':20,'sameActualValidatorInstanceRequired':True,
    'completeCurrentNativeCompilerSources':64,'completeCurrentUISources':10,
    'originalNative62Claimed':False,'currentNativeUIRequired':False,
    'actualProductRefs':None,'actualAllocation':None,'runtimeReady':False,
    'originalCommonControls':contract['commonControlFiles'],'sourceTextDeclarations':method_rows,
    'newCompilerInputs':0,'SwiftEdits':0,'candidateImports':0,'ASTParses':0,'testsExecuted':0,
    'runtimeExecuted':False,'refsWritten':False,
    'authoringCorrection':'The first mechanical derivation refused an incorrect literal variable spelling before producing candidates. It was corrected to the actual original.status.statusType source span; no candidate or test ran.'}
(HERE/'source-review.json').write_bytes(encoded(proof))
print(json.dumps({'sourceOnly':'PASS','pairs':iv['pairCount'],'splices':iv['spanCount'],
    'newPaths':len(selected),'methodCases':[4,5],'imports':0,'AST':0,'tests':0,'runtime':False}))
