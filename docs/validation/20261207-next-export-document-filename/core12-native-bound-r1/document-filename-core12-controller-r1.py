#!/usr/bin/env python3
"""One separately admitted original whole-PinkhaKit filename Core12; UNBOUND until actual source and queue closure."""
import pathlib,subprocess,json,datetime,shutil,os,fcntl,resource,re,hashlib,signal,sys,ctypes,time,errno,collections,importlib.util
sys.dont_write_bytecode=True
spec=json.loads(sys.argv[1])
assert spec['executionBinding']['status']=='BOUND_ACTUAL_SOURCE_AND_CURRENT_PEERS', 'UNBOUND filename Core12: no Mac work or native dispatch'
CANCEL=None
def requestCancellation(signum,frame):
 global CANCEL
 CANCEL=signum  # Flag only: no asynchronous raise, reaping or PID signalling.
for cancellationSignal in (signal.SIGTERM,signal.SIGHUP,signal.SIGINT):
 signal.signal(cancellationSignal,requestCancellation)
def checkCancellation():
 if CANCEL is not None:raise InterruptedError('Owned controller cancellation signal '+str(CANCEL))
base=pathlib.Path(spec['base']);repo=pathlib.Path(spec['repository'])
work=base/spec['phase'];admit=base/(spec['phase']+'-admission.json')
assert not work.exists() and not admit.exists();work.mkdir()
package=repo/'Modules/PinkhaKit'
cache=pathlib.Path(spec['cache'])
downloads=pathlib.Path('/Users/m1/builds/pinkha-next-pdf-default-color-255b921a/color-download-cache')
assert downloads.is_dir()
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def cmd(a,timeout=20):
 checkCancellation()
 r=subprocess.run(a,capture_output=True,text=True,timeout=timeout,env=globals().get('env'))
 checkCancellation()
 return {'argv':a,'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
def checked(a,timeout=20):
 r=cmd(a,timeout);assert r['exit']==0,r;return r['stdout']
def write(p,value):p.write_text(json.dumps(value,indent=2,sort_keys=True)+'\n')
def packageManifest():
 names=checked(['git','-C',str(repo),'ls-files','-z','--','Modules/PinkhaKit']).split('\0')
 return {name:{'bytes':(repo/name).stat().st_size,'sha256':sha(repo/name)} for name in names if name}
def bundleManifest(path):
 out={}
 for p in sorted(path.rglob('*')):
  name=str(p.relative_to(path))
  if p.is_symlink():out[name]={'symlink':os.readlink(p)}
  elif p.is_file():out[name]={'bytes':p.stat().st_size,'sha256':sha(p),'mode':p.stat().st_mode & 0o777}
 return out
plan={'UTC':utc(),'source':spec['source'],'host':os.uname().nodename,'phase':spec['phase'],
 'nativeStarted':False,'outcome':'PREPARING',
 'cacheMode':spec['cacheMode'],'originalPackageUnmodified':True,
 'executableEnumeration':'Complete installed numeric PID accounting and actual lease/PID-path checks; no global executable-name inventory or absence of foreign native jobs claimed.',
 'ownIncrementalBytes':spec['diskBytes'],'ownMemory':spec['memoryBytes'],'ownProcessForecast':85,
 'sharedOSBytes':4*1024**3,'sharedMemoryMargin':int(1.5*1024**3),'sharedProcessReserve':120,
 'announcedPeers':spec['peers'],'resolveDeadlineSeconds':180,'testDeadlineSeconds':480,
 'nativeGroupSampledResidentStopBytes':spec['memoryBytes'],
 'RSSGuard':'Installed proc_taskinfo; own process group only, 20Hz aggregate RSS samples and exact wait4 rusage. Sampling is not an OS hard reservation.',
 'developerDirectory':'/Applications/Xcode.app/Contents/Developer',
 'testFilter':spec['filter'],'expectedMethods':spec['methods'],
 'processPolicy':'Owner directive in /Users/m1/AGENTS.md: PID counts and inherited/kernel headroom are diagnostic only; no numerical process-count or simulator admission gate. Actual spawn errors remain failures. OS limits are never modified.',
 'scope':'Exactly twelve original filename-helper Core methods on source0852, whole original PinkhaKit300/fc4 dependency417 and71 references. Current live38 is the preserved punctuation546644 red2FAIL20/82 artifacts; dd37210PASS,043reference1PASS and277red2FAIL8 stay sealed histories. No App2, adapter/PDF/DOCX payload, wholePDF, copy804/color69 or device acceptance.',
 'productAcceptance':'NOT_ASSERTED','originalReferenceCaptureOnly':False}
def save():write(admit,plan)
save()
leasePath=None;child=None;result=125;records=[];locks=[];before=None
try:
 checkCancellation()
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
 accountingPath=pathlib.Path(__file__).with_name('canonical-phase-accounting-r2.py')
 assert sha(accountingPath)=='77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6'
 accountingSpec=importlib.util.spec_from_file_location('pinkha_pdf_original_phase_accounting',accountingPath)
 assert accountingSpec is not None and accountingSpec.loader is not None
 accounting=importlib.util.module_from_spec(accountingSpec);accountingSpec.loader.exec_module(accounting)
 plan['canonicalPhaseAccounting']={'path':str(accountingPath),'sha256':sha(accountingPath),
  'proofs':accounting.validate_proofs(accountingPath.parent/'canonical-phase-proof-inputs'),
  'ownerAndUIObligationsReleased':False}
 registry=pathlib.Path('/Users/m1/.local/state/mac-storage/leases');leases=[]
 finishedPhases=[];plan['finishedResourcePhases']=finishedPhases
 knownActivePhasePaths=set(spec.get('knownActiveFinitePhaseLeasePaths',[]))
 assert all(isinstance(path,str) and str(pathlib.Path(path).parent)==str(registry) for path in knownActivePhasePaths)
 plan['knownActiveFinitePhaseLeasePaths']=sorted(knownActivePhasePaths)
 for p in sorted(registry.glob('*.json')):
  raw=p.read_bytes();v=json.loads(raw);rawSHA=hashlib.sha256(raw).hexdigest()
  executionEvidence=({'path':str(p),'basis':'Current exact ownership review identifies concrete same-phase execution'}
   if str(p) in knownActivePhasePaths else None)
  classification=accounting.classify_resource_phase(v,str(p),rawSHA,execution_evidence=executionEvidence)
  if classification['terminal']:
   finishedPhases.append({'path':str(p),'sha256':rawSHA,'record':v,
    'finiteResourcePhaseClosed':True,'ownerUIObligationsUnchanged':True,
    'otherReservationsAndProtectedDeviceUnchanged':True,'classification':classification})
   continue
  identity=[]
  for field in ['pid','child_pid']:
   pid=v.get(field)
   if not isinstance(pid,int) or pid<=0:continue
   b=ctypes.create_string_buffer(4096);ctypes.set_errno(0);n=lib.proc_pidpath(pid,b,len(b))
   identity.append({'field':field,'pid':pid,'presentInAllPIDSnapshot':pid in globalPIDs if globalPIDs is not None else None,'pathReturn':n,'errno':ctypes.get_errno(),'executable':b.value.decode(errors='replace') if n>0 else None})
  diskFields=[k for k in ['estimate_incremental_bytes','estimatedIncrementalBytes','estimated_incremental_bytes','diskBudgetBytes','incremental_bytes'] if k in v]
  memoryFields=[k for k in ['estimate_incremental_memory_bytes','estimate_memory_bytes','estimatedMemoryBytes','estimated_memory_bytes','memoryBudgetBytes','memory_bytes','ram_bytes'] if k in v]
  deviceOnly=(v.get('schema')=='cherri-app109-owned-device-reservation/1'
   and v.get('exclusiveDeviceScope') is True
   and v.get('uuid')=='FA7778D8-CC73-45AA-9385-C31E2073E312'
   and v.get('runtime')=='com.apple.CoreSimulator.SimRuntime.iOS-27-2'
   and v.get('workspace')=='/Users/m1/builds/cherri-complete202-final-20261202-01/source')
  if not diskFields:
   assert deviceOnly, 'Cannot quantify a live build allocation: '+str(p)
  for field in diskFields+memoryFields:
   assert isinstance(v[field],int) and not isinstance(v[field],bool) and v[field]>=0,(str(p),field)
  leases.append({'path':str(p),'sha256':rawSHA,'record':v,'resourcePhaseClassification':classification,
   'observedPIDExecutableOnly':identity,'ownershipNotInferredFromReusedPID':True,
   'declaredDiskFields':diskFields,'declaredMemoryFields':memoryFields,
   'allocationType':'original_exclusive_device_reservation' if deviceOnly and not diskFields else 'declared_build_allocation',
   'unknownDiskForecast':None if diskFields else 'UNKNOWN, not zero; original named device remains protected',
   'unknownMemoryForecast':None if memoryFields else 'UNKNOWN, not zero',
   'ourRunUsesReservedDevice':False,'deviceOwnershipPreserved':True})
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
  checkCancellation()
  begin=utc();beginMono=time.monotonic();stopReason=None;stoppedAt=None;sentKill=False;observations=[];usage=None
  with (work/(name+'.log')).open('w') as log:
   child=subprocess.Popen(argv,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
   record={'phase':name,'startUTC':begin,'pid':child.pid,'ownProcessGroup':child.pid,'argv':argv,'deadlineSeconds':deadline,'sampledAggregateResidentStopBytes':plan['nativeGroupSampledResidentStopBytes']}
   (work/'native-process.json').write_text(json.dumps(record,indent=2)+'\n')
   lease.update({'state':'running','child_pid':child.pid,'phase':name});leasePath.write_text(json.dumps(lease,indent=2)+'\n')
   plan['nativeStarted']=True;save()
   while True:
    if CANCEL is not None and stopReason is None:stopReason='supervisor-cancellation-signal-'+str(CANCEL)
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
    if CANCEL is not None and sentKill and time.monotonic()-stoppedAt>10:
     raise RuntimeError('Owned native cancellation did not reap within the bounded grace; preserve pending closure')
    time.sleep(0.05)
  closure={}
  for label,identifier in [('pid',child.pid),('group',child.pid)]:
   try:(os.kill if label=='pid' else os.killpg)(identifier,0);closure[label]='STILL_PRESENT'
   except ProcessLookupError:closure[label]='ESRCH'
   except PermissionError:closure[label]='EPERM'
  group=groupInfo(child.pid)
  record.update({'exit':child.returncode,'stopReason':stopReason,'cancellationSignal':CANCEL,'sentSIGKILL':sentKill,'endUTC':utc(),'wallSeconds':time.monotonic()-beginMono,'logSHA256':sha(work/(name+'.log')),'wait4ReapedExactOwnPID':True,'userCPUSeconds':usage.ru_utime,'systemCPUSeconds':usage.ru_stime,'kernelMaximumRSSNativeUnits':usage.ru_maxrss,'kernelRSSPlatform':sys.platform,'observedOwnedGroupResidentBytesPeak':max((v['aggregateResidentBytes'] for v in observations),default=None),'closure':closure,'finalGroup':group})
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
 diskKeys=['estimate_incremental_bytes','estimatedIncrementalBytes','estimated_incremental_bytes','diskBudgetBytes','incremental_bytes']
 memoryKeys=['estimate_incremental_memory_bytes','estimate_memory_bytes','estimatedMemoryBytes','estimated_memory_bytes','memoryBudgetBytes','memory_bytes','ram_bytes']
 processKeys=['estimate_incremental_processes','estimatedProcesses','estimated_processes']
 declared=sum(amount(x['record'],diskKeys) for x in leases if x['declaredDiskFields'])
 foreignMemory=sum(amount(x['record'],memoryKeys) for x in leases if x['declaredMemoryFields'])
 foreignProcesses=sum(amount(x['record'],processKeys) for x in leases)
 pendingDisk=0;pendingMemory=0;pendingProcesses=0
 for peer in plan['announcedPeers']:
  matched=[x for x in leases if peer.get('agent_id') and peer.get('conversation_id') and x['record'].get('agent_id')==peer['agent_id'] and x['record'].get('conversation_id')==peer['conversation_id'] and (not peer.get('workspace') or x['record'].get('workspace')==peer['workspace'])]
  peer['matchedLeasePaths']=[x['path'] for x in matched]
  peer['pendingDisk']=max(0,peer['diskBytes']-sum(amount(x['record'],diskKeys) for x in matched))
  peer['pendingMemory']=max(0,peer['memoryBytes']-sum(amount(x['record'],memoryKeys) for x in matched))
  peer['pendingProcesses']=max(0,peer['processes']-sum(amount(x['record'],processKeys) for x in matched))
  pendingDisk+=peer['pendingDisk'];pendingMemory+=peer['pendingMemory'];pendingProcesses+=peer['pendingProcesses']
 budget=declared+pendingDisk+plan['ownIncrementalBytes']+plan['sharedOSBytes']
 memoryBudget=foreignMemory+pendingMemory+plan['ownMemory']+plan['sharedMemoryMargin']
 processBudget=foreignProcesses+pendingProcesses+plan['ownProcessForecast']+plan['sharedProcessReserve']
 ownPaths={str(repo),str(cache),str(downloads),str(base)}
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
  expectedKit='fc4b0aca347e6ad9f9172231b3f06d0fba184fea'
  pins=json.loads((package/'Package.resolved').read_text())['pins']
  assert len(pins)==1 and pins[0]['identity']=='torahinspectorkit' and pins[0]['state']['revision']==expectedKit
  assert sha(repo/'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFLongNumberedRootFootnoteTests.swift')==spec['fixtureSHA256']
  assert spec['filenameHelperSHA256']=='25eb6d1a9dbf99e17579dabcdcd96db9285978f3af4ef3a36a56b083f2c67fef'
  assert sha(repo/'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportFileName.swift')==spec['filenameHelperSHA256']
  assert spec['filenameFixtureSHA256']=='9c3ff37f85da400e4aff94315c76e1dfe5284d93bb32a9634ecf69ec83221af8'
  assert sha(repo/'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDocumentExportFileNameTests.swift')==spec['filenameFixtureSHA256']
  assert spec['contextFixtureSHA256']=='743682c59393dca9a0e0e58b1cc9a6fe62fb83b7bc9ec3c7955cb4c281a2ac2c'
  assert sha(repo/'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFNumberedRootContextTests.swift')==spec['contextFixtureSHA256']
  assert sha(repo/'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFLongBodyParagraphTests.swift')=='e86d7dda096d62bd16d38d8bbf139409515720e3434f58d0e6114a2296abe211'
  assert sha(repo/'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFBoundedParagraphTests.swift')=='6e3ad402b2616eb9a62479051cd606c4007dbfed957c554a06169f75ace942e0'
  assert sha(repo/'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFLegacyStructure.swift')=='ba33efc5b61977fbfd9bde9fc615a7d0e959cc4d39420de882a5892b5f19eb68'
  assert spec['writerSHA256']=='b670d1d99478e73280ef4247380abc44255bed4ed35fe2af24ddb5ca7ed08ae1'
  assert sha(repo/'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift')==spec['writerSHA256']
  for path in [base/'native-workspace.lock',cache.parent/'original-package-cache.lock',downloads.parent/'native-workspace.lock']:
   lock=path.open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(lock)
  if spec['cacheMode']=='NEW_COLD':assert not cache.exists()
  else:
   assert spec['cacheMode']=='WARM_EXCLUSIVE' and cache.is_dir()
   # Actual newest warm-cache owner is the preserved red punctuation phase.
   # Numeric PIDs in these historical receipts are data, never signal authority.
   punctuation=spec['previous']
   assert punctuation['source']=='546644d4984b371a4fe528d1060e59468e67bf81'
   assert punctuation['bundleUse']=='CURRENT_LIVE_AND_SEALED_RED_BASELINE'
   for key,hashKey in [('receipt','receiptSHA256'),('nativeLog','nativeLogSHA256'),
       ('reconciliation','reconciliationSHA256'),('nativeIndependentClosure','nativeIndependentClosureSHA256'),
       ('manifest','manifestSHA256'),('closedPacket','closedPacketSHA256'),
       ('completePacket','completePacketSHA256'),('archiveManifest','archiveManifestSHA256'),
       ('sourceInputs','sourceInputsSHA256'),('dependencyBefore','dependencyBeforeSHA256')]:
    assert sha(pathlib.Path(punctuation[key]))==punctuation[hashKey]
   punctuationResult=json.loads(pathlib.Path(punctuation['receipt']).read_text())
   punctuationMethods=['testOriginalLongHebrewPunctuationBodyDocuments','testOriginalLongHebrewPunctuationCanonicalTableCells']
   assert punctuationResult['source']==punctuation['source'] and punctuationResult['phase']=='hebrew-punctuation-baseline-r1'
   assert punctuationResult['repository']==punctuation['repository'] and punctuationResult['cache']==str(cache)
   assert punctuationResult['ownedClosureVerified'] and punctuationResult['inputsStable'] and punctuationResult['dependencyStable']
   assert punctuationResult['additionalInputsStable'] and punctuationResult['additionalInputCount']==71
   assert punctuationResult['resolveExit']==0 and punctuationResult['testExit']==1
   assert punctuationResult['nativeAcceptance'] is False and punctuationResult['productAcceptance']=='NOT_ASSERTED'
   assert punctuationResult['originalReferenceCaptureOnly'] is False
   assert punctuationResult['startedMethods']==punctuationResult['failedMethods']==punctuationMethods and punctuationResult['passedMethods']==[]
   assert punctuationResult['nativeCaseSummaries']==[['2','20','0'],['2','20','0'],['2','20','0']]
   assert punctuationResult['inputCount']==297 and punctuationResult['dependencyCount']==417
   assert len(punctuationResult['artifactFiles'])==82 and sum(v['bytes'] for v in punctuationResult['artifactFiles'].values())==3141784
   assert bundleManifest(pathlib.Path(punctuation['artifacts']))==punctuationResult['artifactFiles']
   punctuationBundle=json.loads(pathlib.Path(punctuation['manifest']).read_text())
   assert len(punctuationBundle)==38 and punctuationResult['binary']['members']==38
   assert punctuationResult['binary']['sealed']==punctuation['bundle'] and punctuationResult['binary']['original']==punctuation['liveBinary']
   assert bundleManifest(pathlib.Path(punctuation['bundle']))==punctuationBundle
   assert bundleManifest(pathlib.Path(punctuation['liveBinary']))==punctuationBundle
   punctuationSourceInputs=json.loads(pathlib.Path(punctuation['sourceInputs']).read_text())
   assert len(punctuationSourceInputs)==297
   assert sha(pathlib.Path(punctuation['sourceInputsAfter']))==punctuation['sourceInputsSHA256']
   assert sha(pathlib.Path(punctuation['dependencyAfter']))==punctuation['dependencyBeforeSHA256']
   for name,value in punctuationSourceInputs.items():
    oldPath=pathlib.Path(punctuation['repository'])/name
    assert oldPath.is_file() and not oldPath.is_symlink()
    assert {'bytes':oldPath.stat().st_size,'sha256':sha(oldPath)}==value
   for item in punctuation['finishedLeases']:
    oldLeasePath=pathlib.Path(item['path'])
    assert oldLeasePath.stat().st_size==item['bytes'] and sha(oldLeasePath)==item['sha256']
    oldLease=json.loads(oldLeasePath.read_text())
    assert oldLease['state']=='finished' and oldLease['closure_state']=='verified' and not oldLease.get('closure_pending',False)
    assert oldLease['agent_id']=='agent-ebb7b5e133444fe2b05edab1e3730b6d' and oldLease['conversation_id']=='conv-255b921ab603498188a57fe1ea49dfdb'
   write(work/'previous-punctuation-cache-custody.json',punctuation)
   previous=spec['retainedNumberedCandidate']
   previousReceipt=pathlib.Path(previous['receipt'])
   assert sha(previousReceipt)==previous['receiptSHA256']
   prior=json.loads(previousReceipt.read_text())
   assert prior['ownedClosureVerified'] and prior['inputsStable'] and prior['dependencyStable']
   previousMethods=["testUnprovedContextsNeverSelectBoundedParagraphLayout","testUnprovedBodyProfilesAndSourceContextsRemainExcluded","testOriginalLongSingleDigitRootPreservesGeneratedPrefixAndLinks","testOriginalLongTwoDigitRootPreservesGeneratedPrefixAndLinks","testBoundedOriginalStyledFootnotesMatchOriginalGlyphsAndNativePainting","testOriginalLongStyledDescendantFootnoteExportsWithImageAndReciprocalLinks","testOriginalLongStyledTableInsideFootnoteExportsCanonicalRowsAndImages","testUnprovedFontAndDecorationContextsRemainExcluded","testBoundedGeneratedRootsMatchImmutableOriginalContextAndPainting","testUnprovedGeneratedRootPrefixesAndContinuationContextsRemainExcluded"]
   assert prior['source']=='dd3724011258f5a8a748fee179ef511d71ecee02'
   assert prior['nativeAcceptance'] is True and prior['resolveExit']==0 and prior['testExit']==0
   assert prior['originalReferenceCaptureOnly'] is False and prior['productAcceptance']=='NOT_ASSERTED'
   assert prior['startedMethods']==prior['passedMethods']==previousMethods and prior['failedMethods']==[]
   assert prior['nativeCaseSummaries']==[["1","0","0"],["1","0","0"],["2","0","0"],["3","0","0"],["1","0","0"],["2","0","0"],["10","0","0"],["10","0","0"]]
   assert prior['inputCount']==294 and prior['dependencyCount']==417 and prior['binary']['members']==38
   assert len(prior['artifactFiles'])==136 and sum(v['bytes'] for v in prior['artifactFiles'].values())==250253142
   assert sum(name.endswith('.rgba.deflate') for name in prior['artifactFiles'])==55
   assert bundleManifest(pathlib.Path(previous['artifacts']))==prior['artifactFiles']
   assert sha(pathlib.Path(previous['nativeIndependentClosure']))==previous['nativeIndependentClosureSHA256']
   assert sha(pathlib.Path(previous['closedPacket']))==previous['closedPacketSHA256']
   assert sha(pathlib.Path(previous['reconciliation']))==previous['reconciliationSHA256']
   assert sha(pathlib.Path(previous['completePacket']))==previous['completePacketSHA256']
   assert sha(pathlib.Path(previous['independentClosure']))==previous['independentClosureSHA256']
   assert sha(pathlib.Path(previous['archiveManifest']))==previous['archiveManifestSHA256']
   assert sha(pathlib.Path(previous['sealResult']))==previous['sealResultSHA256']
   previousBundle=pathlib.Path(previous['bundle'])
   previousManifest=pathlib.Path(previous['manifest'])
   assert sha(previousManifest)==previous['manifestSHA256']
   expectedBundle=json.loads(previousManifest.read_text())
   assert len(expectedBundle)==38 and bundleManifest(previousBundle)==expectedBundle
   assert prior['binary']['sealed']==previous['bundle'] and prior['binary']['original']==previous['liveBinary']
   assert prior['additionalInputsStable'] is True and prior['additionalInputCount']==71
   assert sha(pathlib.Path(previous['nativeLog']))==previous['nativeLogSHA256']
   assert previous['bundleUse']=='SEALED_ONLY_HISTORICAL_NUMBERED_CANDIDATE'
   write(work/'previous-cache-custody.json',previous)
   # The original capture remains exact sealed history; its old live path
   # is intentionally not compared with the accepted later candidate bundle.
   previous=spec['retainedOriginalReference']
   previousReceipt=pathlib.Path(previous['receipt'])
   assert sha(previousReceipt)==previous['receiptSHA256']
   prior=json.loads(previousReceipt.read_text())
   assert prior['ownedClosureVerified'] and prior['inputsStable'] and prior['dependencyStable']
   previousMethods=['testCaptureImmutableOriginalNumberedRootOracle']
   assert prior['source']=='0434644ea14d526e5e4583237deaa2022a9332f9'
   assert prior['nativeAcceptance'] is True and prior['resolveExit']==0 and prior['testExit']==0
   assert prior['originalReferenceCaptureOnly'] is True and prior['productAcceptance']=='NOT_ASSERTED'
   assert prior['startedMethods']==prior['passedMethods']==previousMethods and prior['failedMethods']==[]
   assert prior['nativeCaseSummaries']==[['1','0','0'],['1','0','0'],['1','0','0']]
   assert prior['inputCount']==292 and prior['dependencyCount']==417 and prior['binary']['members']==38
   assert len(prior['artifactFiles'])==37 and sum(v['bytes'] for v in prior['artifactFiles'].values())==131937072
   assert sum(name.endswith('.rgba.deflate') for name in prior['artifactFiles'])==32
   assert bundleManifest(pathlib.Path(previous['artifacts']))==prior['artifactFiles']
   assert sha(pathlib.Path(previous['nativeIndependentClosure']))==previous['nativeIndependentClosureSHA256']
   assert sha(pathlib.Path(previous['closedPacket']))==previous['closedPacketSHA256']
   assert sha(pathlib.Path(previous['reconciliation']))==previous['reconciliationSHA256']
   assert sha(pathlib.Path(previous['completePacket']))==previous['completePacketSHA256']
   assert sha(pathlib.Path(previous['independentClosure']))==previous['independentClosureSHA256']
   assert sha(pathlib.Path(previous['archiveManifest']))==previous['archiveManifestSHA256']
   assert sha(pathlib.Path(previous['sealResult']))==previous['sealResultSHA256']
   previousBundle=pathlib.Path(previous['bundle'])
   previousManifest=pathlib.Path(previous['manifest'])
   assert sha(previousManifest)==previous['manifestSHA256']
   expectedBundle=json.loads(previousManifest.read_text())
   assert bundleManifest(previousBundle)==expectedBundle
   assert previous['bundleUse']=='SEALED_ONLY_HISTORICAL_REFERENCE'
   write(work/'retained-original-reference-custody.json',previous)
   # Historical red baseline stays sealed and separately labelled; its older
   # binary is never substituted for the actual latest accepted candidate live bundle.
   red=spec['retainedOriginalNumberedBaseline']
   assert red['source']=='27759903b7abe28c75f732c30aea1fcfbc585099'
   for key,hashKey in [('receipt','receiptSHA256'),('closedPacket','closedPacketSHA256'),
       ('completePacket','completePacketSHA256'),('reconciliation','reconciliationSHA256'),
       ('independentClosure','independentClosureSHA256'),('archiveManifest','archiveManifestSHA256'),
       ('sealResult','sealResultSHA256'),('manifest','manifestSHA256')]:
    assert sha(pathlib.Path(red[key]))==red[hashKey]
   redResult=json.loads(pathlib.Path(red['receipt']).read_text())
   redMethods=['testOriginalLongSingleDigitRootPreservesGeneratedPrefixAndLinks','testOriginalLongTwoDigitRootPreservesGeneratedPrefixAndLinks']
   assert redResult['source']==red['source'] and redResult['nativeAcceptance'] is False
   assert redResult['ownedClosureVerified'] and redResult['inputsStable'] and redResult['dependencyStable']
   assert redResult['resolveExit']==0 and redResult['testExit']==1
   assert redResult['startedMethods']==redResult['failedMethods']==redMethods and redResult['passedMethods']==[]
   assert redResult['nativeCaseSummaries']==[['2','8','0'],['2','8','0'],['2','8','0']]
   assert redResult['inputCount']==289 and redResult['dependencyCount']==417 and redResult['binary']['members']==38
   assert len(redResult['artifactFiles'])==24
   assert sum(n.endswith('-short.pdf') for n in redResult['artifactFiles'])==8
   assert sum(n.endswith('-short-fidelity.json') for n in redResult['artifactFiles'])==8
   assert sum(n.endswith('-long-error.json') for n in redResult['artifactFiles'])==8
   assert bundleManifest(pathlib.Path(red['bundle']))==json.loads(pathlib.Path(red['manifest']).read_text())
   assert bundleManifest(pathlib.Path(red['receipt']).parent/'artifacts')==redResult['artifactFiles']
   write(work/'retained-original-red-baseline.json',red)
  storagePlan=json.loads(checked(['/Users/m1/.local/bin/mac-storage','plan','--workspace',str(repo),'--project','Anytype / Pinkha','--profile','original-PinkhaKit-document-filename-'+spec['phase']],30))
  assert storagePlan['workspace']==str(repo)
  write(work/'storage-plan.json',storagePlan)
  workspaceLock=(registry.parent/'locks'/storagePlan['workspace_lock_key']).open('a')
  fcntl.flock(workspaceLock,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(workspaceLock)
  key='pinkha-next-pdf-255b921a-'+spec['phase']
  leasePath=registry/(key+'.json');assert not leasePath.exists()
  lease={**storagePlan,'state':'reserved','job_key':key,'project':'Anytype / Pinkha',
   'profile':'full-original-PinkhaKit-document-filename','workspace':str(repo),'cache':str(cache),'packages':str(downloads),
   'pid':os.getpid(),'started':utc(),'estimate_incremental_bytes':plan['ownIncrementalBytes'],
   'estimate_incremental_memory_bytes':plan['ownMemory'],'estimate_incremental_processes':85,
   'conversation_id':'conv-255b921ab603498188a57fe1ea49dfdb','agent_id':'agent-ebb7b5e133444fe2b05edab1e3730b6d'}
  write(leasePath,lease)
  plan.update(outcome='ADMITTED',leasePath=str(leasePath));save()
  before=packageManifest();write(work/'inputs-before.json',before)
  assert len(before)==spec['sourceFreeze']['packageTrackedInputCount']==300
  frozenReceipt=pathlib.Path(spec['sourceFreeze']['receipt'])
  assert sha(frozenReceipt)==spec['frozenSourceReceiptSHA256']
  frozenSource=json.loads(frozenReceipt.read_text())
  assert frozenSource['newSource']==spec['source'] and frozenSource['sourceCount']==300
  assert frozenSource['status']=='SOURCE_FROZEN_PUBLISHED_COMMIT' and frozenSource['parents']==['c4e644ee051470ceaecaa54d88cac51769b54ab5']
  assert frozenSource['publicRefMutation'] is False and frozenSource['oldNativeCacheNotAccessed'] is True
  assert before=={n:{'bytes':v['bytes'],'sha256':v['sha256']} for n,v in frozenSource['sourceManifest'].items()}
  additionalExpected=spec.get('additionalInputFiles',{})
  assert len(additionalExpected)==71 and sum(v['bytes'] for v in additionalExpected.values())==239563156
  assert additionalExpected=={n:{'bytes':v['bytes'],'sha256':v['sha256']} for n,v in frozenSource['referenceInputs'].items()}
  assert spec['additionalInputGitBlobs']=={n:v['gitBlob'] for n,v in frozenSource['referenceInputs'].items()}
  oracle=spec['originalNumberedOracle']
  assert oracle['sha256']=='70a6183b05b8b9605ee6755094865cfdcf787a206c739ae9a5ef92831de13402'
  assert additionalExpected[oracle['path']]=={'bytes':1866,'sha256':oracle['sha256']}
  assert not any(spec.get(key,False) for key in ['captureOriginalStyledOracle','captureOriginalFootnoteOracle','captureOriginalBodyOracle','captureOriginalNumberedRootOracle'])
  assert not any(key.startswith('PINKHA_CAPTURE_') for key in os.environ), 'Capture environment forbidden in original filename Core12'
  expectedPairs=[["PinkhaDocumentExportFileNameTests","testPreservesOrdinaryHebrewNiqqudEnglishAndMixedTitleBytes"],["PinkhaDocumentExportFileNameTests","testTrimsOnlyEdgesAndKeepsInternalWhitespace"],["PinkhaDocumentExportFileNameTests","testReplacesSeparatorsAndControlScalarsWithoutDecoding"],["PinkhaDocumentExportFileNameTests","testPreservesDecomposedSequencesVariationSelectorsAndEmojiJoiners"],["PinkhaDocumentExportFileNameTests","testUsesOriginalFallbackForEmptyWhitespaceAndDotOnlyStems"],["PinkhaDocumentExportFileNameTests","testKeepsLiteralPercentSequencesAndActualFormatExtension"],["PinkhaDocumentExportFileNameTests","testBoundsASCIIByCompleteComponentBytesIncludingExtension"],["PinkhaDocumentExportFileNameTests","testBoundsMultibyteHebrewWithoutSplittingAScalar"],["PinkhaDocumentExportFileNameTests","testDoesNotSplitACombiningSequenceOrEmojiAtTheByteBoundary"],["PinkhaDocumentExportFileNameTests","testFallsBackWhenTheFirstCompleteGraphemeCannotFit"],["PinkhaDocumentExportFileNameTests","testTruncationCannotProduceAnUnusableDotOnlyPrefix"],["PinkhaDocumentExportFileNameTests","testNamingIsDeterministicAndDoesNotMutateTheOriginalTitle"]]
  assert spec['classes']==list(dict.fromkeys(c for c,m in expectedPairs))
  assert spec['methods']==[m for c,m in expectedPairs]
  assert spec['filter']=='|'.join(c+'/'+m for c,m in expectedPairs)
  assert sha(repo/'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFLongStyledParagraphTests.swift')=='2932137b38bcc05829c924295a51fd5c441caf6ad1cffb23c02af55b8bcbeaee'
  assert sha(repo/'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFLongStyledFootnoteTests.swift')=='b3f0c5ed42584f28f22a4abc69341f91d4f066e1207d5594c4ee524f2be89611'
  def additionalManifest():
   values={}
   for name,expected in additionalExpected.items():
    path=repo/name
    assert path.is_file() and not path.is_symlink()
    actual={'bytes':path.stat().st_size,'sha256':sha(path)}
    assert actual==expected,(name,actual,expected)
    blob=checked(['git','-C',str(repo),'rev-parse',spec['source']+':'+name]).strip()
    assert checked(['git','-C',str(repo),'hash-object',str(path)]).strip()==blob
    values[name]={**actual,'gitBlob':blob}
   return values
  additionalBefore=additionalManifest();write(work/'additional-inputs-before.json',additionalBefore)
  assert {n:v['gitBlob'] for n,v in additionalBefore.items()}==spec['additionalInputGitBlobs']
  for name,value in additionalBefore.items():
   path=work/'additional-source-inputs'/name;path.parent.mkdir(parents=True,exist_ok=True)
   shutil.copy2(repo/name,path);assert sha(path)==value['sha256']
  for relative,value in before.items():
   p=work/'source-inputs'/relative;p.parent.mkdir(parents=True,exist_ok=True)
   p.write_bytes((repo/relative).read_bytes());assert sha(p)==value['sha256']
  oldManifest=pathlib.Path('/Users/m1/builds/pinkha-next-pdf-default-color-255b921a/native-default-color-r1/dependency-inputs.json')
  assert sha(oldManifest)=='b59d6f7e7da217b7a470a97355d6ea612e5dba2324679ed99cb2ac16fffdbbe3'
  originalDependencies=json.loads(oldManifest.read_text())
  originalKit=[x for x in originalDependencies if x['name']=='TorahInspectorKit']
  assert len(originalKit)==1
  expectedDependency=originalKit[0]['files'];assert len(expectedDependency)==417
  (work/'previous-exact-dependency-inputs.json').write_bytes(oldManifest.read_bytes())
  developer=pathlib.Path(plan['developerDirectory'])
  env=dict(os.environ,DEVELOPER_DIR=str(developer),PINKHA_AUTHORING_ARTIFACTS=str(work/'artifacts'))
  (work/'artifacts').mkdir()
  # Same real Apple SwiftPM graph as the package's original manifest. Each
  # phase has its own captured group and finite deadline.
  swift=str(developer/'Toolchains/XcodeDefault.xctoolchain/usr/bin/swift')
  versions={'swift':cmd([swift,'--version']),'xcode':cmd([str(developer/'usr/bin/xcodebuild'),'-version']),
   'sdk':cmd(['/usr/bin/xcrun','--sdk','macosx','--show-sdk-path']),'developerDirectory':str(developer)}
  assert all(versions[k]['exit']==0 for k in ['swift','xcode','sdk'])
  assert 'Xcode 27.0' in versions['xcode']['stdout']
  write(work/'toolchain.json',versions)
 if plan['outcome']=='ADMITTED':
  common=['--package-path',str(package),'--scratch-path',str(cache),'--cache-path',str(downloads)]
  resolveExit=runNative([swift,'package',*common,'resolve'],'resolve',plan['resolveDeadlineSeconds'])
  testExit=None;depBefore=None;depAfter=None;binary=None
  if resolveExit==0:
   assert before==packageManifest(),'Original package changed during genuine resolution'
   dep=cache/'checkouts/TorahInspectorKit'
   assert checked(['git','-C',str(dep),'rev-parse','HEAD']).strip()==expectedKit
   assert not checked(['git','-C',str(dep),'status','--porcelain']).strip()
   def dependencyManifest():
    names=checked(['git','-C',str(dep),'ls-files','-z']).split('\0')
    return {name:sha(dep/name) for name in names if name}
   depBefore=dependencyManifest();assert depBefore==expectedDependency
   write(work/'dependency-before.json',depBefore)
   for relative,digest in depBefore.items():
    p=work/'dependency-inputs/TorahInspectorKit'/relative;p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes((dep/relative).read_bytes());assert sha(p)==digest
   state=json.loads((cache/'workspace-state.json').read_text())
   write(work/'workspace-state-before.json',state)
   dependencies=state['object']['dependencies']
   assert len(dependencies)==1
   assert dependencies[0]['packageRef']['identity']=='torahinspectorkit'
   assert dependencies[0]['state']['checkoutState']['revision']==expectedKit
   testExit=runNative([swift,'test',*common,'--disable-automatic-resolution','--jobs','1',
                      '--filter',spec['filter']],'native-test',plan['testDeadlineSeconds'])
   depAfter=dependencyManifest();write(work/'dependency-after.json',depAfter)
   assert checked(['git','-C',str(dep),'rev-parse','HEAD']).strip()==expectedKit
   assert not checked(['git','-C',str(dep),'status','--porcelain']).strip()
  after=packageManifest();write(work/'inputs-after.json',after)
  punctuationAfter={}
  for name,value in punctuationSourceInputs.items():
   oldPath=pathlib.Path(punctuation['repository'])/name
   assert oldPath.is_file() and not oldPath.is_symlink()
   punctuationAfter[name]={'bytes':oldPath.stat().st_size,'sha256':sha(oldPath)}
  punctuationStable=(punctuationAfter==punctuationSourceInputs
   and bundleManifest(pathlib.Path(punctuation['bundle']))==punctuationBundle
   and bundleManifest(pathlib.Path(punctuation['artifacts']))==punctuationResult['artifactFiles'])
  assert punctuationStable, 'Retained original punctuation source/sealed products/artifacts changed'
  write(work/'previous-punctuation-source-after.json',punctuationAfter)
  additionalAfter=additionalManifest();write(work/'additional-inputs-after.json',additionalAfter)
  status=checked(['git','-C',str(repo),'status','--porcelain'])
  logPath=work/'native-test.log';logText=logPath.read_text() if logPath.exists() else ''
  classes=spec.get('classes',['PinkhaDocumentExportFileNameTests'])
  assert classes and all(re.fullmatch(r'Pinkha\w+Tests',c) for c in classes)
  className='(?:'+'|'.join(re.escape(c) for c in classes)+')'
  pattern=r"Test Case '-\[(?:\w+\.)?"+className+r" (test\w+)\]' "
  started=re.findall(pattern+'started',logText);passed=re.findall(pattern+'passed',logText);failed=re.findall(pattern+'failed',logText)
  summaries=re.findall(r'Executed (\d+) tests?, with (\d+) failures? \((\d+) unexpected\)',logText)
  if started:
   products=[cache/'out/Products/Debug/PinkhaKitTests.xctest']
   products += sorted(cache.glob('*/debug/PinkhaKitPackageTests.xctest'))
   products=[p for p in products if p.is_dir()]
   assert len(products)==1,[str(p) for p in products]
   live=products[0];sealed=work/'sealed-native-products'/live.name
   sealed.parent.mkdir();shutil.copytree(live,sealed,symlinks=True)
   originalBundle=bundleManifest(live);sealedBundle=bundleManifest(sealed)
   assert originalBundle==sealedBundle
   write(work/'binary-manifest.json',sealedBundle)
   binary={'original':str(live),'sealed':str(sealed),'members':len(sealedBundle),
    'regularFiles':sum('sha256' in value for value in sealedBundle.values()),
    'manifestSHA256':sha(work/'binary-manifest.json'),
    'executableMembers':[name for name in sealedBundle if name.startswith('Contents/MacOS/')]}
  sameInputs=before==after and additionalBefore==additionalAfter and not status.strip() and punctuationStable
  sameDependency=depBefore is not None and depBefore==depAfter==expectedDependency
  namesCorrect=collections.Counter(started)==collections.Counter(spec['methods'])
  methodAcceptance=(CANCEL is None and testExit==0 and namesCorrect and collections.Counter(passed)==collections.Counter(spec['methods']) and not failed)
  closed=all(all(v=='ESRCH' for v in record['closure'].values()) and not record['finalGroup']['pids'] for record in records)
  outcome={'source':spec['source'],'phase':spec['phase'],'repository':str(repo),'cache':str(cache),
   'resolveExit':resolveExit,'testExit':testExit,'phases':records,'inputsStable':sameInputs,
   'dependencyStable':sameDependency,'inputCount':len(before),'dependencyCount':len(depBefore or {}),
   'additionalInputsStable':additionalBefore==additionalAfter,'additionalInputCount':len(additionalBefore),'additionalInputs':additionalBefore,
   'expectedMethods':spec['methods'],'startedMethods':started,'passedMethods':passed,'failedMethods':failed,
   'nativeCaseSummaries':summaries,'methodSetMatches':namesCorrect,'nativeAcceptance':methodAcceptance and sameInputs and sameDependency and closed,
   'ownedClosureVerified':closed,'binary':binary,'gitStatusAfter':status,'finished':utc(),
   'writerSHA256':sha(repo/'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift'),
   'fixtureSHA256':sha(repo/'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFLongNumberedRootFootnoteTests.swift'),
   'contextFixtureSHA256':sha(repo/'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFNumberedRootContextTests.swift'),
   'filenameHelperSHA256':sha(repo/'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportFileName.swift'),
   'filenameFixtureSHA256':sha(repo/'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDocumentExportFileNameTests.swift'),
   'retainedPunctuationStable':punctuationStable,'validationScope':'CORE_FILENAME_HELPER12_ONLY',
   'app2Status':'NOT_RUN','adapterAndPayloadAcceptance':'NOT_ASSERTED',
   'baselineObservationOnly':False,
   'originalReferenceCaptureOnly':False,'productAcceptance':'NOT_ASSERTED',
    'originalStrictFixtureSHA256':sha(repo/'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFBoundedParagraphTests.swift'),
   'changedInputs':{p:[before.get(p),after.get(p)] for p in before.keys()|after.keys() if before.get(p)!=after.get(p)},
   'controllerSHA256':sha(pathlib.Path(__file__)),'artifactFiles':bundleManifest(work/'artifacts'),
   'cacheBytes':sum(p.stat().st_size for p in cache.rglob('*') if p.is_file() and not p.is_symlink())}
  assert closed
  rawOutcomeExit=0 if outcome['nativeAcceptance'] else (testExit or resolveExit or 1)
  result=125 if CANCEL is not None or rawOutcomeExit<0 else rawOutcomeExit
  if CANCEL is not None:outcome['nativeAcceptance']=False
  outcome.update(cancellationSignal=CANCEL,rawOutcomeExit=rawOutcomeExit,controllerOutcomeExit=result)
  write(work/'result-controller.json',outcome)
  plan.update(outcome='NATIVE_TERMINAL',controllerExit=result,rawOutcomeExit=rawOutcomeExit,cancellationSignal=CANCEL,finished=utc());save()
  lease.update(state='finished',finished=plan['finished'],exit=result,closure_state='verified');write(leasePath,lease)
except Exception as error:
 plan.update({'error':repr(error),'errorType':type(error).__name__,'cancellationSignal':CANCEL,'resolveExit':globals().get('resolveExit'),'testExit':globals().get('testExit'),'finished':utc()})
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
summary={k:v for k,v in plan.items() if k not in ['processSamples','uidPIDs','globalPIDs','liveLeases','finishedResourcePhases','memory']}
summary['finishedResourcePhaseRecordsRetained']=len(plan.get('finishedResourcePhases',[]))
if (work/'result-controller.json').exists():summary['result']=json.loads((work/'result-controller.json').read_text())
for label in ['resolve','native-test']:
 p=work/(label+'.log')
 if p.exists():summary[label+'LogTail']=p.read_text()[-6000:]
print(json.dumps(summary),flush=True)
sys.exit(result)
