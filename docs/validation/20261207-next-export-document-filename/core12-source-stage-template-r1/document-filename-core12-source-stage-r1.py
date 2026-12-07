#!/usr/bin/env python3
"""Create one isolated original whole-PinkhaKit filename Core12 source; no native, resolver or cache mutation."""
import base64,ctypes,datetime,errno,fcntl,gc,hashlib,importlib.util,json,os,pathlib,re,resource,selectors,shutil,signal,socket,stat,subprocess,sys,time
P=pathlib.Path
sys.dont_write_bytecode=True
spec=json.loads(sys.argv[1]);inputs=json.loads(sys.argv[2])
assert spec['schema']=='pinkha-document-filename-core12-source-stage-spec/1'
assert spec['executionBinding']['status']=='BOUND_CURRENT_PEERS_AFTER_QUEUE_BOUNDARY', 'Source-only proposal remains UNBOUND; no Mac admission or mutation'
ROOT=P('/Users/m1/builds/pinkha-next-255b921a/color-cohort')
BASE=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a')
BASELINE=BASE/'baseline'
REPO=BASE/'document-filename-core12'
PUNCTUATION_SOURCE=BASE/'hebrew-punctuation-baseline'
PUNCTUATION_HEAD='546644d4984b371a4fe528d1060e59468e67bf81'
PUNCTUATION_PHASE=BASE/'hebrew-punctuation-baseline-r1'
ACCEPTED_CANDIDATE=BASE/'candidate-with-original-references'
ACCEPTED_CANDIDATE_HEAD='dd3724011258f5a8a748fee179ef511d71ecee02'
ACCEPTED_PHASE=BASE/'candidate-numbered-root-r1'
ORIGINAL_REFERENCE=BASE/'original-context-reference'
ORIGINAL_REFERENCE_HEAD='0434644ea14d526e5e4583237deaa2022a9332f9'
ORIGINAL_PHASE=BASE/'original-context-reference-r1'
WRITER='Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaPDFExport.swift'
BRANCH='codex/chatgpt-wave15-next-export-document-filename-core12-source-20261207'
OLD='0852e47bc5894c28f8281c649c5c26557c207762'
NEW='83eac610282470663ef9ae493070ee4576f07d49'
BASELINE_HEAD='27759903b7abe28c75f732c30aea1fcfbc585099'
DOCS='docs/validation/20261206-next-pdf-long-numbered-root-footnote/'
FIXTURE='Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFLongNumberedRootFootnoteTests.swift'
CONTEXT='Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFNumberedRootContextTests.swift'
PUNCTUATION='Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFHebrewPunctuationTests.swift'
PRODUCT_DOCS='docs/validation/20261207-next-export-document-filename/'
OWN_PRODUCT_FILES=['Anytype/Sources/Pinkha/Authoring/Export/PinkhaNativeDocumentExporter.swift', 'AnytypeTests/Pinkha/Authoring/PinkhaNativeDocumentExportFileNameTests.swift', 'Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportFileName.swift', 'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDocumentExportFileNameTests.swift']
PACKAGE_ADDITIONS=['Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportFileName.swift', 'Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaDocumentExportFileNameTests.swift']
OUT=BASE/'coordination/document-filename-core12-source-stage-r1.json'
STAGE=BASE/'coordination/document-filename-core12-source-stage-r1.py'
SPEC_PATH=BASE/'coordination/document-filename-core12-source-stage-r1-spec.json'
INPUT_PATH=BASE/'coordination/document-filename-core12-source-stage-r1-inputs.json'
LEASE=P('/Users/m1/.local/state/mac-storage/leases/pinkha-next-pdf-255b921a-document-filename-core12-source-r1.json')
assert socket.gethostname()=='109bcd84-6a7a-475f-9c53-0cf427912d04' and os.getuid()==os.geteuid()==501
for path in (REPO,OUT,STAGE,SPEC_PATH,INPUT_PATH,LEASE):assert not os.path.lexists(path),str(path)
SOURCE_DISK=512*1024**2
START=time.monotonic(); DEADLINE=START+300; LIMIT=512*1024**2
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
 assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss+CHILD_MAX_RSS<=LIMIT,"PDF source-stage 512MiB memory bound"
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

def raw_sha(path):
 q=hashlib.sha256()
 with P(path).open('rb') as f:
  for part in iter(lambda:f.read(1024*1024),b''):q.update(part)
 return q.hexdigest()
def write_new(path,data):
 assert not os.path.lexists(path),str(path)
 with P(path).open('xb') as f:f.write(data)
 assert P(path).read_bytes()==data
def snapshot(path,root=False):
 names=[x for x in git('ls-files','-z','--','**/Package.resolved','Package.resolved',where=path).decode().split('\0') if x]
 extras=['Modules/AnytypeCore/Package.resolved','Tools/OriginalQuickCaptureStorageValidation/Package.resolved'] if root else []
 sparsePins={}
 if path==BASELINE:
  assert not root
  sparsePins=spec['baselineSparsePins']
  assert len(sparsePins)==24 and h(json.dumps(sparsePins,sort_keys=True,separators=(',',':')).encode())=='2486b1510f8dc71672d1ae84e3a046a79b08d9af2e0dfd07b926c644d059ae7d'
  assert set(names)==set(sparsePins)|{'Modules/PinkhaKit/Package.resolved'}
  pinFlags={}
  for row in git('ls-files','-v','-z','--','**/Package.resolved','Package.resolved',where=path).split(b'\0'):
   if not row:continue
   assert row[1:2]==b' '
   name=row[2:].decode();safe_rel(name);assert name not in pinFlags
   pinFlags[name]=row[:1].decode()
  pinIndex={}
  for row in git('ls-files','--stage','-z','--','**/Package.resolved','Package.resolved',where=path).split(b'\0'):
   if not row:continue
   header,name=row.split(b'\t',1);mode,oid,stage=header.decode().split();name=name.decode();safe_rel(name)
   assert stage=='0' and mode in ('100644','100755') and re.fullmatch('[0-9a-f]{40}',oid) and name not in pinIndex
   pinIndex[name]={'gitMode':mode,'gitBlob':oid}
  assert set(pinFlags)==set(pinIndex)==set(names)
  assert pinFlags['Modules/PinkhaKit/Package.resolved']=='H'
  assert pinIndex['Modules/PinkhaKit/Package.resolved']=={'gitMode':'100644','gitBlob':'2af49c1bc998201a451e057efa908d499ed561e7'}
 pins={}
 for name in sorted(set(names+extras)):
  p=path/safe_rel(name)
  if name in sparsePins:
   expected=sparsePins[name]
   assert path==BASELINE and not root and name in names and not os.path.lexists(p),(name,'exact baseline sparse pin must remain absent')
   assert expected['physicalState']=='ABSENT' and expected['indexFlag']==pinFlags[name]=='S'
   assert pinIndex[name]=={k:expected[k] for k in ('gitMode','gitBlob')},name
   original=git('cat-file','blob',BASELINE_HEAD+':'+name,where=path)
   assert len(original)==expected['bytes'] and h(original)==expected['sha256'] and blob(original)==expected['gitBlob'],name
   pins[name]={'bytes':len(original),'sha256':h(original),'tracked':True,'physicalState':'ABSENT','indexFlag':'S',**pinIndex[name]}
   continue
  assert p.is_file() and not p.is_symlink() and p.stat().st_size<=1024*1024
  if path==BASELINE:
   assert name=='Modules/PinkhaKit/Package.resolved' and p.stat().st_size==380 and fs(p)=='d0b15230b4092f4042e42e4119b65b0b88219352c772ed908df33e8380c14f3e'
  pins[name]={'bytes':p.stat().st_size,'sha256':fs(p),'tracked':name in names}
 for name in extras:assert pins[name]['sha256']=='2f954cde7171de1a6db214e26feda761e986ac0e07b39f9ec2809a99dc30cbfd'
 index=P(git('rev-parse','--path-format=absolute','--git-path','index',where=path).decode().strip())
 config=P(git('rev-parse','--path-format=absolute','--git-common-dir',where=path).decode().strip())/'config'
 r={'head':git('rev-parse','HEAD',where=path).decode().strip(),
    'status':base64.b64encode(git('status','--porcelain=v1','-z','--untracked-files=all',where=path)).decode(),
    'refs':git('for-each-ref','--format=%(refname) %(objectname)',where=path).decode(),
    'pins':pins,'indexSHA256':fs(index),'configSHA256':fs(config)}
 if root:
  p=path/'evidence/bounded-context-root-verification-20261206.json'
  assert p.is_file() and not p.is_symlink() and fs(p)=='630407dd2075290f0aecb272c4c5493f85c65b40e90912feb71428bc8ec03a94'
  r['protectedEvidence']={'path':str(p),'bytes':p.stat().st_size,'sha256':fs(p)}
 return r
def tree_map(path,commit):
 out={}
 for row in git('ls-tree','-r','-z',commit,'--','Modules/PinkhaKit',where=path).split(b'\0'):
  if not row:continue
  fields,name=row.split(b'\t',1);mode,kind,oid=fields.decode().split();name=name.decode();safe_rel(name)
  assert kind=='blob' and mode in ('100644','100755') and name not in out
  out[name]=oid
 return out
def package_map(path):
 out={}
 tree=tree_map(path,'HEAD')
 for name in [x for x in git('ls-files','-z','--','Modules/PinkhaKit',where=path).decode().split('\0') if x]:
  p=path/safe_rel(name);assert p.is_file() and not p.is_symlink()
  b=p.read_bytes();assert len(b)<=2*1024**2
  oid=tree[name];assert blob(b)==oid
  out[name]={'bytes':len(b),'sha256':h(b),'gitBlob':oid}
 assert set(out)==set(tree)
 return out
def source_growth():
 logical=allocated=nodes=0
 if REPO.exists():
  for parent,dirs,files in os.walk(REPO,followlinks=False):
   budget()
   for name in dirs+files:
    p=P(parent)/name;v=p.lstat();nodes+=1
    assert nodes<=20000,'bounded new source inventory'
    assert not stat.S_ISLNK(v.st_mode),('unexpected new source symlink',str(p))
    assert stat.S_ISDIR(v.st_mode) or stat.S_ISREG(v.st_mode),str(p)
    if stat.S_ISREG(v.st_mode):logical+=v.st_size;allocated+=v.st_blocks*512
 for p in (STAGE,SPEC_PATH,INPUT_PATH,OUT):
  if p.exists():v=p.stat();logical+=v.st_size;allocated+=v.st_blocks*512
 assert allocated<=SOURCE_DISK,('new isolated source exceeds allocated512MiB',allocated)
 return {'logicalBytes':logical,'allocatedBytes':allocated,'nodes':nodes}
def stage_git(*args,network=False):
 value=git(*args,network=network)
 result['sourceGrowthObservations'].append(source_growth())
 return value

def reference_source_snapshot():
 assert git('rev-parse','HEAD',where=ORIGINAL_REFERENCE).decode().strip()==ORIGINAL_REFERENCE_HEAD
 status=git('status','--porcelain=v1','-z','--untracked-files=all',where=ORIGINAL_REFERENCE);assert status==b''
 package=package_map(ORIGINAL_REFERENCE);assert len(package)==292
 original=json.loads((ORIGINAL_PHASE/'inputs-after.json').read_bytes())
 assert {n:{k:v[k] for k in ('bytes','sha256')} for n,v in package.items()}==original
 assert package[WRITER]['sha256']=='fa65771d932849f2d17dec2388672b03b12f793a20a704d3c8e30b57c7140e79'
 assert package[CONTEXT]['sha256']=='3c93085c44b68e8468d33b70bd18a998ad5d7f9374bcbc8ad91ade6e2031c5ab'
 index=P(git('rev-parse','--path-format=absolute','--git-path','index',where=ORIGINAL_REFERENCE).decode().strip())
 config=P(git('rev-parse','--path-format=absolute','--git-common-dir',where=ORIGINAL_REFERENCE).decode().strip())/'config'
 return {'source':ORIGINAL_REFERENCE_HEAD,'status':base64.b64encode(status).decode(),'package':package,
  'refs':git('for-each-ref','--format=%(refname) %(objectname)',where=ORIGINAL_REFERENCE).decode(),'indexSHA256':fs(index),'configSHA256':fs(config)}

def reference_inputs():
 rows=inputs['referenceInputs'];oldCount=newCount=0
 nativePath=ORIGINAL_PHASE/'result-controller.json'
 assert fs(nativePath)=='cbfc5dc56516ddeab3a8fd8712d556d6c37b310dc129360f027bde69a8c4addc'
 native=json.loads(nativePath.read_bytes());assert native['originalReferenceCaptureOnly'] and native['nativeAcceptance'] and native['passedMethods']==['testCaptureImmutableOriginalNumberedRootOracle']
 newNames=set()
 for name,row in sorted(rows.items()):
  safe_rel(name);path=P(row['sourcePath']);s=path.lstat()
  assert stat.S_ISREG(s.st_mode) and not path.is_symlink() and s.st_uid==501 and path.resolve()==path
  assert s.st_size==row['bytes'] and stat.S_IMODE(s.st_mode)==row['mode']==420
  if row['alreadyTracked']:
   assert row['origin']=='PREVIOUS_QUALIFIED_STYLED_FOOTNOTE_ORACLE' and path==ROOT/name
   assert name.startswith('docs/validation/20261206-next-pdf-long-styled-footnote/')
   assert git('rev-parse',NEW+':'+name,where=ROOT).decode().strip()==row['gitBlob'];oldCount+=1
  else:
   assert row['origin']=='ACTUAL_ORIGINAL_REFERENCE_043_70a618'
   assert name==DOCS+path.name and path==ORIGINAL_PHASE/'artifacts'/path.name
   assert native['artifactFiles'][path.name]=={k:row[k] for k in ('bytes','mode','sha256')};newNames.add(path.name);newCount+=1
  hh=hashlib.sha256();gg=hashlib.sha1(('blob '+str(s.st_size)+'\0').encode());count=0
  with path.open('rb') as f:
   for chunk in iter(lambda:f.read(65536),b''):budget();hh.update(chunk);gg.update(chunk);count+=len(chunk)
  assert count==row['bytes'] and hh.hexdigest()==row['sha256'] and gg.hexdigest()==row['gitBlob']
 assert oldCount==34 and newCount==37 and newNames==set(native['artifactFiles'])
 # All71 historical inputs are now tracked by the qualified Root. Their original
 # raw provenance remains split34/37; no new capture or reference substitution.
 tracked={}
 for raw in git('ls-tree','-r','-z',NEW,'--',*sorted(rows),where=ROOT).split(b'\0'):
  if not raw:continue
  header,name=raw.split(b'\t',1);mode,kind,oid=header.decode().split();name=name.decode()
  assert kind=='blob' and mode=='100644' and name in rows and name not in tracked
  tracked[name]=oid
 assert tracked=={name:row['gitBlob'] for name,row in rows.items()}
 assert rows[DOCS+'numbered-root-original-oracle.json']['sha256']=='70a6183b05b8b9605ee6755094865cfdcf787a206c739ae9a5ef92831de13402'
 return rows

def accepted_candidate_snapshot():
 assert git('rev-parse','HEAD',where=ACCEPTED_CANDIDATE).decode().strip()==ACCEPTED_CANDIDATE_HEAD
 status=git('status','--porcelain=v1','-z','--untracked-files=all',where=ACCEPTED_CANDIDATE);assert status==b''
 package=package_map(ACCEPTED_CANDIDATE);assert len(package)==294
 originalPath=ACCEPTED_PHASE/'inputs-after.json'
 assert fs(originalPath)=='9956e726d5935005ca8283b73a54371de61db8b85b9f1a01363fd36fb33ba80f'
 assert {n:{k:v[k] for k in ('bytes','sha256')} for n,v in package.items()}==json.loads(originalPath.read_bytes())
 manifestPath=ACCEPTED_PHASE/'additional-inputs-after.json'
 assert fs(manifestPath)=='13478aa9a460969dcb9a62f282428eb69e0cb83c9a7bf9b2c6beb2542aa609dd'
 manifest=json.loads(manifestPath.read_bytes());assert len(manifest)==71
 assert manifest=={n:{k:v[k] for k in ('bytes','sha256','gitBlob')} for n,v in inputs['referenceInputs'].items()}
 referenceRows={}
 for name,row in sorted(manifest.items()):
  p=ACCEPTED_CANDIDATE/safe_rel(name);v=p.lstat()
  assert stat.S_ISREG(v.st_mode) and not p.is_symlink() and v.st_uid==501
  assert stat.S_IMODE(v.st_mode)==420 and v.st_size==row['bytes'] and fs(p)==row['sha256']
  referenceRows[name]=row
 tracked={}
 for raw in git('ls-tree','-r','-z','HEAD','--',*sorted(manifest),where=ACCEPTED_CANDIDATE).split(b'\0'):
  if not raw:continue
  header,name=raw.split(b'\t',1);mode,kind,oid=header.decode().split();name=name.decode()
  assert kind=='blob' and mode=='100644' and name in manifest and name not in tracked
  tracked[name]=oid
 assert tracked=={n:v['gitBlob'] for n,v in manifest.items()}
 for n,digest in spec['protectedHashes'].items():
  if n!=PUNCTUATION:assert package[n]['sha256']==digest,(n,'accepted candidate source preserved')
 index=P(git('rev-parse','--path-format=absolute','--git-path','index',where=ACCEPTED_CANDIDATE).decode().strip())
 config=P(git('rev-parse','--path-format=absolute','--git-common-dir',where=ACCEPTED_CANDIDATE).decode().strip())/'config'
 return {'source':ACCEPTED_CANDIDATE_HEAD,'status':base64.b64encode(status).decode(),'package':package,
  'referenceInputs':referenceRows,'refs':git('for-each-ref','--format=%(refname) %(objectname)',where=ACCEPTED_CANDIDATE).decode(),
  'indexSHA256':fs(index),'configSHA256':fs(config),'nativeCacheMembersRead':False}


def punctuation_source_snapshot():
 assert git('rev-parse','HEAD',where=PUNCTUATION_SOURCE).decode().strip()==PUNCTUATION_HEAD
 status=git('status','--porcelain=v1','-z','--untracked-files=all',where=PUNCTUATION_SOURCE);assert status==b''
 package=package_map(PUNCTUATION_SOURCE);assert len(package)==297
 originalPath=PUNCTUATION_PHASE/'inputs-after.json'
 assert fs(originalPath)=='1efebb138a4491baf147d6c49bce7b74d95b3c4cf5d01859e70f0002d5c2e0b4'
 assert {n:{k:v[k] for k in ('bytes','sha256')} for n,v in package.items()}==json.loads(originalPath.read_bytes())
 resultPath=PUNCTUATION_PHASE/'result-controller.json'
 assert fs(resultPath)=='f3b5c9507fcb3758751d7939e2dbab53cc83bf3303f78da6c29c54346c165000'
 prior=json.loads(resultPath.read_bytes())
 assert prior['source']==PUNCTUATION_HEAD and prior['inputCount']==297 and prior['dependencyCount']==417
 assert prior['nativeAcceptance'] is False and prior['nativeCaseSummaries']==[['2','20','0'],['2','20','0'],['2','20','0']]
 assert prior['ownedClosureVerified'] and prior['inputsStable'] and prior['dependencyStable']
 assert len(prior['artifactFiles'])==82 and prior['binary']['members']==38
 manifest=PUNCTUATION_PHASE/'binary-manifest.json'
 assert fs(manifest)=='33ffdaa18d009b2d57c8e3e8460a7176c579e7fb09376c90e2fd9a3c544eb722'
 assert len(json.loads(manifest.read_bytes()))==38
 assert package[PUNCTUATION]['sha256']=='d7d13b7119bbca8bfb89dd140fb9b2a30f8055fdd35eaf2e4ee6f1bb50280c21'
 for name,digest in spec['protectedHashes'].items():assert package[name]['sha256']==digest
 index=P(git('rev-parse','--path-format=absolute','--git-path','index',where=PUNCTUATION_SOURCE).decode().strip())
 config=P(git('rev-parse','--path-format=absolute','--git-common-dir',where=PUNCTUATION_SOURCE).decode().strip())/'config'
 return {'source':PUNCTUATION_HEAD,'status':base64.b64encode(status).decode(),'package':package,
  'refs':git('for-each-ref','--format=%(refname) %(objectname)',where=PUNCTUATION_SOURCE).decode(),
  'indexSHA256':fs(index),'configSHA256':fs(config),'nativeResultSHA256':fs(resultPath),
  'nativeManifestSHA256':fs(manifest),'nativeCacheMembersRead':False,
  'actualRedMethods':2,'actualAssertions':20,'physicalArtifactsRead':False}

def verify_tracked_references(rows):
 for name,row in sorted(rows.items()):
  p=REPO/safe_rel(name);v=p.lstat()
  assert stat.S_ISREG(v.st_mode) and not p.is_symlink() and v.st_uid==501
  assert v.st_size==row['bytes'] and stat.S_IMODE(v.st_mode)==row['mode'] and fs(p)==row['sha256']
  assert stage_git('rev-parse','HEAD:'+name).decode().strip()==row['gitBlob']
 assert len(rows)==71 and sum(v['bytes'] for v in rows.values())==239563156
 return sorted(rows)

result={'schema':'pinkha-document-filename-core12-source-stage/1','started':now(),'nativeExecuted':False,
 'cacheMutation':False,'resolverExecuted':False,'sourceBudgetBytes':SOURCE_DISK,'memoryBudgetBytes':512*1024**2,
 'expectedRoot':NEW,'oldSource':OLD,'testedBaselineSource':BASELINE_HEAD,'branch':BRANCH,
 'sourceGrowthObservations':[],'status':'SOURCE_NO_DISPATCH','sourceCreated':False,'leaseCreated':False}
lease=None;heldLock=None;code=125
try:
 assert spec['candidateCommit']==OLD and spec['qualifiedRoot']==NEW and spec['testedBaselineCommit']==BASELINE_HEAD
 assert spec['repository']==str(REPO) and spec['sourceBytes']==SOURCE_DISK and spec['sourceMemoryBytes']==LIMIT
 assert spec['nativeInvocations']==0 and spec['totalSeconds']==300 and spec['perGitSeconds']==45
 assert spec['branch']==BRANCH and spec['phase']=='document-filename-core12-source-stage-r1'
 actualSource=globals().get('EXECUTED_STAGE_SOURCE')
 assert isinstance(actualSource,bytes) and h(actualSource)==spec['controllerSHA256']
 assert h(sys.argv[2].encode())==spec['inputsSHA256']
 assert inputs['schema']=='pinkha-document-filename-core12-source-inputs/1' and inputs['source']==OLD
 assert len(inputs['files'])==21 and len(inputs['referenceInputs'])==71
 assert len(inputs['packageTree'])==spec['expectedPackageCount']==300
 assert h(json.dumps(inputs['packageTree'],sort_keys=True,separators=(',',':')).encode())==spec['expectedPackageTreeSHA256']
 assert set(inputs['files'])==set(OWN_PRODUCT_FILES)|{n for n in inputs['files'] if n.startswith(PRODUCT_DOCS)}
 assert sum(v['bytes'] for v in inputs['referenceInputs'].values())==239563156
 assert fs(P('/Users/m1/AGENTS.md'))=='5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc'
 ap=BASELINE/DOCS/'canonical-phase-accounting-r2.py'
 assert fs(ap)=='77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6'
 sp=importlib.util.spec_from_file_location('phase_accounting',ap);a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
 result['proofs']=a.validate_proofs(ap.parent/'canonical-phase-proof-inputs')
 dk=['estimate_incremental_bytes','estimatedIncrementalBytes','estimated_incremental_bytes','diskBudgetBytes','incremental_bytes']
 mk=['estimate_incremental_memory_bytes','estimate_memory_bytes','estimatedMemoryBytes','estimated_memory_bytes','memoryBudgetBytes','memory_bytes','ram_bytes']
 held=[];closed=[];disk=memory=0
 for p in sorted(P('/Users/m1/.local/state/mac-storage/leases').glob('*.json')):
  raw=p.read_bytes();v=json.loads(raw);digest=h(raw);c=a.classify_resource_phase(v,str(p),digest)
  row={'path':str(p),'sha256':digest,'record':v,'classification':c}
  if c['terminal']:closed.append(row);continue
  fields=[k for k in dk if k in v];mf=[k for k in mk if k in v]
  device=(v.get('schema')=='cherri-app109-owned-device-reservation/1' and v.get('exclusiveDeviceScope') is True and v.get('uuid')=='FA7778D8-CC73-45AA-9385-C31E2073E312' and v.get('runtime')=='com.apple.CoreSimulator.SimRuntime.iOS-27-2' and v.get('workspace')=='/Users/m1/builds/cherri-complete202-final-20261202-01/source')
  assert fields or device,('unknown live allocation',str(p))
  for k in fields+mf:assert isinstance(v[k],int) and not isinstance(v[k],bool) and v[k]>=0,(str(p),k)
  db=max([v[k] for k in fields],default=0);mb=max([v[k] for k in mf],default=0)
  row.update(diskBytes=db if fields else 'UNKNOWN_PROTECTED_DEVICE',memoryBytes=mb if mf else 'UNKNOWN',ownerAndUIObligationsReleased=False)
  held.append(row);disk+=db;memory+=mb
  assert v.get('workspace') not in (str(BASE),str(BASELINE),str(REPO),str(ORIGINAL_REFERENCE),str(ACCEPTED_CANDIDATE),str(PUNCTUATION_SOURCE)),('same source workspace held',str(p))
 free=shutil.disk_usage(BASE).free
 mp=owned(['/usr/bin/memory_pressure','-Q']).decode();hw=int(owned(['/usr/sbin/sysctl','-n','hw.memsize']).decode())
 pct=int(re.search(r'System-wide memory free percentage:\s*(\d+)%',mp).group(1));available=hw*pct//100
 peers=spec['peers'];assert len(peers)==3
 expectedPeers={'agent-47d24eb4e77347f6a89ad79ed46edd17':(256*1024**2,256*1024**2),
 'agent-3f0aa566e5f5467cb3a39b8f30884658':(64*1024**2,256*1024**2),
 'agent-30674a23edc04dc3b3771c6d255c64dd':(576*1024**2,1792*1024**2)}
 assert {p['agent_id']:(p['diskBytes'],p['memoryBytes']) for p in peers}==expectedPeers
 pendingDisk=pendingMemory=0
 for peer in peers:
  matches=[r for r in held if r['record'].get('agent_id')==peer['agent_id'] and r['record'].get('conversation_id')=='conv-255b921ab603498188a57fe1ea49dfdb']
  peer['matchedLeasePaths']=[r['path'] for r in matches]
  peer['pendingDisk']=max(0,peer['diskBytes']-sum(r['diskBytes'] for r in matches if isinstance(r['diskBytes'],int)))
  peer['pendingMemory']=max(0,peer['memoryBytes']-sum(r['memoryBytes'] for r in matches if isinstance(r['memoryBytes'],int)))
  pendingDisk+=peer['pendingDisk'];pendingMemory+=peer['pendingMemory']
 requiredDisk=disk+pendingDisk+SOURCE_DISK+4*1024**3
 requiredMemory=memory+pendingMemory+LIMIT+int(1.5*1024**3)
 result['admission']={'at':now(),'freeDisk':free,'requiredDisk':requiredDisk,'availableMemory':available,'requiredMemory':requiredMemory,
  'memoryPressure':mp,'held':held,'closedFinitePhases':closed,'peers':peers,'unknownOwnerAndDeviceHoldsRetained':True,'processCountsAreAdmissionGates':False}
 assert free>=requiredDisk and available>=requiredMemory,'source admission refused before Git mutation'
 rootBefore=snapshot(ROOT,root=True);baselineBefore=snapshot(BASELINE)
 referenceBefore=reference_source_snapshot();references=reference_inputs();acceptedBefore=accepted_candidate_snapshot();punctuationBefore=punctuation_source_snapshot()
 assert rootBefore['head']==NEW and h(base64.b64decode(rootBefore['status']))=='3852ef91bbcba5f1bd20479010c7911185a6e10cac5f31082696dc3c819e79b3'
 assert baselineBefore['head']==BASELINE_HEAD and baselineBefore['status']==''
 originalInputs=json.loads((BASE/'baseline-r1/inputs-after.json').read_bytes())
 assert len(originalInputs)==289
 baselinePackageBefore=package_map(BASELINE)
 assert {n:{k:v[k] for k in ('bytes','sha256')} for n,v in baselinePackageBefore.items()}==originalInputs
 for path,digest in spec['previousEvidence'].items():assert fs(P(path))==digest,(path,'previous evidence changed')
 origin=git('remote','get-url','origin',where=BASELINE).decode().strip()
 assert origin in ('https://github.com/davidpovarsky/anytype-swift.git','https://github.com/davidpovarsky/anytype-swift','git@github.com:davidpovarsky/anytype-swift.git','ssh://git@github.com/davidpovarsky/anytype-swift.git'),'existing origin is outside the exact allowed original repository routes'
 result['originalOriginSHA256']=h(origin.encode())
 objectStores=[]
 for original in (BASELINE,ROOT,ORIGINAL_REFERENCE,ACCEPTED_CANDIDATE,PUNCTUATION_SOURCE):
  q=P(git('rev-parse','--path-format=absolute','--git-path','objects',where=original).decode().strip()).resolve()
  assert q.is_dir() and q.is_absolute() and str(q).startswith('/Users/m1/')
  if str(q) not in objectStores:objectStores.append(str(q))
 heldLock=(BASE/'coordination/document-filename-core12-source-mutation.lock').open('a+')
 fcntl.flock(heldLock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
 lease={'schema':'pinkha-document-filename-core12-source-phase/1','state':'running','workspace':str(REPO),
  'pid':os.getpid(),'pgid':os.getpgrp(),'started':now(),'agent_id':'agent-ebb7b5e133444fe2b05edab1e3730b6d',
  'conversation_id':'conv-255b921ab603498188a57fe1ea49dfdb','estimate_incremental_bytes':SOURCE_DISK,
  'estimate_incremental_memory_bytes':LIMIT,'nativeInvocations':0,'closure_pending':True,'closure_state':'pending'}
 write_new(LEASE,(json.dumps(lease,indent=2,sort_keys=True)+'\n').encode());result['leaseCreated']=True
 write_new(STAGE,actualSource);write_new(SPEC_PATH,sys.argv[1].encode());write_new(INPUT_PATH,sys.argv[2].encode())
 result.update(status='SOURCE_STAGE_RUNNING',rootBefore=rootBefore,baselineBefore=baselineBefore,baselinePackageBefore=baselinePackageBefore,originalReferenceBefore=referenceBefore,acceptedCandidateBefore=acceptedBefore,punctuationBefore=punctuationBefore,referenceInputs=references)
 # Fresh own Git store; existing original object stores are READ-ONLY alternates.
 # No source worktree, ref, index, config, native cache or artifact is changed in either original repository.
 git('init',str(REPO),where=BASE);result['sourceCreated']=True
 write_new(REPO/'.git/objects/info/alternates',(''.join(q+'\n' for q in objectStores)).encode())
 result['readOnlyAlternateObjectStores']=objectStores
 stage_git('config','remote.origin.url',origin)
 stage_git('config','remote.origin.fetch','+refs/heads/'+BRANCH+':refs/remotes/origin/'+BRANCH)
 remoteBefore=stage_git('ls-remote','origin','refs/heads/'+BRANCH,network=True).decode()
 assert remoteBefore.split()[0]==OLD,'own public reference branch changed before this one attempt'
 # Explicit immutable source acquisition in the NEW object store only. Lazy fetching stays disabled.
 stage_git('fetch','--no-tags','--no-write-fetch-head','--filter=blob:none','origin',OLD,network=True)
 assert stage_git('rev-parse',OLD+'^{commit}').decode().strip()==OLD
 assert stage_git('rev-parse',NEW+'^{commit}').decode().strip()==NEW
 materialized=[]
 for name,row in sorted(inputs['files'].items()):
  safe_rel(name);b=row['content'].encode();assert len(b)==row['bytes'] and h(b)==row['sha256'] and blob(b)==row['gitBlob']
  assert stage_git('rev-parse',OLD+':'+name).decode().strip()==row['gitBlob']
  oid=owned(['git','-c','core.fsmonitor=false','-c','protocol.allow=never','-C',str(REPO),'hash-object','-w','--stdin'],b).decode().strip()
  assert oid==row['gitBlob'] and stage_git('cat-file','blob',oid)==b
  materialized.append({k:v for k,v in row.items() if k!='content'}|{'path':name})
 assert set(OWN_PRODUCT_FILES)<=set(inputs['files']) and WRITER not in inputs['files'] and CONTEXT not in inputs['files']
 # Seed only the NEW object store from all71 immutable original reference bytes.
 # Their original34/37 provenance stays unchanged; qualified Root already tracks all71.
 for name,row in sorted(references.items()):
  assert stage_git('hash-object','-w','--',row['sourcePath']).decode().strip()==row['gitBlob']
 stage_git('config','core.sparseCheckout','true')
 stage_git('config','core.sparseCheckoutCone','false')
 sparse='/Modules/PinkhaKit/\n/'+PRODUCT_DOCS+'\n/'+DOCS+'canonical-phase-accounting-r2.py\n/'+DOCS+'canonical-phase-proof-inputs/\n'+''.join('/'+name+'\n' for name in sorted(set(references)|set(OWN_PRODUCT_FILES)))
 write_new(REPO/'.git/info/sparse-checkout',sparse.encode())
 stage_git('checkout','-b',BRANCH,OLD)
 assert stage_git('status','--porcelain=v1','-z','--untracked-files=all')==b''
 for n,d in spec['protectedHashes'].items():assert fs(REPO/safe_rel(n))==d,(n,'pre-merge')
 # Source0852 is the exact published normal two-commit filename child of Root83eac.
 # Freeze that immutable product commit from its fixed own branch; no merge, commit or public push.
 newHead=stage_git('rev-parse','HEAD').decode().strip();assert newHead==OLD
 parents=stage_git('show','-s','--format=%P',newHead).decode().split();assert parents==['c4e644ee051470ceaecaa54d88cac51769b54ab5']
 assert stage_git('show','-s','--format=%P',parents[0]).decode().split()==[NEW]
 changed=stage_git('diff','--name-status','-z',NEW,newHead).decode().split('\0');assert changed[-1]=='';changed=changed[:-1]
 assert len(changed)==42
 expectedChanges={n:('M' if n=='Anytype/Sources/Pinkha/Authoring/Export/PinkhaNativeDocumentExporter.swift' else 'A') for n in inputs['files']}
 assert {changed[i+1]:changed[i] for i in range(0,len(changed),2)}==expectedChanges
 finalChanged=[changed[i+1] for i in range(0,len(changed),2)];assert set(finalChanged)==set(inputs['files'])
 package=package_map(REPO);rootPackageTree=tree_map(ROOT,NEW)
 assert len(rootPackageTree)==298 and len(package)==300 and set(package)==set(rootPackageTree)|set(PACKAGE_ADDITIONS)
 assert {n:{'bytes':v['bytes'],'gitBlob':v['gitBlob']} for n,v in package.items()}=={n:{k:v[k] for k in ('bytes','gitBlob')} for n,v in inputs['packageTree'].items()}
 for n,row in package.items():
  if n not in PACKAGE_ADDITIONS:assert rootPackageTree[n]==row['gitBlob'],(n,'qualified Root package parity')
 for n,d in spec['protectedHashes'].items():assert package[n]['sha256']==d,(n,'frozen source')
 for n,d in spec['ownProductHashes'].items():assert fs(REPO/safe_rel(n))==d,(n,'exact own product source')
 verifiedReferences=verify_tracked_references(references)
 assert stage_git('status','--porcelain=v1','-z','--untracked-files=all')==b''
 result['sourceGrowthObservations'].append(source_growth())
 remoteAfter=stage_git('ls-remote','origin','refs/heads/'+BRANCH,network=True).decode();assert remoteAfter==remoteBefore
 rootAfter=snapshot(ROOT,root=True);baselineAfter=snapshot(BASELINE);baselinePackageAfter=package_map(BASELINE)
 referenceAfter=reference_source_snapshot();acceptedAfter=accepted_candidate_snapshot();punctuationAfter=punctuation_source_snapshot()
 assert referenceAfter==referenceBefore and reference_inputs()==references and acceptedAfter==acceptedBefore and punctuationAfter==punctuationBefore
 assert rootAfter==rootBefore and baselineAfter==baselineBefore and baselinePackageAfter==baselinePackageBefore
 assert not ACTIVE and all(not v['groupObservationAfterRetirement'] for v in RETIRED.values())
 result.update(status='SOURCE_FROZEN_PUBLISHED_COMMIT',newSource=newHead,parents=parents,changedFromQualifiedRoot=finalChanged,verifiedTrackedReferences=verifiedReferences,referenceCount=71,referenceBytes=239563156,originalReferenceAfter=referenceAfter,acceptedCandidateAfter=acceptedAfter,punctuationAfter=punctuationAfter,publicRefMutation=False,
  sourceCount=len(package),sourceManifest=package,exactProtectedHashes=spec['protectedHashes'],materializedOwnGitObjects=materialized,
  publicBefore=remoteBefore,publicAfter=remoteAfter,rootAfter=rootAfter,baselineAfter=baselineAfter,
  baselinePackageAfter=baselinePackageAfter,oldNativeCacheNotAccessed=True)
 code=0
except BaseException as error:
 result.update(status='SOURCE_STAGE_FAILED' if result['sourceCreated'] else 'SOURCE_NO_DISPATCH',error=repr(error))
 code=125
finally:
 signal.setitimer(signal.ITIMER_REAL,0)
 closed=not ACTIVE and all(not v.get('groupObservationAfterRetirement') for v in RETIRED.values())
 if lease is not None:
  lease.update(state='finished' if closed else 'running',closure_pending=not closed,
   closure_state='verified' if closed else 'pending',exit=code,sourceStatus=result['status'],finished=now() if closed else None)
  LEASE.write_text(json.dumps(lease,indent=2,sort_keys=True)+'\n')
 if heldLock is not None:fcntl.flock(heldLock.fileno(),fcntl.LOCK_UN);heldLock.close()
 result.update(finished=now(),ownActiveCount=len(ACTIVE),ownRetired=RETIRED,kernelSelfPeak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
  ownGitPeak=CHILD_MAX_RSS,seconds=time.monotonic()-START,allOwnChildGroupsClosed=closed,
  lease={'path':str(LEASE),'sha256':raw_sha(LEASE)} if LEASE.exists() else None)
 with OUT.open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2,sort_keys=True);f.write('\n')
 print(json.dumps({'status':result['status'],'nativeExecuted':False,'newSource':result.get('newSource'),'sourceCount':result.get('sourceCount'),
  'error':result.get('error'),'receipt':str(OUT),'bytes':OUT.stat().st_size,'sha256':raw_sha(OUT),
  'active':len(ACTIVE),'retired':len(RETIRED),'allOwnChildGroupsClosed':closed,'lease':result['lease'],'controllerExit':code}),flush=True)
sys.exit(code)
