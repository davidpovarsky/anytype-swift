import pathlib,platform,json,subprocess,hashlib,tarfile,io,os,datetime,fcntl,contextlib,stat,re
assert platform.node()=='109bcd84-6a7a-475f-9c53-0cf427912d04'
root=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a')
w=root/'file-download-lifecycle-baseline-r2';e=root/'file-download-lifecycle-evidence'
d=pathlib.Path('/Users/m1/caches/managed/derived/4ee751f99d99d279d094e0a8')
products=d/'Build/Products/Debug-maccatalyst'
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
with contextlib.ExitStack() as stack:
 for q in [e/'native-lane.lock',root/'handler-cancellation-evidence/native-lane.lock',root/'item-provider-cancellation-evidence/native-lane.lock',root/'item-provider-files-preservation-evidence/native-lane.lock',root/'server-configuration-preservation-evidence/native-lane.lock',root/'file-download-preservation-evidence/native-lane.lock',root/'url-identity-evidence/native-lane.lock',root/'quick-capture-storage-evidence/native-lane.lock',root/'defaults-preservation-evidence/native-lane.lock']:
  lock=stack.enter_context(open(q,'a'));fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 res=json.loads((e/'baseline12-r2-result.json').read_text());start=json.loads((e/'baseline12-r2-start.json').read_text())
 assert res['status']=='TERMINAL' and res['exit']==65 and not res['timed_out']
 assert res['summary']['totalTestCount']==12 and res['summary']['passedTests']==4 and res['summary']['failedTests']==8 and res['summary']['skippedTests']==0
 assert res['inputs_unchanged'] and res['dependencies_unchanged'] and res['pins_unchanged'] and res['uncompiled_callers_unchanged']
 assert subprocess.check_output(['git','-C',str(w),'rev-parse','HEAD'],text=True).strip()==start['source_head']=='2a1fc2a148d47088445ec4e53601ed4a305dff78'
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
 lp=pathlib.Path('/Users/m1/.local/state/mac-storage/leases/pinkha-next-file-download-lifecycle-255b921a-baseline12-r2.json')
 lv=json.loads(lp.read_text());assert lv['state']=='finished' and lv['exit_code']==65
 (e/'baseline12-r2-owned-closure.json').write_text(json.dumps({'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'kernel':closure,'lease':lv,'lease_sha256':sha(lp)},indent=2)+'\n')
 log=(e/'baseline12-r2-native.log').read_text()
 cases=[]
 def walk(value):
  if isinstance(value,dict):
   if value.get('nodeType')=='Test Case':cases.append({k:value.get(k) for k in ['nodeIdentifier','name','result','durationInSeconds']})
   for q in value.values():walk(q)
  elif isinstance(value,list):
   for q in value:walk(q)
 walk(json.loads((e/'baseline12-r2-test-tree.json').read_text()))
 assert len(cases)==12 and len({q['nodeIdentifier'] for q in cases})==12
 assert sum(q['result']=='Passed' for q in cases)==4 and sum(q['result']=='Failed' for q in cases)==8
 failure_lines=[line for line in log.splitlines() if 'error:' in line]
 drain_failures=[line for line in failure_lines if any(x in line for x in ['Native server drain incomplete','Cleanup must observe','Native drain incomplete'])]
 assert not drain_failures,drain_failures
 supplementary={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'raw_log_sha256':sha(e/'baseline12-r2-native.log'),'test_count':12,'passed':4,'failed':8,'failure_lines':failure_lines,'fixture_drain_failure_lines':drain_failures,'observation':'Real unchanged original lifecycle behavior fails eight methods: late real finish publishes after Cancel; late progress mutates; benign native invalidation makes success error; shared data path returns HTTP error bytes; duplicate close; HTTP error download handoff; sessions do not self-invalidate/release delegate. Four native controls pass: every tested2xx/data and empty payload, native download2xx/exact Unicode filename and bytes, native redirect, actual transport failure. Corrected server/session/delegate drain assertions report no failure. All original12 bodies and prior8 fixture retained unchanged.'}
 (e/'baseline12-r2-failure-observation.json').write_text(json.dumps(supplementary,indent=2)+'\n')
 entries={}
 def tree(path,name):
  if path.is_symlink():entries[name]=(path,{'symlink':os.readlink(path)})
  elif path.is_file():entries[name]=(path,{'bytes':path.stat().st_size,'sha256':sha(path),'mtime':path.stat().st_mtime})
  elif path.is_dir():
   for q in sorted(path.iterdir()):tree(q,name+'/'+q.name)
 for q in sorted(e.iterdir()):
  if q.name.startswith(('baseline12-r1','baseline12-r2')) or q.name=='original-consumed-package.resolved':tree(q,'evidence/'+q.name)
 for path in start['source_before']:tree(w/path,'source/'+path)
 for path,binding in start['source_bindings_before'].items():
  link=w/path
  assert link.is_symlink() and os.readlink(link)==binding['symlink'] and sha(link.resolve())==binding['sha256']
  tree(link,'source/'+path)
 for identity,dep in start['dependencies_before'].items():
  for path in dep['source_files']:tree(pathlib.Path(dep['path'])/path,'dependencies/'+identity+'/'+path)
 modules=['OriginalFileDownloadValidation','AnytypeCore','Loc','Logger','AppTarget','Pulse','PulseUI','PulseProxy','Logging','SwiftProtobuf']
 observed=[];absent=[]
 for name in modules:
  for suffix in ['.o','.swiftmodule']:
   q=products/(name+suffix)
   if q.exists():tree(q,'partial-products/'+name+suffix);observed.append(str(q))
   else:absent.append(str(q))
  q=products/'PackageFrameworks'/(name+'.framework')
  if q.exists():tree(q,'partial-products/PackageFrameworks/'+name+'.framework');observed.append(str(q))
 for name in ['OriginalFileDownloadValidationTests.xctest','OriginalFileDownloadValidationTests.xctest.dSYM']:
  q=products/name
  if q.exists():tree(q,'products/'+name);observed.append(str(q))
  else:absent.append(str(q))
 native_binary=products/'OriginalFileDownloadValidationTests.xctest/Contents/MacOS/OriginalFileDownloadValidationTests'
 assert native_binary.is_file()
 q=products/'OriginalFileDownloadValidationTests.swiftmodule'
 if q.exists():tree(q,'partial-products/OriginalFileDownloadValidationTests.swiftmodule');observed.append(str(q))
 for q in sorted(products.glob('*.bundle')):
  if q.name.startswith(('Loc_','Logger_','Pulse_','OriginalFileDownloadValidation_')):
   tree(q,'resource-bundles/'+q.name);observed.append(str(q))
 folder=d/'Build/Intermediates.noindex/OriginalFileDownloadValidation.build/Debug-maccatalyst'
 for q in folder.rglob('*SwiftFileList'):
  tree(q,'partial-intermediates/'+str(q.relative_to(folder)))
 for q in folder.rglob('*OutputFileMap.json'):
  tree(q,'partial-intermediates/'+str(q.relative_to(folder)))
 linkage={}
 for name in ['OriginalFileDownloadValidation','AnytypeCore','Loc','Logger','OriginalFileDownloadValidationTests']:
  binary=native_binary if name=='OriginalFileDownloadValidationTests' else products/'PackageFrameworks'/(name+'.framework')/name
  if binary.is_file():
   r=subprocess.run(['xcrun','otool','-L',str(binary)],text=True,capture_output=True,timeout=20)
   linkage[name]={'path':str(binary),'sha256':sha(binary),'exit':r.returncode,'otool_L':r.stdout,'stderr':r.stderr}
 uuid=subprocess.run(['xcrun','dwarfdump','--uuid',str(native_binary)],text=True,capture_output=True,timeout=20);assert uuid.returncode==0
 linkage['OriginalFileDownloadValidationTests']['dwarfdump_uuid']=uuid.stdout
 manifest={'schema':'pinkha-original-file-download-lifecycle-native-red-v1','phase':'baseline12-r2','head':start['source_head'],'native_exit':65,'tests_executed':12,'actual_summary':res['summary'],'actual_cases':cases,'source_inputs':start['source_before'],'source_bindings':start['source_bindings_before'],'dependencies':start['dependencies_before'],'original_lock_binding':start['original_lock_binding'],'uncompiled_callers':start['uncompiled_callers_before'],'owned_closure':closure,'partial_products_observed':observed,'optional_products_absent':absent,'linkage':linkage,'outcome':'Actual original App-source component baseline12:4PASS/8FAIL, corrected real listener/every connection/send-receive/session/delegate drain; no drain assertion failures. Genuine UIKit/Foundation/Network, full original Core/Loc/Logger/AppTarget and3remote pins;86 inputs+5 original-source/test symlinks+658 dependency sources stable. Real original HTTP error-body/cancel/repeated-close/session-retention failures are retained. All12 assertion bodies and prior8 unchanged; firstR1 only controller0tests on missing download cache retained. Complete executed test bundle/log/xcresult/module/resource bytes preserved. No full App, UIDocumentPicker or device acceptance.','mtime_semantics':'Original fractional mtime is retained in files metadata; tar regular member mtime is int(original_mtime), matching the actual builder. Symbolic links retain original linkname; no hard links.','files':{name:meta for name,(path,meta) in entries.items()}}
 data=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
 packet=e/'original-file-download-lifecycle-baseline12-r2-native-red.tar.gz'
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
 receipt={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'path':str(packet),'bytes':packet.stat().st_size,'sha256':sha(packet),'internal_manifest':'manifest.json','all_members_verified':True,'members':len(entries)+1,'head':start['source_head'],'status':'NATIVE_ORIGINAL_DOWNLOAD_LIFECYCLE_4_PASS_8_FAIL_RETAINED','native_exit':65,'tests_executed':12,'passed':4,'failed':8,'skipped':0,'actual_cases':cases,'source_input_count':len(start['source_before']),'source_binding_count':len(start['source_bindings_before']),'dependency_count':len(start['dependencies_before']),'dependency_source_count':sum(len(v['source_files']) for v in start['dependencies_before'].values()),'partial_product_paths':observed,'executed_test_binary':{'path':str(native_binary),'sha256':sha(native_binary),'dwarfdump_uuid':uuid.stdout},'cache_reuse_allowed_after_this_complete_seal':True}
 (e/'baseline12-r2-packet.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(json.dumps({'packet':receipt,'fixture_drain_failures':drain_failures,'failed_assertions':len(failure_lines)}))
