#!/usr/bin/env python3
"""Actual-bound read-only exact punctuation red-baseline packet transfer; no native replay."""
import base64,ctypes,datetime,fcntl,hashlib,json,os,pathlib,re,resource,selectors,signal,socket,stat,subprocess,sys,tarfile,time,traceback,zlib
P=pathlib.Path;MIB=1024**2
sys.dont_write_bytecode=True
ROOT=P('/Users/m1/builds/pinkha-next-255b921a/color-cohort')
REPO=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/hebrew-punctuation-baseline')
BASE=REPO.parent;WORK=BASE/'hebrew-punctuation-baseline-r1'
BRANCH='codex/chatgpt-wave15-next-pdf-hebrew-punctuation-baseline-20261207'
OLD='546644d4984b371a4fe528d1060e59468e67bf81';NEW='cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011'
FIXTURE='Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFHebrewPunctuationTests.swift'
KIT=P('/Users/m1/builds/pinkha-next-pdf-bounded-paragraph-255b921a/original-package-cache/checkouts/TorahInspectorKit')
KIT_HEAD='fc4b0aca347e6ad9f9172231b3f06d0fba184fea'
OUT=BASE/'coordination/hebrew-punctuation-baseline-r1-packet-transfer-r2.json'
SEAL_EXPECTED={'active': 0, 'allOwnChildGroupsClosed': True, 'bytes': 1390285, 'error': None, 'manifest': {'bytes': 338371, 'nodeCount': 1179, 'path': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/delivery/pinkha-pdf-hebrew-punctuation-baseline-r1-manifest.json', 'regularBytes': 308518670, 'regularFiles': 1024, 'sha256': '6967749e5e757fa19d8e9468e8d9c68721f9b2ca8cf9436f947e34246ee14947'}, 'nativeExecuted': False, 'packet': {'bytes': 32969833, 'path': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/delivery/pinkha-pdf-hebrew-punctuation-baseline-r1-20261207.tar.gz', 'sha256': '92f8ebc78fc5ddfb53adf912dfc0153d31d80466c1599fd34430b67247713763'}, 'receipt': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/hebrew-punctuation-baseline-r1-full-seal-result.json', 'retired': 34, 'sha256': '5404dd015c8f3b72f237c34f350b0d82a671ac1142366b69f7567bd192646c88', 'sourceControllerPGID': 82666, 'sourceControllerPID': 82666, 'status': 'BASELINE_FULL_PACKET_SEALED'}
EXPECTED={'allOriginalProcessesClosed': True, 'closureError': None, 'error': None, 'exitCode': 1, 'lease': '/Users/m1/.local/state/mac-storage/leases/pinkha-next-pdf-255b921a-hebrew-punctuation-baseline-r1-launch.json', 'leaseSHA256': 'ba3d8f779a65bd5827139bf39857acd1e75c46c4f8e274914903d992417fffc4', 'nativeResult': {'dependencyCount': 417, 'failedMethods': ['testOriginalLongHebrewPunctuationBodyDocuments', 'testOriginalLongHebrewPunctuationCanonicalTableCells'], 'inputCount': 297, 'nativeAcceptance': False, 'ownedClosureVerified': True, 'passedMethods': [], 'path': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/hebrew-punctuation-baseline-r1/result-controller.json', 'resolveExit': 0, 'sha256': 'f3b5c9507fcb3758751d7939e2dbab53cc83bf3303f78da6c29c54346c165000', 'startedMethods': ['testOriginalLongHebrewPunctuationBodyDocuments', 'testOriginalLongHebrewPunctuationCanonicalTableCells'], 'testExit': 1}, 'receipt': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/hebrew-punctuation-baseline-r1-outer.json', 'receiptSHA256': 'ea97bddfc83efbfcb996330e5a652bdd048c41b61c737a07adfc54931e7fdb24', 'status': 'ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED'}
CUSTODY_EXPECTED={'path': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/hebrew-punctuation-baseline-r1-full-custody-independent-closure-r2.json', 'bytes': 335548, 'sha256': '46c5bc8739ccf40b4d709e8c9a1327ad9839899222443d36a5e2a18fa84a7985', 'observerPID': 95946, 'observerPGID': 95946, 'childCount': 14}
PRIOR_STREAM_FAILURE={'path': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/hebrew-punctuation-baseline-r1-packet-transfer-r1.json', 'bytes': 3372, 'sha256': '32bbdce4cf3e6785482751d81c4e3a1932726b00ff1d98b14360714e56d79242', 'pid': 38831, 'pgid': 38831}
assert isinstance(CUSTODY_EXPECTED,dict), 'UNBOUND actual successful independent custody observer; transfer forbidden'
assert set(CUSTODY_EXPECTED)=={'path','bytes','sha256','observerPID','observerPGID','childCount'}
assert CUSTODY_EXPECTED['path']=='/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/hebrew-punctuation-baseline-r1-full-custody-independent-closure-r2.json'
assert socket.gethostname()=='109bcd84-6a7a-475f-9c53-0cf427912d04' and os.getuid()==os.geteuid()==501
assert not os.path.lexists(OUT)
START=time.monotonic();DEADLINE=START+120;LIMIT=256*MIB
CANCEL=None;ACTIVE={};RETIRED={};SERIAL=0;CHILD_MAX_RSS=0;CHILD_SAMPLE_PEAK=0
MASK={signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM}
def cancel(signum,frame):
 global CANCEL
 CANCEL=signum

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
for sig in MASK:signal.signal(sig,cancel)
signal.setitimer(signal.ITIMER_REAL,120)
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
    assert len(source)==292
    expected={FIXTURE:'68d2dfe689139678fb49cb97115206ffecea8fd24bb1567214aac93f64688abc',
      'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift':'fa65771d932849f2d17dec2388672b03b12f793a20a704d3c8e30b57c7140e79',
      'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFLegacyStructure.swift':'ba33efc5b61977fbfd9bde9fc615a7d0e959cc4d39420de882a5892b5f19eb68',
      'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFNumberedRootContextTests.swift':'3c93085c44b68e8468d33b70bd18a998ad5d7f9374bcbc8ad91ade6e2031c5ab'}
    for n,d in expected.items():assert source[n]['sha256']==d
    # File hashes retain all original phase guards and actual 38-node custody;
    # this source stage never opens or changes a native cache output.
    prior=BASE/'baseline-r1/binary-manifest.json'
    assert fs(prior)=='fc4a2baee1958c742d31d8272cc0a68bc25c50d4211000c00932edaeed8f0160'
    return {'rootHead':rootHead,'rootStatusBase64':base64.b64encode(rootStatus).decode(),'rootRefsBase64':base64.b64encode(ref).decode(),'rootPins':pins,
            'ownHead':ownHead,'ownStatusBase64':base64.b64encode(ownStatus).decode(),'source':source,'sourceCount':len(source),'prior38ManifestSHA256':fs(prior)}
def bytes_checked(path,digest=None,size=None):
 p=P(path);s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_uid==501 and p.resolve()==p
 assert s.st_size<=8*MIB,(str(p),s.st_size)
 b=p.read_bytes()
 if digest is not None:assert h(b)==digest,(str(p),h(b),digest)
 if size is not None:assert len(b)==size,(str(p),len(b),size)
 return b
def j(path,digest=None):return json.loads(bytes_checked(path,digest))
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

def observe(pid,pgid):
 assert type(pid) is int and type(pgid) is int and pid>1 and pgid>1
 q={'numericPID':pid,'numericPGID':pgid}
 for key,fn,value in [('pidProbe',os.kill,pid),('groupProbe',os.killpg,pgid)]:
  try:fn(value,0);q[key]='PRESENT'
  except ProcessLookupError:q[key]='ESRCH'
  except PermissionError:q[key]='EPERM'
 q['groupMembers']=group(pgid);return q
def closed(q):return q['pidProbe']==q['groupProbe']=='ESRCH' and q['groupMembers']==[]
def record(p):
 p=P(p);s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_uid==501
 return {'path':str(p),'bytes':s.st_size,'sha256':fs(p)}
proof={'schema':'pinkha-hebrew-punctuation-baseline-exact-packet-transfer/1','status':'VERIFYING','at':now(),'nativeManualHoldReleased':False,'baselineObservationOnly':True,
 'pid':os.getpid(),'pgid':os.getpgrp(),'nativeInvocations':0,'sourceMutation':False,'cacheMutation':False,'bounds':{'seconds':120,'memoryBytes':LIMIT}}
code=125
try:
 prior=j(PRIOR_STREAM_FAILURE['path'],PRIOR_STREAM_FAILURE['sha256'])
 assert record(PRIOR_STREAM_FAILURE['path'])=={key:PRIOR_STREAM_FAILURE[key] for key in ['path','bytes','sha256']}
 assert prior['status']=='PACKET_TRANSFER_FAILED' and prior['pid']==PRIOR_STREAM_FAILURE['pid'] and prior['pgid']==PRIOR_STREAM_FAILURE['pgid']
 assert prior['spawnedChildren']==0 and prior['nativeInvocations']==0
 priorObservation=observe(PRIOR_STREAM_FAILURE['pid'],PRIOR_STREAM_FAILURE['pgid']);assert closed(priorObservation)
 proof['priorFailedStreamProof']=record(PRIOR_STREAM_FAILURE['path']);proof['priorFailedStreamCurrentObservation']=priorObservation
 previous=P(CUSTODY_EXPECTED['path'])
 original=j(previous,CUSTODY_EXPECTED['sha256'])
 assert record(previous)=={key:CUSTODY_EXPECTED[key] for key in ['path','bytes','sha256']}
 assert original['status']=='BASELINE_FULL_CUSTODY_AND_CLOSURE_VERIFIED' and original['allOwnObserverGroupsClosed']
 assert original['observerPID']==CUSTODY_EXPECTED['observerPID'] and original['observerPGID']==CUSTODY_EXPECTED['observerPGID']
 assert len(original['observerChildren'])==CUSTODY_EXPECTED['childCount'] and original['observerActivePIDs']==[]
 assert original['source']==OLD and original['baselineObservationOnly'] is True and original['actualComponentNativeAcceptance'] is False
 assert original['nativeManualHoldReleased'] is False and original['productAcceptance']=='NOT_ASSERTED'
 assert original['caseRecords']['assertionFailures']==20 and len(original['caseRecords']['cases'])==40
 assert original['artifactCount']==82 and original['artifactLogicalBytes']==3141784
 assert original['fullArchiveReadback']=={'nodeCount':1179,'regularFiles':1024,'regularBytes':308518670,'allBytesAndMetadataExact':True,'currentPhaseAndMetadataTreesExact':True}
 observations=[observe(original['observerPID'],original['observerPGID'])]
 observations += [observe(v['pid'],v['pgid']) for v in original['observerChildren']]
 assert all(closed(v) for v in observations)
 proof['independentObserverCurrentClosure']=observations
 proof['independentCustodyProof']=record(previous)
 p=P(SEAL_EXPECTED['packet']['path']);before=record(p)
 assert before==SEAL_EXPECTED['packet']
 count=0;digest=hashlib.sha256()
 with p.open('rb') as stream:
  for chunk in iter(lambda:stream.read(65536),b''):
   budget();sys.stdout.buffer.write(chunk);digest.update(chunk);count+=len(chunk)
 sys.stdout.buffer.flush()
 assert count==before['bytes'] and digest.hexdigest()==before['sha256']
 after=record(p);assert before==after
 proof.update(status='EXACT_PACKET_STREAMED',packet=before,streamBytes=count,streamSHA256=digest.hexdigest(),originalUnchangedAfterRead=True)
 code=0
except BaseException as error:proof.update(status='PACKET_TRANSFER_FAILED',error=repr(error),traceback=traceback.format_exc())
finally:
 signal.setitimer(signal.ITIMER_REAL,0)
 proof.update(finished=now(),kernelSelfPeak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,spawnedChildren=0)
 data=(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode()
 with OUT.open('xb') as f:f.write(data)
 assert OUT.read_bytes()==data
 sys.stderr.write(json.dumps({'status':proof['status'],'proof':{'path':str(OUT),'bytes':len(data),'sha256':h(data)},'value':proof})+'\n');sys.stderr.flush()
sys.exit(code)
