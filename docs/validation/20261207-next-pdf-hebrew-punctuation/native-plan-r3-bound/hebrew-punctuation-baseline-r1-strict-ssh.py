#!/usr/bin/env python3
"""Single strict-SSH launch of the reviewed Hebrew-punctuation original baseline; UNBOUND until actual source and peer binding."""
import datetime,hashlib,json,os,pathlib,resource,shlex,signal,subprocess,sys,time,traceback
P=pathlib.Path; MIB=1024**2
BASE=P('/mnt/development/projects/evidence/pinkha-next-255b921a')
REMOTE='/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/hebrew-punctuation-baseline-r1-remote.py'
REMOTE_SHA='b7da52fa2f11716691c4ffd21f8875e12e825bc585d3e86b2ccf573d27739664'; REMOTE_BYTES=12678
SOURCE='546644d4984b371a4fe528d1060e59468e67bf81'
SPEC_SHA='b7226436835e84b2eb395d4ee82a75bf3271fe4d88a9afe0d8dba0b676954517'
WRAPPER_SHA='4c6f8d12099cc4b32ff0d28aaa7d2c71a6074c863750548e9ba3c80e2331e426'
DIRECTORY=BASE/'pdf-hebrew-punctuation-native-plan-r3-bound'
REFERENCE=DIRECTORY/'hebrew-punctuation-baseline-r1-remote.py'
SPEC_LOCAL=DIRECTORY/'hebrew-punctuation-baseline-r1-spec.json'
OUT=DIRECTORY/'hebrew-punctuation-baseline-r1-transport.stdout'
ERR=DIRECTORY/'hebrew-punctuation-baseline-r1-transport.stderr'
RECEIPT=DIRECTORY/'hebrew-punctuation-baseline-r1-transport.json'
START=time.monotonic(); DEADLINE=START+930; STOP=DEADLINE-10
MASK={signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM}
CANCEL=None; ACTIVE={}; RETIRED={}; child=None; code=125
r={'schema':'pinkha-hebrew-punctuation-strict-ssh-launch/1','source':SOURCE,'phase':'hebrew-punctuation-baseline-r1',
 'remoteSupervisorSHA256':REMOTE_SHA,'specSHA256':SPEC_SHA,'wrapperSHA256':WRAPPER_SHA,
 'bounds':{'totalSeconds':930,'cleanupReserveSeconds':10,'outputBytesPerStream':4*MIB,'gcpMemoryBytes':256*MIB,
 'remoteNormalSeconds':840,'remoteHardSeconds':900,'innerResolveSeconds':180,'innerTestSeconds':480},
 'status':'PREFLIGHT','nativeAcceptanceNotInferredFromTransport':True,'nativeRunsRequested':0}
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
assert sha(SPEC_LOCAL)==SPEC_SHA
assert json.loads(SPEC_LOCAL.read_text())['executionBinding']['status']=='BOUND_ACTUAL_SOURCE_AND_CURRENT_PEERS', 'UNBOUND original baseline; no SSH dispatch'
assert REFERENCE.stat().st_size==REMOTE_BYTES and sha(REFERENCE)==REMOTE_SHA
for p in [OUT,ERR,RECEIPT]:assert not os.path.lexists(p),str(p)
for sig in MASK:signal.signal(sig,cancel)
signal.setitimer(signal.ITIMER_REAL,920)
bootstrap="import pathlib,hashlib,os,socket; p=pathlib.Path("+repr(REMOTE)+"); b=p.read_bytes(); assert socket.gethostname()=='109bcd84-6a7a-475f-9c53-0cf427912d04' and os.getuid()==os.geteuid()==501; assert len(b)=="+str(REMOTE_BYTES)+" and hashlib.sha256(b).hexdigest()=="+repr(REMOTE_SHA)+"; os.execv('/usr/bin/python3',['/usr/bin/python3',str(p)])"
remoteCommand='/usr/bin/python3 -c '+shlex.quote(bootstrap)
argv=['sudo','-n','-u','ubuntu','-H','ssh','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=6','-o','ServerAliveInterval=15','-o','ServerAliveCountMax=3','scaleway-mac',remoteCommand]
r.update(started=now(),argv=argv,launcherSHA256=sha(__file__))
try:
 with OUT.open('xb') as out,ERR.open('xb') as err:
  old=signal.pthread_sigmask(signal.SIG_BLOCK,MASK)
  try:
   envelope="import json,os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1])));a=json.loads(sys.argv[2]);os.execvpe(a[0],a,os.environ)"
   child=subprocess.Popen([sys.executable,'-c',envelope,json.dumps(sorted(int(x) for x in old)),json.dumps(argv)],stdin=subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True)
   row={'handle':child,'serial':1,'pid':child.pid,'pgid':child.pid,'retired':False,'signals':[],'started':now()};ACTIVE[child.pid]=row
   r.update(status='SSH_RUNNING',sshPID=child.pid,sshPGID=child.pid,nativeRunsRequested=1)
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
  while child.pid in ACTIVE:
   assert CANCEL is None and time.monotonic()<STOP,('SSH deadline/signal',CANCEL)
   assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<=256*MIB
   assert OUT.stat().st_size<=4*MIB and ERR.stat().st_size<=4*MIB
   if not [x for x in group(child.pid) if x!=child.pid]:wait_once(row)
   if child.pid in ACTIVE:time.sleep(.05)
  assert OUT.stat().st_size<=4*MIB
  result=json.loads(OUT.read_bytes());r['remoteSupervisorResult']=result
  assert result['exitCode']==child.returncode and result['allOriginalProcessesClosed'] is True
  assert result['status']=='ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED'
  code=child.returncode;r['status']='REMOTE_RESULT_RETAINED'
except BaseException as error:r.update(status='TRANSPORT_OR_REMOTE_CLOSURE_UNRESOLVED',error=repr(error),traceback=traceback.format_exc())
finally:
 signal.setitimer(signal.ITIMER_REAL,0)
 try:
  cleanup();r['retired']=list(RETIRED.values());r['activePIDs']=list(ACTIVE)
  assert child is not None and not ACTIVE and len(RETIRED)==1
  q=RETIRED[1]['freshObservation'];assert q['pidProbe']==q['groupProbe']=='ESRCH' and not q['groupMembers']
  r['allOwnedTransportProcessesClosed']=True
 except BaseException as error:
  code=125;r.update(status='TRANSPORT_CLOSURE_PENDING',allOwnedTransportProcessesClosed=False,closureError=repr(error))
 if r.get('error'):code=125
 r.update(finished=now(),exitCode=code,ownKernelMaximumRSSBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
  stdout={'path':str(OUT),'bytes':OUT.stat().st_size if OUT.exists() else None,'sha256':sha(OUT) if OUT.exists() else None},
  stderr={'path':str(ERR),'bytes':ERR.stat().st_size if ERR.exists() else None,'sha256':sha(ERR) if ERR.exists() else None})
 if r['status']!='REMOTE_RESULT_RETAINED':r['remoteReservationReleased']=False;r['remoteClosure']='UNKNOWN_OR_PENDING; inspect owned remote receipts/lease before any release or retry'
 with RECEIPT.open('x') as f:json.dump(r,f,sort_keys=True,indent=2);f.write('\n')
 print(json.dumps({'status':r['status'],'exitCode':code,'receipt':str(RECEIPT),'sha256':sha(RECEIPT),'allOwnedTransportProcessesClosed':r.get('allOwnedTransportProcessesClosed',False),'remoteSupervisorResult':r.get('remoteSupervisorResult'),'error':r.get('error'),'closureError':r.get('closureError')}),flush=True)
sys.exit(code)
