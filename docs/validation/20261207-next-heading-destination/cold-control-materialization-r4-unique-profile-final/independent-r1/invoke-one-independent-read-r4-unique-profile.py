import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r4-unique-profile-final/independent-r1')
expected={'cold-control-independent-read-r4-unique-profile.py': (19454, '9707bb573ff1e5eefcb68071ddfea0b56194dd4ba1e88b7e541dee3db1a03c8b'), 'launch-cold-control-independent-read-r4-unique-profile.py': (7669, 'd498fcc07b5943e467daef5ae63799d1fb8282188ab18eb7956beaf3f98965e2'), 'root-one-original-stage-independent-read-grant-r4.json': (7564, 'f1161619e0f051bd5e7957f926741067492458287e9dea0a3dc67160b81265d6'), 'full-independent-source-and-actual-public-readback-r4.json': (8155, 'f0f5e2f39fab826f273bc0be1b08d6a446275deb6b499fe62cf12694a3921f6a'), 'exclusive-independent-read-intent-r4.json': (2985, 'bbc8116cb7344b1ae69cd337e6a532d684c5bb5884832ccd5c0117fd237b173d')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['cold-control-independent-read-r4-unique-profile-transport.json', 'cold-control-independent-read-r4-unique-profile-stdout.bin', 'cold-control-independent-read-r4-unique-profile-stderr.bin', 'cold-control-independent-closure-r4-unique-profile.json', 'cold-controller-stage-r4-unique-profile.json', 'independent-read-started-r4-unique-profile.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-heading-cold-independent-read-started/2','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-original-stage-independent-read-grant-r4.json'][1],'intentSHA256':expected['exclusive-independent-read-intent-r4.json'][1],'count':1,'nativeInvocations':0,'state':'ONE_ORIGINAL_LAUNCHER_EXEC_NOW'}
with (D/'independent-read-started-r4-unique-profile.json').open('x') as f:json.dump(record,f,sort_keys=True,indent=2);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-cold-control-independent-read-r4-unique-profile.py')])
