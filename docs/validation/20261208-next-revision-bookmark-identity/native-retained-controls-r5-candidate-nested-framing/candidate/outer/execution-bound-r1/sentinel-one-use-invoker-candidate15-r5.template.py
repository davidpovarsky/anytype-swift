import datetime,hashlib,json,os,socket,stat,sys
from pathlib import Path
D=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing/candidate/outer/execution-bound-r1')
assert socket.gethostname()=='development-server' and os.getuid()==os.geteuid()==0
def exact(name,digest):
 p=D/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();q=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
 assert hashlib.sha256(b).hexdigest()==digest,name
 return b
intent=json.loads(exact('one-use-invocation-intent-candidate15-r5.json','05f0eee8d1cea882c497f271df9245a0ccf8ee9f9585a3b185f1ff00ad89d739'))
proof=json.loads(exact('actual-native-public-full-readback-candidate15-r5.json','da7d542941a94444c903bd1061ed22f28e41bbe4ccb2d08d6e263d1e26025a43'))
exact('/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing/root-one-original-bookmark15-candidate-r5-native-grant-r1.json','e56eb235d3646db4eb41fbcfa4a6105ddc028e42f681ad6847a4761290649248')
exact('root-allocation.json','f878e6f0bbe3523e29bdafd25546af89e1df3975eb9d5a5aea43eddfe0187b85')
exact('launch-spec.json','2090d0004f8cee879c90010a98722048e8e8458a1af08c5b7d3907d2a4dbdea4')
exact('gcp_launcher.execution-bound.py','20547d863469ddf4ecf34641d3dde0745422067bdffcbca2d0921a326965e167')
exact('actual-control-payload-candidate15-r5.private.json','e120f107a4709e0ab95b3ed08113d8b48580ca357edd85e1df95dfe9ca2f2f4a')
assert proof['status']=='ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH' and proof['allFullBodyAndGitBlobEqual'] is True
assert proof['publicCommit']=='82e27c259c54b1fa597e51e311780f13fc85887b' and len(proof['fresh27PayloadInputs'])==27
assert intent['maximumInvocations']==1 and intent['automaticRetry'] is False and intent['candidateAuthorized'] is True
assert not os.path.lexists(intent['gcpExecutionDirectory'])
argv=['/usr/bin/python3',str(D/'gcp_launcher.execution-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256','2090d0004f8cee879c90010a98722048e8e8458a1af08c5b7d3907d2a4dbdea4','--expected-launcher-sha256','20547d863469ddf4ecf34641d3dde0745422067bdffcbca2d0921a326965e167']
assert intent['argv']==argv
marker=D/'one-use-dispatch-start-candidate15-r5.json';source=D/'actual-sentinel-one-use-invoker-candidate15-r5.py'
assert not os.path.lexists(marker) and not os.path.lexists(source)
with source.open('xb') as f:f.write(Path(__file__).read_bytes());f.flush();os.fsync(f.fileno())
record={'schema':'pinkha.bookmark15-one-use-dispatch/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'EXACT_LOCAL_EXEC_REQUESTED_REMOTE_ADMISSION_UNKNOWN','pid':os.getpid(),'pgid':os.getpgrp(),'parentPID':os.getppid(),'argv':argv,'grantSHA256':intent['grantSHA256'],'intentSHA256':'05f0eee8d1cea882c497f271df9245a0ccf8ee9f9585a3b185f1ff00ad89d739','publicReadbackSHA256':'da7d542941a94444c903bd1061ed22f28e41bbe4ccb2d08d6e263d1e26025a43','sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'nativeAdmissionObserved':False,'remoteIdentityObserved':False,'automaticRetry':False}
fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:json.dump(record,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'oneUseMarker':str(marker),'localPID':os.getpid(),'status':record['status']}),flush=True)
os.execv(argv[0],argv)
