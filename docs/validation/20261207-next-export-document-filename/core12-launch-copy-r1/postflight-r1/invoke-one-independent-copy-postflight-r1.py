#!/usr/bin/env python3
import datetime,hashlib,json,os,pathlib
P=pathlib.Path
B=P('/mnt/development/projects/evidence/pinkha-next-255b921a')
C=B/'export-document-filename-core12-launch-copy-r1';D=C/'postflight-r1'
expected=[
(C/'root-review-and-grant-r1/root-one-control-copy-grant-r1.json',7950,'edf03981fdc0afe542e3df19e646f2777bb8f6d7143fd01d64e7e892c1f4643d'),
(B/'export-document-filename-core12-launch-copy-independent-template-r1/root-whole-copy-observer-template-source-review-r1.json',4048,'0ebf0ad45d9f2c9846eddb7c7aad86078b1eedb49a1bc65ce86622d75b5610bc'),
(C/'launch-copy-r1-transport.json',4054,'7ecb1a00bdf97ee15fae63d2321eaf8377370b3535794ba7296eaa75eb2cf2fc'),
(D/'document-filename-core12-launch-copy-independent-observer-r1.py',30565,'d711ba1c11b0bdab0cd3efc804b02c3279695e9302425a65772e3db260179d23'),
(D/'document-filename-core12-launch-copy-independent-closure-r1-ssh.py',50180,'186f5a9635b91ae1ce617e736a8e095e01e838351ce4ae0ea95649ae9a1012bb')]
for p,size,digest in expected:
 b=p.read_bytes();assert len(b)==size and hashlib.sha256(b).hexdigest()==digest
review=json.loads(expected[1][0].read_bytes())
assert review['actualBindingAuthority']['observerInvocations']==1 and not review['actualBindingAuthority']['separateNewRootGateRequiredForTheseLiteralOnlyBindings']
proof=json.loads((D/'full-public-readback-r1.json').read_bytes())
assert proof['allFullBytesAndGitBlobsEqual'] and proof['nativeInvocations']==0 and proof['observerInvocations']==0
records={row['localPath']:row for row in proof['files']}
assert {str(expected[3][0]),str(expected[4][0]),str(P(__file__))}<=set(records)
for row in proof['files']:
 b=P(row['localPath']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
 assert hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()==row['gitBlob']==row['publicGitBlob']
intent=D/'one-independent-copy-postflight-intent-r1.json'
assert not os.path.lexists(intent)
for suffix in ('stdout','stderr','stdin','transport.json'):
 assert not os.path.lexists(D/('document-filename-core12-launch-copy-independent-closure-r1.'+suffix))
v={'schema':'pinkha-filename-one-independent-copy-postflight/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'grantSHA256':expected[0][2],'reviewSHA256':expected[1][2],'actualCopyTransportSHA256':expected[2][2],'observerInvocations':1,'nativeInvocations':0,'pid':os.getpid(),'pgid':os.getpgrp(),'public':proof['public']}
with intent.open('x') as f:json.dump(v,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(expected[4][0])])
