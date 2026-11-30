"""Reproducible provisional source derivation and literal inverse; no candidate import."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'after/Tools/PinkhaHostedNativeUI'
def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def create(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('wb') as f:f.write(raw)
def data(path, value):create(path,(json.dumps(value,indent=2,sort_keys=True)+'\n').encode())

original_contract=(ROOT/'basis/native23_build_contract.original.json').read_bytes()
old=json.loads(original_contract)
rows=json.loads((ROOT/'basis/current-source-rows.json').read_bytes())
current={row['path']:row for row in rows}
historical={row['path']:row for row in json.loads((ROOT/'basis/historical-two-pins.json').read_bytes())}
historical.update({
 'Modules/PinkhaAnyUI/Package.swift':{'bytes':2328,'gitBlob':'d45cd6ba0b21a92266942220e50f0d7c40d8b9f7'},
 'Modules/PinkhaAnyUI/Sources/PinkhaAnyUI/AnyNativeDocumentView.swift':{'bytes':36414,'gitBlob':'44418e9710c16412d3dced2e8ce53ae94eb264cc'},
 'Modules/PinkhaAnyUI/Sources/PinkhaAnyUI/AnyNativeEditor.swift':{'bytes':61405,'gitBlob':'45144274ff51800b21d608d2a2df8f1db8b11477'},
 'NativeApp/UITests/NativeLaunchTests.swift':{'bytes':295880,'gitBlob':'83fd25121f27f789dcce4cde088dd29e3df738a2'}})
changed=[]
value=copy.deepcopy(old)
for name,digest in old['sourcePathPins'].items():
    row=current[name]
    if row['sha256']!=digest:
        changed.append({'path':name,'before':{'bytes':historical[name]['bytes'],'gitBlob':historical[name]['gitBlob'],
            'sha256':digest},'after':{key:row[key] for key in ('bytes','gitBlob','sha256')}})
    value['sourcePathPins'][name]=row['sha256']
assert len(changed)==6
launch='NativeApp/UITests/NativeLaunchTests.swift'
value['swiftSources'][launch]={key:current[launch][key] for key in ('bytes','sha256')}
value['declaredOriginalLaunchMethods'].append('testNativeBookmarkCancelCreateEditOpenAndColdReopen')
value['schema']='pinkha-current-application-native-ui-compiler-contract-v1'
value['scope']='CURRENT_ORIGINAL_UI_RUNNER_COMPILATION_ONLY_NOT_RUNTIME_ADMISSION'
value['originalCompilerContract']={'repository':'davidpovarsky/anytype-swift',
 'repositoryPath':'Tools/PinkhaDualEngineRuntime/hosted_shared_build/native23_build_contract.json',**pin(original_contract)}
value['sourceCompatibilitySuccessor']={
 'status':'SOURCE_ONLY_CURRENT_TWO_SOURCE28_DECLARATION_COMPILER_NO_RUNTIME',
 'sourceCommit':'5781d0ae82b8953e473072330048c8483c32de0f',
 'sourceTree':'f70a69d423fbd73f512b275e52b31a0e874026ad',
 'sixChangedOriginalPins':changed,'unchangedHistoricalPins':22,
 'previousCompatibility':old['sourceCompatibilitySuccessor'],
 'originalNativeLaunch26CompletePrefix':old['swiftSources'][launch],
 'currentNativeLaunch27Whole':value['swiftSources'][launch],
 'oldLaunchMethodsRetainedWhole':26,'historyMethodsUnchangedWhole':1,
 'compiledDeclarations':28,'actualCompiledMethodsEnumerated':False,
 'bookmarkRuntime':{'status':'NOT_ADMITTED_FOR_COMBINED_APPLICATION',
  'reason':'Existing W2 hook is standalone DEBUG-only; original method refuses combined-host mode.',
  'sourceHandoffGitBlob':'d14c7b79c9b38551cbc79f10397e75c33711934a',
  'sourceReadmeGitBlob':'9bbaba28c3e1ec811d6a031df7afa7054ff11cd8'},
 'currentOriginalApplicationProductRequired':True,'legacySharedBuildReceiptTranslated':False}
value['sourceReview']={'historical':old['sourceReview'],
 'currentStatus':'INACTIVE_SOURCE_PROPOSAL_NO_COMPILATION',
 'physicalCurrentSourceWitnesses':[{key:row[key] for key in ('path','bytes','sha256','gitBlob')} for row in rows]}
new_contract=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
create(OUT/'native_ui_build_contract.json',new_contract)

original=(ROOT/'basis/native23_build.original.py').read_text()
replacement=(ROOT/'compiler_replacements.py').read_text()
nodes={n.name:ast.get_source_segment(replacement,n) for n in ast.parse(replacement).body if isinstance(n,ast.FunctionDef)}
operations=[]
body=original
def replace(old,new,kind):
    global body
    assert old and body.count(old)==1,(kind,body.count(old))
    at=body.index(old);body=body[:at]+new+body[at+len(old):]
    operations.append({'kind':kind,'at':at,'before':old,'after':new})
old_doc=ast.get_source_segment(original,ast.parse(original).body[0])
replace(old_doc,'"""Compile only the current two-source Native UI runner from original Application products.\n\nThe genuine Application receipt, complete products and resolved source remain\nseparate inputs. Original Native23 projection, argv, ownership and compiler\nwitness functions are reused; no historical App/build16 receipt is synthesized.\n"""','module-description')
replace('import sys\nimport time\n','import sys\nimport time\nimport signal\nimport stat\nimport tarfile\nimport native_ui_context as N\n','new-explicit-standard-library-and-context-imports')
replace('PREFIX = "Tools/PinkhaDualEngineRuntime/hosted_shared_build/"','PREFIX = "Tools/PinkhaHostedNativeUI/"','new-namespace')
replace('CONTRACT_NAME = "native23_build_contract.json"','CONTRACT_NAME = "native_ui_build_contract.json"','current-contract-name')
replace('CONTRACT_SHA256 = "'+old['originalCompilerContract']['sha256']+'"' if 'originalCompilerContract' in old else
        'CONTRACT_SHA256 = "dc228b291736fa472c852232e09e79e27a70720ff235a762512ba4337b7d77e0"',
        'CONTRACT_SHA256 = "'+pin(new_contract)['sha256']+'"','current-contract-whole-digest')
old_nodes={n.name:ast.get_source_segment(original,n) for n in ast.parse(original).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
for name in ('contract','declared_plan','preflight','supervisor','build'):
    replace(old_nodes[name],nodes[name],'explicit-current-application-'+name)
replace(old_nodes['original_product_inventory'],nodes['application_products'],'genuine-current-product-inventory-no-build16-translation')
replace(old_nodes['parent_receipts'],nodes['application_originals'],'literal-current-application-origin-fields')
replace(nodes['build'],nodes['retain_source_inputs']+'\n\n\n'+nodes['pack_products']+'\n\n\n'+nodes['build'],
        'retained-source-and-one-family-archive')
ast.parse(body)
create(OUT/'native_ui_build.py',body.encode())
restored=body
for op in reversed(operations):
    assert restored[op['at']:op['at']+len(op['after'])]==op['after']
    restored=restored[:op['at']]+op['before']+restored[op['at']+len(op['after']):]
assert restored==original
new_nodes={n.name:ast.get_source_segment(body,n) for n in ast.parse(body).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
unchanged={name:pin(text.encode()) for name,text in old_nodes.items() if name in new_nodes and new_nodes[name]==text}
assert set(unchanged)=={'require','sha','regular','ref','write','error','source_rows','original_module','original_functions',
 'projected_source','original_argv','PhaseCustody','compiler_proof','descriptor_proof','finish_record'}
data(ROOT/'proof/compiler-full-inverse.json',{'schema':'whole-source-literal-inverse-v1',
 'before':pin(original.encode()),'after':pin(body.encode()),'operations':operations,
 'wholeForwardAndReverse':'PASS','unchangedDeclarations':unchanged})
data(ROOT/'proof/contract-full-inverse.json',{'schema':'whole-data-inverse-v1','before':pin(original_contract),
 'after':pin(new_contract),'beforeText':original_contract.decode(),'afterText':new_contract.decode(),
 'sixExactChangedSourceRows':changed,'resourcePolicyUnchanged':value['resourcePolicy']==old['resourcePolicy']})
data(ROOT/'proof/source-compatibility.json',{'schema':'current-native-ui-source-compatibility-v1',
 'status':'PASS_SOURCE_DERIVATION_NOT_EXECUTION','sourceRows':rows,'changedHistoricalPins':changed,
 'unchangedHistoricalPins':22,'unchangedCompilerDeclarations':unchanged,
 'originalResourcePolicy':old['resourcePolicy'],'currentResourcePolicy':value['resourcePolicy'],
 'nativeLaunchPrefix':{'before':old['swiftSources'][launch],'after':value['swiftSources'][launch],
 'old26MethodsUnchanged':True,'oneAddedMethod':'testNativeBookmarkCancelCreateEditOpenAndColdReopen'},
 'compiledDeclarationCount':28,'testsExecuted':0,'runtimeAdmission':False})
print(json.dumps({'status':'PASS_SOURCE_DERIVATION_ONLY','compiler':pin(body.encode()),'contract':pin(new_contract),
 'operations':len(operations),'unchangedDeclarations':len(unchanged),'changedPins':len(changed)}))
