#!/usr/bin/env python3
"""Source-only inverse/census. No candidate imports, AST, tests or host tools."""
from pathlib import Path
import difflib
import hashlib
import json
import re

HERE=Path(__file__).resolve().parent
LANE=HERE.parent
PREFIX='Tools/PinkhaDualEngineRuntime/hosted_application_t5'
LEGACY='Tools/PinkhaDualEngineRuntime/hosted_t5'
ACCOUNT='Tools/PinkhaDualEngineRuntime/hosted_application_account_runtime'
COMMON='Tools/PinkhaDualEngineRuntime/hosted_application_components'
BASE='6dc7b34563acee0b6834e1589870bde57447a4a5'
TREE='49c5091e7bf30ef20163cb201093dc3d77a94b6f'
AFTER=HERE/'after'/PREFIX

def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
  'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def encoded(v):return (json.dumps(v,indent=2,sort_keys=True)+'\n').encode()
def write(path,v):(HERE/path).write_bytes(encoded(v))
def declaration(s,n):
 f=list(re.finditer(r'^(?:def|class) '+re.escape(n)+r'[(:]',s,re.M));assert len(f)==1,n
 m=re.search(r'^(?:def|class) ',s[f[0].end():],re.M)
 end=f[0].end()+m.start() if m else len(s)
 return s[f[0].start():end].rstrip('\n')+'\n'
def declarations(s):return {n:declaration(s,n).encode() for n in re.findall(r'^(?:def|class) (\w+)[(:]',s,re.M)}
def inverse(a,b):
 aa,bb=a.decode().splitlines(keepends=True),b.decode().splitlines(keepends=True)
 ops=[]
 for tag,a0,a1,b0,b1 in difflib.SequenceMatcher(None,aa,bb,autojunk=False).get_opcodes():
  if tag=='equal':continue
  old,new=''.join(aa[a0:a1]).encode(),''.join(bb[b0:b1]).encode()
  ops.append({'beforeOffset':len(''.join(aa[:a0]).encode()),'beforeUTF8':old.decode(),'beforeBytes':len(old),'beforeSHA256':pin(old)['sha256'],
   'afterOffset':len(''.join(bb[:b0]).encode()),'afterUTF8':new.decode(),'afterBytes':len(new),'afterSHA256':pin(new)['sha256']})
 forward=a
 for op in reversed(ops):
  at=op['beforeOffset'];assert forward[at:at+op['beforeBytes']]==op['beforeUTF8'].encode()
  forward=forward[:at]+op['afterUTF8'].encode()+forward[at+op['beforeBytes']:]
 assert forward==b
 reverse=b
 for op in reversed(ops):
  at=op['afterOffset'];assert reverse[at:at+op['afterBytes']]==op['afterUTF8'].encode()
  reverse=reverse[:at]+op['beforeUTF8'].encode()+reverse[at+op['afterBytes']:]
 assert reverse==a
 return ops

# Snapshot the exact complete candidate bases, including generated inactive data.
for name in ('requests/current-account.json','registration/pinkha-current-application-account-runtime.yml.inactive'):
 src=LANE/'account-runtime-application-prepared1/after'/ACCOUNT/name
 dst=HERE/'before'/ACCOUNT/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(src.read_bytes())
primary=LANE/'account-runtime-application-prepared1/primary-base-commit.original.json'
(HERE/'primary-base-commit.original.json').write_bytes(primary.read_bytes())
spec=json.loads((AFTER/'source-contract.json').read_bytes())
request=json.loads((AFTER/'requests/current-t5.json').read_bytes())
assert request['ready'] is False and request['t5Activation']['readyForRuntime'] is False
assert request['t5Activation']['finalProducerTuple'] is None and request['allocationEvidence'] is None
assert all(request[k] is None for k in ('currentNativeUI','nativeUIInputs','nativeUIReader'))
assert request['appSource']=={'commit':None,'tree':None}
assert len(request['controlFiles'])==21
for name,row in request['controlFiles'].items():
 local=HERE/'after'/name
 if not local.is_file():local=HERE/'before'/name
 assert pin(local.read_bytes())==row,name
assert set(spec['commonControlFiles'])==set(json.loads((HERE/'before'/COMMON/'original_sources.json').read_bytes())['executingControls'])
assert len(spec['commonControlFiles'])==11
assert spec['currentT5Manifest']==pin((AFTER/'original_sources.json').read_bytes())
assert str(pin((AFTER/'source-contract.json').read_bytes())['sha256']) in (AFTER/'t5_context.py').read_text()
assert str(pin((AFTER/'source-contract.json').read_bytes())['bytes']) in (AFTER/'t5_context.py').read_text()
assert str(pin((AFTER/'original_sources.json').read_bytes())['sha256']) in (AFTER/'t5_profile.py').read_text()

pairs=[]
sources=[
 (ACCOUNT+'/account_context.py',PREFIX+'/t5_context.py','Explicit separate T5 scope over unchanged Common controls.'),
 (ACCOUNT+'/run.py',PREFIX+'/run.py','Current materialization/owner envelope plus exact original T5 two-plan/private custody.'),
 (LEGACY+'/profile.py',PREFIX+'/t5_profile.py','Separate authentic Application/native49d/compiler join; old legacy profile stays whole.'),
 (LEGACY+'/t5_originals.py',PREFIX+'/t5_originals.py','Only import namespace changes; every function body remains whole.'),
 (LEGACY+'/publication.py',PREFIX+'/publication.py','Only import namespace changes; every publication/crypto-plan function remains whole.'),
 (LEGACY+'/original_sources.json',PREFIX+'/original_sources.json','Explicit two current whole-source followers and retained complete inverse.'),
 (LEGACY+'/custody_crypto.mjs',PREFIX+'/custody_crypto.mjs','Whole exact original encryptor; no cryptographic changes.'),
 (LEGACY+'/recipient-public.pem',PREFIX+'/recipient-public.pem','Whole exact public recipient; no private key.'),
 (ACCOUNT+'/requests/current-account.json',PREFIX+'/requests/current-t5.json','Inactive separate T5 request; every actual product/allocation/Node tuple remains unbound.'),
 (ACCOUNT+'/registration/pinkha-current-application-account-runtime.yml.inactive',PREFIX+'/registration/pinkha-current-application-t5.yml.inactive','Separate inactive registration; only public and ciphertext outputs uploaded.'),
]
for before,after,reason in sources:
 a=(HERE/'before'/before).read_bytes();b=(HERE/'after'/after).read_bytes()
 row={'beforeRepositoryPath':before,'afterRepositoryPath':after,'before':pin(a),'after':pin(b),
  'selectedMode':'100644','reason':reason,'operations':inverse(a,b),'wholeForwardAndInverse':True}
 if before.endswith('.py'):
  aa,bb=declarations(a.decode()),declarations(b.decode())
  row['wholeUnchangedDeclarations']=[n for n in aa if n in bb and aa[n]==bb[n]]
  row['changedOrRemovedDeclarations']=[n for n in aa if n not in bb or aa[n]!=bb[n]]
  row['addedDeclarations']=[n for n in bb if n not in aa]
 pairs.append(row)
for filename in ('t5_originals.py','publication.py'):
 row=next(r for r in pairs if r['afterRepositoryPath']==PREFIX+'/'+filename)
 assert not row['changedOrRemovedDeclarations'] and not row['addedDeclarations']
for filename in ('custody_crypto.mjs','recipient-public.pem'):
 row=next(r for r in pairs if r['afterRepositoryPath']==PREFIX+'/'+filename)
 assert not row['operations'] and row['before']==row['after']
whole_additions=[{'path':PREFIX+'/'+n,'mode':'100644',**pin((AFTER/n).read_bytes()),
 'inverse':'remove only this added namespace leaf'} for n in ('source-contract.json','t5_bridge.py')]
write('full-source-inverse.json',{'schema':'pinkha-t5-current-application-whole-source-inverse-v1',
 'pairs':pairs,'wholeAdditions':whole_additions,'baseCommit':BASE,'baseTree':TREE,
 'candidateImports':0,'AST':0,'tests':0,'existingSourceEdited':False,
 'allForwardAndInverse':True,'operationCount':sum(len(r['operations'])for r in pairs)})

selected=[]
for path in sorted(AFTER.rglob('*')):
 if path.is_file():selected.append({'path':path.relative_to(HERE/'after').as_posix(),'mode':'100644','type':'blob',**pin(path.read_bytes())})
assert len(selected)==12 and len({r['path'].casefold()for r in selected})==12
write('selected-tree-elements.json',selected)
write('tree-inverse-plan.json',{'schema':'pinkha-additive-source-tree-inverse-plan-v1',
 'baseCommit':BASE,'baseTree':TREE,'newNamespace':PREFIX,
 'primaryAbsenceOriginal':'primary-new-namespace-absence.original.json',
 'forward':selected,'inverse':[{'path':r['path'],'type':'blob','sha':None}for r in selected],
 'existingPathsModified':0,'fullIntegrationGitTreeCreatedHere':False,
 'scope':'Only12 additions to a primary-absent namespace. Root creates and primary-verifies final whole tree/inverse.',
 'registeredWorkflowCreated':False,'refsWritten':False})

current_manifest=json.loads((AFTER/'original_sources.json').read_bytes())
changes=current_manifest['currentSourceLineage']['changes']
ui='PinkhaStage1Acceptance/Tests/PinkhaT5NativeAcceptanceUITests.swift'
before_ui=(HERE/'originals'/ui).read_text();after_ui=(HERE/'current'/ui).read_text()
before_names=re.findall(r'^    func (test\w+)\(',before_ui,re.M)
after_names=re.findall(r'^    func (test\w+)\(',after_ui,re.M)
assert before_names==after_names and len(before_names)==3
# The48-line W2 Notes block is an explicit current-source addition, not an
# unchanged-method claim. The original whole beforeimage is recoverable.
assert all(op['beforeUTF8']=='' for op in changes[ui]['operations'])
review={'schema':'pinkha-current-application-t5-source-review-v1','status':'PASS_MECHANICAL_SOURCE_ONLY_NOT_RUNTIME',
 'baseCommit':BASE,'selectedFiles':len(selected),'sameNamespaceReplacements':0,
 'derivationPairs':len(pairs),'literalInverseOperations':sum(len(r['operations'])for r in pairs),
 'wholeAuthoredAdditions':2,'commonControlsWhole':11,'sharedReadersEdited':False,
 'originalT5ControllerFunctionsWhole':{'loader':next(r['wholeUnchangedDeclarations']for r in pairs if r['afterRepositoryPath']==PREFIX+'/t5_originals.py'),
  'publication':next(r['wholeUnchangedDeclarations']for r in pairs if r['afterRepositoryPath']==PREFIX+'/publication.py'),
  'runtime':spec['scope']['originalRuntimeDeclarations'],'lifetime':spec['scope']['originalLifetimeDeclarations']},
 'consumerDelegation':{'originalMethods': ['__init__','command','container','installed','create','appearance','read_private','stage','preserve','native_ui','freshness'],
  'adapters':['constructor bookkeeping','exact stage/environment sequence before whole super.stage','exact original presentation sequence before whole super.appearance'],
  'originalDeviceOwnership':'Unchanged Common positive newUUID qualification before boot/cleanup; original create/readback/shutdown preserved',
  'noSyntheticPreparationOrNativeMutation':True},
 'wholeCurrentFixtures':{'files':15,'unchanged':13,'changes':changes,'UISelectors':after_names,
  'allCurrentUITestHelpersAndNotesBlockRetained':True,'whole64Native10UICompilerRequired':True},
 'runtimeScope':{'plans':2,'freshSimulators':2,'freshNativeAccounts':2,'uniqueMethods':5,'executionInstances':6,
  'separateNativeUICompilerRequired':True,'separateNativeUIRuntimeClaimed':False,
  'source49dMustJoinActualAssemblyHeartVersion':True,'actualCurrentT5Execution':None},
 'privacy':{'originalEncryptor':pin((AFTER/'custody_crypto.mjs').read_bytes()),
  'publicRecipient':pin((AFTER/'recipient-public.pem').read_bytes()),
  'uploadedRoots':['public','ciphertext'],'rawInputArtifactCustodyOutsideEncryptedRuntimeScope':True,
  'privateRuntimeXCResultsAccountsAndCompletedCommandsInCiphertext':True,'privateRestoreVerified':False,
  'rawDataDeleted':False,'credentialValuesAuthoredOrReadHere':False},
 'resourceContract':{'activeSeconds':14400,'cleanupSeconds':600,'commands':256,'inputSeconds':1800,
  'liveFloorBytes':2*1024**3,'commonReserveBytes':128*1024**2,'cryptoReserveBytes':512*1024**2,
  'startupSeconds':120,'enumerationSeconds':180,'nativeSingleSupervisorSeconds':600,
  'coreUISupervisorSeconds':900,'R08SupervisorSeconds':600,'cryptoChildSeconds':120,
  'actualAllocations':None,'floorLowered':False,'timeoutShortened':False},
 'notPerformed':{'candidateImports':0,'AST':0,'unitTests':0,'nativeCompiler':0,'simulator':0,'hostCalls':0,'artifactDownloads':0,'refChanges':0}}
write('source-review.json',review)
write('activation-prerequisites.json',{'schema':'pinkha-current-t5-activation-prerequisites-v1','ready':False,
 'currentFullApplication':{'caller':'6dfcc96ff0ceeb2650a96f664fd60695f04e81c9','reader':'ff2a763cb5380af894a8e3543e4a09522388c17e',
  'productAdmission':'9612e8076847075914d1ba6332e3f8afff5680b0','stageCopies':'db690e00c67ff5a4275223c3de84f25710710cfd',
  'actualArtifacts':None,'actualSource':None,'actual29ModuleTrees':None,'actualGraphAndInstalledSDK':None},
 'currentNativeUI':{'fixedReader':'Tools/PinkhaDualEngineRuntime/hosted_native23/current_application_receipts.py',
  'actualSeparateArtifactAndCompiler':None,'twoSwiftSources':2,'compiledLaunchDeclarations':27,'compiledHistoryDeclarations':1,'runtimeCredit':False},
 'finalProducerTuple':None,'actualNodeImages':None,'actualAllocationAndRuntimeCaps':None,
 'RootActions':['Review whole source/inverse','Bind successful current full Application App/UI originals and29 module/fullSDK/graph identities',
  'Bind separate genuine NativeUI compiler and original artifact/custody originals',
  'Bind exact final49d native/capability/SDK/lock/Node tuple','Observe actual full products allocation and select complete numeric envelope',
  'Register the preserved inactive workflow template only after review','Set exact Root window and readiness last'],
 'postRun':['Retain original actual statuses and positive owner closure','Verify encrypted private-custody restore using original separate owner route; no private key hosted',
  'Keep physical-device,VoiceOver,full-Space,index-freshness andrelease gaps separate'],
 'optionalNewSourceValidationScope':['Current assembly Heart-vs-fullAny field admission','Exact five-stage order/selector/environment refusal',
  'Node preflight/seal argv,hash,timeout andone-attempt refusal','First failure and unresolved-group encryption refusal',
  'Upload namespace andfull raw/evidence allocation arithmetic'],
 'sourceValidationExecuted':False,'originalJourneysExecuted':False})
print(json.dumps({'selected':len(selected),'pairs':len(pairs),'operations':review['literalInverseOperations'],
 'inverse':pin((HERE/'full-source-inverse.json').read_bytes()),'review':pin((HERE/'source-review.json').read_bytes()),'runtime':False}))
