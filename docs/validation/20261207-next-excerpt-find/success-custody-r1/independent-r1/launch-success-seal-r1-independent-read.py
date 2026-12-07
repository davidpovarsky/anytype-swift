import pathlib,json,hashlib,os,signal,sys,subprocess,datetime,traceback
base=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/excerpt-find-preclaim/success-custody-r1/independent-r1')
remote=sys.argv[1].encode(); script=base/'success-seal-r1-independent-read.py';out=base/'success-seal-r1-independent-read.stdout';err=base/'success-seal-r1-independent-read.stderr';receipt=base/'success-seal-r1-independent-read-transport.json'
assert not any(p.exists() for p in [script,out,err,receipt])
script.write_bytes(remote)
r={'schema':'pinkha-source-independent-read-transport/1','started':datetime.datetime.now(datetime.timezone.utc).isoformat(),'remoteScriptSHA256':hashlib.sha256(remote).hexdigest(),'native':False}
p=None;SIGS={signal.SIGHUP,signal.SIGINT,signal.SIGTERM,signal.SIGALRM}
def probe(n,group=False):
 try:(os.killpg if group else os.kill)(n,0);return 'PRESENT'
 except ProcessLookupError:return 'ESRCH'
 except PermissionError:return 'EPERM'
def stop():
 if p is None or p.returncode is not None:return
 if p.poll() is not None:return
 try:os.killpg(p.pid,signal.SIGTERM)
 except ProcessLookupError:pass
 try:p.wait(timeout=3)
 except subprocess.TimeoutExpired:
  if p.returncode is None and p.poll() is None:
   try:os.killpg(p.pid,signal.SIGKILL)
   except ProcessLookupError:pass
  p.wait(timeout=3)
def interrupted(s,f):raise InterruptedError('source independent read signal '+str(s))
for s in SIGS:signal.signal(s,interrupted)
signal.alarm(55)
try:
 with script.open('rb') as src,out.open('xb') as output,err.open('xb') as errors:
  mask=signal.pthread_sigmask(signal.SIG_BLOCK,SIGS)
  try:
   envelope='import os,signal,sys,json;signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1])));os.execvpe(sys.argv[2],sys.argv[2:],os.environ)'
   argv=['sudo','-n','-u','ubuntu','-H','ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=5','scaleway-mac','python3 -']
   p=subprocess.Popen([sys.executable,'-c',envelope,json.dumps([int(s) for s in mask]),*argv],stdin=src,stdout=output,stderr=errors,start_new_session=True);r.update(pid=p.pid,pgid=p.pid,registeredBeforeUnmask=True)
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
  mask=signal.pthread_sigmask(signal.SIG_BLOCK,SIGS)
  try:r['exitCode']=p.wait(timeout=45)
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
 assert out.stat().st_size<65536 and err.stat().st_size<65536
 assert r['exitCode']==0,err.read_text()[-4000:]
 value=json.loads(out.read_bytes());proofRaw=(json.dumps(value['proof'],sort_keys=True,indent=2)+'\n').encode()
 assert len(proofRaw)==value['bytes'] and hashlib.sha256(proofRaw).hexdigest()==value['sha256']
 target=base/'success-seal-r1-independent-closure.json';assert not target.exists();target.write_bytes(proofRaw)
 r['remoteResult']={k:v for k,v in value.items() if k!='proof'};r['gcpProofCopy']=str(target)
except BaseException as e:r['error']={'type':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()}
finally:
 signal.alarm(0);mask=signal.pthread_sigmask(signal.SIG_BLOCK,SIGS)
 try:
  try:stop()
  except BaseException as e:r['cleanupError']=repr(e)
  if p is not None:r['closure']={'pid':p.pid,'pgid':p.pid,'reaped':p.returncode is not None,'exitCode':p.returncode,'pidState':probe(p.pid),'groupState':probe(p.pid,True),'signalAuthorityRetired':p.returncode is not None}
  r['ended']=datetime.datetime.now(datetime.timezone.utc).isoformat();r['allOwnedTransportClosed']=p is None or (r['closure']['reaped'] and r['closure']['pidState']==r['closure']['groupState']=='ESRCH')
  raw=(json.dumps(r,sort_keys=True,indent=2)+'\n').encode();receipt.write_bytes(raw)
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
 print(json.dumps({'receiptPath':str(receipt),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'result':r}))
sys.exit(0 if not r.get('error') and r['allOwnedTransportClosed'] else 1)
