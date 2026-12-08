import datetime,hashlib,json,os,socket,stat,sys
from pathlib import Path
D=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r1/baseline/outer')
assert socket.gethostname()=='development-server' and os.getuid()==os.geteuid()==0
def exact(name,digest):
 p=D/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();q=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
 assert hashlib.sha256(b).hexdigest()==digest,name
 return b
intent=json.loads(exact('one-use-invocation-intent-baseline15-r1.json','d8c9109ded4ce881d19967ef87425b73ed8f32d5229111189aad79f64b3a99ee'))
proof=json.loads(exact('actual-native-public-full-readback-baseline15-r1.json','b4f215a53c0a56176e3cd2e728febbacd68684968caf96e446e9e3f26ef5cd59'))
exact('/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r1/root-one-original-bookmark-baseline15-native-grant-r1.json','23a2e78f90141f4fb206b7c7d72dbee4c7ddd26e89bcaba5ecf9853def54860c')
exact('root-allocation.json','cd6b19c0c79830fe3a6145beb8784448a00ad5ea607de1952e1c763c1b486d8a')
exact('launch-spec.json','8707cf8588dc3dd2614e05ca696918e7632ea69c682728a7ba4250f7504dbd7e')
exact('gcp_launcher.review-bound.py','8bcfcc1f4dd90a0563830178d75e22f09b9344b700867b473a5c90096cbe5aaa')
exact('actual-control-payload-baseline15-r1.json','c659f296b639d2ce3848bf99a98118e500f544ba27b81ea6f7c6a4752c3034a3')
assert proof['status']=='ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH' and proof['allFullBodyAndGitBlobEqual'] is True
assert proof['publicCommit']=='a47f7639fc7558f872456dcfb2fa190182675bd4' and len(proof['fresh27PayloadInputs'])==27
assert intent['maximumInvocations']==1 and intent['automaticRetry'] is False and intent['candidateAuthorized'] is False
assert not os.path.lexists(intent['gcpExecutionDirectory'])
argv=['/usr/bin/python3',str(D/'gcp_launcher.review-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256','8707cf8588dc3dd2614e05ca696918e7632ea69c682728a7ba4250f7504dbd7e','--expected-launcher-sha256','8bcfcc1f4dd90a0563830178d75e22f09b9344b700867b473a5c90096cbe5aaa']
assert intent['argv']==argv
marker=D/'one-use-dispatch-start-baseline15-r1.json';source=D/'actual-sentinel-one-use-invoker-baseline15-r1.py'
assert not os.path.lexists(marker) and not os.path.lexists(source)
with source.open('xb') as f:f.write(Path(__file__).read_bytes());f.flush();os.fsync(f.fileno())
record={'schema':'pinkha.bookmark15-one-use-dispatch/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'EXACT_LOCAL_EXEC_REQUESTED_REMOTE_ADMISSION_UNKNOWN','pid':os.getpid(),'pgid':os.getpgrp(),'parentPID':os.getppid(),'argv':argv,'grantSHA256':intent['grantSHA256'],'intentSHA256':'d8c9109ded4ce881d19967ef87425b73ed8f32d5229111189aad79f64b3a99ee','publicReadbackSHA256':'b4f215a53c0a56176e3cd2e728febbacd68684968caf96e446e9e3f26ef5cd59','sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'nativeAdmissionObserved':False,'remoteIdentityObserved':False,'automaticRetry':False}
fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:json.dump(record,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'oneUseMarker':str(marker),'localPID':os.getpid(),'status':record['status']}),flush=True)
os.execv(argv[0],argv)
