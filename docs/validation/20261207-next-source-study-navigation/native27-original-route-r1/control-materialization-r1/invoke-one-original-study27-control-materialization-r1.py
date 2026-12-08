import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/source-study-navigation-preclaim/native27-original-route-r1/control-materialization-r1')
expected={'materialize-source-study27-native-controls-r1.py': (816680, 'acaf70db7be1aefadb4f103f5503582c22ffa678d31e838558c904236c18559d'), 'launch-materialize-source-study27-controls-r1.py': (5612, '96dd8e823f08bc979dfff79bc77d004efbd396549f5f65b43dde1b6fb69fa0e8'), 'root-one-source-study27-native-allocation-r1.json': (11924, '09828f55f4d4c59c86428a0974391fb96663c84bb832c7e180edb555ab288ce9'), 'full-safe-control-public-readback-r1.json': (6124, '0f77045c15dfd5cae2b28ca5065302715b351dbf9f84de57ee427e737e01f347'), 'exclusive-source-stage-intent-r1.json': (2444, 'df22c13d0d26fd26276588e24052288c25bf2b2961296b17ef58adb3a9102af2')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['native-control-materialization-r1-transport.json', 'native-control-materialization-r1-stdout.bin', 'native-control-materialization-r1-stderr.bin', 'source-stage-invocation-r1.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-study27-one-authorized-control-stage-invocation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'grantSHA256':expected['root-one-source-study27-native-allocation-r1.json'][1],'intentSHA256':expected['exclusive-source-stage-intent-r1.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'dcf864ce10a8b1366a0594d21605bf03dba156b0','publicReadbackSHA256':expected['full-safe-control-public-readback-r1.json'][1]}
with (D/'source-stage-invocation-r1.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-materialize-source-study27-controls-r1.py')])
