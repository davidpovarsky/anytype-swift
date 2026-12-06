import platform,subprocess,pathlib,json,os,hashlib,fcntl,resource,re,datetime,signal,contextlib
assert platform.node()=='109bcd84-6a7a-475f-9c53-0cf427912d04'
root=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a');w=root/'item-provider-callback-lifetime';e=root/'item-provider-cancellation-evidence';c=w/'docs/validation/20261206-next-item-provider-cancellation/component'
d=pathlib.Path('/Users/m1/caches/managed/derived/4ee751f99d99d279d094e0a8');s=pathlib.Path('/Users/m1/caches/managed/sources/4ee751f99d99d279d094e0a8');p=pathlib.Path('/Users/m1/caches/managed/packages/5c6a74b407fb0599192dc16c')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def run(a,cwd=None,timeout=25):return subprocess.run(a,cwd=cwd,text=True,capture_output=True,timeout=timeout)
def git(*a):
 r=run(['git','-C',str(w),*a]);assert r.returncode==0,r.stderr;return r.stdout
def inputs():
 paths=['Anytype/Sources/ServiceLayer/Block/File/Models/NSItemProvider+Async.swift','AnyTypeTests/Services/NSItemProviderFilePreservationTests.swift','AnyTypeTests/Services/NSItemProviderCancellationTests.swift','AnyTypeTests/Services/NSItemProviderCallbackDrainTests.swift','docs/validation/20261206-next-item-provider-cancellation/component/Package.swift']
 return {q:sha(w/q) for q in sorted(paths)}
def bindings():
 out={}
 for path in sorted(list((c/'Sources').glob('*.swift'))+list((c/'Tests').glob('*.swift'))):
  assert path.is_symlink(),str(path)
  target=path.resolve();target.relative_to(w)
  out[str(path.relative_to(w))]={'symlink':os.readlink(path),'target':str(target.relative_to(w)),'sha256':sha(target)}
 assert len(out)==4
 return out
def preserved_callers():
 out={}
 for path in ['Anytype/Sources/ServiceLayer/Block/File/FileActionsService.swift','Anytype/Sources/ServiceLayer/Block/Pastboard/Operations/PasteboardTask.swift']:
  r=subprocess.run(['git','-C',str(w),'show','HEAD:'+path],capture_output=True,timeout=20);assert r.returncode==0
  out[path]=hashlib.sha256(r.stdout).hexdigest()
 return out
def package_lock():
 path=c/'Package.resolved'
 if not path.exists():return {'present':False,'external_pins':[]}
 v=json.loads(path.read_text());assert v.get('pins',[])==[],v
 return {'present':True,'sha256':sha(path),'external_pins':[]}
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
 q=e/('callback-drain6-native-r5-process-'+phase+'.json');assert not q.exists();q.write_text(json.dumps(value,indent=2)+'\n')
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
  if str(lv.get('state',lv.get('status',''))).lower() in ['running','reserved','queued','building']:
   estimate=lv.get('estimate_incremental_bytes')
   if estimate is None:
    assert lv.get('exclusiveDeviceScope') is True and lv.get('schema')=='cherri-app109-owned-device-reservation/1',('unknown unbudgeted active lease',str(lp))
    device_reservations.append({'path':str(lp),'sha256':sha(lp),'uuid':lv.get('uuid'),'scope':'Protected existing exclusive device reservation; no device is used or booted in this Catalyst run; not treated as released.'})
    continue
   assert isinstance(estimate,int) and estimate>=0
   leases.append({'path':str(lp),'sha256':sha(lp),'state':lv.get('state',lv.get('status')),'project':lv.get('project'),'pid':lv.get('pid'),'child_pid':lv.get('child_pid'),'estimate_incremental_bytes':estimate})
 live_disk=sum(v['estimate_incremental_bytes'] for v in leases)
 a={'live_leases':leases,'protected_device_reservations':device_reservations,'retained_lease_bytes':live_disk,'at':now(),'phase':phase,'uid':uid,'uid_processes':count,'limit':inventory['uid_limit'],'numeric_inventory':inventory,'memory_free_percent':percent,'memory_total':total,'disk_free':free,'own_increment_memory':1024**3,'concurrent_memory':384*1024**2,'margin_memory':1536*1024**2,'own_increment_disk':512*1024**2,'concurrent_disk':live_disk+237*1024**2,'archive_and_os_disk':4*1024**3,'own_process_forecast':40,'concurrent_process_margin':166,'simulator_boot':False,'process_inventory':'Installed native libproc full-buffer ALL/UID/RUID; conservative union of two observations. Same native buffer guards;40 own+4 Research custody+2 root source+160 shared process headroom. Research cold Drop11 actually closed07:15:36 and retains0.2GiB disk/256MiB RAM/4 processes for custody; PDF native closed07:09:03 and final sealing forecast released07:16:50, no pending PDF native. Root source-only32MiB disk/128MiB RAM/2 retained. All actual live foreign leases retained; custody disk forecast is additional. Root archive/native forecast released. R4 recorded NO_DISPATCH before materialization at07:15:02 because the then-active shared RAM forecast did not fit; this successor follows the concrete peer closures, not reduced shared/OS margins. Current numeric/memory/disk/leases recomputed here. No simulator. No foreign-process absence claim.'}
 a['fits']=count+40+166<a['limit'] and inventory['global_processes']+40+166<inventory['global_limit'] and total*percent/100>sum(a[k] for k in ['own_increment_memory','concurrent_memory','margin_memory']) and free>sum(a[k] for k in ['own_increment_disk','concurrent_disk','archive_and_os_disk'])
 (e/('callback-drain6-native-r5-admission-'+phase+'.json')).write_text(json.dumps(a,indent=2)+'\n')
 return a

lease_path=pathlib.Path('/Users/m1/.local/state/mac-storage/leases/pinkha-next-provider-cancellation-255b921a-callback-drain6-r5.json')
lease=None
terminal={'status':'PREPARING','started':now(),'controller_pid':os.getpid(),'native_dispatched':False}
assert not (e/'callback-drain6-native-r5-result.json').exists()
try:
 with contextlib.ExitStack() as stack:
  for q in [e/'native-lane.lock',root/'item-provider-files-preservation-evidence/native-lane.lock',root/'server-configuration-preservation-evidence/native-lane.lock',root/'file-download-preservation-evidence/native-lane.lock',root/'url-identity-evidence/native-lane.lock',root/'quick-capture-storage-evidence/native-lane.lock',root/'defaults-preservation-evidence/native-lane.lock']:
   lock=stack.enter_context(open(q,'a'));fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  prior=json.loads((e/'baseline7-native-r1-packet.json').read_text())
  assert prior['native_exit']==65 and prior['passed']==3 and prior['failed']==4 and prior['all_members_verified']
  assert sha(prior['path'])=='4642c0f564d3505493bb419897b3c65b90c7fafa3ce11826286e429520d3f030'
  raw16=json.loads((e/'candidate16-native-r2-packet.json').read_text())
  assert raw16['native_exit']==0 and raw16['passed']==16 and raw16['failed']==0 and raw16['all_members_verified']
  assert sha(raw16['path'])=='e01dbf19190dcc635eccb08867b54bfc712511040a2ea89cc5f4b090ed9b606b'
  r3_path=e/'original-provider-cancellation-callback-drain6-r3-catalyst.tar.gz'
  assert r3_path.stat().st_size==111135440 and sha(r3_path)=='6c208097db83721e7a46621bc306b130f70c205f9a0ba19457da7d45f5ad47d4'
  assert d.exists() and s.exists() and p.exists(),'Own cache paths must be observed, not assumed/reconstructed'
  for old in ['pinkha-next-provider-cancellation-255b921a-baseline7-r1.json','pinkha-next-provider-cancellation-255b921a-candidate16-r2.json','pinkha-next-provider-cancellation-255b921a-callback-drain6-r3.json']:
   closed=json.loads((lease_path.parent/old).read_text())
   assert closed['state']=='finished' and closed['agent_id']=='agent-3f0aa566e5f5467cb3a39b8f30884658'
  prior_admission=json.loads((e/'callback-drain6-native-r4-result.json').read_text())
  assert prior_admission['status']=='NO_DISPATCH' and prior_admission['native_dispatched'] is False
  assert not (lease_path.parent/'pinkha-next-provider-cancellation-255b921a-callback-drain6-r4.json').exists()
  a=admission('before-materialization')
  if not a['fits']:
   terminal.update({'status':'NO_DISPATCH','admission':a});raise SystemExit(0)
  assert not w.exists(),'New callback-fence source path already exists; inspect before any reuse'
  bare=root/'repository.git';branch='codex/chatgpt-wave15-next-item-provider-callback-lifetime-20261206';expected='c86d5df0c3bcfe53dd71a347155369a58a9fa52f'
  preparation=[]
  def own_git(args):
   r=run(['git',*args],timeout=45)
   preparation.append({'argv':['git',*args],'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
   assert r.returncode==0,r.stderr
   return r.stdout
  own_git(['--git-dir',str(bare),'fetch','origin','refs/heads/'+branch+':refs/remotes/origin/'+branch])
  assert own_git(['--git-dir',str(bare),'rev-parse','refs/remotes/origin/'+branch]).strip()==expected
  own_git(['--git-dir',str(bare),'worktree','add','--detach','--no-checkout',str(w),expected])
  own_git(['-C',str(w),'sparse-checkout','init','--no-cone'])
  sparse=['/Anytype/Sources/ServiceLayer/Block/File/Models/NSItemProvider+Async.swift','/AnyTypeTests/Services/NSItemProviderFilePreservationTests.swift','/AnyTypeTests/Services/NSItemProviderCancellationTests.swift','/AnyTypeTests/Services/NSItemProviderCallbackDrainTests.swift','/docs/validation/20261206-next-item-provider-cancellation/']
  own_git(['-C',str(w),'sparse-checkout','set','--no-cone',*sparse])
  own_git(['-C',str(w),'checkout','--detach',expected])
  (e/'callback-drain6-native-r5-source-preparation.json').write_text(json.dumps({'at':now(),'commands':preparation,'sparse':sparse},indent=2)+'\n')
  assert git('rev-parse','HEAD').strip()==expected
  assert not git('status','--porcelain')
  assert sha(w/'AnyTypeTests/Services/NSItemProviderCallbackDrainTests.swift')=='da88330299220f13552d5ec8dbb6816b4edad6715dced81507ec6a44f800cac0'
  assert sha(w/'Anytype/Sources/ServiceLayer/Block/File/Models/NSItemProvider+Async.swift')=='452ebd96fa91133d57012a898c17c7680e54e6b23741515f9f5d24a355352866'
  assert sha(w/'AnyTypeTests/Services/NSItemProviderFilePreservationTests.swift')=='da101218c32bf6604e787b62723aa219c276a36efd597d956de0edf80684c37f'
  lock_before=package_lock()
  a=admission('before-destination')
  if not a['fits']:
   terminal.update({'status':'NO_DISPATCH','admission':a});raise SystemExit(0)
  opts=['-scheme','OriginalItemProviderFileValidation','-derivedDataPath',str(d),'-clonedSourcePackagesDirPath',str(s),'-packageCachePath',str(p),'-disableAutomaticPackageResolution','-onlyUsePackageVersionsFromResolvedFile']
  dc=['xcodebuild','-showdestinations',*opts]
  dr=run(dc,cwd=c,timeout=75);dt=dr.stdout+dr.stderr;(e/'callback-drain6-native-r5-destinations.log').write_text(dt)
  assert dr.returncode==0,dt[-5000:]
  choices=[z for z in dt.splitlines() if 'platform:macOS' in z and 'variant:Mac Catalyst' in z and 'arch:arm64' in z and 'placeholder' not in z and 'error:' not in z]
  assert choices,dt[-5000:]
  device=re.search(r'id:([^,} ]+)',choices[0]).group(1);destination='platform=macOS,variant=Mac Catalyst,arch=arm64,id='+device
  a=admission('before-test')
  if not a['fits']:
   terminal.update({'status':'NO_DISPATCH','admission':a});raise SystemExit(0)
  assert not (e/'callback-drain6-native-r5.xcresult').exists()
  command=['xcodebuild','test',*opts,'-destination',destination,'-jobs','1','-parallel-testing-enabled','NO','-test-timeouts-enabled','YES','-default-test-execution-time-allowance','30','-maximum-test-execution-time-allowance','60','-only-testing:OriginalItemProviderFileValidationTests/NSItemProviderCallbackDrainTests','-resultBundlePath',str(e/'callback-drain6-native-r5.xcresult'),'CODE_SIGNING_ALLOWED=NO','OTHER_SWIFT_FLAGS=$(inherited) -j1']
  before=inputs();before_bindings=bindings();before_callers=preserved_callers()
  assert len(before)==5
  assert sha(w/'AnyTypeTests/Services/NSItemProviderCancellationTests.swift')=='1798150b766fbff71d0ee19235fce64db87d2b8b59c0894ce13c877fe5d18f3e'
  tool=run(['xcodebuild','-version'],timeout=15);swift=run(['xcrun','swiftc','--version'],timeout=20);assert tool.returncode==swift.returncode==0
  sdk=run(['xcrun','--sdk','macosx','--show-sdk-path'],timeout=15);assert sdk.returncode==0
  header=pathlib.Path(sdk.stdout.strip())/'System/Library/Frameworks/Foundation.framework/Headers/NSItemProvider.h'
  assert header.exists()
  start={'source_head':git('rev-parse','HEAD').strip(),'source_before':before,'source_bindings_before':before_bindings,'uncompiled_callers_before':before_callers,'command':command,'cwd':str(c),'started':now(),'admission':a,'destination_observed':choices[0],'destination_command':dc,'external_dependencies':[],'package_lock_before':lock_before,'toolchain':tool.stdout,'swift_compiler':swift.stdout,'Foundation_header':{'path':str(header),'sha256':sha(header)},'controller_pid':os.getpid(),'expected_methods':6,'scope':'Entire exact original Foundation-only NSItemProvider async extension with six real callback-lifetime fixtures. A per-instance test-only superclass override invokes native super once, returns exact native Progress, and forwards every actual native URL/error unchanged. It records all actual invocations and matching returns; a sentinel captured only by the native completion closure proves storage retirement after explicit owned Task/provider/Progress release and cleanup cancellation. Native duplicate callbacks are neither suppressed nor assumed singular. No fabricated result, global swizzle, copied App model or replacement SDK. Prior seven cancellation and nine preservation fixtures are byte-identical and compiled but not re-executed; their raw16 and failed R3 six packets remain intact. Timeout is a fixture failure with inputs retained, not a successful drain. Deterministic mid-copy suspension, natural lifetime without explicit cleanup cancellation and full App/paste/upload/device remain NOT_RUN.'}
  (e/'callback-drain6-native-r5-start.json').write_text(json.dumps(start,indent=2)+'\n')
  lease={'workspace':str(w),'project':'Anytype / Pinkha','agent_id':'agent-3f0aa566e5f5467cb3a39b8f30884658','run':'chat-f5a7a372d31b4181a25a185af4a8ccc8','profile':'OriginalItemProviderCallbackLifetime6-MacCatalyst','derived':str(d),'sources':str(s),'packages':str(p),'state':'running','pid':os.getpid(),'started':now(),'source_head':start['source_head'],'estimate_incremental_bytes':512*1024**2,'estimate_incremental_memory_bytes':1024**3,'estimate_processes':40,'execution':'Original complete Foundation helper + actual registered NSItemProvider callback fixtures; no simulator'}
  assert not lease_path.exists()
  with open(lease_path,'x') as f:json.dump(lease,f,indent=2)
  timeout=False
  with open(e/'callback-drain6-native-r5.log','w') as log:
   proc=subprocess.Popen(command,cwd=c,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
   start['pid']=proc.pid;(e/'callback-drain6-native-r5-start.json').write_text(json.dumps(start,indent=2)+'\n')
   terminal['native_dispatched']=True
   lease['child_pid']=proc.pid;lease_path.write_text(json.dumps(lease,indent=2)+'\n')
   try:code=proc.wait(timeout=420)
   except subprocess.TimeoutExpired:
    timeout=True;os.killpg(proc.pid,signal.SIGTERM)
    try:code=proc.wait(timeout=20)
    except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);code=proc.wait(timeout=10)
  after=inputs();after_bindings=bindings();after_callers=preserved_callers();lock_after=package_lock()
  terminal.update({k:v for k,v in start.items() if k not in ['source_before','command','admission']})
  terminal.update({'status':'TERMINAL','exit':code,'timed_out':timeout,'finished':now(),'input_count':len(before),'inputs_unchanged':before==after,'bindings_unchanged':before_bindings==after_bindings,'uncompiled_callers_unchanged':before_callers==after_callers,'external_dependencies':[],'package_lock_after':lock_after,'log_sha256':sha(e/'callback-drain6-native-r5.log')})
  if (e/'callback-drain6-native-r5.xcresult').exists():
   for query,suffix in [('summary','summary'),('tests','test-tree')]:
    xr=run(['xcrun','xcresulttool','get','test-results',query,'--path',str(e/'callback-drain6-native-r5.xcresult')],timeout=40)
    terminal[suffix+'_command_exit']=xr.returncode
    (e/('callback-drain6-native-r5-'+suffix+'.json')).write_text(xr.stdout if xr.returncode==0 else json.dumps({'exit':xr.returncode,'stdout':xr.stdout,'stderr':xr.stderr},indent=2))
    if suffix=='summary' and xr.returncode==0:terminal['summary']=json.loads(xr.stdout)
except SystemExit:pass
except BaseException as err:
 terminal.update({'status':'CONTROLLER_FAILED','error_type':type(err).__name__,'error':str(err),'finished':now()})
finally:
 if lease is not None:
  lease.update({'state':'finished','finished':now(),'exit_code':terminal.get('exit'),'controller_status':terminal.get('status')})
  lease_path.write_text(json.dumps(lease,indent=2)+'\n')
 (e/'callback-drain6-native-r5-result.json').write_text(json.dumps(terminal,indent=2)+'\n')
 print(json.dumps({k:v for k,v in terminal.items() if k!='summary'}))
 if 'summary' in terminal:print(json.dumps({k:v for k,v in terminal['summary'].items() if k not in ['testFailures','devicesAndConfigurations','statistics']}))
