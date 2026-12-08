import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/source-study-navigation-preclaim/native27-original-route-r1/source-freeze-bound-r1')
expected={'source-full-package-freeze-r1.py': (76264, '459980eb60d326cfb2b39f9dafc9d1679e3cc7d4c3f9a3b50d2dd0db72e433de'), 'launch-source-full-package-freeze-r1.py': (5756, '1d25ee86671cc6ceab6438d03bd2d93e66d8e6b949f61ad4fa73bc75c65cdde9'), 'root-one-original-study27-source-stage-grant-r1.json': (4326, '71ff969faeb58d9839f9d03afab3caeaa5f99d841e885cd6309cc61a7e4f17f2'), 'full-public-readback-r1.json': (4799, '483526bba703d843e1b0d9599da64597f47d0119992546000b2808dd728bec4f'), 'exclusive-source-stage-intent-r1.json': (2216, '7e379aeb030c6ef8ff9d00d138ccafafd12426deb298c427bab28f4604d15443')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['source-full-package-freeze-r1-transport.json', 'source-full-package-freeze-r1-stdout.bin', 'source-full-package-freeze-r1-stderr.bin', 'source-stage-invocation-r1.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-study27-one-authorized-source-stage-invocation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-original-study27-source-stage-grant-r1.json'][1],'intentSHA256':expected['exclusive-source-stage-intent-r1.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'24f40f2897d2dfa289aad83ff600fdab956056e2','publicReadbackSHA256':expected['full-public-readback-r1.json'][1]}
with (D/'source-stage-invocation-r1.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-source-full-package-freeze-r1.py')])
