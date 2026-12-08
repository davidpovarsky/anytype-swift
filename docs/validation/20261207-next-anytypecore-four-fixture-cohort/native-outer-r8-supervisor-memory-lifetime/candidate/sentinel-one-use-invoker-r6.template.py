import datetime,hashlib,json,os,socket,stat,sys
from pathlib import Path
D=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r8-supervisor-memory-lifetime/candidate')
assert socket.gethostname()=='development-server' and os.getuid()==os.geteuid()==0
def exact(name,digest):
 p=D/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();q=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
 assert hashlib.sha256(b).hexdigest()==digest,name
 return b
intent=json.loads(exact('one-use-invocation-intent-r6.json','10ca155e53fc1a2b649c100a46de6411d343ff5d92c206a6e61c2d5a37207661'))
proof=json.loads(exact('actual-native-public-full-readback-r6.json','9cfad638479ea05fb8fec55252e00f5bffd204e3ef4c9b03604eb29e7199faad'))
exact('/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r8-supervisor-memory-lifetime/root-one-original-candidate-r6-native-grant-r1.json','e7111237cf34ef863df33a1eb3d03072e2ed42c89c9130a996645a107bad259f')
exact('root-allocation.json','8947a19b9b1f6342ba3294a8bca972dba9d3f0b8e30a0d5503f3f0769adb3638')
exact('launch-spec.json','6e71f45b69e98bd2a73a7a6708b09e2e265fb7e534a1136f0f07e53dd230fdf1')
exact('gcp_launcher.review-bound.py','365e8f93ce32cfcc3c5c8ee70f532436077767424f591d2fbab4fb2b0314d1db')
exact('actual-control-payload-r6.json','d45c461b6c52a392f4db0058984c19796f016dae5d406fe515a4c8e2bd271036')
assert proof['status']=='ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH' and proof['allFullBodyAndGitBlobEqual'] is True
assert proof['publicCommit']=='4ca55c5339d62ee7bcd705fd34ae747d61e14f94' and len(proof['fresh20PayloadInputs'])==20
assert intent['maximumInvocations']==1 and intent['automaticRetry'] is False and intent['candidateAuthorized'] is True
assert not os.path.lexists(intent['gcpExecutionDirectory'])
argv=['/usr/bin/python3',str(D/'gcp_launcher.review-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256','6e71f45b69e98bd2a73a7a6708b09e2e265fb7e534a1136f0f07e53dd230fdf1','--expected-launcher-sha256','365e8f93ce32cfcc3c5c8ee70f532436077767424f591d2fbab4fb2b0314d1db']
assert intent['argv']==argv
marker=D/'one-use-dispatch-start-r6.json';source=D/'actual-sentinel-one-use-invoker-r6.py'
assert not os.path.lexists(marker) and not os.path.lexists(source)
with source.open('xb') as f:f.write(Path(__file__).read_bytes());f.flush();os.fsync(f.fileno())
record={'schema':'pinkha.core40-one-use-dispatch/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'EXACT_LOCAL_EXEC_REQUESTED_REMOTE_ADMISSION_UNKNOWN','pid':os.getpid(),'pgid':os.getpgrp(),'parentPID':os.getppid(),'argv':argv,'grantSHA256':intent['grantSHA256'],'intentSHA256':'10ca155e53fc1a2b649c100a46de6411d343ff5d92c206a6e61c2d5a37207661','publicReadbackSHA256':'9cfad638479ea05fb8fec55252e00f5bffd204e3ef4c9b03604eb29e7199faad','sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'nativeAdmissionObserved':False,'remoteIdentityObserved':False,'automaticRetry':False}
fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:json.dump(record,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'oneUseMarker':str(marker),'localPID':os.getpid(),'status':record['status']}),flush=True)
os.execv(argv[0],argv)
