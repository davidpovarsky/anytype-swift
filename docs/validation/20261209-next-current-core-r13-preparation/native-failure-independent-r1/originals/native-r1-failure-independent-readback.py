import pathlib,json,hashlib,os,ctypes,fcntl,datetime,stat
root=pathlib.Path('/Users/m1/builds/pinkha-next-255b921a');native=root/'topic-questions-native';phase=native/'mac1-topic-questions-r1-warm'
def read(p):return json.loads(p.read_bytes())
def binding(p):
 b=p.read_bytes();return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
r=read(phase/'receipt.json');c=read(phase/'managed-lease-closure.json');d=read(native/'controller-r2-dispatch.json')
assert r['source']=='556a6b62391dca6fa5cc4c485f0e75bb09abec07' and r['exitCode']==1 and not r['nativeAcceptance'] and not r['startedMethods']
assert r['inputsUnchanged'] and r['dependencyUnchanged'] and r['configurationUnchanged'] and r['sourceCount']==293 and r['dependencyCount']==417
assert c['verified'] and len(c['children'])==4 and all(x['verified'] for x in c['children'])
launches=r['ownedLaunches'];assert len(launches)==4
for ch,la in zip(c['children'],launches):assert ch['pid']==la['pid'] and ch['label']==la['label'] and ch['group']['typeinfo']==la['pgid']
leasePath=pathlib.Path('/Users/m1/.local/state/mac-storage/leases')/(r['storagePlan']['job_key']+'.direct-swiftpm.json')
lease=read(leasePath);assert lease['state']=='finished' and lease['closure_state']=='verified' and lease['pid']==d['pid']
assert lease['agent_id']=='agent-30674a23edc04dc3b3771c6d255c64dd' and lease['conversation_id']=='conv-255b921ab603498188a57fe1ea49dfdb'
observations=[]
for identity in [{'label':'controller','pid':d['pid'],'pgid':d['pgid']}]+launches:
 q={'label':identity['label'],'numericPID':identity['pid'],'declaredPGID':identity['pgid'],'notSignalAuthority':True}
 for key,fun,num in [('pidState',os.kill,identity['pid']),('groupState',os.killpg,identity['pgid'])]:
  try:fun(num,0);q[key]='PRESENT_NUMERIC_OBSERVATION_ONLY'
  except ProcessLookupError:q[key]='ESRCH'
  except PermissionError:q[key]='EPERM'
 observations.append(q)
old=read(root/'heading-paragraph-native/mac1-heading-paragraph-r2-lifecycle-reviewed/receipt.json')
lockpaths=[root/'.research-native.lock',pathlib.Path('/Users/m1/.local/state/mac-storage/locks')/r['storagePlan']['workspace_lock_key'],pathlib.Path('/Users/m1/.local/state/mac-storage/locks')/old['storagePlan']['workspace_lock_key']]
locks=[]
for p in lockpaths:
 with p.open('r+') as f:
  fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append({'path':str(p),'free':True});fcntl.flock(f.fileno(),fcntl.LOCK_UN)
log=phase/'swift-test.log';raw=log.read_bytes();assert hashlib.sha256(raw).hexdigest()==r['logSHA256']
lines=raw.decode('utf8',errors='replace').splitlines();diagnostics=[]
for i,line in enumerate(lines):
 if 'error:' in line and line not in [x['line'] for x in diagnostics]:
  diagnostics.append({'line':line,'context':lines[max(0,i-2):min(len(lines),i+5)]})
cache=pathlib.Path('/Users/m1/caches/DerivedData/pinkha-next-255b921a-source-drop-review')
products=cache/'out/Products';inventory={}
for p in sorted(products.rglob('*')):
 s=p.lstat();rel=p.relative_to(products).as_posix()
 if stat.S_ISREG(s.st_mode):inventory[rel]={'type':'file','bytes':s.st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'mode':stat.S_IMODE(s.st_mode)}
 elif stat.S_ISDIR(s.st_mode):inventory[rel]={'type':'directory','mode':stat.S_IMODE(s.st_mode)}
 elif stat.S_ISLNK(s.st_mode):inventory[rel]={'type':'symlink','target':os.readlink(p),'mode':stat.S_IMODE(s.st_mode)}
 else:raise AssertionError(str(p))
proof=phase/'independent-failure-readback-r1';proof.mkdir()
out={'schema':'pinkha-topic-questions-compile-failure-independent-readback/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':r['source'],'rawOutcome':'COMPILE_FAILURE_ZERO_METHODS','receipt':binding(phase/'receipt.json'),'log':binding(log),'managedClosure':binding(phase/'managed-lease-closure.json'),'managedLease':binding(leasePath),'controllerDispatch':binding(native/'controller-r2-dispatch.json'),'historicalAllFourChildrenVerified':c,'currentNumericObservations':observations,'locks':locks,'managedLeaseFinished':lease['finished'],'nativeEnded':r['ended'],'sourceCount':293,'dependencyCount':417,'appGrammar':[{k:x[k] for k in ['path','exitCode','closureVerified']} for x in r['appGrammar']],'diagnostics':diagnostics,'productsRoot':str(products),'productsManifest':inventory,'productsBytes':sum(x.get('bytes',0) for x in inventory.values()),'noNewTestBundleExecution':True}
p=proof/'receipt.json';p.write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
print(json.dumps({'proof':binding(p),'receipt':out['receipt'],'log':out['log'],'lease':out['managedLease'],'leaseFinished':lease['finished'],'observations':observations,'locks':len(locks),'children':len(c['children']),'grammar':out['appGrammar'],'diagnostics':diagnostics,'productsCount':len(inventory),'productsBytes':out['productsBytes'],'productsFileCount':sum(x['type']=='file' for x in inventory.values())}),flush=True)
