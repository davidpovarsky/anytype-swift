#!/usr/bin/env python3
import datetime,hashlib,json,os,pathlib,sys
P=pathlib.Path
C=P('/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-launch-copy-r1')
G=C/'root-review-and-grant-r1'
expected={
 'root-one-control-copy-grant-r1.json':(7950,'edf03981fdc0afe542e3df19e646f2777bb8f6d7143fd01d64e7e892c1f4643d'),
 'root-whole-copy-and-native-binding-source-review-r1.json':(14550,'4bfd5bcd9ce83e6bb6fe33d4966d900836691547d3debca07fae999b3ee7bf76')}
for name,(size,digest) in expected.items():
 b=(G/name).read_bytes();assert len(b)==size and hashlib.sha256(b).hexdigest()==digest
grant=json.loads((G/'root-one-control-copy-grant-r1.json').read_bytes())
assert grant['invocationCount']==1 and grant['failureConsumesGrant'] and not grant['retryAllowed'] and grant['nativeInvocationsAllowed']==0
assert grant['ownResourcesMiB']=={'disk':160,'memory':256} and grant['additionalResourcesMiB']=={'disk':0,'memory':0}
for key in ('controller','payload','ssh'):
 row=grant[key];p=P(row['path']);b=p.read_bytes()
 assert p.parent==C and len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
proof=json.loads((G/'full-public-readback-r1.json').read_bytes())
assert proof['allFullBytesAndGitBlobsEqual'] and proof['nativeInvocations']==0 and len(proof['files'])==3
for row in proof['files']:
 p=P(row['localPath']);b=p.read_bytes()
 assert p.parent==G and len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
 assert hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()==row['gitBlob']==row['publicGitBlob']
assert {P(row['localPath']).name for row in proof['files']}==set(expected)|{P(__file__).name}
intent=G/'one-copy-invocation-intent-r1.json'
assert not os.path.lexists(intent)
for name in ('launch-copy-r1-transport.stdout','launch-copy-r1-transport.stderr','launch-copy-r1-transport.json','launch-copy-r1-transport.stdin'):
 assert not os.path.lexists(C/name)
value={'schema':'pinkha-filename-core12-one-copy-invocation/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'grantSHA256':expected['root-one-control-copy-grant-r1.json'][1],'invocation':1,'failureConsumesGrant':True,'pid':os.getpid(),'pgid':os.getpgrp(),'public':proof['public'],'nativeInvocations':0}
with intent.open('x') as f:json.dump(value,f,sort_keys=True,indent=2);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',grant['ssh']['path']])
