import datetime,hashlib,json,os,socket,stat,sys
from pathlib import Path
D=Path('/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/native-outer-r4-pcm-tmp-baseline/baseline')
assert socket.gethostname()=='development-server' and os.getuid()==os.geteuid()==0
def exact(name,digest):
 p=D/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();q=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
 assert hashlib.sha256(b).hexdigest()==digest,name
 return b
intent=json.loads(exact('one-use-invocation-intent-r4.json','51642812c3bf0dff13690ce1f319c16bb314a2388bfddb672964931d21d0ddd0'))
proof=json.loads(exact('actual-native-public-full-readback-r4.json','2acb1f62f114bf0cadf1917b575d8e51591b17d5da6290b4aa5ed975d8f9cf6e'))
exact('root-one-original-atomic-baseline10-grant-r4.json','26f71a5f22ad07c4c48ae89cdc0b313aca3209e9e6fe3a513e167cf17d3b8aab')
exact('root-allocation.json','c99cf3d4961c315dfbed417c41766103be30d3bfec6f064172db069c1e5e6f82')
exact('launch-spec.json','0f896d9ae6f1c849633452edbe91fb260bbcaf08836db6cbd6d2e8ff4fdced56')
exact('gcp_launcher.review-bound.py','4adbc0560cab4380778ffa0222b6e03ffbe06abd89442a6ec0f1ee62bb597bb6')
exact('actual-control-payload-r4.json','5964f8d6b95555985b778894c58413c6e5ab10a9a7a3ff40c81dae8f0601e0cf')
assert proof['status']=='ALL_ACTUAL_GRANT_CONTROLS_PAYLOAD_FULLY_READ_BACK_BEFORE_DISPATCH' and proof['allFullBodyAndGitBlobEqual'] is True
assert proof['publicCommit']=='4d1f463f2fbceb64e7838eb8e1486af27fdb21ba' and len(proof['fresh14PayloadInputs'])==14
assert intent['maximumInvocations']==1 and intent['automaticRetry'] is False and intent['candidateAuthorized'] is False
assert not os.path.lexists(intent['gcpExecutionDirectory'])
argv=['/usr/bin/python3',str(D/'gcp_launcher.review-bound.py'),'--launch-spec',str(D/'launch-spec.json'),'--launch-spec-sha256','0f896d9ae6f1c849633452edbe91fb260bbcaf08836db6cbd6d2e8ff4fdced56','--expected-launcher-sha256','4adbc0560cab4380778ffa0222b6e03ffbe06abd89442a6ec0f1ee62bb597bb6']
assert intent['argv']==argv
marker=D/'one-use-dispatch-start-r4.json';source=D/'actual-sentinel-one-use-invoker-r4.py'
assert not os.path.lexists(marker) and not os.path.lexists(source)
with source.open('xb') as f:f.write(Path(__file__).read_bytes());f.flush();os.fsync(f.fileno())
record={'schema':'pinkha.atomic-storage-one-use-dispatch/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'EXACT_LOCAL_EXEC_REQUESTED_REMOTE_ADMISSION_UNKNOWN','pid':os.getpid(),'pgid':os.getpgrp(),'parentPID':os.getppid(),'argv':argv,'grantSHA256':intent['grantSHA256'],'intentSHA256':'51642812c3bf0dff13690ce1f319c16bb314a2388bfddb672964931d21d0ddd0','publicReadbackSHA256':'2acb1f62f114bf0cadf1917b575d8e51591b17d5da6290b4aa5ed975d8f9cf6e','sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'nativeAdmissionObserved':False,'remoteIdentityObserved':False,'automaticRetry':False}
fd=os.open(marker,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:json.dump(record,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'oneUseMarker':str(marker),'localPID':os.getpid(),'status':record['status']}),flush=True)
os.execv(argv[0],argv)
