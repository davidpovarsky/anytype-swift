#!/usr/bin/env python3
"""Whole byte/inverse/AST proof only; never imports a candidate controller."""
from pathlib import Path
import ast
import copy
import hashlib
import json
import os
import shutil
import sys
import time
import yaml

HERE=Path(__file__).resolve().parent
OUT=HERE/'prepared1'
PREFIX='Tools/PinkhaHostedMiniApps'
AFTER=OUT/'after'/PREFIX

def encoded(v):
    return (json.dumps(v,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode()
def identity(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
            'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def dump(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(encoded(v))
def definitions(b):
    s=b.decode();lines=s.splitlines(True)
    return {n.name:''.join(lines[n.lineno-1:n.end_lineno]).encode() for n in ast.parse(s).body
            if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
def nested(b,name):
    s=b.decode();lines=s.splitlines(True);ns=[n for n in ast.walk(ast.parse(s)) if isinstance(n,ast.FunctionDef) and n.name==name]
    assert len(ns)==1
    return ''.join(lines[ns[0].lineno-1:ns[0].end_lineno]).encode()
def literals(p):
    result={}
    for n in ast.parse(p.read_bytes()).body:
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
            try:result[n.targets[0].id]=ast.literal_eval(n.value)
            except (ValueError,TypeError):pass
    return result

started=time.time()
pair_proof=[]
for name in ['whole-source-inverse.json','whole-data-workflow-inverse.json']:
    value=json.loads((OUT/name).read_bytes())
    for pair in value['pairs']:
        before=(OUT/pair['beforePath']).read_bytes();after=(OUT/'after'/pair['afterPath']).read_bytes()
        assert identity(before)==pair['before'] and identity(after)==pair['after']
        current=before
        for op in pair['operations']:
            i=op['offset'];old=op['before'].encode();new=op['after'].encode()
            assert current[i:i+len(old)]==old
            current=current[:i]+new+current[i+len(old):]
        assert current==after
        for op in reversed(pair['operations']):
            i=op['offset'];old=op['before'].encode();new=op['after'].encode()
            assert current[i:i+len(new)]==new
            current=current[:i]+old+current[i+len(new):]
        assert current==before
        result={'beforePath':pair['beforePath'],'afterPath':pair['afterPath'],
                'before':pair['before'],'after':pair['after'],'operations':len(pair['operations']),
                'wholeForward':True,'wholeReverse':True}
        if pair['afterPath'].endswith('.py'):
            old,new=definitions(before),definitions(after)
            result['unchangedDeclarations']=[key for key in old if key in new and old[key]==new[key]]
            result['changedDeclarations']=[key for key in old if key in new and old[key]!=new[key]]
            result['removedDeclarations']=sorted(set(old)-set(new))
            result['addedDeclarations']=sorted(set(new)-set(old))
            if '/run_hosted_' in pair['afterPath']:
                assert len(result['unchangedDeclarations'])==19
                assert result['removedDeclarations']==['main'] and result['addedDeclarations']==['run_hosted']
                assert nested(before,'execute_method')==nested(after,'execute_method')
                result['completeOriginalExecuteMethod']=identity(nested(before,'execute_method'))
        pair_proof.append(result)

unchanged={
    'current_mounted_admission.py':HERE.parent/'engine-callback-selection/prepared2/followers/future_mounted_admission.py',
    'current_file_isolation_admission.py':HERE.parent/'fresh-files-isolation/prepared2/after/Tools/MiniApps/current_file_isolation_admission.py',
    'current_file_isolation_results.py':HERE.parent/'fresh-files-isolation/prepared2/after/Tools/MiniApps/current_file_isolation_results.py',
    'current_file_isolation_selection.py':HERE.parent/'fresh-files-isolation/prepared2/after/Tools/MiniApps/current_file_isolation_selection.py',
    'data/sdk-physical-map.original.json':HERE/'basis/primary/data/sdk-physical-map.original.json',
}
whole=[]
for name,source in unchanged.items():
    b=source.read_bytes();assert (AFTER/name).read_bytes()==b
    destination=OUT/'original-whole'/name;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(b)
    whole.append({'path':PREFIX+'/'+name,**identity(b),'wholeOriginalPreserved':True})
for source in sorted((HERE/'basis/primary/Tools').rglob('*.py')):
    destination=OUT/'original-controls'/source.relative_to(HERE/'basis/primary')
    destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(source.read_bytes())
    whole.append({'path':source.relative_to(HERE/'basis/primary').as_posix(),**identity(source.read_bytes()),
                  'existingRepositoryBodyUnchanged':True})

ast_rows=[]
for path in sorted(AFTER.rglob('*.py')):
    b=path.read_bytes();node=ast.parse(b,filename=path.as_posix())
    ast_rows.append({'path':path.relative_to(OUT).as_posix(),**identity(b),'status':'PARSED_NOT_IMPORTED'})
assert len(ast_rows)==11
test_path=AFTER/'tests/test_hosted_miniapps_boundaries.py'
tests=[n.name for n in ast.walk(ast.parse(test_path.read_bytes())) if isinstance(n,ast.FunctionDef) and n.name.startswith('test_')]
assert len(tests)==len(set(tests))==12

profiles=[]
constants=literals(AFTER/'hosted_runtime.py')['PROFILE_BOUNDS']
closure=json.loads((OUT/'control-source-closure.json').read_bytes())['controls']
for profile in constants:
    path=AFTER/'profiles'/(profile+'.ready-false.json')
    value=json.loads(path.read_bytes());contract=value['productContract']
    original=json.loads((OUT/'before/profiles'/path.name).read_bytes())
    assert value['ready'] is contract['ready'] is False and value['rootWindow'] is None
    assert value['controlFiles']==closure and len(closure)==22
    assert contract['methods']==original['methods']
    assert contract['resources']==value['resources'] and value['resources']['maximumOwnedBytes'] is None
    assert value['qualifiedAppMachOInventory'] is None
    assert value['companionTransport']['credentialAuthority'] is value['companionTransport']['workflowBinding'] is None
    assert value['runtime']['build'] is None and value['toolchain']['developerDirectory'] is None
    assert contract['companion']==original['companion']
    assert contract['native']==original['native'] and contract['swift']==original['swift']
    assert original['resources']['sumOfDeclaredChildTimeoutSeconds']-2*80*90==constants[profile]['fixedSeconds']
    assert original['resources']['derivedWorstCaseDirectCalls']-2*80==constants[profile]['fixedCommands']
    for row in [contract['controls'][key] for key in ('runner','admission','owner','runtime')]+list(contract['controls']['helpers'].values()):
        assert row['path'] is None
        assert all(row[k]==closure[row['repositoryPath']][k] for k in ('bytes','sha256','gitBlob'))
    admitted=[]
    for n in range(1,81):
        seconds=constants[profile]['fixedSeconds']+180*n+180+60
        commands=constants[profile]['fixedCommands']+2*n+2
        total=seconds+5*commands+26+1800+300
        if total<=19800 and commands<=256:admitted.append(n)
    assert admitted
    profiles.append({'profile':profile,'originalMethods':contract['methods'],'sourceMethodsUnchanged':True,
        'originalWorstCaseAt80':original['resources'],
        'hostedFixedChildSeconds':constants[profile]['fixedSeconds']+240,
        'hostedFixedDirectCommands':constants[profile]['fixedCommands']+2,
        'binaryContribution':'180 seconds and two original read-only commands per actual App binary',
        'ownerClosureAllowance':'five seconds per direct call plus 26 terminal seconds',
        'inputSeconds':1800,'pureControllerReserveSeconds':300,'activeSeconds':19800,'cleanupSeconds':600,
        'maximumActualBinaryCountForThisWholeJourney':max(admitted),
        'actualBinaryCount':None,'actualAllocatedCapacity':None,'perCommandTimeoutsChanged':False})

workflow_path=AFTER/'registration/pinkha-current-miniapps.yml.inactive'
workflow=yaml.load(workflow_path.read_text(),Loader=yaml.BaseLoader)
old_workflow=yaml.load((OUT/'before/registration/pinkha-current-product-editor.yml.inactive').read_text(),Loader=yaml.BaseLoader)
assert set(workflow['jobs'])=={'miniapps'}
job=workflow['jobs']['miniapps'];assert job['runs-on']=='xcode-27' and job['timeout-minutes']=='360'
assert workflow['on']=={'push':{'branches':['codex/chatgpt-wave15-final-20261125'],
                               'paths':['Tools/PinkhaHostedMiniApps/requests/current-miniapps.json']}}
assert workflow['concurrency']['cancel-in-progress']=='false'
assert job['permissions']=={'contents':'read','actions':'read'}
assert sum(int(row['timeout-minutes']) for row in job['steps'])==355
allowed_actions={step['uses'] for prior in old_workflow['jobs'].values() for step in prior.get('steps',[]) if 'uses' in step}
assert all(row['uses'] in allowed_actions for row in job['steps'] if 'uses' in row)
for row in job['steps']:
    if 'env' in row:assert row['env']=={'GH_TOKEN':'${{ github.token }}'}
assert 'secrets.' not in workflow_path.read_text()
assert job['steps'][0]['with']['persist-credentials']=='false'
assert job['steps'][3]['with']['persist-credentials']=='false'
assert job['steps'][0]['with']['ref']=='${{ github.sha }}'
assert job['steps'][3]['with']['ref']=='${{ steps.request.outputs.app-source }}'

def tree_hash(rows):
    order=sorted(rows,key=lambda r:(r['path']+('/' if r['type']=='tree' else '')).encode())
    body=b''.join((row['mode'].lstrip('0')+' '+row['path']).encode()+b'\0'+bytes.fromhex(row['sha']) for row in order)
    return hashlib.sha1(b'tree '+str(len(body)).encode()+b'\0'+body).hexdigest()
primary=json.loads((OUT/'primary-tree-witness.json').read_bytes())
assert primary['root']['truncated'] is primary['tools']['truncated'] is False
assert tree_hash(primary['root']['tree'])==primary['root']['sha']
assert tree_hash(primary['tools']['tree'])==primary['tools']['sha']
assert not any(row['path']=='PinkhaHostedMiniApps' for row in primary['tools']['tree'])
elements=[];trie={}
for path in sorted((OUT/'after').rglob('*')):
    if not path.is_file():continue
    name=path.relative_to(OUT/'after').as_posix();row={'path':name,'mode':'100644','type':'blob',**identity(path.read_bytes())}
    elements.append(row)
    node=trie
    parts=path.relative_to(AFTER).parts
    for part in parts[:-1]:node=node.setdefault(part,{})
    node[parts[-1]]=('100644',row['gitBlob'])
def make(node):
    rows=[]
    for name,value in node.items():
        if isinstance(value,tuple):rows.append({'path':name,'mode':value[0],'type':'blob','sha':value[1]})
        else:rows.append({'path':name,'mode':'040000','type':'tree','sha':make(value)})
    return tree_hash(rows)
subtree=make(trie)
tools_rows=copy.deepcopy(primary['tools']['tree'])+[{'path':'PinkhaHostedMiniApps','mode':'040000','type':'tree','sha':subtree}]
tools_sha=tree_hash(tools_rows)
root_rows=copy.deepcopy(primary['root']['tree'])
for row in root_rows:
    if row['path']=='Tools':
        assert row['sha']==primary['tools']['sha'];row['sha']=tools_sha
virtual=tree_hash(root_rows)
tools_rows=[row for row in tools_rows if row['path']!='PinkhaHostedMiniApps']
assert tree_hash(tools_rows)==primary['tools']['sha']
for row in root_rows:
    if row['path']=='Tools':row['sha']=tree_hash(tools_rows)
assert tree_hash(root_rows)==primary['root']['sha']
assert len(elements)==16
dump(OUT/'selected-tree-elements.json',{'schema':'pinkha-hosted-miniapps-additive-selection-v1',
    'baseCommit':primary['sourceCommit'],'baseTree':primary['root']['sha'],'entries':elements,
    'onlyNewNamespace':PREFIX,'registeredWorkflowOrActiveRequestAdded':False,
    'computedNewSubtree':subtree,'computedToolsTree':tools_sha,'computedRootTree':virtual,
    'wholeTreeInverse':primary['root']['sha'],'existingToolsChildrenPreserved':25,
    'GitTreesCreated':False,'refsChanged':False})

dump(OUT/'timing-and-allocation-proof.json',{'schema':'pinkha-hosted-miniapps-source-resource-proof-v1',
    'profiles':profiles,'githubHostedJobMaximumSeconds':21600,
    'primaryDocumentation':'https://docs.github.com/en/actions/reference/limits',
    'actionStepBudgetSeconds':900,'entryActiveAndCleanupBudgetSeconds':20400,'unallocatedWorkflowOverheadSeconds':300,
    'actualResourceObservationPerformed':False,'allocationFieldsRemainNull':True,
    'wholeInputAndProductRoundingBytes':16384,'capacityIsNotValidatedBySource':True,
    'originalMacRoutesUnchanged':True,
    'ifActualBoundEnvelopeDoesNotFit':'Refuse this hosted profile before any child or device; retain original Mac fallback. No timeout truncation, omitted binary, reduced method cohort or invented acceptance is allowed.'})
dump(OUT/'validation-plan.ready-false.json',{'schema':'pinkha-hosted-miniapps-new-source-boundary-validation-v1',
    'ready':False,'status':'NOT_RUN','newMethods':tests,'newMethodCount':12,
    'sourceTest':{'path':PREFIX+'/tests/'+test_path.name,**identity(test_path.read_bytes())},
    'requiredTestInputBodies':[{'path':PREFIX+'/'+name,**identity((AFTER/name).read_bytes())}
        for name in ('hosted_context.py','hosted_inputs.py','hosted_runtime.py','tests/test_hosted_miniapps_boundaries.py')],
    'ordinaryEntryPoint':'python3 -m unittest discover -s Tools/PinkhaHostedMiniApps/tests -p test_hosted_miniapps_boundaries.py -v',
    'explicitOwnedRootEnvironment':'PINKHA_HOSTED_MINIAPPS_TEST_ROOT',
    'proposalOnly':{'wallSeconds':60,'cpuSeconds':15,'addressSpaceBytes':268435456,'ownedBytes':16777216,
                   'fileBytes':16777216,'network':False,'children':False,'candidateImports':'Only the three pure boundary modules; no entry/main, original owner or App control is run.'},
    'priorTestsNotReplayed':['original Mini8','fresh-file verifier five','hosted editor eleven',
                            'Release twelve/environment five/postupload eighteen','current package22','other W1/W2 cohorts'],
    'productOrRuntimeAcceptanceClaimed':False})
dump(OUT/'source-qualification.json',{'schema':'pinkha-hosted-miniapps-source-qualification-v1',
    'status':'PASS_WHOLE_SOURCE_DATA_INVERSES_AND_STATIC_PARSE_RUNTIME_NOT_RUN',
    'startedAt':started,'finishedAt':time.time(),'python':sys.version,'pid':os.getpid(),
    'pairs':pair_proof,'wholeCopies':whole,'AST':ast_rows,
    'sourcePairs':4,'sourceSplices':sum(row['operations'] for row in pair_proof[:4]),
    'dataAndWorkflowPairs':4,'wholeForwardReversePairs':len(pair_proof),
    'newTestMethods':12,'testMethodsExecuted':0,'candidateImports':0,
    'hostInvocations':0,'artifactDownloads':0,'SwiftOrSimulatorOrCompilerInvocations':0,
    'virtualTreeInverseClosed':True,'actualProductReferencesQualified':False,
    'companionCredentialAuthorityQualified':False,'originalMacSourceModified':False,
    'workflowParsed':'PyYAML BaseLoader; original action pins and all step/job permissions reviewed',
    'newWorkflowRegisteredOrDispatched':False,
    'remainingRuntimeGates':'Whole actual App/UI and companion; exact qualified transport authority; actual toolchain/runtime; product-based time/allocation admission; one Root-owned activation.'})
print(json.dumps({'status':'PASS_SOURCE_ONLY','wholePairs':len(pair_proof),'sourceSplices':sum(row['operations'] for row in pair_proof[:4]),
                  'AST':len(ast_rows),'newTestsExecuted':0,'newEntries':len(elements),'computedTree':virtual}))
