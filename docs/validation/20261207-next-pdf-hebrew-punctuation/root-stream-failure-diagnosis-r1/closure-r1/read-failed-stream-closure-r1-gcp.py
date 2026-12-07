import base64,datetime,hashlib,json,os,pathlib,resource,signal,subprocess,sys,time,traceback
P=pathlib.Path;MIB=1024**2
BASE=P('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-hebrew-punctuation-root-stream-failure-diagnosis-r1/closure-r1')
START=time.monotonic();DEADLINE=START+65;STOP=DEADLINE-10
MASK={signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM}
CANCEL=None;ACTIVE={};RETIRED={};child=None;code=125
OUT=BASE/'failed-stream-readonly.stdout';ERR=BASE/'failed-stream-readonly.stderr';STDIN=BASE/'read-failed-stream-closure-r1.py';RECEIPT=BASE/'failed-stream-closure-r1.transport.json'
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
for p in [OUT,ERR,RECEIPT]:assert not os.path.lexists(p)
remote=STDIN.read_bytes();assert hashlib.sha256(remote).hexdigest()=='86f1fd21bfa32cb6c927b3eb871be481f84787b15a8e9ae8b814c521b628667a'
for sig in MASK:signal.signal(sig,cancel)
signal.setitimer(signal.ITIMER_REAL,55)
argv=['sudo','-n','-u','ubuntu','-H','ssh','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=6','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=2','scaleway-mac','/usr/bin/python3 -']
r={'schema':'pinkha-original-stream-failure-closure-transport/1','started':now(),'readOnlyRemote':True,'noPacketTransfer':True,'targetCreated':False,'nativeInvocations':0,'argv':argv,'remoteSHA256':hashlib.sha256(remote).hexdigest(),'gcpFreeBefore':os.statvfs(BASE).f_bavail*os.statvfs(BASE).f_frsize}
try:
 with OUT.open('xb') as out,ERR.open('xb') as err,STDIN.open('rb') as inputFile:
  old=signal.pthread_sigmask(signal.SIG_BLOCK,MASK)
  try:
   envelope="import json,os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1])));a=json.loads(sys.argv[2]);os.execvpe(a[0],a,os.environ)"
   child=subprocess.Popen([sys.executable,'-c',envelope,json.dumps(sorted(int(x) for x in old)),json.dumps(argv)],stdin=inputFile,stdout=out,stderr=err,start_new_session=True)
   row={'handle':child,'serial':1,'pid':child.pid,'pgid':child.pid,'retired':False,'signals':[],'started':now()};ACTIVE[child.pid]=row
   r.update(sshPID=child.pid,sshPGID=child.pid)
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
  while child.pid in ACTIVE:
   assert CANCEL is None and time.monotonic()<STOP
   assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<=256*MIB
   assert OUT.stat().st_size<=8*MIB and ERR.stat().st_size<=MIB
   if not [x for x in group(child.pid) if x!=child.pid]:wait_once(row)
   if child.pid in ACTIVE:time.sleep(.05)
  r['remoteExit']=child.returncode
  r['stdout']={'path':str(OUT),'bytes':OUT.stat().st_size,'sha256':sha(OUT)}
  r['stderr']={'path':str(ERR),'bytes':ERR.stat().st_size,'sha256':sha(ERR)}
  assert child.returncode==0,(child.returncode,ERR.read_text()[-2000:])
  v=json.loads(OUT.read_bytes());assert v['status']=='READ_ONLY_CONTRACT_OBSERVED' and not v['active']
  r['remoteSummary']={k:v[k] for k in ['status','host','uid','pid','pgid','retired','kernelSelfPeakBytes','kernelChildPeakBytes']}
  r['status']='READ_ONLY_OBSERVATION_CLOSED';code=0
except BaseException as e:r.update(status='READ_ONLY_OBSERVATION_ERROR',error=repr(e),traceback=traceback.format_exc())
finally:
 signal.setitimer(signal.ITIMER_REAL,0)
 try:
  cleanup();r['retired']=list(RETIRED.values());r['activePIDs']=list(ACTIVE)
  assert child is not None and not ACTIVE and len(RETIRED)==1
  q=RETIRED[1]['freshObservation'];assert q['pidProbe']==q['groupProbe']=='ESRCH' and not q['groupMembers']
  r['allOwnedTransportProcessesClosed']=True
 except BaseException as e:code=125;r.update(allOwnedTransportProcessesClosed=False,closureError=repr(e))
 if r.get('error'):code=125
 r.update(finished=now(),exitCode=code,kernelSelfPeakBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,gcpFreeAfter=os.statvfs(BASE).f_bavail*os.statvfs(BASE).f_frsize)
 with RECEIPT.open('x') as f:json.dump(r,f,sort_keys=True,indent=2);f.write('\n')
 print(json.dumps({'path':str(RECEIPT),'bytes':RECEIPT.stat().st_size,'sha256':sha(RECEIPT),'value':r}),flush=True)
sys.exit(code)
