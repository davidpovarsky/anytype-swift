import datetime,hashlib,json,os,socket,stat,sys
from pathlib import Path
D=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-nested-framing/baseline/outer/execution-bound-r1')
assert socket.gethostname()=='development-server' and os.getuid()==os.geteuid()==0
def exact(name,digest):
 p=D/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();q=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
 assert hashlib.sha256(b).hexdigest()==digest,name
 return b
intent=json.loads(exact('one-use-invocation-intent-baseline15-r5.json','a009c4e09c1db2384f335f7fefd33190d402943a4c0f845558fd70e5b0a92721'))
proof=json.loads(exact('actual-native-public-full-readback-baseline15-r5.json','9582f4833f6069c618651b3bc8ca087c665997b9f7c5d72bbde4c425359745d9'))
exact('/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-nested-framing/root-one-original-bookmark15-r5-native-grant-r1.json','3cddee31069d669d5baf2c099aa7d747b5a3444ab7645e3aea4357ef968914b4')
exact('root-allocation.json','a2ebf0e694dd8d839336ac77c8aadb1438bc272d6b1532dee4c817ce2f086bde')
exact('launch-spec.json','c2ffa1f00b9b26e92e78537a75a7b98ac81bdd10da63acf024bb0ddf5b623f11')
exact('gcp_launcher.execution-bound.py','8510f5faeb962963d69d176d8a421210b714fde2f5af4dfb231da6bde33ff817')
exact('actual-control-payload-baseline15-r5.private.json','9951364b6b861b367f4ca13a64edbbe8e1d95523a523e307f2644e3da8d3ae1a')
assert proof['status']=='ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH' and proof['allFullBodyAndGitBlobEqual'] is True
assert proof['publicCommit']=='be0dc00475062523dab126a64c292a028ab9d246' and len(proof['fresh27PayloadInputs'])==27
assert intent['maximumInvocations']==1 and intent['automaticRetry'] is False and intent['candidateAuthorized'] is False
assert not os.path.lexists(intent['gcpExecutionDirectory'])
argv=['/usr/bin/python3',str(D/'gcp_launcher.execution-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256','c2ffa1f00b9b26e92e78537a75a7b98ac81bdd10da63acf024bb0ddf5b623f11','--expected-launcher-sha256','8510f5faeb962963d69d176d8a421210b714fde2f5af4dfb231da6bde33ff817']
assert intent['argv']==argv
marker=D/'one-use-dispatch-start-baseline15-r5.json';source=D/'actual-sentinel-one-use-invoker-baseline15-r5.py'
assert not os.path.lexists(marker) and not os.path.lexists(source)
with source.open('xb') as f:f.write(Path(__file__).read_bytes());f.flush();os.fsync(f.fileno())
record={'schema':'pinkha.bookmark15-one-use-dispatch/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'EXACT_LOCAL_EXEC_REQUESTED_REMOTE_ADMISSION_UNKNOWN','pid':os.getpid(),'pgid':os.getpgrp(),'parentPID':os.getppid(),'argv':argv,'grantSHA256':intent['grantSHA256'],'intentSHA256':'a009c4e09c1db2384f335f7fefd33190d402943a4c0f845558fd70e5b0a92721','publicReadbackSHA256':'9582f4833f6069c618651b3bc8ca087c665997b9f7c5d72bbde4c425359745d9','sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'nativeAdmissionObserved':False,'remoteIdentityObserved':False,'automaticRetry':False}
fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:json.dump(record,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'oneUseMarker':str(marker),'localPID':os.getpid(),'status':record['status']}),flush=True)
os.execv(argv[0],argv)
