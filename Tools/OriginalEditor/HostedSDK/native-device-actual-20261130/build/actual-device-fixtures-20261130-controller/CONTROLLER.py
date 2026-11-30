import os,sys
if sys.version_info<(3,11):os.execv('/opt/homebrew/bin/python3.12',['/opt/homebrew/bin/python3.12','-B',__file__])
sys.dont_write_bytecode=True
from pathlib import Path
import hashlib,json,subprocess,datetime,time,signal,shutil
root=Path('/Users/m1/builds/otzaria-device-export-4318-fixture-20261130-wave1')
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):
 with p.open('x') as f:json.dump(v,f,indent=2,sort_keys=True);f.write('\n')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
assert sha(root/'STAGE_RECEIPT.json')=='3b6f251c41f14960d8d332ac2dc11b491339e235b1dd9ba5726913888506ab39'
manifest=json.loads((root/'SOURCE_MANIFEST.json').read_bytes())
assert manifest['source_commit']=='4318c0e1f8ebbb89e215419cd4552fb070230a7c'
assert all(sha(root/p)==v['sha256'] and (root/p).stat().st_size==v['bytes'] for p,v in manifest['files'].items())
bitcode=Path('/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/bitcode_strip')
assert sha(bitcode)=='70b9fe86542463de78c261a0d43434967c86144aecac165194c233eafa1a5066'
assert shutil.disk_usage(root).free>=2*1024**3+128*1024**2
out=root/'build/actual-device-fixtures-20261130-controller';out.mkdir()
with (out/'CONTROLLER.py').open('xb') as f:f.write(Path(__file__).read_bytes())
env=dict(os.environ);env['DEVELOPER_DIR']='/Applications/Xcode.app/Contents/Developer';env['PYTHONDONTWRITEBYTECODE']='1'
original=Path('/Users/m1/builds/otzaria-retained-sdk-signatures-20261129-65d60/inputs/upstream-bindings')
plan=[
 {'name':'two-device','fixture':'Tools/OriginalEditor/HostedSDK/apple_device_export_fixture.py','hash':'e59360fbfc7aec680c2457f832e6d669e8db624c4e21d2a4f978fad6b5c86610','work':root/'build/two-device-work','evidence':root/'build/two-device-evidence','expected':'PASS_TWO_ACTUAL_DEVICE_EXPORTS_AND_FIFTEEN_REFUSALS','extra':['--libssh2-archive',str(original/'libssh2-dynamic.xcframework.zip'),'--openssl-archive',str(original/'openssl-dynamic.xcframework.zip'),'--existing-pure-proof',str(root/'Tools/OriginalEditor/HostedSDK/native-device-evidence/device-fixture-attempt1/ACTUAL_RETAINED_BITCODE_PRESERVATION.json')]},
 {'name':'python-device','fixture':'Tools/OriginalEditor/HostedSDK/apple_python_device_export_fixture.py','hash':'a7eeb5f29e88b638530f24ded1681fe5f8a7e21a8861f0a20ad4c79335fcd62b','work':root/'build/python-device-work','evidence':root/'build/python-device-evidence','expected':'PASS_ONE_ACTUAL_PYTHON_DEVICE_EXPORT','extra':[]}]
result={'schema':'otzaria.actual-reviewed-device-fixture-controller/1','status':'RUNNING','source_commit':manifest['source_commit'],'started_at':now(),'root':str(root),'controller_sha256':sha(out/'CONTROLLER.py'),'staging_sha256':sha(root/'STAGE_RECEIPT.json'),'developer_dir':env['DEVELOPER_DIR'],'bitcode_tool_sha256':sha(bitcode),'steps':[],'sdk_qualified':False,'release_accepted':False,'compiler_executed':False,'simulator_executed':False,'native_abi_replayed':False,'testflight_uploaded':False}
write(out/'START.json',result)
try:
 for step in plan:
  assert sha(root/step['fixture'])==step['hash']
  assert not step['work'].exists() and not step['evidence'].exists()
  argv=['/opt/homebrew/bin/python3.12','-B',str(root/step['fixture']),'--source-root',str(root),'--work-dir',str(step['work']),'--evidence-dir',str(step['evidence']),'--owned-path',str(root),*step['extra']]
  record={'name':step['name'],'argv':argv,'started_at':now(),'fixture_sha256':step['hash']}
  with (out/(step['name']+'.stdout.log')).open('xb') as stdout,(out/(step['name']+'.stderr.log')).open('xb') as stderr:
   child=subprocess.Popen(argv,cwd=root,env=env,stdout=stdout,stderr=stderr,start_new_session=True)
   record.update(pid=child.pid,pgid=os.getpgid(child.pid))
   write(out/(step['name']+'.started.json'),record)
   try:record['exit_code']=child.wait(timeout=600)
   except subprocess.TimeoutExpired:
    record['timeout']=True
    if child.poll() is None:
     os.killpg(record['pgid'],signal.SIGTERM)
     try:child.wait(timeout=30)
     except subprocess.TimeoutExpired:os.killpg(record['pgid'],signal.SIGKILL);child.wait(timeout=10)
    record['exit_code']=child.returncode
  record.update(finished_at=now(),stdout_sha256=sha(out/(step['name']+'.stdout.log')),stderr_sha256=sha(out/(step['name']+'.stderr.log')))
  receipt=step['evidence']/'RESULT.json'
  if receipt.is_file():
   v=json.loads(receipt.read_bytes());record.update(result_sha256=sha(receipt),result_path=str(receipt),status=v['status'],positive_count=len(v.get('positives',[])),negative_control_count=v.get('negative_control_count',len(v.get('negative_controls',[]))),capacity_after=v.get('capacity_after'))
  result['steps'].append(record);write(out/(step['name']+'.completed.json'),record)
  assert record['exit_code']==0 and record.get('status')==step['expected'],record
  assert record['capacity_after']['admissible'] is True
  print(json.dumps({'milestone':step['name'],'status':record['status'],'result_sha256':record['result_sha256']}),flush=True)
 assert result['steps'][0]['positive_count']==2 and result['steps'][0]['negative_control_count']==15
 assert result['steps'][1]['positive_count']==1 and result['steps'][1]['negative_control_count']==0
 assert all(sha(root/p)==v['sha256'] for p,v in manifest['files'].items())
 sys.path.insert(0,str(root/'Tools/OriginalEditor'))
 from framework_products import framework_closure
 earlier=json.loads((root/'PYTHON_INPUT_METADATA.json').read_bytes())
 assert framework_closure(Path(earlier['original_path']))==earlier['before']
 owned=sum(p.stat().st_size for p in root.rglob('*') if p.is_file() and not p.is_symlink())
 assert owned<=128*1024**2 and shutil.disk_usage(root).free>=2*1024**3
 result.update(status='PASS_THREE_ACTUAL_DEVICE_EXPORTS_AND_FIFTEEN_REFUSALS',positive_count=3,negative_control_count=15,original_prepared_python_unchanged=True,source_helpers_unchanged=True,new_owned_bytes=owned)
except BaseException as error:
 result.update(status='FAIL_PRESERVED_ACTUAL_DEVICE_FIXTURE_CONTROLLER',error_type=type(error).__name__,error=str(error))
 raise
finally:
 result.update(finished_at=now(),free_bytes=shutil.disk_usage(root).free)
 write(out/'RESULT.json',result)
 print(json.dumps(result),flush=True)
