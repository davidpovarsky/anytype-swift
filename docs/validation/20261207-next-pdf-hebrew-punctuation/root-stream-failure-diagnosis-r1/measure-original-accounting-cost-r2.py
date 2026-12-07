from pathlib import Path
import ast,datetime,hashlib,json,os,resource,stat,time
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'pdf-hebrew-punctuation-root-stream-failure-diagnosis-r1'
D.mkdir(exist_ok=True)
source=B/'pdf-hebrew-punctuation-root-stream-verifier-r2/verify-original-punctuation-packet-stream-r2.py'
s=source.read_text();assert hashlib.sha256(s.encode()).hexdigest()=='b630add157984303f6a35771d7cc2762bf22c6cfd85f0ff21cbb9557940da2f8'
if os.getpgrp()!=os.getpid():os.setsid()
assert os.getpgrp()==os.getpid()
chosen=[n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name in ('group','budget')]
assert len(chosen)==2
environment={'P':Path,'MIB':1024**2,'BASE':source.parent,'CANCEL':None,'STOP':time.monotonic()+15,'ACTIVE':{os.getpid():{}},'RETIRED':{},'resource':resource,'time':time,'os':os,'stat':stat}
exec(compile(ast.Module(body=chosen,type_ignores=[]),'<only-two-accounting-functions>','exec'),environment)
times=[];start=time.perf_counter();startCPU=time.process_time()
for i in range(50):
 t=time.perf_counter();last=environment['budget']();times.append(time.perf_counter()-t)
 assert time.perf_counter()-start<10
accounting={'calls':len(times),'wallSeconds':time.perf_counter()-start,'cpuSeconds':time.process_time()-startCPU,'minimumSeconds':min(times),'maximumSeconds':max(times),'meanSeconds':sum(times)/len(times),'medianSeconds':sorted(times)[len(times)//2],'lastObservation':last,'numericProcEntries':sum(p.name.isdigit() for p in Path('/proc').iterdir())}
manifest=B/'pdf-hebrew-punctuation-baseline-full-seal-r2/postflight-r2/readback/archive-manifest.json'
b=manifest.read_bytes();assert len(b)==338371 and hashlib.sha256(b).hexdigest()=='6967749e5e757fa19d8e9468e8d9c68721f9b2ca8cf9436f947e34246ee14947'
start=time.perf_counter();startCPU=time.process_time()
for i in range(50):
 q=hashlib.sha256()
 with manifest.open('rb') as f:
  for c in iter(lambda:f.read(65536),b''):q.update(c)
 assert q.hexdigest()=='6967749e5e757fa19d8e9468e8d9c68721f9b2ca8cf9436f947e34246ee14947'
hashing={'calls':50,'inputBytesPerCall':len(b),'actualBytesHashed':50*len(b),'wallSeconds':time.perf_counter()-start,'cpuSeconds':time.process_time()-startCPU,'inputPath':str(manifest),'inputSHA256':q.hexdigest()}
proof={'schema':'pinkha-owned-gcp-accounting-cost-only/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':str(source),'sourceSHA256':hashlib.sha256(s.encode()).hexdigest(),'ownPID':os.getpid(),'ownPGID':os.getpgrp(),'scope':'Only exact group/budget functions measured against this own process/session; comparison hashes existing immutable small manifest. No packet stream, parser replay, synthetic acceptance or Mac invocation.','actualAccounting':accounting,'actualManifestHashing':hashing,'kernelSelfPeakBytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'manualHoldReleased':False,'nativeInvocations':0,'spawnedChildren':0}
p=D/'actual-owned-accounting-cost-r2.json';data=(json.dumps(proof,sort_keys=True,indent=2)+'\n').encode()
with p.open('xb') as f:f.write(data)
print(json.dumps({'path':str(p),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'value':proof}))
