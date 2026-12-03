#!/usr/bin/env python3
"""Assemble exact source-only consumer handoff; no candidate import or execution."""
from pathlib import Path
import ast,copy,hashlib,json

ROOT=Path(__file__).resolve().parent
PACKET=ROOT/'packet'
PREFIX='docs/pinkha-wave3/20261130-current-application-consumer-xcode272'
COMMON='Tools/PinkhaDualEngineRuntime/hosted_application_components/'
NATIVE='Tools/PinkhaHostedNativeUI/'
PUBLISHED_SHARED={
 'after/Tools/PinkhaHostedMiniApps/application_stage_custody.py':'db690e00c67ff5a4275223c3de84f25710710cfd',
 'after/Tools/PinkhaHostedMiniApps/application_product_admission.py':'9612e8076847075914d1ba6332e3f8afff5680b0',
 'after/Tools/PinkhaHostedMiniApps/current_mounted_admission.py':'03b9791b7cd4337189ffbd42b080454a57554e5a',
 'shared-reader-whole-inverse.json':'cdbf0d16e964df81c64a4b046aedcb0bca9162f8',
 'shared-reader-source-proof.json':'38d0e8556a548ee0acbcaca0bbf09fd95db1037b',
 'application-only-native-and-generated-branch.txt':'55d3502b8123edc468e6fa32d05e131295dd6416',
 'derive_shared.py':'40b16a50c587c7adbd95830f7e2411d4c9c05d17',
}
def ident(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
         'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def encode(value):return (json.dumps(value,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
def write(name,data):
 p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():assert p.read_bytes()==data,name
 else:p.write_bytes(data)
def ast_value(path,name):
 nodes=ast.parse(path.read_bytes()).body
 return next(ast.literal_eval(n.value) for n in nodes if isinstance(n,ast.Assign) and
             any(isinstance(t,ast.Name) and t.id==name for t in n.targets))

layers=[json.loads((ROOT/name).read_bytes()) for name in ('shared-reader-whole-inverse.json','consumer-whole-inverse.json')]
pairs=[p for layer in layers for p in layer['pairs']]
assert len({p['path'] for p in pairs})==len(pairs)==23
for pair in pairs:
 assert ident((ROOT/'before'/pair['path']).read_bytes())==pair['before']
 assert ident((ROOT/'after'/pair['path']).read_bytes())==pair['after']
 current=(ROOT/'before'/pair['path']).read_bytes()
 for op in pair['operations']:
  old,new=op['before'].encode(),op['after'].encode();at=op['offset']
  assert current[at:at+len(old)]==old
  current=current[:at]+new+current[at+len(old):]
 assert current==(ROOT/'after'/pair['path']).read_bytes()
 for op in reversed(pair['operations']):
  old,new=op['before'].encode(),op['after'].encode();at=op['offset']
  assert current[at:at+len(new)]==new
  current=current[:at]+old+current[at+len(new):]
 assert current==(ROOT/'before'/pair['path']).read_bytes()

typed=[]
def changes(before,after,path=()):
 if isinstance(before,dict) and isinstance(after,dict):
  result=[]
  for key in sorted(set(before)|set(after)):
   if key not in before:result.append({'op':'add','path':list(path+(key,)),'after':after[key]})
   elif key not in after:result.append({'op':'remove','path':list(path+(key,)),'before':before[key]})
   else:result+=changes(before[key],after[key],path+(key,))
  return result
 if before!=after:return [{'op':'replace','path':list(path),'before':before,'after':after}]
 return []
def apply(data,ops,reverse=False):
 data=copy.deepcopy(data)
 for row in (list(reversed(ops)) if reverse else ops):
  parent=data
  for key in row['path'][:-1]:parent=parent[key]
  key=row['path'][-1];op=row['op']
  if reverse:op={'add':'remove','remove':'add','replace':'replace'}[op]
  old='after' if reverse else 'before';new='before' if reverse else 'after'
  if op=='remove':assert parent[key]==row[old];del parent[key]
  elif op=='add':assert key not in parent;parent[key]=copy.deepcopy(row[new])
  else:assert parent[key]==row[old];parent[key]=copy.deepcopy(row[new])
 return data
for pair in pairs:
 if not pair['path'].endswith('.json'):continue
 before=json.loads((ROOT/'before'/pair['path']).read_bytes());after=json.loads((ROOT/'after'/pair['path']).read_bytes())
 ops=changes(before,after);assert apply(before,ops)==after and apply(after,ops,True)==before
 typed.append({'path':pair['path'],'operations':ops,'wholeSemanticForwardReverse':True})
write('typed-data-operations.json',encode({'schema':'exact-typed-data-forward-inverse-v1','files':typed}))

after=ROOT/'after';before=ROOT/'before'
def effective(path):return after/path if (after/path).exists() else before/path
manifest=json.loads(effective(COMMON+'original_sources.json').read_bytes())
toolchain=ast_value(effective(COMMON+'context.py'),'APPLICATION_TOOLCHAIN')
source_rows=manifest['sources']
for path,pin in source_rows.items():
 if (after/path).exists():assert ident((after/path).read_bytes())==pin
assert ast_value(effective(COMMON+'context.py'),'MANIFEST_SHA')==ident(effective(COMMON+'original_sources.json').read_bytes())['sha256']
app_controls=ast_value(effective(COMMON+'context.py'),'APPLICATION_CONTROLS')
for path,pin in app_controls.items():assert ident(effective(path).read_bytes())==pin
native_pins=ast_value(effective('Tools/PinkhaDualEngineRuntime/hosted_native23/current_application_receipts.py'),'COMPILER_PINS')
for path,pin in native_pins.items():assert ident(effective(path).read_bytes())==pin
assert ast_value(effective(NATIVE+'native_ui_build.py'),'CONTRACT_SHA256')==ident(effective(NATIVE+'native_ui_build_contract.json').read_bytes())['sha256']
query_requests=[]
for pair in pairs:
 name=pair['path']
 if '/requests/' not in name:continue
 data=json.loads(effective(name).read_bytes());original=json.loads((before/name).read_bytes())
 assert data['ready'] is False and data['toolchain']==toolchain
 assert data['rootWindow']==original['rootWindow'] and data['appSource']==original['appSource']
 for field in ('allocationEvidence','inputs','runtime'):
  assert data[field]==original[field],(name,field)
 assert data['productContract']['ready'] is False and data['productContract']['app']['receipt'] is None
 assert data['productContract']['app']['source']==original['productContract']['app']['source']
 assert data['productContract']['app']['moduleTrees'] is None
 assert data['applicationControlFiles']==app_controls
 for field in ('controlFiles','commonControlFiles'):
  for path,pin in data.get(field,{}).items():assert ident(effective(path).read_bytes())==pin,(name,path)
 if name.startswith(NATIVE):
  assert data['compilerPlan']['contractSHA256']==ident(effective(NATIVE+'native_ui_build_contract.json').read_bytes())['sha256']
  assert {k:data['workflow'][k] for k in ('bytes','sha256','gitBlob')}==ident(effective(NATIVE+'workflow.proposal.yml').read_bytes())
 query_requests.append(name)

# Reuse scopes are declaration equality, never a new test result.
def declarations(path):
 text=path.read_text();lines=text.splitlines(keepends=True);result={}
 for n in ast.walk(ast.parse(text)):
  if isinstance(n,(ast.FunctionDef,ast.ClassDef)):
   result[(n.name,n.lineno)]=''.join(lines[n.lineno-1:n.end_lineno])
 return result
def named(path,name):
 values=[text for (n,_),text in declarations(path).items() if n==name];assert len(values)==1
 return values[0]
owner_reuse={}
for path,names in {
 COMMON+'execution.py':['HostedBudget','__init__','run'],
 NATIVE+'native_ui_context.py':['Queries','Budget'],
 NATIVE+'native_ui_build.py':['PhaseCustody','build','pack_products','compiler_proof','descriptor_proof','original_argv'],
 'Tools/PinkhaDualEngineRuntime/hosted_native23/current_application_receipts.py':['original_query','source_join','products_join','admit_current_native_ui']}.items():
 # __init__ is nested in several original classes; the full original unchanged
 # HostedBudget and the explicit run method are the useful finite witness.
 names=[n for n in names if n!='__init__']
 for name in names:
  assert named(before/path,name)==named(effective(path),name),(path,name)
 owner_reuse[path]=names
cross={'schema':'pinkha-272-current-control-join-v1','status':'PASS_SOURCE_ONLY',
 'changedPaths':len(pairs),'wholeByteOperations':sum(len(p['operations']) for p in pairs),
 'typedOperations':sum(len(x['operations']) for x in typed),'allRequestSourcePinsMatchWholeBodies':True,
 'allRequestsInactiveAndActualInputsUnchanged':query_requests,'toolchain':toolchain,
 'originalOwnersAndCompilerBodiesWhole':owner_reuse,
 'oldNativeUI3TestHandoffGit':'cf60ef3a3d9abdcdb1c5a995a51dd28a3f596e1b',
 'oldNativeUI3ActualScope':'Only its actually exercised unchanged packing/escape/mode/allocation definitions; no new toolchain-admission coverage.',
 'newToolchainObserversAndPureReaderExecution':'NOT_RUN',
 'currentRuntimeVersion':'27.0','currentCompilerVersion':'27.2/27B52/Swift6.4.2',
 'currentSDKVersion':'Must be the actual original App and fresh consumer observation; no invented fixed SDK version.',
 'xcodeAppAliasRequired':False,'native23LegacyXcodeAppLayer':'Separate explicit one-literal source successor still being completed.',
 'noCompilerOrTestsExecuted':True}
write('cross-control-source-join.json',encode(cross))
notes={
 'schema':'pinkha-current-application272-review-notes-v1','status':'INACTIVE_SOURCE_ONLY',
 'operationalBase':'f7ce4474e94c9afe9456c5a51f64f03d7347f6d5',
 'rootPublishedFullAppAndUI02':'202d977d536f23aa90cf691c530ec26b510570cd',
 'scope':['Separate genuine27.2 compiler identity from literal historical27.0 generated-source provenance.',
          'Admit all ten original App toolchain queries; current Common and NativeUI each add six finite identity queries within existing unchanged owner limits.',
          'Keep runtime iOS27.0 as a separately observed runtime; actual SDK version/build/path must equal the App producer.',
          'Follow the single Root-adopted UI02 writing-policy fixture row; keep the original six-pin history, both test sources and all28 declarations literal.',
          'Keep all runtime/product/allocation inputs null and every consumer request inactive.'],
 'unchanged':['Original generator/typecheck/native receipts and selected/protected source rows.',
              'Legacy packages-v1 dynamic compiler equality and legacy input-reader hash.',
              'Original Commands/run/cleanup/resource/deadline and NativeUI1200s/4jobs/2GiB+512MiB+512MiB predicates.',
              'NativeUI receipt, archive and complete-product shapes; only current toolchain evidence expands explicitly.',
              'No hosted workflow is registered and no request is activated by this packet.'],
 'newCompilerProofSemantics':'The literal App observation field compilerInvocations=0 describes source-compilation invocations in the identity phase; swiftc --version is independently retained as an identity query, not a source compile.',
 'newGeneratedAdmissionStatus':'The original source-admission record remains IDENTITY_OBSERVED_FULL_APP_COMPILATION_PENDING; only the later genuine complete App receipt establishes that new compiler build.',
 'remaining':['Root selected successful fullApp3 artifacts and complete allocated-byte evidence are prerequisites, currently absent.',
              'Editor27.2/UI02 followers are Mini-owned and separate.',
              'Native23 new current runtime adapter is being completed separately; this packet does not execute it.',
              'Bookmark combined-App runtime remains explicitly rejected.'],
 'provisionalRetained':'provisional-toolchain-only preserves the unexecuted first source derivation before the actual UI02 fixture overlap was incorporated; no runtime refusal or accepted output is claimed.'}
write('review-notes.json',encode(notes))

files=[]
for pair in pairs:
 for prefix in ('before/','after/'):files.append(prefix+pair['path'])
files += ['derive_shared.py','derive_consumers.py','seal_packet.py','shared-reader-whole-inverse.json',
 'shared-reader-source-proof.json','consumer-whole-inverse.json','consumer-source-proof.json','typed-data-operations.json',
 'cross-control-source-join.json','review-notes.json','application-only-native-and-generated-branch.txt',
 'primary-index.json','template-primary-index.json','evidence/ui02-seven-primary-rows.original.json',
 'evidence/writing-policy.before.original.swift','evidence/writing-policy.current.original.swift']
PACKET.mkdir(exist_ok=True)
rows=[]
for name in files:
 raw=(ROOT/name).read_bytes();pin=ident(raw);target=PACKET/name;target.parent.mkdir(parents=True,exist_ok=True)
 if target.exists():assert target.read_bytes()==raw
 else:target.write_bytes(raw)
 rows.append({'path':name,**pin,'mode':'100644','publicationPath':PREFIX+'/'+name,
              'primaryWholeBeforeimage':name.startswith('before/'),
              'alreadyPrimaryReadback':name in PUBLISHED_SHARED})
index={'schema':'pinkha-whole-source-publication-index-v1','repository':'davidpovarsky/anytype-swift',
       'publicationPrefix':PREFIX,'files':rows,'fileCount':len(rows),'totalBytes':sum(x['bytes'] for x in rows)}
write('packet/INDEX.json',encode(index))
handoff={'schema':'pinkha-current-application-consumer272-handoff-v1','status':'INACTIVE_SOURCE_ONLY',
 'index':ident((PACKET/'INDEX.json').read_bytes()),'publicationPrefix':PREFIX,
 'operationalPaths':[{'path':p['path'],'mode':'100644','before':p['before'],'after':p['after']} for p in pairs],
 'sourceProof':ident((ROOT/'cross-control-source-join.json').read_bytes()),
 'fullApplicationSourceDependency':{'handoffGitBlob':'5f2a4d59e12707a8da78b26540098eaf8f00f78a',
     'callerGitBlob':'6dfcc96ff0ceeb2650a96f664fd60695f04e81c9','generationReaderGitBlob':'ff2a763cb5380af894a8e3543e4a09522388c17e'},
 'toolchain':toolchain,'runtime':'iOS27.0 independently observed',
 'execution':{'sourceOnly':True,'testsExecuted':0,'compilersExecuted':0,'generatorsExecuted':0,'artifactsDownloaded':0,
              'refsChanged':0,'workflowRegistered':False,'requestActivated':False},
 'rootOnlyNextAction':'Review whole sources/inverses; source-publish if accepted. Bind genuine successful App/NativeUI products, source and actual capacity only after separate qualification.',
 'separatePending':'Editor-specific followers are Mini-owned; current Native23 runtime adapter remains separate and inactive.'}
write('packet/HANDOFF.json',encode(handoff))
print(json.dumps({'index':ident((PACKET/'INDEX.json').read_bytes()),'handoff':ident((PACKET/'HANDOFF.json').read_bytes()),
                  'fileCount':len(rows),'totalBytes':index['totalBytes'],'operationalPaths':len(pairs),
                  'wholeByteOperations':cross['wholeByteOperations'],'typedOperations':cross['typedOperations']},indent=2))
