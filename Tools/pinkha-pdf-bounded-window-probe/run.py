#!/usr/bin/env python3
# One bounded original CoreText diagnostic; fresh owned source/cache and finite admission.
import pathlib,subprocess,json,datetime,shutil,os,fcntl,resource,re,hashlib,signal,sys,ctypes,time,errno
sys.dont_write_bytecode=True
spec=json.loads(sys.argv[1])
base=pathlib.Path(spec['base'])
repo=base/'repository';work=base/'native-context-r1'
admit=base/'native-context-r1-admission.json'
assert not work.exists() and not admit.exists()
def utc(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def cmd(a,timeout=20):
 r=subprocess.run(a,capture_output=True,text=True,timeout=timeout)
 return {'argv':a,'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
plan={'UTC':utc(),'source':spec['source'],'host':os.uname().nodename,
 'nativeStarted':False,'outcome':'PREPARING','executableEnumeration':'No global executable-name enumeration claimed. Complete installed numeric PID accounting plus actual lease/PID-path checks; no inference that other native jobs are absent.',
 'announcedOtherNative':'Root no native/archive; Engine download20 terminal08:51:41, only0.5GiB/256MiB custody. Research passage10 prospective0.5GiB/1.5GiB/85. Preserve both matched active leases and any still-unregistered announced footprint. Existing historical foreign states remain protected.',
 'ownIncrementalBytes':512*1024**2,'sharedOSBytes':4*1024**3,
 'otherArtifactBytes':int(0.75*1024**3),'ownMemory':512*1024**2,
 'sharedOSMemory':2*1024**3,'sharedMemoryMargin':1024**3,
 'memoryBudget':int(5.5*1024**3),'ownProcessForecast':20,
 'otherNativeProcessForecast':85,'sharedProcessReserve':120,'processBudget':225,
 'announcedResearchDiskBytes':512*1024**2,'announcedResearchMemoryBytes':int(1.5*1024**3),
 'compileDeadlineSeconds':120,'runtimeDeadlineSeconds':30,
 'nativeGroupSampledResidentStopBytes':512*1024**2,
 'RSSGuard':'Installed proc_taskinfo; own process group only, 20Hz aggregate RSS samples and exact wait4 rusage. Sampled stop is not an OS hard reservation.',
 'originalOracleReplayed':False,'productModified':False,'featureAcceptance':False}

def save(): admit.write_text(json.dumps(plan,indent=2)+'\n')
save()
leasePath=None;child=None;result=125
try:
 assert os.getuid()==os.geteuid()==501
 header=pathlib.Path('/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/include/sys/proc_info.h')
 libHeader=header.parent.parent/'libproc.h'
 h=header.read_text()
 assert sha(header)=='e427fa96b348537b21552b9de71e01039410bcad2cedee5584c5e5fddafd70fc'
 for name,value in [('PROC_ALL_PIDS',1),('PROC_PGRP_ONLY',2),('PROC_UID_ONLY',4),('PROC_RUID_ONLY',5)]:
  assert int(re.search(r'#define\s+'+name+r'\s+(\d+)',h).group(1))==value
 assert re.search(r'int\s+proc_listpids\s*\(\s*uint32_t',libHeader.read_text())
 lib=ctypes.CDLL('/usr/lib/libproc.dylib',use_errno=True)
 lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int];lib.proc_listpids.restype=ctypes.c_int
 lib.proc_pidpath.argtypes=[ctypes.c_int,ctypes.c_void_p,ctypes.c_uint32];lib.proc_pidpath.restype=ctypes.c_int
 system=ctypes.CDLL('/usr/lib/libSystem.B.dylib',use_errno=True)
 system.sysctlbyname.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.POINTER(ctypes.c_size_t),ctypes.c_void_p,ctypes.c_size_t];system.sysctlbyname.restype=ctypes.c_int
 def kernel(name):
  value=ctypes.c_int();size=ctypes.c_size_t(ctypes.sizeof(value))
  assert system.sysctlbyname(name.encode(),ctypes.byref(value),ctypes.byref(size),None,0)==0,(name,ctypes.get_errno())
  assert size.value==ctypes.sizeof(value);return value.value
 maximum=kernel('kern.maxproc');peruid=kernel('kern.maxprocperuid')
 assert 0<maximum<1000000 and 0<peruid<=maximum
 def get(kind,info):
  ctypes.set_errno(0);requested=lib.proc_listpids(kind,info,None,0);assert requested>0,(kind,ctypes.get_errno())
  size=max(requested+4096,maximum*4+4096);assert size%4==0
  array=(ctypes.c_int*(size//4))()
  ctypes.set_errno(0);returned=lib.proc_listpids(kind,info,array,size)
  assert 0<returned<size and returned%4==0,(kind,returned,size,ctypes.get_errno())
  pids=list(array)[:returned//4]
  assert len(pids)==len(set(pids)) and all(p>=0 for p in pids)
  return {'type':kind,'typeinfo':info,'sizingBytes':requested,'allocatedBytes':size,'returnedBytes':returned,'pids':pids,'completeBuffer':True}
 samples=[{'all':get(1,0),'uid':get(4,os.geteuid()),'ruid':get(5,os.getuid())} for _ in range(2)]
 for sample in samples:
  assert all(os.getpid() in sample[k]['pids'] for k in ['all','uid','ruid'])
 uidPIDs=sorted(set().union(*(set(s[k]['pids']) for s in samples for k in ['uid','ruid'])))
 globalPIDs=sorted(set().union(*(set(s['all']['pids']) for s in samples)))
 soft,hard=resource.getrlimit(resource.RLIMIT_NPROC)
 uidLimit=min(peruid,soft) if soft>=0 else peruid
 registry=pathlib.Path('/Users/m1/.local/state/mac-storage/leases');leases=[]
 for p in sorted(registry.glob('*.json')):
  v=json.loads(p.read_text())
  if str(v.get('state',v.get('status',''))).lower() not in ['running','reserved','queued','building']:continue
  identity=[]
  for field in ['pid','child_pid']:
   pid=v.get(field)
   if not isinstance(pid,int) or pid<=0:continue
   b=ctypes.create_string_buffer(4096);ctypes.set_errno(0);n=lib.proc_pidpath(pid,b,len(b))
   identity.append({'field':field,'pid':pid,'presentInAllPIDSnapshot':pid in globalPIDs,'pathReturn':n,'errno':ctypes.get_errno(),'executable':b.value.decode(errors='replace') if n>0 else None})
  estimate=v.get('estimate_incremental_bytes',0)
  assert isinstance(estimate,int) and estimate>=0
  leases.append({'path':str(p),'record':v,'observedPIDExecutableOnly':identity,'ownershipNotInferredFromReusedPID':True})
 class TaskInfo(ctypes.Structure):
  _fields_=[(x,ctypes.c_uint64) for x in ['pti_virtual_size','pti_resident_size','pti_total_user','pti_total_system','pti_threads_user','pti_threads_system']]+[(x,ctypes.c_int32) for x in ['pti_policy','pti_faults','pti_pageins','pti_cow_faults','pti_messages_sent','pti_messages_received','pti_syscalls_mach','pti_syscalls_unix','pti_csw','pti_threadnum','pti_numrunning','pti_priority']]
 assert ctypes.sizeof(TaskInfo)==96
 rawFields=re.search(r'struct proc_taskinfo\s*\{([\s\S]*?)\n\};',h).group(1)
 parsedFields=re.findall(r'\b(uint64_t|int32_t)\s+(pti_\w+)\s*;',rawFields)
 expectedFields=[('uint64_t' if typ is ctypes.c_uint64 else 'int32_t',name) for name,typ in TaskInfo._fields_]
 assert parsedFields==expectedFields
 assert int(re.search(r'#define\s+PROC_PIDTASKINFO\s+(\d+)',h).group(1))==4
 assert re.search(r'int\s+proc_pidinfo\s*\(\s*int pid, int flavor, uint64_t arg, void \*buffer, int buffersize\)',libHeader.read_text())
 lib.proc_pidinfo.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_int];lib.proc_pidinfo.restype=ctypes.c_int
 def taskInfo(pid):
  value=TaskInfo();ctypes.set_errno(0)
  n=lib.proc_pidinfo(pid,4,0,ctypes.byref(value),ctypes.sizeof(value));error=ctypes.get_errno()
  if n==0 and error in [0,errno.ESRCH]:return {'pid':pid,'returnedBytes':n,'errno':error,'available':False}
  assert n==ctypes.sizeof(value),(pid,n,error)
  assert 0<=value.pti_resident_size<=value.pti_virtual_size
  return {'pid':pid,'returnedBytes':n,'errno':error,'available':True,'residentBytes':value.pti_resident_size,'virtualBytes':value.pti_virtual_size,'threadCount':value.pti_threadnum}
 def groupInfo(group):
  size=maximum*4+4096;array=(ctypes.c_int*(size//4))()
  ctypes.set_errno(0);n=lib.proc_listpids(2,group,array,size);error=ctypes.get_errno()
  assert 0<=n<size and n%4==0,(group,n,error)
  pids=[p for p in list(array)[:n//4] if p>0]
  assert len(pids)==len(set(pids))
  info=[taskInfo(pid) for pid in pids]
  return {'group':group,'returnedBytes':n,'allocatedBytes':size,'pids':pids,'tasks':info,'aggregateResidentBytes':sum(v.get('residentBytes',0) for v in info)}
 selfInfo=taskInfo(os.getpid());assert selfInfo['available'] and selfInfo['residentBytes']>0
 plan['taskInfoSelfTest']=selfInfo
 mem=cmd(['/usr/bin/memory_pressure','-Q']);hw=cmd(['/usr/sbin/sysctl','-n','hw.memsize'])
 assert mem['exit']==hw['exit']==0
 percentage=int(re.search(r'System-wide memory free percentage:\s*(\d+)%',mem['stdout']).group(1))
 available=int(hw['stdout'].strip())*percentage//100
 declared=sum(x['record'].get('estimate_incremental_bytes',0) for x in leases)
 researchRegistered=sum(x['record'].get('estimate_incremental_bytes',0) for x in leases if x['record'].get('agent_id')=='agent-30674a23edc04dc3b3771c6d255c64dd')
 researchPending=max(0,plan['announcedResearchDiskBytes']-researchRegistered)
 budget=declared+researchPending+plan['ownIncrementalBytes']+plan['sharedOSBytes']+plan['otherArtifactBytes']
 plan['researchRegisteredDiskBytes']=researchRegistered;plan['researchUnregisteredPendingDiskBytes']=researchPending
 def declaredMemory(record):
  values=[record.get(key,0) for key in ['estimate_incremental_memory_bytes','estimatedMemoryBytes','estimated_memory_bytes']]
  assert all(isinstance(value,int) and not isinstance(value,bool) and value>=0 for value in values)
  return max(values)
 foreignMemory=sum(declaredMemory(x['record']) for x in leases)
 researchMemoryRegistered=sum(declaredMemory(x['record']) for x in leases if x['record'].get('agent_id')=='agent-30674a23edc04dc3b3771c6d255c64dd')
 # The announced research memory is already in the 5.5GiB combined forecast.
 # Retain all other declared owners and any excess above that explicit forecast.
 plan['memoryBudget']+=foreignMemory-min(plan['announcedResearchMemoryBytes'],researchMemoryRegistered)
 plan['researchRegisteredMemoryBytes']=researchMemoryRegistered
 plan['foreignDeclaredMemoryBytes']=foreignMemory
 plan.update({'processAPI':'installed libproc proc_listpids, two complete snapshots; conservative UID/RUID and global unions',
 'procHeaderSHA':sha(header),'libprocHeaderSHA':sha(libHeader),'processSamples':samples,
 'uidPIDs':uidPIDs,'globalPIDs':globalPIDs,'uidCount':len(uidPIDs),'globalCount':len(globalPIDs),'uidLimit':uidLimit,'rlimit':[soft,hard],'kernMaxProc':maximum,'kernMaxProcPerUID':peruid,
 'diskFree':shutil.disk_usage(base).free,'liveLeases':leases,'foreignIncrementalBytes':declared,'diskBudget':budget,'otherArtifactBytes':plan['otherArtifactBytes'],
 'memory':mem,'memoryAvailableEstimate':available,'measurementUTC':utc()})
 save()
 if plan['diskFree']<budget or available<plan['memoryBudget'] or uidLimit-len(uidPIDs)<plan['processBudget'] or maximum-len(globalPIDs)<plan['processBudget']:
  plan['outcome']='NO_DISPATCH';result=2;save()
 else:
  head=cmd(['git','-C',str(repo),'rev-parse','HEAD']);status=cmd(['git','-C',str(repo),'status','--porcelain'])
  assert head['exit']==status['exit']==0 and head['stdout'].strip()==plan['source'] and not status['stdout'].strip()
  unchanged=cmd(['git','-C',str(repo),'diff',spec['qualifiedBase'],'HEAD','--','Modules','Anytype','AnyTypeTests'])
  assert unchanged['exit']==0 and not unchanged['stdout'].strip()
  source=repo/'Tools/pinkha-pdf-bounded-window-probe/BoundedWindowContextProbe.swift'
  assert sha(source)==spec['swiftSHA256']
  inputs=base/'source-inputs'
  sourceBindings=json.loads((base/'original-input-bindings.json').read_text())
  for entry in sourceBindings:
   assert sha(pathlib.Path(entry['original']))==entry['sha256']
   assert sha(inputs/entry['copyName'])==entry['sha256']
  developer=pathlib.Path('/Applications/Xcode.app/Contents/Developer')
  swift=developer/'Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc'
  sdk=developer/'Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk'
  assert swift.is_file() and sdk.is_dir()
  cache=base/'module-cache'
  assert not cache.exists()
  key='pinkha-next-bounded-window-context-255b921a-r1'
  leasePath=registry/(key+'.json');assert not leasePath.exists()
  with (registry.parent/'locks'/(key+'.lock')).open('a') as leaseLock,(base/'native-workspace.lock').open('a') as workspaceLock:
   for lock in [leaseLock,workspaceLock]:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   work.mkdir();cache.mkdir();(work/'tmp').mkdir()
   main=work/'BoundedWindowContextProbe.swift';main.write_bytes(source.read_bytes())
   allInputs=[p for p in inputs.iterdir() if p.is_file()]
   allInputs += list((repo/'Tools/pinkha-pdf-bounded-window-probe').glob('*'))
   allInputs += [main,header,libHeader,swift,swift.parent/'swift-frontend']
   allInputs += [pathlib.Path(entry['original']) for entry in sourceBindings]
   allInputs=[p for p in allInputs if p.is_file()]
   before={str(p):sha(p) for p in allInputs}
   (work/'inputs-before.json').write_text(json.dumps(before,indent=2,sort_keys=True)+'\n')
   lease={'state':'reserved','job_key':key,'project':'Anytype / Pinkha','profile':'Tools-only-bounded-original-CoreText-context','workspace':str(work),'module_cache':str(cache),'pid':os.getpid(),'started':utc(),'estimate_incremental_bytes':plan['ownIncrementalBytes'],'estimatedMemoryBytes':plan['ownMemory'],'estimatedProcesses':20,'conversation_id':'conv-255b921ab603498188a57fe1ea49dfdb','agent_id':'agent-ebb7b5e133444fe2b05edab1e3730b6d'}
   leasePath.write_text(json.dumps(lease,indent=2)+'\n')
   plan.update({'outcome':'ADMITTED','leasePath':str(leasePath),'sourceWorktreeUnchanged':head['stdout'].strip(),'newPrivateModuleCache':str(cache),'inputCount':len(before)});save()
   env=dict(os.environ,DEVELOPER_DIR=str(developer),CLANG_MODULE_CACHE_PATH=str(cache),SWIFTPM_MODULECACHE_OVERRIDE=str(cache),TMPDIR=str(work/'tmp')+'/')
   versions={'swift':cmd([str(swift),'--version']),'xcode':cmd([str(developer/'usr/bin/xcodebuild'),'-version'])}
   assert versions['swift']['exit']==versions['xcode']['exit']==0
   (work/'toolchain.json').write_text(json.dumps(versions,indent=2)+'\n')
   records=[]
   def runNative(argv,name,deadline):
    global child
    begin=utc();beginMono=time.monotonic();stopReason=None;stoppedAt=None;sentKill=False;observations=[];usage=None
    with (work/(name+'.log')).open('w') as log:
     child=subprocess.Popen(argv,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
     record={'phase':name,'startUTC':begin,'pid':child.pid,'ownProcessGroup':child.pid,'argv':argv,'deadlineSeconds':deadline,'sampledAggregateResidentStopBytes':plan['nativeGroupSampledResidentStopBytes']}
     (work/'native-process.json').write_text(json.dumps(record,indent=2)+'\n')
     lease.update({'state':'running','child_pid':child.pid,'phase':name});leasePath.write_text(json.dumps(lease,indent=2)+'\n')
     plan['nativeStarted']=True;save()
     while True:
      waited,status,usage=os.wait4(child.pid,os.WNOHANG)
      if waited:
       assert waited==child.pid;child.returncode=os.waitstatus_to_exitcode(status);break
      elapsed=time.monotonic()-beginMono
      observed=groupInfo(child.pid);observed['seconds']=elapsed;observations.append(observed)
      if observed['aggregateResidentBytes']>plan['nativeGroupSampledResidentStopBytes'] and stopReason is None:stopReason='sampled-owned-group-resident-budget-exceeded'
      if elapsed>deadline and stopReason is None:stopReason='wall-deadline-exceeded'
      if stopReason is not None and stoppedAt is None:
       stoppedAt=time.monotonic()
       try:os.killpg(child.pid,signal.SIGTERM)
       except ProcessLookupError:pass
      if stoppedAt is not None and not sentKill and time.monotonic()-stoppedAt>2:
       try:os.killpg(child.pid,signal.SIGKILL)
       except ProcessLookupError:pass
       sentKill=True
      time.sleep(0.05)
    closure={}
    for label,identifier in [('pid',child.pid),('group',child.pid)]:
     try:(os.kill if label=='pid' else os.killpg)(identifier,0);closure[label]='STILL_PRESENT'
     except ProcessLookupError:closure[label]='ESRCH'
     except PermissionError:closure[label]='EPERM'
    group=groupInfo(child.pid)
    record.update({'exit':child.returncode,'stopReason':stopReason,'sentSIGKILL':sentKill,'endUTC':utc(),'wallSeconds':time.monotonic()-beginMono,'logSHA256':sha(work/(name+'.log')),'wait4ReapedExactOwnPID':True,'userCPUSeconds':usage.ru_utime,'systemCPUSeconds':usage.ru_stime,'kernelMaximumRSSNativeUnits':usage.ru_maxrss,'kernelRSSPlatform':sys.platform,'observedOwnedGroupResidentBytesPeak':max((v['aggregateResidentBytes'] for v in observations),default=None),'closure':closure,'finalGroup':group})
    (work/(name+'-resident-samples.json')).write_text(json.dumps(observations,indent=2)+'\n')
    records.append(record);(work/'native-phases.json').write_text(json.dumps(records,indent=2)+'\n')
    assert all(v=='ESRCH' for v in closure.values()) and not group['pids'],closure
    return child.returncode
   binary=work/'BoundedWindowContextProbe'
   compileExit=runNative([str(swift),'-sdk',str(sdk),'-target','arm64-apple-macos14.0','-module-cache-path',str(cache),'-framework','CoreText','-framework','CoreGraphics',str(main),'-o',str(binary)],'compile',plan['compileDeadlineSeconds'])
   runtimeExit=None
   if compileExit==0:
    runtimeExit=runNative([str(binary),str(work/'artifacts'),str(inputs/'original-long-source.txt'),str(inputs/'control-2-default.json'),str(inputs/'whole-layout-oracle.json')],'runtime',plan['runtimeDeadlineSeconds'])
   after={p:sha(pathlib.Path(p)) for p in before}
   (work/'inputs-after.json').write_text(json.dumps(after,indent=2,sort_keys=True)+'\n')
   probe=work/'artifacts/result.json'
   outcome={'source':plan['source'],'compileExit':compileExit,'runtimeExit':runtimeExit,'phases':records,'inputsStable':before==after,'changedInputs':{p:[before[p],after[p]] for p in before if before[p]!=after[p]},'inputCount':len(before),'binarySHA256':sha(binary) if binary.exists() else None,'probeResult':json.loads(probe.read_text()) if probe.exists() else None,'productModified':False,'featureAcceptance':False,'paginationAcceptance':False,'wholeOracleReplayed':False,'moduleCacheBytes':sum(p.stat().st_size for p in cache.rglob('*') if p.is_file())}
   result=0 if compileExit==0 and runtimeExit==0 and before==after and all(v['stopReason'] is None for v in records) else 1
   (work/'result-controller.json').write_text(json.dumps(outcome,indent=2)+'\n')
   plan.update({'outcome':'NATIVE_CONTEXT_DIAGNOSTIC_TERMINAL','controllerExit':result,'finished':utc()});save()
   lease.update({'state':'finished','finished':plan['finished'],'exit':result});leasePath.write_text(json.dumps(lease,indent=2)+'\n')
except Exception as error:
 plan.update({'error':repr(error),'errorType':type(error).__name__,'finished':utc()})
 if child is not None and child.returncode is None:
  try:
   try:os.killpg(child.pid,signal.SIGTERM)
   except ProcessLookupError:pass
   try:child.wait(timeout=3)
   except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=5)
  except Exception as cleanupError:plan['ownedCleanupError']=repr(cleanupError)
 closed=child is None
 closure={'nativeChildEverStarted':child is not None,'capturedPID':child.pid if child is not None else None}
 if child is not None:
  try:
   for label,identifier in [('pid',child.pid),('group',child.pid)]:
    try:(os.kill if label=='pid' else os.killpg)(identifier,0);closure[label]='STILL_PRESENT'
    except ProcessLookupError:closure[label]='ESRCH'
    except PermissionError:closure[label]='EPERM'
   closure['groupInfo']=groupInfo(child.pid)
   closed=child.returncode is not None and closure.get('pid')=='ESRCH' and closure.get('group')=='ESRCH' and not closure['groupInfo']['pids']
  except Exception as closureError:closure['error']=repr(closureError)
 plan['errorPathClosure']=closure;plan['ownedClosureVerified']=closed
 plan['outcome']='CONTROLLER_ERROR_AFTER_DISPATCH' if plan['nativeStarted'] else 'NO_DISPATCH'
 result=125;plan['controllerExit']=result;save()
 if leasePath is not None and leasePath.exists():
  lease=json.loads(leasePath.read_text())
  lease.update({'state':'finished' if closed else 'running','exit':result,'error':repr(error),'errorPathClosure':closure,'closure_state':'verified' if closed else 'pending'})
  if closed:lease['finished']=utc()
  leasePath.write_text(json.dumps(lease,indent=2)+'\n')
summary={k:v for k,v in plan.items() if k not in ['processSamples','uidPIDs','globalPIDs','liveLeases','memory']}
if (work/'result-controller.json').exists():summary['result']=json.loads((work/'result-controller.json').read_text())
for label in ['compile','runtime']:
 p=work/(label+'.log')
 if p.exists():summary[label+'LogTail']=p.read_text()[-4000:]
print(json.dumps(summary),flush=True)
sys.exit(result)
