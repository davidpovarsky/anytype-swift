import datetime,hashlib,json,os,socket,stat,sys
from pathlib import Path
D=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r5-pcm-tmp-baseline/baseline')
assert socket.gethostname()=='development-server' and os.getuid()==os.geteuid()==0
def exact(name,digest):
 p=D/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();q=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
 assert hashlib.sha256(b).hexdigest()==digest,name
 return b
intent=json.loads(exact('one-use-invocation-intent-r4.json','f9d81ff22672129b004b6d5089621348a7b286d94fe8a6116582ce9192d4bd48'))
proof=json.loads(exact('actual-native-public-full-readback-r4.json','e9b49660394da59f4b5aa7597662648f3fdce2d5f04a735fcefc2dda0104958e'))
exact('root-one-original-baseline40-grant-r4-bound-paths-r1.json','1cf2e600cd3dcb43c0ce0558b1c56c242c9133a4db530fbcb6015458e66f4918')
exact('root-allocation.json','8ba2cf7883fcff70fbbd0eff9b36b7dbc48b937f393836ee811ab15bf5b825e6')
exact('launch-spec.json','8b91edc3f8aa1be6228ce6ab3d671ecbae2a9c1d9721a6a356124682114ece13')
exact('gcp_launcher.execution-bound.py','47cc433d59e82892d59d265f6412e130083ad0aa86ed8e5e68a0a6ad21fc9265')
exact('actual-control-payload-r4.json','f74df67cec57b62110ea8fd7bf2ba94afa6ae9f0225aebfe464bd9227e9843f9')
assert proof['status']=='ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH' and proof['allFullBodyAndGitBlobEqual'] is True
assert proof['publicCommit']=='f1c535cd0b30f12da681d9abf91fe16431a287a6' and len(proof['fresh19PayloadInputs'])==19
assert intent['maximumInvocations']==1 and intent['automaticRetry'] is False and intent['candidateAuthorized'] is False
assert not os.path.lexists(intent['gcpExecutionDirectory'])
argv=['/usr/bin/python3',str(D/'gcp_launcher.execution-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256','8b91edc3f8aa1be6228ce6ab3d671ecbae2a9c1d9721a6a356124682114ece13','--expected-launcher-sha256','47cc433d59e82892d59d265f6412e130083ad0aa86ed8e5e68a0a6ad21fc9265']
assert intent['argv']==argv
marker=D/'one-use-dispatch-start-r4.json';source=D/'actual-sentinel-one-use-invoker-r4.py'
assert not os.path.lexists(marker) and not os.path.lexists(source)
with source.open('xb') as f:f.write(Path(__file__).read_bytes());f.flush();os.fsync(f.fileno())
record={'schema':'pinkha.core40-one-use-dispatch/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'EXACT_LOCAL_EXEC_REQUESTED_REMOTE_ADMISSION_UNKNOWN','pid':os.getpid(),'pgid':os.getpgrp(),'parentPID':os.getppid(),'argv':argv,'grantSHA256':intent['grantSHA256'],'intentSHA256':'f9d81ff22672129b004b6d5089621348a7b286d94fe8a6116582ce9192d4bd48','publicReadbackSHA256':'e9b49660394da59f4b5aa7597662648f3fdce2d5f04a735fcefc2dda0104958e','sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'nativeAdmissionObserved':False,'remoteIdentityObserved':False,'automaticRetry':False}
fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:json.dump(record,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'oneUseMarker':str(marker),'localPID':os.getpid(),'status':record['status']}),flush=True)
os.execv(argv[0],argv)
