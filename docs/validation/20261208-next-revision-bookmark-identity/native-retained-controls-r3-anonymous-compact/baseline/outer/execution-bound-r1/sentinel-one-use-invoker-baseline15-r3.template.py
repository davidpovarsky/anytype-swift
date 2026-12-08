import datetime,hashlib,json,os,socket,stat,sys
from pathlib import Path
D=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r3-anonymous-compact/baseline/outer/execution-bound-r1')
assert socket.gethostname()=='development-server' and os.getuid()==os.geteuid()==0
def exact(name,digest):
 p=D/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();q=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
 assert hashlib.sha256(b).hexdigest()==digest,name
 return b
intent=json.loads(exact('one-use-invocation-intent-baseline15-r3.json','545d480e48ff1ad1312a625d41e8e1d61b9e10ce02fa2036b3cfbac5b32b18bd'))
proof=json.loads(exact('actual-native-public-full-readback-baseline15-r3.json','146a5821916f9d7d7793e589e0a849dc7d9dd9dc7ed1d3be680075df8f43f344'))
exact('/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r3-anonymous-compact/root-one-original-bookmark15-r3-native-grant-r1.json','9eafb41ad11b6dbe14b699d7b4fa4ff37a61ccd21230acadb47ccc11eb1a27c9')
exact('root-allocation.json','e8bc399bb335c4d7c6b3fd14ae92023e97fce27e33f1f27a9772d7cbf4868dcb')
exact('launch-spec.json','53a2e60a0863a8e83233171807acc2b8f2b704d7e7664e3536198817ff510897')
exact('gcp_launcher.execution-bound.py','254f0924a2e011a6f7acfb224fb4bf3da69a16503f5edfa5a36ec54698c3d81b')
exact('actual-control-payload-baseline15-r3.private.json','23d5ac2ae62cab1c2edfea19e04ffb284346f2b4b4f51c82f72e5e9d47e2641c')
assert proof['status']=='ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH' and proof['allFullBodyAndGitBlobEqual'] is True
assert proof['publicCommit']=='25d5539ee11baa9540ce905f6f5b00aa04cc92fb' and len(proof['fresh27PayloadInputs'])==27
assert intent['maximumInvocations']==1 and intent['automaticRetry'] is False and intent['candidateAuthorized'] is False
assert not os.path.lexists(intent['gcpExecutionDirectory'])
argv=['/usr/bin/python3',str(D/'gcp_launcher.execution-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256','53a2e60a0863a8e83233171807acc2b8f2b704d7e7664e3536198817ff510897','--expected-launcher-sha256','254f0924a2e011a6f7acfb224fb4bf3da69a16503f5edfa5a36ec54698c3d81b']
assert intent['argv']==argv
marker=D/'one-use-dispatch-start-baseline15-r3.json';source=D/'actual-sentinel-one-use-invoker-baseline15-r3.py'
assert not os.path.lexists(marker) and not os.path.lexists(source)
with source.open('xb') as f:f.write(Path(__file__).read_bytes());f.flush();os.fsync(f.fileno())
record={'schema':'pinkha.bookmark15-one-use-dispatch/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'EXACT_LOCAL_EXEC_REQUESTED_REMOTE_ADMISSION_UNKNOWN','pid':os.getpid(),'pgid':os.getpgrp(),'parentPID':os.getppid(),'argv':argv,'grantSHA256':intent['grantSHA256'],'intentSHA256':'545d480e48ff1ad1312a625d41e8e1d61b9e10ce02fa2036b3cfbac5b32b18bd','publicReadbackSHA256':'146a5821916f9d7d7793e589e0a849dc7d9dd9dc7ed1d3be680075df8f43f344','sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'nativeAdmissionObserved':False,'remoteIdentityObserved':False,'automaticRetry':False}
fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:json.dump(record,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'oneUseMarker':str(marker),'localPID':os.getpid(),'status':record['status']}),flush=True)
os.execv(argv[0],argv)
