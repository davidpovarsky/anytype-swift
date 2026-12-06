import pathlib,platform,json,subprocess,hashlib,tarfile,io,os,datetime,fcntl,contextlib,stat,re
assert platform.node()=='109bcd84-6a7a-475f-9c53-0cf427912d04'
root=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a')
w=root/'handler-cancellation-baseline-r2';e=root/'handler-cancellation-evidence'
d=pathlib.Path('/Users/m1/caches/managed/derived/4ee751f99d99d279d094e0a8')
products=d/'Build/Products/Debug-maccatalyst'
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
with contextlib.ExitStack() as stack:
 for q in [e/'native-lane.lock',root/'item-provider-cancellation-evidence/native-lane.lock',root/'item-provider-files-preservation-evidence/native-lane.lock',root/'server-configuration-preservation-evidence/native-lane.lock',root/'file-download-preservation-evidence/native-lane.lock',root/'url-identity-evidence/native-lane.lock',root/'quick-capture-storage-evidence/native-lane.lock',root/'defaults-preservation-evidence/native-lane.lock']:
  lock=stack.enter_context(open(q,'a'));fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 res=json.loads((e/'baseline7-r2-result.json').read_text());start=json.loads((e/'baseline7-r2-start.json').read_text())
 assert res['status']=='TERMINAL' and res['exit']==65 and not res['timed_out']
 assert res['summary']['totalTestCount']==7 and res['summary']['passedTests']==6 and res['summary']['failedTests']==1 and res['summary']['skippedTests']==0
 assert res['inputs_unchanged'] and res['dependencies_unchanged'] and res['pins_unchanged'] and res['uncompiled_callers_unchanged']
 assert subprocess.check_output(['git','-C',str(w),'rev-parse','HEAD'],text=True).strip()==start['source_head']=='10dde84ad4bfdbc19b92c2cd14c4a0cb2d38480a'
 for path,digest in start['source_before'].items():assert sha(w/path)==digest,path
 for dep in start['dependencies_before'].values():
  for path,digest in dep['source_files'].items():assert sha(pathlib.Path(dep['path'])/path)==digest,path
 closure=[]
 for child in res['children']:
  q={'label':child['label'],'pid':child['pid']}
  for name,kill in [('pid',os.kill),('group',os.killpg)]:
   try:kill(child['pid'],0);q[name+'_exists']=True
   except ProcessLookupError:q[name+'_exists']=False
  closure.append(q)
 assert all(not v['pid_exists'] and not v['group_exists'] for v in closure),closure
 lp=pathlib.Path('/Users/m1/.local/state/mac-storage/leases/pinkha-next-handler-cancellation-255b921a-baseline7-r2.json')
 lv=json.loads(lp.read_text());assert lv['state']=='finished' and lv['exit_code']==65
 (e/'baseline7-r2-owned-closure.json').write_text(json.dumps({'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'kernel':closure,'lease':lv,'lease_sha256':sha(lp)},indent=2)+'\n')
 log=(e/'baseline7-r2-native.log').read_text()
 name="Test Case '-[AnytypeCoreTests.HandlerStorageCancellationTests testCancellationReleasesCapturedHandlerOutsideTheCellLock]' started."
 a=log.index(name);b=log.index("Test Case '-[AnytypeCoreTests.HandlerStorageCancellationTests testCancelledHandlersArePrunedWithoutReorderingLiveHandlers]' started.",a)
 reentry=log[a:b]
 assert 'CancellableHandler' in reentry and 'CancellationCapture' in reentry and 'AnyCancellable' in reentry
 assert 'Optional(1)' in reentry and 'Optional(0)' in reentry
 cases=[]
 def walk(value):
  if isinstance(value,dict):
   if value.get('nodeType')=='Test Case':cases.append({k:value.get(k) for k in ['nodeIdentifier','name','result','durationInSeconds']})
   for q in value.values():walk(q)
  elif isinstance(value,list):
   for q in value:walk(q)
 walk(json.loads((e/'baseline7-r2-test-tree.json').read_text()))
 assert len(cases)==7 and len({q['nodeIdentifier'] for q in cases})==7
 assert sum(q['result']=='Passed' for q in cases)==6
 assert [q for q in cases if q['result']=='Failed'][0]['name'].startswith('testCancellationReleasesCapturedHandlerOutsideTheCellLock')
 supplementary={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'raw_log_sha256':sha(e/'baseline7-r2-native.log'),'test_count':7,'passed':6,'failed':1,'reentry_case_log':reentry,'actual_swift_sanitizer_flag_observed':('-sanitize=thread' in log or '-sanitize\\=thread' in log),'sanitizer_runtime_observed':'libclang_rt.tsan_osx_dynamic.dylib' in reentry,'thread_sanitizer_data_race_warning_lines':[line for line in log.splitlines() if 'WARNING: ThreadSanitizer' in line or 'SUMMARY: ThreadSanitizer' in line or 'Swift access race' in line],'runtime_warnings':res['summary']['runtimeWarnings'],'observation':'During genuine CancellationCapture destruction from original CancellableHandler.cancel via native Combine.AnyCancellable, reentry observes one handler instead of the required retired/empty snapshot. This is an actual functional red; no Thread Sanitizer data-race diagnostic was emitted. The three Thread Performance Checker QoS warnings are separate and retained.'}
 assert supplementary['thread_sanitizer_data_race_warning_lines']==[]
 (e/'baseline7-r2-failure-observation.json').write_text(json.dumps(supplementary,indent=2)+'\n')
 entries={}
 def tree(path,name):
  if path.is_symlink():entries[name]=(path,{'symlink':os.readlink(path)})
  elif path.is_file():entries[name]=(path,{'bytes':path.stat().st_size,'sha256':sha(path),'mtime':path.stat().st_mtime})
  elif path.is_dir():
   for q in sorted(path.iterdir()):tree(q,name+'/'+q.name)
 for q in sorted(e.iterdir()):
  if q.name.startswith('baseline7-r2') or q.name=='original-consumed-package.resolved':tree(q,'evidence/'+q.name)
 for path in start['source_before']:tree(w/path,'source/'+path)
 for identity,dep in start['dependencies_before'].items():
  for path in dep['source_files']:tree(pathlib.Path(dep['path'])/path,'dependencies/'+identity+'/'+path)
 modules=['AnytypeCore','Logger','AppTarget','Pulse','PulseUI','PulseProxy','Logging','SwiftProtobuf']
 observed=[];absent=[]
 for name in modules:
  for suffix in ['.o','.swiftmodule']:
   q=products/(name+suffix)
   if q.exists():tree(q,'partial-products/'+name+suffix);observed.append(str(q))
   else:absent.append(str(q))
  q=products/'PackageFrameworks'/(name+'.framework')
  if q.exists():tree(q,'partial-products/PackageFrameworks/'+name+'.framework');observed.append(str(q))
 for name in ['AnytypeCoreTests.xctest','AnytypeCoreTests.xctest.dSYM']:
  q=products/name
  if q.exists():tree(q,'products/'+name);observed.append(str(q))
  else:absent.append(str(q))
 native_binary=products/'AnytypeCoreTests.xctest/Contents/MacOS/AnytypeCoreTests'
 assert native_binary.is_file()
 q=products/'AnytypeCoreTests.swiftmodule'
 if q.exists():tree(q,'partial-products/AnytypeCoreTests.swiftmodule');observed.append(str(q))
 for name in ['AnytypeCore.build','AnytypeCoreTests-p.build']:
  folder=d/'Build/Intermediates.noindex/AnytypeCore.build/Debug-maccatalyst'/name
  q=folder/'Objects-normal-tsan'
  if q.exists():tree(q,'partial-intermediates/'+name+'/Objects-normal-tsan');observed.append(str(q))
  for q in folder.rglob('*SwiftFileList'):
   tree(q,'partial-intermediates/'+name+'/'+str(q.relative_to(folder)))
 linkage={}
 for name in ['AnytypeCore','Logger','AnytypeCoreTests']:
  binary=native_binary if name=='AnytypeCoreTests' else products/'PackageFrameworks'/(name+'.framework')/name
  if binary.is_file():
   r=subprocess.run(['xcrun','otool','-L',str(binary)],text=True,capture_output=True,timeout=20)
   linkage[name]={'path':str(binary),'sha256':sha(binary),'exit':r.returncode,'otool_L':r.stdout,'stderr':r.stderr}
 uuid=subprocess.run(['xcrun','dwarfdump','--uuid',str(native_binary)],text=True,capture_output=True,timeout=20);assert uuid.returncode==0
 linkage['AnytypeCoreTests']['dwarfdump_uuid']=uuid.stdout
 manifest={'schema':'pinkha-original-handler-cancellation-native-red-v1','phase':'baseline7-r2','head':start['source_head'],'native_exit':65,'tests_executed':7,'actual_summary':res['summary'],'actual_cases':cases,'source_inputs':start['source_before'],'dependencies':start['dependencies_before'],'original_lock_binding':start['original_lock_binding'],'uncompiled_callers':start['uncompiled_callers_before'],'owned_closure':closure,'partial_products_observed':observed,'optional_products_absent':absent,'linkage':linkage,'outcome':'Actual original full Core seven-case native baseline under Thread Sanitizer:6PASS/1FAIL. Genuine capture destruction re-enters original storage during native Combine cancellation and observes snapshotCount1, expected0. All other cases pass. Compiler sanitizer flag and loaded runtime are observed; no Thread Sanitizer data-race diagnostic emitted. Three separate Thread Performance Checker QoS warnings retained. Same corrected f5e209 fixture is frozen for candidate. Full exact executed test binary/xcresult/log/source70/3pins658 dependency sources and observed module products retained; no App/Services acceptance.','files':{name:meta for name,(path,meta) in entries.items()}}
 data=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
 packet=e/'original-handler-cancellation-baseline7-r2-native-red.tar.gz'
 assert not packet.exists()
 with tarfile.open(packet,'w:gz',compresslevel=1) as tar:
  for name,(path,meta) in entries.items():
   ti=tarfile.TarInfo(name);ti.mtime=int(path.lstat().st_mtime);ti.mode=stat.S_IMODE(path.lstat().st_mode)
   if 'symlink' in meta:ti.type=tarfile.SYMTYPE;ti.linkname=meta['symlink'];tar.addfile(ti)
   else:
    ti.size=meta['bytes']
    with path.open('rb') as f:tar.addfile(ti,f)
  ti=tarfile.TarInfo('manifest.json');ti.size=len(data);ti.mtime=0;tar.addfile(ti,io.BytesIO(data))
 with tarfile.open(packet,'r:gz') as tar:
  members=tar.getmembers();assert len(members)==len(entries)+1
  for item in members:
   if item.name=='manifest.json':assert tar.extractfile(item).read()==data;continue
   expected=manifest['files'][item.name]
   if 'sha256' in expected:assert item.isfile() and item.size==expected['bytes'] and hashlib.sha256(tar.extractfile(item).read()).hexdigest()==expected['sha256'],item.name
   else:assert item.issym() and item.linkname==expected['symlink'],item.name
 receipt={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'path':str(packet),'bytes':packet.stat().st_size,'sha256':sha(packet),'internal_manifest':'manifest.json','all_members_verified':True,'members':len(entries)+1,'head':start['source_head'],'status':'NATIVE_REENTRANT_STATE_FAILURE_RETAINED','native_exit':65,'tests_executed':7,'passed':6,'failed':1,'skipped':0,'actual_cases':cases,'source_input_count':len(start['source_before']),'dependency_count':len(start['dependencies_before']),'dependency_source_count':sum(len(v['source_files']) for v in start['dependencies_before'].values()),'partial_product_paths':observed,'executed_test_binary':{'path':str(native_binary),'sha256':sha(native_binary),'dwarfdump_uuid':uuid.stdout},'cache_reuse_allowed_after_this_complete_seal':True}
 (e/'baseline7-r2-packet.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(json.dumps({'packet':receipt,'observation':supplementary,'linkage':linkage}))
