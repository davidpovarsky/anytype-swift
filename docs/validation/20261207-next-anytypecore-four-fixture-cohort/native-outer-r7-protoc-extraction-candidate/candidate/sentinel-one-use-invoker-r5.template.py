import datetime,hashlib,json,os,socket,stat,sys
from pathlib import Path
D=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/native-outer-r7-protoc-extraction-candidate/candidate')
assert socket.gethostname()=='development-server' and os.getuid()==os.geteuid()==0
def exact(name,digest):
 p=D/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();q=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
 assert hashlib.sha256(b).hexdigest()==digest,name
 return b
intent=json.loads(exact('one-use-invocation-intent-r5.json','ca46ecb600d19ddec1c271cddab49527dae0f5b1a320daff855951df92f62106'))
proof=json.loads(exact('actual-native-public-full-readback-r5.json','f33fe57c44ce1f68c5a582a7096ee6467fa27fbd207c179ae83aa456010e2040'))
exact('root-one-original-core40-independent-candidate-grant-r5.json','6b8376c98d5d6563b27000e33397627696ceb951452b68d298257eb51e5c2d66')
exact('root-allocation.json','fb778455b30863c3cb066bfa6ce35aa39b3fabbf56cdfc6e3d80283e0690c681')
exact('launch-spec.json','74aa30eede1dcd3a79e2fb07ca375e45bd725b9274f4e76772750d59e0d5dbca')
exact('gcp_launcher.execution-bound.py','82c776ab31b422a4070109ada5a72b640a37cf3c7a954ec33fad5079d9b8375a')
exact('actual-control-payload-r5.json','25f08323431db8f2161611b815edebeedc9d6a88dd3dcb76e7a277297581143e')
assert proof['status']=='ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH' and proof['allFullBodyAndGitBlobEqual'] is True
assert proof['publicCommit']=='f345c4cd6e2b73b9ef6ea901244eb467dd465584' and len(proof['fresh20PayloadInputs'])==20
assert intent['maximumInvocations']==1 and intent['automaticRetry'] is False and intent['candidateAuthorized'] is True
assert not os.path.lexists(intent['gcpExecutionDirectory'])
argv=['/usr/bin/python3',str(D/'gcp_launcher.execution-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256','74aa30eede1dcd3a79e2fb07ca375e45bd725b9274f4e76772750d59e0d5dbca','--expected-launcher-sha256','82c776ab31b422a4070109ada5a72b640a37cf3c7a954ec33fad5079d9b8375a']
assert intent['argv']==argv
marker=D/'one-use-dispatch-start-r5.json';source=D/'actual-sentinel-one-use-invoker-r5.py'
assert not os.path.lexists(marker) and not os.path.lexists(source)
with source.open('xb') as f:f.write(Path(__file__).read_bytes());f.flush();os.fsync(f.fileno())
record={'schema':'pinkha.core40-one-use-dispatch/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'EXACT_LOCAL_EXEC_REQUESTED_REMOTE_ADMISSION_UNKNOWN','pid':os.getpid(),'pgid':os.getpgrp(),'parentPID':os.getppid(),'argv':argv,'grantSHA256':intent['grantSHA256'],'intentSHA256':'ca46ecb600d19ddec1c271cddab49527dae0f5b1a320daff855951df92f62106','publicReadbackSHA256':'f33fe57c44ce1f68c5a582a7096ee6467fa27fbd207c179ae83aa456010e2040','sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'nativeAdmissionObserved':False,'remoteIdentityObserved':False,'automaticRetry':False}
fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:json.dump(record,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'oneUseMarker':str(marker),'localPID':os.getpid(),'status':record['status']}),flush=True)
os.execv(argv[0],argv)
