import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-shared-documents-core18-native-preparation-r1/control-materialization-bound-r1')
expected={'materialize-shared-documents-core18-native-controls-r1.py': (1424828, '920cd453e2ef7d36ab69391f340dc3ae9823dfe1375b256bbf51202bd6de819b'), 'launch-materialize-shared-documents-core18-controls-r1.py': (5635, 'd50c82b86cd7f841e9facb8beb77acfdcb9ffe29accc97679e17bef9f2eb7eb2'), 'root-one-shared-documents-core18-native-allocation-r1.json': (7715, 'e6ec8a13cf6846aec4fe5a557eb2358d81841d8df8aff8b5f6eea5f3009cc669'), 'full-safe-control-public-readback-r1.json': (14259, 'e35f89af637033f325431c726de384eaff1afaa947677be8400368e0aef397ed'), 'exclusive-source-stage-intent-r1.json': (2353, '74421371d06760f4310905728f4db9449ad1ef309753304ae41772715b8feac1')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['native-control-materialization-r1-transport.json', 'native-control-materialization-r1-stdout.bin', 'native-control-materialization-r1-stderr.bin', 'source-stage-invocation-r1.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-shared-documents-core18-one-authorized-control-stage-invocation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-shared-documents-core18-native-allocation-r1.json'][1],'intentSHA256':expected['exclusive-source-stage-intent-r1.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'e0faef382714b76724eb21566033ff842a60e925','publicReadbackSHA256':expected['full-safe-control-public-readback-r1.json'][1]}
with (D/'source-stage-invocation-r1.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-materialize-shared-documents-core18-controls-r1.py')])
