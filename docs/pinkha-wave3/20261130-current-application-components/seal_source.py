"""Finite source/UTF8 inverse qualification only; never imports a candidate."""
from pathlib import Path
import ast,copy,difflib,hashlib,json
P=Path(__file__).resolve().parent
D=P/'after/Tools/PinkhaDualEngineRuntime/hosted_application_components'
PREFIX='Tools/PinkhaDualEngineRuntime/hosted_application_components'
BASE='a0f052d0c744b40276c248799e61bd9c057b1ac1'
def ident(b):
 return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def ref(p):return {'file':p.relative_to(P).as_posix(),**ident(p.read_bytes())}
def dump(name,obj):
 q=P/name;q.parent.mkdir(parents=True,exist_ok=True);q.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
def defs(b):
 text=b.decode().splitlines(keepends=True)
 return {n.name:''.join(text[min([n.lineno,*[d.lineno for d in n.decorator_list]])-1:n.end_lineno]).encode()
  for n in ast.parse(b).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
def pair(before,after,kind):
 a,b=before.read_bytes(),after.read_bytes();al,bl=a.decode().splitlines(True),b.decode().splitlines(True)
 ap=[0];bp=[0]
 for x in al:ap.append(ap[-1]+len(x.encode()))
 for x in bl:bp.append(bp[-1]+len(x.encode()))
 operations=[]
 for op,a0,a1,b0,b1 in difflib.SequenceMatcher(None,al,bl,autojunk=False).get_opcodes():
  if op=='equal':continue
  old,new=''.join(al[a0:a1]).encode(),''.join(bl[b0:b1]).encode()
  operations.append({'beforeOffset':ap[a0],'beforeBytes':len(old),'beforeSHA256':ident(old)['sha256'],'beforeUTF8':old.decode(),
   'afterOffset':bp[b0],'afterBytes':len(new),'afterSHA256':ident(new)['sha256'],'afterUTF8':new.decode()})
 forward=a
 for r in reversed(operations):
  i,n=r['beforeOffset'],r['beforeBytes'];assert forward[i:i+n]==r['beforeUTF8'].encode()
  forward=forward[:i]+r['afterUTF8'].encode()+forward[i+n:]
 restored=b
 for r in reversed(operations):
  i,n=r['afterOffset'],r['afterBytes'];assert restored[i:i+n]==r['afterUTF8'].encode()
  restored=restored[:i]+r['beforeUTF8'].encode()+restored[i+n:]
 assert forward==b and restored==a
 return {'kind':kind,'before':ref(before),'after':ref(after),'operations':operations,'wholeForward':'PASS','wholeInverse':'PASS'}

spec=json.loads((D/'original_sources.json').read_bytes())
assert len(spec['sources'])==31 and len(spec['fixtureOriginalSources'])==15
assert spec['ready'] is False and spec['currentProductRefs'] is None
for name,pin in spec['sources'].items():
 p=(P/'current-a2ui'/Path(name).name) if name.startswith('Tools/PinkhaHostedMiniApps/') else P/'originals'/name
 assert ident(p.read_bytes())==pin
for path in spec['executingControls']:assert (P/'after'/path).is_file()
after_files=sorted(p for p in (P/'after').rglob('*') if p.is_file())
assert len(after_files)==20
selected=[{'path':p.relative_to(P/'after').as_posix(),'mode':'100644','type':'blob','sha':ident(p.read_bytes())['gitBlob'],
           'bytes':p.stat().st_size,'sha256':ident(p.read_bytes())['sha256']} for p in after_files]
assert all(r['path'].startswith(PREFIX+'/') for r in selected)
dump('selected-tree-elements.json',selected)

ast_rows=[]
for p in sorted(D.glob('*.py'))+[P/'validation/test_application_component_boundaries.py']:
 t=ast.parse(p.read_bytes(),filename=str(p));ast_rows.append({'source':ref(p),'status':'AST_PARSE_PASS_NO_IMPORT',
  'definitions':len([n for n in t.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))])})

runtime_declarations=[]
for cohort,row in spec['profiles'].items():
 source=P/'originals'/row['originalRoute'];found=defs(source.read_bytes())
 for name,pin in row['originalRuntimeDeclarations'].items():
  assert ident(found[name])==pin
  runtime_declarations.append({'cohort':cohort,'sourcePath':row['originalRoute'],'declaration':name,**pin})
assert len(runtime_declarations)==42

lineage=json.loads((D/'test-source-lineage.json').read_bytes());lineage_checks=[]
for name,row in lineage['rows'].items():
 old=(P/'original-test-bodies'/name).read_bytes();actual=(P/'current-tests'/name).read_bytes()
 assert ident(old)=={k:row['before'][k] for k in ('bytes','sha256','gitBlob')}
 assert ident(actual)=={k:row['after'][k] for k in ('bytes','sha256','gitBlob')}
 restored=actual;forward=old
 for r in reversed(row['operations']):
  i,n=r['afterOffset'],r['afterBytes'];assert restored[i:i+n]==r['afterUTF8'].encode()
  restored=restored[:i]+r['beforeUTF8'].encode()+restored[i+n:]
  i,n=r['beforeOffset'],r['beforeBytes'];assert forward[i:i+n]==r['beforeUTF8'].encode()
  forward=forward[:i]+r['afterUTF8'].encode()+forward[i+n:]
 assert restored==old and forward==actual
 for method,span in row['selectedMethodSpans'].items():
  a=old[span['beforeOffset']:span['beforeOffset']+span['bytes']]
  b=actual[span['afterOffset']:span['afterOffset']+span['bytes']]
  assert a==b and ident(a)['sha256']==span['sha256']
 lineage_checks.append({'path':name,'before':row['before'],'after':row['after'],'operations':len(row['operations']),
  'selectedMethods':len(row['selectedMethodSpans']),'wholeForward':'PASS','wholeInverse':'PASS',
  'currentCompilerInputReplaced':False,'explicitFixtureChanges':row['fixtureChanges']})
assert sum(x['operations'] for x in lineage_checks)==25 and sum(x['selectedMethods'] for x in lineage_checks)==12

tests=json.loads((P/'current-test-source-index.json').read_bytes())
membership_path=P.parent/'engine-callback-selection/prepared2/after/Tools/PinkhaHostedAcceptance/current-source-membership.json'
membership=json.loads(membership_path.read_bytes())
assert ident(membership_path.read_bytes())['gitBlob']=='6afd7c53b4e00d3f177085b3cea1b5ee0177598b'
required={name:sha for row in spec['profiles'].values() for name,sha in row['requiredTestSources'].items()}
assert len(required)==14 and len(membership['native'])==64 and len(membership['ui'])==10
assert all(tests['rows'][name]['sha256']==sha and name in membership['native'] for name,sha in required.items())

pairs=[]
for old,new in [('hosted_editor_context.py','context.py'),('hosted_editor_inputs.py','materialize.py'),
                ('hosted_editor_runtime.py','execution.py')]:
 pairs.append(pair(P/'originals/Tools/PinkhaCurrentProductEditor'/old,D/new,'DERIVED_NEW_NAMESPACE_LEGACY_FILE_NOT_MODIFIED'))
pairs.append(pair(D/'materialize.py',D/'current_native_ui_materialize.py','EXPLICIT_SEPARATE_ONE_FAMILY_NATIVE_UI_MATERIALIZER'))
pairs.append(pair(P/'derivation-originals/pinkha-current-product-editor.yml.inactive',
 D/'registration/pinkha-current-application-components.yml.inactive','SEPARATE_COMPONENT_WORKFLOW_NOT_REGISTERED'))
template=P.parent/'editor-application-follower-prepared1/after/Tools/PinkhaCurrentProductEditor/requests/current-editor.application.inactive.json'
(P/'derivation-originals/current-editor.application.inactive.json').write_bytes(template.read_bytes())
for p in sorted((D/'requests').glob('*.json'))+[D/'contracts/native-ui-compiler-application-input.inactive.json']:
 pairs.append(pair(P/'derivation-originals/current-editor.application.inactive.json',p,'EXPLICIT_INACTIVE_SCOPE_AND_CURRENT_INPUT_TEMPLATE'))
root_readers=[]
for name in ('application_product_admission.py','application_stage_custody.py','current_mounted_admission.py'):
 before=P/'originals/Tools/PinkhaHostedMiniApps'/name;after=P/'current-a2ui'/name
 assert defs(before.read_bytes())==defs(after.read_bytes())
 pairs.append(pair(before,after,'ROOT_OWNED_A2UI_LITERAL_FOLLOWER_PROVENANCE_ONLY'))
 root_readers.append({'path':'Tools/PinkhaHostedMiniApps/'+name,'before':ref(before),'after':ref(after),
                     'unchangedWholeDefinitions':len(defs(before.read_bytes()))})
deadline_pairs=[pair(P/'pre-input-deadline/run.py',D/'run.py','NEW_CALLER_INPUT_DEADLINE_SUCCESSOR')]
for p in sorted((P/'pre-input-deadline/requests').glob('*.json')):
 deadline_pairs.append(pair(p,D/'requests'/p.name,'EXACT_UNEXECUTED_CALLER_IDENTITY_FOLLOWER'))
deadline_pairs.append(pair(P/'pre-input-deadline/contracts/native-ui-compiler-application-input.inactive.json',
 D/'contracts/native-ui-compiler-application-input.inactive.json','EXACT_UNEXECUTED_CALLER_IDENTITY_FOLLOWER'))
inverse={'schema':'pinkha-current-application-component-whole-source-inverse-v1','runtimeTestsExecuted':0,
 'sourceBase':BASE,'selectedTreeOperations':'20_ADDITIONS_ONLY_NEW_NAMESPACE','legacyModifiedPaths':[],
 'newFiles':[{'path':r['path'],'mode':'100644','after':{k:r[k] for k in ('bytes','sha256')},'gitBlob':r['sha'],
             'inverse':'REMOVE_ONLY_THIS_NEW_LEAF'} for r in selected],
 'derivationPairs':pairs,'inputDeadlineSuccessorPairs':deadline_pairs,
 'testSourceInverse':ref(D/'test-source-lineage.json'),
 'treeObjectCreated':False,'treeInverseExecution':'ROOT_OWNED_NOT_PERFORMED_BY_SOURCE_AUTHOR'}
dump('full-source-inverse.json',inverse)

current_interface=json.loads((P/'callable-interface.current.json').read_bytes())
for row in current_interface['commonControls']:
 assert ident((P/'after'/row['path']).read_bytes())=={k:row[k] for k in ('bytes','sha256','gitBlob')}
requests=[]
for p in sorted((D/'requests').glob('*.json')):
 value=json.loads(p.read_bytes());assert value['ready'] is False and value['rootWindow'] is None
 assert value['appSource']=={'commit':None,'tree':None} and value['allocationEvidence'] is None
 assert value['resources']['maximumOwnedBytes'] is None and value['nativeUIReader'] is None
 for key,pin in value['controlFiles'].items():assert ident((P/'after'/key).read_bytes())==pin
 assert value['productContract']['app']['builderSource']['gitBlob']=='15b0f09c7b9560ee363934d567b88719aac53f49'
 assert value['productContract']['controls']['sourceAdmissions']['application']['gitBlob']=='a95894cc29bf412bdf550217cfc7e29d2d0e8534'
 requests.append({'file':p.relative_to(P).as_posix(),'cohort':value['cohort'],'ready':False,
                  'scope':value['scope'],'allActualProductsAndAllocationsUnbound':True})
assert len(requests)==7
proof={'schema':'pinkha-current-application-components-source-qualification-v1','status':'PASS_SOURCE_INVERSES_RUNTIME_NOT_RUN',
 'sourceBase':BASE,'sourceTestAndSupportBasis':tests['source'],'selectedTreeElements':ref(P/'selected-tree-elements.json'),
 'selectedAdditionCount':20,'modifiedLegacyFiles':0,'registeredWorkflow':False,'directOriginalInputs':31,
 'unchangedFixtureOriginalInputs':15,'unchangedRuntimeDeclarations':runtime_declarations,
 'sourceAST':ast_rows,'currentTestSourceLineage':lineage_checks,'currentSelectedCompilerFiles':required,
 'completeMembership':ident(membership_path.read_bytes()),'all14SelectedFilesInNative64':True,
 'rootA2UIFollowers':root_readers,'wholeDerivationPairCount':len(pairs),
 'wholeDerivationSplices':sum(len(p['operations']) for p in pairs),
 'inputDeadlinePairCount':len(deadline_pairs),'inputDeadlineSplices':sum(len(p['operations']) for p in deadline_pairs),
 'inactiveRequests':requests,'nativeUICompilerInputPurpose':ref(D/'contracts/native-ui-compiler-application-input.inactive.json'),
 'originalOwner73bbWhole':ref(P/'originals/Tools/PinkhaCurrentProductEditor/basis/owned73bb.original.py'),
 'descriptorBinderCe097Whole':ref(P/'originals/Tools/PinkhaCurrentProductEditor/basis/mounted_runner.original.py'),
 'genuineCurrentProducts':None,'genuineCurrentNativeUI':None,'sourceUnitMethodsExecuted':0,
 'componentMethodsExecuted':0,'compilerInvocations':0,'candidateModulesImported':0,
 'capacityStatus':'UNBOUND_ESTIMATES_AND_GENUINE_POST_PRODUCT_ALLOCATION_ORIGINALS_REQUIRED',
 'sourceReceiptRelabeled':False,'oldSameJob9bBuild16AdmissionCalled':False,
 'upstreamReaderPending':'Root may apply final SDK-owned companion-only Appreader pin follower; used Application methods must stay whole.'}
dump('static-proof.json',proof)

inputs={}
for name in ('context.py','source_lineage.py','current_native_ui_materialize.py','test-source-lineage.json'):
 inputs['candidate/'+name]={'source':ref(D/name),'identity':ident((D/name).read_bytes())}
owner=P/'originals/Tools/PinkhaCurrentProductEditor/basis/owned73bb.original.py'
inputs['original/owned73bb.original.py']={'source':ref(owner),'identity':ident(owner.read_bytes())}
for name in lineage['rows']:
 q=P/'current-tests'/name;inputs['current-tests/'+name]={'source':ref(q),'identity':ident(q.read_bytes())}
dump('validation/fixture-inputs.json',{'schema':'pinkha-application-component-pure-fixture-inputs-v1',
 'files':{k:v['identity'] for k,v in inputs.items()}})
test_file=P/'validation/test_application_component_boundaries.py'
cls=next(n for n in ast.parse(test_file.read_bytes()).body if isinstance(n,ast.ClassDef))
methods=[n.name for n in cls.body if isinstance(n,ast.FunctionDef) and n.name.startswith('test_')]
assert len(methods)==6
dump('validation/validation-plan.json',{'schema':'pinkha-application-components-new-six-source-boundaries-v1',
 'ready':False,'status':'NOT_RUN_ROOT_EXECUTION_REVIEW_REQUIRED','testSource':ref(test_file),
 'methods':methods,'fixtureInputMap':ref(P/'validation/fixture-inputs.json'),'stagedInputs':inputs,
 'testRootEnvironment':'PINKHA_APPLICATION_COMPONENT_FIXTURE_ROOT',
 'limits':{'wallSeconds':60,'cpuSeconds':30,'addressSpaceBytes':512*1024**2,
           'singleFileBytes':8*1024**2,'ownedAllowanceBytes':16*1024**2},
 'scope':'Six genuinely new pure source/native-artifact boundary methods only; original suites, editor11/editor5, transport6 and Mini8 not replayed.',
 'externalOwnerRequired':['Authenticate whole source/input bytes before imports','Refuse subprocess/fork/posix_spawn/socket/network audit events',
  'Retain literal stdout/stderr/result and before/after source/stat identities','Record actual ECHILD or available self-child observation truthfully',
  'No Darwin/Swift/simulator/native/App compilation or product/transport command','All tiny fixtures under exclusive owned root/temporary'],
 'executionByAuthor':False,'productAcceptanceClaimed':False})
print(json.dumps({'newFiles':len(selected),'sourcePairs':len(pairs),'splices':sum(len(x['operations']) for x in pairs),
 'deadlinePairs':len(deadline_pairs),'deadlineSplices':sum(len(x['operations']) for x in deadline_pairs),
 'testSourcePairs':len(lineage_checks),'testSourceSplices':25,'preservedSelectedMethods':12,
 'runtimeDeclarations':len(runtime_declarations),'newPureMethodsProposed':6,'testsExecuted':0}))
