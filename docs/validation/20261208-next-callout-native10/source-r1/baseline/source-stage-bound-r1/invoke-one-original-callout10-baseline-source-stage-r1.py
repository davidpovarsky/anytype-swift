import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-original-callout-native10-preparation-r1/baseline/source-stage-bound-r1')
expected={'source-full-package-freeze-r1.py': (76539, '5f5c9e27a9d2fe3024d546b1a4d6dc4c2488694956cbd78fd2cb57e05dc67aae'), 'launch-source-full-package-freeze-r1.py': (5753, 'd066f9e2527a8702f65121cffb937a360902bf46a417cee78e724e60a8d81267'), 'root-one-original-callout10-baseline-source-stage-grant-r1.json': (6515, '0308c2070b6e8f9a444114a51ec448b1d65456c332f7eb4be796f89bf176a037'), 'full-public-readback-r1.json': (5694, '2ce916a0092a0eca7658128e229e574e145de20a9b8fbe1d7d162bd766e31112'), 'exclusive-source-stage-intent-r1.json': (2342, '231330ccdbb479782c32f8762a8f63e73dc8b403146e26901e2510be5aca735c')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['source-full-package-freeze-r1-transport.json', 'source-full-package-freeze-r1-stdout.bin', 'source-full-package-freeze-r1-stderr.bin', 'source-stage-invocation-r1.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-callout10-baseline-one-authorized-source-stage-invocation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-original-callout10-baseline-source-stage-grant-r1.json'][1],'intentSHA256':expected['exclusive-source-stage-intent-r1.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'01e6476ff955242971106c3a45d287c9ab69837c','publicReadbackSHA256':expected['full-public-readback-r1.json'][1]}
with (D/'source-stage-invocation-r1.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-source-full-package-freeze-r1.py')])
