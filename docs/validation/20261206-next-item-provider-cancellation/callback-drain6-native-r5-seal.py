import pathlib,platform,json,subprocess,hashlib,tarfile,io,os,datetime,fcntl,contextlib,stat,re
assert platform.node()=='109bcd84-6a7a-475f-9c53-0cf427912d04'
root=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a')
w=root/'item-provider-callback-lifetime';e=root/'item-provider-cancellation-evidence'
d=pathlib.Path('/Users/m1/caches/managed/derived/4ee751f99d99d279d094e0a8/Build/Products/Debug-maccatalyst')
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
with contextlib.ExitStack() as stack:
 for q in [e/'native-lane.lock',root/'item-provider-files-preservation-evidence/native-lane.lock',root/'server-configuration-preservation-evidence/native-lane.lock',root/'file-download-preservation-evidence/native-lane.lock',root/'url-identity-evidence/native-lane.lock',root/'quick-capture-storage-evidence/native-lane.lock',root/'defaults-preservation-evidence/native-lane.lock']:
  lock=stack.enter_context(open(q,'a'));fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 res=json.loads((e/'callback-drain6-native-r5-result.json').read_text());start=json.loads((e/'callback-drain6-native-r5-start.json').read_text())
 assert res['status']=='TERMINAL' and res['exit']==0 and not res['timed_out']
 assert res['summary']['totalTestCount']==6 and res['summary']['failedTests']==0 and res['summary']['passedTests']==6 and res['summary']['skippedTests']==0
 assert res['inputs_unchanged'] and res['bindings_unchanged'] and res['uncompiled_callers_unchanged']
 assert (e/'original-provider-cancellation-callback-drain6-r3-catalyst.tar.gz').stat().st_size==111135440
 assert sha(e/'original-provider-cancellation-callback-drain6-r3-catalyst.tar.gz')=='6c208097db83721e7a46621bc306b130f70c205f9a0ba19457da7d45f5ad47d4'
 admission4=json.loads((e/'callback-drain6-native-r4-result.json').read_text())
 assert admission4['status']=='NO_DISPATCH' and not admission4['native_dispatched']
 assert subprocess.check_output(['git','-C',str(w),'rev-parse','HEAD'],text=True).strip()==start['source_head']=='c86d5df0c3bcfe53dd71a347155369a58a9fa52f'
 for p,h in start['source_before'].items():assert sha(w/p)==h,p
 cases=[]
 def walk(v):
  if isinstance(v,dict):
   if v.get('nodeType')=='Test Case':cases.append({k:v.get(k) for k in ['nodeIdentifier','name','result','durationInSeconds']})
   for x in v.values():walk(x)
  elif isinstance(v,list):
   for x in v:walk(x)
 walk(json.loads((e/'callback-drain6-native-r5-test-tree.json').read_text()))
 assert len(cases)==6 and len({c['nodeIdentifier'] for c in cases})==6
 assert sum(x['result']=='Passed' for x in cases)==6 and sum(x['result']=='Failed' for x in cases)==0
 assert all(x['nodeIdentifier'].startswith('NSItemProviderCallbackDrainTests/') for x in cases)
 closure={}
 for name,pid in [('native',res['pid']),('native_process_group',res['pid'])]:
  try:
   (os.killpg if name.endswith('group') else os.kill)(pid,0)
   closure[name]={'pid':pid,'exists':True}
  except ProcessLookupError:closure[name]={'pid':pid,'exists':False,'errno':'ESRCH'}
 assert all(not v['exists'] for v in closure.values()),closure
 lp=pathlib.Path('/Users/m1/.local/state/mac-storage/leases/pinkha-next-provider-cancellation-255b921a-callback-drain6-r5.json')
 lv=json.loads(lp.read_text());assert lv['state']=='finished' and lv['child_pid']==res['pid'] and lv['exit_code']==0
 (e/'callback-drain6-native-r5-owned-closure.json').write_text(json.dumps({'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'kernel':closure,'lease':lv,'lease_sha256':sha(lp)},indent=2)+'\n')
 native=d/'OriginalItemProviderFileValidationTests.xctest/Contents/MacOS/OriginalItemProviderFileValidationTests'
 assert native.is_file(),str(native)
 link=subprocess.run(['xcrun','otool','-L',str(native)],text=True,capture_output=True,timeout=20);assert link.returncode==0,link.stderr
 uuid=subprocess.run(['xcrun','dwarfdump','--uuid',str(native)],text=True,capture_output=True,timeout=20);assert uuid.returncode==0
 linkage={'binary_sha256':sha(native),'otool_L':link.stdout,'dwarfdump_uuid':uuid.stdout}
 (e/'callback-drain6-native-r5-framework-linkage.json').write_text(json.dumps(linkage,indent=2)+'\n')
 failures=[line for line in (e/'callback-drain6-native-r5.log').read_text().splitlines() if 'error:' in line or 'failed -' in line or 'XCTAssert' in line]
 (e/'callback-drain6-native-r5-failure-observation.json').write_text(json.dumps({'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'raw_log_sha256':sha(e/'callback-drain6-native-r5.log'),'failure_lines':failures},indent=2)+'\n')
 crash_records=[]
 entries={}
 def tree(p,name):
  if p.is_symlink():entries[name]=(p,{'symlink':os.readlink(p)})
  elif p.is_file():entries[name]=(p,{'bytes':p.stat().st_size,'sha256':sha(p)})
  elif p.is_dir():
   for q in sorted(p.iterdir()):tree(q,name+'/'+q.name)
 for p in sorted(e.iterdir()):
  if p.name.startswith('callback-drain6-native-r5') or p.name.startswith('callback-drain6-native-r4') or p.name.startswith('source-preparation'):tree(p,'evidence/'+p.name)
 for p in start['source_before']:tree(w/p,'source/'+p)
 for p in start['source_bindings_before']:tree(w/p,'source/'+p)
 names=['OriginalItemProviderFileValidation.o','OriginalItemProviderFileValidation.swiftmodule','OriginalItemProviderFileValidationTests.swiftmodule','OriginalItemProviderFileValidationTests.xctest','OriginalItemProviderFileValidationTests.xctest.dSYM']
 included=[];absent=[]
 for n in names:
  if (d/n).exists():tree(d/n,'products/'+n);included.append(n)
  else:absent.append(n)
 assert all(n in included for n in names if not n.endswith('.dSYM')),included
 manifest={'schema':'pinkha-original-item-provider-callback-lifetime-native-v1','phase':'callback-drain6-native-r5','head':res['source_head'],'native_exit':res['exit'],'actual_summary':res['summary'],'actual_cases':cases,'source_inputs':start['source_before'],'source_bindings':start['source_bindings_before'],'uncompiled_callers':start['uncompiled_callers_before'],'external_dependencies':[],'Foundation_header':start['Foundation_header'],'products_present':included,'optional_products_absent':absent,'outcome':'Actual corrected native6 PASS/0fail/0skip. Every real Foundation callback and production return is recorded; the real native completion closure lifetime sentinel retires only after explicit fixture-owned Task/provider/Progress release and native cleanup cancellation. Exact returned Progress and actual URL/error/bytes positive controls pass. No quiet window, synthesized callback, duplicate suppression or first-return-only drain. Original product/old7+9 remain byte-identical; old16 and red7/R3failure remain separate immutable packets. R4 NO_DISPATCH before source/cache/lease is included. Source5/bindings4/header/callers stable; exact native PID/process group closed. Deterministic mid-copy, natural lifetime without explicit cleanup cancellation, full App/paste/upload/device remain NOT_RUN.','files':{n:v for n,(p,v) in entries.items()}}
 data=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
 packet=e/'original-provider-cancellation-callback-drain6-r5-catalyst.tar.gz';assert not packet.exists()
 with tarfile.open(packet,'w:gz',compresslevel=1) as tar:
  for name,(p,v) in entries.items():
   ti=tarfile.TarInfo(name);ti.mtime=int(p.lstat().st_mtime);ti.mode=stat.S_IMODE(p.lstat().st_mode)
   if 'symlink' in v:ti.type=tarfile.SYMTYPE;ti.linkname=v['symlink'];tar.addfile(ti)
   else:
    ti.size=v['bytes']
    with p.open('rb') as f:tar.addfile(ti,f)
  ti=tarfile.TarInfo('manifest.json');ti.size=len(data);ti.mtime=0;tar.addfile(ti,io.BytesIO(data))
 with tarfile.open(packet,'r:gz') as tar:
  assert len(tar.getmembers())==len(entries)+1
  for m in tar.getmembers():
   if m.name=='manifest.json':assert tar.extractfile(m).read()==data;continue
   v=manifest['files'][m.name]
   if 'sha256' in v:assert m.isfile() and m.size==v['bytes'] and hashlib.sha256(tar.extractfile(m).read()).hexdigest()==v['sha256'],m.name
   else:assert m.issym() and m.linkname==v['symlink'],m.name
 receipt={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'path':str(packet),'bytes':packet.stat().st_size,'sha256':sha(packet),'internal_manifest':'manifest.json','all_members_verified':True,'members':len(entries)+1,'head':res['source_head'],'status':'NATIVE_CALLBACK_LIFETIME6_PASS','native_exit':res['exit'],'tests_executed':6,'passed':6,'failed':0,'skipped':0,'actual_cases':cases,'source_inputs':len(start['source_before']),'source_bindings':len(start['source_bindings_before']),'cache_reuse_allowed_only_after_this_seal':True}
 (e/'callback-drain6-native-r5-packet.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(json.dumps({'packet':receipt,'crash_reports':len(crash_records),'linkage':linkage}))
