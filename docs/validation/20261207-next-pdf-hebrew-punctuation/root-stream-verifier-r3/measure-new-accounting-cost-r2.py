from pathlib import Path
import ast,datetime,hashlib,json,os,resource,stat,time
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'pdf-hebrew-punctuation-root-stream-failure-diagnosis-r1'
source=B/'pdf-hebrew-punctuation-root-stream-verifier-r3/verify-original-punctuation-packet-stream-r3.py'
s=source.read_text();assert hashlib.sha256(s.encode()).hexdigest()=='83be7f384ebdfefacc8ea8449a1d5ad5334734f12af9e7039c0949ea754909ef'
if os.getpgrp()!=os.getpid():os.setsid()
assert os.getpgrp()==os.getpid()
chosen=[n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name in ('group','budget')];assert len(chosen)==2
accounting={'lastFullCheckStarted':None,'currentGroupRSS':0,'immutableNodes':None,'immutableBytes':0,'samples':0,'maximumFullCheckGapSeconds':0.0}
env={'P':Path,'MIB':1024**2,'BASE':source.parent,'CANCEL':None,'STOP':time.monotonic()+5,'ACTIVE':{os.getpid():{}},'RETIRED':{},
'resource':resource,'time':time,'os':os,'stat':stat,'ACCOUNTING':accounting,'ACCOUNTING_INTERVAL_SECONDS':0.05,'ACCOUNTING_MAXIMUM_GAP_SECONDS':0.1,
'ERR':source.parent/'root-stream-r3.stderr','STDIN':source.parent/'root-stream-r3.stdin','RECEIPT':source.parent/'root-stream-r3.receipt.json'}
assert all(not os.path.lexists(env[n]) for n in ('ERR','STDIN','RECEIPT'))
exec(compile(ast.Module(body=chosen,type_ignores=[]),'<only-two-accounting-functions>','exec'),env)
t=time.perf_counter();cpu=time.process_time()
for _ in range(50):last=env['budget']()
first={'calls':50,'wallSeconds':time.perf_counter()-t,'cpuSeconds':time.process_time()-cpu,'lastObservation':last}
t=time.perf_counter();cpu=time.process_time();calls=0
while time.perf_counter()-t<1.5:
 last=env['budget']();calls+=1
 assert calls<250000 and time.perf_counter()-t<5
last=env['budget'](force=True)
loop={'calls':calls+1,'wallSeconds':time.perf_counter()-t,'cpuSeconds':time.process_time()-cpu,'lastObservation':last}
assert accounting['samples']>=10 and accounting['maximumFullCheckGapSeconds']<=0.1
baseline=D/'actual-owned-accounting-cost-r2.json';raw=baseline.read_bytes();assert hashlib.sha256(raw).hexdigest()=='75f65271a1e32b244530b34f95161ba3c5e238786f8cd44f179c54c39849bef2'
v={'schema':'pinkha-owned-gcp-new-accounting-cost-only/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':str(source),'sourceSHA256':hashlib.sha256(s.encode()).hexdigest(),'ownPID':os.getpid(),'ownPGID':os.getpgrp(),'scope':'Exact new group/budget functions only on own process/session. No parser or packet, Mac, child, Native or synthetic acceptance.','baseline':{'path':str(baseline),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()},'first50':first,'boundedActiveLoop':loop,'samples':accounting['samples'],'maximumFullGroupGapSeconds':accounting['maximumFullCheckGapSeconds'],'kernelSelfPeakBytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'manualHoldReleased':False,'spawnedChildren':0,'nativeInvocations':0,'runtimeOutputsAbsent':all(not os.path.lexists(env[n]) for n in ('ERR','STDIN','RECEIPT'))}
p=D/'actual-new-accounting-cost-r2.json';data=(json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
with p.open('xb') as f:f.write(data)
q=D/'measure-new-accounting-cost-r2.py'
with q.open('xb') as f:f.write(Path(__file__).read_bytes())
print(json.dumps({'path':str(p),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'measurementSource':{'path':str(q),'bytes':q.stat().st_size,'sha256':hashlib.sha256(q.read_bytes()).hexdigest()},'value':v}))
