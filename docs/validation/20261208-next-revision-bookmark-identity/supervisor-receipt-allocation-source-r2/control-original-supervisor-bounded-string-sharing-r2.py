#!/usr/bin/env python3
"""Finite Linux source controls for the original supervisor's receipt lifetime.
Only extracted reconcile() bodies execute. No original module, Mac, SSH,
compiler, test runner, cache, lease or Native command is invoked.
"""
import ast,copy,datetime,gc,hashlib,json,os,pathlib,resource,signal,subprocess,sys,time,tracemalloc,types
D=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1/supervisor-receipt-allocation-source-r2")
A=D.parent
N=A/'native-retained-controls-r1'
ORIGINAL=N/'baseline/outer/remote_supervisor.py'
DERIVATIVE=D/'remote_supervisor.receipt-string-sharing.py'
RAW=N/'baseline/actual-outcome-intake-r1/complete-raw-read-r1/decoded-private-originals-r1'
NATIVE=RAW/'026-receipt.json'
LEASE=RAW/'034-pinkha-next-revision-bookmark-255b921a-bookmark-baseline-r1-20261208.json'
BOUND={
 str(ORIGINAL):"42648cfba6a2c65e0dac620f74b4d8c9e8d3b0710c9fe532cab0faabab294519",
 str(DERIVATIVE):"c9e3505a7e8fddd27064a66515c20d76a4903348fdf3a1e8c7bfbdd46a350be5",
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
def context(path, replacements=None):
 replacements={} if replacements is None else replacements
 regular_calls=[]
 def regular(remote,maximum):
  local={str(PHASE/'receipt.json'):NATIVE,str(INNER):LEASE}[str(remote)]
  b=replacements[str(remote)] if str(remote) in replacements else checked(local)
  assert len(b)<=maximum
  regular_calls.append(dict(remote=str(remote),originalLocal=str(local),bytes=len(b)))
  return b
 def sha(remote):
  return {str(CONTROL/'run_original_revision_bookmarks.py'):CSHA,str(CONTROL/'native-spec.json'):SSHA,str(CONTROL/'root-allocation.json'):ASHA}[str(remote)]
 namespace=dict(regular=regular,json=json,MIB=MIB,PHASE=PHASE,AGENT='agent-e5f3e53795564c35a8d9e0db3f7368b4',
  CONVERSATION='conv-255b921ab603498188a57fe1ea49dfdb',RUN='chat-3c33b21eeb3f4aae90058dc1f3074308',
  args=types.SimpleNamespace(source='83eac610282470663ef9ae493070ee4576f07d49',attempt='bookmark-baseline-r1-20261208',
   allocation_plan_sha256=ASHA,allocation_plan=str(CONTROL/'root-allocation.json')),
  CONTROLLER_SHA=CSHA,SOURCE_SPEC_SHA=SSHA,p=types.SimpleNamespace(pid=94311,returncode=1),WORK=WORK,r={},
  hashlib=hashlib,sys=sys,os=types.SimpleNamespace(path=types.SimpleNamespace(lexists=lambda p: str(p)==str(INNER))),
  INNER_LEASE=INNER,sha=sha,CONTROLLER=CONTROL/'run_original_revision_bookmarks.py',SOURCE_SPEC=CONTROL/'native-spec.json')
 exec(compile(function_body(path),str(path)+':reconcile','exec'),namespace)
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
 ns=dict(regular=lambda p,n:raw,PHASE=PHASE,MIB=MIB,json=json,hashlib=hashlib,sys=sys)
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
output=D/'actual-original-bounded-string-sharing-controls-r2.json'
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
assert saved>=MIB,(saved,NATIVE.stat().st_size)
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
   ns=dict(regular=lambda p,n:raw,PHASE=PHASE,MIB=MIB,json=json,hashlib=hashlib,sys=sys)
   exec(compile("def decode_only():\n"+prefix+"    return v\n",str(path)+':sharing-values','exec'),ns)
   v=ns['decode_only']()
   assert type(v) is dict and type(v['left']) is dict and type(v['left']['a']) is list
   v['left']['a'].append('left-only');v['left']['a'][1].append('nested-left-only')
   assert v['right']['a']==['same',['same']]
   alias_checks.append(True)
 sharing.append(dict(label=label,rawBytes=len(raw),outcomes=outcomes,distinctMutableContainersPreserved=alias_checks))

after={p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest() for p in BOUND}
assert before==after
proof=dict(schema="pinkha.bookmark-original-supervisor-bounded-string-sharing-controls/1",atUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 status="PASS",actualLinuxOnly=True,originalModuleNeverExecuted=True,macActions=0,nativeActions=0,sourceInputs=BOUND,
 allocationMeasurements=measurements,tracedPeakBytesSaved=saved,completeObjectAndSupervisorResultEquivalent=True,
 actualNativeReceiptBytes=NATIVE.stat().st_size,actualOriginalMacWrapperPeakBytes=31686656,unchangedMacGuardBytes=24*MIB,
 macPeakAfterChange=None,macGuardPassAfterChange=None,macPeakCausality="The original complete JSON allocates repeated equal string values. Bounded immutable sharing reduces actual GCP traced allocations without changing the complete decoded value or any validation. No post-change Mac measurement exists; the complete 24 MiB gate remains unqualified.",
 negativeControls=rows,encodingControls=encodings,sharingControls=sharing,ownedChildClosure=closure,allOriginalInputsUnchanged=before==after,
 originalBookmarkBaseline15=dict(passed=13,failed=2,skipped=0,assertionFailures=8),originalOuterExit1Retained=True,comparisonQualified=False)
raw=(json.dumps(proof,indent=2,sort_keys=True)+'\n').encode()
with output.open('xb') as f:f.write(raw)
print(json.dumps(dict(path=str(output),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
 tracedPeaks=[x['tracedPeakBytes'] for x in measurements],savedBytes=saved,
 negatives=len(rows),encodingCases=len(encodings),sharingCases=len(sharing),childrenClosed=len(closure),macGuardPass=None)))
