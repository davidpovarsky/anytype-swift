import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r3-native-backend-final/independent-r1')
expected={'cold-control-independent-read-r3-native-backend.py': (19446, '7d74cf26302114eb64d527a6fae32c3e6a16f7f1400dbad00019785525a2e5db'), 'launch-cold-control-independent-read-r3-native-backend.py': (7669, '1e0a3ab4ce78eb7faa1f9662d8ecc4290675ff0f1971b1cb6bb17f2b2c0f34df'), 'root-one-original-independent-stage-read-r3.json': (9640, '24c38de5f286d6060e8f62d7834c222d26ab8a8d5209867d1cce50cc11b64488'), 'full-source-and-actual-public-readback-r3.json': (11402, 'b020de594d5b906a9154cca3ed03850cc3cdefc136882caffe6ec2ee065db076'), 'exclusive-independent-read-intent-r3.json': (1881, 'f9270ea77f7036fdf09f4d32c168c86ef72dbfa87d6212778e61cca8b37ba5a9')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['cold-control-independent-read-r3-native-backend-transport.json', 'cold-control-independent-read-r3-native-backend-stdout.bin', 'cold-control-independent-read-r3-native-backend-stderr.bin', 'cold-control-independent-closure-r3-native-backend.json', 'cold-controller-stage-r3-native-backend.json', 'independent-read-started-r3-native-backend.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-heading-cold-independent-read-started/2','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-original-independent-stage-read-r3.json'][1],'intentSHA256':expected['exclusive-independent-read-intent-r3.json'][1],'count':1,'nativeInvocations':0,'state':'ONE_ORIGINAL_LAUNCHER_EXEC_NOW'}
with (D/'independent-read-started-r3-native-backend.json').open('x') as f:json.dump(record,f,sort_keys=True,indent=2);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-cold-control-independent-read-r3-native-backend.py')])
