import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-original-callout-native10-preparation-r1/candidate/source-stage-bound-r1/independent-r1')
expected={'source-independent-read-r1.py': (6149, '4abb059320a7e614c45d5779323568656efdce7041494577be1e5e80367a2832'), 'launch-source-independent-read-r1.py': (6492, 'f408657fc33018daeac0d38c83d133437811d3569c02e9f05ac364f1c015ba1f'), 'recorded-root-final-source-read-authorization-r1.json': (2476, 'b3150b5a27932ff441a7b8b48daf68dafbbfa3efd40fa20098f4b79fb35fdcd5'), 'full-public-readback-r1.json': (7406, '5c95a25bc5790135ce377dcfaafc680413d1cbf2bf8ff03684157062c206377e'), 'exclusive-source-read-intent-r1.json': (2372, 'c307f0078ab237372466ad9e57e7e34b1251784361e4da3d9a05138f146a52d1')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['source-independent-read-r1-transport.json', 'source-independent-read-r1-stdout.bin', 'source-independent-read-r1-stderr.bin', 'source-independent-read-invocation-r1.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-callout10-candidate-one-authorized-final-source-read-invocation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'authorizationRecordSHA256':expected['recorded-root-final-source-read-authorization-r1.json'][1],'intentSHA256':expected['exclusive-source-read-intent-r1.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceReadOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'041c4f45ce9a4e997afc8d559885229644add866','publicReadbackSHA256':expected['full-public-readback-r1.json'][1]}
with (D/'source-independent-read-invocation-r1.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-source-independent-read-r1.py')])
