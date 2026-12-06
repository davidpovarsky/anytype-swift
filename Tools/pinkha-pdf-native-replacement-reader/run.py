#!/usr/bin/env python3
"""Finite original PDFKit read of two hash-bound existing native ActualText PDFs. No generation or rewrite."""
import pathlib,subprocess,json,datetime,shutil,os,fcntl,resource,re,hashlib,signal,sys,ctypes,time,errno
sys.dont_write_bytecode=True
spec=json.loads(sys.argv[1])
base=pathlib.Path(spec['base']);repo=pathlib.Path(spec['repository'])
work=base/spec['phase'];admit=base/(spec['phase']+'-admission.json')
assert not work.exists() and not admit.exists();work.mkdir()
cache=base/(spec['phase']+'-module-cache')
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def cmd(a,timeout=20):
 r=subprocess.run(a,capture_output=True,text=True,timeout=timeout,env=globals().get('env'))
 return {'argv':a,'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
def checked(a,timeout=20):
 r=cmd(a,timeout);assert r['exit']==0,r;return r['stdout']
def write(p,value):p.write_text(json.dumps(value,indent=2,sort_keys=True)+'\n')
def inputs():
 paths=checked(['git','-C',str(repo),'ls-files','-z','--',
  'Tools/pinkha-pdf-native-replacement-reader','docs/validation/20261206-next-pdf-native-replacement-reader',
  'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift',
  'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFBoundedParagraphTests.swift',
  'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFLegacyStructure.swift',
  'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaPDFLegacyActualTextTests.swift']).split('\0')
 out={str(repo/p):{'bytes':(repo/p).stat().st_size,'sha256':sha(repo/p)} for p in paths if p}
 for value in spec['inputs']:
  p=pathlib.Path(value['path']);assert sha(p)==value['sha256']
  out[str(p)]={'bytes':p.stat().st_size,'sha256':sha(p)}
 return out
plan={'UTC':utc(),'source':spec['source'],'host':os.uname().nodename,'phase':spec['phase'],
 'nativeStarted':False,'outcome':'PREPARING','PDFGeneration':False,'strictTestReplay':False,
 'executableEnumeration':'Installed numeric PID accounting and actual lease/PID-path checks; no absence of foreign native jobs inferred.',
 'ownIncrementalBytes':512*1024**2,'ownMemory':512*1024**2,'ownProcessForecast':20,
 'sharedOSBytes':4*1024**3,'sharedMemoryMargin':int(1.5*1024**3),'sharedProcessReserve':120,
 'announcedPeers':spec['peers'],'compileDeadlineSeconds':120,'inspectDeadlineSeconds':60,
 'nativeGroupSampledResidentStopBytes':512*1024**2,
 'RSSGuard':'Installed proc_taskinfo; own process group only,20Hz aggregateRSS and exact wait4 rusage; not an OS hard reservation.',
 'developerDirectory':'/Applications/Xcode.app/Contents/Developer',
 'processPolicy':'Host owner policy5732: PID counts/headroom diagnostic-only; no numeric process/simulator gate or OS limit changes.',
 'scope':'Original installed PDFKit reads two immutable native combining-cluster PDFs; no writer/renderer/acceptance-test mutation or product acceptance.'}
def save():write(admit,plan)
save()
leasePath=None;child=None;result=125;records=[];locks=[];before=None
try:
 policy=pathlib.Path('/Users/m1/AGENTS.md')
 assert sha(policy)=='5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc'
 (work/'host-AGENTS.md').write_bytes(policy.read_bytes())
 plan['hostPolicySHA256']=sha(policy)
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
 samples=[];uidPIDs=None;globalPIDs=None
 try:
  samples=[{'all':get(1,0),'uid':get(4,os.geteuid()),'ruid':get(5,os.getuid())} for _ in range(2)]
  for sample in samples:
   assert all(os.getpid() in sample[k]['pids'] for k in ['all','uid','ruid'])
  uidPIDs=sorted(set().union(*(set(s[k]['pids']) for s in samples for k in ['uid','ruid'])))
  globalPIDs=sorted(set().union(*(set(s['all']['pids']) for s in samples)))
 except Exception as observationError:
  plan['numericProcessObservationError']=repr(observationError)
  plan['numericProcessObservationStatus']='UNKNOWN, not an admission gate'
  uidPIDs=None;globalPIDs=None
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
   identity.append({'field':field,'pid':pid,'presentInAllPIDSnapshot':pid in globalPIDs if globalPIDs is not None else None,'pathReturn':n,'errno':ctypes.get_errno(),'executable':b.value.decode(errors='replace') if n>0 else None})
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
 mem=cmd(['/usr/bin/memory_pressure','-Q']);hw=cmd(['/usr/sbin/sysctl','-n','hw.memsize'])
 assert mem['exit']==hw['exit']==0
 percentage=int(re.search(r'System-wide memory free percentage:\s*(\d+)%',mem['stdout']).group(1))
 available=int(hw['stdout'].strip())*percentage//100
 def amount(record,keys):
  values=[record.get(key,0) for key in keys]
  assert all(isinstance(v,int) and not isinstance(v,bool) and v>=0 for v in values),values
  return max(values)
 diskKeys=['estimate_incremental_bytes','diskBudgetBytes','incremental_bytes']
 memoryKeys=['estimate_incremental_memory_bytes','estimate_memory_bytes','estimatedMemoryBytes','estimated_memory_bytes','memoryBudgetBytes']
 processKeys=['estimate_incremental_processes','estimatedProcesses','estimated_processes']
 declared=sum(amount(x['record'],diskKeys) for x in leases)
 foreignMemory=sum(amount(x['record'],memoryKeys) for x in leases)
 foreignProcesses=sum(amount(x['record'],processKeys) for x in leases)
 pendingDisk=0;pendingMemory=0;pendingProcesses=0
 for peer in plan['announcedPeers']:
  matched=[x for x in leases if peer.get('agent_id') and x['record'].get('agent_id')==peer['agent_id'] and (not peer.get('workspace') or x['record'].get('workspace')==peer['workspace'])]
  peer['matchedLeasePaths']=[x['path'] for x in matched]
  peer['pendingDisk']=max(0,peer['diskBytes']-sum(amount(x['record'],diskKeys) for x in matched))
  peer['pendingMemory']=max(0,peer['memoryBytes']-sum(amount(x['record'],memoryKeys) for x in matched))
  peer['pendingProcesses']=max(0,peer['processes']-sum(amount(x['record'],processKeys) for x in matched))
  pendingDisk+=peer['pendingDisk'];pendingMemory+=peer['pendingMemory'];pendingProcesses+=peer['pendingProcesses']
 budget=declared+pendingDisk+plan['ownIncrementalBytes']+plan['sharedOSBytes']
 memoryBudget=foreignMemory+pendingMemory+plan['ownMemory']+plan['sharedMemoryMargin']
 processBudget=foreignProcesses+pendingProcesses+plan['ownProcessForecast']+plan['sharedProcessReserve']
 ownPaths={str(repo),str(cache),str(base)}
 collisions=[x for x in leases if any(str(x['record'].get(k,'')) in ownPaths for k in ['workspace','cache','derived','scratch','packages','package_cache'])]
 assert not collisions,collisions
 plan.update({'processAPI':'installed libproc proc_listpids, two complete snapshots; conservative UID/RUID and global unions',
 'procHeaderSHA':sha(header),'libprocHeaderSHA':sha(libHeader),'processSamples':samples,
 'uidPIDs':uidPIDs,'globalPIDs':globalPIDs,'uidCount':len(uidPIDs) if uidPIDs is not None else None,'globalCount':len(globalPIDs) if globalPIDs is not None else None,'uidLimit':uidLimit,
 'rlimit':[soft,hard],'kernMaxProc':maximum,'kernMaxProcPerUID':peruid,
 'diskFree':shutil.disk_usage(base).free,'liveLeases':leases,'foreignIncrementalBytes':declared,'diskBudget':budget,
 'memory':mem,'memoryAvailableEstimate':available,'foreignDeclaredMemoryBytes':foreignMemory,'memoryBudget':memoryBudget,
 'processBudget':processBudget,'measurementUTC':utc(),'overlappingManagedLeases':collisions})
 save()
 if plan['diskFree']<budget or available<memoryBudget:
  plan.update(outcome='NO_DISPATCH',controllerExit=2,finished=utc());result=2;save()
 else:
  assert checked(['git','-C',str(repo),'rev-parse','HEAD']).strip()==spec['source']
  assert not checked(['git','-C',str(repo),'status','--porcelain']).strip()
  writer=repo/'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift'
  fixture=repo/'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFBoundedParagraphTests.swift'
  assert sha(writer)=='93c00a6d55b80da34718667c40b398fa334c781622f3b63538a780e0a37f96bb'
  assert sha(fixture)=='6e3ad402b2616eb9a62479051cd606c4007dbfed957c554a06169f75ace942e0'
  helper=repo/'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFLegacyStructure.swift'
  assert sha(helper)=='ba33efc5b61977fbfd9bde9fc615a7d0e959cc4d39420de882a5892b5f19eb68'
  for path in [base/'native-workspace.lock',base/'module-cache.lock']:
   lock=path.open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(lock)
  assert not cache.exists()
  storagePlan=json.loads(checked(['/Users/m1/.local/bin/mac-storage','plan','--workspace',str(repo),
   '--project','Anytype / Pinkha','--profile','original-PDFKit-replacement-reader-'+spec['phase']],30))
  assert storagePlan['workspace']==str(repo);write(work/'storage-plan.json',storagePlan)
  workspaceLock=(registry.parent/'locks'/storagePlan['workspace_lock_key']).open('a')
  fcntl.flock(workspaceLock,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(workspaceLock)
  key='pinkha-next-pdfkit-replacement-255b921a-'+spec['phase']
  leasePath=registry/(key+'.json');assert not leasePath.exists()
  lease={**storagePlan,'state':'reserved','job_key':key,'project':'Anytype / Pinkha',
   'profile':'original-PDFKit-replacement-reader','workspace':str(repo),'cache':str(cache),
   'pid':os.getpid(),'started':utc(),'estimate_incremental_bytes':plan['ownIncrementalBytes'],
   'estimate_incremental_memory_bytes':plan['ownMemory'],'estimate_incremental_processes':20,
   'conversation_id':'conv-255b921ab603498188a57fe1ea49dfdb','agent_id':'agent-ebb7b5e133444fe2b05edab1e3730b6d'}
  write(leasePath,lease);plan.update(outcome='ADMITTED',leasePath=str(leasePath));save()
  before=inputs();write(work/'inputs-before.json',before)
  inputCAS=work/'input-cas';inputCAS.mkdir()
  for path,value in before.items():
   destination=inputCAS/value['sha256']
   if not destination.exists():destination.write_bytes(pathlib.Path(path).read_bytes())
   assert sha(destination)==value['sha256']
  developer=pathlib.Path(plan['developerDirectory'])
  env=dict(os.environ,DEVELOPER_DIR=str(developer))
  swiftc=str(developer/'Toolchains/XcodeDefault.xctoolchain/usr/bin/swiftc')
  versions={'swift':cmd([swiftc,'--version']),'xcode':cmd([str(developer/'usr/bin/xcodebuild'),'-version']),
   'sdk':cmd(['/usr/bin/xcrun','--sdk','macosx','--show-sdk-path']),'developerDirectory':str(developer)}
  assert all(versions[k]['exit']==0 for k in ['swift','xcode','sdk'])
  assert 'Xcode 27.0' in versions['xcode']['stdout'];write(work/'toolchain.json',versions)
  sdk=versions['sdk']['stdout'].strip()
  apiHeaders={}
  for name in ['PDFPage.h','PDFSelection.h','PDFDocument.h']:
   p=pathlib.Path(sdk)/'System/Library/Frameworks/PDFKit.framework/Headers'/name
   apiHeaders[str(p)]={'bytes':p.stat().st_size,'sha256':sha(p)}
   (inputCAS/sha(p)).write_bytes(p.read_bytes())
  apiHeaders[str(header)]={'bytes':header.stat().st_size,'sha256':sha(header)}
  apiHeaders[str(libHeader)]={'bytes':libHeader.stat().st_size,'sha256':sha(libHeader)}
  for p in [header,libHeader]:(inputCAS/sha(p)).write_bytes(p.read_bytes())
  write(work/'api-headers-before.json',apiHeaders)
  config={'inputs':spec['inputs']};write(work/'config.json',config)
 if plan['outcome']=='ADMITTED':
  sourceFile=repo/'Tools/pinkha-pdf-native-replacement-reader/NativeReplacementTextReader.swift'
  executable=work/'NativeReplacementTextReader'
  compileExit=runNative([swiftc,'-swift-version','6','-sdk',sdk,'-module-cache-path',str(cache),
   str(sourceFile),'-o',str(executable)],'compile',plan['compileDeadlineSeconds'])
  inspectExit=None
  if compileExit==0:
   assert before==inputs(),'Original input changed before inspection'
   inspectExit=runNative([str(executable),str(work/'config.json'),str(work/'inspection.json')],
    'inspect',plan['inspectDeadlineSeconds'])
  after=inputs();write(work/'inputs-after.json',after)
  apiAfter={p:{'bytes':pathlib.Path(p).stat().st_size,'sha256':sha(pathlib.Path(p))} for p in apiHeaders}
  write(work/'api-headers-after.json',apiAfter)
  status=checked(['git','-C',str(repo),'status','--porcelain'])
  closed=all(all(v=='ESRCH' for v in r['closure'].values()) and not r['finalGroup']['pids'] for r in records)
  same=before==after and apiHeaders==apiAfter and not status.strip()
  artifact=work/'inspection.json'
  dataSummary=None
  if inspectExit==0:
   # PDFKit can emit diagnostics on stderr; runNative retains the complete
   # merged log. Require one exact native summary without discarding diagnostics.
   lines=(work/'inspect.log').read_text().splitlines()
   summaries=[];diagnostics=[]
   for number,line in enumerate(lines,1):
    try: value=json.loads(line)
    except json.JSONDecodeError: value=None
    if isinstance(value,dict) and value.get('schema')=='pinkha-native-replacement-reader-summary-v1':
     summaries.append(value)
    else: diagnostics.append({'line':number,'text':line})
   assert len(summaries)==1,'Expected exactly one native inspection summary'
   dataSummary=summaries[0]
   assert sha(artifact)==dataSummary['outputSHA256']
   assert artifact.stat().st_size==dataSummary['outputBytes']
   assert dataSummary['originalPDFBytesUnchanged'] is True
   assert dataSummary['productAcceptance']=='NOT_ASSERTED'
   write(work/'native-log-diagnostics.json',diagnostics)
  outcome={'source':spec['source'],'phase':spec['phase'],'repository':str(repo),
   'compileExit':compileExit,'inspectExit':inspectExit,'phases':records,
   'inputsStable':same,'inputCount':len(before),'apiHeaderCount':len(apiHeaders),
   'ownedClosureVerified':closed,'inspectionCompleted':compileExit==0 and inspectExit==0 and same and closed,
   'summary':dataSummary,'productAcceptance':'NOT_ASSERTED','strictTestReplay':False,'PDFGeneration':False,
   'executable':{'path':str(executable),'bytes':executable.stat().st_size,'sha256':sha(executable)} if executable.exists() else None,
   'gitStatusAfter':status,'finished':utc(),'controllerSHA256':sha(pathlib.Path(__file__)),
   'cacheBytes':sum(p.stat().st_size for p in cache.rglob('*') if p.is_file() and not p.is_symlink()) if cache.exists() else 0}
  write(work/'result-controller.json',outcome)
  assert closed
  result=0 if outcome['inspectionCompleted'] else (inspectExit or compileExit or 1)
  plan.update(outcome='NATIVE_TERMINAL',controllerExit=result,finished=utc());save()
  lease.update(state='finished',finished=plan['finished'],exit=result,closure_state='verified');write(leasePath,lease)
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
for label in ['compile','inspect']:
 p=work/(label+'.log')
 if p.exists():summary[label+'LogTail']=p.read_text()[-4000:]
print(json.dumps(summary),flush=True)
sys.exit(result)
