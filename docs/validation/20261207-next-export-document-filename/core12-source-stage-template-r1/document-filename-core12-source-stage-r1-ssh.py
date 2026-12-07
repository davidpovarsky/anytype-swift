#!/usr/bin/env python3
"""One finite isolated original filename Core12 Git source stage; no native or cache mutation."""
import base64,datetime,hashlib,json,os,pathlib,resource,shlex,signal,subprocess,sys,time,traceback,zlib
P=pathlib.Path;MIB=1024**2
BASE=P('/mnt/development/projects/evidence/pinkha-next-255b921a')
DIRECTORY=BASE/'export-document-filename-core12-source-stage-template-r1'
REFERENCE=DIRECTORY/'document-filename-core12-source-stage-r1.py'
SPEC=DIRECTORY/'document-filename-core12-source-stage-r1-spec.json'
PAYLOAD=DIRECTORY/'document-filename-core12-source-stage-r1-inputs.json'
STAGE_SHA='5e53c1fe2db0c443825522d9efe14b1fb0cf102d8f98970494983e2a041eec44'
SPEC_SHA='0ad3df146ca381914105ee5a2d1f4687233b9b4160bbc79696ca502e6930d768'
PAYLOAD_SHA='b73349e6cea6a36b306953a271792d1cc2645fa0620b8efd5a2aaf0f0bef274b'
REMOTE='/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/document-filename-core12-source-stage-r1.py'
OUT=DIRECTORY/'document-filename-core12-source-stage-r1-transport.stdout'
ERR=DIRECTORY/'document-filename-core12-source-stage-r1-transport.stderr'
RECEIPT=DIRECTORY/'document-filename-core12-source-stage-r1-transport.json'
STDIN=DIRECTORY/'document-filename-core12-source-stage-r1-transport.stdin'
START=time.monotonic();DEADLINE=START+340;STOP=DEADLINE-10
MASK={signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM}
CANCEL=None;ACTIVE={};RETIRED={};child=None;code=125
r={'schema':'pinkha-document-filename-core12-source-ssh/1','protectedTestedSource':'27759903b7abe28c75f732c30aea1fcfbc585099',
 'referenceSource':'0852e47bc5894c28f8281c649c5c26557c207762','stageSHA256':STAGE_SHA,'specSHA256':SPEC_SHA,'payloadSHA256':PAYLOAD_SHA,
 'status':'PREFLIGHT','nativeInvocations':0,'gitMutation':'OWN_NEW_SOURCE_ONLY','cacheMutation':False,
 'bounds':{'totalSeconds':340,'cleanupReserveSeconds':10,'outputBytesPerStream':4*MIB,'gcpMemoryBytes':256*MIB,'remoteSourceSeconds':300,'remoteSourceMemoryBytes':512*MIB}}
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):
 h=hashlib.sha256()
 with P(p).open('rb') as f:
  for b in iter(lambda:f.read(MIB),b''):h.update(b)
 return h.hexdigest()
def cancel(sig,frame):
 global CANCEL
 CANCEL=sig
def group(pgid):
 result=[]
 for p in P('/proc').iterdir():
  if not p.name.isdigit():continue
  try:raw=(p/'stat').read_text()
  except (FileNotFoundError,ProcessLookupError):continue
  suffix=raw[raw.rfind(')')+2:].split()
  assert len(suffix)>2
  if int(suffix[2])==pgid:result.append(int(p.name))
 return sorted(result)
def observation(pid):
 v={'numericPID':pid,'numericPGID':pid,'groupMembers':group(pid)}
 for key,fn in [('pidProbe',os.kill),('groupProbe',os.killpg)]:
  try:fn(pid,0);v[key]='PRESENT'
  except ProcessLookupError:v[key]='ESRCH'
  except PermissionError:v[key]='EPERM'
 return v
def signal_owned(row,sig):
 assert ACTIVE.get(row['pid']) is row and not row['retired'] and row['handle'].returncode is None
 try:os.killpg(row['pid'],sig)
 except ProcessLookupError:pass
 row['signals'].append(int(sig))
def retire(row,status,usage):
 assert ACTIVE.get(row['pid']) is row and not row['retired']
 row['handle'].returncode=os.waitstatus_to_exitcode(status)
 row['retired']=True;del ACTIVE[row['pid']]
 v={k:x for k,x in row.items() if k!='handle'}
 v.update(exit=row['handle'].returncode,wait4ReapedExactOwnPID=True,kernelMaximumRSSBytes=usage.ru_maxrss*1024,
  retiredAt=now(),futureSignalAuthority=False)
 RETIRED[row['serial']]=v;v['freshObservation']=observation(row['pid']);return v
def wait_once(row):
 old=signal.pthread_sigmask(signal.SIG_BLOCK,MASK)
 try:
  w,status,usage=os.wait4(row['pid'],os.WNOHANG)
  if w:assert w==row['pid'];return retire(row,status,usage)
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
 return None
def cleanup():
 if child is None or child.pid not in ACTIVE:return
 row=ACTIVE[child.pid];signal_owned(row,signal.SIGTERM)
 until=min(DEADLINE,time.monotonic()+2)
 while time.monotonic()<until:time.sleep(.05)
 signal_owned(row,signal.SIGKILL)
 until=min(DEADLINE,time.monotonic()+8)
 while child.pid in ACTIVE and time.monotonic()<until:
  wait_once(row)
  if child.pid in ACTIVE:time.sleep(.05)
assert sys.platform.startswith('linux') and os.geteuid()==0
assert REFERENCE.stat().st_size==42363 and sha(REFERENCE)==STAGE_SHA
assert SPEC.stat().st_size==26453 and sha(SPEC)==SPEC_SHA
assert PAYLOAD.stat().st_size==473305 and sha(PAYLOAD)==PAYLOAD_SHA
assert json.loads(SPEC.read_text())['executionBinding']['status']=='BOUND_CURRENT_PEERS_AFTER_QUEUE_BOUNDARY', 'UNBOUND source-only proposal; no SSH dispatch'
for binding in list(json.loads(SPEC.read_text())['sourceReviews'].values())+list(json.loads(SPEC.read_text())['retainedActualDispositions'].values()):
 p=P(binding['path']);assert p.is_file() and not p.is_symlink() and p.stat().st_size==binding['bytes'] and sha(p)==binding['sha256']
for path in [OUT,ERR,RECEIPT,STDIN]:assert not os.path.lexists(path),str(path)
for sig in MASK:signal.signal(sig,cancel)
signal.setitimer(signal.ITIMER_REAL,330)
packet=base64.b64encode(zlib.compress(json.dumps({'source':REFERENCE.read_text(),'spec':SPEC.read_text(),'payload':PAYLOAD.read_text()}).encode(),9)).decode()
# A finite FILE-backed stdin avoids the prior per-argument E2BIG and partial PIPE-resume hazards.
bootstrap="import base64,hashlib,json,os,pathlib,socket,sys,zlib; assert socket.gethostname()=='109bcd84-6a7a-475f-9c53-0cf427912d04' and os.getuid()==os.geteuid()==501; q=json.loads(zlib.decompress(base64.b64decode("+repr(packet)+",validate=True))); b=q['source'].encode(); assert len(b)=="+str(REFERENCE.stat().st_size)+" and hashlib.sha256(b).hexdigest()=="+repr(STAGE_SHA)+"; assert hashlib.sha256(q['spec'].encode()).hexdigest()=="+repr(SPEC_SHA)+"; assert hashlib.sha256(q['payload'].encode()).hexdigest()=="+repr(PAYLOAD_SHA)+"; sys.argv=["+repr(REMOTE)+",q['spec'],q['payload']]; exec(compile(b,"+repr(REMOTE)+",'exec'),{'__name__':'__main__','__file__':"+repr(REMOTE)+",'EXECUTED_STAGE_SOURCE':b})\n"
assert len(bootstrap.encode())<=256*MIB
with STDIN.open('x') as f:f.write(bootstrap)
argv=['sudo','-n','-u','ubuntu','-H','ssh','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=6','-o','ServerAliveInterval=15','-o','ServerAliveCountMax=3','scaleway-mac','/usr/bin/python3 -']
r.update(started=now(),transportSHA256=sha(__file__),payloadBytes=PAYLOAD.stat().st_size,strictSSH=True)
try:
 with OUT.open('xb') as out,ERR.open('xb') as err,STDIN.open('rb') as inputFile:
  previous=signal.pthread_sigmask(signal.SIG_BLOCK,MASK)
  try:
   envelope="import json,os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1])));a=json.loads(sys.argv[2]);os.execvpe(a[0],a,os.environ)"
   child=subprocess.Popen([sys.executable,'-c',envelope,json.dumps(sorted(int(x) for x in previous)),json.dumps(argv)],stdin=inputFile,stdout=out,stderr=err,start_new_session=True)
   row={'handle':child,'serial':1,'pid':child.pid,'pgid':child.pid,'retired':False,'signals':[],'started':now()};ACTIVE[child.pid]=row
   r.update(status='SOURCE_SSH_RUNNING',sshPID=child.pid,sshPGID=child.pid)
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,previous)
  while child.pid in ACTIVE:
   assert CANCEL is None and time.monotonic()<STOP,('Source SSH deadline/signal',CANCEL)
   assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<=256*MIB
   assert OUT.stat().st_size<=4*MIB and ERR.stat().st_size<=4*MIB
   if not [x for x in group(child.pid) if x!=child.pid]:wait_once(row)
   if child.pid in ACTIVE:time.sleep(.05)
  result=json.loads(OUT.read_bytes());r['remoteSourceResult']=result
  assert result['nativeExecuted'] is False and result['allOwnChildGroupsClosed'] is True and result['active']==0
  assert result['status'] in ['SOURCE_FROZEN_PUBLISHED_COMMIT','SOURCE_NO_DISPATCH','SOURCE_STAGE_FAILED']
  assert (child.returncode==0)==(result['status']=='SOURCE_FROZEN_PUBLISHED_COMMIT')
  assert result['controllerExit']==child.returncode
  code=child.returncode;r['status']='SOURCE_RESULT_RETAINED'
except BaseException as error:r.update(status='SOURCE_TRANSPORT_UNRESOLVED',error=repr(error),traceback=traceback.format_exc())
finally:
 signal.setitimer(signal.ITIMER_REAL,0)
 try:
  cleanup();r['retired']=list(RETIRED.values());r['activePIDs']=list(ACTIVE)
  assert child is not None and not ACTIVE and len(RETIRED)==1
  q=RETIRED[1]['freshObservation'];assert q['pidProbe']==q['groupProbe']=='ESRCH' and not q['groupMembers']
  r['allOwnedTransportProcessesClosed']=True
 except BaseException as error:
  code=125;r.update(status='SOURCE_TRANSPORT_CLOSURE_PENDING',allOwnedTransportProcessesClosed=False,closureError=repr(error))
 if r.get('error'):code=125
 r.update(finished=now(),exitCode=code,ownKernelMaximumRSSBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
  stdout={'path':str(OUT),'bytes':OUT.stat().st_size if OUT.exists() else None,'sha256':sha(OUT) if OUT.exists() else None},
  stderr={'path':str(ERR),'bytes':ERR.stat().st_size if ERR.exists() else None,'sha256':sha(ERR) if ERR.exists() else None})
 if r['status']!='SOURCE_RESULT_RETAINED':r['remotePhaseReleased']=False;r['remoteClosure']='UNKNOWN_OR_PENDING; inspect actual source receipt before another action'
 with RECEIPT.open('x') as f:json.dump(r,f,indent=2,sort_keys=True);f.write('\n')
 print(json.dumps({'status':r['status'],'exitCode':code,'receipt':str(RECEIPT),'sha256':sha(RECEIPT),'allOwnedTransportProcessesClosed':r.get('allOwnedTransportProcessesClosed',False),'remoteSourceResult':r.get('remoteSourceResult'),'error':r.get('error'),'closureError':r.get('closureError')}),flush=True)
sys.exit(code)
