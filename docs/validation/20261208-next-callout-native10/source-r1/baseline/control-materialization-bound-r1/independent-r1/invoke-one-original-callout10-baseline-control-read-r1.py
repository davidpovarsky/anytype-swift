import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-original-callout-native10-preparation-r1/baseline/control-materialization-bound-r1/independent-r1')
expected={'callout10-baseline-control-independent-read-r1.py': (11832, 'd4582956bc909b0deec5890959ab54bb1e5c1a4e929fff79a07517478ffb4b68'), 'launch-callout10-baseline-control-independent-read-r1.py': (7014, '1828f9acec680d8fe4ce78be51eb413293cfe706dbb751eb1b5d8188e5c45a36'), 'root-one-callout10-baseline-native-allocation-r1.json': (7760, 'eefdc09de3fde9fa6021ab80c7eb030816a45f1ea0314c9ea42d6a0bb7c338a6'), 'full-public-readback-r1.json': (4715, '5cb4de7bfa57b781ce50efc3ebc6aad193c6328655f41e5148f28443de260a15'), 'exclusive-control-read-intent-r1.json': (2372, '699f16695d5b4bd3c61e3f2237cced39c5234723993670b35b1bc38b529adcad')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['callout10-baseline-control-independent-read-r1-transport.json', 'callout10-baseline-control-independent-read-r1-stdout.bin', 'callout10-baseline-control-independent-read-r1-stderr.bin', 'control-independent-read-invocation-r1.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-callout10-baseline-one-authorized-control-read-invocation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'authorizationRecordSHA256':expected['root-one-callout10-baseline-native-allocation-r1.json'][1],'intentSHA256':expected['exclusive-control-read-intent-r1.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceReadOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'ff934375960a9784c2b988bd373658b76f5bc590','publicReadbackSHA256':expected['full-public-readback-r1.json'][1]}
with (D/'control-independent-read-invocation-r1.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-callout10-baseline-control-independent-read-r1.py')])
