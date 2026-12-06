import pathlib,platform,json,subprocess,hashlib,tarfile,io,os,datetime,fcntl,contextlib,stat,re
assert platform.node()=='109bcd84-6a7a-475f-9c53-0cf427912d04'
root=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a')
w=root/'file-download-lifecycle-candidate-r3';e=root/'file-download-lifecycle-evidence'
d=pathlib.Path('/Users/m1/caches/managed/derived/4ee751f99d99d279d094e0a8')
products=d/'Build/Products/Debug-maccatalyst'
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
with contextlib.ExitStack() as stack:
 for q in [e/'native-lane.lock',root/'handler-cancellation-evidence/native-lane.lock',root/'item-provider-cancellation-evidence/native-lane.lock',root/'item-provider-files-preservation-evidence/native-lane.lock',root/'server-configuration-preservation-evidence/native-lane.lock',root/'file-download-preservation-evidence/native-lane.lock',root/'url-identity-evidence/native-lane.lock',root/'quick-capture-storage-evidence/native-lane.lock',root/'defaults-preservation-evidence/native-lane.lock']:
  lock=stack.enter_context(open(q,'a'));fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 res=json.loads((e/'candidate20-r3-result.json').read_text());start=json.loads((e/'candidate20-r3-start.json').read_text())
 assert res['status']=='TERMINAL' and res['exit']==0 and not res['timed_out']
 assert res['summary']['totalTestCount']==20 and res['summary']['passedTests']==20 and res['summary']['failedTests']==0 and res['summary']['skippedTests']==0
 assert res['inputs_unchanged'] and res['dependencies_unchanged'] and res['pins_unchanged'] and res['uncompiled_callers_unchanged']
 assert subprocess.check_output(['git','-C',str(w),'rev-parse','HEAD'],text=True).strip()==start['source_head']=='e38187c24eca331e07af85fe77c9d1f7d0f38ba8'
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
 lp=pathlib.Path('/Users/m1/.local/state/mac-storage/leases/pinkha-next-file-download-lifecycle-255b921a-candidate20-r3.json')
 lv=json.loads(lp.read_text());assert lv['state']=='finished' and lv['exit_code']==0
 (e/'candidate20-r3-owned-closure.json').write_text(json.dumps({'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'kernel':closure,'lease':lv,'lease_sha256':sha(lp)},indent=2)+'\n')
 log=(e/'candidate20-r3-native.log').read_text()
 cases=[]
 def walk(value):
  if isinstance(value,dict):
   if value.get('nodeType')=='Test Case':cases.append({k:value.get(k) for k in ['nodeIdentifier','name','result','durationInSeconds']})
   for q in value.values():walk(q)
  elif isinstance(value,list):
   for q in value:walk(q)
 walk(json.loads((e/'candidate20-r3-test-tree.json').read_text()))
 assert len(cases)==20 and len({q['nodeIdentifier'] for q in cases})==20
 assert sum(q['result']=='Passed' for q in cases)==20 and all(q['result']=='Passed' for q in cases)
 failure_lines=[line for line in log.splitlines() if 'error:' in line]
 drain_failures=[line for line in failure_lines if any(x in line for x in ['Native server drain incomplete','Cleanup must observe','Native drain incomplete'])]
 assert not drain_failures,drain_failures
 assert not failure_lines,failure_lines
 baseline=json.loads((e/'baseline12-r2-start.json').read_text())
 changed=[path for path in sorted(start['source_before']) if start['source_before'][path]!=baseline['source_before'][path]]
 assert changed==['Anytype/Sources/PresentationLayer/FileDownloading flow/FileDownloading screen/FileDownloadingViewModel.swift','Anytype/Sources/PresentationLayer/FileDownloading flow/FileLoader/FileDownloader.swift']
 assert start['dependencies_before']==baseline['dependencies_before'] and start['uncompiled_callers_before']==baseline['uncompiled_callers_before']
 red=json.loads((e/'baseline12-r2-packet.json').read_text());assert sha(red['path'])==red['sha256']=='99a38b2e3e2e45ca492be96f9ec8fa67ca4cffc4a94b784290747c554f1afd1d'
 supplementary={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'raw_log_sha256':sha(e/'candidate20-r3-native.log'),'test_count':20,'passed':20,'failed':0,'failure_lines':failure_lines,'fixture_drain_failure_lines':drain_failures,'baseline_packet_sha256':red['sha256'],'sole_original_product_changes':changed,'observation':'Same corrected12 original URLSession/Network lifecycle fixtures and prior8 filesystem-preservation methods all pass20/20 in one native Catalyst cohort. Every2xx/redirect/emptydata/native connection controls preserved; real late callback after Cancel is rejected, errors never handed to original preview/picker, repeated close settles once, own native sessions invalidate and forwarding delegates retire. Real listener/every accepted connection and registered receive/send drain assertions all execute without failure. Full App/device/document picker remain unrun.'}
 (e/'candidate20-r3-acceptance-observation.json').write_text(json.dumps(supplementary,indent=2)+'\n')
 entries={}
 def tree(path,name):
  if path.is_symlink():entries[name]=(path,{'symlink':os.readlink(path)})
  elif path.is_file():entries[name]=(path,{'bytes':path.stat().st_size,'sha256':sha(path),'mtime':path.stat().st_mtime})
  elif path.is_dir():
   for q in sorted(path.iterdir()):tree(q,name+'/'+q.name)
 for q in sorted(e.iterdir()):
  if q.name.startswith('candidate20-r3') or q.name=='baseline12-r2-packet.json':tree(q,'evidence/'+q.name)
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
 manifest={'schema':'pinkha-original-file-download-lifecycle-native-pass-v1','phase':'candidate20-r3','head':start['source_head'],'native_exit':0,'tests_executed':20,'actual_summary':res['summary'],'actual_cases':cases,'source_inputs':start['source_before'],'source_bindings':start['source_bindings_before'],'dependencies':start['dependencies_before'],'original_lock_binding':start['original_lock_binding'],'uncompiled_callers':start['uncompiled_callers_before'],'owned_closure':closure,'partial_products_observed':observed,'optional_products_absent':absent,'linkage':linkage,'baseline_packet':red,'sole_changed_original_paths':changed,'outcome':'Actual original App-source component candidate20 PASS20/20: same corrected12 URLSession/Network methods plus original8 byte-preservation methods, no skip/warning. Corrected session/task/terminal state and HTTPnon2xx handoff policy are the sole2 product differences from actual baseline4PASS8FAIL; all86 measured inputs/5symlink targets and658 dependency sources/3pins stable. Full exact executed test binary, native result bundle/log, original module/resource products retained. No original fullApp/device/UIDocumentPicker qualification.','mtime_semantics':'Original fractional mtime retained in files metadata; tar regular member mtime int(original_mtime). Original symbolic linkname preserved; no hard links.','files':{name:meta for name,(path,meta) in entries.items()}}
 data=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
 packet=e/'original-file-download-lifecycle-candidate20-r3-native-pass.tar.gz'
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
 receipt={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'path':str(packet),'bytes':packet.stat().st_size,'sha256':sha(packet),'internal_manifest':'manifest.json','all_members_verified':True,'members':len(entries)+1,'head':start['source_head'],'status':'NATIVE_ORIGINAL_DOWNLOAD_LIFECYCLE_20_PASS','native_exit':0,'tests_executed':20,'passed':20,'failed':0,'skipped':0,'actual_cases':cases,'source_input_count':len(start['source_before']),'source_binding_count':len(start['source_bindings_before']),'dependency_count':len(start['dependencies_before']),'dependency_source_count':sum(len(v['source_files']) for v in start['dependencies_before'].values()),'partial_product_paths':observed,'executed_test_binary':{'path':str(native_binary),'sha256':sha(native_binary),'dwarfdump_uuid':uuid.stdout},'cache_reuse_allowed_after_this_complete_seal':True}
 (e/'candidate20-r3-packet.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(json.dumps({'packet':receipt,'fixture_drain_failures':drain_failures,'failed_assertions':len(failure_lines)}))
