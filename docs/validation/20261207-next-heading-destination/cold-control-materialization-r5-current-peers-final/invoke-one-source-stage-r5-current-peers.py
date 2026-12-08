import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r5-current-peers-final')
expected={'cold-controller-stage-r5-current-peers.py': (822264, '2e254c7491db533380598e30deebc82c4cccc8b2a8e99651c8c83740d5415a81'), 'launch-cold-controller-stage-r5-current-peers.py': (6165, 'ef448fa05be47595e086f422c2c43150235e8d33c585046caaa513c463f7c191'), 'root-one-cold-native-current-peer-allocation-r5.json': (12197, '86a8a1c5f9e4272f266886d7e803beb12053fa0e502ebaba83fa5395339dd98f'), 'full-public-readback-r5.json': (9241, '06ad839bb696a6d41c80cfd577090211c96252a1537aa4cf7dbfa00a84006d17'), 'exclusive-source-stage-intent-r5.json': (2061, '8a0ff105cac5f48bee90b89d02b41e942ea65294ee5567d50799e33359ccf3c6')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['cold-controller-stage-r5-current-peers-transport.json', 'cold-controller-stage-r5-current-peers-stdout.bin', 'cold-controller-stage-r5-current-peers-stderr.bin', 'source-stage-invocation-r5.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-heading-one-authorized-cold-control-stage-invocation/2','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-cold-native-current-peer-allocation-r5.json'][1],'intentSHA256':expected['exclusive-source-stage-intent-r5.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'c0e0b60c94aa06b1f543ba51b4af1f48b1892d8f','publicReadbackSHA256':expected['full-public-readback-r5.json'][1]}
with (D/'source-stage-invocation-r5.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-cold-controller-stage-r5-current-peers.py')])
