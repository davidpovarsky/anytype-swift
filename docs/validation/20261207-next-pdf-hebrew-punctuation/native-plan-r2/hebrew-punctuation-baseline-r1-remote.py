#!/usr/bin/env python3
"""One finite launch of the frozen Hebrew-punctuation original baseline; UNBOUND until allocated."""
import ctypes,datetime,hashlib,json,os,pathlib,resource,signal,socket,stat,subprocess,sys,time,traceback
P=pathlib.Path; MIB=1024**2
BASE=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a')
SOURCE='546644d4984b371a4fe528d1060e59468e67bf81'; PHASE='hebrew-punctuation-baseline-r1'
AGENT='agent-ebb7b5e133444fe2b05edab1e3730b6d'; CONV='conv-255b921ab603498188a57fe1ea49dfdb'
WRAPPER=BASE/'coordination/run-hebrew-punctuation-baseline-r1.py'; WRAPPER_SHA='138e8426d04922ae8b8db5bd52ba10e0e9e930bb17398d9710aa31ebdf0ab434'
SPEC=BASE/'hebrew-punctuation-baseline-r1-spec.json'; SPEC_SHA='a425406ea32a3c5fa1b8743f402956cfe20bdd93d65dcaf074f47d1f8fcaed63'
CONTROLLER=BASE/'coordination/hebrew-punctuation-baseline-controller-r1.py'
CONTROLLER_SHA='ff2d5bcc8764921ea337d56183896113d5bc92ef3d6271a23454d949749926da'
STATE=P('/Users/m1/.local/state/mac-storage/leases')
LEASE=STATE/'pinkha-next-pdf-255b921a-hebrew-punctuation-baseline-r1-launch.json'
INNER=STATE/'pinkha-next-pdf-255b921a-hebrew-punctuation-baseline-r1.json'
PREFIX=BASE/'coordination/hebrew-punctuation-baseline-r1-outer'
RECEIPT=P(str(PREFIX)+'.json'); OUT=P(str(PREFIX)+'.stdout'); ERR=P(str(PREFIX)+'.stderr')
START=time.monotonic(); NORMAL=START+840; HARD=START+900
MASK={signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM}
CANCEL=None; ACTIVE={}; RETIRED={}; child=None; lease=None; code=125
r={'schema':'pinkha-hebrew-punctuation-native-supervisor/1','source':SOURCE,'phase':PHASE,'agent_id':AGENT,'conversation_id':CONV,
 'wrapperSHA256':WRAPPER_SHA,'specSHA256':SPEC_SHA,'controllerSHA256':CONTROLLER_SHA,
 'status':'PREFLIGHT','bounds':{'normalSeconds':840,'hardSeconds':900,'cooperativeCancellationGraceSeconds':40,'stdoutBytes':MIB,'stderrBytes':MIB,'ownMemoryBytes':64*MIB},
 'wrapperAllocationWithinExistingSource':{'diskBytes':16*MIB,'memoryBytes':128*MIB,'sourceDiskBytes':160*MIB,'sourceMemoryBytes':256*MIB},
 'nativeInnerDeadlinesUnchanged':{'resolve':180,'test':480},'nativeAcceptanceNotInferredFromTransport':True}
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def cancel(sig,frame):
 global CANCEL
 CANCEL=sig
def sha(p):
 h=hashlib.sha256()
 with P(p).open('rb') as f:
  for b in iter(lambda:f.read(MIB),b''):
   assert time.monotonic()<HARD;h.update(b)
 return h.hexdigest()
def regular(p,limit):
 p=P(p);s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not p.is_symlink() and p.resolve()==p and s.st_size<=limit
 return p.read_bytes()
def put(p,value,initial=False):
 p=P(p);q=p if initial else p.with_name(p.name+'.next-'+str(os.getpid()))
 with q.open('x') as f:json.dump(value,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 if not initial:os.replace(q,p)
def save():
 if lease is not None:put(LEASE,lease)
 put(RECEIPT,r)
lib=ctypes.CDLL('/usr/lib/libproc.dylib',use_errno=True)
lib.proc_listpids.argtypes=[ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_int];lib.proc_listpids.restype=ctypes.c_int
def group(pgid):
 size=lib.proc_listpids(2,pgid,None,0)
 assert size>=0
 for attempt in range(4):
  capacity=max(size+1024,4096);assert capacity<=4*MIB
  values=(ctypes.c_int*(capacity//ctypes.sizeof(ctypes.c_int)))()
  got=lib.proc_listpids(2,pgid,values,capacity)
  assert got>=0 and got%ctypes.sizeof(ctypes.c_int)==0
  if got<capacity:
   result=[x for x in values[:got//ctypes.sizeof(ctypes.c_int)] if x>0]
   assert len(result)==len(set(result));return result
  size=got
 raise AssertionError('Owned group enumeration did not converge')
def numeric(pid,pgid):
 value={'numericPID':pid,'numericPGID':pgid}
 for key,fn,arg in [('pidProbe',os.kill,pid),('groupProbe',os.killpg,pgid)]:
  try:fn(arg,0);value[key]='PRESENT'
  except ProcessLookupError:value[key]='ESRCH'
  except PermissionError:value[key]='EPERM'
 value['groupMembers']=group(pgid)
 return value
def signal_owned(row,sig):
 assert ACTIVE.get(row['pid']) is row and not row['retired'] and row['handle'].returncode is None
 try:os.killpg(row['pgid'],sig)
 except ProcessLookupError:pass
 row['signals'].append(int(sig))
def retire(row,status,usage):
 assert ACTIVE.get(row['pid']) is row and not row['retired']
 row['handle'].returncode=os.waitstatus_to_exitcode(status)
 row['retired']=True;del ACTIVE[row['pid']]
 info={k:v for k,v in row.items() if k!='handle'}
 info.update(exit=row['handle'].returncode,wait4ReapedExactOwnPID=True,kernelMaximumRSSNativeUnits=usage.ru_maxrss,retiredAt=now(),futureSignalAuthority=False)
 RETIRED[row['serial']]=info
 info['freshObservation']=numeric(row['pid'],row['pgid'])
 return info
def wait_once(row):
 mask=signal.pthread_sigmask(signal.SIG_BLOCK,MASK)
 try:
  w,status,usage=os.wait4(row['pid'],os.WNOHANG)
  if w:assert w==row['pid'];return retire(row,status,usage)
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
 return None
def cleanup():
 if child is None or child.pid not in ACTIVE:return
 row=ACTIVE[child.pid];signal_owned(row,signal.SIGTERM)
 end=min(HARD,time.monotonic()+40)
 while child.pid in ACTIVE and time.monotonic()<end:
  if not [p for p in group(child.pid) if p!=child.pid]:wait_once(row)
  if child.pid in ACTIVE:time.sleep(.05)
 if child.pid not in ACTIVE:return
 signal_owned(row,signal.SIGKILL)
 end=min(HARD,time.monotonic()+8)
 while child.pid in ACTIVE and time.monotonic()<end:
  wait_once(row)
  if child.pid in ACTIVE:time.sleep(.05)
def reconcile():
 admission=BASE/(PHASE+'-admission.json');a=json.loads(regular(admission,16*MIB))
 assert a['source']==SOURCE and a['phase']==PHASE and a['host']=='109bcd84-6a7a-475f-9c53-0cf427912d04'
 launch=BASE/'coordination/hebrew-punctuation-baseline-r1-launch-result.json';w=json.loads(regular(launch,MIB))
 assert w['specSHA256']==SPEC_SHA and w['controllerSHA256']==CONTROLLER_SHA and w['returncode']==child.returncode
 assert a['controllerExit']==w['controllerReturncode']
 assert 0<=w['returncode']<=255 and 0<=a['controllerExit']<=255
 r['innerAdmission']={'path':str(admission),'sha256':sha(admission),'outcome':a['outcome'],'nativeStarted':a['nativeStarted']}
 r['innerWrapperReceipt']={'path':str(launch),'sha256':sha(launch)}
 nativeResult=BASE/PHASE/'result-controller.json';phases=[]
 if nativeResult.exists():
  v=json.loads(regular(nativeResult,16*MIB))
  assert v['source']==SOURCE and v['phase']==PHASE and v['controllerSHA256']==CONTROLLER_SHA
  assert v['ownedClosureVerified'] is True
  phases=v['phases'];assert isinstance(phases,list) and phases
  for p in phases:
   assert p['wait4ReapedExactOwnPID'] is True and p['closure']=={'pid':'ESRCH','group':'ESRCH'} and not p['finalGroup']['pids']
  r['nativeResult']={'path':str(nativeResult),'sha256':sha(nativeResult),**{k:v[k] for k in ['resolveExit','testExit','inputCount','dependencyCount','startedMethods','passedMethods','failedMethods','nativeAcceptance','ownedClosureVerified']}}
 elif a['nativeStarted']:
  assert a['outcome']=='CONTROLLER_ERROR_AFTER_DISPATCH' and a['ownedClosureVerified'] is True
  q=a['errorPathClosure'];assert q['pid']==q['group']=='ESRCH' and not q['groupInfo']['pids']
  phases=[{'pid':q['capturedPID'],'ownProcessGroup':q['capturedPID']}]
 else:
  assert a['outcome']=='NO_DISPATCH'
  if 'ownedClosureVerified' in a:assert a['ownedClosureVerified'] is True
 if INNER.exists():
  value=json.loads(regular(INNER,8*MIB))
  assert value['agent_id']==AGENT and value['conversation_id']==CONV and value['workspace']==str(BASE/'hebrew-punctuation-baseline')
  assert value['state']=='finished' and value['closure_state']=='verified' and not value.get('closure_pending',False) and value['exit']==a['controllerExit']
  r['nativeLease']={'path':str(INNER),'sha256':sha(INNER),'state':value['state'],'numericControllerPID':value['pid']}
  controllerObservation=numeric(value['pid'],child.pid)
  assert controllerObservation['pidProbe']==controllerObservation['groupProbe']=='ESRCH' and not controllerObservation['groupMembers']
  r['controllerObservation']=controllerObservation
 else:assert not a['nativeStarted'];r['nativeLease']={'path':str(INNER),'absent':True}
 r['nativePhaseFreshObservations']=[]
 for p in phases:
  observation=numeric(p['pid'],p['ownProcessGroup']);r['nativePhaseFreshObservations'].append(observation)
  assert observation['pidProbe']==observation['groupProbe']=='ESRCH' and not observation['groupMembers']
 assert sha(WRAPPER)==WRAPPER_SHA and sha(SPEC)==SPEC_SHA and sha(CONTROLLER)==CONTROLLER_SHA
 assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<=64*MIB
 return True
assert json.loads(SPEC.read_text())['executionBinding']['status']=='BOUND_ACTUAL_SOURCE_AND_CURRENT_PEERS', 'UNBOUND original baseline supervisor; no launch lease or child'
assert sys.platform=='darwin' and socket.gethostname()=='109bcd84-6a7a-475f-9c53-0cf427912d04' and os.getuid()==os.geteuid()==501
for p in [BASE,BASE/'coordination',BASE/'hebrew-punctuation-baseline',STATE]:
 s=p.lstat();assert stat.S_ISDIR(s.st_mode) and s.st_uid==501 and p.resolve()==p
for p in [LEASE,INNER,RECEIPT,OUT,ERR,BASE/PHASE,BASE/(PHASE+'-admission.json')]:assert not os.path.lexists(p),str(p)
assert sha(WRAPPER)==WRAPPER_SHA and sha(SPEC)==SPEC_SHA and sha(CONTROLLER)==CONTROLLER_SHA
for sig in MASK:signal.signal(sig,cancel)
signal.setitimer(signal.ITIMER_REAL,840)
try:
 lease={'project':'Anytype / Pinkha','workspace':str(BASE/'coordination'),'state':'running','pid':os.getpid(),
  'agent_id':AGENT,'conversation_id':CONV,'estimate_incremental_bytes':16*MIB,'estimate_memory_bytes':128*MIB,
  'source_head':SOURCE,'phase':PHASE,'started':now(),'closure_pending':True,'closure_state':'pending',
  'purpose':'Finite launch supervisor within existing source160MiB/256MiB; native1GiB/1.5GiB separately admitted by unchanged controller'}
 put(LEASE,lease,True);r.update(started=now(),status='STARTING',supervisorPID=os.getpid(),supervisorPGID=os.getpgrp());put(RECEIPT,r,True)
 with OUT.open('xb') as out,ERR.open('xb') as err:
  mask=signal.pthread_sigmask(signal.SIG_BLOCK,MASK)
  try:
   envelope="import json,os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1])));a=json.loads(sys.argv[2]);os.execvpe(a[0],a,os.environ)"
   argv=['/usr/bin/python3',str(WRAPPER)]
   child=subprocess.Popen([sys.executable,'-c',envelope,json.dumps(sorted(int(x) for x in mask)),json.dumps(argv)],stdout=out,stderr=err,start_new_session=True,cwd=BASE,env=dict(os.environ,LC_ALL='C'))
   row={'handle':child,'serial':1,'pid':child.pid,'pgid':child.pid,'retired':False,'signals':[],'started':now(),'argv':argv}
   ACTIVE[child.pid]=row;lease.update(child_pid=child.pid,child_pgid=child.pid);r.update(status='RUNNING',wrapperPID=child.pid);save()
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
  while child.pid in ACTIVE:
   assert CANCEL is None and time.monotonic()<NORMAL,('launch deadline/signal',CANCEL)
   assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<=64*MIB
   assert OUT.stat().st_size<=MIB and ERR.stat().st_size<=MIB
   if not [p for p in group(child.pid) if p!=child.pid]:wait_once(row)
   if child.pid in ACTIVE:time.sleep(.05)
except BaseException as error:r.update(status='SUPERVISOR_ERROR',error=repr(error),traceback=traceback.format_exc())
finally:
 signal.setitimer(signal.ITIMER_REAL,0)
 try:
  cleanup();r['retired']=list(RETIRED.values());r['activePIDs']=list(ACTIVE)
  assert child is not None and not ACTIVE and len(RETIRED)==1
  q=RETIRED[1]['freshObservation'];assert q['pidProbe']==q['groupProbe']=='ESRCH' and not q['groupMembers']
  complete=reconcile()
  code=child.returncode if not r.get('error') else 125;r['status']='ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED'
 except BaseException as error:
  complete=False;code=125;r.update(status='CLOSURE_PENDING',closureError=repr(error),closureTraceback=traceback.format_exc())
 r.update(finished=now(),exitCode=code,allOriginalProcessesClosed=complete,ownKernelMaximumRSSBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
 if lease is not None:
  lease.update(state='finished' if complete else 'running',closure_state='verified' if complete else 'pending',closure_pending=not complete,exit=code)
  if complete:lease['finished']=now();lease.pop('child_pid',None);lease.pop('child_pgid',None)
  save()
 print(json.dumps({'status':r['status'],'exitCode':code,'receipt':str(RECEIPT),'receiptSHA256':sha(RECEIPT) if RECEIPT.exists() else None,'lease':str(LEASE),'leaseSHA256':sha(LEASE) if LEASE.exists() else None,'allOriginalProcessesClosed':complete,'nativeResult':r.get('nativeResult'),'error':r.get('error'),'closureError':r.get('closureError')}),flush=True)
sys.exit(code)
