import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/native-capacity-evidence-r3/current-core-original-native-successor-r1/native-control-materialization-proposal-r1/materializer')
expected={'materialize-current-core400-r13-native-controls-r1.py': (1578600, 'fab48ad38d05a27a9503528092078d158f47312d834ed9571a2f50b6301ffe3e'), 'launch-materialize-current-core400-r13-controls-r1.py': (5666, '589c65f88c5dbf7c1e79be0579c6bc8236d5c8d44b6915674a5da0638be6e3d1'), 'root-one-current-core400-r13-control-materialization-allocation-r1.json': ('UNBOUND', 'UNBOUND'), 'root-one-research-study-core112-native-allocation-r1.json': ('UNBOUND', 'UNBOUND'), 'full-safe-control-public-readback-r1.json': ('UNBOUND', 'UNBOUND'), 'exclusive-source-stage-intent-r1.json': ('UNBOUND', 'UNBOUND')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['native-control-materialization-r1-transport.json', 'native-control-materialization-r1-stdout.bin', 'native-control-materialization-r1-stderr.bin', 'source-stage-invocation-r1.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-current-core400-r13-one-authorized-control-stage-invocation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-current-core400-r13-control-materialization-allocation-r1.json'][1],'intentSHA256':expected['exclusive-source-stage-intent-r1.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'UNBOUND_CURRENT_CORE400_CONTROL_PUBLICATION_R1','publicReadbackSHA256':expected['full-safe-control-public-readback-r1.json'][1]}
with (D/'source-stage-invocation-r1.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-materialize-current-core400-r13-controls-r1.py')])
