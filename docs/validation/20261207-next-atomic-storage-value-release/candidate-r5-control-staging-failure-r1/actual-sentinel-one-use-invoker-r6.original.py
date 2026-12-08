import datetime,hashlib,json,os,socket,stat,sys
from pathlib import Path
D=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r6-protoc-extraction-candidate/candidate')
assert socket.gethostname()=='development-server' and os.getuid()==os.geteuid()==0
def exact(name,digest):
 p=D/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();q=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
 assert hashlib.sha256(b).hexdigest()==digest,name
 return b
intent=json.loads(exact('one-use-invocation-intent-r6.json','5e54494f0f24fd1ac0181b8558fd262a5214429f365191c0631e92fec291a318'))
proof=json.loads(exact('actual-native-public-full-readback-r6.json','22afc26e174634993b72364b310b87f26c82f753441cba39776a362a10eced69'))
exact('root-one-original-atomic-candidate10-grant-r5.json','66e9578fc514f4da97bef96a5964dfee1f0e8e8060399b863130dc3786779000')
exact('root-allocation.json','62a428bdb5ab65712d06dfe4ffdb6c9a7ea1538b234775a8ec39fd296832153f')
exact('launch-spec.json','17e7ddae1a6da26693b06a6878e8ef5453d59f1e0e4d0954ca7efc8a75dffc83')
exact('gcp_launcher.current-role-r1.py','023cadd6f94b296ec3323ec23d6c8a4325dc54cab6d1639a9e1ceec096f2e2fc')
exact('actual-control-payload-r6.json','99bd61560fe368811bc7c09f23ced1c1c1cc100131cd6841b533fd496bffd6dc')
assert proof['status']=='ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH' and proof['allFullBodyAndGitBlobEqual'] is True
assert proof['publicCommit']=='cd7d14b128650f9a47b6968d459b19097d73eb60' and len(proof['fresh15PayloadInputs'])==15
assert intent['maximumInvocations']==1 and intent['automaticRetry'] is False and intent['candidateAuthorized'] is True
assert not os.path.lexists(intent['gcpExecutionDirectory'])
argv=['/usr/bin/python3',str(D/'gcp_launcher.current-role-r1.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256','17e7ddae1a6da26693b06a6878e8ef5453d59f1e0e4d0954ca7efc8a75dffc83','--expected-launcher-sha256','023cadd6f94b296ec3323ec23d6c8a4325dc54cab6d1639a9e1ceec096f2e2fc']
assert intent['argv']==argv
marker=D/'one-use-dispatch-start-r6.json';source=D/'actual-sentinel-one-use-invoker-r6.py'
assert not os.path.lexists(marker) and not os.path.lexists(source)
with source.open('xb') as f:f.write(Path(__file__).read_bytes());f.flush();os.fsync(f.fileno())
record={'schema':'pinkha.atomic-storage-one-use-dispatch/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'EXACT_LOCAL_EXEC_REQUESTED_REMOTE_ADMISSION_UNKNOWN','pid':os.getpid(),'pgid':os.getpgrp(),'parentPID':os.getppid(),'argv':argv,'grantSHA256':intent['grantSHA256'],'intentSHA256':'5e54494f0f24fd1ac0181b8558fd262a5214429f365191c0631e92fec291a318','publicReadbackSHA256':'22afc26e174634993b72364b310b87f26c82f753441cba39776a362a10eced69','sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'nativeAdmissionObserved':False,'remoteIdentityObserved':False,'automaticRetry':False}
fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:json.dump(record,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'oneUseMarker':str(marker),'localPID':os.getpid(),'status':record['status']}),flush=True)
os.execv(argv[0],argv)
