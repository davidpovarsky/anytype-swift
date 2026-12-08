import datetime,hashlib,json,os,socket,stat,sys
from pathlib import Path
D=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/engine-bookmark-candidate-r6-runtime-binding-r1/execution-bound-r1')
assert socket.gethostname()=='development-server' and os.getuid()==os.geteuid()==0
def exact(name,digest):
 p=D/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();q=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
 assert hashlib.sha256(b).hexdigest()==digest,name
 return b
intent=json.loads(exact('one-use-invocation-intent-candidate15-r6.json','331a4ee1aaddb8c77f751c3073180cb4714fd5ba2aed6f0866f15b41e9149c33'))
proof=json.loads(exact('actual-native-public-full-readback-candidate15-r6.json','6093f391509dc3c5ff391ad0354234f0ca80b225ddbc30c160ab3ba8c44024b2'))
exact('/mnt/development/projects/evidence/pinkha-next-255b921a/root-bookmark-candidate-r6-live-allocation-integration-r1/root-one-original-bookmark15-r6-native-grant-r1.json','3cb9bbbf8d41a29b3f14af9ba27ed6289d4660648251d7c489c4ac0b0073035a')
exact('root-allocation.json','f214bbb687198ff44394ae66f829fce54d2afa08e40fddf308c04aae2e096f9d')
exact('launch-spec.json','8d8388b1ae64b59f839ceea7a957ce317fdcdae29deb6bb258543a242e111990')
exact('gcp_launcher.execution-bound.py','f448cba0afd9abb72ee4777e964d5b36f33c1317b790e7ea3f6e98b0fe813825')
exact('actual-control-payload-candidate15-r6.private.json','4197a6d1723fbc5d31a3330501d732bbb43ddb497cdae56930417a7c0d4172f0')
assert proof['status']=='ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH' and proof['allFullBodyAndGitBlobEqual'] is True
assert proof['publicCommit']=='f07eec8d9e9d402b17933dbfd05388a205fd3934' and len(proof['fresh27PayloadInputs'])==27
assert intent['maximumInvocations']==1 and intent['automaticRetry'] is False and intent['candidateAuthorized'] is True
assert not os.path.lexists(intent['gcpExecutionDirectory'])
argv=['/usr/bin/python3',str(D/'gcp_launcher.execution-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256','8d8388b1ae64b59f839ceea7a957ce317fdcdae29deb6bb258543a242e111990','--expected-launcher-sha256','f448cba0afd9abb72ee4777e964d5b36f33c1317b790e7ea3f6e98b0fe813825']
assert intent['argv']==argv
marker=D/'one-use-dispatch-start-candidate15-r6.json';source=D/'actual-sentinel-one-use-invoker-candidate15-r6.py'
assert not os.path.lexists(marker) and not os.path.lexists(source)
with source.open('xb') as f:f.write(Path(__file__).read_bytes());f.flush();os.fsync(f.fileno())
record={'schema':'pinkha.bookmark15-one-use-dispatch/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'EXACT_LOCAL_EXEC_REQUESTED_REMOTE_ADMISSION_UNKNOWN','pid':os.getpid(),'pgid':os.getpgrp(),'parentPID':os.getppid(),'argv':argv,'grantSHA256':intent['grantSHA256'],'intentSHA256':'331a4ee1aaddb8c77f751c3073180cb4714fd5ba2aed6f0866f15b41e9149c33','publicReadbackSHA256':'6093f391509dc3c5ff391ad0354234f0ca80b225ddbc30c160ab3ba8c44024b2','sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'nativeAdmissionObserved':False,'remoteIdentityObserved':False,'automaticRetry':False}
fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:json.dump(record,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'oneUseMarker':str(marker),'localPID':os.getpid(),'status':record['status']}),flush=True)
os.execv(argv[0],argv)
