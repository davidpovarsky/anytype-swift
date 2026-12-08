import datetime,hashlib,json,os,socket,stat,sys
from pathlib import Path
D=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r4-current-pdf-identity/baseline')
assert socket.gethostname()=='development-server' and os.getuid()==os.geteuid()==0
def exact(name,digest):
 p=D/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();q=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
 assert hashlib.sha256(b).hexdigest()==digest,name
 return b
intent=json.loads(exact('one-use-invocation-intent-r3.json','6021cbdd9f4554129fe884810d277cf2344bc80613726f6f7334fa103209779e'))
proof=json.loads(exact('actual-native-public-full-readback-r3.json','9d5db3337b58c22de9cea76b7fe73a9a6323f38af55e8ff38afd5cad2db01741'))
exact('root-one-original-baseline40-grant-r3.json','0be85a855fe1f075f60dcfb2adb25f2197cabfb03e43d060e5b80cd3748c253d')
exact('root-allocation.json','80ae13a41336a9ae5fa6961c681695da447c34a56e6907329fa941108e704557')
exact('launch-spec.json','207037d9795504d74c31c8fa3bb36ae8a9e64bd8430502ad2edc0ec5f7cfa6d2')
exact('gcp_launcher.execution-bound.py','b0427609bbcce473e391e0416e28e4c37a91071e0993871559209d6ffdc709c0')
exact('actual-control-payload-r3.json','88178208a90f08b713d326762bcd8de9fc4f89320655448e02d2de11136f9a35')
assert proof['status']=='ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH' and proof['allFullBodyAndGitBlobEqual'] is True
assert proof['publicCommit']=='658dbe0e3d4454671b5a80961ca4f8b9327fc376' and len(proof['fresh19PayloadInputs'])==19
assert intent['maximumInvocations']==1 and intent['automaticRetry'] is False and intent['candidateAuthorized'] is False
assert not os.path.lexists(intent['gcpExecutionDirectory'])
argv=['/usr/bin/python3',str(D/'gcp_launcher.execution-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256','207037d9795504d74c31c8fa3bb36ae8a9e64bd8430502ad2edc0ec5f7cfa6d2','--expected-launcher-sha256','b0427609bbcce473e391e0416e28e4c37a91071e0993871559209d6ffdc709c0']
assert intent['argv']==argv
marker=D/'one-use-dispatch-start-r3.json';source=D/'actual-sentinel-one-use-invoker-r3.py'
assert not os.path.lexists(marker) and not os.path.lexists(source)
with source.open('xb') as f:f.write(Path(__file__).read_bytes());f.flush();os.fsync(f.fileno())
record={'schema':'pinkha.core40-one-use-dispatch/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'EXACT_LOCAL_EXEC_REQUESTED_REMOTE_ADMISSION_UNKNOWN','pid':os.getpid(),'pgid':os.getpgrp(),'parentPID':os.getppid(),'argv':argv,'grantSHA256':intent['grantSHA256'],'intentSHA256':'6021cbdd9f4554129fe884810d277cf2344bc80613726f6f7334fa103209779e','publicReadbackSHA256':'9d5db3337b58c22de9cea76b7fe73a9a6323f38af55e8ff38afd5cad2db01741','sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'nativeAdmissionObserved':False,'remoteIdentityObserved':False,'automaticRetry':False}
fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:json.dump(record,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'oneUseMarker':str(marker),'localPID':os.getpid(),'status':record['status']}),flush=True)
os.execv(argv[0],argv)
