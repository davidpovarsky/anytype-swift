"""Create the explicit inactive Native23 source successor; never import it."""
from pathlib import Path
import ast, copy, hashlib, json

W=Path('/workspace/scratch/ae335eba85e3')
OLD=W/'apple_release/current-application-native23-prepared1'
ROOT=W/'apple_release/current-application-native23-272-prepared1'
FOLLOW=W/'apple_release/current-application-toolchain272-prepared1'
PREFIX='Tools/PinkhaDualEngineRuntime/hosted_application_native23'
COMMON='Tools/PinkhaDualEngineRuntime/hosted_application_components'
NATIVE='Tools/PinkhaHostedNativeUI'
AFTER=ROOT/'after'/PREFIX

def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
         'gitBlob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def enc(v):return (json.dumps(v,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
def put(path,raw):
 if isinstance(raw,str):raw=raw.encode()
 path.parent.mkdir(parents=True,exist_ok=True)
 if path.exists():assert path.read_bytes()==raw,path
 else:path.write_bytes(raw)
 return pin(raw)
def effective(path):
 for where in ('after','before'):
  p=FOLLOW/where/path
  if p.is_file():return p.read_bytes()
 p=W/'miniapps_otzaria/shared-application-adapter-prepared1/after'/path
 if p.is_file():return p.read_bytes()
 raise ValueError(path)
def value(text,name):
 n=next(n for n in ast.parse(text).body if isinstance(n,ast.Assign)
        and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))
 class NumericOperands(ast.NodeTransformer):
  def visit_Name(self,node):
   assert node.id in ('MIB','GIB')
   return ast.Constant(1024**(2 if node.id=='MIB' else 3))
  def visit_BinOp(self,node):
   node=self.generic_visit(node)
   assert isinstance(node.op,ast.Mult) and isinstance(node.left,ast.Constant) and isinstance(node.right,ast.Constant)
   assert type(node.left.value) is int and type(node.right.value) is int
   return ast.Constant(node.left.value*node.right.value)
 return ast.literal_eval(NumericOperands().visit(copy.deepcopy(n.value)))
def declaration(text,name):
 n=next(n for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name==name)
 return ast.get_source_segment(text,n)
def edit(text,old,new,label,ops):
 assert old!=new and text.count(old)==1,(label,text.count(old))
 at=len(text[:text.index(old)].encode())
 output=text.replace(old,new,1)
 ops.append({'label':label,'offset':at,'before':old,'after':new})
 return output
def const(text,name,new,ops):
 node=next(n for n in ast.parse(text).body if isinstance(n,ast.Assign)
           and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))
 before=ast.get_source_segment(text,node);after=name+' = '+repr(new)
 if before==after:return text
 return edit(text,before,after,'exact-'+name,ops)
def pair(path,before,after,ops):
 forward=before
 for op in ops:
  a,b=op['before'].encode(),op['after'].encode();off=op['offset']
  assert forward[off:off+len(a)]==a
  forward=forward[:off]+b+forward[off+len(a):]
 assert forward==after
 for op in reversed(ops):
  a,b=op['before'].encode(),op['after'].encode();off=op['offset']
  assert forward[off:off+len(b)]==b
  forward=forward[:off]+a+forward[off+len(b):]
 assert forward==before
 return {'path':path,'before':pin(before),'after':pin(after),'operations':ops}

current_request=json.loads(effective(NATIVE+'/requests/current-native-ui.json'))
toolchain=current_request['toolchain']
compiler_contract=json.loads(effective(NATIVE+'/native_ui_build_contract.json'))
for path in ('control.py','runtime_inverse.json','source_witnesses.json','native23_context.py','application_bridge.py','run.py'):
 put(ROOT/'basis/provisional27'/path,(OLD/'after'/PREFIX/path).read_bytes())
for path in ('run_prebuilt_native_ui16.original.py','runtime_inverse.json','source_witnesses.json'):
 put(ROOT/'basis/historical'/path,(OLD/'basis'/path).read_bytes())
put(ROOT/'basis/current-compiler-contract.original.json',effective(NATIVE+'/native_ui_build_contract.json'))

pairs=[]
# The full old runtime remains the authority. Exactly one new environment literal
# is added after the reviewed current-product seams; the complete inverse stays.
runtime_before=(OLD/'derived/run_current_application_native23.py').read_text()
runtime_ops=[]
runtime=edit(runtime_before,'DEVELOPER_DIR="/Applications/Xcode.app/Contents/Developer"',
 'DEVELOPER_DIR="/Applications/Xcode_27.2.app/Contents/Developer"','explicit-selected-27.2-run-environment',runtime_ops)
old_run=declaration(runtime_before,'run');new_run=declaration(runtime,'run')
assert new_run.replace('/Applications/Xcode_27.2.app/Contents/Developer','/Applications/Xcode.app/Contents/Developer')==old_run
run_sha=pin(new_run.encode())['sha256']
put(ROOT/'derived/run_current_application_native23.py',runtime)
pairs.append(pair('derived/run_current_application_native23.py',runtime_before.encode(),runtime.encode(),runtime_ops))
inverse=json.loads((OLD/'after'/PREFIX/'runtime_inverse.json').read_bytes())
inverse['patches'].append({k:v for k,v in runtime_ops[0].items() if k!='offset'})
inverse['candidateBytes']=len(runtime.encode());inverse['candidateSHA256']=pin(runtime.encode())['sha256']
inverse['currentApplicationOperations']+=1
inverse['explicitCurrentCompilerEnvironment']={'before': '/Applications/Xcode.app/Contents/Developer',
 'after':toolchain['developerDir'],'originalRunDeclaration':pin(old_run.encode()),'currentRunDeclaration':pin(new_run.encode()),
 'onlyRunDeclarationChange':'one exact DEVELOPER_DIR literal','xcodeAliasCreated':False}
inverse['preservedDeclarations'].pop('run')
restored=runtime
for op in reversed(inverse['patches']):
 assert restored.count(op['after'])==1,op['label']
 restored=restored.replace(op['after'],op['before'],1)
assert restored==(OLD/'basis/run_prebuilt_native_ui16.original.py').read_text()
put(AFTER/'runtime_inverse.json',enc(inverse))

# c249 capture/closure code is kept whole. Only its expected run hash follows
# the independently restored one-literal environment successor above.
styled_path='Tools/CurrentAppleValidation/native23_accessibility_closed/native_styled_runtime.py'
styled_before=(OLD/'basis/current'/styled_path).read_bytes()
assert pin(styled_before)['sha256']=='c249ab9d04b4f8014475cf1eb8b81cf0371cab40a3f98a77b2938a2a0f2b6714'
put(ROOT/'basis/historical/native_styled_runtime.original.py',styled_before)
styled_ops=[];styled=const(styled_before.decode(),'ORIGINAL_RUN_SHA256',run_sha,styled_ops)
styled_pin=put(AFTER/'styled_runtime.current.py',styled)
pairs.append(pair(PREFIX+'/styled_runtime.current.py',styled_before,styled.encode(),styled_ops))
for node in ast.parse(styled_before).body:
 if isinstance(node,(ast.FunctionDef,ast.ClassDef)):
  assert ast.get_source_segment(styled_before.decode(),node)==declaration(styled,node.name)

# Profile source pins follow exactly the same UI02 writing-policy afterimage as
# the actual two-source compiler. Existing historic six-change proof is retained.
control_before=(OLD/'after'/PREFIX/'control.py').read_text();ops=[];control=control_before
profile=(OLD/'basis/current/Tools/CurrentAppleValidation/native23_accessibility_closed/native23_profile_closed.py').read_text()
compat=list(value(control,'PROFILE_SOURCE_COMPATIBILITY'))
policy_path='Modules/PinkhaKit/Sources/PinkhaKit/RTL/PinkhaWritingDirectionPolicy.swift'
old_policy='e9df376edef7276bf45706d140617901602fb2b8b94670daf87762680ccab67a'
new_policy=compiler_contract['sourcePathPins'][policy_path]
assert new_policy=='ed97bf466abbeaab71f9ecd48c29eeede220c6faf0056236f9c2ea12b7fbb6d3'
policy_before=f'    "{policy_path}": "{old_policy}",'
policy_after=f'    "{policy_path}": "{new_policy}",'
compat.append({'path':policy_path,'beforeUTF8':policy_before,'afterUTF8':policy_after,
 'sourceBeforeSHA256':old_policy,'sourceAfterSHA256':new_policy,'sourceAfterBytes':3268,
 'wholeUI02RowsGit':'e2431f03620dc103ced610102acf60cb73059e9d','sourceAfterGit':'2afd860b5918fcf2a62bfcd4ada7db1fdf864abc'})
for row in compat+list(value(control,'PROFILE_DECLARATION_COMPATIBILITY')):
 assert profile.count(row['beforeUTF8'])==1
 profile=profile.replace(row['beforeUTF8'],row['afterUTF8'],1)
profile_pin=put(ROOT/'derived/native23_profile.current.py',profile)
control=const(control,'PROFILE_SOURCE_COMPATIBILITY',tuple(compat),ops)
control=const(control,'PROFILE_COMPATIBLE_SHA256',profile_pin['sha256'],ops)
control=const(control,'PROFILE_COMPATIBLE_BYTES',profile_pin['bytes'],ops)
control=const(control,'RUN_SHA',run_sha,ops)
for old,new,label in [
 ('selectors and assertion/observation collectors remain the original bytes.',
  'selectors and assertion/observation collectors remain the original bytes. The new\nrun environment has one explicit27.2 literal, separately restored by the full inverse.', 'accurate-run-scope'),
 ('        "Modules/PinkhaAnyUI/Sources/PinkhaAnyUI/AnyNativeEditor.swift",\n    }',
  '        "Modules/PinkhaAnyUI/Sources/PinkhaAnyUI/AnyNativeEditor.swift",\n        "'+policy_path+'",\n    }','explicit-ui02-source-pin'),
 ('require(len(PROFILE_SOURCE_COMPATIBILITY) == 7','require(len(PROFILE_SOURCE_COMPATIBILITY) == 8','one-ui02-pin-count'),
 ('Only the exact reviewed Inspector/Unicode, Kit26 and render-cache source pins may change',
  'Only the original seven source rows and exact Root-reviewed UI02 writing-policy follower may change','exact-pin-scope'),
 ('Only six reviewed map values and one additional native recovery pin may differ',
  'Only seven reviewed map values and one additional native recovery pin may differ','exact-map-count'),
 ('Original c249-bound run declaration changed','Explicit27.2 c249-bound run declaration changed','accurate-run-guard'),
 ('"originalRunDeclarationSHA256": RUN_SHA, "testsExecuted": 0',
  '"currentRunDeclarationSHA256": RUN_SHA, "historicalRunDeclarationSHA256": "'+pin(old_run.encode())['sha256']+'",\n                "onlyRunDeclarationChange": "explicit DEVELOPER_DIR literal", "testsExecuted": 0','run-proof-identity')]:
 control=edit(control,old,new,label,ops)
put(AFTER/'control.py',control);pairs.append(pair(PREFIX+'/control.py',control_before.encode(),control.encode(),ops))

witness=json.loads((OLD/'after'/PREFIX/'source_witnesses.json').read_bytes())
witness['sourceReviewed']='202d977d536f23aa90cf691c530ec26b510570cd'
witness['nativeUICompilerContract']=pin(effective(NATIVE+'/native_ui_build_contract.json'))
witness['separateCurrentCompilerEnvironment']=toolchain
witness['ui02FixtureFollower']=compiler_contract['applicationSourceFollower']
put(AFTER/'source_witnesses.json',enc(witness))

context_before=(OLD/'after'/PREFIX/'native23_context.py').read_text();context=context_before;ops=[]
context=edit(context,"DEVELOPER = '/Applications/Xcode_27.app/Contents/Developer'\nLEGACY_DEVELOPER = Path('/Applications/Xcode.app/Contents/Developer')",
 "DEVELOPER = '/Applications/Xcode_27.2.app/Contents/Developer'\nAPPLICATION_TOOLCHAIN = "+repr(toolchain),'explicit-current-environment',ops)
context=edit(context,"'runtime_inverse.json','source_witnesses.json','source-contract.json')",
 "'runtime_inverse.json','source_witnesses.json','source-contract.json','styled_runtime.current.py')",'whole-derived-c249-control',ops)
for name,path in [('QUERY_PIN',NATIVE+'/native_ui_context.py'),('QUERY_RUN_PIN',NATIVE+'/run.py'),
                  ('READER_PIN','Tools/PinkhaDualEngineRuntime/hosted_native23/current_application_receipts.py')]:
 context=const(context,name,pin(effective(path)),ops)
context=edit(context,"    require(env.get('DEVELOPER_DIR')==str(selected) and LEGACY_DEVELOPER.is_dir()\n            and LEGACY_DEVELOPER.resolve(strict=True)==selected,\n            'Existing original Xcode.app must already resolve to admitted Xcode27; no alias is created')",
 "    require(env.get('DEVELOPER_DIR')==str(selected)==APPLICATION_TOOLCHAIN['developerDir'],\n            'The actual parent and child must select the exact physical27.2 developer path; no alias is created')",'no-xcode-alias-required',ops)
context=edit(context,"'originalRunDeveloperDir':str(LEGACY_DEVELOPER)","'currentRunDeveloperDir':str(selected)",'current-runtime-identity',ops)
context=edit(context,"    require(value['applicationBuilds']==value['nativeLibraryBuilds']==value['uiRunnerBuilds']==0",
 "    require(value['toolchain']==APPLICATION_TOOLCHAIN, 'Exact current compiler profile required')\n    require(value['applicationBuilds']==value['nativeLibraryBuilds']==value['uiRunnerBuilds']==0",'request-exact-compiler-profile',ops)
context=edit(context,"    require(set(value['controlFiles'])=={PREFIX+'/'+n for n in OWN_FILES}",
 "    validate_cells(plans)\n    require(set(value['controlFiles'])=={PREFIX+'/'+n for n in OWN_FILES}",'closed-original-cell-boundary',ops)
context=edit(context,"specification['sourceProposal']=='e8d6a83ef292b31a9f3c5de7efff3bbb87860393'",
 "specification['sourceProposal']=='202d977d536f23aa90cf691c530ec26b510570cd'",'reviewed-current-source-proposal',ops)
context=edit(context,"    for relative,pin in specification['commonControlFiles'].items():read(controls/relative,pin)",
 "    for relative,pin in specification['commonControlFiles'].items():read(controls/relative,pin)\n    require(value['applicationControlFiles']==specification['applicationControlFiles']\n            and value['sourceWitnesses']==specification['sourceWitnesses'], 'Exact Application/source follower differs')\n    require(value['currentNativeUI']['schema']=='pinkha-current-application-native-ui-product-input-v1'\n            and value['currentNativeUI']['ready'] is True\n            and value['currentNativeUI']['compilerSource']==value['appSource'], 'Genuine separately compiled current NativeUI required')",
 'explicit-current-inputs',ops)
context=edit(context,"    read(controls/READER,READER_PIN)",
 "    read(controls/READER,READER_PIN)\n    require(value['workflow']['repositoryPath']==WORKFLOW, 'Exact registered workflow path required')\n    read(controls/WORKFLOW,value['workflow'])",'whole-registered-workflow-before-inputs',ops)
cells='''def validate_cells(plans):
    """Validate the literal original finite cell shape before any materialization."""
    cell_stages={'rtl','styled-blocks','styled-live-type','accessibility-audit-large',
                 'accessibility-audit-expanded','accessibility-voiceover-large'}
    for row in plans:
        cell=row['cell']
        if row['stage'] not in cell_stages:
            require(cell is None, 'The original non-cell plan does not accept a language/device override')
            continue
        require(isinstance(cell,dict) and set(cell)=={'schema','appLanguage','deviceFamily','deviceType','appearance','contentSize'}
                and cell['schema']=='pinkha-native-rtl-cell-v1' and cell['appLanguage'] in ('he','en')
                and cell['deviceFamily'] in ('iphone','ipad') and cell['appearance'] in ('light','dark')
                and cell['contentSize']=='large' and isinstance(cell['deviceType'],str)
                and re.fullmatch(r'com\\.apple\\.CoreSimulator\\.SimDeviceType\\.[A-Za-z0-9-]+',cell['deviceType']),
                'Exact original explicit device/language/appearance cell is required')
    require(all(k not in os.environ for k in ('PINKHA_NATIVE_RTL_APP_LANGUAGE','TEST_RUNNER_PINKHA_NATIVE_RTL_APP_LANGUAGE')),
            'Ambient original-language overrides are forbidden')


'''
context=edit(context,'def dependencies(controls, specification):',cells+'def dependencies(controls, specification):','finite-request-validation-only',ops)
context=edit(context,'        self.original=query.Queries(owner,root,cwd,Pulse(),observed)\n    def closed(self):return self.original.closed()\n    @property\n    def rows(self):return self.original.rows',
 '        self.queries=query.Queries(owner,root,cwd,Pulse(),observed)\n        self.original=self.queries.original\n    def closed(self):return self.queries.closed()\n    @property\n    def rows(self):return self.queries.rows','retain-original-query-owner-interface',ops)
context=edit(context,'        return self.original.run(argv,label,timeout)','        return self.queries.run(argv,label,timeout)','original-query-call',ops)
context=edit(context,"namespace={'N':query_context,'Path':Path,'json':json,'plistlib':plistlib}",
 "namespace={'N':query_context,'Path':Path,'json':json,'plistlib':plistlib,'os':os,'re':re}",'whole-observer-stdlib-closure',ops)
put(AFTER/'native23_context.py',context);pairs.append(pair(PREFIX+'/native23_context.py',context_before.encode(),context.encode(),ops))

bridge_before=(OLD/'after'/PREFIX/'application_bridge.py').read_text();bridge=bridge_before;ops=[]
bridge=edit(bridge,'import stat\nimport threading','import stat\nimport sys\nimport shutil\nimport threading','required-original-loader-and-budget-stdlib',ops)
guard='''class RuntimeDiskGuard:
    """Keep the original two disk probes; add the same hosted live resource gate."""
    def __init__(self,budget):
        self.budget=budget;self.local=threading.local();self.lock=threading.RLock()
    def disk_usage(self,path):
        with self.lock:self.budget.pulse('original-native23-run-sample',getattr(self.local,'cleanup',False))
        return shutil.disk_usage(path)
    def __getattr__(self,name):return getattr(shutil,name)


'''
bridge=edit(bridge,'def budgeted_commands(original, budget, observed, initially_present):',
 guard+'def budgeted_commands(original, budget, observed, initially_present, disk_guard):','isolated-live-resource-pulse',ops)
bridge=edit(bridge,"            # No original argv, timeout, function code, capture or cleanup is replaced.\n            value=super().run(argv,directory,label,**options)",
 "            environment=options.get('environment') or {}\n            require(environment.get('DEVELOPER_DIR',N.DEVELOPER)==N.DEVELOPER, 'A child cannot override selected27.2')\n            # Original argv, timeout, process capture and cleanup remain unchanged.\n            previous=getattr(disk_guard.local,'cleanup',False)\n            disk_guard.local.cleanup=cleanup\n            try:\n                value=super().run(argv,directory,label,**options)\n            finally:\n                disk_guard.local.cleanup=previous",'thread-local-original-cleanup-resource-mode',ops)
bridge=edit(bridge,"                    owned.add(udid);budget.owned.append(device)",
 "                    owned.add(udid);initially_present.add(udid);budget.owned.append(device)",'cumulative-exact-fresh-device-identity',ops)
bridge=edit(bridge,"                budget.pulse('native23:'+label+':closed',cleanup)",
 "                if argv[:3]!=['xcrun','simctl','create']:\n                    budget.pulse('native23:'+label+':closed',cleanup)\n                # Deliver the freshly registered UUID to the original runner before\n                # the next admission; its existing finally then owns shutdown.", 'fresh-device-handoff-before-next-admission',ops)
bridge=edit(bridge,"        self.dependencies['styledRuntime'],self.owned_devices=budgeted_commands(\n            dependencies['styledRuntime'],budget,observed,initial_devices)",
 "        self.disk_guard=RuntimeDiskGuard(budget)\n        self.runtime.shutil=self.disk_guard\n        self.dependencies['styledRuntime'],self.owned_devices=budgeted_commands(\n            dependencies['styledRuntime'],budget,observed,initial_devices,self.disk_guard)",'private-runtime-globals-no-shared-monkeypatch',ops)
bridge=edit(bridge,'def load_profile_dependencies(source, profile):',
 'def load_profile_dependencies(source, profile, controls, source_contract):','explicit-derived-c249-location',ops)
bridge=edit(bridge,'"styledRuntime": profile.styled_runtime_module(),',
 '"styledRuntime": N.load(controls/N.PREFIX/"styled_runtime.current.py",\n                source_contract["currentStyledRuntime"],"native23_current_c249_environment_follower"),','exact-one-constant-c249-successor',ops)
put(AFTER/'application_bridge.py',bridge);pairs.append(pair(PREFIX+'/application_bridge.py',bridge_before.encode(),bridge.encode(),ops))

run_before=(OLD/'after'/PREFIX/'run.py').read_text();run=run_before;ops=[]
run=edit(run,"rows={**request['controlFiles'],**source_contract['commonControlFiles'],",
 "rows={**request['controlFiles'],**source_contract['commonControlFiles'],**source_contract['commonOriginalSources'],\n          **source_contract['applicationControlFiles'],N.WORKFLOW:request['workflow'],",'whole-executed-control-closure',ops)
fixture_retainer='''def retain_fixture_originals(common,fixture,pins,root,pulse):
    """Retain every exact original loaded by the native collectors, including their data."""
    rows={}
    for name,pin in sorted(pins.items()):
        raw=N.read(fixture/name,pin,16*N.MIB)
        retained=common.put(root/'evidence/fixture-originals'/name,raw,pulse)
        rows[name]={'original':{'path':str(fixture/name),'bytes':pin['bytes'],'sha256':pin['sha256']},
                    'gitBlob':pin.get('gitBlob'),'retained':retained}
    return common.write(root/'evidence/fixture-originals.json',rows,pulse)


'''
run=edit(run,'def inspect(args):',fixture_retainer+'def inspect(args):','complete-original-collector-input-custody',ops)
run=edit(run,"        originals=original_shared(C,controls,fixture,spec,budget.pulse)",
 "        result['fixtureOriginals']=retain_fixture_originals(C,fixture,source_contract['fixtureOriginalSources'],root,budget.pulse)\n        originals=original_shared(C,controls,fixture,spec,budget.pulse)",'retain-all-inputs-before-original-runtime',ops)
run=edit(run,"            if originals is not None:originals.unchanged()",
 "            if originals is not None:\n                originals.unchanged()\n                for name,pin in source_contract['fixtureOriginalSources'].items():N.read(fixture/name,pin,16*N.MIB)",
 'whole-original-collector-input-final-check',ops)
run=edit(run,"if index==0:dependencies=load_profile_dependencies(fixture,profile)",
 "if index==0:dependencies=load_profile_dependencies(fixture,profile,controls,source_contract)",'explicit-c249-loader-closure',ops)
run=edit(run,"        if result['status'].startswith('PASS'):\n            N.require(len(result['lanes'])==len(request['plans']),'Every selected original lane must have its own terminal receipt')",
 "        if result['status'].startswith('PASS') and len(result['lanes'])!=len(request['plans']):\n            result['status']='FAIL'\n            failure={'type':'IncompleteOriginalReceipts','message':'Every selected original lane must have its own terminal receipt'}\n            result['finalizationErrors'].append(failure);result.setdefault('firstFailure',failure)",'retain-failed-terminal-before-write',ops)
run=edit(run,"        result.update(finishedAt=time.time(),ownedOriginalCommandCustodyClosed=closed,",
 "        query_closed=(queries is None or set(queries.original.groups)<=queries.original.absent_groups)\n        if not query_closed:\n            result['status']='FAIL';result.setdefault('firstFailure',{'type':'OwnedQueryCustody','message':'Original73bb query registry unresolved'})\n        result.update(finishedAt=time.time(),ownedOriginalCommandCustodyClosed=closed and query_closed,\n            originalNativeLaneCommandCustodyClosed=closed,originalQueryCommandCustodyClosed=query_closed,",
 'accurate-query-and-lane-closure-conjunction',ops)
put(AFTER/'run.py',run);pairs.append(pair(PREFIX+'/run.py',run_before.encode(),run.encode(),ops))

# A self-contained inactive request has no fabricated product or allocation data.
manifest=json.loads(effective(COMMON+'/original_sources.json'))
core_manifest_path='Tools/PinkhaDualEngineRuntime/hosted_core13/original_sources.json'
core_manifest_raw=(W/'miniapps_otzaria/shared-application-adapter-prepared1/originals'/core_manifest_path).read_bytes()
assert pin(core_manifest_raw)==manifest['sources'][core_manifest_path]
fixture_pins=copy.deepcopy(json.loads(core_manifest_raw)['files'])
for row in compiler_contract['sourceReview']['physicalCurrentSourceWitnesses']:
 p={k:row[k] for k in ('bytes','sha256','gitBlob')}
 if row['path'] in fixture_pins:assert fixture_pins[row['path']]==p
 fixture_pins[row['path']]=p
fixture_pins.update(witness['appFixtureSources'])
native_prefix='Tools/CurrentAppleValidation/native23_accessibility_closed/'
fixture_pins[native_prefix+'materialized/run_prebuilt_native_ui16.py']=pin((OLD/'basis/run_prebuilt_native_ui16.original.py').read_bytes())
for name in ('native_styled_runtime.py','native_styled_observations.py','native_accessibility_runtime.py',
             'native_accessibility_observations.py','native_rtl_matrix.py','native_library_search.py'):
 fixture_pins[native_prefix+name]=pin((OLD/'basis/current'/native_prefix/name).read_bytes())
for path,expected in [('docs/validation/20261126-native-sharing-rendered-title/source-proof.json',
 '3d7bb101ac6062e486acfc1250c06498c127ef9018b528663bf18b4eb8116b19'),
 ('Tools/PinkhaDualEngineRuntime/native-sharing-dec2-source/NativeLaunchTests.swift',
 '0b4cbd0663162801ed09f146fd531cc225539c7a6886317f4d9021fbff345b00')]:
 raw=(W/'apple_release/current-application-native23-extra-originals'/path).read_bytes();p=pin(raw)
 assert p['sha256']==expected
 fixture_pins[path]=p;put(ROOT/'basis/extra-originals'/path,raw)
put(ROOT/'basis/core-original-source-manifest.original.json',core_manifest_raw)
source_contract={'schema':'pinkha-current-application-native23-source-contract-v1','status':'SOURCE_ONLY_NOT_RUNTIME_ACCEPTANCE',
 'sourceProposal':'202d977d536f23aa90cf691c530ec26b510570cd','commonControlFiles':current_request['commonControlFiles'],
 'applicationControlFiles':current_request['applicationControlFiles'],'commonOriginalSources':manifest['sources'],
 'fixtureOriginalSources':fixture_pins,
 'applicationInputShape':{k:current_request[k] for k in ('applicationControlFiles','productContract')},
 'sourceWitnesses':pin((AFTER/'source_witnesses.json').read_bytes()),'currentStyledRuntime':styled_pin,
 'nativeUICompilerControls':current_request['controlFiles'],'nativeUICompilerPlan':current_request['compilerPlan'],
 'currentToolchain':toolchain,'runtimeVersion':'27.0','historicalRun':pin(old_run.encode()),'currentRun':pin(new_run.encode()),
 'runChange':'Exactly one explicit developer-directory literal; complete inverse restores historical run.',
 'historicalC249':pin(styled_before),'currentC249':styled_pin,'c249Change':'Exactly ORIGINAL_RUN_SHA256; all original definitions remain whole.',
 'oldCompiledMethods':27,'currentCompiledMethods':28,'combinedAppBookmarkRuntime':False,
 'originalTestSelectorsAndAssertionBodiesChanged':False,'runtimeExecuted':False,'compilerExecuted':False}
put(AFTER/'source-contract.json',enc(source_contract))
own=value(context,'OWN_FILES')
request={k:copy.deepcopy(current_request[k]) for k in ('appSource','applicationControlFiles','commonControlFiles','inputs',
 'productContract','runtime','toolchain')}
request.update(schema='pinkha-current-application-native23-request-v1',ready=False,rootWindow=None,
 applicationBuilds=0,nativeLibraryBuilds=0,uiRunnerBuilds=0,packageResolution=0,companion=None,
 combinedAppBookmarkAcceptance=False,allocationEvidence=None,
 nativeUIReader=dict(pin(effective('Tools/PinkhaDualEngineRuntime/hosted_native23/current_application_receipts.py')),
   repositoryPath='Tools/PinkhaDualEngineRuntime/hosted_native23/current_application_receipts.py',repository='davidpovarsky/anytype-swift',mode='100644'),
 sourceWitnesses=source_contract['sourceWitnesses'],controlFiles={PREFIX+'/'+n:pin((AFTER/n).read_bytes()) for n in own})
plans=value(control,'PLANS');cell={'schema':'pinkha-native-rtl-cell-v1','appLanguage':'he','deviceFamily':'ipad',
 'deviceType':'com.apple.CoreSimulator.SimDeviceType.iPad-Pro-13-inch-M5-12GB','appearance':'light','contentSize':'large'}
request['plans']=[{'stage':s,'cell':copy.deepcopy(cell) if s in ('rtl','styled-blocks','styled-live-type',
 'accessibility-audit-large','accessibility-audit-expanded','accessibility-voiceover-large') else None} for s in plans]
request['resources']={**value(context,'POLICY'),'maximumOwnedBytes':None,
 'allocationFactsAreActualProductsAndExplicitRuntimeCaps':False,'allocationBasis':{k:None for k in (
 'originalPackedArtifacts','originalExpandedEvidence','originalInnerProductsArchive','completeProductsAndClones',
 'ownedSimulatorCaps','xcresultAndAttachmentCaps','privateWitnessCaps','sourceAndControlCap','receiptAndTransportCap','currentNativeUIInputs')}}
request['nativeUIInputs']={'artifacts':{role:{'role':role,'name':None,'origin':None,'runBody':None,'metadataBody':None,
 'download':{'url':None,'bytes':None,'sha256':None},'members':[]} for role in ('nativeUIEvidence','nativeUIProducts')},
 'custody':[],'productTar':{'prefix':'native-ui/derived/Build/Products','rootMode':None,'members':[]}}
request['currentNativeUI']={'schema':'pinkha-current-application-native-ui-product-input-v1','ready':False,
 'compilerSource':{'commit':None,'tree':None},'controlSource':{'commit':None,'tree':None},'artifactOrigins':None,
 'receipt':None,'productInventory':None,'productsArchive':None,'productsRoot':None,
 'compiledDescriptor':None,'compilerProof':None,'applicationOriginals':None,
 'productPrefix':'native-ui/derived/Build/Products','custody':{'entries':{},'maximumEntries':20000}}
request['activationRequirements']=['Genuine successful same-source Application and separate NativeUI products with full original custody.',
 'Observed allocated bytes for both complete product families and all four exact artifact identities; no logical-size substitution.',
 'Root selects a finite subset of the ten original plans and exact original cells within unchanged256 commands and time/resource bounds.',
 'Exact current27.2 physical compiler/SDK identity plus separately observed original iOS27.0 runtime; no Xcode.app alias.',
 'All28 NativeUI declarations are compiled; bookmark combined-App runtime remains refused. Native25/26 are separate future profiles.',
 'No builds, resolver, source writes, native replay, companion invocation or complete C–F/T2–T6 acceptance is authorized by this inactive template.']
workflow=(FOLLOW/'after'/NATIVE/'workflow.proposal.yml').read_text()
workflow=workflow.replace('name: Current Application Native UI Compiler','name: Current Application Original Native23')
workflow=workflow.replace('pinkha-current-native-ui-${{ github.ref }}','pinkha-current-application-native23-${{ github.ref }}')
workflow=workflow.replace('  native-ui:\n','  native23:\n').replace('timeout-minutes: 85','timeout-minutes: 260')
workflow=workflow.replace('Tools/PinkhaHostedNativeUI/',PREFIX+'/').replace('current-native-ui.json','current-native23.json')
workflow=workflow.replace('Compile only original current Native UI runner','Execute the selected original prebuilt Native23 plans').replace('id: compiler','id: runtime')
workflow=workflow[:workflow.index('      - name: Preserve original compiler and source evidence')]+'''      - name: Preserve original Native23 evidence on every outcome
        if: always()
        uses: actions/upload-artifact@v7.0.2
        with:
          name: pinkha-current-application-native23-${{ github.run_id }}-${{ github.run_attempt }}
          retention-days: 14
          if-no-files-found: error
          include-hidden-files: true
          compression-level: 0
          path: |
            ${{ runner.temp }}/pinkha-current-application-native23-${{ github.run_id }}-${{ github.run_attempt }}/evidence/
            !${{ runner.temp }}/pinkha-current-application-native23-${{ github.run_id }}-${{ github.run_attempt }}/evidence/input-artifacts/
            ${{ runner.temp }}/pinkha-current-application-native23-${{ github.run_id }}-${{ github.run_attempt }}/inputs/appEvidence/
            ${{ runner.temp }}/pinkha-current-application-native23-${{ github.run_id }}-${{ github.run_attempt }}/inputs/primary/
            ${{ runner.temp }}/pinkha-current-application-native23-${{ github.run_id }}-${{ github.run_attempt }}/inputs/product-contract.bound.json
            ${{ runner.temp }}/pinkha-current-application-native23-${{ github.run_id }}-${{ github.run_attempt }}/current-native-ui/evidence/
            !${{ runner.temp }}/pinkha-current-application-native23-${{ github.run_id }}-${{ github.run_attempt }}/current-native-ui/evidence/input-artifacts/
            ${{ runner.temp }}/pinkha-current-application-native23-${{ github.run_id }}-${{ github.run_attempt }}/current-native-ui/inputs/nativeUIEvidence/
            ${{ runner.temp }}/pinkha-current-application-native23-${{ github.run_id }}-${{ github.run_attempt }}/current-native-ui/inputs/primary/
            ${{ runner.temp }}/pinkha-current-application-native23-${{ github.run_id }}-${{ github.run_attempt }}/current-native-ui/inputs/current-native-ui.bound.json
            ${{ runner.temp }}/pinkha-current-application-native23-${{ github.run_id }}-${{ github.run_attempt }}/lanes/
            !${{ runner.temp }}/pinkha-current-application-native23-${{ github.run_id }}-${{ github.run_attempt }}/lanes/*/execution/ui-products/**
            !${{ runner.temp }}/pinkha-current-application-native23-${{ github.run_id }}-${{ github.run_attempt }}/lanes/*/execution/Anytype.app/**
'''
request['workflow']=dict(put(AFTER/'workflow.proposal.yml',workflow),repositoryPath='.github/workflows/pinkha-current-application-native23.yml')
put(AFTER/'requests/current-native23.json',enc(request))

for p in AFTER.rglob('*.py'):ast.parse(p.read_bytes())
proof={'status':'PASS_SOURCE_DERIVATION_ONLY','pairs':pairs,'fullOriginalRuntimeInverse':pin((AFTER/'runtime_inverse.json').read_bytes()),
 'originalRunBodyExceptOneLiteralWhole':True,'originalC249DefinitionsWhole':True,'oldProfilePlusOnlyUI02PinFollower':True,
 'allOriginalTestAssertionsAndCollectorsWhole':True,'allActualProductAndAllocationSlotsUnbound':True,
 'testsExecuted':0,'candidateModulesImported':0,'compilersExecuted':0,'commandsOnHosts':0,
 'remaining':'Independent source review and explicit product/capacity selection; runtime remains NOT_RUN.'}
put(ROOT/'source-derivation.json',enc(proof))
put(ROOT/'derive_native23_272.py',Path(__file__).read_bytes())
print(json.dumps({'root':str(ROOT),'pairs':len(pairs),'runtime':pin(runtime.encode()),'currentRun':pin(new_run.encode()),
 'c249Follower':styled_pin,'profile':profile_pin,'control':pin(control.encode()),'sourceContract':pin((AFTER/'source-contract.json').read_bytes()),
 'request':pin((AFTER/'requests/current-native23.json').read_bytes()),'AST':'PASS','runtimeExecuted':False},indent=2))
