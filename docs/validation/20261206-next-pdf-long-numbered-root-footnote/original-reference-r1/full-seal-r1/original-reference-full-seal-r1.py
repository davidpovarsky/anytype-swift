#!/usr/bin/env python3
# Complete actual original-reference custody; no native, source, ref or cache mutation.
import ast,base64,ctypes,datetime,errno,fcntl,gc,hashlib,importlib.util,io,json,os,pathlib,re,resource,selectors,shutil,signal,socket,stat,subprocess,sys,tarfile,time
P=pathlib.Path
sys.dont_write_bytecode=True
ROOT=P('/Users/m1/builds/pinkha-next-255b921a/color-cohort')
REPO=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/original-context-reference')
BASE=REPO.parent
BRANCH='codex/chatgpt-wave15-next-pdf-numbered-root-original-context-20261206'
OLD='0434644ea14d526e5e4583237deaa2022a9332f9'
NEW='065c3e893bdcf9765ab3890e5bb2236a33393aff'
DOCS='docs/validation/20261206-next-pdf-long-numbered-root-footnote/'
FIXTURE='Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFLongNumberedRootFootnoteTests.swift'
OUT=BASE/'coordination/original-context-reference-r1-full-seal-result.json'
assert socket.gethostname()=='109bcd84-6a7a-475f-9c53-0cf427912d04' and os.getuid()==os.geteuid()==501
assert not OUT.exists() and not OUT.is_symlink()
START=time.monotonic(); DEADLINE=START+300; LIMIT=256*1024**2
CANCEL=None; ACTIVE={}; RETIRED={}; SERIAL=0; CHILD_MAX_RSS=0; CHILD_SAMPLE_PEAK=0
MASK={signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM}
def cancel(signum,frame):
 global CANCEL
 CANCEL=signum                  # No asynchronous cleanup, reaping or PID signalling.
for signum in MASK:signal.signal(signum,cancel)
signal.setitimer(signal.ITIMER_REAL,300)
def h(data):return hashlib.sha256(data).hexdigest()
def fs(path):
 q=hashlib.sha256()
 with P(path).open("rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""):q.update(b);budget()
 return q.hexdigest()
def budget():
 assert CANCEL is None,("cancelled",CANCEL)
 assert time.monotonic()<DEADLINE-10,"300s total bound reserves 10s for owned cleanup"
 assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss+CHILD_MAX_RSS<=LIMIT,"PDF source-stage 256MiB memory bound"
def safe_rel(name):
 p=P(name);assert name and not p.is_absolute() and ".." not in p.parts and str(p)==name,name
 return p
def read_json_bytes(raw,cap=2*1024**2):
 assert len(raw)<=cap;return json.loads(raw)
def blob(data):return hashlib.sha1(("blob "+str(len(data))+"\0").encode()+data).hexdigest()
# Own direct Git children stay unreaped while cleanup may signal their groups.
# Spawn/registration and wait4/retirement transitions mask handled signals.
# No poll()/communicate()/wait() can silently reap a child behind this registry.
lib=ctypes.CDLL("/usr/lib/libproc.dylib",use_errno=True)
lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int]
lib.proc_listpids.restype=ctypes.c_int
class TaskInfo(ctypes.Structure):
 _fields_=[(x,ctypes.c_uint64) for x in ("pti_virtual_size","pti_resident_size","pti_total_user","pti_total_system","pti_threads_user","pti_threads_system")]+[(x,ctypes.c_int32) for x in ("pti_policy","pti_faults","pti_pageins","pti_cow_faults","pti_messages_sent","pti_messages_received","pti_syscalls_mach","pti_syscalls_unix","pti_csw","pti_threadnum","pti_numrunning","pti_priority")]
assert ctypes.sizeof(TaskInfo)==96
lib.proc_pidinfo.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_int]
lib.proc_pidinfo.restype=ctypes.c_int
HEADER=P("/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/include/sys/proc_info.h")
assert fs(HEADER)=="e427fa96b348537b21552b9de71e01039410bcad2cedee5584c5e5fddafd70fc"
header_text=HEADER.read_text()
assert int(re.search(r"#define\s+PROC_PIDTASKINFO\s+(\d+)",header_text).group(1))==4
assert int(re.search(r"#define\s+PROC_PGRP_ONLY\s+(\d+)",header_text).group(1))==2
native_fields=re.search(r"struct proc_taskinfo\s*\{([\s\S]*?)\n\};",header_text).group(1)
assert re.findall(r"\b(uint64_t|int32_t)\s+(pti_\w+)\s*;",native_fields)==[("uint64_t" if typ is ctypes.c_uint64 else "int32_t",name) for name,typ in TaskInfo._fields_]
def group(pgid):
 ctypes.set_errno(0);n=lib.proc_listpids(2,pgid,None,0)
 assert n>=0,(pgid,n,ctypes.get_errno())
 if n==0:return []
 size=max(n+4096,65536);assert size<=4*1024**2
 a=(ctypes.c_int*((size+3)//4))();ctypes.set_errno(0)
 got=lib.proc_listpids(2,pgid,a,ctypes.sizeof(a))
 assert 0<=got<ctypes.sizeof(a) and got%4==0,(pgid,got)
 return sorted({int(a[i]) for i in range(got//4) if a[i]>0})
def sample_group(pgid):
 total=0;unknown=[]
 for pid in group(pgid):
  ti=TaskInfo();ctypes.set_errno(0)
  n=lib.proc_pidinfo(pid,4,0,ctypes.byref(ti),ctypes.sizeof(ti))
  if n==ctypes.sizeof(ti):total+=ti.pti_resident_size
  else:unknown.append({"pid":pid,"bytes":n,"errno":ctypes.get_errno()})
 return total,unknown
def signal_owned(row,sig):
 p=row["handle"];assert ACTIVE.get(p.pid) is row and not row["retired"] and p.returncode is None
 # The direct child has never been reaped: even an exited child pins this PID.
 try:os.killpg(p.pid,sig)
 except ProcessLookupError:pass
 row["signals"].append(sig)
def retire(row,status,usage):
 global CHILD_MAX_RSS
 p=row["handle"];assert ACTIVE.get(p.pid) is row and not row["retired"]
 p.returncode=os.waitstatus_to_exitcode(status)
 info={k:v for k,v in row.items() if k!="handle"}
 info.update(exit=p.returncode,wait4ReapedExactOwnPID=True,kernelMaximumRSS=usage.ru_maxrss,retiredAt=time.monotonic())
 CHILD_MAX_RSS=max(CHILD_MAX_RSS,usage.ru_maxrss)
 row["retired"]=True;info["retired"]=True
 del ACTIVE[p.pid];RETIRED[row["serial"]]=info
 # Observations only after retirement; NEVER signal a retired/reused identity.
 try:info["groupObservationAfterRetirement"]=group(p.pid)
 except BaseException as error:info["groupObservationAfterRetirement"]={"unavailable":repr(error)}
 return info
def owned(argv,data=b""):
 global CHILD_SAMPLE_PEAK,SERIAL
 budget()
 env={**os.environ,"GIT_OPTIONAL_LOCKS":"0","GIT_TERMINAL_PROMPT":"0","GIT_NO_LAZY_FETCH":"1"}
 argv=list(argv)
 p=None;sel=None
 try:
  old=signal.pthread_sigmask(signal.SIG_BLOCK,MASK)
  try:
   def unmask_child():signal.pthread_sigmask(signal.SIG_SETMASK,old)
   p=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
    env=env,start_new_session=True,preexec_fn=unmask_child)
   assert p.pid not in ACTIVE
   SERIAL+=1
   row={"handle":p,"serial":SERIAL,"retired":False,"pid":p.pid,"pgid":p.pid,"argv":argv,"started":time.monotonic(),"signals":[],"sampledGroupRSS":0,"unavailableTaskSamples":0}
   ACTIVE[p.pid]=row
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
  sel=selectors.DefaultSelector();buffers={"out":bytearray(),"err":bytearray()};offset=0
  for f in (p.stdin,p.stdout,p.stderr):os.set_blocking(f.fileno(),False)
  if data:sel.register(p.stdin,selectors.EVENT_WRITE,"in")
  else:p.stdin.close()
  sel.register(p.stdout,selectors.EVENT_READ,"out");sel.register(p.stderr,selectors.EVENT_READ,"err")
  end=min(time.monotonic()+45,DEADLINE-10);failure=None;stopping=None;info=None
  while info is None:
   try:
    budget();rss,unknown=sample_group(p.pid)
    row["sampledGroupRSS"]=max(row["sampledGroupRSS"],rss);row["unavailableTaskSamples"]+=len(unknown)
    CHILD_SAMPLE_PEAK=max(CHILD_SAMPLE_PEAK,rss)
    assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss+rss<=LIMIT
    assert time.monotonic()<end,"Git command deadline"
   except BaseException as error:
    if failure is None:failure=repr(error)
   if failure is not None and stopping is None:
    stopping=time.monotonic();signal_owned(row,signal.SIGTERM)
   if stopping is not None and time.monotonic()-stopping>=2 and signal.SIGKILL not in row["signals"]:
    signal_owned(row,signal.SIGKILL)
   for key,event in sel.select(0.05):
    stream=key.fileobj;kind=key.data
    if kind=="in":
     try:offset+=os.write(stream.fileno(),data[offset:offset+65536])
     except BrokenPipeError:offset=len(data)
     if offset==len(data):sel.unregister(stream);stream.close()
    else:
     try:b=os.read(stream.fileno(),65536)
     except BlockingIOError:continue
     if b:
      available=8*1024**2-len(buffers[kind])
      buffers[kind].extend(b[:available])
      if len(b)>available:failure="bounded Git output exceeded"
     else:sel.unregister(stream);stream.close()
   outputs_open=any(k.data in ("out","err") for k in sel.get_map().values())
   # Do not reap a leader while any observed member of its group remains.
   others=[pid for pid in group(p.pid) if pid!=p.pid]
   if not outputs_open and others and failure is None:failure="Git descendant group survived pipe closure"
   if not outputs_open and not others:
    old=signal.pthread_sigmask(signal.SIG_BLOCK,MASK)
    try:
     w,status,usage=os.wait4(p.pid,os.WNOHANG)
     if w:
      assert w==p.pid;info=retire(row,status,usage)
    finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
   if stopping is not None and time.monotonic()-stopping>8:
    assert info is not None,"owned Git cleanup did not close within 8s"
  assert not info["groupObservationAfterRetirement"],info
  assert failure is None,(failure,info)
  assert p.returncode==0,(argv,p.returncode,bytes(buffers["err"])[-2000:])
  budget();return bytes(buffers["out"])
 finally:
  try:
   if sel is not None:sel.close()
   if p is not None:
    for f in (p.stdin,p.stdout,p.stderr):
     if f is not None and not f.closed:f.close()
  finally:
   # On an unexpected Python exception, keep the direct child unreaped until
   # bounded group cleanup; never address any already-retired process number.
   if p is not None and p.pid in ACTIVE:
    row=ACTIVE[p.pid];signal_owned(row,signal.SIGTERM)
    until=min(DEADLINE,time.monotonic()+2)
    while time.monotonic()<until:time.sleep(.05)
    # No libproc observation is required to terminate an unreaped owned group.
    # Reap only after the final group signal; retirement forbids later signals.
    signal_owned(row,signal.SIGKILL)
    until=min(DEADLINE,time.monotonic()+6)
    while time.monotonic()<until:
     old=signal.pthread_sigmask(signal.SIG_BLOCK,MASK)
     try:
      w,status,usage=os.wait4(p.pid,os.WNOHANG)
      if w:assert w==p.pid;retire(row,status,usage)
     finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
     if p.pid not in ACTIVE:break
     time.sleep(.05)
    assert p.pid not in ACTIVE,("unresolved owned Git handle; proof forbidden",p.pid,argv)

def git(*args,where=REPO,network=False):
 argv=['git','-c','core.fsmonitor=false']
 if not network:argv+=['-c','protocol.allow=never']
 return owned(argv+['-C',str(where),*args])
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()



MIB=1024**2;OWN_DISK=512*MIB
WORK=BASE/'original-context-reference-r1';META=BASE/'original-context-reference-r1-custody';DELIVERY=BASE/'delivery'
PACKET=DELIVERY/'pinkha-pdf-numbered-root-original-reference-r1-20261207.tar.gz'
MANIFEST=DELIVERY/'pinkha-pdf-numbered-root-original-reference-r1-manifest.json'
LEASE=P('/Users/m1/.local/state/mac-storage/leases/pinkha-next-numbered-root-255b921a-original-reference-r1-custody.json')
KIT=P('/Users/m1/builds/pinkha-next-pdf-bounded-paragraph-255b921a/original-package-cache/checkouts/TorahInspectorKit')
KIT_HEAD='fc4b0aca347e6ad9f9172231b3f06d0fba184fea'
assert len(sys.argv)==2
payload=json.loads(sys.argv[1]);assert set(payload)=={'files','gcpPriorSSHObservation'}
sourceCode=globals()['EXECUTED_STAGE_SOURCE'];sourceCodeSHA=globals()['EXECUTED_STAGE_SHA256']
assert h(sourceCode)==sourceCodeSHA
result={'schema':'pinkha-numbered-root-original-reference-full-seal/1','started':now(),'nativeInvocations':0,'nativeExecuted':False,
 'cacheMutation':False,'gitMutation':False,'refMutation':False,'source':OLD,'publicControls':'fd75a9e5ea7d9c1d8c95ec92ba99cac3790c6d2f',
 'controllerPID':os.getpid(),'controllerPGID':os.getpgrp(),'sealSourceSHA256':sourceCodeSHA,'diskBudgetBytes':OWN_DISK,'memoryBudgetBytes':LIMIT,
 'originalReferenceCaptureOnly':True,'productAcceptance':'NOT_ASSERTED'}
leaseCreated=False;locks=[];native=None;lease=None
def bytes_checked(path,digest=None,size=None):
 p=P(path);s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_uid==501 and p.resolve()==p
 assert s.st_size<=8*MIB,(str(p),s.st_size)
 b=p.read_bytes()
 if digest is not None:assert h(b)==digest,(str(p),h(b),digest)
 if size is not None:assert len(b)==size,(str(p),len(b),size)
 return b
def j(path,digest=None):return json.loads(bytes_checked(path,digest))
def put(path,data):
 path=P(path);path.parent.mkdir(parents=True,exist_ok=True);assert not os.path.lexists(path)
 with path.open('xb') as f:f.write(data)
 assert h(path.read_bytes())==h(data)
 return {'path':str(path),'bytes':len(data),'sha256':h(data)}
def putj(path,value):return put(path,(json.dumps(value,sort_keys=True,indent=2)+'\n').encode())
def observation(pid,pgid=None):
 pgid=pid if pgid is None else pgid
 assert isinstance(pid,int) and pid>1 and isinstance(pgid,int) and pgid>1
 row={'numericPID':pid,'numericPGID':pgid,'groupMembers':group(pgid)}
 for key,fun,num in [('pidProbe',os.kill,pid),('groupProbe',os.killpg,pgid)]:
  try:fun(num,0);row[key]='PRESENT'
  except ProcessLookupError:row[key]='ESRCH'
  except PermissionError:row[key]='EPERM'
 assert row['pidProbe']==row['groupProbe']=='ESRCH' and not row['groupMembers'],row
 return row
def regular_map(root):
 out={}
 for p in sorted(root.rglob('*')):
  n=str(p.relative_to(root));s=p.lstat()
  if stat.S_ISLNK(s.st_mode):out[n]={'symlink':os.readlink(p)}
  elif stat.S_ISREG(s.st_mode):out[n]={'bytes':s.st_size,'mode':stat.S_IMODE(s.st_mode),'sha256':fs(p)}
  else:assert stat.S_ISDIR(s.st_mode),(str(p),s.st_mode)
 return out
def source_binding():
 assert git('rev-parse','HEAD').decode().strip()==OLD and git('status','--porcelain=v1','-z','--untracked-files=all')==b''
 before=j(WORK/'inputs-before.json');after=j(WORK/'inputs-after.json');assert before==after and len(before)==292
 tree=git('ls-tree','-rz',OLD,'--','Modules/PinkhaKit');out={}
 for row in tree.split(b'\0'):
  if not row:continue
  metadata,name=row.split(b'\t',1);mode,typ,oid=metadata.split();n=name.decode();safe_rel(n)
  assert typ==b'blob' and mode in (b'100644',b'100755')
  b=bytes_checked(REPO/n);copy=bytes_checked(WORK/'source-inputs'/n)
  assert b==copy and blob(b)==oid.decode() and before[n]=={'bytes':len(b),'sha256':h(b)},n
  out[n]={'bytes':len(b),'sha256':h(b),'gitBlob':oid.decode(),'gitMode':mode.decode()}
 assert set(out)==set(before)
 assert out[FIXTURE]['sha256']=='68d2dfe689139678fb49cb97115206ffecea8fd24bb1567214aac93f64688abc'
 assert out['Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift']['sha256']=='fa65771d932849f2d17dec2388672b03b12f793a20a704d3c8e30b57c7140e79'
 assert out['Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFLegacyStructure.swift']['sha256']=='ba33efc5b61977fbfd9bde9fc615a7d0e959cc4d39420de882a5892b5f19eb68'
 return out
def dependency_binding():
 assert git('rev-parse','HEAD',where=KIT).decode().strip()==KIT_HEAD
 assert git('status','--porcelain=v1','-z','--untracked-files=all',where=KIT)==b''
 before=j(WORK/'dependency-before.json');after=j(WORK/'dependency-after.json');assert before==after and len(before)==417
 out={}
 for row in git('ls-tree','-rz',KIT_HEAD,where=KIT).split(b'\0'):
  if not row:continue
  metadata,name=row.split(b'\t',1);mode,typ,oid=metadata.split();n=name.decode();safe_rel(n)
  assert typ==b'blob' and mode in (b'100644',b'100755')
  b=bytes_checked(KIT/n);copy=bytes_checked(WORK/'dependency-inputs/TorahInspectorKit'/n)
  assert b==copy and blob(b)==oid.decode() and before[n]==h(b),n
  out[n]={'bytes':len(b),'sha256':h(b),'gitBlob':oid.decode(),'gitMode':mode.decode()}
 assert set(out)==set(before)
 return out
def node_rows(root,prefix):
 rows={}
 for p in [root]+sorted(root.rglob('*')):
  n=prefix if p==root else prefix+'/'+str(p.relative_to(root));s=p.lstat();v={'mode':stat.S_IMODE(s.st_mode),'uid':s.st_uid,'gid':s.st_gid}
  assert s.st_uid==501
  if stat.S_ISDIR(s.st_mode):v['type']='directory'
  elif stat.S_ISREG(s.st_mode):v.update(type='file',bytes=s.st_size,sha256=fs(p))
  elif stat.S_ISLNK(s.st_mode):v.update(type='symlink',target=os.readlink(p))
  else:raise AssertionError(('unexpected node',str(p),s.st_mode))
  rows[n]=v
 return rows

def native_closure():
 out=j(BASE/'coordination/original-context-reference-r1-outer.json','c0cea5a4a8af8a6597769073f0b32655d67a8cd0479139839298b3798fd9d662')
 assert out['allOriginalProcessesClosed'] is True and out['status']=='ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED' and out['exitCode']==0
 observations=[observation(out['supervisorPID'],out['supervisorPGID']),observation(out['wrapperPID'])]
 co=out['controllerObservation'];observations.append(observation(co['numericPID'],co['numericPGID']))
 for phase in native['phases']:
  assert phase['wait4ReapedExactOwnPID'] is True and phase['closure']=={'pid':'ESRCH','group':'ESRCH'}
  assert phase['cancellationSignal'] is None and not phase['sentSIGKILL'] and phase['stopReason'] is None
  observations.append(observation(phase['pid'],phase['ownProcessGroup']))
 proof=j(BASE/'coordination/original-context-reference-r1-independent-closure.json','d7780f7178e3fc674599a696389ecc5abf32cceb4c7d7feb9323f855dd445c3a')
 assert proof['status']=='ORIGINAL_REFERENCE_AND_INDEPENDENT_CLOSURE_VERIFIED' and proof['allOwnObserverGroupsClosed']
 observations.append(observation(proof['observerPID'],proof['observerPGID']))
 for row in proof['observerChildren']:
  assert row['retired'] and row['wait4ReapedExactOwnPID'] and not row['groupObservationAfterRetirement']
  observations.append(observation(row['pid'],row['pgid']))
 paths={out['nativeLease']['path']:out['nativeLease']['sha256'],
  '/Users/m1/.local/state/mac-storage/leases/pinkha-next-numbered-root-255b921a-original-context-reference-r1-launch.json':'9eb69bf48d62ac38759625eb94e4ed8dd197b77f2afc23242359ee6761f70666'}
 leases=[]
 for n,d in paths.items():
  v=j(n,d);assert v['state']=='finished' and v.get('closure_state')=='verified' and not v.get('closure_pending',False) and v['exit']==0
  leases.append({'path':n,'sha256':d,'value':v})
 return {'at':now(),'observations':observations,'finishedLeases':leases,'gcpPriorSSHObservation':payload['gcpPriorSSHObservation']}
try:
 assert fs(P('/Users/m1/AGENTS.md'))=='5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc'
 assert not any(os.path.lexists(p) for p in [META,PACKET,MANIFEST,LEASE])
 helper=BASE/'coordination/canonical-phase-accounting-r2.py';assert fs(helper)=='77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6'
 specmod=importlib.util.spec_from_file_location('phase_accounting',helper);a=importlib.util.module_from_spec(specmod);specmod.loader.exec_module(a)
 result['canonicalProofs']=a.validate_proofs(helper.parent/'canonical-phase-proof-inputs')
 dk=['estimate_incremental_bytes','estimatedIncrementalBytes','estimated_incremental_bytes','diskBudgetBytes','incremental_bytes']
 mk=['estimate_incremental_memory_bytes','estimate_memory_bytes','estimatedMemoryBytes','estimated_memory_bytes','memoryBudgetBytes','memory_bytes','ram_bytes']
 held=[];terminal=[];disk=memory=0
 for p in sorted(LEASE.parent.glob('*.json')):
  raw=p.read_bytes();v=json.loads(raw);digest=h(raw);classification=a.classify_resource_phase(v,str(p),digest)
  row={'path':str(p),'sha256':digest,'record':v,'classification':classification}
  if classification['terminal']:terminal.append(row);continue
  fields=[k for k in dk if k in v];mf=[k for k in mk if k in v]
  device=(v.get('schema')=='cherri-app109-owned-device-reservation/1' and v.get('exclusiveDeviceScope') is True and v.get('uuid')=='FA7778D8-CC73-45AA-9385-C31E2073E312' and v.get('runtime')=='com.apple.CoreSimulator.SimRuntime.iOS-27-2' and v.get('workspace')=='/Users/m1/builds/cherri-complete202-final-20261202-01/source')
  assert fields or device,('unknown live allocation',str(p))
  for k in fields+mf:assert isinstance(v[k],int) and not isinstance(v[k],bool) and v[k]>=0
  db=max([v[k] for k in fields],default=0);mb=max([v[k] for k in mf],default=0)
  row.update(diskBytes=db if fields else 'UNKNOWN_PROTECTED_DEVICE',memoryBytes=mb if mf else 'UNKNOWN',ownerAndUIObligationsReleased=False)
  held.append(row);disk+=db;memory+=mb
  assert v.get('workspace') not in (str(BASE),str(REPO),str(BASE/'coordination')),('same workspace held',str(p))
 specpath=BASE/'original-context-reference-r1-spec.json';spec=j(specpath,'7493524bf56350981133eed11726e5a0ae682bb57ec172b286340dd5ec098844')
 peers=spec['peers'];pendingDisk=pendingMemory=0
 # Frozen native peers are intentionally retained conservatively during this small seal.
 for peer in peers:
  matches=[x for x in held if x['record'].get('agent_id')==peer['agent_id'] and x['record'].get('conversation_id')==peer['conversation_id']]
  pd=max(0,peer['diskBytes']-sum(x['diskBytes'] for x in matches if isinstance(x['diskBytes'],int)))
  pm=max(0,peer['memoryBytes']-sum(x['memoryBytes'] for x in matches if isinstance(x['memoryBytes'],int)))
  peer.update(matchedLeasePaths=[x['path'] for x in matches],pendingDisk=pd,pendingMemory=pm);pendingDisk+=pd;pendingMemory+=pm
 free=shutil.disk_usage(BASE).free;mp=owned(['/usr/bin/memory_pressure','-Q']).decode();hw=int(owned(['/usr/sbin/sysctl','-n','hw.memsize']).decode())
 available=hw*int(re.search(r'System-wide memory free percentage:\s*(\d+)%',mp).group(1))//100
 requiredDisk=disk+pendingDisk+OWN_DISK+4*1024**3;requiredMemory=memory+pendingMemory+LIMIT+int(1.5*1024**3)
 result['admission']={'at':now(),'freeDisk':free,'requiredDisk':requiredDisk,'availableMemory':available,'requiredMemory':requiredMemory,'memoryPressure':mp,'held':held,'closedFinitePhases':terminal,'peers':peers,'processCountsAreAdmissionGates':False}
 assert free>=requiredDisk and available>=requiredMemory,'custody admission refused before copies/archive'
 lease={'schema':'pinkha-numbered-root-custody-phase/1','state':'running','workspace':str(META),'pid':os.getpid(),'pgid':os.getpgrp(),'agent_id':'agent-ebb7b5e133444fe2b05edab1e3730b6d','conversation_id':'conv-255b921ab603498188a57fe1ea49dfdb','estimate_incremental_bytes':OWN_DISK,'estimate_memory_bytes':LIMIT,'started':now(),'closure_pending':True,'closure_state':'pending','nativeInvocations':0}
 putj(LEASE,lease);leaseCreated=True
 native=j(WORK/'result-controller.json','cbfc5dc56516ddeab3a8fd8712d556d6c37b310dc129360f027bde69a8c4addc')
 assert native['source']==OLD and native['resolveExit']==native['testExit']==native['controllerOutcomeExit']==native['rawOutcomeExit']==0 and native['nativeAcceptance'] is True
 assert native['originalReferenceCaptureOnly'] is True and native['productAcceptance']=='NOT_ASSERTED'
 assert native['startedMethods']==native['passedMethods']==spec['methods']==['testCaptureImmutableOriginalNumberedRootOracle'] and native['failedMethods']==[]
 assert native['nativeCaseSummaries'] and all(v==['1','0','0'] for v in native['nativeCaseSummaries'])
 assert native['ownedClosureVerified'] and native['inputsStable'] and native['dependencyStable']
 assert native['contextFixtureSHA256']=='3c93085c44b68e8468d33b70bd18a998ad5d7f9374bcbc8ad91ade6e2031c5ab'
 result['closureBefore']=native_closure()
 sp=j(WORK/'storage-plan.json');lockpaths=[BASE/'native-workspace.lock',P(native['cache']).parent/'original-package-cache.lock',P('/Users/m1/builds/pinkha-next-pdf-default-color-255b921a/native-workspace.lock'),LEASE.parent.parent/'locks'/sp['workspace_lock_key']]
 for p in lockpaths:
  s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not p.is_symlink()
  q=p.open('rb');fcntl.flock(q,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(q)
 result['fourLocks']=[{'path':str(p),'freeBeforeSeal':True,'heldReadOnlyDuringSeal':True} for p in lockpaths]
 source=source_binding();dependency=dependency_binding();binary=j(WORK/'binary-manifest.json','af88e32f6729cff004f8e3fc0e892f78d42a9447a1e8fbc2dbde03a179ebabaf')
 assert len(binary)==38 and regular_map(P(native['binary']['original']))==regular_map(P(native['binary']['sealed']))==binary
 log=bytes_checked(WORK/'native-test.log','a2c95ba438a74145c7ceb27c9a17417594bd82123477b76d74104dacef261b6e',8474).decode()
 errors=[line for line in log.splitlines() if 'error:' in line or 'XCTAssert' in line or 'threw error' in line]
 assert errors==[] and re.findall(r'Executed (\d+) tests?, with (\d+) failures? \((\d+) unexpected\)',log)==[('1','0','0')]*3
 artifacts=regular_map(WORK/'artifacts');assert artifacts==native['artifactFiles'] and len(artifacts)==37
 assert sum(n.endswith('.rgba.deflate') for n in artifacts)==32
 assert sum(v['bytes'] for v in artifacts.values())==131937072
 oracle=j(WORK/'artifacts/numbered-root-original-oracle.json','70a6183b05b8b9605ee6755094865cfdcf787a206c739ae9a5ef92831de13402')
 assert oracle['schema']=='pinkha-original-numbered-root-oracle/1' and len(oracle['cases'])==4
 assert oracle['productionUnboundedLayoutOption'] is False and oracle['testOnlyExplicitWholeContextOption'] is True
 assert oracle['RGBAByteTolerance']==0 and oracle['absoluteOriginTolerance']==0.000001
 assert oracle['copy804']=='OPEN' and oracle['color69']=='OPEN' and oracle['fullPDFPaintingAndApp']=='NOT_ASSERTED'
 for case in oracle['cases']:
  assert artifacts[case['file']]['bytes']==case['bytes'] and artifacts[case['file']]['sha256']==case['sha256']
  assert case['defaultTypesetterReturnedNil'] is True
 previous=spec['previous']
 assert fs(P(previous['closedPacket']))==previous['closedPacketSHA256']=='0a791d6d3cf0357ae7a30cbfd291a6682f2f43064c8989c83ac106870cee2120'
 prior=j(previous['receipt'],previous['receiptSHA256']);assert prior['nativeAcceptance'] is False and prior['nativeCaseSummaries']==[['2','8','0']]*3
 assert len(prior['artifactFiles'])==24 and prior['source']=='27759903b7abe28c75f732c30aea1fcfbc585099'
 META.mkdir();DELIVERY.mkdir(exist_ok=True)
 copied=[put(META/'seal-source.py',sourceCode)]
 for name,v in payload['files'].items():
  safe_rel(name);raw=base64.b64decode(v['base64'],validate=True);assert len(raw)==v['bytes'] and h(raw)==v['sha256'];copied.append(put(META/'gcp'/name,raw))
 fixed=[specpath,BASE/'coordination/original-numbered-root-reference-controller-r1.py',BASE/'coordination/run-original-context-reference-r1.py',BASE/'coordination/original-context-reference-r1-remote.py',BASE/'original-context-reference-r1-admission.json',BASE/'coordination/original-context-reference-r1-outer.json',BASE/'coordination/original-context-reference-r1-launch-result.json',BASE/'coordination/original-context-reference-r1-controller.stdout',BASE/'coordination/original-context-reference-r1-controller.stderr',BASE/'coordination/original-context-reference-r1-outer.stdout',BASE/'coordination/original-context-reference-r1-outer.stderr',BASE/'coordination/original-context-reference-r1-independent-closure.json',BASE/'coordination/original-reference-launch-copy-r1.json',BASE/'coordination/original-reference-launch-copy-r1-independent-closure.json',BASE/'coordination/original-context-reference-source-freeze-r3.json',helper]
 fixed+=list((helper.parent/'canonical-phase-proof-inputs').glob('*.json'))
 for v in spec['sourceFreeze']['files']:
  p=P(v['path']);bytes_checked(p,v['sha256'],v['bytes']);fixed.append(p)
 fixed=list(dict.fromkeys(fixed))
 for p in fixed:
  if p.is_relative_to(BASE):rel=p.relative_to(BASE)
  else:
   assert p.parent==LEASE.parent;rel=P('source-leases')/p.name
  safe_rel(str(rel));copied.append(put(META/'original-controls'/rel,bytes_checked(p)))
 for row in result['closureBefore']['finishedLeases']:copied.append(put(META/'leases'/P(row['path']).name,bytes_checked(row['path'],row['sha256'])))
 for name,key in [('result-controller.json','receipt'),('binary-manifest.json','manifest'),('independent-closure.json','independentClosure'),('archive-manifest.json','archiveManifest')]:
  path=P(previous[key]);digest=previous[{'receipt':'receiptSHA256','manifest':'manifestSHA256','independentClosure':'independentClosureSHA256','archiveManifest':'archiveManifestSHA256'}[key]]
  copied.append(put(META/'prior-red-baseline'/name,bytes_checked(path,digest)))
 putj(META/'source-git-bindings.json',source);putj(META/'dependency-git-bindings.json',dependency)
 reconciliation={'schema':'pinkha-numbered-root-original-reference-reconciliation/1','source':OLD,'originalReferenceCaptureAcceptance':True,'productAcceptance':'NOT_ASSERTED','executedMethods':1,'passedMethods':1,'failedMethods':0,'assertionFailures':0,'unexpectedFailures':0,'rawErrors':errors,'sourceCount':292,'dependencyCount':417,'executedBundleMembers':38,'oracle':{'file':'numbered-root-original-oracle.json','bytes':1866,'sha256':'70a6183b05b8b9605ee6755094865cfdcf787a206c739ae9a5ef92831de13402'},'originalCases':4,'originalNativeBitmapFiles':32,'artifactFiles':artifacts,'nativePhases':native['phases'],'copy804':'OPEN','color69':'OPEN','dynamicFirstNoteAndFullPDFAndApp':'NOT_ASSERTED','priorOriginalBaselineUnchanged':previous,'preservedSourceStages':spec['sourceFreeze'],'closure':result['closureBefore']}
 putj(META/'native-reconciliation.json',reconciliation);putj(META/'seal-admission.json',result['admission']);putj(META/'metadata-copy-bindings.json',copied)
 members={**node_rows(WORK,'phase'),**node_rows(META,'metadata')};total=sum(v.get('bytes',0) for v in members.values());assert total<OWN_DISK//2
 manifest={'schema':'pinkha-complete-tar-member-manifest/1','nativeSource':OLD,'rawResultSHA256':fs(WORK/'result-controller.json'),'members':members,'nodeCount':len(members),'regularFiles':sum(v['type']=='file' for v in members.values()),'regularBytes':total,'nativeOutcome':'ORIGINAL_REFERENCE_1_PASS_0_FAILURES','noNativeReplay':True,'productAcceptance':'NOT_ASSERTED'}
 putj(MANIFEST,manifest)
 with PACKET.open('xb') as sink:
  with tarfile.open(fileobj=sink,mode='w:gz',compresslevel=6,format=tarfile.PAX_FORMAT) as archive:
   for root,prefix in [(WORK,'phase'),(META,'metadata')]:
    for p in [root]+sorted(root.rglob('*')):
     budget();name=prefix if p==root else prefix+'/'+str(p.relative_to(root));v=members[name];info=archive.gettarinfo(str(p),arcname=name)
     assert stat.S_IMODE(info.mode)==v['mode'] and info.uid==v['uid'] and info.gid==v['gid']
     if v['type']=='file':
      assert fs(p)==v['sha256'] and info.size==v['bytes']
      with p.open('rb') as f:archive.addfile(info,f)
     else:archive.addfile(info)
     assert sink.tell()+total<OWN_DISK
 seen={}
 with tarfile.open(PACKET,mode='r|gz') as archive:
  for info in archive:
   budget();name=info.name;assert name in members and name not in seen;v=members[name]
   assert info.mode==v['mode'] and info.uid==v['uid'] and info.gid==v['gid']
   if v['type']=='file':
    assert info.isfile() and info.size==v['bytes'];hh=hashlib.sha256();count=0
    with archive.extractfile(info) as f:
     for block in iter(lambda:f.read(MIB),b''):count+=len(block);hh.update(block);budget()
    assert count==v['bytes'] and hh.hexdigest()==v['sha256']
   elif v['type']=='directory':assert info.isdir()
   else:assert info.issym() and info.linkname==v['target']
   seen[name]=True
 assert set(seen)==set(members)
 assert node_rows(WORK,'phase')=={n:v for n,v in members.items() if n=='phase' or n.startswith('phase/')}
 assert node_rows(META,'metadata')=={n:v for n,v in members.items() if n=='metadata' or n.startswith('metadata/')}
 assert source_binding()==source and dependency_binding()==dependency
 assert regular_map(P(native['binary']['original']))==regular_map(P(native['binary']['sealed']))==binary
 result.update(status='ORIGINAL_REFERENCE_FULL_PACKET_SEALED',originalReferenceCaptureAcceptance=True,productAcceptance='NOT_ASSERTED',sourceInputs=292,dependencyInputs=417,executedBundleMembers=38,actualMethods=1,passedMethods=1,failedMethods=0,assertionFailures=0,originalCases=4,originalBitmapFiles=32,artifactBytes=131937072,closureAfter=native_closure(),packet={'path':str(PACKET),'bytes':PACKET.stat().st_size,'sha256':fs(PACKET)},manifest={'path':str(MANIFEST),'bytes':MANIFEST.stat().st_size,'sha256':fs(MANIFEST),'nodeCount':len(members),'regularFiles':manifest['regularFiles'],'regularBytes':total},fullMemberReadback=True)
except BaseException as error:
 result.update(status='CUSTODY_FAILED_RETAINED',error=repr(error));raise
finally:
 signal.setitimer(signal.ITIMER_REAL,0)
 for f in reversed(locks):fcntl.flock(f,fcntl.LOCK_UN);f.close()
 actualClosed=not ACTIVE and all(not row.get('groupObservationAfterRetirement') for row in RETIRED.values())
 result.update(finished=now(),ownActiveCount=len(ACTIVE),ownRetired=RETIRED,kernelSelfPeak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,ownGitPeak=CHILD_MAX_RSS,allOwnChildGroupsClosed=actualClosed,seconds=time.monotonic()-START,locksReleased=True)
 if leaseCreated:
  lease.update(state='finished' if actualClosed else 'running',closure_pending=not actualClosed,closure_state='verified' if actualClosed else 'pending',outcome=result['status'])
  if actualClosed:lease['finished']=now()
  LEASE.write_text(json.dumps(lease,sort_keys=True,indent=2)+'\n');result['custodyLease']={'path':str(LEASE),'sha256':h(LEASE.read_bytes()),'state':lease['state']}
 with OUT.open('x') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
 print(json.dumps({'status':result['status'],'receipt':str(OUT),'bytes':OUT.stat().st_size,'sha256':h(OUT.read_bytes()),'sourceControllerPID':os.getpid(),'sourceControllerPGID':os.getpgrp(),'active':len(ACTIVE),'retired':len(RETIRED),'allOwnChildGroupsClosed':actualClosed,'nativeExecuted':False,'packet':result.get('packet'),'manifest':result.get('manifest'),'error':result.get('error')}),flush=True)
