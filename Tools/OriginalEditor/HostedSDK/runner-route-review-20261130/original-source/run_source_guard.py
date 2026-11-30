import pathlib,subprocess,json,hashlib,sys,os,runpy,time,traceback,ast
sys.dont_write_bytecode=True
os.environ.update(GIT_ATTR_NOSYSTEM='1',PYTHONDONTWRITEBYTECODE='1')
root=pathlib.Path(r'C:\Users\DAVID\Code\anytype-system-sdk-runner-route-review-20261130')
canonical=pathlib.Path(r'C:\Users\DAVID\Code\anytype-system-sdk-launch-20261130')
source='6819405fba4f184fd8f42637901b5eace34aa549';prior='3684104376b2e7fdba559705afbede558f5059ed';base='c8ebfb37bf153e15f02d1d8f6e399e2cb5d8496a'
baseline=canonical/'build/system-sdk-46414052395/platform-adapter-controls/source-guard-03c7/sparse-original-base'
out=root/'build/runner-route-review/original-source-guard-6819';out.mkdir(exist_ok=False)
def g(r,*a):return subprocess.check_output(['git','-c','core.autocrlf=false','-c','core.eol=lf','-C',str(r),*a],stderr=subprocess.PIPE)
h=lambda b:hashlib.sha256(b).hexdigest()
start=time.monotonic()
result={'status':'RUNNING','source':source,'source_tree':g(root,'rev-parse','HEAD^{tree}').decode().strip(),'base':base,'scope':'UNCHANGED_ORIGINAL_SOURCE_TRANSITION_AND_OBSERVATION_ONLY','hosted_execution_identity_simulated':False,'full_hosted_source_observation_executed':False,'full_sdk_accepted':False,'native_build_executed':False,'descriptor_created':False,'registered_runner_or_route_variable_changed':False}
(out/'run_source_guard.py').write_bytes(pathlib.Path(__file__).read_bytes())
try:
 for r,sha in [(root,source),(baseline,base),(canonical,prior)]:
  assert g(r,'rev-parse','HEAD').decode().strip()==sha
  assert not g(r,'status','--porcelain').strip()
 guards=['Tools/OriginalEditor/hosted_shared_torah_source.py','Tools/OriginalEditor/generated_import_source.py','Tools/OriginalEditor/assistant_dependency_source.py']
 for path in guards:
  assert (root/path).read_bytes()==g(root,'show',prior+':'+path)==g(root,'show','HEAD:'+path)
 result['unchanged_original_guard_sources']={path:h((root/path).read_bytes()) for path in guards}
 name='Tools/OriginalEditor/hosted_sdk_job.py'
 before=g(root,'show',prior+':'+name).decode();after=(root/name).read_text()
 def exact_function(s):
  n=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name=='verify_adapters')
  return ast.get_source_segment(s,n)
 assert exact_function(before)==exact_function(after)
 result['unchanged_verify_adapters_function_sha256']=h(exact_function(after).encode())
 result['current_sdk_job_module_sha256']=h((root/name).read_bytes())
 sys.path.insert(0,str(root/'Tools/OriginalEditor'));os.environ['OTZARIA_REVIEWED_SDK_BASELINE']=str(baseline)
 api=runpy.run_path(str(root/name));inv=out/'inverse';inv.mkdir();api['verify_adapters'](root,inv)
 original=runpy.run_path(str(root/'Tools/OriginalEditor/hosted_shared_torah_source.py'))
 profile=json.loads((root/'Tools/OriginalEditor/framework_profile.json').read_bytes())
 generated,assistant,transition=original['observe'](root,profile)
 for name,value in [('original-generated-observation',generated),('original-assistant-observation',assistant),('actual-source-transition',transition)]:
  (out/(name+'.json')).write_text(json.dumps(value,indent=2,sort_keys=True)+'\n',encoding='utf-8')
 result.update(status='PASS_COMPLETE_UNCHANGED_ORIGINAL_SOURCE_OBSERVATION',transition_status=transition['status'],unchanged_package_pins=transition['unchanged_package_pins'],native_abi_input_changes=transition['native_abi_input_changes'],generated_source_changes=transition['generated_source_changes'],inverse=json.loads((inv/'CONTROL_ADAPTATION.json').read_bytes()))
except BaseException as e:
 result.update(status='FAIL',error_type=type(e).__name__,error=str(e));(out/'traceback.log').write_text(traceback.format_exc(),encoding='utf-8')
finally:
 result['elapsed_seconds']=round(time.monotonic()-start,3)
 p=out/'RESULT.json';p.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n',encoding='utf-8')
 print(json.dumps({'result':result,'receipt':str(p),'sha256':h(p.read_bytes())}))
 if result['status']=='FAIL':sys.exit(1)
