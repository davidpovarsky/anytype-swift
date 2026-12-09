import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-shared-documents-core18-native-preparation-r1/control-materialization-bound-r1/independent-r1')
expected={'shared-documents-core18-control-independent-read-r1.py': (11987, 'cb397441c541d406bea18ea677e0c73bb8153a39390e9466b6a75e13c0039d2f'), 'launch-shared-documents-core18-control-independent-read-r1.py': (7045, '9a2d67a695cc31a763b51dfcec3299cdc40311539d32e6c46c2b8bcf847530bf'), 'root-one-shared-documents-core18-native-allocation-r1.json': (7715, 'e6ec8a13cf6846aec4fe5a557eb2358d81841d8df8aff8b5f6eea5f3009cc669'), 'full-public-readback-r1.json': (6023, '95ba1c8a5cafde55bee9e6a9f489d95e7c093d191c39161adcf43c08544204f6'), 'exclusive-control-read-intent-r1.json': (2376, 'f60b4eea73b20e69078e7afe7bd91e821460c61ff36494f493e663510afc6ea3')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['shared-documents-core18-control-independent-read-r1-transport.json', 'shared-documents-core18-control-independent-read-r1-stdout.bin', 'shared-documents-core18-control-independent-read-r1-stderr.bin', 'control-independent-read-invocation-r1.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-shared-documents-core18-one-authorized-control-read-invocation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'authorizationRecordSHA256':expected['root-one-shared-documents-core18-native-allocation-r1.json'][1],'intentSHA256':expected['exclusive-control-read-intent-r1.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceReadOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'9753954200b77bdade7ca17f30eb69994751c60d','publicReadbackSHA256':expected['full-public-readback-r1.json'][1]}
with (D/'control-independent-read-invocation-r1.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-shared-documents-core18-control-independent-read-r1.py')])
