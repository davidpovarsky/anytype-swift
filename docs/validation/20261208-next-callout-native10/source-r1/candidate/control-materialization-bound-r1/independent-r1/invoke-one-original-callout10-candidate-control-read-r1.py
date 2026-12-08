import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-original-callout-native10-preparation-r1/candidate/control-materialization-bound-r1/independent-r1')
expected={'callout10-candidate-control-independent-read-r1.py': (11863, '5b383a5373ef08dd2a5ffbc88f61f4f6d9a4ad06d9dcc4d240ebd92c7ccd3f22'), 'launch-callout10-candidate-control-independent-read-r1.py': (7022, '801ca229927cf2fb5e36be46dc1f60b9ec5437992d25fe3236c1da765433bced'), 'root-one-callout10-candidate-native-allocation-r1.json': (10958, 'e1be58a35d383fdcdaa223580d3eac814e3d48602ab54c3f2837de135ea8d1d2'), 'full-public-readback-r1.json': (4144, '66f1dfedfdfe72973183a5d0ecefadf96d375be809720d5ff01465cf5f726fd7'), 'exclusive-control-read-intent-r1.json': (2381, '95af63a13cfa6b563a97035cffd6f8e77c31a0da4d46351c1e8d7787d8579737')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['callout10-candidate-control-independent-read-r1-transport.json', 'callout10-candidate-control-independent-read-r1-stdout.bin', 'callout10-candidate-control-independent-read-r1-stderr.bin', 'control-independent-read-invocation-r1.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-callout10-candidate-one-authorized-control-read-invocation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'authorizationRecordSHA256':expected['root-one-callout10-candidate-native-allocation-r1.json'][1],'intentSHA256':expected['exclusive-control-read-intent-r1.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceReadOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'83cb418eaa096f3643051583e7704fc1cfff53d4','publicReadbackSHA256':expected['full-public-readback-r1.json'][1]}
with (D/'control-independent-read-invocation-r1.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-callout10-candidate-control-independent-read-r1.py')])
