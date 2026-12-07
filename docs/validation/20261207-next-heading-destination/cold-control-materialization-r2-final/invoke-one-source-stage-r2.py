import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r2-final')
expected={'cold-controller-stage-r2.py': (819877, 'db66893c7310854db0481ffd26e38a9f098bdcdbba8ba977930da6079f193fde'), 'launch-cold-controller-stage-r2.py': (5852, '11d73c9587968f4fbaf5a7e3be13fc703b02bb7328de409af3387882836d7815'), 'root-one-cold-control-source-stage-grant-r2.json': (5852, 'a7de5f960ec9d04602e649e7ab573c0019cd111b36cbfa7a0e71bf7c8728447d'), 'full-public-readback-r2.json': (6310, '72151dfdc507ae9c76ab45d7abbf3cf44968ca14cdd5b6c11b8805a77d9b07d5'), 'exclusive-source-stage-intent-r2.json': (701, 'd6179fd3c44de1d9d4a0bc9a7f87bb60bf1317d8ecc108433bcc26b52e75e10b')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['cold-controller-stage-r2-transport.json','cold-controller-stage-r2-stdout.bin','cold-controller-stage-r2-stderr.bin','source-stage-invocation-r2.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-heading-one-authorized-cold-control-stage-invocation/2','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-cold-control-source-stage-grant-r2.json'][1],'intentSHA256':expected['exclusive-source-stage-intent-r2.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'6a0084bc9994cb1f83b2f58d9970c43f81a874b2','publicReadbackSHA256':expected['full-public-readback-r2.json'][1]}
with (D/'source-stage-invocation-r2.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-cold-controller-stage-r2.py')])
