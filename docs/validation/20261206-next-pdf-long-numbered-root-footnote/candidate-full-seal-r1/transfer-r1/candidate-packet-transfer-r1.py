#!/usr/bin/env python3
"""Read-only exact original reference custody and independent current closure; no native replay."""
import base64,ctypes,datetime,fcntl,hashlib,json,os,pathlib,re,resource,selectors,signal,socket,stat,subprocess,sys,tarfile,time,traceback,zlib
P=pathlib.Path;MIB=1024**2
sys.dont_write_bytecode=True
ROOT=P('/Users/m1/builds/pinkha-next-255b921a/color-cohort')
REPO=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/candidate-with-original-references')
BASE=REPO.parent;WORK=BASE/'candidate-numbered-root-r1'
BRANCH='codex/chatgpt-wave15-next-pdf-numbered-root-real-oracle-candidate-20261207'
OLD='dd3724011258f5a8a748fee179ef511d71ecee02';NEW='065c3e893bdcf9765ab3890e5bb2236a33393aff'
FIXTURE='Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFLongNumberedRootFootnoteTests.swift'
KIT=P('/Users/m1/builds/pinkha-next-pdf-bounded-paragraph-255b921a/original-package-cache/checkouts/TorahInspectorKit')
KIT_HEAD='fc4b0aca347e6ad9f9172231b3f06d0fba184fea'
OUT=BASE/'coordination/candidate-numbered-root-r1-packet-transfer-r1.json'
SEAL_EXPECTED={'active': 0, 'allOwnChildGroupsClosed': True, 'bytes': 1130188, 'error': None, 'manifest': {'bytes': 359603, 'nodeCount': 1254, 'path': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/delivery/pinkha-pdf-numbered-root-candidate-r1-manifest.json', 'regularBytes': 553617112, 'regularFiles': 1105, 'sha256': '4b0f5c34284e70070761d18952e83dce07ebdc583b0b03c1dfb536ca6bde1df2'}, 'nativeExecuted': False, 'packet': {'bytes': 49812194, 'path': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/delivery/pinkha-pdf-numbered-root-candidate-r1-20261207.tar.gz', 'sha256': '1533dbbb4de6ecff7b4231b20ba30ed1b52331412779783d843c6bf81196aa01'}, 'receipt': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/candidate-numbered-root-r1-full-seal-result.json', 'retired': 16, 'sha256': '28fa3ba886cf6243e4833d623e96a91aea509facc35f83b3a3c4552f0fe59286', 'sourceControllerPGID': 92127, 'sourceControllerPID': 92127, 'status': 'CANDIDATE_FULL_PACKET_SEALED'}
EXPECTED={'allOriginalProcessesClosed': True, 'closureError': None, 'error': None, 'exitCode': 0, 'lease': '/Users/m1/.local/state/mac-storage/leases/pinkha-next-numbered-root-255b921a-candidate-numbered-root-r1-launch.json', 'leaseSHA256': '8a8dcaa90c925b5689a9c300eb9aef98bacbf02cf44db7fa302b4625aad12cef', 'nativeResult': {'dependencyCount': 417, 'failedMethods': [], 'inputCount': 294, 'nativeAcceptance': True, 'ownedClosureVerified': True, 'passedMethods': ['testUnprovedContextsNeverSelectBoundedParagraphLayout', 'testUnprovedBodyProfilesAndSourceContextsRemainExcluded', 'testOriginalLongSingleDigitRootPreservesGeneratedPrefixAndLinks', 'testOriginalLongTwoDigitRootPreservesGeneratedPrefixAndLinks', 'testBoundedOriginalStyledFootnotesMatchOriginalGlyphsAndNativePainting', 'testOriginalLongStyledDescendantFootnoteExportsWithImageAndReciprocalLinks', 'testOriginalLongStyledTableInsideFootnoteExportsCanonicalRowsAndImages', 'testUnprovedFontAndDecorationContextsRemainExcluded', 'testBoundedGeneratedRootsMatchImmutableOriginalContextAndPainting', 'testUnprovedGeneratedRootPrefixesAndContinuationContextsRemainExcluded'], 'path': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/candidate-numbered-root-r1/result-controller.json', 'resolveExit': 0, 'sha256': '6739450a9f9961224da9fa8783de21ad80a7ee7b2f2ff14965d4fe60c95309aa', 'startedMethods': ['testUnprovedContextsNeverSelectBoundedParagraphLayout', 'testUnprovedBodyProfilesAndSourceContextsRemainExcluded', 'testOriginalLongSingleDigitRootPreservesGeneratedPrefixAndLinks', 'testOriginalLongTwoDigitRootPreservesGeneratedPrefixAndLinks', 'testBoundedOriginalStyledFootnotesMatchOriginalGlyphsAndNativePainting', 'testOriginalLongStyledDescendantFootnoteExportsWithImageAndReciprocalLinks', 'testOriginalLongStyledTableInsideFootnoteExportsCanonicalRowsAndImages', 'testUnprovedFontAndDecorationContextsRemainExcluded', 'testBoundedGeneratedRootsMatchImmutableOriginalContextAndPainting', 'testUnprovedGeneratedRootPrefixesAndContinuationContextsRemainExcluded'], 'testExit': 0}, 'receipt': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/candidate-numbered-root-r1-outer.json', 'receiptSHA256': 'a747f95c874e050c4aa0aa1adf66d351744e5675ca456c30c2aff9bed3683e1c', 'status': 'ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED'}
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
proof={'schema':'pinkha-candidate-numbered-root-exact-packet-transfer/1','status':'VERIFYING','at':now(),
 'pid':os.getpid(),'pgid':os.getpgrp(),'nativeInvocations':0,'sourceMutation':False,'cacheMutation':False,'bounds':{'seconds':120,'memoryBytes':LIMIT}}
code=125
try:
 previous=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/candidate-numbered-root-r1-full-custody-independent-closure.json')
 original=j(previous,'0b357f317fcf596ea39485acb1d76653a8b5fca444ae3a8aca88b051003b92cd')
 assert original['status']=='CANDIDATE_FULL_CUSTODY_AND_CLOSURE_VERIFIED' and original['allOwnObserverGroupsClosed']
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
