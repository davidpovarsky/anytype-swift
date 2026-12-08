import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-original-callout-native10-preparation-r1/baseline/control-materialization-bound-r1')
expected={'materialize-callout10-baseline-native-controls-r1.py': (1369092, '9a6d2a6e15058c02295ecaed3ebca79af7a881ddf533302456cbaf476b9d1065'), 'launch-materialize-callout10-baseline-controls-r1.py': (5624, '825fc709c36dd1b5489e9c6bb04063e9f1c9fe4cd3a204a147801b105db0c017'), 'root-one-callout10-baseline-native-allocation-r1.json': (7760, 'eefdc09de3fde9fa6021ab80c7eb030816a45f1ea0314c9ea42d6a0bb7c338a6'), 'full-safe-control-public-readback-r1.json': (11011, '47aaac5e3723e5915edc2598091ffb4b07772c0c58101ce849ca0753c866d6d5'), 'exclusive-source-stage-intent-r1.json': (2349, 'f172ed26fdc3d5f1e2bcdbb17ceddcbf94b3b33a5b6d16fac68b46174f0ae03d')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['native-control-materialization-r1-transport.json', 'native-control-materialization-r1-stdout.bin', 'native-control-materialization-r1-stderr.bin', 'source-stage-invocation-r1.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-callout10-baseline-one-authorized-control-stage-invocation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-callout10-baseline-native-allocation-r1.json'][1],'intentSHA256':expected['exclusive-source-stage-intent-r1.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'cd4888214297ecdd0d3aeb14cab5b7964e957c7b','publicReadbackSHA256':expected['full-safe-control-public-readback-r1.json'][1]}
with (D/'source-stage-invocation-r1.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-materialize-callout10-baseline-controls-r1.py')])
