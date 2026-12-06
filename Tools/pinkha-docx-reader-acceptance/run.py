#!/usr/bin/env python3
# One installed original reader invocation; requires a fresh guarded unique workspace.
import pathlib,subprocess,json,datetime,shutil,os,fcntl,resource,re,hashlib,signal,sys,ctypes,time
sys.dont_write_bytecode=True
spec=json.loads(sys.argv[1])
base=pathlib.Path(spec['base'])
repo=base/'repository';work=base/'native-complete-preview-r1'
admit=base/'native-complete-preview-r1-admission.json'
assert not work.exists() and not admit.exists()
def utc(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def cmd(a,timeout=20):
 r=subprocess.run(a,capture_output=True,text=True,timeout=timeout)
 return {'argv':a,'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
plan={'UTC':utc(),'source':spec['source'],'host':os.uname().nodename,
 'nativeStarted':False,'outcome':'PREPARING','executableEnumeration':'Unavailable; prior ps comm and numeric calls timed out. Native PID accounting does not imply no compiler.',
 'announcedOtherNative':'Root approved one installed qlmanage full-content check of original closed ZIP3 artifact1a228908, no export/compiler replay, no generator/typeforce/cache/reset/GUI. Research Core10 terminal08:20:17; only0.2GiB/256MiB custody. Engine Handler7 terminal/sealed; new source-only32MiB/128MiB. Root no native/archive future allocation. All current foreign declarations and OS4GiB retained.',
 'ownIncrementalBytes':512*1024**2,'sharedOSBytes':4*1024**3,'ownMemory':1024**3,'sharedOSMemory':2*1024**3,'sharedMemoryMargin':1024**3,
 'memoryBudget':int(4.5*1024**3),'ownProcessForecast':40,'sharedProcessReserve':160,'processBudget':200,'announcedEngineDiskBytes':0}
def save(): admit.write_text(json.dumps(plan,indent=2)+'\n')
save()
leasePath=None;child=None;result=125
try:
 assert os.getuid()==os.geteuid()==501
 header=pathlib.Path('/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/include/sys/proc_info.h')
 libHeader=header.parent.parent/'libproc.h'
 h=header.read_text()
 assert sha(header)=='e427fa96b348537b21552b9de71e01039410bcad2cedee5584c5e5fddafd70fc'
 for name,value in [('PROC_ALL_PIDS',1),('PROC_UID_ONLY',4),('PROC_RUID_ONLY',5)]:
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
 mem=cmd(['/usr/bin/memory_pressure','-Q']);hw=cmd(['/usr/sbin/sysctl','-n','hw.memsize'])
 assert mem['exit']==hw['exit']==0
 percentage=int(re.search(r'System-wide memory free percentage:\s*(\d+)%',mem['stdout']).group(1))
 available=int(hw['stdout'].strip())*percentage//100
 declared=sum(x['record'].get('estimate_incremental_bytes',0) for x in leases)
 budget=declared+plan['ownIncrementalBytes']+plan['sharedOSBytes']+int(0.3*1024**3)
 foreignMemory=sum(x['record'].get('estimatedMemoryBytes',x['record'].get('estimated_memory_bytes',0)) for x in leases)
 assert isinstance(foreignMemory,int) and foreignMemory>=0
 plan['memoryBudget']+=foreignMemory
 plan['foreignDeclaredMemoryBytes']=foreignMemory
 plan.update({'processAPI':'installed libproc proc_listpids, two complete snapshots; conservative UID/RUID and global unions',
 'procHeaderSHA':sha(header),'libprocHeaderSHA':sha(libHeader),'processSamples':samples,
 'uidPIDs':uidPIDs,'globalPIDs':globalPIDs,'uidCount':len(uidPIDs),'globalCount':len(globalPIDs),'uidLimit':uidLimit,'rlimit':[soft,hard],'kernMaxProc':maximum,'kernMaxProcPerUID':peruid,
 'diskFree':shutil.disk_usage(base).free,'liveLeases':leases,'foreignIncrementalBytes':declared,'diskBudget':budget,'otherArtifactBytes':int(0.3*1024**3),
 'memory':mem,'memoryAvailableEstimate':available,'measurementUTC':utc()})
 save()
 if plan['diskFree']<budget or available<plan['memoryBudget'] or uidLimit-len(uidPIDs)<plan['processBudget'] or maximum-len(globalPIDs)<plan['processBudget']:
  plan['outcome']='NO_DISPATCH';result=2;save()
 else:
  head=cmd(['git','-C',str(repo),'rev-parse','HEAD']);status=cmd(['git','-C',str(repo),'status','--porcelain'])
  assert head['exit']==status['exit']==0 and head['stdout'].strip()==plan['source'] and not status['stdout'].strip()
  witnessPath=repo/'Tools/pinkha-docx-reader-acceptance/original-zip3-witness.json'
  witness=json.loads(witnessPath.read_text())
  docx=base/'input/Pinkha.docx'
  assert sha(docx)==witness['artifact']['sha256'] and docx.stat().st_size==witness['artifact']['bytes']
  assert sha(base/'input/PinkhaNativeImageDOCXAcceptanceTests.swift')==witness['artifact']['sourceFixtureSHA256']
  assert sha(base/'input/PinkhaNativeDocumentExporter.swift')==witness['nativeExport']['adapterSHA256']
  originalResult=json.loads((base/'input/native-export-result.json').read_text())
  assert originalResult['exit']==0 and originalResult['input_count']==226 and not originalResult['changed_inputs']
  assert originalResult['artifacts']['artifacts/Pinkha.docx']==sha(docx)
  quicklook=pathlib.Path('/usr/bin/qlmanage')
  usage=cmd([str(quicklook),'-h'],15)
  assert usage['exit']==0 and 'Compute previews' in usage['stderr'] and "don't display thumbnails or previews" in usage['stderr']
  inputs=[p for p in (base/'input').iterdir() if p.is_file()]
  inputs += list((repo/'Tools/pinkha-docx-reader-acceptance').glob('*.py'))+[witnessPath,quicklook]
  inputs += [pathlib.Path(p) for p in spec['originalInputHashes']]
  before={str(p):sha(p) for p in inputs}
  for path,digest in spec['originalInputHashes'].items():assert before[path]==digest
  key='pinkha-next-native-docx-complete-reader-255b921a-r1'
  leasePath=registry/(key+'.json');assert not leasePath.exists()
  with (registry.parent/'locks'/(key+'.lock')).open('a') as lock:
   fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   with (base/'native-reader-workspace.lock').open('a') as workspaceLock:
    fcntl.flock(workspaceLock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    work.mkdir();(work/'preview-output').mkdir();(work/'tmp').mkdir()
    (work/'inputs-before.json').write_text(json.dumps(before,indent=2,sort_keys=True)+'\n')
    (work/'installed-usage.json').write_text(json.dumps(usage,indent=2)+'\n')
    lease={'state':'reserved','job_key':key,'project':'Anytype / Pinkha','profile':'installed-Apple-QuickLook-original-complete-content1','workspace':str(work),'pid':os.getpid(),'started':utc(),'estimate_incremental_bytes':plan['ownIncrementalBytes'],'estimatedMemoryBytes':plan['ownMemory'],'estimatedProcesses':40,'conversation_id':'conv-255b921ab603498188a57fe1ea49dfdb','agent_id':'agent-ebb7b5e133444fe2b05edab1e3730b6d'}
    leasePath.write_text(json.dumps(lease,indent=2)+'\n')
    argv=[str(quicklook),'-p','-o',str(work/'preview-output'),str(docx)]
    plan.update({'outcome':'ADMITTED','leasePath':str(leasePath),'argv':argv,'inputCount':len(before),'readerInvoked':True,'noCompiler':True,'noSimulator':True,'noGUI':True,'noGlobalCacheReset':True,'MicrosoftWordAcceptance':False,'scope':'Installed Apple QuickLook generated HTML full-content check of one original complete small DOCX; no pagination, Word, App or long-document claim'})
    env=dict(os.environ,TMPDIR=str(work/'tmp')+'/')
    with (work/'quicklook.log').open('w') as log:
     child=subprocess.Popen(argv,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
     plan.update({'nativeStarted':True,'nativePID':child.pid,'nativeGroup':child.pid,'nativeStartedAt':utc(),'timedOut':False})
     lease.update({'state':'running','child_pid':child.pid});leasePath.write_text(json.dumps(lease,indent=2)+'\n');save()
     try:result=child.wait(timeout=60)
     except subprocess.TimeoutExpired:
      plan['timedOut']=True;os.killpg(child.pid,signal.SIGTERM)
      try:child.wait(timeout=8)
      except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=8)
      result=124
    closure={}
    for label,identifier in [('pid',child.pid),('group',child.pid)]:
     try:(os.kill if label=='pid' else os.killpg)(identifier,0);closure[label]='STILL_PRESENT'
     except ProcessLookupError:closure[label]='ESRCH'
     except PermissionError:closure[label]='EPERM'
    plan['nativeClosure']=closure
    assert all(v=='ESRCH' for v in closure.values()),closure
    products={}
    for p in sorted((work/'preview-output').rglob('*')):
     rel=str(p.relative_to(work))
     if p.is_symlink(): products[rel]={'kind':'symlink','target':os.readlink(p)}
     elif p.is_file():
      products[rel]={'kind':'file','bytes':p.stat().st_size,'sha256':sha(p)}
     elif p.is_dir():products[rel]={'kind':'directory'}
    ordinary=[str(work/p) for p,v in products.items() if v['kind']=='file']
    plan['outputFileTypes']=cmd(['/usr/bin/file','--mime-type',*ordinary]) if ordinary else None
    plan['outputMembers']=products
    after={p:sha(pathlib.Path(p)) for p in before}
    (work/'inputs-after.json').write_text(json.dumps(after,indent=2,sort_keys=True)+'\n')
    plan['inputChanges']={p:[before[p],after[p]] for p in before if before[p]!=after[p]}
    plan['quicklookExit']=result
    if result==0 and ordinary:
     import importlib.util
     moduleSpec=importlib.util.spec_from_file_location('pinkha_reader_check',repo/'Tools/pinkha-docx-reader-acceptance/check_preview.py')
     module=importlib.util.module_from_spec(moduleSpec);moduleSpec.loader.exec_module(module)
     try:
      verification=module.verify(work/'preview-output',witness)
      (work/'verification.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
      plan['verification']={k:v for k,v in verification.items() if k not in ['tree','originalWitness']}
      plan['outcome']='ACTUAL_QUICKLOOK_CONTENT_'+verification['outcome']
      result=0 if verification['outcome']=='PASS' else (1 if verification['outcome']=='FAIL' else 3)
     except Exception as verificationError:
      plan['verificationError']=repr(verificationError)
      plan['outcome']='ACTUAL_QUICKLOOK_ANALYSIS_UNQUALIFIED';result=3
    else:
     plan['outcome']='ACTUAL_PREVIEW_EMPTY_OR_FAILED'
    if before!=after:result=125;plan['outcome']='INPUT_MUTATION_REJECTED'
    plan['finished']=utc();plan['controllerExit']=result
    plan['childPeakRSSReportedBytes']=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    plan['memoryMeasurementLimit']='Original shared QuickLook daemon resident memory is not attributed to this child counter.'
    plan['originalExportWasReplayed']=False
    plan['swiftCompilerWasRun']=False
    lease.update({'state':'finished','finished':plan['finished'],'exit':result});leasePath.write_text(json.dumps(lease,indent=2)+'\n')
    (work/'result.json').write_text(json.dumps(plan,indent=2,sort_keys=True)+'\n');save()
except Exception as error:
 plan['error']=repr(error);plan['errorType']=type(error).__name__;plan['finished']=utc()
 plan['outcome']='CONTROLLER_ERROR_CHILD_STATUS_REQUIRES_VERIFICATION' if child is not None and child.poll() is None else ('CONTROLLER_ERROR_AFTER_DISPATCH' if plan['nativeStarted'] else 'NO_DISPATCH')
 result=125;save()
 if leasePath is not None and leasePath.exists() and (child is None or child.poll() is not None):
  lease=json.loads(leasePath.read_text());lease.update({'state':'finished','finished':utc(),'exit':result,'error':repr(error)});leasePath.write_text(json.dumps(lease,indent=2)+'\n')
summary={k:v for k,v in plan.items() if k not in ['processSamples','uidPIDs','globalPIDs','liveLeases','memory']}
summary['log']=(work/'quicklook.log').read_text()[-8000:] if (work/'quicklook.log').exists() else None
print(json.dumps(summary),flush=True)
sys.exit(result)
