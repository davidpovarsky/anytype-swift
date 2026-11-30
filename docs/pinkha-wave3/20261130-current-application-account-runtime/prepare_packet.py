#!/usr/bin/env python3
"""Collect exact UTF-8 source originals; never import a candidate."""
from pathlib import Path
import hashlib
import json

HERE=Path(__file__).resolve().parent
PREFIX='Tools/PinkhaDualEngineRuntime/hosted_application_account_runtime'
BASE='6dc7b34563acee0b6834e1589870bde57447a4a5'
TREE='49c5091e7bf30ef20163cb201093dc3d77a94b6f'
def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
      'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def write(name,value):
    (HERE/name).write_text(json.dumps(value,indent=2,sort_keys=True)+'\n')
selected=json.loads((HERE/'selected-tree-elements.json').read_bytes())
assert len(selected)==9 and len({r['path'].casefold() for r in selected})==9
for row in selected:
    assert row['path'].startswith(PREFIX+'/') and row['mode']=='100644'
    assert pin((HERE/'after'/row['path']).read_bytes())=={k:row[k] for k in ('bytes','sha256','gitBlob')}
write('tree-inverse-plan.json',{
    'schema':'pinkha-additive-selected-source-tree-inverse-v1',
    'baseCommit':BASE,'baseTree':TREE,
    'newNamespace':PREFIX,'primaryNamespaceAbsent':True,
    'absenceOriginal':'primary-new-namespace-absence.original.json',
    'forward':selected,
    'inverse':[{'path':r['path'],'type':'blob','sha':None} for r in selected],
    'existingPathsModified':0,'currentRootGitTreeCreatedHere':False,
    'proofScope':'All nine selected leaves are under one primary-absent namespace; Root creates and verifies the actual full-tree integration/inverse.',
    'refsWritten':False})
write('integration-and-validation-plan.json',{
    'schema':'pinkha-current-account-application-inactive-integration-v1',
    'baseCommit':BASE,'baseTree':TREE,
    'status':'SOURCE_PREPARED_RUNTIME_NOT_RUN',
    'sourceDependencies':{
      'publishedCommonManifest':'6c063e168b15f96cf0c656c095c447e7b9f3a857',
      'applicationAdmission':'9612e8076847075914d1ba6332e3f8afff5680b0',
      'stageCopies':'db690e00c67ff5a4275223c3de84f25710710cfd',
      'fullApplicationCaller':'6dfcc96ff0ceeb2650a96f664fd60695f04e81c9',
      'currentGeneratedSourceReader':'ff2a763cb5380af894a8e3543e4a09522388c17e',
      'allElevenCommonControls':'source-contract.json/commonControlFiles'},
    'originalSelection':{'methods':4,'cases':5,'lane':'account-startup-stop-retry-hosted',
      'target':'AnytypeTests','suite':'PinkhaAccountRuntimeTests','deviceFamily':'ipad',
      'language':'en','appearance':'light','currentNativeUIRequired':False},
    'compiledSources':{'native':64,'UI':10,'entireCurrentFilesRequired':True},
    'wholeSourceInverse':{'pairs':6,'splices':153,'file':'full-source-inverse.json'},
    'onlyWholeAuthoredAdditionsBesidesDerivedPairs':['source-contract.json','test-source-lineage.json','requests/current-account.json'],
    'prospectiveWorkflowRegistration':'.github/workflows/pinkha-current-application-account-runtime.yml',
    'workflowRegistered':False,'requestReady':False,
    'originalProcessContractRetainedLiterally':True,
    'historicalNewWorkflowFlagIsNotCurrentProposalClaim':True,
    'proposalAddsSeparateInactiveWorkflowAndRuntimeRoute':True,
    'activationNeeds':['Root source review','genuine successful full Application App+UI artifacts and all original references',
      'exact current source commit/tree, 29 module roots and complete graph/SDK inputs',
      'literal original allocation observation and complete numeric envelope',
      'actual selected runtime/device/toolchain availability','explicit registered workflow and Root window'],
    'currentProductRefs':None,'actualAllocation':None,
    'executedHere':{'candidateImports':0,'AST':0,'tests':0,'SwiftOrNativeCompiler':0,'simulator':0,'networkChildren':0},
    'originalOrAcceptedMethodsReplayed':False,
    'recommendedNextValidation':'Finite source-boundary check only if Root requests; do not rerun original Common or Account cases before genuine product activation.'})
paths=[]
for directory in ('after','before','originals','before-source','current-source'):
    paths.extend(p for p in sorted((HERE/directory).rglob('*')) if p.is_file())
for name in ('README.md','derive.py','finish_source.py','prepare_packet.py','full-source-inverse.json',
             'current-source-lineage.original.json','scope.json','selected-tree-elements.json','source-review.json',
             'primary-base-commit.original.json','primary-new-namespace-absence.original.json',
             'tree-inverse-plan.json','integration-and-validation-plan.json'):
    paths.append(HERE/name)
rows=[]
for p in paths:
    raw=p.read_bytes();raw.decode('utf-8')
    rows.append({'path':p.relative_to(HERE).as_posix(),'mode':'100644',**pin(raw)})
assert len({r['path'] for r in rows})==len(rows)
write('payload-list.json',rows)
print(json.dumps({'files':len(rows),'bytes':sum(r['bytes'] for r in rows),'selected':len(selected),'runtime':False}))
