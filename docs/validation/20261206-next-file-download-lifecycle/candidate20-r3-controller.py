import platform,subprocess,pathlib,json,os,hashlib,fcntl,resource,re,datetime,signal,contextlib,tarfile
assert platform.node()=='109bcd84-6a7a-475f-9c53-0cf427912d04'
root=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a')
w=root/'file-download-lifecycle-candidate-r3';e=root/'file-download-lifecycle-evidence'
c=w/'docs/validation/20261206-next-file-download-lifecycle/component'
d=pathlib.Path('/Users/m1/caches/managed/derived/4ee751f99d99d279d094e0a8')
s=pathlib.Path('/Users/m1/caches/managed/sources/4ee751f99d99d279d094e0a8')
p=pathlib.Path('/Users/m1/caches/managed/packages/1b12568e73eff681183286f8')
expected_head='e38187c24eca331e07af85fe77c9d1f7d0f38ba8'
expected_pins={'pulse':'c102aaa266ac69a26d08ee6861da710283988e3b','swift-log':'96a2f8a0fa41e9e09af4585e2724c4e825410b91','swift-protobuf':'c6fe6442e6a64250495669325044052e113e990c'}
expected_manifests={'Modules/AnytypeCore/Package.swift':'13bc9940e00ef48de2a7de92054afefb9467ec1a375e68896aa26d140673273a','Modules/Logger/Package.swift':'9698e55cd9c0aa0c69119471eed50b48119b4f27e2fa295ad5fa24245af9ed62','Modules/AppTarget/Package.swift':'db2098d5ec84d7bbf19871929b0b86706bb06a956aa77b097ab9c72796d19cf1','docs/validation/20261206-next-file-download-lifecycle/component/Package.swift':'12c1e26e18a5ae9e350de23e332e15e2d1e17fc96291b5d7b2671947ed3ea0fb'}
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(q):return hashlib.sha256(pathlib.Path(q).read_bytes()).hexdigest()
def run(a,cwd=None,timeout=25):return subprocess.run(a,cwd=cwd,text=True,capture_output=True,timeout=timeout)
def git(*a):
 r=run(['git','-C',str(w),*a]);assert r.returncode==0,r.stderr;return r.stdout
def source_inputs():
 paths=git('ls-files','Modules/AnytypeCore','Modules/Logger','Modules/AppTarget','Modules/Loc').splitlines()
 paths+=['Anytype/Sources/PresentationLayer/FileDownloading flow/FileLoader/FileDownloader.swift','Anytype/Sources/PresentationLayer/FileDownloading flow/FileDownloading screen/FileDownloadingViewModel.swift','Anytype/Sources/PresentationLayer/FileDownloading flow/FileDownloading screen/FileDownloadingModuleOutput.swift','AnyTypeTests/Services/FileDownloaderPreservationTests.swift','AnyTypeTests/Services/FileDownloadingLifecycleTests.swift','docs/validation/20261206-next-file-download-lifecycle/component/Package.swift','docs/validation/20261206-next-file-download-lifecycle/component/Sources/OriginalLocImport.swift','docs/validation/20261206-next-file-download-lifecycle/component/Package.resolved','Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved']
 return {q:sha(w/q) for q in sorted(set(paths))}
def bindings():
 out={}
 for path in sorted(list((c/'Sources').glob('*.swift'))+list((c/'Tests').glob('*.swift'))):
  if not path.is_symlink():continue
  target=path.resolve();target.relative_to(w)
  out[str(path.relative_to(w))]={'symlink':os.readlink(path),'target':str(target.relative_to(w)),'sha256':sha(target)}
 assert len(out)==5
 return out
def consumed_pins():
 lock=json.loads((c/'Package.resolved').read_text())
 actual={q['identity']:q['state']['revision'] for q in lock['pins']}
 assert actual==expected_pins,actual
 return {'pins':actual,'sha256':sha(c/'Package.resolved'),'version':lock['version'],'originHash':lock.get('originHash')}
def dependencies():
 dirs={q.name.casefold():q for q in (s/'checkouts').iterdir() if q.is_dir()}
 out={}
 for identity,revision in expected_pins.items():
  assert identity in dirs,(identity,sorted(dirs))
  cp=dirs[identity]
  head=run(['git','-C',str(cp),'rev-parse','HEAD'])
  status=run(['git','-C',str(cp),'status','--porcelain','--untracked-files=normal'])
  assert head.returncode==status.returncode==0 and head.stdout.strip()==revision and not status.stdout,(identity,head.stdout,status.stdout,head.stderr,status.stderr)
  listing=run(['git','-C',str(cp),'ls-files','--','*.swift','Package.resolved'])
  assert listing.returncode==0
  files={q:sha(cp/q) for q in listing.stdout.splitlines()}
  assert 'Package.swift' in files
  out[identity]={'path':str(cp),'head':revision,'status':'','source_files':files}
 return out
def callers():
 paths=['Anytype/Sources/PresentationLayer/Common/UIKit/ImageViewer/ImageViewer/Handlers/FilePreviewMediaHandler.swift','Anytype/Sources/PresentationLayer/FileDownloading flow/FileDownloadingCoordinator.swift']
 out={}
 for path in paths:
  r=run(['git','-C',str(w),'show','HEAD:'+path]);assert r.returncode==0,(path,r.stderr)
  out[path]=hashlib.sha256(r.stdout.encode()).hexdigest()
 return out
def process_inventory(phase):
 import ctypes
 assert os.getuid()==os.geteuid()==501
 header=pathlib.Path('/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/include/sys/proc_info.h')
 assert sha(header)=='e427fa96b348537b21552b9de71e01039410bcad2cedee5584c5e5fddafd70fc'
 h=header.read_text()
 for name,value in [('PROC_ALL_PIDS',1),('PROC_UID_ONLY',4),('PROC_RUID_ONLY',5)]:
  assert int(re.search(r'#define\s+'+name+r'\s+(\d+)',h).group(1))==value
 assert ctypes.sizeof(ctypes.c_int)==4
 lib=ctypes.CDLL('/usr/lib/libproc.dylib',use_errno=True)
 lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int];lib.proc_listpids.restype=ctypes.c_int
 system=ctypes.CDLL('/usr/lib/libSystem.B.dylib',use_errno=True)
 system.sysctlbyname.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.POINTER(ctypes.c_size_t),ctypes.c_void_p,ctypes.c_size_t];system.sysctlbyname.restype=ctypes.c_int
 def kernel(name):
  value=ctypes.c_int();size=ctypes.c_size_t(ctypes.sizeof(value))
  assert system.sysctlbyname(name.encode(),ctypes.byref(value),ctypes.byref(size),None,0)==0,(name,ctypes.get_errno())
  assert size.value==ctypes.sizeof(value);return value.value
 maximum=kernel('kern.maxproc');peruid=kernel('kern.maxprocperuid')
 assert 0<peruid<=maximum<1000000
 def pids(kind,info):
  requested=lib.proc_listpids(kind,info,None,0);assert requested>0,(kind,ctypes.get_errno())
  size=max(requested+4096,maximum*4+4096);assert size%4==0
  array=(ctypes.c_int*(size//4))()
  returned=lib.proc_listpids(kind,info,array,size)
  assert 0<returned<size and returned%4==0,(kind,returned,size,ctypes.get_errno())
  values=list(array)[:returned//4]
  assert len(values)==len(set(values)) and all(p>=0 for p in values)
  assert os.getpid() in values,(kind,'current controller PID absent')
  return {'pids':values,'count':len(values),'requested_bytes':requested,'allocated_bytes':size,'returned_bytes':returned,'complete':True}
 samples=[{'all':pids(1,0),'uid':pids(4,os.geteuid()),'ruid':pids(5,os.getuid())} for _ in range(2)]
 uid_pids=set().union(*(set(s['uid']['pids'])|set(s['ruid']['pids']) for s in samples))
 all_pids=set().union(*(set(s['all']['pids']) for s in samples))
 value={'at':now(),'api':'installed libproc.proc_listpids; read-only, no compiler/privilege/limit change','header_sha256':sha(header),'controller_pid':os.getpid(),'kern_maxproc':maximum,'kern_maxprocperuid':peruid,'rlimit':list(resource.getrlimit(resource.RLIMIT_NPROC)),'samples':samples,'effective_and_real_uid_union':len(uid_pids),'global_union':len(all_pids),'ownership_note':'Numeric inventory is not an absence-of-compiler assertion or foreign lease release.'}
 q=e/('candidate20-r3-process-'+phase+'.json');assert not q.exists();q.write_text(json.dumps(value,indent=2)+'\n')
 return {'path':str(q),'sha256':sha(q),'uid_processes':len(uid_pids),'global_processes':len(all_pids),'uid_limit':min(peruid,resource.getrlimit(resource.RLIMIT_NPROC)[0]),'global_limit':maximum}

def admission(phase):
 inventory=process_inventory(phase)
 mr=run(['/usr/bin/memory_pressure','-Q'],timeout=15);assert mr.returncode==0,mr.stderr
 percent=int(re.search(r'free percentage: (\d+)%',mr.stdout).group(1))
 total=int(run(['/usr/sbin/sysctl','-n','hw.memsize'],timeout=10).stdout)
 st=os.statvfs('/System/Volumes/Data');free=st.f_bavail*st.f_frsize
 leases=[];device_reservations=[]
 for lp in sorted(pathlib.Path('/Users/m1/.local/state/mac-storage/leases').glob('*.json')):
  lv=json.loads(lp.read_text())
  if lp==lease_path and lease is not None:
   assert lv.get('agent_id')=='agent-3f0aa566e5f5467cb3a39b8f30884658' and lv.get('pid')==os.getpid() and lv.get('source_head')==expected_head
   continue
  if str(lv.get('state',lv.get('status',''))).lower() in ['running','reserved','queued','building']:
   estimate=lv.get('estimate_incremental_bytes')
   if estimate is None:
    assert lv.get('exclusiveDeviceScope') is True and lv.get('schema')=='cherri-app109-owned-device-reservation/1',('unknown unbudgeted active lease',str(lp))
    device_reservations.append({'path':str(lp),'sha256':sha(lp),'uuid':lv.get('uuid'),'scope':'Protected actual device reservation; no simulator/device used or booted in this Catalyst component.'})
    continue
   assert isinstance(estimate,int) and estimate>=0
   leases.append({'path':str(lp),'sha256':sha(lp),'state':lv.get('state',lv.get('status')),'project':lv.get('project'),'pid':lv.get('pid'),'child_pid':lv.get('child_pid'),'estimate_incremental_bytes':estimate})
 live_disk=sum(v['estimate_incremental_bytes'] for v in leases)
 a={'at':now(),'phase':phase,'numeric_inventory':inventory,'live_leases':leases,'protected_device_reservations':device_reservations,'retained_lease_bytes':live_disk,'memory_free_percent':percent,'memory_total':total,'disk_free':free,'own_increment_memory':2*1024**3,'concurrent_memory':512*1024**2,'margin_memory':1536*1024**2,'own_increment_disk':2560*1024**2,'concurrent_disk':live_disk+340*1024**2,'archive_and_os_disk':4*1024**3,'own_process_forecast':100,'concurrent_process_margin':168,'simulator_boot':False,'budget_note':'Original component20 candidate after verified baseline seal:2.5GiB disk/2GiB RAM/100 processes, jobs1, real Catalyst. PDF reader actual terminal08:32:08 releases0.5/1/40; retains0.1GiB/128MiB custody. Research Core10 actual terminal08:20:17 retains0.2GiB/256MiB custody. Root no native,32MiB/128MiB source.160 shared headroom plus8 peer custody processes. All actual active foreign lease disk declarations retained without age release. Own exact controller lease counted only once. Numeric inventory never establishes foreign owner absence.'}
 a['fits']=inventory['uid_processes']+100+168<inventory['uid_limit'] and inventory['global_processes']+100+168<inventory['global_limit'] and total*percent/100>sum(a[k] for k in ['own_increment_memory','concurrent_memory','margin_memory']) and free>sum(a[k] for k in ['own_increment_disk','concurrent_disk','archive_and_os_disk'])
 q=e/('candidate20-r3-admission-'+phase+'.json');assert not q.exists();q.write_text(json.dumps(a,indent=2)+'\n')
 return a
lease_path=pathlib.Path('/Users/m1/.local/state/mac-storage/leases/pinkha-next-file-download-lifecycle-255b921a-candidate20-r3.json')
lease=None;children=[]
terminal={'status':'PREPARING','started':now(),'controller_pid':os.getpid(),'native_dispatched':False,'dependency_resolution_dispatched':False}
def phase(command,label,timeout):
 global lease
 logpath=e/('candidate20-r3-'+label+'.log');assert not logpath.exists()
 with logpath.open('w') as log:
  proc=subprocess.Popen(command,cwd=c,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  rec={'label':label,'pid':proc.pid,'command':command,'started':now(),'log':str(logpath)}
  children.append(rec);lease.update({'child_pid':proc.pid,'phase':label,'children':children})
  lease_path.write_text(json.dumps(lease,indent=2)+'\n')
  timed_out=False
  try:code=proc.wait(timeout=timeout)
  except subprocess.TimeoutExpired:
   timed_out=True;os.killpg(proc.pid,signal.SIGTERM)
   try:code=proc.wait(timeout=20)
   except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);code=proc.wait(timeout=10)
  rec.update({'exit':code,'timed_out':timed_out,'finished':now(),'log_sha256':sha(logpath)})
  (e/('candidate20-r3-'+label+'-phase.json')).write_text(json.dumps(rec,indent=2)+'\n')
  return rec
assert not (e/'candidate20-r3-result.json').exists()
try:
 with contextlib.ExitStack() as stack:
  for q in [e/'native-lane.lock',root/'handler-cancellation-evidence/native-lane.lock',root/'item-provider-cancellation-evidence/native-lane.lock',root/'item-provider-files-preservation-evidence/native-lane.lock',root/'server-configuration-preservation-evidence/native-lane.lock',root/'file-download-preservation-evidence/native-lane.lock',root/'url-identity-evidence/native-lane.lock',root/'quick-capture-storage-evidence/native-lane.lock',root/'defaults-preservation-evidence/native-lane.lock']:
   lock=stack.enter_context(open(q,'a'));fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  prior=root/'handler-cancellation-evidence'
  closed=json.loads((prior/'candidate7-r3-packet.json').read_text())
  assert closed['native_exit']==0 and closed['passed']==7 and closed['all_members_verified'] and closed['cache_reuse_allowed_after_this_complete_seal']
  assert sha(closed['path'])=='975d86cfca83aaca96009a1a98d99fd6d89bc27d0960c380b822c7534fec6297'
  old_lease=json.loads((lease_path.parent/'pinkha-next-handler-cancellation-255b921a-candidate7-r3.json').read_text())
  assert old_lease['state']=='finished' and all(not x['pid_exists'] and not x['group_exists'] for x in old_lease['owned_child_closure'])
  red=json.loads((e/'baseline12-r2-packet.json').read_text())
  assert red['native_exit']==65 and red['tests_executed']==12 and red['passed']==4 and red['failed']==8 and red['all_members_verified'] and red['cache_reuse_allowed_after_this_complete_seal']
  assert sha(red['path'])==red['sha256']=='99a38b2e3e2e45ca492be96f9ec8fa67ca4cffc4a94b784290747c554f1afd1d'
  red_lease=json.loads((lease_path.parent/'pinkha-next-file-download-lifecycle-255b921a-baseline12-r2.json').read_text())
  assert red_lease['state']=='finished' and all(not x['pid_exists'] and not x['group_exists'] for x in red_lease['owned_child_closure'])
  earlier=root/'file-download-preservation-evidence/original-component-candidate8-r5-catalyst.tar.gz'
  assert sha(earlier)=='72de2bee9b325405d33c3c5f5ae9c8f5374f1b52873e7c3d5a33f179044e65f6'
  assert d.exists() and s.exists(), 'Verified private derived/source cache is absent'
  r1=json.loads((e/'baseline12-r1-result.json').read_text())
  assert r1['status']=='CONTROLLER_FAILED' and not r1['native_dispatched'] and not r1['dependency_resolution_dispatched'] and not r1['children']
  a=admission('before-materialization')
  if not a['fits']:
   terminal.update({'status':'NO_DISPATCH','admission':a});raise SystemExit(0)
  assert not w.exists(),'New own source path already exists; inspect before reuse'
  bare=root/'repository.git';branch='codex/chatgpt-wave15-next-file-download-lifecycle-20261206'
  preparation=[]
  def own_git(args):
   r=run(['git',*args],timeout=60)
   preparation.append({'argv':['git',*args],'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
   assert r.returncode==0,r.stderr
   return r.stdout
  own_git(['--git-dir',str(bare),'fetch','origin','refs/heads/'+branch+':refs/remotes/origin/'+branch])
  assert own_git(['--git-dir',str(bare),'rev-parse','refs/remotes/origin/'+branch]).strip()==expected_head
  own_git(['--git-dir',str(bare),'worktree','add','--detach','--no-checkout',str(w),expected_head])
  own_git(['-C',str(w),'sparse-checkout','init','--no-cone'])
  sparse=['/Modules/AnytypeCore/','/Modules/Logger/','/Modules/AppTarget/','/Modules/Loc/','/Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved','/Anytype/Sources/PresentationLayer/FileDownloading flow/','/AnyTypeTests/Services/FileDownloaderPreservationTests.swift','/AnyTypeTests/Services/FileDownloadingLifecycleTests.swift','/docs/validation/20261206-next-file-download-lifecycle/']
  own_git(['-C',str(w),'sparse-checkout','set','--no-cone',*sparse])
  own_git(['-C',str(w),'checkout','--detach',expected_head])
  (e/'candidate20-r3-source-preparation.json').write_text(json.dumps({'at':now(),'commands':preparation,'sparse':sparse},indent=2)+'\n')
  assert git('rev-parse','HEAD').strip()==expected_head and not git('status','--porcelain')
  vm=w/'Anytype/Sources/PresentationLayer/FileDownloading flow/FileDownloading screen/FileDownloadingViewModel.swift'
  assert sha(vm)=='e3f52a90d7215053aacb3a2733e26b0905f6bec247ba49ff95f6cde00ff11824'
  tests=w/'AnyTypeTests/Services/FileDownloadingLifecycleTests.swift'
  assert sha(tests)=='efe709f09f30b68bc7d066e480d5c0ac23858966659cb2a1c05f70f43ea91a72'
  assert len(re.findall(r'func (test\w+)',tests.read_text()))==12
  assert sha(w/'AnyTypeTests/Services/FileDownloaderPreservationTests.swift')=='a18db44e14df3bcf08cdaf7c13aa7c7329abacd28aa139de8c85fbb6e50699a2'
  assert sha(w/'Anytype/Sources/PresentationLayer/FileDownloading flow/FileLoader/FileDownloader.swift')=='0d3d7675b3fdc98c3a8ba804d2c24e91cc3665bb4677559e6ffa4cf02a47356a'
  for path,digest in expected_manifests.items():assert sha(w/path)==digest,path
  app_path=w/'Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved'
  assert sha(app_path)=='3c30632004f2af9072f76d4cd8b4344a811027e8670cd2b6c500fc2c52d80cc9'
  app_pins={q['identity']:q['state']['revision'] for q in json.loads(app_path.read_text())['pins']}
  assert all(app_pins.get(k)==v for k,v in expected_pins.items())
  with tarfile.open(earlier,'r:gz') as tar:
   lock_member=tar.getmember('source/docs/validation/20261206-next-file-download-preservation/component/Package.resolved')
   assert lock_member.isfile()
   borrowed=tar.extractfile(lock_member).read()
  assert hashlib.sha256(borrowed).hexdigest()=='2f954cde7171de1a6db214e26feda761e986ac0e07b39f9ec2809a99dc30cbfd'
  old=json.loads(borrowed);assert {q['identity']:q['state']['revision'] for q in old['pins']}==expected_pins
  assert not (c/'Package.resolved').exists()
  (c/'Package.resolved').write_bytes(borrowed)
  (e/'candidate20-r3-original-consumed-package.resolved').write_bytes(borrowed)
  binding={'source_packet':str(earlier),'packet_sha256':sha(earlier),'member':lock_member.name,'sha256':hashlib.sha256(borrowed).hexdigest(),'originHash':old['originHash'],'same_original_component_manifest_sha256':sha(c/'Package.swift'),'current_original_app_lock_sha256':sha(app_path),'exact_consumed_revisions':expected_pins,'note':'Exact consumer lock from the independently sealed actual old8 Catalyst component packet. No handcrafted lock, manifest or range change; full original dependency graph. Resolver materialization will be retained and every revision compared.'}
  (e/'candidate20-r3-original-lock-binding.json').write_text(json.dumps(binding,indent=2)+'\n')
  # Reuse the already sealed private derived/source caches. The missing old
  # download cache is not recreated by guessed name: obtain a current exact
  # toolchain/dependency key from the installed original mac-storage planner.
  planner=pathlib.Path('/Users/m1/.local/bin/mac-storage')
  assert sha(planner)=='7c44295da9f650a6cebbc9fa155c2583592bf8b5da4aaf6a76301e47c4af8530'
  implementation=pathlib.Path('/Users/m1/.local/share/mac-storage/mac_storage.py')
  assert sha(implementation)=='612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9'
  plan_command=[str(planner),'plan','--workspace',str(w),'--project','Anytype / Pinkha','--profile','OriginalFileDownloadValidation-Lifecycle']
  for dp in [c/'Package.swift',c/'Package.resolved',w/'Modules/AnytypeCore/Package.swift',w/'Modules/Loc/Package.swift',w/'Modules/Logger/Package.swift',w/'Modules/AppTarget/Package.swift']:
   plan_command.extend(['--dependency-file',str(dp)])
  pr=run(plan_command,timeout=35)
  assert pr.returncode==0,(pr.stdout,pr.stderr)
  managed_plan=json.loads(pr.stdout);p=pathlib.Path(managed_plan['packages'])
  assert p.parent==pathlib.Path('/Users/m1/caches/managed/packages') and not p.is_symlink()
  prior_cache=json.loads((e/'baseline12-r2-managed-cache-binding.json').read_text())
  assert managed_plan['packages']==prior_cache['plan']['packages'] and managed_plan['package_key']==prior_cache['plan']['package_key']
  matching=[]
  for lp in sorted(lease_path.parent.glob('*.json')):
   lv=json.loads(lp.read_text())
   if str(lv.get('state',lv.get('status',''))).lower() in ['running','reserved','queued','building'] and lv.get('packages')==str(p):
    matching.append({'path':str(lp),'state':lv.get('state',lv.get('status')),'pid':lv.get('pid'),'agent_id':lv.get('agent_id')})
  assert not matching,('Managed package cache has an actual current owner',matching)
  package_lock=stack.enter_context(open(lease_path.parent.parent/'locks'/(managed_plan['package_key']+'.packages.lock'),'a'))
  fcntl.flock(package_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  open_files=None
  if p.exists():
   of=run(['/usr/sbin/lsof','-n','-Fpcfn','+D',str(p)],timeout=15)
   assert of.returncode in [0,1],of.stderr
   open_files={'exit':of.returncode,'stdout':of.stdout,'stderr':of.stderr}
   assert of.returncode==1 and not of.stdout,'Planned package cache has actual open handles'
  cache_binding={'at':now(),'planner_command':plan_command,'planner_sha256':sha(implementation),'plan':managed_plan,'preserved_private_derived':str(d),'preserved_private_sources':str(s),'old_missing_cache':'/Users/m1/caches/managed/packages/5c6a74b407fb0599192dc16c','current_package_cache_existed':p.exists(),'matching_active_leases':matching,'open_handles':open_files,'scope':'Exact original planner supplies new compatible download path; same owned derived/source4ee preserved. No foreign cleanup, lockfile/pin/manifest replacement, source move or substituted module.'}
  (e/'candidate20-r3-managed-cache-binding.json').write_text(json.dumps(cache_binding,indent=2)+'\n')
  a=admission('before-dependencies')
  if not a['fits']:
   terminal.update({'status':'NO_DISPATCH','admission':a});raise SystemExit(0)
  lease={'workspace':str(w),'project':'Anytype / Pinkha','agent_id':'agent-3f0aa566e5f5467cb3a39b8f30884658','run':'chat-f5a7a372d31b4181a25a185af4a8ccc8','profile':'OriginalFileDownloadValidation-LifecycleCandidate20-MacCatalyst','derived':str(d),'sources':str(s),'packages':str(p),'state':'running','pid':os.getpid(),'started':now(),'source_head':expected_head,'estimate_incremental_bytes':2560*1024**2,'estimate_incremental_memory_bytes':2*1024**3,'estimate_processes':100,'execution':'Two original App product corrections with same12 actual lifecycle tests plus original8 preservation, full original component/dependencies, real Catalyst, no simulator/App claim'}
  assert not lease_path.exists()
  with lease_path.open('x') as f:json.dump(lease,f,indent=2)
  p.mkdir(exist_ok=True)
  assert p.is_dir() and not p.is_symlink()
  opts=['-scheme','OriginalFileDownloadValidation','-derivedDataPath',str(d),'-clonedSourcePackagesDirPath',str(s),'-packageCachePath',str(p),'-disableAutomaticPackageResolution','-onlyUsePackageVersionsFromResolvedFile']
  resolve=['xcodebuild','-resolvePackageDependencies',*opts,'-jobs','1']
  terminal['dependency_resolution_dispatched']=True
  resolved=phase(resolve,'resolve',240)
  assert resolved['exit']==0 and not resolved['timed_out'],resolved
  before_pins=consumed_pins();before_deps=dependencies()
  a=admission('before-destination')
  if not a['fits']:
   terminal.update({'status':'NO_TEST_DISPATCH','admission':a});raise SystemExit(0)
  dc=['xcodebuild','-showdestinations',*opts]
  dr=run(dc,cwd=c,timeout=75);dt=dr.stdout+dr.stderr;(e/'candidate20-r3-destinations.log').write_text(dt)
  assert dr.returncode==0,dt[-5000:]
  choices=[z for z in dt.splitlines() if 'platform:macOS' in z and 'variant:Mac Catalyst' in z and 'arch:arm64' in z and 'placeholder' not in z and 'error:' not in z]
  assert choices,dt[-5000:]
  device=re.search(r'id:([^,} ]+)',choices[0]).group(1)
  destination='platform=macOS,variant=Mac Catalyst,arch=arm64,id='+device
  a=admission('before-test')
  if not a['fits']:
   terminal.update({'status':'NO_TEST_DISPATCH','admission':a});raise SystemExit(0)
  command=['xcodebuild','test',*opts,'-destination',destination,'-enableThreadSanitizer','NO','-jobs','1','-parallel-testing-enabled','NO','-test-timeouts-enabled','YES','-default-test-execution-time-allowance','60','-maximum-test-execution-time-allowance','120','-only-testing:OriginalFileDownloadValidationTests/FileDownloadingLifecycleTests','-only-testing:OriginalFileDownloadValidationTests/FileDownloaderPreservationTests','-resultBundlePath',str(e/'candidate20-r3.xcresult'),'CODE_SIGNING_ALLOWED=NO','OTHER_SWIFT_FLAGS=$(inherited) -j1']
  assert not (e/'candidate20-r3.xcresult').exists()
  before=source_inputs();before_callers=callers();before_bindings=bindings()
  red_start=json.loads((e/'baseline12-r2-start.json').read_text())
  assert set(before)==set(red_start['source_before'])
  differences=[path for path in sorted(before) if before[path]!=red_start['source_before'][path]]
  allowed_changes=['Anytype/Sources/PresentationLayer/FileDownloading flow/FileDownloading screen/FileDownloadingViewModel.swift','Anytype/Sources/PresentationLayer/FileDownloading flow/FileLoader/FileDownloader.swift']
  assert differences==allowed_changes,differences
  assert before_deps==red_start['dependencies_before'] and before_callers==red_start['uncompiled_callers_before']
  assert before_pins==red_start['package_lock_before']
  assert set(before_bindings)==set(red_start['source_bindings_before'])
  for path,meta in before_bindings.items():
   old=red_start['source_bindings_before'][path]
   assert meta['symlink']==old['symlink'] and meta['target']==old['target']
   if meta['target'] not in allowed_changes:assert meta==old
  (e/'candidate20-r3-baseline-source-comparison.json').write_text(json.dumps({'baseline_head':red_start['source_head'],'candidate_head':expected_head,'input_count':len(before),'sole_changed_original_paths':differences,'new12_and_prior8_fixtures_identical':True,'dependency_source_bindings_identical':True,'original_callers_identical':True,'actual_pins_identical':True},indent=2)+'\n')
  tool=run(['xcodebuild','-version'],timeout=15);compiler=run(['xcrun','swiftc','--version'],timeout=20)
  assert tool.returncode==compiler.returncode==0 and '27A266a' in tool.stdout
  start={'source_head':expected_head,'source_before':before,'source_bindings_before':before_bindings,'dependencies_before':before_deps,'uncompiled_callers_before':before_callers,'original_lock_binding':binding,'package_lock_before':before_pins,'command':command,'cwd':str(c),'started':now(),'admission':a,'destination_observed':choices[0],'destination_command':dc,'toolchain':tool.stdout,'swift_compiler':compiler.stdout,'controller_pid':os.getpid(),'expected_methods':20,'thread_sanitizer_requested':False,'scope':'Original App downloader lifecycle candidate20: same corrected native12 fixture as red2a1 and original8 preservation. Sole86-input differences are FileDownloader HTTPnon2xx rejection before delivery and FileDownloadingViewModel active-session/task/terminal-state ownership. Default SessionFactory, original move body, both original uncompiled callers,5symlink targets, all source/dependency pins unchanged; actual baseline4PASS8FAIL sealed. Genuine Foundation/Network/UIKit Catalyst, full original Core/Loc/Logger/AppTarget+3remote dependencies; no fabricated callback/session or fullApp/device/document-picker acceptance.'}
  (e/'candidate20-r3-start.json').write_text(json.dumps(start,indent=2)+'\n')
  terminal['native_dispatched']=True
  actual=phase(command,'native',600)
  after=source_inputs();after_deps=dependencies();after_callers=callers();after_pins=consumed_pins();after_bindings=bindings()
  terminal.update({k:v for k,v in start.items() if k not in ['source_before','dependencies_before','command','admission']})
  terminal.update({'status':'TERMINAL','pid':actual['pid'],'exit':actual['exit'],'timed_out':actual['timed_out'],'finished':now(),'input_count':len(before),'inputs_unchanged':before==after,'dependencies_unchanged':before_deps==after_deps,'uncompiled_callers_unchanged':before_callers==after_callers,'pins_unchanged':before_pins==after_pins,'source_bindings_unchanged':before_bindings==after_bindings,'log_sha256':actual['log_sha256']})
  if (e/'candidate20-r3.xcresult').exists():
   for query,suffix in [('summary','summary'),('tests','test-tree')]:
    xr=run(['xcrun','xcresulttool','get','test-results',query,'--path',str(e/'candidate20-r3.xcresult')],timeout=40)
    (e/('candidate20-r3-'+suffix+'.json')).write_text(xr.stdout if xr.returncode==0 else json.dumps({'exit':xr.returncode,'stdout':xr.stdout,'stderr':xr.stderr},indent=2))
    terminal[suffix+'_command_exit']=xr.returncode
    if query=='summary' and xr.returncode==0:terminal['summary']=json.loads(xr.stdout)
except SystemExit:pass
except BaseException as err:
 import traceback
 (e/'candidate20-r3-controller-error.txt').write_text(traceback.format_exc())
 terminal.update({'status':'CONTROLLER_FAILED','error_type':type(err).__name__,'error':str(err),'finished':now()})
finally:
 terminal['children']=children
 closure=[]
 for child in children:
  item={'label':child['label'],'pid':child['pid']}
  for field,kill in [('pid',os.kill),('group',os.killpg)]:
   try:kill(child['pid'],0);item[field+'_exists']=True
   except ProcessLookupError:item[field+'_exists']=False
  closure.append(item)
 terminal['owned_child_closure']=closure
 if lease is not None:
  lease.update({'state':'finished' if all(not x['pid_exists'] and not x['group_exists'] for x in closure) else 'held','finished':now(),'exit_code':terminal.get('exit'),'controller_status':terminal.get('status'),'children':children,'owned_child_closure':closure})
  lease_path.write_text(json.dumps(lease,indent=2)+'\n')
 (e/'candidate20-r3-result.json').write_text(json.dumps(terminal,indent=2)+'\n')
 print(json.dumps({k:v for k,v in terminal.items() if k not in ['summary','dependencies_before','source_before']}))
 if 'summary' in terminal:print(json.dumps({k:v for k,v in terminal['summary'].items() if k not in ['testFailures','devicesAndConfigurations','statistics']}))
