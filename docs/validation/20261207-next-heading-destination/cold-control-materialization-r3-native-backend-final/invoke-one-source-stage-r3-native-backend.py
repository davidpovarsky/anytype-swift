import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r3-native-backend-final')
expected={'cold-controller-stage-r3-native-backend.py': (819730, '227ebe78f977ba64db1d7affa6ca4e0d216ce51183749a9fbccda7b8c50cdbfd'), 'launch-cold-controller-stage-r3-native-backend.py': (6171, '6068c8f255373ce2159df42468129de6d8e966443d6f8b6e96392798d5987b8c'), 'root-one-cold-native-backend-allocation-r3.json': (8477, 'e7af6ef6d52a219e6655ca71fa02c5a4c00cf7cfe15c33fb9a0a8eccae7c1409'), 'full-public-readback-r3.json': (14521, 'ef828399cdb1ca85c74e9d5080b12889097cba5782c08dc69d9f46dd43b70961'), 'exclusive-source-stage-intent-r3.json': (1562, 'f549c6a72333de814e43c60506eba5e09a2caa7b277de1944ec6a09845566af7')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['cold-controller-stage-r3-native-backend-transport.json','cold-controller-stage-r3-native-backend-stdout.bin','cold-controller-stage-r3-native-backend-stderr.bin','source-stage-invocation-r3.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-heading-one-authorized-cold-control-stage-invocation/2','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-cold-native-backend-allocation-r3.json'][1],'intentSHA256':expected['exclusive-source-stage-intent-r3.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'4394ba55e5c9008052adca566fd0905ebc2e776c','publicReadbackSHA256':expected['full-public-readback-r3.json'][1]}
with (D/'source-stage-invocation-r3.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-cold-controller-stage-r3-native-backend.py')])
