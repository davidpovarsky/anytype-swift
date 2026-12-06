import platform,subprocess,pathlib,json,os,hashlib,fcntl,resource,re,datetime,signal,contextlib
assert platform.node()=='109bcd84-6a7a-475f-9c53-0cf427912d04'
root=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a')
w=root/'handler-cancellation-candidate-r3';e=root/'handler-cancellation-evidence';c=w/'Modules/AnytypeCore'
d=pathlib.Path('/Users/m1/caches/managed/derived/4ee751f99d99d279d094e0a8')
s=pathlib.Path('/Users/m1/caches/managed/sources/4ee751f99d99d279d094e0a8')
p=pathlib.Path('/Users/m1/caches/managed/packages/5c6a74b407fb0599192dc16c')
expected_head='d96af73e7a47502f14721b90587f5a87bd064f69'
expected_pins={'pulse':'c102aaa266ac69a26d08ee6861da710283988e3b','swift-log':'96a2f8a0fa41e9e09af4585e2724c4e825410b91','swift-protobuf':'c6fe6442e6a64250495669325044052e113e990c'}
expected_manifests={'Modules/AnytypeCore/Package.swift':'13bc9940e00ef48de2a7de92054afefb9467ec1a375e68896aa26d140673273a','Modules/Logger/Package.swift':'9698e55cd9c0aa0c69119471eed50b48119b4f27e2fa295ad5fa24245af9ed62','Modules/AppTarget/Package.swift':'db2098d5ec84d7bbf19871929b0b86706bb06a956aa77b097ab9c72796d19cf1'}
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(q):return hashlib.sha256(pathlib.Path(q).read_bytes()).hexdigest()
def run(a,cwd=None,timeout=25):return subprocess.run(a,cwd=cwd,text=True,capture_output=True,timeout=timeout)
def git(*a):
 r=run(['git','-C',str(w),*a]);assert r.returncode==0,r.stderr;return r.stdout
def source_inputs():
 paths=git('ls-files','Modules/AnytypeCore','Modules/Logger','Modules/AppTarget').splitlines()
 paths.extend(['Modules/AnytypeCore/Package.resolved','Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved'])
 return {q:sha(w/q) for q in sorted(set(paths))}
def consumed_pins():
 lock=json.loads((c/'Package.resolved').read_text())
 actual={q['identity']:q['state']['revision'] for q in lock['pins']}
 assert actual==expected_pins,actual
 return {'pins':actual,'sha256':sha(c/'Package.resolved'),'version':lock['version']}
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
 paths=['Modules/Services/Sources/Services/Notifications/NotificationsSubscriptionService.swift','Modules/Services/Sources/Services/Process/ProcessSubscriptionService.swift']
 return {path:hashlib.sha256(subprocess.check_output(['git','-C',str(w),'show','HEAD:'+path])).hexdigest() for path in paths}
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
 q=e/('candidate7-r3-process-'+phase+'.json');assert not q.exists();q.write_text(json.dumps(value,indent=2)+'\n')
 return {'path':str(q),'sha256':sha(q),'uid_processes':len(uid_pids),'global_processes':len(all_pids),'uid_limit':min(peruid,resource.getrlimit(resource.RLIMIT_NPROC)[0]),'global_limit':maximum}

def admission(phase):
 inventory=process_inventory(phase);uid=os.getuid();count=inventory['uid_processes']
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
    device_reservations.append({'path':str(lp),'sha256':sha(lp),'uuid':lv.get('uuid'),'scope':'Protected existing exclusive device reservation; no device is used or booted in this Catalyst run; not treated as released.'})
    continue
   assert isinstance(estimate,int) and estimate>=0
   leases.append({'path':str(lp),'sha256':sha(lp),'state':lv.get('state',lv.get('status')),'project':lv.get('project'),'pid':lv.get('pid'),'child_pid':lv.get('child_pid'),'estimate_incremental_bytes':estimate})
 live_disk=sum(v['estimate_incremental_bytes'] for v in leases)
 a={'live_leases':leases,'protected_device_reservations':device_reservations,'retained_lease_bytes':live_disk,'at':now(),'phase':phase,'uid':uid,'uid_processes':count,'limit':inventory['uid_limit'],'numeric_inventory':inventory,'memory_free_percent':percent,'memory_total':total,'disk_free':free,'own_increment_memory':2*1024**3,'concurrent_memory':1792*1024**2,'margin_memory':1536*1024**2,'own_increment_disk':2560*1024**2,'concurrent_disk':live_disk+2*1024**3+96*1024**2,'archive_and_os_disk':4*1024**3,'own_process_forecast':100,'concurrent_process_margin':249,'simulator_boot':False,'process_inventory':'Installed native libproc full-buffer ALL/UID/RUID; conservative union of two observations. Same installed native buffer guards;100 own+2 Research source+85 pending PDF cold4+2 root source+160 shared process headroom. Research native11/custody actually closed and retains64MiB disk/128MiB RAM/2 processes only; PDF now has separately announced pending original color4 cold2GiB disk/1.5GiB RAM/85; root source-only32MiB disk/128MiB RAM/2. All actual foreign leases retained. Own full original Core candidate plus Thread Sanitizer keeps the original conservative2.5GiB disk/2GiB RAM/100 process forecast despite already verified materialized3 dependencies. R1 actual zero-test compile failure is fully sealed in2460af85 before cache reuse. R2 actual unchanged-product seven-method baseline completed6PASS/1FAIL; candidate keeps identical f5e209 seven methods/29 assertions and changes only the private cell. Complete R2 native packet must be verified before this dispatch. Only this exact controller owned lease is counted once in the explicit own budget. No simulator. No foreign-process absence claim.'}
 a['fits']=count+100+249<a['limit'] and inventory['global_processes']+100+249<inventory['global_limit'] and total*percent/100>sum(a[k] for k in ['own_increment_memory','concurrent_memory','margin_memory']) and free>sum(a[k] for k in ['own_increment_disk','concurrent_disk','archive_and_os_disk'])
 (e/('candidate7-r3-admission-'+phase+'.json')).write_text(json.dumps(a,indent=2)+'\n')
 return a

lease_path=pathlib.Path('/Users/m1/.local/state/mac-storage/leases/pinkha-next-handler-cancellation-255b921a-candidate7-r3.json')
lease=None;children=[]
terminal={'status':'PREPARING','started':now(),'controller_pid':os.getpid(),'native_dispatched':False,'dependency_resolution_dispatched':False}
def phase(command,label,timeout):
 global lease
 logpath=e/('candidate7-r3-'+label+'.log')
 assert not logpath.exists(),str(logpath)
 with logpath.open('w') as log:
  proc=subprocess.Popen(command,cwd=c,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  rec={'label':label,'pid':proc.pid,'command':command,'started':now(),'log':str(logpath)}
  children.append(rec)
  lease.update({'child_pid':proc.pid,'phase':label,'children':children})
  lease_path.write_text(json.dumps(lease,indent=2)+'\n')
  timed_out=False
  try:code=proc.wait(timeout=timeout)
  except subprocess.TimeoutExpired:
   timed_out=True;os.killpg(proc.pid,signal.SIGTERM)
   try:code=proc.wait(timeout=20)
   except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);code=proc.wait(timeout=10)
  rec.update({'exit':code,'timed_out':timed_out,'finished':now(),'log_sha256':sha(logpath)})
  (e/('candidate7-r3-'+label+'-phase.json')).write_text(json.dumps(rec,indent=2)+'\n')
  return rec
assert not (e/'candidate7-r3-result.json').exists()
try:
 with contextlib.ExitStack() as stack:
  for q in [e/'native-lane.lock',root/'item-provider-cancellation-evidence/native-lane.lock',root/'item-provider-files-preservation-evidence/native-lane.lock',root/'server-configuration-preservation-evidence/native-lane.lock',root/'file-download-preservation-evidence/native-lane.lock',root/'url-identity-evidence/native-lane.lock',root/'quick-capture-storage-evidence/native-lane.lock',root/'defaults-preservation-evidence/native-lane.lock']:
   lock=stack.enter_context(open(q,'a'));fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  prior=root/'item-provider-cancellation-evidence'
  closed=json.loads((prior/'callback-drain6-native-r5-packet.json').read_text())
  assert closed['native_exit']==0 and closed['passed']==6 and closed['all_members_verified']
  assert sha(closed['path'])=='4b41ccfde0e3ef1931bed2488131b81491d4f30d5c52a149fe9f1f2995f94401'
  previous=json.loads((lease_path.parent/'pinkha-next-provider-cancellation-255b921a-callback-drain6-r5.json').read_text())
  assert previous['state']=='finished' and previous['agent_id']=='agent-3f0aa566e5f5467cb3a39b8f30884658'
  original_failure=json.loads((e/'baseline7-r1-packet.json').read_text())
  assert original_failure['compile_exit']==65 and original_failure['tests_executed']==0 and original_failure['all_members_verified']
  assert sha(original_failure['path'])=='2460af85086c92fbb08a8e0ad895b13b76db36ae202dcebd166d7e48d843cc52'
  old_lease=json.loads((lease_path.parent/'pinkha-next-handler-cancellation-255b921a-baseline7-r1.json').read_text())
  assert old_lease['state']=='finished' and all(not x['pid_exists'] and not x['group_exists'] for x in old_lease['owned_child_closure'])
  red=json.loads((e/'baseline7-r2-packet.json').read_text())
  assert red['native_exit']==65 and red['tests_executed']==7 and red['passed']==6 and red['failed']==1 and red['all_members_verified']
  assert sha(red['path'])=='cf4cb05688c8777107fa0d799f354bf005f5424f9c770f743112722c7ce6a863'
  red_lease=json.loads((lease_path.parent/'pinkha-next-handler-cancellation-255b921a-baseline7-r2.json').read_text())
  assert red_lease['state']=='finished' and all(not x['pid_exists'] and not x['group_exists'] for x in red_lease['owned_child_closure'])
  assert d.exists() and s.exists() and p.exists()
  assert not os.environ.get('TSAN_OPTIONS'),'Unexpected ambient sanitizer configuration'
  a=admission('before-materialization')
  if not a['fits']:
   terminal.update({'status':'NO_DISPATCH','admission':a});raise SystemExit(0)
  assert not w.exists(),'New baseline worktree already exists; inspect before reuse'
  bare=root/'repository.git';branch='codex/chatgpt-wave15-next-handler-cancellation-20261206'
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
  sparse=['/Modules/AnytypeCore/','/Modules/Logger/','/Modules/AppTarget/','/Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved','/docs/validation/20261206-next-handler-cancellation/']
  own_git(['-C',str(w),'sparse-checkout','set','--no-cone',*sparse])
  own_git(['-C',str(w),'checkout','--detach',expected_head])
  (e/'candidate7-r3-source-preparation.json').write_text(json.dumps({'at':now(),'commands':preparation,'sparse':sparse},indent=2)+'\n')
  assert git('rev-parse','HEAD').strip()==expected_head and not git('status','--porcelain')
  assert sha(c/'AnytypeCore/Utils/HandlerStorage.swift')=='ddd9240fe13fe5d3a993571258e963d7a252b534625f503df24141d764a6522e'
  tests=c/'Tests/AnytypeCoreTests/HandlerStorageCancellationTests.swift'
  assert sha(tests)=='f5e209d9636cabb13f6326a0fb2ce4d3a9b219b7d04061e743b47c8738158bf9'
  assert len(re.findall(r'func (test\w+)',tests.read_text()))==7
  for path,digest in expected_manifests.items():assert sha(w/path)==digest,path
  app_path=w/'Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved'
  assert sha(app_path)=='3c30632004f2af9072f76d4cd8b4344a811027e8670cd2b6c500fc2c52d80cc9'
  app_pins={q['identity']:q['state']['revision'] for q in json.loads(app_path.read_text())['pins']}
  assert all(app_pins.get(k)==v for k,v in expected_pins.items())
  native_lock=root/'url-identity/Modules/AnytypeCore/Package.resolved'
  borrowed=native_lock.read_bytes();old=json.loads(borrowed)
  assert {q['identity']:q['state']['revision'] for q in old['pins']}==expected_pins
  assert old['originHash']==sha(c/'Package.swift')
  assert not (c/'Package.resolved').exists()
  (c/'Package.resolved').write_bytes(borrowed)
  (e/'original-consumed-package.resolved').write_bytes(borrowed)
  binding={'source':str(native_lock),'sha256':sha(native_lock),'originHash':old['originHash'],'current_original_app_lock_sha256':sha(app_path),'exact_consumed_revisions':expected_pins,'note':'Reused genuine original Core consumer lock, same unchanged manifest. All three consumed revisions match current original App lock; no manifest/range/dependency substitution.'}
  (e/'candidate7-r3-original-lock-binding.json').write_text(json.dumps(binding,indent=2)+'\n')
  a=admission('before-dependencies')
  if not a['fits']:
   terminal.update({'status':'NO_DISPATCH','admission':a});raise SystemExit(0)
  lease={'workspace':str(w),'project':'Anytype / Pinkha','agent_id':'agent-3f0aa566e5f5467cb3a39b8f30884658','run':'chat-f5a7a372d31b4181a25a185af4a8ccc8','profile':'OriginalAnytypeCore-HandlerCancellationCandidate7-ThreadSanitizer-MacCatalyst','derived':str(d),'sources':str(s),'packages':str(p),'state':'running','pid':os.getpid(),'started':now(),'source_head':expected_head,'estimate_incremental_bytes':2560*1024**2,'estimate_incremental_memory_bytes':2*1024**3,'estimate_processes':100,'execution':'Full original Core candidate private-cell correction and same7 public-API fixtures, original3 dependencies, Thread Sanitizer, no simulator'}
  assert not lease_path.exists()
  with lease_path.open('x') as f:json.dump(lease,f,indent=2)
  opts=['-scheme','AnytypeCore','-derivedDataPath',str(d),'-clonedSourcePackagesDirPath',str(s),'-packageCachePath',str(p),'-disableAutomaticPackageResolution','-onlyUsePackageVersionsFromResolvedFile']
  resolve=['xcodebuild','-resolvePackageDependencies',*opts,'-jobs','1']
  terminal['dependency_resolution_dispatched']=True
  resolved=phase(resolve,'resolve',240)
  assert resolved['exit']==0 and not resolved['timed_out'],resolved
  before_pins=consumed_pins();before_deps=dependencies()
  a=admission('before-destination')
  if not a['fits']:
   terminal.update({'status':'NO_TEST_DISPATCH','admission':a});raise SystemExit(0)
  dc=['xcodebuild','-showdestinations',*opts]
  dr=run(dc,cwd=c,timeout=75);dt=dr.stdout+dr.stderr;(e/'candidate7-r3-destinations.log').write_text(dt)
  assert dr.returncode==0,dt[-5000:]
  choices=[z for z in dt.splitlines() if 'platform:macOS' in z and 'variant:Mac Catalyst' in z and 'arch:arm64' in z and 'placeholder' not in z and 'error:' not in z]
  assert choices,dt[-5000:]
  device=re.search(r'id:([^,} ]+)',choices[0]).group(1)
  destination='platform=macOS,variant=Mac Catalyst,arch=arm64,id='+device
  a=admission('before-test')
  if not a['fits']:
   terminal.update({'status':'NO_TEST_DISPATCH','admission':a});raise SystemExit(0)
  command=['xcodebuild','test',*opts,'-destination',destination,'-enableThreadSanitizer','YES','-jobs','1','-parallel-testing-enabled','NO','-test-timeouts-enabled','YES','-default-test-execution-time-allowance','30','-maximum-test-execution-time-allowance','60','-only-testing:AnytypeCoreTests/HandlerStorageCancellationTests','-resultBundlePath',str(e/'candidate7-r3.xcresult'),'CODE_SIGNING_ALLOWED=NO','OTHER_SWIFT_FLAGS=$(inherited) -j1']
  assert not (e/'candidate7-r3.xcresult').exists()
  before=source_inputs();before_callers=callers()
  baseline_start=json.loads((e/'baseline7-r2-start.json').read_text())
  assert set(before)==set(baseline_start['source_before'])
  differences=[path for path in sorted(before) if before[path]!=baseline_start['source_before'][path]]
  assert differences==['Modules/AnytypeCore/AnytypeCore/Utils/HandlerStorage.swift'],differences
  assert before_deps==baseline_start['dependencies_before'] and before_callers==baseline_start['uncompiled_callers_before']
  tool=run(['xcodebuild','-version'],timeout=15);compiler=run(['xcrun','swiftc','--version'],timeout=20)
  assert tool.returncode==compiler.returncode==0 and '27A266a' in tool.stdout
  start={'source_head':expected_head,'source_before':before,'dependencies_before':before_deps,'uncompiled_callers_before':before_callers,'original_lock_binding':binding,'package_lock_before':before_pins,'command':command,'cwd':str(c),'started':now(),'admission':a,'destination_observed':choices[0],'destination_command':dc,'toolchain':tool.stdout,'swift_compiler':compiler.stdout,'controller_pid':os.getpid(),'expected_methods':7,'thread_sanitizer_requested':True,'scope':'Full original AnytypeCore candidate with ONLY private CancellableHandler optional-state lock/retained-clear change. Same corrected f5e209 fixture seven scenarios/29 assertions as actual R2 baseline6PASS1FAIL; original Logger/AppTarget and exact3 remote pins. All70 input hashes must equal R2 except this sole product path; dependencies and original uncompiled consumers match exactly. R1 fixture compile failure and R2 red native packets retained. No fake model/service or extracted private cell. Thread Sanitizer source/runtime failure will be recorded literally; no App/Services/general race-freedom acceptance.'}
  (e/'candidate7-r3-start.json').write_text(json.dumps(start,indent=2)+'\n')
  terminal['native_dispatched']=True
  actual=phase(command,'native',600)
  after=source_inputs();after_deps=dependencies();after_callers=callers();after_pins=consumed_pins()
  terminal.update({k:v for k,v in start.items() if k not in ['source_before','dependencies_before','command','admission']})
  terminal.update({'status':'TERMINAL','pid':actual['pid'],'exit':actual['exit'],'timed_out':actual['timed_out'],'finished':now(),'input_count':len(before),'inputs_unchanged':before==after,'dependencies_unchanged':before_deps==after_deps,'uncompiled_callers_unchanged':before_callers==after_callers,'pins_unchanged':before_pins==after_pins,'log_sha256':actual['log_sha256']})
  log=(e/'candidate7-r3-native.log').read_text()
  terminal['sanitizer_observation']={'compile_sanitize_thread_flag_observed':('-sanitize=thread' in log or '-sanitize\\=thread' in log),'runtime_warning_lines':[x for x in log.splitlines() if 'WARNING: ThreadSanitizer' in x or 'SUMMARY: ThreadSanitizer' in x or 'Swift access race' in x]}
  if (e/'candidate7-r3.xcresult').exists():
   for query,suffix in [('summary','summary'),('tests','test-tree')]:
    xr=run(['xcrun','xcresulttool','get','test-results',query,'--path',str(e/'candidate7-r3.xcresult')],timeout=40)
    (e/('candidate7-r3-'+suffix+'.json')).write_text(xr.stdout if xr.returncode==0 else json.dumps({'exit':xr.returncode,'stdout':xr.stdout,'stderr':xr.stderr},indent=2))
    terminal[suffix+'_command_exit']=xr.returncode
    if query=='summary' and xr.returncode==0:terminal['summary']=json.loads(xr.stdout)
except SystemExit:pass
except BaseException as err:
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
 (e/'candidate7-r3-result.json').write_text(json.dumps(terminal,indent=2)+'\n')
 print(json.dumps({k:v for k,v in terminal.items() if k not in ['summary','dependencies_before','source_before']}))
 if 'summary' in terminal:print(json.dumps({k:v for k,v in terminal['summary'].items() if k not in ['testFailures','devicesAndConfigurations','statistics']}))
