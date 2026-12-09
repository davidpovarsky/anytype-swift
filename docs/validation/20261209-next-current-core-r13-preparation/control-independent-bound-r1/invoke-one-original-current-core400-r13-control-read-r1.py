import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/native-capacity-evidence-r3/current-core-original-native-successor-r1/control-independent-bound-r1')
expected={'current-core400-r13-control-independent-read-r1.py': (11945, '1d1b4182a14ed352be030f81f79714aa0e0d38ae63e149ac9be93e183d0a4876'), 'launch-current-core400-r13-control-independent-read-r1.py': (7031, 'a50f998d91487493563ed2343a8305be68db8b37fb7515be03f2727890665430'), 'root-one-research-study-core112-native-allocation-r1.json': (5486, 'a9fb10bd46be0b48526596e47077f810844d1f23aa7be7262cc799949eb99821'), 'full-public-readback-r1.json': ('UNBOUND_CURRENT_CORE400_R13_CONTROL_READER_PUBLIC_READBACK_BYTES', 'UNBOUND_CURRENT_CORE400_R13_CONTROL_READER_PUBLIC_READBACK_SHA256'), 'exclusive-control-read-intent-r1.json': ('UNBOUND_CURRENT_CORE400_R13_CONTROL_READER_INTENT_BYTES', 'UNBOUND_CURRENT_CORE400_R13_CONTROL_READER_INTENT_SHA256')}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ['current-core400-r13-control-independent-read-r1-transport.json', 'current-core400-r13-control-independent-read-r1-stdout.bin', 'current-core400-r13-control-independent-read-r1-stderr.bin', 'control-independent-read-invocation-r1.json']:
 assert not os.path.lexists(D/name),name
if os.getpgrp()!=os.getpid():os.setsid()
record={'schema':'pinkha-current-core400-r13-one-authorized-control-read-invocation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'pid':os.getpid(),'pgid':os.getpgrp(),'authorizationRecordSHA256':expected['root-one-research-study-core112-native-allocation-r1.json'][1],'intentSHA256':expected['exclusive-control-read-intent-r1.json'][1],'count':1,'nativeInvocations':0,'retry':False,'sourceBudget':{'diskMiB':64,'ramMiB':256},'sourceReadOutcome':'PENDING_ACTUAL_RESULT','publicCommit':'UNBOUND_CURRENT_CORE400_R13_CONTROL_READER_PUBLIC_COMMIT','publicReadbackSHA256':expected['full-public-readback-r1.json'][1]}
with (D/'control-independent-read-invocation-r1.json').open('x') as f:json.dump(record,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(D/'launch-current-core400-r13-control-independent-read-r1.py')])
