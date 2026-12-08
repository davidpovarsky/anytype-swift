#!/usr/bin/env python3
"""Finite Linux source controls for the original supervisor's receipt lifetime.
Only extracted reconcile() bodies execute. No original module, Mac, SSH,
compiler, test runner, cache, lease or Native command is invoked.
"""
import ast,copy,datetime,gc,hashlib,json,os,pathlib,resource,signal,subprocess,sys,time,tracemalloc,types
D=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/supervisor-receipt-memory-source-r1")
A=D.parent
ORIGINAL=A/'native-outer-r7-protoc-extraction-candidate/candidate/remote_supervisor.py'
DERIVATIVE=D/'remote_supervisor.memory-lifetime.py'
RAW=A/'candidate-r5-actual-outcome-intake-r1/raw-originals'
NATIVE=RAW/'177-receipt.json'
LEASE=RAW/'196-pinkha-next-anytypecore-cohort40-255b921a-core40-candidate-r5-20261208.json'
BOUND={
 str(ORIGINAL):"935c5898dd70b6e272e9dfb24c132c2b5996320ea4c20fbf5710721369275125",
 str(DERIVATIVE):"9bb3a113b3ea5a807d0384c6fcb06786cfe37aa10f1160c65bcfb613fa536a9a",
 str(NATIVE):"4e425e6f55d44ee30c85a518f17d0c8dfcee41d1d175adf4d0cefdcba88742ef",
 str(LEASE):"69c38dfec31cdd37c84527a08bf07e4c1b8f78d764af6e401d8fff7909fb012a"
}
MIB=1024**2
WORK=pathlib.Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-candidate-r5-255b921a")
CONTROL=pathlib.Path("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/candidate-r5")
PHASE=CONTROL/'evidence/core40-candidate-r5-20261208'
INNER=pathlib.Path("/Users/m1/.local/state/mac-storage/leases/pinkha-next-anytypecore-cohort40-255b921a-core40-candidate-r5-20261208.json")
CSHA="bf0eedac2c50d5d75503c46a0ad8836dd8d1df27fd1a1222f9d9d5166cd55db8"
SSHA="261fb15736593db29289111f759d1ec908fd508102f273cb248e8c8acc557763"
ASHA="fb778455b30863c3cb066bfa6ce35aa39b3fabbf56cdfc6e3d80283e0690c681"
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
  return {str(CONTROL/'run_original_anytypecore_cohort.py'):CSHA,str(CONTROL/'native-spec.json'):SSHA,str(CONTROL/'root-allocation.json'):ASHA}[str(remote)]
 namespace=dict(regular=regular,json=json,MIB=MIB,PHASE=PHASE,AGENT='agent-e5f3e53795564c35a8d9e0db3f7368b4',
  CONVERSATION='conv-255b921ab603498188a57fe1ea49dfdb',RUN='chat-3c33b21eeb3f4aae90058dc1f3074308',
  args=types.SimpleNamespace(source='0af837576d9632f208adab56ce87892be64113cc',attempt='core40-candidate-r5-20261208',
   allocation_plan_sha256=ASHA,allocation_plan=str(CONTROL/'root-allocation.json')),
  CONTROLLER_SHA=CSHA,SOURCE_SPEC_SHA=SSHA,p=types.SimpleNamespace(pid=83340,returncode=0),WORK=WORK,r={},
  hashlib=hashlib,os=types.SimpleNamespace(path=types.SimpleNamespace(lexists=lambda p: str(p)==str(INNER))),
  INNER_LEASE=INNER,sha=sha,CONTROLLER=CONTROL/'run_original_anytypecore_cohort.py',SOURCE_SPEC=CONTROL/'native-spec.json')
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
 ns=dict(regular=lambda p,n:raw,PHASE=PHASE,MIB=MIB,json=json,hashlib=hashlib)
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
output=D/'actual-original-reconcile-lifetime-controls-r1.json'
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
assert saved>=NATIVE.stat().st_size-65536,(saved,NATIVE.stat().st_size)
native=json.loads(checked(NATIVE));lease=json.loads(checked(LEASE))
assert digest_object(native)==measurements[0]['fullReturnedObjectSHA256']
negative=[
 ('receipt-agent',('agent_id',),'agent-incorrect','receipt'),
 ('command-closure',('commands',0,'closureVerified'),False,'receipt'),
 ('command-unknown-launch',('commands',0,'launchIdentityUnknown'),True,'receipt'),
 ('complete-archive-readback',('completeCustody','allMembersReadBack'),False,'receipt'),
 ('complete-live-tree',('completeCustody','liveTreesStable'),False,'receipt'),
 ('native-acceptance',('nativeAcceptance',),False,'receipt'),
 ('source-count',('sourceInputCount',),71,'receipt'),
 ('full-test-count',('actualCases','counts','totalTestCount'),39,'receipt'),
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
after={p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest() for p in BOUND}
assert before==after
proof=dict(schema="pinkha.core40-original-supervisor-receipt-lifetime-controls/1",atUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 status="PASS",actualLinuxOnly=True,originalModuleNeverExecuted=True,macActions=0,nativeActions=0,sourceInputs=BOUND,
 allocationMeasurements=measurements,tracedPeakBytesSaved=saved,completeObjectAndSupervisorResultEquivalent=True,
 actualNativeReceiptBytes=NATIVE.stat().st_size,actualOriginalMacWrapperPeakBytes=34275328,unchangedMacGuardBytes=24*MIB,
 macPeakAfterChange=None,macGuardPassAfterChange=None,macPeakCausality="The redundant simultaneous bytes+text allocation is proven and removed. No post-change Mac measurement exists; this does not establish that the complete supervisor fits 24 MiB.",
 negativeControls=rows,encodingControls=encodings,ownedChildClosure=closure,allOriginalInputsUnchanged=before==after,
 originalActualNative40PassRetained=True,originalOuterExit1Retained=True,comparisonQualified=False)
raw=(json.dumps(proof,indent=2,sort_keys=True)+'\n').encode()
with output.open('xb') as f:f.write(raw)
print(json.dumps(dict(path=str(output),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
 tracedPeaks=[x['tracedPeakBytes'] for x in measurements],savedBytes=saved,
 negatives=len(rows),encodingCases=len(encodings),childrenClosed=len(closure),macGuardPass=None)))
