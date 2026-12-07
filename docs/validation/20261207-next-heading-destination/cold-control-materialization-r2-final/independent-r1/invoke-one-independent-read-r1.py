import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r2-final/independent-r1')
expected={'cold-control-independent-read-r2.py': (18158, 'f21f33a6e938a0a625c2ede79460606f1ad39adde3bff5090fd84681c3f7c26d'), 'launch-cold-control-independent-read-r2.py': (7316, 'b48b6ab6d69c845b4f2b3232fc8cf9b76536a3703b8632616a88b432f7dfc90f'), 'root-one-independent-source-stage-read-r2.json': (3885, '5972e07532d6a33b265ac305b42ec46ff831ab3f9c5d88df70fd1963fa70c504'), 'full-public-readback-r1.json': (8365, '169852ffff8eb670a264fc7607c43949dcd02110ab77e83caecc507d057c3b8b'), 'exclusive-independent-read-intent-r1.json': (705, '2207d7031bcdbab3387fcb8bc8e3c336ae56725d4f79d95915d0dd74ca59c1ef')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['cold-control-independent-read-r2-transport.json','cold-control-independent-read-r2-stdout.bin','cold-control-independent-read-r2-stderr.bin','cold-control-independent-closure-r2.json','cold-controller-stage-r2.json','independent-read-started-r1.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-heading-cold-independent-read-started/2','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-independent-source-stage-read-r2.json'][1],'intentSHA256':expected['exclusive-independent-read-intent-r1.json'][1],'count':1,'nativeInvocations':0,'state':'ONE_ORIGINAL_LAUNCHER_EXEC_NOW'}
with (D/'independent-read-started-r1.json').open('x') as f:json.dump(record,f,sort_keys=True,indent=2);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-cold-control-independent-read-r2.py')])
