import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r5-current-peers-final/independent-r1')
expected={'cold-control-independent-read-r5-current-peers.py': (19425, '56c717f71a2e7c089fa3abfb98c5bcdb56e28904ff134313fe060b051d22a671'), 'launch-cold-control-independent-read-r5-current-peers.py': (7662, 'aa8a0e401e5bfbbd1726a738b58c1fb949f4b0642bba7caec9d146fd902cbfc2'), 'root-one-original-stage-independent-read-grant-r5.json': (7479, '775a4018531e936d00d646333d770ac629da89f20ab3c365f3c51c46f44eb929'), 'full-public-source-and-actual-readback-r5.json': (9452, '6764d2094b2f97e3f4b88cf3e4a91b1e8b8c6997d03ba98701590f806bf44299'), 'exclusive-independent-read-intent-r5.json': (2864, '6f46f33dee0b924482b415ae74153f2e0a7e63390b63fd57fce2e3e7e36b38e6')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['cold-control-independent-read-r5-current-peers-transport.json', 'cold-control-independent-read-r5-current-peers-stdout.bin', 'cold-control-independent-read-r5-current-peers-stderr.bin', 'cold-control-independent-closure-r5-current-peers.json', 'cold-controller-stage-r5-current-peers.json', 'independent-read-started-r5-current-peers.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-heading-cold-independent-read-started/2','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-original-stage-independent-read-grant-r5.json'][1],'intentSHA256':expected['exclusive-independent-read-intent-r5.json'][1],'count':1,'nativeInvocations':0,'state':'ONE_ORIGINAL_LAUNCHER_EXEC_NOW'}
with (D/'independent-read-started-r5-current-peers.json').open('x') as f:json.dump(record,f,sort_keys=True,indent=2);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-cold-control-independent-read-r5-current-peers.py')])
