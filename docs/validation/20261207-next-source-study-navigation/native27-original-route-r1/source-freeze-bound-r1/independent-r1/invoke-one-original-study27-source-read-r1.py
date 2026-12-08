import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/source-study-navigation-preclaim/native27-original-route-r1/source-freeze-bound-r1/independent-r1')
expected={'source-independent-read-r1.py': (6129, '352f219ae743a878a0d2a58bc54188ae18a1c0cf344710b9fb307ba444417db4'), 'launch-source-independent-read-r1.py': (6488, '75e709c4c692e24c7fc56eb23832e22921f59d94b658384a4fd88aa6adaa4865'), 'recorded-root-final-source-read-authorization-r1.json': (2090, '04ea76d4d41dc7ced477a7ffd077cafeeb91bbfb7b1111ea594358f7cd241e78'), 'full-public-readback-r1.json': (3186, '660df361fd9cefa6a3feb4fcd722a4d3fd0fd9c213759a34681bdcdb4f375dc1'), 'exclusive-source-read-intent-r1.json': (2369, 'e376d49d28d3e2bf6e681edee95985975061862645ec23eddf46c49f15e800c5')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['source-independent-read-r1-transport.json', 'source-independent-read-r1-stdout.bin', 'source-independent-read-r1-stderr.bin', 'source-independent-read-invocation-r1.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-study27-one-authorized-final-source-read-invocation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'authorizationRecordSHA256':expected['recorded-root-final-source-read-authorization-r1.json'][1],'intentSHA256':expected['exclusive-source-read-intent-r1.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceReadOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'fb2013dfdc71681905a8ab650c02e9633fc74290','publicReadbackSHA256':expected['full-public-readback-r1.json'][1]}
with (D/'source-independent-read-invocation-r1.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-source-independent-read-r1.py')])
