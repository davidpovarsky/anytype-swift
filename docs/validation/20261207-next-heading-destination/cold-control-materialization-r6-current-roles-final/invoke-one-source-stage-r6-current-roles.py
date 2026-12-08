import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r6-current-roles-final')
expected={'cold-controller-stage-r6-current-roles.py': (822195, '432ffa8986edefed267bdf444b465d8ccf685ae54d4255fd21dd97bd60decfa1'), 'launch-cold-controller-stage-r6-current-roles.py': (6165, '4c83832ac86bf367863410f03c529e80a942c7d76983a2f0b6fd40fb6c2c79c2'), 'root-one-cold-native-current-role-allocation-r6.json': (10796, '106541c4ca24c79df27d4f85099ef6cf6a8e12d29f3df58564955e17a487a3b5'), 'full-public-readback-r6.json': (9257, 'd7a9b027419e077784a7fbcbffd0fed3b04565d642f8a5566c1e0cd91aa75a00'), 'exclusive-source-stage-intent-r6.json': (2503, 'e69e669f9a4495e7c5a9760df16d6e839d51faeb659ff5a0ccddad43c6e8f96e')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['cold-controller-stage-r6-current-roles-transport.json', 'cold-controller-stage-r6-current-roles-stdout.bin', 'cold-controller-stage-r6-current-roles-stderr.bin', 'source-stage-invocation-r6.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-heading-one-authorized-cold-control-stage-invocation/2','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-cold-native-current-role-allocation-r6.json'][1],'intentSHA256':expected['exclusive-source-stage-intent-r6.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'64253a6727f0ea24abc11c72a1e52df40e281efb','publicReadbackSHA256':expected['full-public-readback-r6.json'][1]}
with (D/'source-stage-invocation-r6.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-cold-controller-stage-r6-current-roles.py')])
