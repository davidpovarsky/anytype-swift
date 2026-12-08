#!/usr/bin/env python3
"""Finite Linux source controls for the original supervisor's receipt lifetime.
Only extracted original reconcile()/regular() bodies execute. No original module, Mac, SSH,
compiler, test runner, cache, lease or Native command is invoked.
"""
import ast,copy,datetime,gc,hashlib,json,os,pathlib,resource,signal,stat,subprocess,sys,time,tracemalloc,types
D=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/engine-root-supervisor-anonymous-buffer-source-peer-r1")
A=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1")
N=A/'native-retained-controls-r1'
ORIGINAL=A/'supervisor-receipt-allocation-source-r2/remote_supervisor.receipt-string-sharing.py'
DERIVATIVE=D.parent/'root-supervisor-receipt-allocation-source-r3/remote_supervisor.receipt-anonymous-buffer.py'
RAW=N/'baseline/actual-outcome-intake-r1/complete-raw-read-r1/decoded-private-originals-r1'
NATIVE=RAW/'026-receipt.json'
LEASE=RAW/'034-pinkha-next-revision-bookmark-255b921a-bookmark-baseline-r1-20261208.json'
BOUND={
 str(ORIGINAL):"c9e3505a7e8fddd27064a66515c20d76a4903348fdf3a1e8c7bfbdd46a350be5",
 str(DERIVATIVE):"8782c23919816b4466b9f50fac41ca9dbabf8e5368f2e8f8779aa1823778d80a",
 str(NATIVE):"ab442b8639eb8d0484dd6269b7f91a44f606c31c5530cdde8e2eb7181808d7bf",
 str(LEASE):"75d94a63fdc5f57ad284f9195bd00aaa0caa7562283640f8b0b85d1a9cf2cd6d"
}
MIB=1024**2
WORK=pathlib.Path("/Users/m1/builds/pinkha-next-revision-bookmark-identity-baseline-r1-255b921a")
CONTROL=pathlib.Path("/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/baseline-r1")
PHASE=CONTROL/'evidence/bookmark-baseline-r1-20261208'
INNER=pathlib.Path("/Users/m1/.local/state/mac-storage/leases/pinkha-next-revision-bookmark-255b921a-bookmark-baseline-r1-20261208.json")
CSHA="408fd37dbf8e386e66a2bf0e73c67c94684d7b2d75164c293eca963b70ff3781"
SSHA="2de8260c7f5adb383ef9f5a427d6f0603819dca014965c9204a3d42671f54009"
ASHA="cd6b19c0c79830fe3a6145beb8784448a00ad5ea607de1952e1c763c1b486d8a"
assert sys.platform=="linux"
def checked(path):
 b=path.read_bytes()
 assert hashlib.sha256(b).hexdigest()==BOUND[str(path)]
 return b
def digest_object(v):
 return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()
def function_body(path):
 text=checked(path).decode()
 lines=text.splitlines(keepends=True)
 node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='reconcile')
 return ''.join(lines[node.lineno-1:node.end_lineno])
# This adapter changes only GCP fixture paths. str() retains the exact canonical
# Mac input identity inside original JSON validations; actual stat/open/read/fstat
# operate on newly owned regular files, chowned 501, in this peer's own directory.
# No original source module, mutable historical file or Mac path is executed.
_fixture_events=[]
def install_fixture(path,raw):
 path=pathlib.Path(path)
 assert path.is_relative_to(D/'owned-control-fixtures')
 path.parent.mkdir(parents=True,exist_ok=True)
 if os.path.lexists(path):
  st=path.lstat()
  assert stat.S_ISREG(st.st_mode) and not path.is_symlink() and st.st_uid==501
 with path.open('wb' if path.exists() else 'xb') as handle:handle.write(raw)
 os.chown(path,501,-1)
 assert path.read_bytes()==raw
 return path

class FixtureFile:
 def __init__(self,handle,owner):
  self.handle=handle;self.owner=owner
 def __enter__(self):
  self.handle.__enter__();return self
 def __exit__(self,*args):
  try:return self.handle.__exit__(*args)
  finally:
   self.owner.events.append({'event':'fileClosed','closed':self.handle.closed})
   if self.owner.after_close:self.owner.after_close(self)
 def fileno(self):return self.handle.fileno()
 def readinto(self,target):
  if self.owner.chunk is None:count=self.handle.readinto(target)
  else:
   with target[:self.owner.chunk] as part:count=self.handle.readinto(part)
  self.owner.events.append({'event':'readinto','count':count,'requested':len(target)})
  if self.owner.after_read:self.owner.after_read(self,count)
  return count

class FixturePath:
 def __init__(self,canonical,local,events=None,chunk=None,before_open=None,after_read=None,after_close=None):
  self.canonical=pathlib.Path(canonical);self.local=pathlib.Path(local)
  self.events=[] if events is None else events
  self.chunk=chunk;self.before_open=before_open;self.after_read=after_read;self.after_close=after_close
 def __str__(self):return str(self.canonical)
 def __fspath__(self):return str(self.local)
 def __eq__(self,other):
  return isinstance(other,FixturePath) and self.canonical==other.canonical and self.local==other.local
 def lstat(self):
  value=self.local.lstat()
  self.events.append({'event':'lstat','dev':value.st_dev,'ino':value.st_ino,'size':value.st_size,
   'mtime_ns':value.st_mtime_ns,'ctime_ns':value.st_ctime_ns,'uid':value.st_uid,'mode':value.st_mode})
  return value
 def is_symlink(self):return self.local.is_symlink()
 def resolve(self):
  resolved=self.local.resolve()
  return self if resolved==self.local else resolved
 def read_bytes(self):return self.local.read_bytes()
 def open(self,*args,**kwargs):
  if self.before_open:self.before_open(self)
  return FixtureFile(self.local.open(*args,**kwargs),self)

class FixturePhase:
 def __init__(self,receipt):self.receipt=receipt
 def __str__(self):return str(PHASE)
 def __truediv__(self,name):
  assert name=='receipt.json'
  return self.receipt

def regular_body(path):
 text=checked(path).decode();lines=text.splitlines(keepends=True)
 node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='regular')
 return ''.join(lines[node.lineno-1:node.end_lineno])

def context(path, replacements=None, receipt_override=None):
 replacements={} if replacements is None else replacements
 fixture_dir=D/'owned-control-fixtures'/str(os.getpid())
 fixture_dir.mkdir(parents=True,exist_ok=True)
 regular_calls=[]
 receipt_raw=replacements[str(PHASE/'receipt.json')] if str(PHASE/'receipt.json') in replacements else checked(NATIVE)
 lease_raw=replacements[str(INNER)] if str(INNER) in replacements else checked(LEASE)
 receipt_local=install_fixture(fixture_dir/'receipt.json',receipt_raw)
 lease_local=install_fixture(fixture_dir/'lease.json',lease_raw)
 receipt=receipt_override or FixturePath(PHASE/'receipt.json',receipt_local)
 inner=FixturePath(INNER,lease_local)
 mapping={str(PHASE/'receipt.json'):receipt,str(INNER):inner}
 def original_path(value):
  if isinstance(value,FixturePath):return value
  return mapping.get(str(value),pathlib.Path(value))
 def sha(remote):
  return {str(CONTROL/'run_original_revision_bookmarks.py'):CSHA,str(CONTROL/'native-spec.json'):SSHA,str(CONTROL/'root-allocation.json'):ASHA}[str(remote)]
 namespace=dict(json=json,MIB=MIB,PHASE=FixturePhase(receipt),AGENT='agent-e5f3e53795564c35a8d9e0db3f7368b4',
  CONVERSATION='conv-255b921ab603498188a57fe1ea49dfdb',RUN='chat-3c33b21eeb3f4aae90058dc1f3074308',
  args=types.SimpleNamespace(source='83eac610282470663ef9ae493070ee4576f07d49',attempt='bookmark-baseline-r1-20261208',
   allocation_plan_sha256=ASHA,allocation_plan=str(CONTROL/'root-allocation.json')),
  CONTROLLER_SHA=CSHA,SOURCE_SPEC_SHA=SSHA,p=types.SimpleNamespace(pid=94311,returncode=1),WORK=WORK,r={},
  hashlib=hashlib,sys=sys,stat=stat,Path=original_path,
  os=types.SimpleNamespace(fstat=os.fstat,path=types.SimpleNamespace(lexists=lambda p: os.path.lexists(os.fspath(p)))),
  INNER_LEASE=inner,sha=sha,CONTROLLER=CONTROL/'run_original_revision_bookmarks.py',SOURCE_SPEC=CONTROL/'native-spec.json')
 exec(compile(regular_body(path),str(path)+':original-regular','exec'),namespace)
 original_regular=namespace['regular']
 def tracked_regular(remote,maximum):
  raw=original_regular(remote,maximum)
  regular_calls.append(dict(remote=str(remote),bytes=len(raw),originalRegularBodyExecuted=True))
  return raw
 namespace['regular']=tracked_regular
 exec(compile(function_body(path),str(path)+':reconcile','exec'),namespace)
 namespace['_receiptFixture']=receipt
 return namespace,regular_calls
def measure(path):
 ns,calls=context(path)
 gc.collect();tracemalloc.start(1)
 started=time.monotonic()
 value=ns['reconcile']()
 current,peak=tracemalloc.get_traced_memory()
 tracemalloc.stop()
 elapsed=time.monotonic()-started
 return dict(path=str(path),sourceSHA256=BOUND[str(path)],pid=os.getpid(),pgid=os.getpgrp(),
  tracedCurrentBytes=current,tracedPeakBytes=peak,elapsedSeconds=elapsed,
  linuxKernelMaxRSSBytes=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)*1024,
  fullReturnedObjectSHA256=digest_object(value),fullSupervisorResultSHA256=digest_object(ns['r']),
  originalReceiptMetadata=ns['r']['innerReceipt'],calls=calls,
  sourceMethodCount=value['tests_run'],closedCommands=ns['r']['originalChildClosureCount'],
  original24MiBMacGuardQualifiedByThisGCPControl=False)
def reject(path,changes):
 ns,_=context(path,changes)
 try:
  ns['reconcile']()
 except (AssertionError,KeyError,json.JSONDecodeError,UnicodeDecodeError) as e:
  return type(e).__name__
 return "ACCEPTED"
def encoding_control(path,raw):
 body=function_body(path)
 prefix=body[body.index('\n')+1:body.index('    assert v["schema"]')]
 ns,_=context(path,{str(PHASE/'receipt.json'):raw})
 try:
  exec(compile("def decode_only():\n"+prefix+"    return v\n",str(path)+':decode-prefix','exec'),ns)
  value=ns['decode_only']()
  return dict(result='ACCEPTED',fullValue=digest_object(value))
 except (json.JSONDecodeError,UnicodeDecodeError) as e:
  return dict(result=type(e).__name__)
if len(sys.argv)==3 and sys.argv[1]=='--measure':
 assert sys.argv[2] in ('original','derivative')
 resource.setrlimit(resource.RLIMIT_AS,(128*MIB,128*MIB))
 signal.alarm(20)
 print(json.dumps(measure(ORIGINAL if sys.argv[2]=='original' else DERIVATIVE),sort_keys=True),flush=True)
 sys.exit(0)
assert len(sys.argv)==1
resource.setrlimit(resource.RLIMIT_AS,(256*MIB,256*MIB))
signal.alarm(55)
output=D/'actual-original-anonymous-buffer-controls-r1.json'
assert not output.exists()
before={p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest() for p in BOUND}
assert before==BOUND
measurements=[];closure=[]
for mode in ('original','derivative'):
 p=subprocess.Popen([sys.executable,str(pathlib.Path(__file__).resolve()),'--measure',mode],
  stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
 try:
  stdout,stderr=p.communicate(timeout=23)
 except BaseException:
  if p.poll() is None:os.killpg(p.pid,signal.SIGKILL)
  p.wait(timeout=3)
  raise
 assert len(stdout)+len(stderr)<MIB and p.returncode==0 and not stderr,(mode,p.returncode,stderr.decode())
 v=json.loads(stdout);assert v['pid']==v['pgid']==p.pid
 observations={}
 for group in (False,True):
  try:(os.killpg if group else os.kill)(p.pid,0);absent=False
  except ProcessLookupError:absent=True
  observations['groupAbsent' if group else 'pidAbsent']=absent
 assert all(observations.values())
 closure.append(dict(mode=mode,pid=p.pid,pgid=p.pid,exit=p.returncode,parentReaped=True,**observations))
 measurements.append(v)
assert measurements[0]['fullReturnedObjectSHA256']==measurements[1]['fullReturnedObjectSHA256']
assert measurements[0]['fullSupervisorResultSHA256']==measurements[1]['fullSupervisorResultSHA256']
saved=measurements[0]['tracedPeakBytes']-measurements[1]['tracedPeakBytes']
# Tracemalloc cannot account for anonymous pages; retain both actual values without
# treating a Python allocation delta as a Mac RSS or whole-supervisor acceptance gate.
native=json.loads(checked(NATIVE));lease=json.loads(checked(LEASE))
assert digest_object(native)==measurements[0]['fullReturnedObjectSHA256']
negative=[
 ('receipt-agent',('agent_id',),'agent-incorrect','receipt'),
 ('command-closure',('commands',0,'closureVerified'),False,'receipt'),
 ('command-unknown-launch',('commands',0,'launchIdentityUnknown'),True,'receipt'),
 ('receipt-inner-children',('innerChildrenClosed',),False,'receipt'),
 ('receipt-all-children',('allActualChildrenClosed',),False,'receipt'),
 ('receipt-closure-pending',('closure_pending',),True,'receipt'),
 ('receipt-controller-binding',('controllerSHA256',),'0'*64,'receipt'),
 ('receipt-source-binding',('source',),'0'*40,'receipt'),
 ('lease-actual-child-closed',('actual_children',0,'historicallyClosed'),False,'lease'),
 ('lease-owned-child-identity',('owned_children',0,'pid'),1,'lease'),
 ('lease-finished-state',('state',),'running','lease')
]
rows=[]
for label,keypath,newvalue,target in negative:
 value=copy.deepcopy(native if target=='receipt' else lease);cursor=value
 for key in keypath[:-1]:cursor=cursor[key]
 cursor[keypath[-1]]=newvalue
 raw=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
 remote=str(PHASE/'receipt.json' if target=='receipt' else INNER)
 outcomes=[reject(path,{remote:raw}) for path in (ORIGINAL,DERIVATIVE)]
 assert outcomes==['AssertionError','AssertionError'],(label,outcomes)
 rows.append(dict(label=label,outcomes=outcomes))
 del value,raw
encodings=[]
payload='{"text":"עברית 😀","array":[1,true,null],"nested":{"x":"\\ud800"}}'
for name in ('utf-8','utf-8-sig','utf-16','utf-16-le','utf-16-be','utf-32','utf-32-le','utf-32-be'):
 raw=payload.encode(name);outcomes=[encoding_control(path,raw) for path in (ORIGINAL,DERIVATIVE)]
 assert outcomes[0]==outcomes[1] and outcomes[0]['result']=='ACCEPTED'
 encodings.append(dict(label=name,outcomes=outcomes))
for name,raw in [('malformed-json',b'{"bad":}'),('trailing-garbage',b'{} x'),('invalid-utf8',b'{"bad":"\xff"}')]:
 outcomes=[encoding_control(path,raw) for path in (ORIGINAL,DERIVATIVE)]
 assert outcomes[0]==outcomes[1] and outcomes[0]['result']!='ACCEPTED'
 encodings.append(dict(label=name,outcomes=outcomes))

# New decoder sharing controls preserve the complete standard-library JSON value,
# including duplicate keys, distinct mutable containers and cache-limit crossings.
sharing=[]
semantic_cases=[
 ('repeated-strings-and-distinct-containers',b'{"left":{"a":["same",["same"]]},"right":{"a":["same",["same"]]}}'),
 ('entry-limit-crossing',json.dumps({"items":["unique-"+str(i) for i in range(9000)],"repeat":["same"]*100}).encode()),
 ('byte-limit-crossing',json.dumps({"items":[str(i)+"-"+"x"*128 for i in range(5000)],"repeat":["same"]*100}).encode()),
 ('oversized-discarded-duplicate-key',b'{"drop":"'+b'x'*(600*1024)+b'","drop":"kept","again":"kept"}'),
 ('original-numeric-and-constant-types',b'{"negativeZero":-0.0,"zero":0,"bool":true,"none":null,"nan":NaN,"positive":Infinity,"negative":-Infinity,"values":["same","same"]}')
]
for label,raw in semantic_cases:
 outcomes=[encoding_control(path,raw) for path in (ORIGINAL,DERIVATIVE)]
 assert outcomes[0]==outcomes[1] and outcomes[0]['result']=='ACCEPTED',(label,outcomes)
 alias_checks=[]
 if label=='repeated-strings-and-distinct-containers':
  for path in (ORIGINAL,DERIVATIVE):
   body=function_body(path);prefix=body[body.index('\n')+1:body.index('    assert v["schema"]')]
   ns,_=context(path,{str(PHASE/'receipt.json'):raw})
   exec(compile("def decode_only():\n"+prefix+"    return v\n",str(path)+':sharing-values','exec'),ns)
   v=ns['decode_only']()
   assert type(v) is dict and type(v['left']) is dict and type(v['left']['a']) is list
   v['left']['a'].append('left-only');v['left']['a'][1].append('nested-left-only')
   assert v['right']['a']==['same',['same']]
   alias_checks.append(True)
 sharing.append(dict(label=label,rawBytes=len(raw),outcomes=outcomes,distinctMutableContainersPreserved=alias_checks))

# Additional controls exercise actual owned GCP file/descriptor boundaries of
# this exact original reconcile body; none rewrites a historical original.
guard_rows=[]
guard_root=D/'owned-control-fixtures'/'boundary'
guard_root.mkdir(parents=True,exist_ok=True)
guard_path=guard_root/'receipt.json'
other=install_fixture(guard_root/'other.json',b'{}')
baseline_raw=checked(NATIVE)
expected_value=digest_object(json.loads(baseline_raw))
def reset_guard():
 if os.path.lexists(guard_path) and guard_path.is_symlink():guard_path.unlink()
 if guard_path.exists():os.chown(guard_path,501,-1)
 return install_fixture(guard_path,baseline_raw)
def run_boundary(label,make,expected):
 reset_guard()
 events=[]
 receipt=make(events)
 ns,_=context(DERIVATIVE,receipt_override=receipt)
 raised_at=None
 try:
  value=ns['reconcile']()
  outcome='ACCEPTED'
 except (AssertionError,json.JSONDecodeError,UnicodeDecodeError) as error:
  outcome=type(error).__name__
  tb=error.__traceback__
  while tb.tb_next is not None:tb=tb.tb_next
  raised_at={'filename':tb.tb_frame.f_code.co_filename,'line':tb.tb_lineno,'message':str(error)}
  assert raised_at['filename']==str(DERIVATIVE)+':reconcile',raised_at
 assert outcome==expected,(label,outcome,expected)
 if outcome=='ACCEPTED':
  assert digest_object(value)==expected_value
  assert ns['r']['innerReceipt']['sha256']==BOUND[str(NATIVE)]
  assert ns['r']['innerReceipt']['bytes']==len(baseline_raw)
 assert all(e['closed'] for e in events if e['event']=='fileClosed'),label
 guard_rows.append(dict(label=label,outcome=outcome,events=events,expected=expected,raisedAt=raised_at,
  finalRegular=guard_path.is_file() and not guard_path.is_symlink(),
  finalBytes=guard_path.lstat().st_size,canonicalReceiptPath=str(PHASE/'receipt.json')))
def ordinary(events,**kw):
 return FixturePath(PHASE/'receipt.json',guard_path,events,**kw)
run_boundary('complete-partial-read-loop',lambda e:ordinary(e,chunk=65536),'ACCEPTED')
assert sum(x['event']=='readinto' for x in guard_rows[-1]['events'])>1
def truncated(events):
 fired=[False]
 def after(handle,count):
  if not fired[0]:
   fired[0]=True
   with guard_path.open('r+b') as target:target.truncate(0)
 return ordinary(events,chunk=65536,after_read=after)
run_boundary('real-truncation-causes-zero-short-read',truncated,'AssertionError')
assert guard_rows[-1]['events'][-2]['count']==0
def replaced_before_open(events):
 def before(path):
  os.replace(other,guard_path)
 return ordinary(events,before_open=before)
run_boundary('opened-descriptor-is-replacement',replaced_before_open,'AssertionError')
other=install_fixture(guard_root/'other.json',b'{}')
def replaced_after_read(events):
 fired=[False]
 def after(handle,count):
  if not fired[0]:
   fired[0]=True;os.replace(other,guard_path)
 return ordinary(events,after_read=after)
run_boundary('pathname-replaced-after-complete-read',replaced_after_read,'AssertionError')
other=install_fixture(guard_root/'other.json',b'{}')
def changed_metadata(events):
 fired=[False]
 def after(handle,count):
  if not fired[0]:
   fired[0]=True
   st=guard_path.stat()
   os.utime(guard_path,ns=(st.st_atime_ns,st.st_mtime_ns+1000000000))
 return ordinary(events,after_read=after)
run_boundary('real-metadata-changed-after-read',changed_metadata,'AssertionError')
def changed_descriptor(events):
 fired=[False]
 def after(handle,count):
  if not fired[0]:
   fired[0]=True
   descriptor=os.open(other,os.O_RDONLY)
   try:os.dup2(descriptor,handle.fileno())
   finally:os.close(descriptor)
 return ordinary(events,after_read=after)
run_boundary('opened-descriptor-changed-with-path-unchanged',changed_descriptor,'AssertionError')
def snapshot_after_close(events):
 def after(handle):
  with guard_path.open('r+b') as target:target.truncate(0)
 return ordinary(events,after_close=after)
run_boundary('validated-private-snapshot-survives-file-truncation-after-close',snapshot_after_close,'ACCEPTED')
assert guard_rows[-1]['finalBytes']==0
def wrong_uid(events):
 os.chown(guard_path,0,-1)
 return ordinary(events)
run_boundary('original-UID501-guard',wrong_uid,'AssertionError')
def symlink_input(events):
 guard_path.unlink();guard_path.symlink_to(other)
 return ordinary(events)
run_boundary('original-nonsymlink-guard',symlink_input,'AssertionError')
def noncanonical_input(events):
 alias=guard_root/'parent-alias'
 if not os.path.lexists(alias):alias.symlink_to(guard_root,target_is_directory=True)
 return FixturePath(PHASE/'receipt.json',alias/'receipt.json',events)
run_boundary('original-resolved-path-guard',noncanonical_input,'AssertionError')
def oversized_input(events):
 with guard_path.open('r+b') as target:target.truncate(16*MIB+1)
 return ordinary(events)
run_boundary('original16MiB-input-ceiling',oversized_input,'AssertionError')
reset_guard()
empty_outcomes=[encoding_control(path,b'') for path in (ORIGINAL,DERIVATIVE)]
assert empty_outcomes==[{'result':'JSONDecodeError'},{'result':'JSONDecodeError'}]
guard_rows.append(dict(label='empty-input-retains-original-JSON-rejection',outcomes=empty_outcomes))
del baseline_raw

after={p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest() for p in BOUND}
assert before==after
proof=dict(schema="pinkha.engine-independent-original-anonymous-buffer-controls/1",atUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 status="PASS",actualLinuxOnly=True,originalModuleNeverExecuted=True,macActions=0,nativeActions=0,sourceInputs=BOUND,
 allocationMeasurements=measurements,tracedPeakBytesSaved=saved,completeObjectAndSupervisorResultEquivalent=True,
 actualNativeReceiptBytes=NATIVE.stat().st_size,actualOriginalMacWrapperPeakBytes=31686656,unchangedMacGuardBytes=24*MIB,
 macPeakAfterChange=25886720,macGuardPassAfterChange=False,macPeakCausality="Root independently measured only original reconcile on Mac at25,886,720B, still above24MiB. These Linux controls execute complete exact reconcile and original regular helpers through owned real-file adapters; they cannot qualify the original Mac whole-supervisor gate.",
 fileBoundaryControls=guard_rows,realOwnedGCPFixturesOnly=True,fixtureUID=501,
 originalControllerSpecAllocationDigestStubBoundary="The original source-control context keeps exact three immutable digest bindings. This is not original Native admission or execution.",
 negativeControls=rows,encodingControls=encodings,sharingControls=sharing,ownedChildClosure=closure,allOriginalInputsUnchanged=before==after,
 originalBookmarkBaseline15=dict(passed=13,failed=2,skipped=0,assertionFailures=8),originalOuterExit1Retained=True,comparisonQualified=False)
raw=(json.dumps(proof,indent=2,sort_keys=True)+'\n').encode()
with output.open('xb') as f:f.write(raw)
print(json.dumps(dict(path=str(output),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
 tracedPeaks=[x['tracedPeakBytes'] for x in measurements],savedBytes=saved,
 negatives=len(rows),encodingCases=len(encodings),sharingCases=len(sharing),fileBoundaries=len(guard_rows),childrenClosed=len(closure),macGuardPass=False)))
