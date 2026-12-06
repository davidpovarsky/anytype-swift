#!/usr/bin/env python3
"""Independent Root read-only VideoPreview packet verification; source-only handoff.

Root owns execution and acceptance. Derived only for process/lifecycle mechanics
from reviewed PDF Root R3 SHA787c33cc. No native replay, fetch, checkout, merge,
cache mutation, foreign signal, or whole-archive/materialized binary buffer.
"""
import base64,collections,ctypes,datetime,errno,fcntl,gc,hashlib,io,json,math,os,pathlib,re,resource,selectors,signal,socket,stat,subprocess,sys,tarfile,time,zlib
P=pathlib.Path
ROOT_HEAD='144d1816a51dbe0bf69dda606e175b1fd51f2b11'
NATIVE='abac1221258435fa0fb4656cf1e4130a691b306a'
LEAF='1e60bdbd2b8ef5c66ebef840943a158644907a46'
CACHE_REV='24e47109e31b2031cb26e25cc1b81b607496066c'
BASE=P('/Users/m1/builds/pinkha-next-video-preview-255b921a')
ROOT=P('/Users/m1/builds/pinkha-next-255b921a/color-cohort')
REPO=BASE/'source'
CACHE=P('/Users/m1/caches/managed/sources/bc7978b22d680f813bc95a08/checkouts/Cache')
INPUT_ROOT=P('/Users/m1/builds/pinkha-next-pdf-footnote-reservation-255b921a/coordination/video-root-verifier-inputs-r1')
INPUT=INPUT_ROOT/'root-verifier-inputs.json'
PUBLIC=INPUT_ROOT/'root-independent-public-readback-r1.json'
OUT=BASE/'evidence/root-complete-verification-r1.json'
DOCS='docs/validation/20261206-next-video-preview-lifetime/'
assert len(sys.argv)==1
assert sys.platform=='darwin' and socket.gethostname()=='109bcd84-6a7a-475f-9c53-0cf427912d04' and os.getuid()==os.geteuid()==501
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
 assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss+CHILD_MAX_RSS<=LIMIT,"Root 256MiB memory bound"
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
def git(*args,where=REPO,data=b""):
 global CHILD_SAMPLE_PEAK,SERIAL
 budget()
 env={**os.environ,"GIT_OPTIONAL_LOCKS":"0","GIT_TERMINAL_PROMPT":"0","GIT_NO_LAZY_FETCH":"1"}
 argv=["git","-c","core.fsmonitor=false","-c","protocol.allow=never","-C",str(where),*args]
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

def snapshot_root():
 head=git("rev-parse","HEAD",where=ROOT).decode().strip();assert head==ROOT_HEAD
 status_bytes=git("status","--porcelain=v1","-z","--untracked-files=all",where=ROOT)
 refs=git("show-ref","--head",where=ROOT)
 tracked=git("ls-files","-z",where=ROOT).decode().split("\0")
 pins={}
 for name in tracked:
  if name and P(name).name in {"Package.resolved","Podfile.lock","Cartfile.resolved"}:
   p=ROOT/safe_rel(name);st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink()
   pins[name]={"bytes":st.st_size,"sha256":fs(p),"mode":stat.S_IMODE(st.st_mode)}
 protected={
  "Modules/AnytypeCore/Package.resolved":"2f954cde7171de1a6db214e26feda761e986ac0e07b39f9ec2809a99dc30cbfd",
  "Tools/OriginalQuickCaptureStorageValidation/Package.resolved":"2f954cde7171de1a6db214e26feda761e986ac0e07b39f9ec2809a99dc30cbfd"}
 for name,expected in protected.items():
  p=ROOT/safe_rel(name);st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink()
  row={"bytes":st.st_size,"sha256":fs(p),"mode":stat.S_IMODE(st.st_mode)}
  assert row["sha256"]==expected
  if name in pins:assert pins[name]==row
  pins[name]=row
 evidence_name="evidence/bounded-context-root-verification-20261206.json"
 evidence_path=ROOT/safe_rel(evidence_name);evidence_stat=evidence_path.lstat()
 assert stat.S_ISREG(evidence_stat.st_mode) and not evidence_path.is_symlink()
 protected_evidence={evidence_name:{"bytes":evidence_stat.st_size,"sha256":fs(evidence_path),"mode":stat.S_IMODE(evidence_stat.st_mode)}}
 assert protected_evidence[evidence_name]["sha256"]=="630407dd2075290f0aecb272c4c5493f85c65b40e90912feb71428bc8ec03a94"
 return {"head":head,"statusBase64":base64.b64encode(status_bytes).decode(),"statusSHA256":h(status_bytes),
  "statusEntries":status_bytes.count(b"\0"),"refsBase64":base64.b64encode(refs).decode(),"refsSHA256":h(refs),"pins":pins,"protectedEvidence":protected_evidence}

def regular(path,expected=None,cap=None):
 p=P(path);s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink(),str(p)
 if cap is not None:assert s.st_size<=cap,(str(p),s.st_size,cap)
 if expected is not None:assert fs(p)==expected,str(p)
 return p
def bound_json(path,expected,cap=2*1024**2):
 return json.loads(regular(path,expected,cap).read_bytes())
assert not OUT.exists() and not OUT.is_symlink()
S=bound_json(INPUT,'8c2bba28cd16d421ca82918f6bd3c90753abab565e6b043d0983f7667b33fb15')
assert INPUT.stat().st_size==16933 and S['schema']=='pinkha-video-root-verifier-inputs/1'
assert S['repository']=='davidpovarsky/anytype-swift' and S['qualifiedSource']==S['docsOnlyParent']==NATIVE
assert S['deliveryLeaf']=='RESOLVE_FROM_DOCS_ONLY_COMMIT_CONTAINING_THIS_SPEC'
assert S['owner']['agent_id']=='agent-3f0aa566e5f5467cb3a39b8f30884658'
assert S['owner']['conversation_id']=='conv-255b921ab603498188a57fe1ea49dfdb'
PUB=bound_json(PUBLIC,'18bb9b62e21cd6982c53e990fac570c9ce44dd4d12fdc88395a7f4fedaa40a5a')
assert PUBLIC.stat().st_size==154000 and PUB['schema']=='pinkha-root-independent-video-public-readback/1'
assert PUB['nativeRepositoryMutation'] is False
cmp=PUB['compare']
assert cmp['repository_full_name']==S['repository'] and cmp['base']==NATIVE and cmp['head']==LEAF
assert (cmp['ahead_by'],cmp['behind_by'],cmp['total_commits'],cmp['status'])==(1,0,1,'ahead')
assert cmp['base_commit']['sha']==cmp['merge_base_commit']['sha']==NATIVE and cmp['too_large'] in (None,False)
assert len(cmp['files'])==len(PUB['files'])==12
publicFiles={};publicRows={}
for f in PUB['files']:
 name=f['path'];safe_rel(name);assert name.startswith(DOCS) and name not in publicFiles
 assert f['encoding']=='utf-8'
 raw=f['content'].encode('utf-8');assert len(raw)==f['bytes'] and h(raw)==f['sha256'] and blob(raw)==f['gitBlob']
 publicFiles[name]=raw;publicRows[name]={k:f[k] for k in ('gitBlob','bytes','sha256')}
assert set(publicFiles)=={r['filename'] for r in cmp['files']} and all(r['status']=='added' for r in cmp['files'])
assert publicFiles[DOCS+'root-verifier-inputs.json']==INPUT.read_bytes()
HANDOFF=json.loads(publicFiles[DOCS+'qualified-handoff.json'])
PUBLIC_CUSTODY=json.loads(publicFiles[DOCS+'candidate-native-custody.json'])
PUBLIC_WITNESSES=json.loads(publicFiles[DOCS+'candidate-native-witnesses.json'])
PUBLIC_CASES=json.loads(publicFiles[DOCS+'candidate-case-mapping.json'])
assert HANDOFF['schema']=='pinkha-video-preview-qualified-handoff/1' and HANDOFF['qualifiedSource']==NATIVE
assert HANDOFF['baselineSource']==S['packets'][1]['source'] and HANDOFF['product']==S['product']
assert HANDOFF['fixture']==S['fixture']
assert HANDOFF['bounds']==S['limits'] and HANDOFF['cases']==S['cases']==PUBLIC_CASES['cases']
assert PUBLIC_CASES['baseline']==S['packets'][1]['source'] and PUBLIC_CASES['candidate']==NATIVE
# The public handoff deliberately augments the complete custody record with
# exactly five native-terminal bindings. Validate every key and every value.
candidateExtra={
 'nativeTerminalUTC':'2026-12-06T20:44:39.323150+00:00',
 'innerReceiptSHA256':S['closure']['candidateInnerReceipt'],
 'wrapperReceiptSHA256':S['closure']['candidateWrapperReceipt'],
 'nativeLeaseSHA256':S['closure']['nativeLease']['sha256'],
 'wrapperLeaseSHA256':S['closure']['wrapperLease']['sha256']}
assert not set(PUBLIC_CUSTODY)&set(candidateExtra)
assert HANDOFF['candidate']=={**PUBLIC_CUSTODY,**candidateExtra}
PUBLIC_SOURCE_HISTORY={
 'scope':'Exact public preserved metadata only; original raw source-stage receipts are not independently reopened by this reader.',
 'r6':json.loads(publicFiles[DOCS+'source-stage-r6-failure-summary.json']),
 'r7':json.loads(publicFiles[DOCS+'source-stage-r7-actual-summary.json'])}
assert PUBLIC_SOURCE_HISTORY['r7']==S['stageHistory']['r7']
assert PUBLIC_SOURCE_HISTORY['r6']['lease']['sha256']==S['stageHistory']['r6LeaseSHA256']
assert HANDOFF['compileOnlyHistory']['source']==S['packets'][0]['source'] and HANDOFF['compileOnlyHistory']['nativeMethods']==0 and HANDOFF['compileOnlyHistory']['nativeExit']==65
assert 'phaseMembers' not in HANDOFF['compileOnlyHistory']['archive']
assert S['packets'][0]['archive']=={**HANDOFF['compileOnlyHistory']['archive'],'phaseMembers':277}
# A one-commit ahead comparison is recorded as such. No absent local delivery
# object is fetched, and no undisclosed commit-parent metadata is invented.
del PUB
ROOT_BEFORE=snapshot_root()
assert ROOT_BEFORE['statusSHA256']=='3852ef91bbcba5f1bd20479010c7911185a6e10cac5f31082696dc3c819e79b3' and ROOT_BEFORE['statusEntries']==19
def repo_snapshot(where,head):
 actual=git('rev-parse','HEAD',where=where).decode().strip();assert actual==head,(str(where),actual)
 status_raw=git('status','--porcelain=v1','-z','--untracked-files=all',where=where);assert status_raw==b'',str(where)
 refs=git('show-ref','--head',where=where)
 return {'head':actual,'statusSHA256':h(status_raw),'refsSHA256':h(refs),'refsBase64':base64.b64encode(refs).decode()}
SOURCE_BEFORE=repo_snapshot(REPO,NATIVE);CACHE_BEFORE=repo_snapshot(CACHE,CACHE_REV)
def git_nodes(revision,where,names=None):
 args=['ls-tree','-r','-z',revision]
 if names is not None:args+=['--',*names]
 rows={}
 for raw in git(*args,where=where).split(b'\0'):
  if not raw:continue
  meta,name=raw.split(b'\t',1);mode,typ,oid=meta.decode().split();name=name.decode();safe_rel(name)
  assert name not in rows and typ=='blob' and mode in ('100644','100755'),(name,typ,mode)
  rows[name]={'gitMode':mode,'gitBlob':oid}
 return rows
def norm_node(row):
 typ=row['type'];assert typ in ('file','directory','symlink'),typ
 out={'type':typ,'mode':row['mode']}
 if typ=='file':out.update(bytes=row['bytes'],sha256=row['sha256'])
 elif typ=='symlink':out['target']=row['target']
 return out
def relative_nodes(rows,prefix):
 out={}
 for n,v in rows.items():
  if n==prefix:out['.']=norm_node(v)
  elif n.startswith(prefix+'/'):out[n[len(prefix)+1:]]=norm_node(v)
 return out
def manifest_nodes(rows,prefix,expected):
 assert relative_nodes(rows,prefix)=={n:norm_node(v) for n,v in expected.items()},prefix
def current_nodes(path):
 base=P(path);assert base.is_dir() and not base.is_symlink();out={}
 for p in [base,*sorted(base.rglob('*'))]:
  budget();name='.' if p==base else p.relative_to(base).as_posix();s=p.lstat();mode=stat.S_IMODE(s.st_mode)
  if stat.S_ISDIR(s.st_mode):v={'type':'directory','mode':mode}
  elif stat.S_ISREG(s.st_mode):v={'type':'file','mode':mode,'bytes':s.st_size,'sha256':fs(p)}
  elif stat.S_ISLNK(s.st_mode):v={'type':'symlink','mode':mode,'target':os.readlink(p)}
  else:raise AssertionError(('unsupported filesystem node',str(p)))
  out[name]=v
 return out
KEEP_PHASE={
 'receipt.json','actual-cases.json','xcresult-summary.stdout','xcresult-tests.stdout','native.stdout','native.stderr',
 'original-source-copy-manifest.json','source-inputs-before.json','source-inputs-after.json',
 'component-source-manifest.json','component-inputs-before.json','dependency-inputs-before.json','dependency-inputs-after.json',
 'native-products-manifest.json','xcresult-manifest.json','resolved-pin.json'}
KEEP_SOURCE={S['fixture']['path'],S['product']['path'],S['codeBindings']['controllerPath'],S['codeBindings']['generatorPath'],
 S['codeBindings']['planPath'],DOCS+'ComponentPackage.swift',S['fixtureInverses']['r1ToR2'],S['fixtureInverses']['r2ToCandidate'],
 S['fixtureInverses']['candidateToR2'],S['fixtureInverses']['retentionProof'],
 'Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved'}
def want(name):
 if name.startswith('phase/') and name[6:] in KEEP_PHASE:return True
 if name.startswith('phase/original-source/') and name[len('phase/original-source/'):] in KEEP_SOURCE:return True
 if name.startswith('phase/component-inputs/') and name.endswith(('Package.swift','Package.resolved','VideoPreviewStorage.swift','VideoPreviewStorageLifetimeTests.swift')):return True
 if name.startswith('metadata/'):
  relative=name[9:]
  if '/' not in relative and (relative.endswith('-launch.json') or relative.startswith('pinkha-next-video-preview-255b921a-') or relative in {'phase-manifest.json','failed-fixture-retention-limitation.json','retained-fixtures.json','attachment-reader-closure.json','candidate-retention-helper.diff','candidate-retention-helper.inverse.diff','candidate-retention-source-proof.json','launch-candidate-r1.py','seal-candidate-r1.py'}):return True
  if name in {'metadata/native-attachments/manifest.json','metadata/initial-failed-collector/native-attachments/manifest.json'}:return True
  if name.startswith('metadata/native-attachments/') and name.endswith('.txt'):return True
  if name.startswith('metadata/retained-fixtures/') and P(name).name in {'owner','failure.txt'}:return True
 return False
def scan_packet(packet):
 path=regular(packet['archive']['path'],packet['archive']['sha256']);assert path.stat().st_size==packet['archive']['bytes']
 external=bound_json(packet['archiveManifest']['path'],packet['archiveManifest']['sha256'])
 assert len(external)==packet['archive']['members']==packet['expected']['archiveMembers']
 rows={};kept={};retainedBytes=0
 with tarfile.open(path,'r|gz') as t:
  for m in t:
   budget();name=m.name;safe_rel(name);assert name not in rows and name in external,name
   assert name in ('phase','metadata') or name.startswith(('phase/','metadata/')),name
   v={'mode':m.mode}
   if m.isdir():assert m.size==0;v['type']='directory'
   elif m.issym():
    # The exact sealed packets contain no symlinks, but never dereference one.
    v.update(type='symlink',target=m.linkname);assert not P(m.linkname).is_absolute() and '..' not in P(m.linkname).parts
   else:
    assert m.isfile() and not m.islnk(),name
    expected=external[name];assert expected['type']=='file' and m.size==expected['bytes'],name
    keep=want(name);assert not keep or m.size<=2*1024**2,(name,'metadata retention bound')
    dig=hashlib.sha256();oid=hashlib.sha1(('blob '+str(m.size)+'\0').encode());parts=[];count=0
    with t.extractfile(m) as f:
     for b in iter(lambda:f.read(65536),b''):
      dig.update(b);oid.update(b);count+=len(b)
      if keep:parts.append(b)
      budget()
    assert count==m.size;v.update(type='file',bytes=count,sha256=dig.hexdigest(),gitBlob=oid.hexdigest())
    if keep:
     retainedBytes+=count;assert retainedBytes<=16*1024**2,'bounded retained metadata'
     kept[name]=b''.join(parts)
   assert norm_node(v)==norm_node(external[name]),name
   rows[name]=v
 assert set(rows)==set(external) and len(rows)==packet['archive']['members']
 assert sum(n=='phase' or n.startswith('phase/') for n in rows)==packet['expected']['phaseNodes']
 assert not any(v['type']=='symlink' for v in rows.values()),'all three frozen packet manifests have zero symlinks'
 return rows,kept
def j(kept,name):return read_json_bytes(kept[name])
def bind_source(rows,items,prefix,revision,where):
 tree=git_nodes(revision,where,list(items));assert set(tree)==set(items)
 for name,v in items.items():
  safe_rel(name);r=rows[prefix+name]
  assert v['type']=='file' and r['type']=='file'
  assert r['sha256']==v['sha256'] and r['bytes']==v['bytes'] and r['gitBlob']==v['gitBlob']==tree[name]['gitBlob'],name
  assert v['gitMode']==tree[name]['gitMode'],name
 return tree
def walk_tests(value):
 if isinstance(value,dict):
  if value.get('nodeType')=='Test Case':yield value
  for x in value.values():yield from walk_tests(x)
 elif isinstance(value,list):
  for x in value:yield from walk_tests(x)
def native_case_name(method):return 'VideoPreviewStorageLifetimeTests/'+method
METHODS=[x['method'] for x in S['cases']];assert len(METHODS)==len(set(METHODS))==10
def counts_for(packet):
 e=packet['expected'];return {'failedTests':e.get('failed',0),'passedTests':e.get('passed',0),'skippedTests':e.get('skipped',0),'totalTestCount':e['nativeMethods']}
def numeric_observation(pid,pgid):
 assert isinstance(pid,int) and pid>0 and isinstance(pgid,int) and pgid>0
 row={'numericPID':pid,'numericPGID':pgid,'observationOnly':True,'signalAuthority':False}
 for key,n,fn in [('pidProbe',pid,os.kill),('groupProbe',pgid,os.killpg)]:
  try:fn(n,0);row[key]='PRESENT_OR_REUSED'
  except ProcessLookupError:row[key]='ESRCH'
  except PermissionError:row[key]='EPERM'
 row['numericGroup']=group(pgid)
 return row
def check_closed_lease(raw,source,path):
 v=json.loads(raw)
 assert v['state']=='finished' and v['closure_pending'] is False and v['closure_state']=='verified',path
 assert v['agent_id']==S['owner']['agent_id'] and v['conversation_id']==S['owner']['conversation_id'] and v['source_head']==source
 assert regular(path).read_bytes()==raw,path
 return {'path':path,'bytes':len(raw),'sha256':h(raw),'pid':v['pid'],'state':v['state'],'closure_state':v['closure_state'],'ownerAndUIObligationsReleased':False}
def exact_patch(original,patch):
 src=original.decode().splitlines(keepends=True);lines=patch.decode().splitlines(keepends=True)
 assert len(lines)>=3 and lines[0].startswith('--- ') and lines[1].startswith('+++ ')
 out=[];cursor=0;i=2;hunks=0
 while i<len(lines):
  m=re.fullmatch(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\n]*\n',lines[i]);assert m,lines[i]
  start=int(m.group(1))-1;oldCount=int(m.group(2) or 1);newCount=int(m.group(4) or 1)
  assert cursor<=start<=len(src);out.extend(src[cursor:start]);cursor=start;i+=1;oldSeen=newSeen=0;hunks+=1
  while i<len(lines) and not lines[i].startswith('@@ '):
   line=lines[i];assert line[:1] in (' ','+','-'),line
   if line[0] in ' -':assert cursor<len(src) and src[cursor]==line[1:],(cursor,line);cursor+=1;oldSeen+=1
   if line[0] in ' +':out.append(line[1:]);newSeen+=1
   i+=1
  assert (oldSeen,newSeen)==(oldCount,newCount)
 assert hunks==2
 out.extend(src[cursor:]);return ''.join(out).encode()
def test_bodies(raw):
 text=raw.decode();out={}
 for m in re.finditer(r'^    func (test\w+)\([^\n]*\{\n',text,re.M):
  end=text.find('\n    }\n',m.end());assert end>=0
  name=m.group(1)+'()';assert name not in out;out[name]=text[m.start():end+7].encode()
 assert set(out)==set(METHODS);return out
proof={'schema':'pinkha-root-video-complete-verification/1','started':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'sourceOnlyAuthorshipDoesNotClaimRootExecution':True,'nativeReplay':False,'fetchCheckoutMerge':False,'cacheMutation':False,
 'rootExpected':ROOT_HEAD,'qualifiedSource':NATIVE,'deliveryLeaf':LEAF,'inputSHA256':fs(INPUT),'publicReadbackSHA256':fs(PUBLIC),
 'independentPublicRecords':publicRows,'publicCompare':cmp,'sourceStageHistory':PUBLIC_SOURCE_HISTORY,'phases':{},'limits':S['limits']}
fixtures={};candidateLocks=[];candidateSource=None;candidateDep=None;candidateRows=None;candidateKept=None
for packet in S['packets']:
 budget();phase=packet['id'];e=packet['expected'];rows,kept=scan_packet(packet)
 seal=bound_json(packet['sealReceipt']['path'],packet['sealReceipt']['sha256'])
 manifest_nodes(rows,'phase',j(kept,'metadata/phase-manifest.json'))
 assert seal['source']==packet['source'] and seal['archive']==packet['archive'] and seal['manifestSHA256']==packet['archiveManifest']['sha256']
 assert seal['testsRun']==e['nativeMethods'] and seal['nativeExit']==e['nativeExit']
 assert seal['sourceInputs']==e['source'] and seal['dependencyInputs']==e['dependency']
 assert seal['sourceUnchanged'] is True and seal['noCacheMutation'] is True
 raw=j(kept,'phase/receipt.json');summary=j(kept,'phase/xcresult-summary.stdout');tree=j(kept,'phase/xcresult-tests.stdout')
 assert raw['schema']=='pinkha-original-video-preview-native/1' and raw['attempt']==phase and raw['source_sha']==packet['source']
 assert raw['agent_id']==S['owner']['agent_id'] and raw['conversation_id']==S['owner']['conversation_id'] and raw['run']==S['owner']['run']
 assert raw['controller_sha256']==S['codeBindings']['controllerSHA256']
 assert raw['tests_run']==e['nativeMethods'] and raw['native_exit_code']==raw['controller_exit_code']==e['nativeExit'] and raw['resolve_exit_code']==0
 assert raw['actual_counts']==counts_for(packet)
 if e['nativeMethods']==0:assert 'actualCounts' not in seal  # Original compile-only seal omits this field.
 else:assert seal['actualCounts']==counts_for(packet)
 for key in ('source_stable','component_stable','dependencies_stable','custody_sealed','cache_reuse_safe','all_owned_processes_closed'):assert raw[key] is True,key
 assert raw['source_input_count']==e['source'] and raw['dependency_input_count']==e['dependency']
 assert {k:summary[k] for k in counts_for(packet)}==counts_for(packet)
 assert raw['expected_case_names']==[native_case_name(n) for n in METHODS]
 nodes=list(walk_tests(tree));log=kept['phase/native.stdout'].decode('utf-8')
 started=re.findall(r"^Test Case '-\[OriginalVideoPreviewComponentTests\.VideoPreviewStorageLifetimeTests (test\w+)\]' started\.$",log,re.M)
 ended=re.findall(r"^Test Case '-\[OriginalVideoPreviewComponentTests\.VideoPreviewStorageLifetimeTests (test\w+)\]' (passed|failed) \([^\n]+\)\.$",log,re.M)
 if e['nativeMethods']==0:
  assert 'phase/actual-cases.json' not in rows and nodes==[] and started==[] and ended==[]
  assert "'finishWriting()' is unavailable in Mac Catalyst" in log
  actual=[];failureCount=0
 else:
  actual=j(kept,'phase/actual-cases.json');assert len(actual)==len(nodes)==10
  assert [n+'()' for n in started]==METHODS and [n+'()' for n,status in ended]==METHODS
  expectedResult={native_case_name(c['method']):('Passed' if c['candidateR1' if phase=='candidate-r1' else 'baselineR2']=='PASS' else 'Failed') for c in S['cases']}
  assert {n['nodeIdentifier']:n['result'] for n in nodes}==expectedResult
  assert {c['sourceCase']:c['result'] for c in actual}==expectedResult
  byNode={n['nodeIdentifier']:n for n in nodes}
  for c in actual:assert c['nativeIdentifier']==c['sourceCase'] and c['nativeNode']==byNode[c['sourceCase']]
  assert [status for n,status in ended]==[expectedResult[native_case_name(n+'()')].lower() for n,status in ended]
  totals=re.findall(r'Executed (\d+) tests?, with (\d+) failures? \((\d+) unexpected\)',log)
  assert totals and set(totals)=={('10',str(e.get('failedAssertions',0)),'0')},totals
  failureCount=len(re.findall(r'^.*: error: -\[OriginalVideoPreviewComponentTests\.VideoPreviewStorageLifetimeTests ',log,re.M))
  assert failureCount==e.get('failedAssertions',0)
  summaryFailures=summary['testFailures']
  assert len(summaryFailures)==e['failed']
  assert {x['testIdentifierString'] for x in summaryFailures}=={n for n,v in expectedResult.items() if v=='Failed'}
  # xcresult summary has one record per failed method; raw XCTest retains all seven assertions.
 source=j(kept,'phase/source-inputs-before.json');assert source==j(kept,'phase/source-inputs-after.json') and len(source)==e['source']
 sourceCopy=j(kept,'phase/original-source-copy-manifest.json');manifest_nodes(rows,'phase/original-source',sourceCopy)
 assert {n for n,v in sourceCopy.items() if v['type']=='file'}==set(source)
 bind_source(rows,source,'phase/original-source/',packet['source'],REPO)
 dep=j(kept,'phase/dependency-inputs-before.json');assert dep==j(kept,'phase/dependency-inputs-after.json') and set(dep)=={CACHE_REV}
 deps=dep[CACHE_REV];assert deps['path']==str(CACHE) and len(deps['files'])==90
 assert set(git_nodes(CACHE_REV,CACHE))==set(deps['files'])
 bind_source(rows,deps['files'],'phase/original-dependencies/'+CACHE_REV+'/',CACHE_REV,CACHE)
 cp=raw['component_provenance'];assert cp['entireOriginalFilesCopiedWithoutAdaptation'] is True
 for key,expectedPath in [('product',S['product']['path']),('fixture',S['fixture']['path'])]:
  q=cp[key];assert q['originalPath']==expectedPath and q['sha256']==source[expectedPath]['sha256'] and q['gitBlob']==source[expectedPath]['gitBlob']
 expectedProduct=S['product']['candidateBlob' if phase=='candidate-r1' else 'baselineSeamBlob']
 assert cp['product']['gitBlob']==expectedProduct
 component=j(kept,'phase/component-source-manifest.json');manifest_nodes(rows,'phase/component-inputs',component)
 before=j(kept,'phase/component-inputs-before.json');assert before==raw['component_input_manifest'] and set(before)=={'Package.swift','Sources/OriginalVideoPreviewComponent/VideoPreviewStorage.swift','Tests/OriginalVideoPreviewComponentTests/VideoPreviewStorageLifetimeTests.swift'}
 assert len(component)==9 and {n for n,v in component.items() if v['type']=='file'}==set(before)|{'Package.resolved'}
 mapped={'Package.swift':DOCS+'ComponentPackage.swift','Sources/OriginalVideoPreviewComponent/VideoPreviewStorage.swift':S['product']['path'],'Tests/OriginalVideoPreviewComponentTests/VideoPreviewStorageLifetimeTests.swift':S['fixture']['path']}
 for n,original in mapped.items():
  a=rows['phase/component-inputs/'+n];b=rows['phase/original-source/'+original];assert (a['bytes'],a['sha256'])==(b['bytes'],b['sha256'])
  assert before[n]['bytes']==a['bytes'] and before[n]['sha256']==a['sha256'] and before[n]['gitBlob']==a['gitBlob']
 pin=j(kept,'phase/resolved-pin.json');assert pin==raw['resolved_pin']
 expectedResolved={'identity':'cache','kind':'remoteSourceControl','location':'https://github.com/hyperoslo/Cache.git','state':{'revision':CACHE_REV}}
 assert pin['value']['pins']==[expectedResolved] and pin['value']['version']==2 and pin['createdByActualOriginalXcodeResolver'] is True
 assert cp['originalAppPin']['cache']['state']=={'revision':CACHE_REV,'version':'7.4.0'}
 pinraw=kept['phase/component-inputs/Package.resolved'];assert json.loads(pinraw)==pin['value'] and h(pinraw)==pin['sha256']
 app=cp['originalAppPin'];assert app['gitBlob']=='b81c82cbadcc07d2653a4a95bf3dfe151eabd600' and app['sha256']=='3c30632004f2af9072f76d4cd8b4344a811027e8670cd2b6c500fc2c52d80cc9'
 assert source[app['path']]['gitBlob']==app['gitBlob'] and source[app['path']]['sha256']==app['sha256']
 productManifest=j(kept,'phase/native-products-manifest.json');xcManifest=j(kept,'phase/xcresult-manifest.json')
 for m,path,key in [(productManifest,'phase/native-products','products'),(xcManifest,'phase/VideoPreviewLifetime.xcresult','xcresult')]:
  assert len(m)==e[key]==packet[key]['members'];manifest_nodes(rows,path,m)
  assert seal[key]==packet[key]
  assert current_nodes(packet[key]['path'])=={n:norm_node(v) for n,v in m.items()}
 assert h(kept['phase/native-products-manifest.json'])==packet['products']['manifestSHA256']==raw['native_products']['manifestSHA256']
 assert h(kept['phase/xcresult-manifest.json'])==packet['xcresult']['manifestSHA256']==raw['xcresult_custody']['manifestSHA256']
 assert raw['native_products']==packet['products'] and raw['xcresult_custody']==packet['xcresult']
 commands=raw['commands'];closures=raw['owned_process_closure'];assert len(commands)==len(closures)==27
 byLabel={x['label']:x for x in closures};assert len(byLabel)==27
 for c in commands:
  assert c['pid']==c['pgid'] and c['parentReaped'] is c['pidAbsent'] is c['groupAbsent'] is True
  assert c['exactOriginalArgvExecSamePID'] is c['launchMaskRestoredBeforeOriginalExec'] is True
  closed=byLabel[c['label']];assert closed['pid']==c['pid'] and closed['pgid']==c['pgid'] and closed['exit']==c['exit']
  assert closed['parentReaped'] is closed['historicallyClosed'] is closed['pidAbsent'] is closed['groupAbsent'] is True and closed['futureSignalAuthority'] is False
  assert closed['currentNumericObservation']['reacquiresOwnership'] is False
  for channel in ('stdout','stderr'):
   r=rows['phase/'+c['label']+'.'+channel];assert r['bytes']==c[channel+'Bytes'] and r['sha256']==c[channel+'SHA256']
 native=next(c for c in commands if c['label']=='native');assert native['exit']==e['nativeExit']
 assert native['argv'][0]=='/Applications/Xcode.app/Contents/Developer/usr/bin/xcodebuild' and native['argv'][1]=='test'
 assert native['argv'][native['argv'].index('-jobs')+1]=='1' and any('variant=Mac Catalyst' in a for a in native['argv'])
 assert '-only-testing:OriginalVideoPreviewComponentTests/VideoPreviewStorageLifetimeTests' in native['argv'] and '-disableAutomaticPackageResolution' in native['argv'] and '-onlyUsePackageVersionsFromResolvedFile' in native['argv']
 wrapper=j(kept,'metadata/'+phase+'-launch.json')
 assert wrapper['schema']=='pinkha-original-video-native-launch/1' and wrapper['source']==packet['source'] and wrapper['attempt']==phase
 assert wrapper['agent_id']==S['owner']['agent_id'] and wrapper['conversation_id']==S['owner']['conversation_id']
 assert wrapper['exitCode']==e['nativeExit'] and wrapper['allOriginalProcessesClosed'] is True and wrapper['originalChildClosureCount']==27
 assert wrapper['nativeReceipt']['sha256']==h(kept['phase/receipt.json']) and wrapper['nativeReceipt']['bytes']==len(kept['phase/receipt.json'])
 assert wrapper['nativeResult']['actual_counts']==counts_for(packet) and wrapper['nativeResult']['tests_run']==e['nativeMethods']
 controller=wrapper['controllerClosure'];assert controller['parentReaped'] is controller['pidAbsent'] is controller['groupAbsent'] is True and controller['futureSignalAuthority'] is False
 assert controller['exit']==e['nativeExit'] and controller['pid']==wrapper['controllerPID']==wrapper['controllerPGID']
 recordedPIDs={c['pid'] for c in commands}|{wrapper['wrapperPID'],wrapper['controllerPID']}
 assert len(recordedPIDs)==29 and {x['pid'] for x in seal['actualOwnedClosure']}==recordedPIDs
 assert all(x['pidAbsent'] is x['groupAbsent'] is True for x in seal['actualOwnedClosure'])
 leaseRows=[]
 for suffix in ('','-launch'):
  name='pinkha-next-video-preview-255b921a-'+phase+suffix+'.json';lraw=kept['metadata/'+name]
  path='/Users/m1/.local/state/mac-storage/leases/'+name
  leaseRows.append(check_closed_lease(lraw,packet['source'],path))
 assert leaseRows[0]['path']==raw['lease_path'] and leaseRows[0]['sha256']==wrapper['nativeLease']['sha256']
 fixtures[phase]=kept['phase/original-source/'+S['fixture']['path']]
 if phase=='baseline-r1':
  assert blob(fixtures[phase])=='4256d8eff9f490c5d9a859f5ce903c9ad65126ef'
 elif phase=='baseline-r2':
  assert blob(fixtures[phase])==S['fixture']['baselineBlob']
  limitation=j(kept,'metadata/failed-fixture-retention-limitation.json')
  assert limitation['retainedDirectoryWitnesses']=='NOT_PROVEN' and limitation['observedTextAttachmentCount']==0 and limitation['rawNativeMovieExports']==12
  assert limitation['failedMethods']==5 and limitation['failedAssertions']==7 and limitation['nativeReplay'] is False and limitation['rawResultsUnchanged'] is True
  assert seal['fixtureRetentionLimitation']==limitation
  movies=[n for n in rows if n.startswith('metadata/initial-failed-collector/native-attachments/') and n.endswith('.mov')]
  assert len(movies)==12 and not any(n.startswith('metadata/initial-failed-collector/native-attachments/') and n.endswith('.txt') for n in rows)
  am=j(kept,'metadata/initial-failed-collector/native-attachments/manifest.json')
  advertised=['metadata/initial-failed-collector/native-attachments/'+a['exportedFileName'] for t in am for a in t['attachments']]
  assert sorted(advertised)==sorted(movies)
  assert HANDOFF['baseline']['fixtureRetentionLimitation']==limitation
 else:
  assert blob(fixtures[phase])==S['fixture']['candidateBlob'] and h(fixtures[phase])==S['fixture']['candidateSHA256']
  assert PUBLIC_CUSTODY['receipt']==packet['sealReceipt']['path'] and PUBLIC_CUSTODY['receiptSHA256']==packet['sealReceipt']['sha256']
  assert {k:v for k,v in PUBLIC_CUSTODY.items() if k not in ('receipt','receiptSHA256')}==seal
  assert h(kept['phase/receipt.json'])==S['closure']['candidateInnerReceipt'] and h(kept['metadata/'+phase+'-launch.json'])==S['closure']['candidateWrapperReceipt']
  assert leaseRows[0]['sha256']==S['closure']['nativeLease']['sha256'] and leaseRows[1]['sha256']==S['closure']['wrapperLease']['sha256']
  assert source[S['codeBindings']['controllerPath']]['sha256']==S['codeBindings']['controllerSHA256']
  assert source[S['codeBindings']['generatorPath']]['sha256']==S['codeBindings']['candidateGeneratorSHA256']
  assert source[S['codeBindings']['planPath']]['sha256']==S['codeBindings']['candidatePlanSHA256']
  for key,shaKey in [('candidateWrapperMember','candidateWrapperSHA256'),('candidateCollectorMember','candidateCollectorSHA256')]:
   n=S['codeBindings'][key];assert h(kept[n])==S['codeBindings'][shaKey] and kept[n]==publicFiles[DOCS+P(n).name]
  candidateLocks=raw['lock_paths'];candidateSource=source;candidateDep=deps['files'];candidateRows=rows;candidateKept=kept
  observations=[numeric_observation(pid,pid) for pid in sorted(recordedPIDs)]
  assert all(x['pidProbe']==x['groupProbe']=='ESRCH' and x['numericGroup']==[] for x in observations),'current numeric candidate observation requires Root review; no signalling authority granted'
  proof['currentCandidateNumericObservations']=observations
 phaseProof={'source':packet['source'],'archive':packet['archive'],'archiveManifest':packet['archiveManifest'],'sealReceipt':packet['sealReceipt'],
  'archiveNodes':rows,
  'rawReceipt':{'bytes':len(kept['phase/receipt.json']),'sha256':h(kept['phase/receipt.json'])},'counts':counts_for(packet),'failedAssertions':failureCount,'summaryFailureRecords':summary['testFailures'],
  'sourceBindings':source,'dependencyBindings':deps,'products':packet['products'],'xcresult':packet['xcresult'],'cases':actual,
  'originalCommandsAndRetiredClosure':closures,'finishedLeases':leaseRows,'entireOriginalFilesCopiedWithoutAdaptation':True,
  'retainedFailedDirectories':'NOT_PROVEN' if phase=='baseline-r2' else None}
 proof['phases'][phase]=phaseProof
 if phase!='candidate-r1':del rows,kept
 del raw,source,dep,deps,sourceCopy,component,before,productManifest,xcManifest,summary,tree,log,seal,commands,closures
 gc.collect();budget()

# The actual failed R2 remains failed, with no native retention witness. The
# candidate's two helper hunks do not alter any of the ten original case bodies.
rows=candidateRows;kept=candidateKept
forward=kept['phase/original-source/'+S['fixtureInverses']['r2ToCandidate']]
inverse=kept['phase/original-source/'+S['fixtureInverses']['candidateToR2']]
compileCorrection=kept['phase/original-source/'+S['fixtureInverses']['r1ToR2']]
assert exact_patch(fixtures['baseline-r1'],compileCorrection)==fixtures['baseline-r2']
assert exact_patch(fixtures['baseline-r2'],forward)==fixtures['candidate-r1']
assert exact_patch(fixtures['candidate-r1'],inverse)==fixtures['baseline-r2']
assert kept['metadata/candidate-retention-helper.diff']==forward and kept['metadata/candidate-retention-helper.inverse.diff']==inverse
sourceProof=j(kept,'phase/original-source/'+S['fixtureInverses']['retentionProof'])
assert sourceProof==j(kept,'metadata/candidate-retention-source-proof.json')
assert sourceProof['fixtureDiffSHA256']==h(forward) and sourceProof['fixtureInverseSHA256']==h(inverse)
assert sourceProof['oldFixtureSHA256']==h(fixtures['baseline-r2']) and sourceProof['newFixtureSHA256']==h(fixtures['candidate-r1'])
bodies={k:test_bodies(v) for k,v in fixtures.items()}
assert bodies['baseline-r1']==bodies['baseline-r2']==bodies['candidate-r1']
proof['fixtureRelations']={'allTenBodiesByteExact':True,'methodSHA256':{n:h(v) for n,v in bodies['candidate-r1'].items()},
 'r1ToR2DiffSHA256':h(compileCorrection),'r2ToCandidateDiffSHA256':h(forward),'candidateToR2InverseSHA256':h(inverse),
 'allWholeFixtureTransitionsExact':True,'baselineSiblingNative':'NOT_RUN','historicalBaselineR2Retention':'NOT_PROVEN'}

rc=S['retainedCandidate'];index=j(kept,rc['index']);attachments=j(kept,rc['attachmentManifest'])
assert h(kept[rc['index']])==rc['indexSHA256'] and h(kept[rc['attachmentManifest']])==rc['attachmentManifestSHA256']
assert len(index)==len(attachments)==10 and PUBLIC_WITNESSES['witnesses']==index
assert PUBLIC_WITNESSES['attachmentManifestSHA256']==rc['attachmentManifestSHA256'] and PUBLIC_WITNESSES['retainedIndexSHA256']==rc['indexSHA256']
caseSet={native_case_name(n) for n in METHODS}
assert {r['testIdentifier'] for r in index}=={r['testIdentifier'] for r in attachments}==caseSet
assert len({r['canonical'] for r in index})==len({r['observed'] for r in index})==10
attachmentByCase={r['testIdentifier']:r for r in attachments};advertised=[];movieNames=[];textNames=[];retainedBytes=0
for record in attachments:
 for att in record['attachments']:
  filename=att['exportedFileName'];safe_rel(filename);assert '/' not in filename
  n='metadata/native-attachments/'+filename;assert n not in advertised and n in rows and rows[n]['type']=='file' and rows[n]['bytes']>0
  advertised.append(n)
  if filename.endswith('.mov'):movieNames.append(n)
  elif filename.endswith('.txt'):textNames.append(n)
  else:raise AssertionError(('unexpected original attachment',filename))
assert len(movieNames)==12 and len(textNames)==10
actualAttachmentFiles={n for n,v in rows.items() if n.startswith('metadata/native-attachments/') and v['type']=='file'}
assert actualAttachmentFiles==set(advertised)|{rc['attachmentManifest']}
directoryNames=set()
for record in index:
 observed=record['observed'];canonical=record['canonical']
 assert observed.startswith('/var/folders/') and canonical=='/private'+observed
 name=P(canonical).name;assert name.startswith('VideoPreviewLifetime-');uuid=name[len('VideoPreviewLifetime-'):]
 assert re.fullmatch(r'[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}',uuid)
 prefix=rc['directoryPrefix']+'/'+uuid;directoryNames.add(prefix)
 assert record['members']==len(record['manifest']) and record['sourceUnchanged'] is True
 manifest_nodes(rows,prefix,record['manifest'])
 owner=kept[prefix+'/owner'];assert owner==uuid.encode() and h(owner)==record['ownerSHA256']
 assert kept[prefix+'/failure.txt']==rc['reason'].encode()
 textPath='metadata/'+record['nativeAttachment'];assert textPath in textNames
 assert kept[textPath]==(rc['textPrefix']+observed+'\n'+rc['reason']).encode()
 caseAttachments=attachmentByCase[record['testIdentifier']]['attachments']
 assert [x['exportedFileName'] for x in caseAttachments if x['exportedFileName'].endswith('.txt')]==[P(textPath).name]
 retainedBytes+=sum(v['bytes'] for v in record['manifest'].values() if v['type']=='file')
actualRoots={n for n in rows if n.startswith(rc['directoryPrefix']+'/') and '/' not in n[len(rc['directoryPrefix'])+1:]}
assert actualRoots==directoryNames and len(directoryNames)==10 and retainedBytes==16902
assert (PUBLIC_WITNESSES['retainedFixtureBytes'],PUBLIC_WITNESSES['rawMovies'],PUBLIC_WITNESSES['nativeTextWitnesses'])==(retainedBytes,12,10)
attachmentClosure=j(kept,'metadata/attachment-reader-closure.json');assert attachmentClosure==S['closure']['attachmentReader']
assert attachmentClosure['exit']==0 and attachmentClosure['pidAbsent'] is attachmentClosure['groupAbsent'] is attachmentClosure['reapedIdentityNeverSignalled'] is True
assert attachmentClosure['pid']==attachmentClosure['pgid']==12207
proof['nativeRetainedWitnesses']={'index':index,'attachmentManifestSHA256':rc['attachmentManifestSHA256'],
 'nativeTextWitnesses':10,'movieExports':12,'retainedDirectories':10,'retainedFileBytes':retainedBytes,
 'movieBindings':{n:rows[n] for n in movieNames},'attachmentReaderClosed':attachmentClosure,
 'baselineR2RetainedDirectories':'NOT_PROVEN','temporaryOriginalNamespaceTouched':False}

# Freeze the actual qualified source and original dependency; never replace the
# native checkout with the docs-only delivery leaf or materialize missing Git.
for name,v in candidateSource.items():
 p=regular(REPO/safe_rel(name));assert p.stat().st_size==v['bytes'] and fs(p)==v['sha256']
for name,v in candidateDep.items():
 p=regular(CACHE/safe_rel(name));assert p.stat().st_size==v['bytes'] and fs(p)==v['sha256']
sourceAfter=repo_snapshot(REPO,NATIVE);cacheAfter=repo_snapshot(CACHE,CACHE_REV)
assert sourceAfter==SOURCE_BEFORE and cacheAfter==CACHE_BEFORE
assert len(candidateLocks)==len(set(candidateLocks))==3
lockProof=[]
for name in candidateLocks:
 p=regular(name);before=(p.stat().st_size,fs(p));fd=os.open(p,os.O_RDONLY)
 try:
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  lockProof.append({'path':name,'available':True,'bytes':before[0],'sha256':before[1],'openedReadOnly':True})
 finally:
  fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)
 assert before==(p.stat().st_size,fs(p))
rootAfter=snapshot_root();assert rootAfter==ROOT_BEFORE
assert fs(INPUT)=='8c2bba28cd16d421ca82918f6bd3c90753abab565e6b043d0983f7667b33fb15'
assert fs(PUBLIC)=='18bb9b62e21cd6982c53e990fac570c9ce44dd4d12fdc88395a7f4fedaa40a5a'
budget();assert not ACTIVE and all(v['retired'] and v['wait4ReapedExactOwnPID'] and not v['groupObservationAfterRetirement'] for v in RETIRED.values())
proof.update(status='PASS_READ_ONLY_COMPONENT_CUSTODY',finished=datetime.datetime.now(datetime.timezone.utc).isoformat(),seconds=time.monotonic()-START,
 rootBefore=ROOT_BEFORE,rootAfter=rootAfter,sourceBefore=SOURCE_BEFORE,sourceAfter=sourceAfter,cacheBefore=CACHE_BEFORE,cacheAfter=cacheAfter,
 sourceAndCacheInputsUnchanged=True,locks=lockProof,ownGitRetired=RETIRED,ownGitActive=[],
 kernelSelfMaximumRSS=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,maximumIndividualGitKernelRSS=CHILD_MAX_RSS,
 sampledOwnedGitGroupRSSPeak=CHILD_SAMPLE_PEAK,memoryBoundBytes=LIMIT,totalDeadlineSeconds=300,
 metricsAreNotSimultaneousPhysicalPeak=True,fullAppRuntime='NOT_RUN',historicalR2RetainedDirectories='NOT_PROVEN')
# Create-only proof is the sole intended filesystem write. Partial writes do not
# become PASS: callers must require complete JSON and matching returned digest.
with OUT.open('x') as f:
 json.dump(proof,f,ensure_ascii=False,indent=2,sort_keys=True);f.write('\n')
signal.setitimer(signal.ITIMER_REAL,0)
digest=hashlib.sha256()
with OUT.open('rb') as f:
 for b in iter(lambda:f.read(65536),b''):digest.update(b)
print(json.dumps({'status':proof['status'],'path':str(OUT),'bytes':OUT.stat().st_size,'sha256':digest.hexdigest(),
 'actualCandidateMethods':10,'baselineR2Passed':5,'baselineR2Failed':5,'baselineR1Methods':0,
 'archiveNodes':sum(p['archive']['members'] for p in S['packets']),'ownRetiredGitChildren':len(RETIRED),'nativeReplay':False},sort_keys=True))
