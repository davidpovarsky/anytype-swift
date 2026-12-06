import pathlib,json,hashlib,os,signal,subprocess,resource,datetime,socket,shutil,re
P=pathlib.Path
assert socket.gethostname()=='b9c3396a-d75c-4700-870e-9cb7387c97ae' and os.getuid()==os.geteuid()==501
home=P('/Users/m1/AGENTS.md').read_bytes()
assert hashlib.sha256(home).hexdigest()=='0638a5b2a5d5d52aa3c8f7ebe53e87af1fc16eea2e02d9c485c032f36814ef7b'
out={'schema':'pinkha.pending-share-readonly-current-owner-resource/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'host':socket.gethostname(),'uid':os.getuid(),'activeOrUnresolved':[],'finishedFinitePhaseCount':0,'commands':[],'noOwnershipReleaseInferred':True,'compilerOrRuntimeTests':0}
disk=['estimate_incremental_bytes','estimatedIncrementalBytes','estimated_incremental_bytes','diskBudgetBytes','incremental_bytes']
memory=['estimate_incremental_memory_bytes','estimate_memory_bytes','estimatedMemoryBytes','estimated_memory_bytes','memoryBudgetBytes','memory_bytes','ram_bytes']
def amount(v,keys):
 found={k:v[k] for k in keys if k in v}
 valid=all(type(x) is int and x>=0 for x in found.values())
 return {'fields':found,'valid':valid,'maximum':max(found.values()) if found and valid else None}
total=0
for p in sorted(P('/Users/m1/.local/state/mac-storage/leases').glob('*.json')):
 b=p.read_bytes();total+=len(b);assert len(b)<1024*1024 and total<16*1024*1024
 v=json.loads(b);assert isinstance(v,dict)
 state=v.get('state');state=state.strip().lower() if isinstance(state,str) else None
 closure=v.get('closure_state');closure=closure.strip().lower() if isinstance(closure,str) else closure
 if state=='finished' and not v.get('closure_pending',False) and closure not in ['pending','unverified']:
  out['finishedFinitePhaseCount']+=1;continue
 row={'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'schema':v.get('schema'),'state':v.get('state'),'status':v.get('status'),'closure_state':v.get('closure_state'),'closure_pending':v.get('closure_pending'),'workspace':v.get('workspace'),'agent_id':v.get('agent_id'),'conversation_id':v.get('conversation_id'),'run':v.get('run'),'started':v.get('started'),'purpose':v.get('purpose') or v.get('execution'),'disk':amount(v,disk),'memory':amount(v,memory),'pid':v.get('pid'),'child_pid':v.get('child_pid'),'pgid':v.get('pgid'),'child_pgid':v.get('child_pgid'),'future_fields':{k:x for k,x in v.items() if 'future' in k.lower() or 'pending' in k.lower()},'pid_diagnostics':[]}
 for key in ['pid','child_pid']:
  n=v.get(key)
  if type(n) is not int or n<=1:continue
  try:os.kill(n,0);state='PRESENT'
  except ProcessLookupError:state='ESRCH'
  except PermissionError:state='EPERM'
  row['pid_diagnostics'].append({'field':key,'pid':n,'state':state})
 out['activeOrUnresolved'].append(row)
def cmd(argv):
 p=subprocess.Popen(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
 try:stdout,stderr=p.communicate(timeout=10)
 except BaseException:
  if p.poll() is None:
   os.killpg(p.pid,signal.SIGTERM)
   try:p.wait(timeout=5)
   except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=5)
  raise
 closure={}
 for key,fn in [('pid',os.kill),('pgid',os.killpg)]:
  try:fn(p.pid,0);closure[key]='PRESENT'
  except ProcessLookupError:closure[key]='ESRCH'
 assert p.returncode==0 and not stderr and len(stdout)<1024*1024 and set(closure.values())=={'ESRCH'}
 out['commands'].append({'argv':argv,'pid':p.pid,'pgid':p.pid,'exit':p.returncode,'closure':closure,'stdout':stdout.decode()})
 return stdout.decode()
pressure=cmd(['/usr/bin/memory_pressure','-Q']);hw=int(cmd(['/usr/sbin/sysctl','-n','hw.memsize']).strip())
m=re.search(r'System-wide memory free percentage:\s*(\d+)%',pressure);assert m
out['diskFreeBytes']=shutil.disk_usage('/System/Volumes/Data').free
out['availableMemoryEstimateBytes']=hw*int(m.group(1))//100
out['physicalMemoryBytes']=hw;out['availableMemoryPercentage']=int(m.group(1))
out['ownCompilerProspectiveOnly']={'diskBytes':2147483648,'memoryBytes':2684354560,'allocated':False}
out['protectedOriginalAppFutureDiskBytes']=10737418240;out['protectedOSDiskBytes']=4294967296
out['ownCurrentSourceRead']={'diskBytes':67108864,'memoryBytes':134217728}
out['readerPeakRSS']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
out['childPeakRSS']=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
out['finished']=datetime.datetime.now(datetime.timezone.utc).isoformat()
print(json.dumps(out))