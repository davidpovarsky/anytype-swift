#!/usr/bin/env python3
"""Finite source-only derivation. Never import a candidate or run an acceptance."""
import ast, copy, hashlib, json, pathlib
P=pathlib.Path(__file__).resolve().parent
O=P/'originals'
D=P/'after/Tools/PinkhaDualEngineRuntime/hosted_application_components'
D.mkdir(parents=True,exist_ok=True)
def read(p): return (O/p).read_text()
def write(p,s):
 q=D/p;q.parent.mkdir(parents=True,exist_ok=True);q.write_text(s)
def identity(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def declaration(raw,name):
 t=ast.parse(raw);n=next(n for n in t.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name==name)
 return ''.join(raw.splitlines(True)[min([n.lineno,*[d.lineno for d in n.decorator_list]])-1:n.end_lineno])
def literal(node,known):
 if isinstance(node,ast.Name):return known[node.id]
 if isinstance(node,ast.Subscript):return literal(node.value,known)[literal(node.slice,known)]
 if isinstance(node,(ast.Tuple,ast.List)):return [literal(x,known) for x in node.elts]
 if isinstance(node,ast.Dict):return {literal(k,known):literal(v,known) for k,v in zip(node.keys,node.values)}
 return ast.literal_eval(node)
core='Tools/PinkhaDualEngineRuntime/'
unused_binders={core+r+'/profile_binding.py' for r in (
 'hosted_attachment_components','hosted_hanlin_uikit23','hosted_inspector14')}
all_originals={p.relative_to(O).as_posix():identity(p.read_bytes()) for p in O.rglob('*') if p.is_file()}
direct={core+'hosted_core13/originals.py',core+'hosted_core13/original_sources.json',
 core+'hosted_core24/profile.json',core+'hosted_core24/profile_binding.py'}
direct.update('Tools/CurrentAppleValidation/combined_heart_semantics/wave2/'+n for n in (
 'native-renderer-hosted/native_core_hosted_profile.py','native-renderer-hosted/combined_host_acceptance_app15.py',
 'rtl-current-editor-profile/rtl_hosted_profile.py'))
direct.update('Tools/PinkhaCurrentProductEditor/basis/'+n for n in (
 'mounted_runner.original.py','owned73bb.original.py','runtime_identity.original.py'))
direct.update(core+n+'/run.py' for n in ('hosted_core13','hosted_core24','hosted_property_cache_bin',
 'hosted_attachment_components','hosted_hanlin_uikit23','hosted_inspector14'))
direct.update(core+n+'/'+leaf for n in ('hosted_app_product_delta10','hosted_attachment_components',
 'hosted_hanlin_uikit23','hosted_inspector14') for leaf in ('profile.py','profile.json','source-inverse.json'))
direct.update('Tools/PinkhaHostedMiniApps/'+n for n in (
 'application_product_admission.py','application_stage_custody.py','current_mounted_admission.py'))
assert direct <= all_originals.keys()
sources={name:all_originals[name] for name in sorted(direct)}
for name in ('application_product_admission.py','application_stage_custody.py','current_mounted_admission.py'):
 sources['Tools/PinkhaHostedMiniApps/'+name]=identity((P/'current-a2ui'/name).read_bytes())
spec={'schema':'pinkha-application-component-original-sources-v1','ready':False,'sources':sources,
 'legacyPathsModified':False,'currentProductRefs':None,'profiles':{},
 'unusedLegacyBindersNotExecuted':sorted(unused_binders),
 'derivationOriginalsNotImported':{k:v for k,v in all_originals.items() if k not in direct},
 'fixtureOriginalSources':json.loads(read(core+'hosted_core13/original_sources.json'))['files'],
 'fixtureSourceAuthority':'Unchanged Core22 Originals constructor and unchanged() authenticate all15 whole bodies at the actual App fixture checkout; no historical receipt admission is called.',
 'inputPurposes':{'native-ui-compiler-input':{'lanes':[],'laneScope':{},'methods':0,'cases':0,
 'purpose':'WHOLE_CURRENT_APPLICATION_INPUTS_ONLY_NO_COMPONENT_OR_NATIVE_UI_RUNTIME'}},
 'executingControls':[core+'hosted_application_components/'+n for n in (
 'context.py','application_admission.py','compiler_witness.py','profile_binding.py','execution.py',
 'materialize.py','current_native_ui_materialize.py','run.py','source_lineage.py','test-source-lineage.json','original_sources.json')]}
groups=[('core13','hosted_core13',None),('core24','hosted_core24','hosted_core24'),
 ('property-cache','hosted_property_cache_bin','hosted_app_product_delta10'),
 ('attachment','hosted_attachment_components','hosted_attachment_components'),
 ('hanlin','hosted_hanlin_uikit23','hosted_hanlin_uikit23'),
 ('inspector','hosted_inspector14','hosted_inspector14')]
for name,route,profile in groups:
 raw=read(core+route+'/run.py');t=ast.parse(raw)
 if name=='core13':
  assigned={n.targets[0].id:ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('LANES','LANE_SCOPE')}
 else:
  b=ast.parse(read(core+route+'/profile_binding.py'))
  assigned={}
  for n in b.body:
   if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('LANES','LANE_SCOPE'):
    assigned[n.targets[0].id]=literal(n.value,assigned)
 lanes=list(assigned['LANES']);scope={k:list(v) for k,v in assigned['LANE_SCOPE'].items()}
 row={'originalRoute':core+route+'/run.py','profileDirectory':core+profile if profile else None,
      'lanes':lanes,'laneScope':scope,'methods':sum(x[0] for x in scope.values()),'cases':sum(x[1] for x in scope.values()),
      'currentNativeUIRequired':name!='core13','originalTargets':assigned.get('ORIGINAL_TARGETS',{}),
      'selectedTarget':'AnytypeTests','deviceFamily':'ipad','appLanguage':'en','appearance':'light',
      'runtimeMethods':['CommandAdmission','retain_receipt','select_runtime','verify_created_device','execute_lane','lane_summary','include_lane_cleanup'],
      'originalRuntimeDeclarations':{n:identity(declaration(raw,n).encode()) for n in ['CommandAdmission','retain_receipt','select_runtime','verify_created_device','execute_lane','lane_summary','include_lane_cleanup']}}
 statuses=[n.value for n in ast.walk(ast.parse(declaration(raw,'execute_lane'))) if isinstance(n,ast.Constant)
           and isinstance(n.value,str) and n.value.startswith('PASS_ORIGINAL_')]
 assert len(statuses)==1
 row['laneSuccessStatus']=statuses[0]
 if profile:
  doc=json.loads(read(core+profile+'/profile.json'));row['originalProfile']=doc
  if 'lanes' in doc:
   row['originalTargets']={k:doc['sources'][v['source']]['originalTarget'] for k,v in doc['lanes'].items()}
  else:row['originalTargets']={k:'AnytypeTests' if k=='rtl-hosted' else 'PinkhaAnyUITests' for k in lanes}
 if name in ('core13','core24'):
  required={}
  for source in ('Tools/CurrentAppleValidation/combined_heart_semantics/wave2/native-renderer-hosted/native_core_hosted_profile.py',
                 'Tools/CurrentAppleValidation/combined_heart_semantics/wave2/rtl-current-editor-profile/rtl_hosted_profile.py'):
   ts=ast.parse(read(source)); suites=next(n.value for n in ts.body if isinstance(n,ast.Assign)
      and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='SUITES')
   for value in suites.values:
    part={ast.literal_eval(k):v for k,v in zip(value.keys,value.values)}
    required[ast.literal_eval(part['source_path'])]=ast.literal_eval(part['source_sha256'])
  renderer=json.loads(read(core+'hosted_core24/profile.json'))
  required[renderer['sourcePath']]=renderer['source']['sha256']
 else:
  required={r['path']:r['sha256'] for r in row['originalProfile']['sources'].values()}
 row['requiredTestSources']=required
 spec['profiles'][name]=row
lineage_path=D/'test-source-lineage.json'
if lineage_path.exists():
 lineage=json.loads(lineage_path.read_bytes())
 spec['testSourceLineage']=identity(lineage_path.read_bytes())
 for group in spec['profiles'].values():
  for name,old in list(group['requiredTestSources'].items()):
   if name in lineage['rows']:
    proof=lineage['rows'][name];assert proof['before']['sha256']==old
    group['requiredTestSources'][name]=proof['after']['sha256']
write('original_sources.json',json.dumps(spec,indent=2,sort_keys=True)+'\n')
# Preserve all archive/header/type/case/CRC and unique physical custody checks.
material=read('Tools/PinkhaCurrentProductEditor/hosted_editor_inputs.py')
material=material.replace('from hosted_editor_context import (','from context import (',1)
material=material.replace('"pinkha-current-editor-matrix-product-input-v1"','"pinkha-current-application-component-product-input-v1"',1)
material=material.replace('Only the reviewed current editor contract may be materially bound','Only the reviewed current Application component contract may be materially bound',1)
material=material.replace('"pinkha-current-product-editor-original-materialization-v1"','"pinkha-current-application-component-materialization-v1"',1)
write('materialize.py',material)
print(json.dumps({'status':'SOURCE_DERIVED_NOT_IMPORTED','profiles':{k:[v['methods'],v['cases']] for k,v in spec['profiles'].items()},'originalFiles':len(sources)}))
