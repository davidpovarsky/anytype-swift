#!/usr/bin/env python3
"""Observe actual source-copy closure, raw custody and unchanged original inputs; no native/cache mutation."""
import base64,ctypes,datetime,fcntl,hashlib,json,os,pathlib,re,resource,selectors,signal,socket,stat,subprocess,sys,time,traceback,zlib
P=pathlib.Path;MIB=1024**2
sys.dont_write_bytecode=True
ROOT=P('/Users/m1/builds/pinkha-next-255b921a/color-cohort')
REPO=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/document-filename-core12')
BASE=REPO.parent
BRANCH='codex/chatgpt-wave15-next-export-document-filename-core12-source-20261207'
OLD='0852e47bc5894c28f8281c649c5c26557c207762'
NEW='83eac610282470663ef9ae493070ee4576f07d49'
DOCS='docs/validation/20261206-next-pdf-long-numbered-root-footnote/'
FIXTURE='Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFLongNumberedRootFootnoteTests.swift'
SOURCE=BASE/'coordination/document-filename-core12-launch-copy-r1.json'
OUT=BASE/'coordination/document-filename-core12-launch-copy-r1-independent-closure.json'
LEASE=P('/Users/m1/.local/state/mac-storage/leases/pinkha-next-numbered-root-255b921a-document-filename-core12-launch-copy-r1.json')
EXPECTED={'active': 0, 'allOwnChildGroupsClosed': True, 'bytes': 1852907, 'copiedFiles': [{'bytes': 32500, 'path': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/document-filename-core12-launch-copy-r1.py', 'sha256': '58dfe4cb6686512095d95ce136d76cc3d71d33b9342a0a01f2a5ce8bd1574e82'}, {'bytes': 50939, 'path': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/document-filename-core12-controller-r1.py', 'sha256': 'e412e3fb156246cb4ce6aa555476d7b8432fd5ce9003ee4298a766d3ba28b4fc'}, {'bytes': 76089, 'path': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/document-filename-core12-r1-spec.json', 'sha256': '006fc8a81e93e8673701a17720173683c6c6bda73f5be437c81c1de0ce64b380'}, {'bytes': 8432, 'path': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/run-document-filename-core12-r1.py', 'sha256': '912ddd1fa37b41730cf3b4f92bc588b91bf16a5de6f13f50e7727cb4a37ca4ce'}, {'bytes': 12656, 'path': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/document-filename-core12-r1-remote.py', 'sha256': 'cc0f7a643e1cd2e14bfd753838804a89810569dcbe4d0950cad364c3bfdbd205'}], 'error': None, 'freeDisk': 64648003584, 'nativeExecuted': False, 'receipt': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/document-filename-core12-launch-copy-r1.json', 'requiredDisk': 11844714496, 'retired': 42, 'sha256': 'b2ab20614dbaa2af89107ab82433607cb1698aeca5d1005954dfb68de9408bfb', 'sourceControllerPGID': 43007, 'sourceControllerPID': 43007, 'status': 'SOURCE_ONLY_STAGED_VERIFIED'}
assert isinstance(EXPECTED,dict),'UNBOUND actual source-copy result; no observer action authorized'
assert socket.gethostname()=='109bcd84-6a7a-475f-9c53-0cf427912d04' and os.getuid()==os.geteuid()==501
assert not os.path.lexists(OUT)
START=time.monotonic();DEADLINE=START+60;LIMIT=256*MIB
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
signal.setitimer(signal.ITIMER_REAL,60)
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
    assert len(source)==300
    expected={FIXTURE:'68d2dfe689139678fb49cb97115206ffecea8fd24bb1567214aac93f64688abc',
      'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift':'b670d1d99478e73280ef4247380abc44255bed4ed35fe2af24ddb5ca7ed08ae1',
      'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFLegacyStructure.swift':'ba33efc5b61977fbfd9bde9fc615a7d0e959cc4d39420de882a5892b5f19eb68',
      'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFNumberedRootContextTests.swift':'743682c59393dca9a0e0e58b1cc9a6fe62fb83b7bc9ec3c7955cb4c281a2ac2c',
      'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportFileName.swift':'25eb6d1a9dbf99e17579dabcdcd96db9285978f3af4ef3a36a56b083f2c67fef',
      'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDocumentExportFileNameTests.swift':'9c3ff37f85da400e4aff94315c76e1dfe5284d93bb32a9634ecf69ec83221af8'}
    for n,d in expected.items():assert source[n]['sha256']==d
    # Source-copy checks immutable input bytes only. It never opens native
    # cache output; actual live+sealed38 members stay mandatory in native preflight.
    freeze=spec['sourceFreezeFile'];regular_bytes(freeze['path'],freeze['sha256'],freeze['bytes'])
    assert json.loads(P(freeze['path']).read_text())==spec['sourceFreeze']
    freezeInputs={}
    for entry in spec['sourceFreeze']['files']:
        data=regular_bytes(entry['path'],entry['sha256'],entry['bytes'])
        freezeInputs[entry['path']]={'bytes':len(data),'sha256':h(data)}
    assert len(freezeInputs)==6
    frozenSource=json.loads(regular_bytes(spec['sourceFreeze']['receipt'],spec['frozenSourceReceiptSHA256']))
    assert frozenSource['status']=='SOURCE_FROZEN_PUBLISHED_COMMIT' and frozenSource['newSource']==OLD and frozenSource['sourceCount']==300
    assert frozenSource['expectedRoot']==NEW and frozenSource['sourceManifest']==source
    assert frozenSource['parents']==['c4e644ee051470ceaecaa54d88cac51769b54ab5']
    assert frozenSource['rootBefore']==frozenSource['rootAfter'] and frozenSource['punctuationBefore']==frozenSource['punctuationAfter']
    assert frozenSource['publicRefMutation'] is False and frozenSource['oldNativeCacheNotAccessed'] is True
    assert len(spec['sourceProductFiles'])==4
    ownProductFiles={}
    for name,row in spec['sourceProductFiles'].items():
        safe_rel(name);data=regular_bytes(REPO/name,row['sha256'],row['bytes'])
        assert blob(data)==row['gitBlob']==git('rev-parse',OLD+':'+name).decode().strip()
        ownProductFiles[name]={'bytes':len(data),'sha256':h(data),'gitBlob':row['gitBlob']}
    punctuationRepo=BASE/'hebrew-punctuation-baseline';punctuationPhase=BASE/'hebrew-punctuation-baseline-r1'
    punctuationHead='546644d4984b371a4fe528d1060e59468e67bf81';expectedPunctuation=frozenSource['punctuationBefore']
    assert git('rev-parse','HEAD',where=punctuationRepo).decode().strip()==punctuationHead
    punctuationStatus=git('status','--porcelain=v1','-z','--untracked-files=all',where=punctuationRepo);assert punctuationStatus==b''
    punctuation={}
    for row in git('ls-tree','-rz',punctuationHead,'--','Modules/PinkhaKit',where=punctuationRepo).split(b'\0'):
        if not row:continue
        metadata,name=row.split(b'\t',1);mode,typ,oid=metadata.split();n=name.decode();safe_rel(n)
        assert typ==b'blob' and mode in [b'100644',b'100755'] and n not in punctuation
        data=regular_bytes(punctuationRepo/n);assert blob(data)==oid.decode()
        punctuation[n]={'bytes':len(data),'sha256':h(data),'gitBlob':oid.decode()}
    assert len(punctuation)==297 and punctuation==expectedPunctuation['package']
    assert set(punctuation)==set(x.decode() for x in git('ls-files','-z','--','Modules/PinkhaKit',where=punctuationRepo).split(b'\0') if x)
    punctuationInputs=regular_bytes(punctuationPhase/'inputs-after.json','1efebb138a4491baf147d6c49bce7b74d95b3c4cf5d01859e70f0002d5c2e0b4')
    assert json.loads(punctuationInputs)=={n:{k:v[k] for k in ('bytes','sha256')} for n,v in punctuation.items()}
    punctuationResultBytes=regular_bytes(punctuationPhase/'result-controller.json','f3b5c9507fcb3758751d7939e2dbab53cc83bf3303f78da6c29c54346c165000')
    punctuationResult=json.loads(punctuationResultBytes)
    assert punctuationResult['source']==punctuationHead and punctuationResult['inputCount']==297 and punctuationResult['dependencyCount']==417
    assert punctuationResult['nativeAcceptance'] is False and punctuationResult['nativeCaseSummaries']==[['2','20','0'],['2','20','0'],['2','20','0']]
    assert punctuationResult['ownedClosureVerified'] and punctuationResult['inputsStable'] and punctuationResult['dependencyStable']
    assert len(punctuationResult['artifactFiles'])==82 and punctuationResult['binary']['members']==38
    punctuationManifest=regular_bytes(punctuationPhase/'binary-manifest.json','33ffdaa18d009b2d57c8e3e8460a7176c579e7fb09376c90e2fd9a3c544eb722')
    assert len(json.loads(punctuationManifest))==38 and expectedPunctuation['nativeCacheMembersRead'] is False
    punctuationName='Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFHebrewPunctuationTests.swift'
    assert punctuation[punctuationName]['sha256']=='d7d13b7119bbca8bfb89dd140fb9b2a30f8055fdd35eaf2e4ee6f1bb50280c21' and punctuationName not in source
    for name,digest in frozenSource['exactProtectedHashes'].items():assert source[name]['sha256']==punctuation[name]['sha256']==digest
    punctuationRefs=git('for-each-ref','--format=%(refname) %(objectname)',where=punctuationRepo).decode()
    punctuationIndex=P(git('rev-parse','--path-format=absolute','--git-path','index',where=punctuationRepo).decode().strip())
    punctuationConfig=P(git('rev-parse','--path-format=absolute','--git-common-dir',where=punctuationRepo).decode().strip())/'config'
    assert punctuationRefs==expectedPunctuation['refs'] and fs(punctuationIndex)==expectedPunctuation['indexSHA256'] and fs(punctuationConfig)==expectedPunctuation['configSHA256']
    punctuationSnapshot={'source':punctuationHead,'sourceCount':297,'package':punctuation,'refs':punctuationRefs,'indexSHA256':fs(punctuationIndex),'configSHA256':fs(punctuationConfig),'nativeResultSHA256':h(punctuationResultBytes),'nativeManifestSHA256':h(punctuationManifest),'current38Scope':'MANIFEST_ONLY_NO_CACHE_MEMBER_READ','actualRedMethods':2,'actualAssertions':20,'artifactFilesRead':False}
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
    current=BASE/'candidate-numbered-root-r1/binary-manifest.json'
    assert fs(current)=='45b39395d0238442a9801a8de319f0a2af133e62a1ceb1046c89835589a3cbf9'
    return {'rootHead':rootHead,'rootStatusBase64':base64.b64encode(rootStatus).decode(),'rootRefsBase64':base64.b64encode(ref).decode(),'rootPins':pins,
            'ownHead':ownHead,'ownStatusBase64':base64.b64encode(ownStatus).decode(),'source':source,'sourceCount':len(source),'prior38ManifestSHA256':fs(prior),'retainedRed38ManifestSHA256':fs(redManifest),'originalReferences':refs,'referenceCount':len(refs),'sourceFreezeSHA256':fs(freeze['path']),'sourceFreezeInputs':freezeInputs,'currentCandidate38ManifestSHA256':fs(current),'protectedPunctuationSnapshot':punctuationSnapshot,'ownProductFiles':ownProductFiles}

def observe(pid,pgid):
 assert type(pid) is int and type(pgid) is int and pid>1 and pgid>1
 q={'numericPID':pid,'numericPGID':pgid}
 for key,fn,value in [('pidProbe',os.kill,pid),('groupProbe',os.killpg,pgid)]:
  try:fn(value,0);q[key]='PRESENT'
  except ProcessLookupError:q[key]='ESRCH'
  except PermissionError:q[key]='EPERM'
 q['groupMembers']=group(pgid)
 return q
def is_closed(q):return q['pidProbe']==q['groupProbe']=='ESRCH' and q['groupMembers']==[]
def record(path,cap=8*MIB):
 p=P(path);s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_uid==501 and s.st_size<=cap
 return {'path':str(p),'bytes':s.st_size,'sha256':fs(p)}
proof={'schema':'pinkha-document-filename-core12-launch-copy-independent-closure/1','status':'VERIFYING','at':now(),
 'sourceControllerPID':EXPECTED['sourceControllerPID'],'sourceControllerPGID':EXPECTED['sourceControllerPGID'],
 'nativeInvocations':0,'resolverInvocations':0,'cacheAccess':False,'gitMutation':False,'refMutation':False,
 'bounds':{'seconds':60,'memoryBytes':LIMIT},'allOtherOwnerAndUIObligationsUnchanged':True,
 'sourceBudget':{'diskBytes':160*MIB,'memoryBytes':256*MIB}}
raw=b'';lease_raw=b'';r={}
try:
 raw=regular_bytes(SOURCE,EXPECTED['sha256'],EXPECTED['bytes']);r=json.loads(raw)
 assert r['status']=='SOURCE_ONLY_STAGED_VERIFIED' and r['mutationStarted'] is True
 assert r['nativeSource']==OLD and r['expectedRoot']==NEW and r['controllerSourceSHA256']=='58dfe4cb6686512095d95ce136d76cc3d71d33b9342a0a01f2a5ce8bd1574e82'
 assert r['sourceControllerPID']==EXPECTED['sourceControllerPID'] and r['sourceControllerPGID']==EXPECTED['sourceControllerPGID']
 assert r['ownActiveCount']==0 and len(r['ownRetired'])==EXPECTED['retired'] and r['allOwnChildGroupsClosed'] is True
 assert all(r[k] is False for k in ['nativeExecuted','cacheMutation','gitMutation','refMutation'])
 assert r['allSource300Unchanged'] is True and r['protectedPunctuation297Unchanged'] is True and r['root19StatusAndRefsAndPinsUnchanged'] is True
 assert r['before']==r['after'] and r['after']['sourceCount']==300 and r['after']['protectedPunctuationSnapshot']['sourceCount']==297
 proof['sourceReceipt']=record(SOURCE)
 proof['sourceCopyChildren']=[observe(row['pid'],row['pgid']) for row in r['ownRetired'].values()]
 assert all(row['retired'] is True and row['wait4ReapedExactOwnPID'] is True and row['groupObservationAfterRetirement']==[] for row in r['ownRetired'].values())
 proof['sourceCopyController']=observe(r['sourceControllerPID'],r['sourceControllerPGID'])
 assert all(is_closed(q) for q in proof['sourceCopyChildren']) and is_closed(proof['sourceCopyController'])
 assert r['sourceLease']['path']==str(LEASE) and r['sourceLease']['state']=='finished'
 lease_raw=regular_bytes(LEASE,r['sourceLease']['sha256']);lease=json.loads(lease_raw)
 assert lease['state']=='finished' and lease['closure_pending'] is False and lease['closure_state']=='verified'
 assert lease['outcome']=='SOURCE_ONLY_STAGED_VERIFIED' and lease['nativeInvocations']==0 and lease['source_head']==OLD
 assert lease['pid']==r['sourceControllerPID'] and lease['workspace']==str(BASE/'coordination')
 assert lease['agent_id']=='agent-ebb7b5e133444fe2b05edab1e3730b6d' and lease['conversation_id']=='conv-255b921ab603498188a57fe1ea49dfdb'
 proof['sourceLease']=record(LEASE)
 assert r['copiedFiles']==EXPECTED['copiedFiles'] and len(r['copiedFiles'])==5
 for row in r['copiedFiles']:regular_bytes(row['path'],row['sha256'],row['bytes'])
 proof['copiedFiles']=r['copiedFiles']
 helperExpected={'canonical-phase-accounting-r2.py':('77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6',6408),'canonical-phase-proof-inputs/root-cold-r4-receipt.json':('5e74175d5a92828b1b988b3cc2b7d06807564d0d457ab43d10fc930c434a6415',11508),'canonical-phase-proof-inputs/legacy-primary.json':('e7bf5b30044e114eae4efb441f86daa0adecd12a3ee721030c661b9f405e4448',29808),'canonical-phase-proof-inputs/legacy-native03-current-closure.json':('736b12c745016f95dfab3ec91c0d23b5861fd6a53a745a2a668fbf5db3e7ed02',7494)}
 assert r['existingCanonicalHelperHashes']=={name:v[0] for name,v in helperExpected.items()}
 for name,(digest,size) in helperExpected.items():regular_bytes(BASE/'coordination'/name,digest,size)
 for n in ['document-filename-core12-r1','document-filename-core12-r1-admission.json']:assert not os.path.lexists(BASE/n),n
 freeze=BASE/'coordination/document-filename-core12-source-freeze-r1.json'
 regular_bytes(freeze,'cfa066c4902a8d67cc19fca5269aab0684479c6331e7dfea6772b05e9de3b8e6',2463)
 proof['sourceFreeze']=record(freeze)
 lock=BASE/'coordination/document-filename-core12-source-mutation.lock'
 assert lock.is_file() and not lock.is_symlink()
 with lock.open('rb') as f:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);fcntl.flock(f,fcntl.LOCK_UN)
 proof['existingSourceMutationLockAvailable']=True
 spec=json.loads(regular_bytes(BASE/'document-filename-core12-r1-spec.json','006fc8a81e93e8673701a17720173683c6c6bda73f5be437c81c1de0ce64b380',76089))
 current=snapshots();assert current==r['after']
 assert current['referenceCount']==71 and sum(x['bytes'] for x in current['originalReferences'].values())==239563156
 proof['currentReferenceInputs']=current['originalReferences']
 proof['retainedRed38ManifestSHA256']=current['retainedRed38ManifestSHA256']
 proof['snapshotSHA256']=h(json.dumps(current,sort_keys=True).encode())
 proof['actualCurrentFileNameSourceCount']=current['sourceCount']
 proof['protectedPunctuationSnapshot']=current['protectedPunctuationSnapshot']
 proof['ownProductFiles']=current['ownProductFiles']
 proof['rootStatusRefsPinsAndAllOriginalsExact']=True
 proof['prior38ManifestSHA256']=current['prior38ManifestSHA256']
 proof['currentCandidate38ManifestSHA256']=current['currentCandidate38ManifestSHA256']
 proof['sourceFreezeInputs']=current['sourceFreezeInputs']
 proof['prior38Scope']='Four manifest bindings only in source-copy phase; native preflight must verify actual punctuation546644 live and sealed38 plus all three dd372,043,277 sealed38 bundles before any cache reuse. Punctuation remains actual2FAIL20; FileNameCore12/App2 remain NOT_RUN.'
 rootProof=ROOT/'evidence/bounded-context-root-verification-20261206.json'
 assert fs(rootProof)=='630407dd2075290f0aecb272c4c5493f85c65b40e90912feb71428bc8ec03a94'
 proof['protectedRootEvidence']=record(rootProof)
 assert regular_bytes(SOURCE)==raw and regular_bytes(LEASE)==lease_raw
 proof['status']='SOURCE_COPY_AND_INDEPENDENT_CLOSURE_VERIFIED'
except BaseException as error:
 proof.update(status='SOURCE_COPY_CLOSURE_DIAGNOSTIC_ERROR',error=repr(error),traceback=traceback.format_exc())
finally:
 signal.setitimer(signal.ITIMER_REAL,0)
 proof['observerChildren']=list(RETIRED.values());proof['observerActivePIDs']=list(ACTIVE)
 proof['freshObserverChildren']=[observe(row['pid'],row['pgid']) for row in RETIRED.values()]
 proof['allOwnObserverGroupsClosed']=not ACTIVE and all(is_closed(q) for q in proof['freshObserverChildren']) and all(row['retired'] and row['wait4ReapedExactOwnPID'] and not row['groupObservationAfterRetirement'] for row in RETIRED.values())
 if not proof['allOwnObserverGroupsClosed']:proof['status']='SOURCE_COPY_OBSERVER_CLOSURE_PENDING'
 proof.update(finished=now(),kernelSelfPeak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,kernelChildPeak=CHILD_MAX_RSS)
 if proof['kernelSelfPeak']+proof['kernelChildPeak']>LIMIT:proof['status']='SOURCE_COPY_OBSERVER_MEMORY_BOUND_FAILED'
 data=(json.dumps(proof,indent=2,sort_keys=True)+'\n').encode()
 with OUT.open('xb') as f:f.write(data)
 assert OUT.read_bytes()==data
print(json.dumps({'status':proof['status'],'nativeInvocations':0,'proofPath':str(OUT),'proofBytes':len(data),'proofSHA256':h(data),'proofZ':base64.b64encode(zlib.compress(data,9)).decode(),'rawReceiptZ':base64.b64encode(zlib.compress(raw,9)).decode(),'sourceLeaseZ':base64.b64encode(zlib.compress(lease_raw,9)).decode()}))
sys.exit(0 if proof['status']=='SOURCE_COPY_AND_INDEPENDENT_CLOSURE_VERIFIED' else 125)
