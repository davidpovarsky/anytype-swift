import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-original-callout-native10-preparation-r1/candidate/control-materialization-bound-r1')
expected={'materialize-callout10-candidate-native-controls-r1.py': (1380464, '4464830b6cd2677905bef8dd83ec7112612f7bf476a9204143d3c4f03d1633be'), 'launch-materialize-callout10-candidate-controls-r1.py': (5628, 'eceec8d5d1763d125eb33de8be7da3cd40f3af699f03d67fa6a288af6ea089d5'), 'root-one-callout10-candidate-native-allocation-r1.json': (10958, 'e1be58a35d383fdcdaa223580d3eac814e3d48602ab54c3f2837de135ea8d1d2'), 'full-safe-control-public-readback-r1.json': (12401, 'a7fdec594725677e10c95b2460e363f12e531a64397d8c9551f3a966ea7680f5'), 'exclusive-source-stage-intent-r1.json': (2358, '14ca34f01e8565bdd093e1c67414176cb09773a61d9b6d032a1acd48d38140e6')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['native-control-materialization-r1-transport.json', 'native-control-materialization-r1-stdout.bin', 'native-control-materialization-r1-stderr.bin', 'source-stage-invocation-r1.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-callout10-candidate-one-authorized-control-stage-invocation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-callout10-candidate-native-allocation-r1.json'][1],'intentSHA256':expected['exclusive-source-stage-intent-r1.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'c5adb66fa1fdba00f41f6a533c085af805adda26','publicReadbackSHA256':expected['full-safe-control-public-readback-r1.json'][1]}
with (D/'source-stage-invocation-r1.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-materialize-callout10-candidate-controls-r1.py')])
