import datetime,hashlib,json,os,socket,stat,sys
from pathlib import Path
D=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r6-pcm-tmp-candidate/candidate')
assert socket.gethostname()=='development-server' and os.getuid()==os.geteuid()==0
def exact(name,digest):
 p=D/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();q=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
 assert hashlib.sha256(b).hexdigest()==digest,name
 return b
intent=json.loads(exact('one-use-invocation-intent-r4.json','18d09f8e9fecf4f05750ce5de94363130dd1a832f5f305171cce2c5a2b7fb1a5'))
proof=json.loads(exact('actual-native-public-full-readback-r4.json','8bb558a3e7933a381885538efaef52ef8df5fcc078fb573c629e837c82f64979'))
exact('root-one-original-core40-independent-candidate-grant-r4.json','32c3b9fb662725151a4c34411b7a7bc6c5b9d22758bd03fb306e134330a2d99a')
exact('root-allocation.json','6c2a83d15e74099e5513566df122bed09d7407bbe2ae56440679149f38e8eeb7')
exact('launch-spec.json','958d58fc5be2df19a8dfbfe2c79c7cd8f5f6682187c7e7dc1173843874f419c3')
exact('gcp_launcher.execution-bound.py','846ded0c9b5968eafd5f9bc618cd04c0acd5b479670e83c5080bc218f84d3197')
exact('actual-control-payload-r4.json','2cafac57842506ee015aa6dce49577e3e647407da2f780ef7456a9ba9fc38481')
assert proof['status']=='ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH' and proof['allFullBodyAndGitBlobEqual'] is True
assert proof['publicCommit']=='f1228586a6a2bd454dff98d2d792249e3a628900' and len(proof['fresh20PayloadInputs'])==20
assert intent['maximumInvocations']==1 and intent['automaticRetry'] is False and intent['candidateAuthorized'] is True
assert not os.path.lexists(intent['gcpExecutionDirectory'])
argv=['/usr/bin/python3',str(D/'gcp_launcher.execution-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256','958d58fc5be2df19a8dfbfe2c79c7cd8f5f6682187c7e7dc1173843874f419c3','--expected-launcher-sha256','846ded0c9b5968eafd5f9bc618cd04c0acd5b479670e83c5080bc218f84d3197']
assert intent['argv']==argv
marker=D/'one-use-dispatch-start-r4.json';source=D/'actual-sentinel-one-use-invoker-r4.py'
assert not os.path.lexists(marker) and not os.path.lexists(source)
with source.open('xb') as f:f.write(Path(__file__).read_bytes());f.flush();os.fsync(f.fileno())
record={'schema':'pinkha.core40-one-use-dispatch/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'EXACT_LOCAL_EXEC_REQUESTED_REMOTE_ADMISSION_UNKNOWN','pid':os.getpid(),'pgid':os.getpgrp(),'parentPID':os.getppid(),'argv':argv,'grantSHA256':intent['grantSHA256'],'intentSHA256':'18d09f8e9fecf4f05750ce5de94363130dd1a832f5f305171cce2c5a2b7fb1a5','publicReadbackSHA256':'8bb558a3e7933a381885538efaef52ef8df5fcc078fb573c629e837c82f64979','sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'nativeAdmissionObserved':False,'remoteIdentityObserved':False,'automaticRetry':False}
fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:json.dump(record,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'oneUseMarker':str(marker),'localPID':os.getpid(),'status':record['status']}),flush=True)
os.execv(argv[0],argv)
