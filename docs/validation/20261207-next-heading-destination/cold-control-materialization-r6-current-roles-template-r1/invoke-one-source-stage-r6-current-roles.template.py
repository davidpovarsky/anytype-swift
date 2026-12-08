import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r6-current-roles-final')
expected={'cold-controller-stage-r6-current-roles.py': (0, 'UNBOUND_EXACT_FINAL_STAGE'), 'launch-cold-controller-stage-r6-current-roles.py': (0, 'UNBOUND_EXACT_FINAL_STAGE_TRANSPORT'), 'root-one-cold-native-current-role-allocation-r6.json': (0, 'UNBOUND_EXACT_ROOT_GRANT'), 'full-public-readback-r6.json': (0, 'UNBOUND_EXACT_FINAL_FULL_READBACK'), 'exclusive-source-stage-intent-r6.json': (0, 'UNBOUND_EXACT_SINGLE_INTENT')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['cold-controller-stage-r6-current-roles-transport.json', 'cold-controller-stage-r6-current-roles-stdout.bin', 'cold-controller-stage-r6-current-roles-stderr.bin', 'source-stage-invocation-r6.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-heading-one-authorized-cold-control-stage-invocation/2','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-cold-native-current-role-allocation-r6.json'][1],'intentSHA256':expected['exclusive-source-stage-intent-r6.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'UNBOUND_FINAL_FULL_PUBLICATION','publicReadbackSHA256':expected['full-public-readback-r6.json'][1]}
with (D/'source-stage-invocation-r6.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-cold-controller-stage-r6-current-roles.py')])
