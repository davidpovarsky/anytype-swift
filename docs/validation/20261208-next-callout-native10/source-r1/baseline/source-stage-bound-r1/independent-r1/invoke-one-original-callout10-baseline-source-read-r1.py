import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-original-callout-native10-preparation-r1/baseline/source-stage-bound-r1/independent-r1')
expected={'source-independent-read-r1.py': (6145, '101b5611c196f439a70789df8c5ac78dc1d7547221b1e1f81a3e88e3155ac51e'), 'launch-source-independent-read-r1.py': (6489, 'e01f42db38708c03b221e53ce62a718b0fb7842687e386299b300c969b309e61'), 'recorded-root-final-source-read-authorization-r1.json': (2157, '762c021e75ae5ef834e716c22b73acd1b3027de897546ec1b56dc8f565bdfd0a'), 'full-public-readback-r1.json': (3421, '38a3ae6403f4f056afcbcf1ff75847b18eba726679843d9517569118b541d27e'), 'exclusive-source-read-intent-r1.json': (2365, '703ec242b35801f45f69472e809bd2466ae68517e6e9c937aba18bfd08b0e8d7')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['source-independent-read-r1-transport.json', 'source-independent-read-r1-stdout.bin', 'source-independent-read-r1-stderr.bin', 'source-independent-read-invocation-r1.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-callout10-baseline-one-authorized-final-source-read-invocation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'authorizationRecordSHA256':expected['recorded-root-final-source-read-authorization-r1.json'][1],'intentSHA256':expected['exclusive-source-read-intent-r1.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceReadOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'3bcdfada3545f67e9403e5a948c51f243ea56989','publicReadbackSHA256':expected['full-public-readback-r1.json'][1]}
with (D/'source-independent-read-invocation-r1.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-source-independent-read-r1.py')])
