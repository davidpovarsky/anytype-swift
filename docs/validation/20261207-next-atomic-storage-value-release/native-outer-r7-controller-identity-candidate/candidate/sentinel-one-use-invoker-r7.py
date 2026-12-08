import datetime,hashlib,json,os,socket,stat,sys
from pathlib import Path
D=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r7-controller-identity-candidate/candidate')
assert socket.gethostname()=='development-server' and os.getuid()==os.geteuid()==0
def exact(name,digest):
 p=D/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();q=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
 assert hashlib.sha256(b).hexdigest()==digest,name
 return b
intent=json.loads(exact('one-use-invocation-intent-r7.json','2a5bd9f04c83c2537b6c3fe230e05efa603e9241af7a7de3198e683f4943876a'))
proof=json.loads(exact('actual-native-public-full-readback-r7.json','766a17c9be8e0540c4d7dfc1b9219da04bb3fdf583c6c6d0e7e506f2105d2c40'))
exact('root-one-original-atomic-candidate10-grant-r6.json','a95745a1bb2258119be70cff7e2e39a4bf8816b0a21c2632893d78544d2338d2')
exact('root-allocation.json','6d61a009b85ab3e74246c867753e080084e4ad1d8856f19e8347d9df11a2c335')
exact('launch-spec.json','fb399296bf1b8caec7ef30f65bbbc96fd023ef9f4b971f784bc7103907c0dabe')
exact('gcp_launcher.review-bound.py','4a705a85268b5297c04806df87188b7d121a75a24b074b79e32d1fbe7e79f5c7')
exact('actual-control-payload-r7.json','c03704c92ded52232c736e82d0b415e1cccb7b2ee594584b55e2893804f184c3')
assert proof['status']=='ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH' and proof['allFullBodyAndGitBlobEqual'] is True
assert proof['publicCommit']=='6e8b60a8e7624ffd6c4d15447adbf402e6b54b28' and len(proof['fresh15PayloadInputs'])==15
assert intent['maximumInvocations']==1 and intent['automaticRetry'] is False and intent['candidateAuthorized'] is True
assert not os.path.lexists(intent['gcpExecutionDirectory'])
argv=['/usr/bin/python3',str(D/'gcp_launcher.review-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256','fb399296bf1b8caec7ef30f65bbbc96fd023ef9f4b971f784bc7103907c0dabe','--expected-launcher-sha256','4a705a85268b5297c04806df87188b7d121a75a24b074b79e32d1fbe7e79f5c7']
assert intent['argv']==argv
marker=D/'one-use-dispatch-start-r7.json';source=D/'actual-sentinel-one-use-invoker-r7.py'
assert not os.path.lexists(marker) and not os.path.lexists(source)
with source.open('xb') as f:f.write(Path(__file__).read_bytes());f.flush();os.fsync(f.fileno())
record={'schema':'pinkha.atomic-storage-one-use-dispatch/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'EXACT_LOCAL_EXEC_REQUESTED_REMOTE_ADMISSION_UNKNOWN','pid':os.getpid(),'pgid':os.getpgrp(),'parentPID':os.getppid(),'argv':argv,'grantSHA256':intent['grantSHA256'],'intentSHA256':'2a5bd9f04c83c2537b6c3fe230e05efa603e9241af7a7de3198e683f4943876a','publicReadbackSHA256':'766a17c9be8e0540c4d7dfc1b9219da04bb3fdf583c6c6d0e7e506f2105d2c40','sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'nativeAdmissionObserved':False,'remoteIdentityObserved':False,'automaticRetry':False}
fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:json.dump(record,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'oneUseMarker':str(marker),'localPID':os.getpid(),'status':record['status']}),flush=True)
os.execv(argv[0],argv)
