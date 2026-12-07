#!/usr/bin/env python3
# Complete actual original whole-PinkhaKit filename Core12 custody; no native, source, ref or cache mutation.
import ast,base64,collections,ctypes,datetime,errno,fcntl,gc,hashlib,importlib.util,io,json,os,pathlib,re,resource,selectors,shutil,signal,socket,stat,subprocess,sys,tarfile,time
P=pathlib.Path
sys.dont_write_bytecode=True
ROOT=P('/Users/m1/builds/pinkha-next-255b921a/color-cohort')
REPO=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/document-filename-core12')
BASE=REPO.parent
BRANCH='codex/chatgpt-wave15-next-export-document-filename-core12-source-20261207'
OLD='0852e47bc5894c28f8281c649c5c26557c207762'
NEW='83eac610282470663ef9ae493070ee4576f07d49'
DOCS='docs/validation/20261206-next-pdf-long-numbered-root-footnote/'
FIXTURE='Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFLongNumberedRootFootnoteTests.swift'
PUNCTUATION='Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFHebrewPunctuationTests.swift'
OUT=BASE/'coordination/document-filename-core12-r1-full-seal-result.json'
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



MIB=1024**2;OWN_DISK=768*MIB;SOURCE_DISK=160*MIB;SOURCE_MEMORY=256*MIB
# This finite seal fits inside the still-held original native allocation; no release is inferred.
MANUAL_HELD_DISK=1024*MIB;MANUAL_HELD_MEMORY=1536*MIB
assert OWN_DISK<=MANUAL_HELD_DISK and LIMIT<=MANUAL_HELD_MEMORY
WORK=BASE/'document-filename-core12-r1';META=BASE/'document-filename-core12-r1-custody';DELIVERY=BASE/'delivery'
PACKET=DELIVERY/'pinkha-document-filename-core12-r1-20261207.tar.gz'
MANIFEST=DELIVERY/'pinkha-document-filename-core12-r1-manifest.json'
LEASE=P('/Users/m1/.local/state/mac-storage/leases/pinkha-next-pdf-255b921a-document-filename-core12-r1-custody.json')
KIT=P('/Users/m1/builds/pinkha-next-pdf-bounded-paragraph-255b921a/original-package-cache/checkouts/TorahInspectorKit')
KIT_HEAD='fc4b0aca347e6ad9f9172231b3f06d0fba184fea'
assert len(sys.argv)==2
payload=json.loads(sys.argv[1]);assert set(payload)=={'files','gcpPriorSSHObservation'}
sourceCode=globals()['EXECUTED_STAGE_SOURCE'];sourceCodeSHA=globals()['EXECUTED_STAGE_SHA256']
assert h(sourceCode)==sourceCodeSHA
result={'schema':'pinkha-document-filename-core12-full-seal/1','started':now(),'nativeInvocations':0,'nativeExecuted':False,
 'cacheMutation':False,'gitMutation':False,'refMutation':False,'source':OLD,'publicControls':'c79f840ed52e7baeb160f4f4aa20af30bee52146',
 'controllerPID':os.getpid(),'controllerPGID':os.getpgrp(),'sealSourceSHA256':sourceCodeSHA,'diskBudgetBytes':OWN_DISK,'memoryBudgetBytes':LIMIT,
 'originalReferenceCaptureOnly':False,'baselineObservationOnly':False,'validationScope':'CORE_FILENAME_HELPER12_ONLY','app2Status':'NOT_RUN','adapterAndPayloadAcceptance':'NOT_ASSERTED','productAcceptance':'NOT_ASSERTED'}
leaseCreated=False;locks=[];native=None;lease=None;documents={}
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
 before=j(WORK/'inputs-before.json');after=j(WORK/'inputs-after.json');assert before==after and len(before)==300 and PUNCTUATION not in before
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
 assert out['Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportFileName.swift']['sha256']=='25eb6d1a9dbf99e17579dabcdcd96db9285978f3af4ef3a36a56b083f2c67fef'
 assert out['Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDocumentExportFileNameTests.swift']['sha256']=='9c3ff37f85da400e4aff94315c76e1dfe5284d93bb32a9634ecf69ec83221af8'
 assert out['Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift']['sha256']=='b670d1d99478e73280ef4247380abc44255bed4ed35fe2af24ddb5ca7ed08ae1'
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

def regular_bytes(path,expectedHash=None,expectedBytes=None):
    p=P(path);s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_uid==501 and p.resolve()==p
    if expectedBytes is not None:assert s.st_size==expectedBytes,(str(p),s.st_size,expectedBytes)
    b=p.read_bytes()
    if expectedHash is not None:assert h(b)==expectedHash,(str(p),h(b),expectedHash)
    return b


def snapshots():
    rootStatus=git('status','--porcelain=v1','-z','--untracked-files=all',where=ROOT)
    tracked=git('ls-files','-z','--','Package.resolved','**/Package.resolved',where=ROOT).split(b'\0')
    pins={}
    for raw in tracked:
        if raw:
            n=raw.decode();safe_rel(n);pins[n]={'sha256':fs(ROOT/n),'bytes':(ROOT/n).stat().st_size}
    for n in ['Modules/AnytypeCore/Package.resolved','Tools/OriginalQuickCaptureStorageValidation/Package.resolved']:
        p=ROOT/n;assert fs(p)=='2f954cde7171de1a6db214e26feda761e986ac0e07b39f9ec2809a99dc30cbfd';pins[n]={'sha256':fs(p),'bytes':p.stat().st_size}
    ref=git('for-each-ref','--format=%(refname)%00%(objectname)',where=ROOT)
    rootHead=git('rev-parse','HEAD',where=ROOT).decode().strip()
    assert rootHead==NEW and h(rootStatus)=='3852ef91bbcba5f1bd20479010c7911185a6e10cac5f31082696dc3c819e79b3'
    ownHead=git('rev-parse','HEAD').decode().strip();ownStatus=git('status','--porcelain=v1','-z','--untracked-files=all')
    assert ownHead==OLD and ownStatus==b''
    assert git('branch','--show-current').decode().strip()==BRANCH
    nodes=git('ls-tree','-rz',OLD,'--','Modules/PinkhaKit').split(b'\0');source={}
    for row in nodes:
        if not row:continue
        metadata,name=row.split(b'\t',1);mode,typ,oid=metadata.split();n=name.decode();safe_rel(n)
        assert typ==b'blob' and mode in [b'100644',b'100755']
        data=regular_bytes(REPO/n);assert blob(data)==oid.decode(),n
        source[n]={'bytes':len(data),'sha256':h(data),'gitBlob':oid.decode()}
    assert len(source)==300 and PUNCTUATION not in source
    expected={FIXTURE:'68d2dfe689139678fb49cb97115206ffecea8fd24bb1567214aac93f64688abc',
      'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportFileName.swift':'25eb6d1a9dbf99e17579dabcdcd96db9285978f3af4ef3a36a56b083f2c67fef',
      'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDocumentExportFileNameTests.swift':'9c3ff37f85da400e4aff94315c76e1dfe5284d93bb32a9634ecf69ec83221af8',
      'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift':'b670d1d99478e73280ef4247380abc44255bed4ed35fe2af24ddb5ca7ed08ae1',
      'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFLegacyStructure.swift':'ba33efc5b61977fbfd9bde9fc615a7d0e959cc4d39420de882a5892b5f19eb68',
      'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFNumberedRootContextTests.swift':'743682c59393dca9a0e0e58b1cc9a6fe62fb83b7bc9ec3c7955cb4c281a2ac2c'}
    for n,d in expected.items():assert source[n]['sha256']==d
    # Source-copy checks immutable input bytes only. It never opens native
    # cache output; actual live+sealed38 members stay mandatory in native preflight.
    freeze=spec['sourceFreezeFile'];regular_bytes(freeze['path'],freeze['sha256'],freeze['bytes'])
    assert json.loads(P(freeze['path']).read_text())==spec['sourceFreeze']
    tree={}
    for row in git('ls-tree','-rz',OLD,'--',DOCS,'docs/validation/20261206-next-pdf-long-styled-footnote/').split(b'\0'):
        if not row:continue
        meta,name=row.split(b'\t',1);mode,typ,oid=meta.split()
        if name.decode() in spec['additionalInputFiles']:tree[name.decode()]=(mode,typ,oid.decode())
    assert set(tree)==set(spec['additionalInputFiles']) and len(tree)==71
    refs={}
    for name,expectedRef in spec['additionalInputFiles'].items():
        safe_rel(name);p=REPO/name;st=p.lstat()
        assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and st.st_uid==501 and p.resolve()==p
        assert st.st_mode & 0o777==0o644
        assert tree[name]==(b'100644',b'blob',spec['additionalInputGitBlobs'][name])
        actualRef={'bytes':st.st_size,'sha256':fs(p)};assert actualRef==expectedRef
        refs[name]={**actualRef,'gitBlob':tree[name][2],'mode':st.st_mode & 0o777}
    assert sum(v['bytes'] for v in refs.values())==239563156
    redManifest=BASE/'baseline-r1/binary-manifest.json'
    assert fs(redManifest)=='fc4a2baee1958c742d31d8272cc0a68bc25c50d4211000c00932edaeed8f0160'
    # File hashes retain all original phase guards and actual 38-node custody;
    # this source stage never opens or changes a native cache output.
    prior=BASE/'original-context-reference-r1/binary-manifest.json'
    assert fs(prior)=='af88e32f6729cff004f8e3fc0e892f78d42a9447a1e8fbc2dbde03a179ebabaf'
    return {'rootHead':rootHead,'rootStatusBase64':base64.b64encode(rootStatus).decode(),'rootRefsBase64':base64.b64encode(ref).decode(),'rootPins':pins,
            'ownHead':ownHead,'ownStatusBase64':base64.b64encode(ownStatus).decode(),'source':source,'sourceCount':len(source),'prior38ManifestSHA256':fs(prior),'retainedRed38ManifestSHA256':fs(redManifest),'originalReferences':refs,'referenceCount':len(refs),'sourceFreezeSHA256':fs(freeze['path'])}


def native_closure():
 out=j(BASE/'coordination/document-filename-core12-r1-outer.json','a0630749f55ed292d8d657888f31d807c75954aba23e5e07192045453080ff46')
 assert out['allOriginalProcessesClosed'] is True and out['status']=='ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED' and out['exitCode']==0
 observations=[observation(out['supervisorPID'],out['supervisorPGID']),observation(out['wrapperPID'])]
 co=out['controllerObservation'];observations.append(observation(co['numericPID'],co['numericPGID']))
 for phase in native['phases']:
  assert phase['wait4ReapedExactOwnPID'] is True and phase['closure']=={'pid':'ESRCH','group':'ESRCH'}
  assert phase['cancellationSignal'] is None and not phase['sentSIGKILL'] and phase['stopReason'] is None
  observations.append(observation(phase['pid'],phase['ownProcessGroup']))
 proof=j(BASE/'coordination/document-filename-core12-r1-independent-closure.json','b26b786daf3b59ef32370e0dc1c3572689a5a46bf2f19e0c6be56d772d0af614')
 assert proof['status']=='ACTUAL_CORE12_RESULT_AND_INDEPENDENT_CLOSURE_VERIFIED' and proof['allOwnObserverGroupsClosed']
 observations.append(observation(proof['observerPID'],proof['observerPGID']))
 for row in proof['observerChildren']:
  assert row['retired'] and row['wait4ReapedExactOwnPID'] and not row['groupObservationAfterRetirement']
  observations.append(observation(row['pid'],row['pgid']))
 paths={out['nativeLease']['path']:out['nativeLease']['sha256'],
  '/Users/m1/.local/state/mac-storage/leases/pinkha-next-pdf-255b921a-document-filename-core12-r1-launch.json':'57c154d924c4606f576ebac27c64fee8d4841a0b24a6903288cda1c17ff160a5'}
 leases=[]
 for n,d in paths.items():
  v=j(n,d);assert v['state']=='finished' and v.get('closure_state')=='verified' and not v.get('closure_pending',False) and v['exit']==0
  leases.append({'path':n,'sha256':d,'value':v})
 return {'at':now(),'observations':observations,'finishedLeases':leases,'gcpPriorSSHObservation':payload['gcpPriorSSHObservation']}

def streamed_reference(path):
 p=P(path);s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_uid==501 and p.resolve()==p
 assert stat.S_IMODE(s.st_mode)==0o644
 digest=hashlib.sha256();gitDigest=hashlib.sha1(('blob '+str(s.st_size)+'\0').encode());count=0
 with p.open('rb') as f:
  for block in iter(lambda:f.read(65536),b''):
   count+=len(block);digest.update(block);gitDigest.update(block);budget()
 after=p.lstat()
 identity=lambda value:(value.st_dev,value.st_ino,value.st_mode,value.st_uid,value.st_size,value.st_mtime_ns,value.st_ctime_ns)
 assert count==s.st_size and identity(after)==identity(s),(str(p),'changed during read')
 return {'bytes':count,'sha256':digest.hexdigest(),'gitBlob':gitDigest.hexdigest()}

def reference_binding():
 before=j(WORK/'additional-inputs-before.json');after=j(WORK/'additional-inputs-after.json')
 assert before==after and len(before)==71
 assert {n:{'bytes':v['bytes'],'sha256':v['sha256']} for n,v in before.items()}==spec['additionalInputFiles']
 assert {n:v['gitBlob'] for n,v in before.items()}==spec['additionalInputGitBlobs']
 tree={}
 for row in git('ls-tree','-rz',OLD,'--',DOCS,'docs/validation/20261206-next-pdf-long-styled-footnote/').split(b'\0'):
  if not row:continue
  meta,name=row.split(b'\t',1);mode,typ,oid=meta.split();n=name.decode()
  if n in before:tree[n]=(mode,typ,oid.decode())
 assert set(tree)==set(before)
 for n,value in before.items():
  safe_rel(n);assert tree[n]==(b'100644',b'blob',value['gitBlob'])
  assert streamed_reference(REPO/n)==streamed_reference(WORK/'additional-source-inputs'/n)==value,n
 assert sum(v['bytes'] for v in before.values())==239563156
 return before

def record(p):
 p=P(p);s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_uid==501
 return {'path':str(p),'bytes':s.st_size,'sha256':fs(p)}

def observed_methods(native):
 path=WORK/'native-test.log'
 raw=bytes_checked(path) if path.exists() else b''
 if path.exists():documents['native-test.log']=raw
 value=raw.decode()
 events=re.findall(r"Test Case '-\[(?:\w+\.)?(\w+) (test\w+)\]' (started|passed|failed)",value)
 expected=[(x['class'],x['method']) for x in spec['methodPairs']]
 assert len(expected)==12 and len(set(expected))==12
 assert expected==[('PinkhaDocumentExportFileNameTests', 'testPreservesOrdinaryHebrewNiqqudEnglishAndMixedTitleBytes'), ('PinkhaDocumentExportFileNameTests', 'testTrimsOnlyEdgesAndKeepsInternalWhitespace'), ('PinkhaDocumentExportFileNameTests', 'testReplacesSeparatorsAndControlScalarsWithoutDecoding'), ('PinkhaDocumentExportFileNameTests', 'testPreservesDecomposedSequencesVariationSelectorsAndEmojiJoiners'), ('PinkhaDocumentExportFileNameTests', 'testUsesOriginalFallbackForEmptyWhitespaceAndDotOnlyStems'), ('PinkhaDocumentExportFileNameTests', 'testKeepsLiteralPercentSequencesAndActualFormatExtension'), ('PinkhaDocumentExportFileNameTests', 'testBoundsASCIIByCompleteComponentBytesIncludingExtension'), ('PinkhaDocumentExportFileNameTests', 'testBoundsMultibyteHebrewWithoutSplittingAScalar'), ('PinkhaDocumentExportFileNameTests', 'testDoesNotSplitACombiningSequenceOrEmojiAtTheByteBoundary'), ('PinkhaDocumentExportFileNameTests', 'testFallsBackWhenTheFirstCompleteGraphemeCannotFit'), ('PinkhaDocumentExportFileNameTests', 'testTruncationCannotProduceAnUnusableDotOnlyPrefix'), ('PinkhaDocumentExportFileNameTests', 'testNamingIsDeterministicAndDoesNotMutateTheOriginalTitle')]
 assert all((c,m) in expected for c,m,event in events),events
 pairs={event:[(c,m) for c,m,e in events if e==event] for event in ['started','passed','failed']}
 for event,key in [('started','startedMethods'),('passed','passedMethods'),('failed','failedMethods')]:
  assert [m for c,m in pairs[event]]==native[key],(event,native[key],pairs[event])
  assert len(pairs[event])==len(set(pairs[event])),(event,'duplicate case event')
 assert set(pairs['passed']).isdisjoint(pairs['failed'])
 assert set(pairs['passed'])|set(pairs['failed'])<=set(pairs['started'])
 summaries=re.findall(r'Executed (\d+) tests?, with (\d+) failures? \((\d+) unexpected\)',value)
 assert [list(row) for row in summaries]==native['nativeCaseSummaries']
 # Per-class and overall summaries are retained verbatim; none is silently
 # replaced with a twelve-method total, or counted as a distinct native method.
 failures=[line for line in value.splitlines() if 'error:' in line or 'XCTAssert' in line or 'threw error' in line]
 exact=(collections.Counter(pairs['started'])==collections.Counter(expected) and
        collections.Counter(pairs['passed'])==collections.Counter(expected) and not pairs['failed'])
 if native['cancellationSignal'] is not None:outcome='CANCELLED_NO_ACCEPTANCE'
 elif not pairs['started'] and native['testExit'] is None:outcome='RESOLVE_ONLY_NO_METHODS'
 elif not pairs['started']:outcome='COMPILE_OR_DISCOVERY_ONLY_NO_METHODS'
 elif pairs['failed']:outcome='METHOD_FAILURES_RETAINED'
 elif exact:outcome='TWELVE_CORE_METHODS_PASSED_PENDING_REMAINING_GUARDS'
 else:outcome='PARTIAL_METHOD_EXECUTION_NO_ACCEPTANCE'
 return {'events':[{'class':c,'method':m,'event':e} for c,m,e in events],
  'counts':{key:len(rows) for key,rows in pairs.items()},'rawCaseSummaries':[list(row) for row in summaries],
  'failureLines':failures,'allTwelveMethodsPassed':exact,'observedOutcome':outcome,
  'log':record(path) if path.exists() else {'path':str(path),'absent':True}}
def punctuation_case_records(root):
 WORK=P(root)
 cases=['maqaf-05be','paseq-05c0','sof-pasuq-05c3','geresh-05f3','gershayim-05f4']
 lines=(WORK/'native-test.log').read_text().splitlines()
 logCases=[line for line in lines if line.startswith('PDF_HEBREW_PUNCTUATION_CASE ')]
 expectedLog=[];retained=[]
 for route in ['body','table']:
  outcome=j(WORK/'artifacts'/(route+'-all-outcomes.json'))
  assert outcome['route']==route and outcome['shortAttempts']==outcome['longAttempts']==10
  assert outcome['copy804']==outcome['color69']=='OPEN'
  assert outcome['wholePDFGlyphAndRGBAComparison']=='NOT_CAPTURED' and outcome['nativeReferenceCapture'] is False
  rows=outcome['outcomes'];assert len(rows)==20;index=0
  for case in cases:
   for legacy in [False,True]:
    mode='legacy' if legacy else 'modern';stem=route+'-'+case+'-'+mode
    inputs=j(WORK/'artifacts'/(stem+'-inputs.json'))
    assert set(inputs)=={'short','long','shortSource','longSource'}
    for repetitions,key,returned in [(1,'short',True),(200,'long',False)]:
     row=rows[index];index+=1
     assert row['case']==case and row['legacy'] is legacy and row['repetitions']==repetitions and row['exportReturned'] is returned
     assert type(row['defaultWholeTypesetterReturnedNil']) is bool
     assert row['defaultWholeTypesetterReturnedNil']==inputs[key]['defaultWholeTypesetterReturnedNil']
     prefix='PDF_HEBREW_PUNCTUATION_CASE route='+route+' case='+case+' mode='+mode+' repetitions='+str(repetitions)+' export='
     if returned:
      expectedLog.append(prefix+'returned')
      assert (WORK/'artifacts'/(stem+'-short.pdf')).is_file()
      j(WORK/'artifacts'/(stem+'-short-fidelity.json'))
     else:
      error=j(WORK/'artifacts'/(stem+'-long-error.json'));assert error==row
      assert error['route']==route and error['unsupportedBlock'] is True and error['reason']=='CoreText could not safely lay out the complete native paragraph at UTF-16 offset 0.'
      assert error['sourceSHA256']==inputs[key]['sourceSHA256']
      expectedLog.append(prefix+'threw error='+error['error'])
     retained.append({'route':route,'case':case,'legacy':legacy,'repetitions':repetitions,'exportReturned':returned,'defaultWholeTypesetterReturnedNil':row['defaultWholeTypesetterReturnedNil'],'inputSourceSHA256':inputs[key]['sourceSHA256']})
 assert logCases==expectedLog and len(retained)==40
 errors=[line for line in lines if ': error:' in line]
 assert len(errors)==20 and all('.swift:140:' in line and 'unsupportedBlock' in line and 'UTF-16 offset 0.' in line for line in errors)
 fidelity=[line for line in lines if line.startswith('PDF_HEBREW_PUNCTUATION_FIDELITY ')]
 assert len(fidelity)==20
 return {'cases':retained,'logCases':logCases,'rawAssertionLines':errors,'shortFidelityLines':fidelity,'shortReturned':20,'longRefused':20,'assertionFailures':20,'unexpectedFailures':0,'acceptanceScope':'ORIGINAL_BASELINE_OBSERVATION_ONLY','wholePDFAndApp':'NOT_ASSERTED','copy804':'OPEN','color69':'OPEN'}

def retain(name,path,digest=None):
 raw=bytes_checked(path,digest);documents[name]=raw;return json.loads(raw)

def retained_punctuation_binding(native):
 prior=spec['previous'];oldRepo=P(prior['repository'])
 assert prior['source']=='546644d4984b371a4fe528d1060e59468e67bf81'
 assert oldRepo==BASE/'hebrew-punctuation-baseline' and oldRepo!=REPO
 assert git('rev-parse','HEAD',where=oldRepo).decode().strip()==prior['source']
 assert git('status','--porcelain=v1','-z','--untracked-files=all',where=oldRepo)==b''
 original=retain('retained-punctuation-result-controller.json',prior['receipt'],prior['receiptSHA256'])
 assert original['source']==prior['source'] and original['phase']=='hebrew-punctuation-baseline-r1'
 assert original['repository']==str(oldRepo) and original['cache']==native['cache']
 assert original['nativeAcceptance'] is False and original['resolveExit']==0 and original['testExit']==1
 assert original['ownedClosureVerified'] and original['inputsStable'] and original['dependencyStable']
 assert original['inputCount']==297 and original['dependencyCount']==417
 methods=['testOriginalLongHebrewPunctuationBodyDocuments','testOriginalLongHebrewPunctuationCanonicalTableCells']
 assert original['startedMethods']==original['failedMethods']==methods and original['passedMethods']==[]
 assert original['nativeCaseSummaries']==[['2','20','0'],['2','20','0'],['2','20','0']]
 inputs=retain('retained-punctuation-source-inputs.json',prior['sourceInputs'],prior['sourceInputsSHA256'])
 assert len(inputs)==297 and j(prior['sourceInputsAfter'],prior['sourceInputsSHA256'])==inputs
 after=retain('previous-punctuation-source-after.json',WORK/'previous-punctuation-source-after.json')
 assert after==inputs and native['retainedPunctuationStable'] is True
 physical={}
 for name,expected in inputs.items():
  safe_rel(name);data=regular_bytes(oldRepo/name,expected['sha256'],expected['bytes'])
  physical[name]={'bytes':len(data),'sha256':h(data)}
 assert physical==inputs and physical[PUNCTUATION]['sha256']=='d7d13b7119bbca8bfb89dd140fb9b2a30f8055fdd35eaf2e4ee6f1bb50280c21'
 manifest=j(prior['manifest'],prior['manifestSHA256'])
 assert prior['manifestSHA256']=='33ffdaa18d009b2d57c8e3e8460a7176c579e7fb09376c90e2fd9a3c544eb722'
 assert len(manifest)==original['binary']['members']==38 and regular_map(P(prior['bundle']))==manifest
 artifacts=regular_map(P(prior['artifacts']));assert artifacts==original['artifactFiles']
 assert len(artifacts)==82 and sum(value['bytes'] for value in artifacts.values())==3141784
 assert retain('previous-punctuation-cache-custody.json',WORK/'previous-punctuation-cache-custody.json')==prior
 return {'source':prior['source'],'repository':str(oldRepo),'sourceCount':297,'sourceInputs':physical,
  'actualMethods':2,'passedMethods':0,'failedMethods':2,'assertionFailures':20,'artifactCount':82,
  'artifactLogicalBytes':3141784,'artifactFiles':artifacts,'sealedManifest':manifest,
  'sealedBundleMembers':38,'comparisonScope':'SEALED_ONLY_AFTER_CORE12_ATTEMPT',
  'oldLiveBundleCompared':False,'currentLiveBundleBelongsOnlyToActualNewResult':True}

def product_binding():
 productSources={}
 assert len(spec['sourceProductFiles'])==4
 for name,expectedProduct in spec['sourceProductFiles'].items():
  safe_rel(name);data=regular_bytes(REPO/name,expectedProduct['sha256'],expectedProduct['bytes'])
  assert stat.S_IMODE((REPO/name).lstat().st_mode)==0o644
  assert git('rev-parse',OLD+':'+name).decode().strip()==blob(data)==expectedProduct['gitBlob']
  productSources[name]={'bytes':len(data),'sha256':h(data),'gitBlob':blob(data),'scope':'SOURCE_IDENTITY_ONLY_NO_APP_EXECUTION'}
 return productSources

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
 specpath=BASE/'document-filename-core12-r1-spec.json';spec=j(specpath,'006fc8a81e93e8673701a17720173683c6c6bda73f5be437c81c1de0ce64b380')
 peers=spec['peers'];pendingDisk=pendingMemory=0
 # Exact current peers are retained; this seal remains inside the still-held own native allocation.
 for peer in peers:
  matches=[x for x in held if x['record'].get('agent_id')==peer['agent_id'] and x['record'].get('conversation_id')==peer['conversation_id']]
  pd=max(0,peer['diskBytes']-sum(x['diskBytes'] for x in matches if isinstance(x['diskBytes'],int)))
  pm=max(0,peer['memoryBytes']-sum(x['memoryBytes'] for x in matches if isinstance(x['memoryBytes'],int)))
  peer.update(matchedLeasePaths=[x['path'] for x in matches],pendingDisk=pd,pendingMemory=pm);pendingDisk+=pd;pendingMemory+=pm
 free=shutil.disk_usage(BASE).free;mp=owned(['/usr/bin/memory_pressure','-Q']).decode();hw=int(owned(['/usr/sbin/sysctl','-n','hw.memsize']).decode())
 available=hw*int(re.search(r'System-wide memory free percentage:\s*(\d+)%',mp).group(1))//100
 requiredDisk=disk+pendingDisk+max(OWN_DISK,MANUAL_HELD_DISK)+SOURCE_DISK+4*1024**3;requiredMemory=memory+pendingMemory+max(LIMIT,MANUAL_HELD_MEMORY)+SOURCE_MEMORY+int(1.5*1024**3)
 result['admission']={'at':now(),'freeDisk':free,'requiredDisk':requiredDisk,'availableMemory':available,'requiredMemory':requiredMemory,'memoryPressure':mp,'held':held,'closedFinitePhases':terminal,'peers':peers,'ownSourceForecast':{'diskBytes':SOURCE_DISK,'memoryBytes':SOURCE_MEMORY,'separateFromCustody':True},'ownCustodyForecast':{'diskBytes':OWN_DISK,'memoryBytes':LIMIT,'insideExistingHeldAllocation':True},'stillHeldNativeAllocation':{'diskBytes':MANUAL_HELD_DISK,'memoryBytes':MANUAL_HELD_MEMORY,'grantSHA256':'10ee3038bcb7e3aad091ef6318f74353ac1030cb5bd63fcbd6b89901b68231b9','released':False,'admissionUsesMaximumNotSum':True},'processCountsAreAdmissionGates':False}
 assert free>=requiredDisk and available>=requiredMemory,'custody admission refused before copies/archive'
 lease={'schema':'pinkha-document-filename-core12-custody-phase/1','state':'running','workspace':str(META),'pid':os.getpid(),'pgid':os.getpgrp(),'agent_id':'agent-ebb7b5e133444fe2b05edab1e3730b6d','conversation_id':'conv-255b921ab603498188a57fe1ea49dfdb','estimate_incremental_bytes':OWN_DISK,'estimate_memory_bytes':LIMIT,'started':now(),'closure_pending':True,'closure_state':'pending','nativeInvocations':0,'insideExistingHeldNativeAllocation':True,'parentNativeDiskBytes':MANUAL_HELD_DISK,'parentNativeMemoryBytes':MANUAL_HELD_MEMORY,'parentNativeManualHoldReleased':False}
 putj(LEASE,lease);leaseCreated=True
 native=j(WORK/'result-controller.json','8d73537154610b4441a85af26391d91dde9f6e04b020c36963a7086a5736c586')
 assert native['source']==OLD and native['resolveExit']==0 and native['testExit']==native['controllerOutcomeExit']==native['rawOutcomeExit']==0 and native['nativeAcceptance'] is True
 assert native['phase']==spec['phase']=='document-filename-core12-r1' and native['repository']==spec['repository']==str(REPO)
 assert native['controllerSHA256']=='e412e3fb156246cb4ce6aa555476d7b8432fd5ce9003ee4298a766d3ba28b4fc'
 assert native['baselineObservationOnly'] is False and native['validationScope']=='CORE_FILENAME_HELPER12_ONLY'
 assert native['app2Status']=='NOT_RUN' and native['adapterAndPayloadAcceptance']=='NOT_ASSERTED'
 assert native['filenameHelperSHA256']==spec['filenameHelperSHA256']=='25eb6d1a9dbf99e17579dabcdcd96db9285978f3af4ef3a36a56b083f2c67fef'
 assert native['filenameFixtureSHA256']==spec['filenameFixtureSHA256']=='9c3ff37f85da400e4aff94315c76e1dfe5284d93bb32a9634ecf69ec83221af8'
 assert native['cancellationSignal'] is None and native['originalReferenceCaptureOnly'] is False and native['productAcceptance']=='NOT_ASSERTED'
 assert native['retainedPunctuationStable'] is True
 assert native['expectedMethods']==spec['methods'] and len(spec['methods'])==12 and spec['classes']==['PinkhaDocumentExportFileNameTests']
 assert not any(spec[k] for k in ['captureOriginalBodyOracle','captureOriginalFootnoteOracle','captureOriginalNumberedRootOracle','captureOriginalStyledOracle'])
 assert native['ownedClosureVerified'] and native['inputsStable'] and native['dependencyStable'] and native['additionalInputsStable']
 assert native['writerSHA256']==spec['writerSHA256']=='b670d1d99478e73280ef4247380abc44255bed4ed35fe2af24ddb5ca7ed08ae1'
 assert native['contextFixtureSHA256']==spec['contextFixtureSHA256']=='743682c59393dca9a0e0e58b1cc9a6fe62fb83b7bc9ec3c7955cb4c281a2ac2c'
 result['closureBefore']=native_closure()
 result['rootAndSourceBefore']=snapshots()
 retainedProof=j(BASE/'coordination/document-filename-core12-r1-independent-closure.json','b26b786daf3b59ef32370e0dc1c3572689a5a46bf2f19e0c6be56d772d0af614')
 assert result['rootAndSourceBefore']==retainedProof['currentSourceAndRootSnapshot']
 sp=j(WORK/'storage-plan.json');lockpaths=[BASE/'native-workspace.lock',P(native['cache']).parent/'original-package-cache.lock',P('/Users/m1/builds/pinkha-next-pdf-default-color-255b921a/native-workspace.lock'),LEASE.parent.parent/'locks'/sp['workspace_lock_key']]
 for p in lockpaths:
  z=p.lstat();assert stat.S_ISREG(z.st_mode) and z.st_uid==501 and not p.is_symlink()
  q=p.open('rb');fcntl.flock(q,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(q)
 result['fourLocks']=[{'path':str(p),'freeBeforeSeal':True,'heldReadOnlyDuringSeal':True} for p in lockpaths]
 source=source_binding();dependency=dependency_binding();references=reference_binding()
 assert native['inputCount']==len(source)==300 and native['dependencyCount']==len(dependency)==417
 assert native['additionalInputCount']==len(references)==71 and native['additionalInputs']==references
 binary=j(WORK/'binary-manifest.json','17edb049f52ff47c7d1111d5e52e0573908b1d9e220e2b930ece807d12f65a54')
 assert len(binary)==38 and regular_map(P(native['binary']['original']))==regular_map(P(native['binary']['sealed']))==binary
 methods=observed_methods(native)
 assert methods['allTwelveMethodsPassed'] is True and methods['counts']=={'started':12,'passed':12,'failed':0}
 assert methods['log']['bytes']==10833 and methods['log']['sha256']=='2a148d01fb1c7a6f662e323ff24bc89f6e7ac69c35a20189d9b9c264fd7d72cc'
 assert methods['rawCaseSummaries']==[['12','0','0']]*3 and methods['failureLines']==[]
 retainedPunctuation=retained_punctuation_binding(native)
 cases=punctuation_case_records(P(spec['previous']['receipt']).parent)
 assert retainedPunctuation['actualMethods']==2 and retainedPunctuation['assertionFailures']==20 and retainedPunctuation['artifactCount']==82
 productSources=product_binding()
 artifacts=regular_map(WORK/'artifacts');assert artifacts==native['artifactFiles']=={}
 oracleInput=spec['originalNumberedOracle'];oraclePath=REPO/oracleInput['path']
 oracle=j(oraclePath,'70a6183b05b8b9605ee6755094865cfdcf787a206c739ae9a5ef92831de13402')
 assert oracle['schema']=='pinkha-original-numbered-root-oracle/1' and len(oracle['cases'])==4
 assert oracle['productionUnboundedLayoutOption'] is False and oracle['testOnlyExplicitWholeContextOption'] is True
 assert oracle['originalWriterSHA256']=='fa65771d932849f2d17dec2388672b03b12f793a20a704d3c8e30b57c7140e79'
 assert oracle['RGBAByteTolerance']==0 and oracle['absoluteOriginTolerance']==0.000001
 assert oracle['copy804']=='OPEN' and oracle['color69']=='OPEN' and oracle['fullPDFPaintingAndApp']=='NOT_ASSERTED'
 for case in oracle['cases']:
  name=str(P(oracleInput['path']).parent/case['file']);assert references[name]['bytes']==case['bytes'] and references[name]['sha256']==case['sha256']
  assert case['defaultTypesetterReturnedNil'] is True
 historical=[]
 for key in ['previous','retainedNumberedCandidate','retainedOriginalReference','retainedOriginalNumberedBaseline']:
  prior=spec[key];assert fs(P(prior['closedPacket']))==prior['closedPacketSHA256']
  manifest=j(prior['manifest'],prior['manifestSHA256']);assert len(manifest)==38 and regular_map(P(prior['bundle']))==manifest
  value=j(prior['receipt'],prior['receiptSHA256']);assert value['source']==prior['source']
  if key=='previous':
   assert prior['source']=='546644d4984b371a4fe528d1060e59468e67bf81' and value['nativeAcceptance'] is False
   assert value['passedMethods']==[] and len(value['failedMethods'])==2 and value['nativeCaseSummaries']==[['2','20','0']]*3
   assert regular_map(P(prior['artifacts']))==value['artifactFiles']==retainedPunctuation['artifactFiles'] and len(value['artifactFiles'])==82
  elif key=='retainedNumberedCandidate':
   assert prior['source']=='dd3724011258f5a8a748fee179ef511d71ecee02' and value['nativeAcceptance'] is True and value['originalReferenceCaptureOnly'] is False
   assert len(value['passedMethods'])==10 and value['failedMethods']==[]
   assert value['nativeCaseSummaries']==[['1','0','0'],['1','0','0'],['2','0','0'],['3','0','0'],['1','0','0'],['2','0','0'],['10','0','0'],['10','0','0']]
   assert len(value['artifactFiles'])==136 and regular_map(P(prior['artifacts']))==value['artifactFiles']
  elif key=='retainedOriginalReference':
   assert prior['source']=='0434644ea14d526e5e4583237deaa2022a9332f9' and value['nativeAcceptance'] is True and value['originalReferenceCaptureOnly'] is True
   assert len(value['passedMethods'])==1 and value['failedMethods']==[] and value['nativeCaseSummaries']==[['1','0','0']]*3
   assert len(value['artifactFiles'])==37 and regular_map(P(prior['artifacts']))==value['artifactFiles']
  else:
   assert prior['source']=='27759903b7abe28c75f732c30aea1fcfbc585099' and value['nativeAcceptance'] is False
   assert value['passedMethods']==[] and len(value['failedMethods'])==2 and value['nativeCaseSummaries']==[['2','8','0']]*3 and len(value['artifactFiles'])==24
   assert regular_map(P(prior['receipt']).parent/'artifacts')==value['artifactFiles']
  historical.append({'key':key,'bindings':prior,'bundleComparisonScope':'SEALED_ONLY','nativeOutcome':{'started':len(value['startedMethods']),'passed':len(value['passedMethods']),'failed':len(value['failedMethods']),'rawCaseSummaries':value['nativeCaseSummaries']}})
 META.mkdir();DELIVERY.mkdir(exist_ok=True)
 copied=[put(META/'seal-source.py',sourceCode)]
 for name,v in payload['files'].items():
  safe_rel(name);raw=base64.b64decode(v['base64'],validate=True);assert len(raw)==v['bytes'] and h(raw)==v['sha256'];copied.append(put(META/'gcp'/name,raw))
 fixed=[specpath,BASE/'coordination/document-filename-core12-controller-r1.py',BASE/'coordination/run-document-filename-core12-r1.py',BASE/'coordination/document-filename-core12-r1-remote.py',BASE/'document-filename-core12-r1-admission.json',BASE/'coordination/document-filename-core12-r1-outer.json',BASE/'coordination/document-filename-core12-r1-launch-result.json',BASE/'coordination/document-filename-core12-r1-controller.stdout',BASE/'coordination/document-filename-core12-r1-controller.stderr',BASE/'coordination/document-filename-core12-r1-outer.stdout',BASE/'coordination/document-filename-core12-r1-outer.stderr',BASE/'coordination/document-filename-core12-r1-independent-closure.json',BASE/'coordination/document-filename-core12-launch-copy-r1.py',BASE/'coordination/document-filename-core12-launch-copy-r1.json',BASE/'coordination/document-filename-core12-launch-copy-r1-independent-closure.json',P(spec['sourceFreezeFile']['path']),helper]
 fixedExpected={'coordination/document-filename-core12-controller-r1.py':'e412e3fb156246cb4ce6aa555476d7b8432fd5ce9003ee4298a766d3ba28b4fc','coordination/run-document-filename-core12-r1.py':'912ddd1fa37b41730cf3b4f92bc588b91bf16a5de6f13f50e7727cb4a37ca4ce','coordination/document-filename-core12-r1-remote.py':'cc0f7a643e1cd2e14bfd753838804a89810569dcbe4d0950cad364c3bfdbd205','coordination/document-filename-core12-launch-copy-r1.py':'58dfe4cb6686512095d95ce136d76cc3d71d33b9342a0a01f2a5ce8bd1574e82','coordination/document-filename-core12-launch-copy-r1.json':'b2ab20614dbaa2af89107ab82433607cb1698aeca5d1005954dfb68de9408bfb','coordination/document-filename-core12-launch-copy-r1-independent-closure.json':'da9c7f4659c58ff02caa9db719647c337aec6a0aecdf6b6dceb3ea6f03a1da3a'}
 for name,digest in fixedExpected.items():bytes_checked(BASE/name,digest)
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
 for history in historical:
  prior=history['bindings']
  fields=[('result-controller.json','receipt'),('binary-manifest.json','manifest'),('independent-closure.json','independentClosure'),('archive-manifest.json','archiveManifest'),('seal-result.json','sealResult')]
  if history['key']=='previous':fields=[('result-controller.json','receipt'),('binary-manifest.json','manifest'),('native-independent-closure.json','nativeIndependentClosure'),('archive-manifest.json','archiveManifest'),('outer.json','reconciliation'),('native-test.log','nativeLog')]
  for name,key in fields:
   path=P(prior[key]);digest=prior[key+'SHA256']
   copied.append(put(META/'historical'/history['key']/name,bytes_checked(path,digest)))
  if history['key']=='previous':
   for value in prior['finishedLeases']:copied.append(put(META/'historical'/history['key']/'leases'/P(value['path']).name,bytes_checked(value['path'],value['sha256'],value['bytes'])))
 for name,value in productSources.items():copied.append(put(META/'product-source'/safe_rel(name),bytes_checked(REPO/name,value['sha256'],value['bytes'])))
 putj(META/'source-git-bindings.json',source);putj(META/'dependency-git-bindings.json',dependency);putj(META/'original-reference-git-bindings.json',references)
 reconciliation={'schema':'pinkha-document-filename-core12-reconciliation/1','source':OLD,'componentNativeAcceptance':True,'productAcceptance':'NOT_ASSERTED','baselineObservationOnly':False,'validationScope':'CORE_FILENAME_HELPER12_ONLY','app2Status':'NOT_RUN','adapterAndPayloadAcceptance':'NOT_ASSERTED','executedMethods':12,'passedMethods':12,'failedMethods':0,'assertionFailures':0,'unexpectedFailures':0,'methods':methods,'sourceCount':300,'dependencyCount':417,'executedBundleMembers':38,'originalReferenceCount':71,'originalReferenceBytes':239563156,'originalNumberedOracle':oracleInput,'retainedOriginalCases':4,'retainedOriginalNumberedBitmapInputs':32,'retainedOriginalStyledBitmapInputs':23,'artifactFiles':artifacts,'retainedPunctuation':retainedPunctuation,'retainedPunctuationCases':cases,'productSourceBindings':productSources,'nativePhases':native['phases'],'copy804':'OPEN','color69':'OPEN','dynamicFirstNoteAndFullPDFAndApp':'NOT_ASSERTED','historicalPhases':historical,'preservedSourceStage':spec['sourceFreeze'],'closure':result['closureBefore'],'nativeManualHoldReleased':False}
 putj(META/'native-reconciliation.json',reconciliation);putj(META/'seal-admission.json',result['admission']);putj(META/'metadata-copy-bindings.json',copied)
 members={**node_rows(WORK,'phase'),**node_rows(META,'metadata')};total=sum(v.get('bytes',0) for v in members.values());assert total<OWN_DISK//2
 manifest={'schema':'pinkha-complete-tar-member-manifest/1','nativeSource':OLD,'rawResultSHA256':fs(WORK/'result-controller.json'),'members':members,'nodeCount':len(members),'regularFiles':sum(v['type']=='file' for v in members.values()),'regularBytes':total,'nativeOutcome':'ORIGINAL_CORE12_12_PASS_0_ASSERTIONS_0_UNEXPECTED','noNativeReplay':True,'productAcceptance':'NOT_ASSERTED'}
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
 assert source_binding()==source and dependency_binding()==dependency and reference_binding()==references
 assert regular_map(P(native['binary']['original']))==regular_map(P(native['binary']['sealed']))==binary
 assert snapshots()==result['rootAndSourceBefore']
 assert retained_punctuation_binding(native)==retainedPunctuation and punctuation_case_records(P(spec['previous']['receipt']).parent)==cases
 assert product_binding()==productSources
 result.update(status='CORE12_FULL_PACKET_SEALED',componentNativeAcceptance=True,productAcceptance='NOT_ASSERTED',baselineObservationOnly=False,validationScope='CORE_FILENAME_HELPER12_ONLY',app2Status='NOT_RUN',adapterAndPayloadAcceptance='NOT_ASSERTED',sourceInputs=300,dependencyInputs=417,originalReferenceInputs=71,originalReferenceBytes=239563156,executedBundleMembers=38,actualMethods=12,passedMethods=12,failedMethods=0,assertionFailures=0,unexpectedFailures=0,retainedOriginalNumberedCases=4,retainedOriginalNumberedBitmapInputs=32,retainedOriginalStyledBitmapInputs=23,artifactFiles=0,artifactBytes=0,retainedPunctuation=retainedPunctuation,retainedPunctuationCases=cases,productSourceBindings=productSources,nativeManualHoldReleased=False,closureAfter=native_closure(),packet={'path':str(PACKET),'bytes':PACKET.stat().st_size,'sha256':fs(PACKET)},manifest={'path':str(MANIFEST),'bytes':MANIFEST.stat().st_size,'sha256':fs(MANIFEST),'nodeCount':len(members),'regularFiles':manifest['regularFiles'],'regularBytes':total},fullMemberReadback=True)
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
