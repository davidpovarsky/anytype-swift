import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r4-unique-profile-final')
expected={'cold-controller-stage-r4-unique-profile.py': (821647, '3b9245f92883745355ee32912d895bef831721597e2be044747c367738538b64'), 'launch-cold-controller-stage-r4-unique-profile.py': (6171, 'c4286a062e1b818505f15fd3fb31d2b01e1963436de1472c382c5d93fe43dacb'), 'root-one-cold-native-unique-profile-allocation-r4.json': (10939, '845b20a091e4efe9796e84da51aa53aa23e271ad61892e9f757efe81faa855b1'), 'full-public-readback-r4.json': (10792, 'b19c87b24d622638a731caaafd7c2e217498f2cfd4c79e955e907af883ef003d'), 'exclusive-source-stage-intent-r4.json': (1474, '38330fcca16e0146cdf5e5cf4370be61f16428e4452862fb1688b1a5533fe0f6')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['cold-controller-stage-r4-unique-profile-transport.json', 'cold-controller-stage-r4-unique-profile-stdout.bin', 'cold-controller-stage-r4-unique-profile-stderr.bin', 'source-stage-invocation-r4.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-heading-one-authorized-cold-control-stage-invocation/2','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-cold-native-unique-profile-allocation-r4.json'][1],'intentSHA256':expected['exclusive-source-stage-intent-r4.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'11a951c8358f7f3b4ecd607e248597cafc0f2ee3','publicReadbackSHA256':expected['full-public-readback-r4.json'][1]}
with (D/'source-stage-invocation-r4.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-cold-controller-stage-r4-unique-profile.py')])
