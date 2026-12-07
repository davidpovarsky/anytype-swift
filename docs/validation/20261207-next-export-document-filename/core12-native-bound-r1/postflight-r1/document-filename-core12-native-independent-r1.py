#!/usr/bin/env python3
"""UNBOUND original whole-PinkhaKit filename Core12 terminal observer; App2 and full export acceptance remain separate."""
import base64,collections,ctypes,datetime,fcntl,hashlib,json,os,pathlib,re,resource,selectors,signal,socket,stat,subprocess,sys,time,traceback,zlib
P=pathlib.Path;MIB=1024**2
sys.dont_write_bytecode=True
ROOT=P('/Users/m1/builds/pinkha-next-255b921a/color-cohort')
REPO=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/document-filename-core12')
BASE=REPO.parent;WORK=BASE/'document-filename-core12-r1'
BRANCH='codex/chatgpt-wave15-next-export-document-filename-core12-source-20261207'
OLD='0852e47bc5894c28f8281c649c5c26557c207762';NEW='83eac610282470663ef9ae493070ee4576f07d49'
DOCS='docs/validation/20261206-next-pdf-long-numbered-root-footnote/'
FIXTURE='Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFLongNumberedRootFootnoteTests.swift'
PUNCTUATION='Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFHebrewPunctuationTests.swift'
KIT=P('/Users/m1/builds/pinkha-next-pdf-bounded-paragraph-255b921a/original-package-cache/checkouts/TorahInspectorKit')
KIT_HEAD='fc4b0aca347e6ad9f9172231b3f06d0fba184fea'
OUT=BASE/'coordination/document-filename-core12-r1-independent-closure.json'
# This value must be populated from the actual, closed, hash-bound outer result.
# Template construction assigns no actual PID, exit code, native count or receipt hash.
EXPECTED={'allOriginalProcessesClosed': True, 'closureError': None, 'error': None, 'exitCode': 0, 'lease': '/Users/m1/.local/state/mac-storage/leases/pinkha-next-pdf-255b921a-document-filename-core12-r1-launch.json', 'leaseSHA256': '57c154d924c4606f576ebac27c64fee8d4841a0b24a6903288cda1c17ff160a5', 'nativeResult': {'dependencyCount': 417, 'failedMethods': [], 'inputCount': 300, 'nativeAcceptance': True, 'ownedClosureVerified': True, 'passedMethods': ['testBoundsASCIIByCompleteComponentBytesIncludingExtension', 'testBoundsMultibyteHebrewWithoutSplittingAScalar', 'testDoesNotSplitACombiningSequenceOrEmojiAtTheByteBoundary', 'testFallsBackWhenTheFirstCompleteGraphemeCannotFit', 'testKeepsLiteralPercentSequencesAndActualFormatExtension', 'testNamingIsDeterministicAndDoesNotMutateTheOriginalTitle', 'testPreservesDecomposedSequencesVariationSelectorsAndEmojiJoiners', 'testPreservesOrdinaryHebrewNiqqudEnglishAndMixedTitleBytes', 'testReplacesSeparatorsAndControlScalarsWithoutDecoding', 'testTrimsOnlyEdgesAndKeepsInternalWhitespace', 'testTruncationCannotProduceAnUnusableDotOnlyPrefix', 'testUsesOriginalFallbackForEmptyWhitespaceAndDotOnlyStems'], 'path': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/document-filename-core12-r1/result-controller.json', 'resolveExit': 0, 'sha256': '8d73537154610b4441a85af26391d91dde9f6e04b020c36963a7086a5736c586', 'startedMethods': ['testBoundsASCIIByCompleteComponentBytesIncludingExtension', 'testBoundsMultibyteHebrewWithoutSplittingAScalar', 'testDoesNotSplitACombiningSequenceOrEmojiAtTheByteBoundary', 'testFallsBackWhenTheFirstCompleteGraphemeCannotFit', 'testKeepsLiteralPercentSequencesAndActualFormatExtension', 'testNamingIsDeterministicAndDoesNotMutateTheOriginalTitle', 'testPreservesDecomposedSequencesVariationSelectorsAndEmojiJoiners', 'testPreservesOrdinaryHebrewNiqqudEnglishAndMixedTitleBytes', 'testReplacesSeparatorsAndControlScalarsWithoutDecoding', 'testTrimsOnlyEdgesAndKeepsInternalWhitespace', 'testTruncationCannotProduceAnUnusableDotOnlyPrefix', 'testUsesOriginalFallbackForEmptyWhitespaceAndDotOnlyStems'], 'testExit': 0}, 'receipt': '/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/document-filename-core12-r1-outer.json', 'receiptSHA256': 'a0630749f55ed292d8d657888f31d807c75954aba23e5e07192045453080ff46', 'status': 'ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED'}
# Future exact native-spec/wrapper hashes are bound only after actual source freeze and native closure.
CONTROL_BINDING={'specSHA256': '006fc8a81e93e8673701a17720173683c6c6bda73f5be437c81c1de0ce64b380', 'wrapperSHA256': '912ddd1fa37b41730cf3b4f92bc588b91bf16a5de6f13f50e7727cb4a37ca4ce'}
assert isinstance(EXPECTED,dict), 'UNBOUND: actual result and closure have not been observed; do not execute'
assert isinstance(CONTROL_BINDING,dict) and set(CONTROL_BINDING)=={'specSHA256','wrapperSHA256'}, 'UNBOUND: actual executed control hashes must be bound'
assert all(type(value) is str and re.fullmatch(r'[0-9a-f]{64}',value) for value in CONTROL_BINDING.values())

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

documents={};held=[]
proof={'schema':'pinkha-document-filename-core12-independent-native-closure/1','status':'VERIFYING','at':now(),
 'source':OLD,'phase':'document-filename-core12-r1','observerPID':os.getpid(),'observerPGID':os.getpgrp(),
 'nativeReplays':0,'cacheMutation':False,'gitMutation':False,'sourceMutation':False,
 'productAcceptance':'NOT_ASSERTED','baselineObservationOnly':False,'validationScope':'CORE_FILENAME_HELPER12_ONLY','app2Status':'NOT_RUN','adapterAndPayloadAcceptance':'NOT_ASSERTED','bounds':{'seconds':120,'memoryBytes':LIMIT},
 'copy804':'OPEN','color69':'OPEN','dynamicFirstNoteFullPDFAndApp':'NOT_ASSERTED'}
def retain(name,path,digest=None):
 raw=bytes_checked(path,digest);documents[name]=raw;return json.loads(raw)
try:
 # No-result/admission-only paths require their actual outcome-specific binding;
 # this terminal-result template never manufactures a result from an absent file.
 assert EXPECTED.get('nativeResult') is not None,'No terminal native result: preserve raw admission/outer evidence and review its actual closure path'
 assert EXPECTED['receipt']==str(BASE/'coordination/document-filename-core12-r1-outer.json')
 assert EXPECTED['lease']==str(P('/Users/m1/.local/state/mac-storage/leases')/'pinkha-next-pdf-255b921a-document-filename-core12-r1-launch.json')
 assert EXPECTED['nativeResult']['path']==str(WORK/'result-controller.json')
 native=retain('result-controller.json',WORK/'result-controller.json',EXPECTED['nativeResult']['sha256'])
 outer=retain('outer.json',P(EXPECTED['receipt']),EXPECTED['receiptSHA256'])
 assert outer['innerAdmission']['path']==str(BASE/'document-filename-core12-r1-admission.json')
 admit=retain('admission.json',P(outer['innerAdmission']['path']),outer['innerAdmission']['sha256'])
 spec=retain('spec.json',BASE/'document-filename-core12-r1-spec.json',CONTROL_BINDING['specSHA256'])
 assert spec['executionBinding']['status']=='BOUND_ACTUAL_SOURCE_AND_CURRENT_PEERS'
 assert spec['sourceFreeze']['independentClosureVerified'] is True
 assert spec['source']==OLD and spec['phase']==native['phase']=='document-filename-core12-r1'
 assert native['source']==outer['source']==OLD and outer['phase']==native['phase']
 assert native['controllerSHA256']==outer['controllerSHA256']=='e412e3fb156246cb4ce6aa555476d7b8432fd5ce9003ee4298a766d3ba28b4fc'
 assert outer['specSHA256']==CONTROL_BINDING['specSHA256']
 assert outer['wrapperSHA256']==CONTROL_BINDING['wrapperSHA256']
 assert native['expectedMethods']==spec['methods'] and len(spec['methods'])==12 and spec['classes']==['PinkhaDocumentExportFileNameTests']
 assert native['originalReferenceCaptureOnly'] is False and native['productAcceptance']=='NOT_ASSERTED'
 assert native['baselineObservationOnly'] is False and native['validationScope']=='CORE_FILENAME_HELPER12_ONLY'
 assert native['app2Status']=='NOT_RUN' and native['adapterAndPayloadAcceptance']=='NOT_ASSERTED'
 assert native['filenameHelperSHA256']==spec['filenameHelperSHA256']=='25eb6d1a9dbf99e17579dabcdcd96db9285978f3af4ef3a36a56b083f2c67fef'
 assert native['filenameFixtureSHA256']==spec['filenameFixtureSHA256']=='9c3ff37f85da400e4aff94315c76e1dfe5284d93bb32a9634ecf69ec83221af8'
 assert not any(spec[k] for k in ['captureOriginalBodyOracle','captureOriginalFootnoteOracle','captureOriginalNumberedRootOracle','captureOriginalStyledOracle'])
 assert native['writerSHA256']==spec['writerSHA256']=='b670d1d99478e73280ef4247380abc44255bed4ed35fe2af24ddb5ca7ed08ae1'
 assert native['fixtureSHA256']==spec['fixtureSHA256']=='68d2dfe689139678fb49cb97115206ffecea8fd24bb1567214aac93f64688abc'
 assert native['contextFixtureSHA256']==spec['contextFixtureSHA256']=='743682c59393dca9a0e0e58b1cc9a6fe62fb83b7bc9ec3c7955cb4c281a2ac2c'
 assert outer['status']==EXPECTED['status']=='ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED' and outer['allOriginalProcessesClosed'] is True
 assert outer['exitCode']==EXPECTED['exitCode'] and 0<=outer['exitCode']<=255
 assert admit['outcome']=='NATIVE_TERMINAL' and admit['nativeStarted'] is True
 assert 0<=native['controllerOutcomeExit']<=255 and native['controllerOutcomeExit']==admit['controllerExit']
 rawExit=0 if native['nativeAcceptance'] else (native['testExit'] or native['resolveExit'] or 1)
 assert native['rawOutcomeExit']==rawExit
 boundedExit=125 if native['cancellationSignal'] is not None or rawExit<0 else rawExit
 assert native['controllerOutcomeExit']==boundedExit
 wrapper=retain('wrapper-launch-result.json',P(outer['innerWrapperReceipt']['path']),outer['innerWrapperReceipt']['sha256'])
 assert outer['innerWrapperReceipt']['path']==str(BASE/'coordination/document-filename-core12-r1-launch-result.json')
 assert wrapper['controllerReturncode']==admit['controllerExit'] and wrapper['returncode']==outer['exitCode']
 assert wrapper['controllerSHA256']==native['controllerSHA256'] and wrapper['specSHA256']==outer['specSHA256']
 proof['nativeProcessObservations']=[observe(outer['supervisorPID'],outer['supervisorPGID']),observe(outer['wrapperPID'],outer['wrapperPID'])]
 co=outer['controllerObservation'];proof['nativeProcessObservations'].append(observe(co['numericPID'],co['numericPGID']))
 assert native['ownedClosureVerified'] is True and 1<=len(native['phases'])<=2
 for phase in native['phases']:
  assert phase['wait4ReapedExactOwnPID'] is True and phase['closure']=={'pid':'ESRCH','group':'ESRCH'} and phase['finalGroup']['pids']==[]
  assert phase['phase'] in ['resolve','native-test']
  assert fs(WORK/(phase['phase']+'.log'))==phase['logSHA256']
  proof['nativeProcessObservations'].append(observe(phase['pid'],phase['ownProcessGroup']))
 assert [p['phase'] for p in native['phases']]==(['resolve'] if native['testExit'] is None else ['resolve','native-test'])
 assert native['phases'][0]['exit']==native['resolveExit']
 if native['testExit'] is not None:assert native['phases'][1]['exit']==native['testExit']
 assert all(closed(x) for x in proof['nativeProcessObservations'])
 proof['finishedLeases']=[]
 assert outer['nativeLease']['path']==str(P('/Users/m1/.local/state/mac-storage/leases')/'pinkha-next-pdf-255b921a-document-filename-core12-r1.json')
 for name,path,digest,expectedExit in [('launch-lease.json',P(EXPECTED['lease']),EXPECTED['leaseSHA256'],outer['exitCode']),('native-lease.json',P(outer['nativeLease']['path']),outer['nativeLease']['sha256'],native['controllerOutcomeExit'])]:
  lease=retain(name,path,digest)
  assert lease['state']=='finished' and lease.get('closure_state')=='verified' and not lease.get('closure_pending',False) and lease['exit']==expectedExit
  assert lease['agent_id']=='agent-ebb7b5e133444fe2b05edab1e3730b6d' and lease['conversation_id']=='conv-255b921ab603498188a57fe1ea49dfdb'
  proof['finishedLeases'].append(record(path))
 storage=retain('storage-plan.json',WORK/'storage-plan.json')
 lockpaths=[BASE/'native-workspace.lock',P(native['cache']).parent/'original-package-cache.lock',P('/Users/m1/builds/pinkha-next-pdf-default-color-255b921a/native-workspace.lock'),P('/Users/m1/.local/state/mac-storage/locks')/storage['workspace_lock_key']]
 proof['fourLocks']=[]
 for path in lockpaths:
  s=path.lstat();assert stat.S_ISREG(s.st_mode) and not path.is_symlink() and s.st_uid==501
  handle=path.open('rb');fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB);held.append(handle)
  proof['fourLocks'].append({'path':str(path),'availableBeforeRead':True,'heldDuringRead':True})
 source=source_binding();references=reference_binding()
 assert native['inputsStable'] and native['inputCount']==len(source)==300 and native['gitStatusAfter']==''
 assert native['additionalInputsStable'] and native['additionalInputCount']==len(references)==71 and native['additionalInputs']==references
 proof['sourceGitBindings']=source;proof['sourceCount']=len(source)
 proof['originalReferenceGitBindings']=references;proof['referenceCount']=len(references);proof['referenceLogicalBytes']=239563156
 if native['resolveExit']==0:
  dependency=dependency_binding()
  assert native['dependencyStable'] and native['dependencyCount']==len(dependency)==417
  proof['dependencyGitBindings']=dependency;proof['dependencyCount']=len(dependency)
 else:
  assert native['testExit'] is None and native['dependencyCount']==0 and not native['dependencyStable']
  proof['dependencyBinding']='NOT_REACHED_AFTER_RESOLVE_FAILURE'
 proof['methods']=observed_methods(native)
 sourceOK=native['inputsStable'] and native['additionalInputsStable'] and native['dependencyStable'] and native['ownedClosureVerified'] and native['retainedPunctuationStable']
 derived=(native['cancellationSignal'] is None and native['testExit']==0 and proof['methods']['allTwelveMethodsPassed'] and sourceOK)
 assert native['nativeAcceptance'] is derived
 proof['actualComponentNativeAcceptance']=derived
 if native['startedMethods']:
  binary=retain('binary-manifest.json',WORK/'binary-manifest.json',native['binary']['manifestSHA256'])
  assert 0<len(binary)==native['binary']['members']
  assert native['binary']['regularFiles']==sum('sha256' in value for value in binary.values())
  assert native['binary']['executableMembers']==[name for name in binary if name.startswith('Contents/MacOS/')]
  assert P(native['binary']['original'])==P(spec['previous']['liveBinary'])
  assert P(native['binary']['sealed'])==WORK/'sealed-native-products/PinkhaKitTests.xctest'
  assert regular_map(P(native['binary']['original']))==regular_map(P(native['binary']['sealed']))==binary
  proof['currentLiveAndSealedBinaryMembers']=len(binary);proof['binary']=native['binary'];proof['binaryExecutionScope']='ACTUAL_STARTED_METHODS'
 else:
  assert native['binary'] is None
  proof['currentLiveAndSealedBinaryMembers']=None;proof['binaryExecutionScope']='NO_EXECUTED_CORE12_BUNDLE_ASSERTED'
 # All four prior bundles are sealed-only after this attempt; no prior
 # manifest is compared to this baseline build's current live output.
 proof['retainedHistoricalBundles']=[]
 for key in ['previous','retainedNumberedCandidate','retainedOriginalReference','retainedOriginalNumberedBaseline']:
  prior=spec[key];manifest=j(prior['manifest'],prior['manifestSHA256'])
  assert len(manifest)==38 and regular_map(P(prior['bundle']))==manifest
  j(prior['receipt'],prior['receiptSHA256'])
  proof['retainedHistoricalBundles'].append({'source':prior['source'],'sealedBundle':prior['bundle'],'manifestSHA256':prior['manifestSHA256'],'members':38,'comparisonScope':'SEALED_ONLY','actualMethods':prior['actualMethods'],'passedMethods':prior['passedMethods'],'failedMethods':prior['failedMethods'],'assertionFailures':prior['assertionFailures']})
 proof['retainedPunctuation']=retained_punctuation_binding(native)
 productSources={}
 assert len(spec['sourceProductFiles'])==4
 for name,expectedProduct in spec['sourceProductFiles'].items():
  safe_rel(name);data=regular_bytes(REPO/name,expectedProduct['sha256'],expectedProduct['bytes'])
  assert stat.S_IMODE((REPO/name).lstat().st_mode)==0o644
  assert git('rev-parse',OLD+':'+name).decode().strip()==blob(data)==expectedProduct['gitBlob']
  productSources[name]={'bytes':len(data),'sha256':h(data),'gitBlob':blob(data),'scope':'SOURCE_IDENTITY_ONLY_NO_APP_EXECUTION'}
 proof['productSourceBindings']=productSources
 artifacts=regular_map(WORK/'artifacts');assert artifacts==native['artifactFiles']
 proof['artifactFiles']=artifacts;proof['artifactCount']=len(artifacts);proof['artifactLogicalBytes']=sum(v.get('bytes',0) for v in artifacts.values())
 proof['nativeCaseSummaries']=native['nativeCaseSummaries'];proof['phases']=native['phases']
 proof['rawExitDomains']={k:native[k] for k in ['resolveExit','testExit','rawOutcomeExit','controllerOutcomeExit','cancellationSignal']}
 proof['currentSourceAndRootSnapshot']=snapshots()
 for name in ['inputs-before.json','inputs-after.json','additional-inputs-before.json','additional-inputs-after.json']:
  retain(name,WORK/name)
 if native['resolveExit']==0:
  for name in ['dependency-before.json','dependency-after.json']:retain(name,WORK/name)
 assert bytes_checked(WORK/'result-controller.json')==documents['result-controller.json'] and bytes_checked(P(EXPECTED['receipt']))==documents['outer.json']
 proof['status']='ACTUAL_CORE12_RESULT_AND_INDEPENDENT_CLOSURE_VERIFIED'
except BaseException as error:
 proof.update(status='CORE12_CLOSURE_DIAGNOSTIC_ERROR',error=repr(error),traceback=traceback.format_exc())
finally:
 for handle in reversed(held):fcntl.flock(handle,fcntl.LOCK_UN);handle.close()
 proof['locksReleasedAfterRead']=True
 signal.setitimer(signal.ITIMER_REAL,0)
 proof['observerChildren']=list(RETIRED.values());proof['observerActivePIDs']=list(ACTIVE)
 proof['freshObserverChildren']=[observe(row['pid'],row['pgid']) for row in RETIRED.values()]
 proof['allOwnObserverGroupsClosed']=not ACTIVE and all(closed(x) for x in proof['freshObserverChildren']) and all(row['retired'] and row['wait4ReapedExactOwnPID'] and row['groupObservationAfterRetirement']==[] for row in RETIRED.values())
 if not proof['allOwnObserverGroupsClosed']:proof['status']='CORE12_OBSERVER_CLOSURE_PENDING'
 proof.update(finished=now(),kernelSelfPeak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,kernelChildPeak=CHILD_MAX_RSS)
 if proof['kernelSelfPeak']+proof['kernelChildPeak']>LIMIT:proof['status']='CORE12_OBSERVER_MEMORY_BOUND_FAILED'
 data=(json.dumps(proof,indent=2,sort_keys=True)+'\n').encode()
 with OUT.open('xb') as q:q.write(data)
 assert OUT.read_bytes()==data
 documents['independent-closure.json']=data
 rows={name:{'bytes':len(b),'sha256':h(b),'base64':base64.b64encode(b).decode()} for name,b in documents.items()}
 bundle=json.dumps(rows,sort_keys=True).encode();assert len(bundle)<=8*MIB
 print(json.dumps({'status':proof['status'],'nativeReplays':0,'proofPath':str(OUT),'proofBytes':len(data),'proofSHA256':h(data),'bundleBytes':len(bundle),'bundleSHA256':h(bundle),'bundleZ':base64.b64encode(zlib.compress(bundle,9)).decode(),'artifactCount':proof.get('artifactCount'),'artifactLogicalBytes':proof.get('artifactLogicalBytes'),'observerPID':os.getpid(),'observerPGID':os.getpgrp()}),flush=True)
sys.exit(0 if proof['status']=='ACTUAL_CORE12_RESULT_AND_INDEPENDENT_CLOSURE_VERIFIED' else 125)
