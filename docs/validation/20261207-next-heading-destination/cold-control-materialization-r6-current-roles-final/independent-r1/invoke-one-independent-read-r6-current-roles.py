import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r6-current-roles-final/independent-r1')
expected={'cold-control-independent-read-r6-current-roles.py': (19425, 'c0e74f2e836e78cbb4d6523b2e6effa271e19cbef6fc6058bdb7fb5dc58be9df'), 'launch-cold-control-independent-read-r6-current-roles.py': (7662, '3039cff02af8b458ffad54b4451578f4513354fe75c634691cc8510e30ccdc47'), 'root-one-original-stage-independent-read-grant-r6.json': (20260, '4c22dfb349551e1ab4ee69afaacf4a2f7026238047bffce5eac484a3884c7d6a'), 'full-public-source-and-actual-readback-r6.json': (9504, '9944d01b6d76c0909e5ed68ea0fb1708d2cdbc1fac65b5e51d85010ad04a9451'), 'exclusive-independent-read-intent-r6.json': (4016, '3698909ec789aab139208b53002b3697f1bcfbc85ca9b902eddff49c1618ac45')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['cold-control-independent-read-r6-current-roles-transport.json', 'cold-control-independent-read-r6-current-roles-stdout.bin', 'cold-control-independent-read-r6-current-roles-stderr.bin', 'cold-control-independent-closure-r6-current-roles.json', 'cold-controller-stage-r6-current-roles.json', 'independent-read-started-r6-current-roles.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-heading-cold-independent-read-started/2','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-original-stage-independent-read-grant-r6.json'][1],'intentSHA256':expected['exclusive-independent-read-intent-r6.json'][1],'count':1,'nativeInvocations':0,'state':'ONE_ORIGINAL_LAUNCHER_EXEC_NOW'}
with (D/'independent-read-started-r6-current-roles.json').open('x') as f:json.dump(record,f,sort_keys=True,indent=2);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-cold-control-independent-read-r6-current-roles.py')])
