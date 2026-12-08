import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/source-study-navigation-preclaim/native27-original-route-r1/control-materialization-r1/independent-r1')
expected={'study27-control-independent-read-r1.py': (11708, 'f79ef8100f620f179586b0eabefe55c91c059d9054af7ceaea5b3198925d9c7f'), 'launch-study27-control-independent-read-r1.py': (6951, '5e188b12d3393de396ef1f517d40179ea555d1a86acfca1d350af8f5c92c9895'), 'root-one-source-study27-native-allocation-r1.json': (11924, '09828f55f4d4c59c86428a0974391fb96663c84bb832c7e180edb555ab288ce9'), 'full-public-readback-r1.json': (2630, '3fdd1ec6456d3a89432f44156a929af4d78ba14c23ce2c1a10610e8ce831e886'), 'exclusive-control-read-intent-r1.json': (2221, '6075ca3fa2929e285459c01997085c8c4fb4f3fb8a857c2d052814cffcdf40c1')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['study27-control-independent-read-r1-transport.json', 'study27-control-independent-read-r1-stdout.bin', 'study27-control-independent-read-r1-stderr.bin', 'control-independent-read-invocation-r1.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-study27-one-authorized-control-read-invocation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'authorizationRecordSHA256':expected['root-one-source-study27-native-allocation-r1.json'][1],'intentSHA256':expected['exclusive-control-read-intent-r1.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceReadOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'68b6f09773bc881a288865f65e410e1edf959528','publicReadbackSHA256':expected['full-public-readback-r1.json'][1]}
with (D/'control-independent-read-invocation-r1.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-study27-control-independent-read-r1.py')])
