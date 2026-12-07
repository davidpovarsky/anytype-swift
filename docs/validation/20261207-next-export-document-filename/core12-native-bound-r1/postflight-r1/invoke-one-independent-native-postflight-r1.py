#!/usr/bin/env python3
import datetime,hashlib,json,os,pathlib
P=pathlib.Path
B=P("/mnt/development/projects/evidence/pinkha-next-255b921a")
N=B/'export-document-filename-core12-native-bound-r1';D=N/'postflight-r1'
expected=[
(N/'root-native-grant-r1/root-one-original-core12-native-grant-r1.json',10812,'10ee3038bcb7e3aad091ef6318f74353ac1030cb5bd63fcbd6b89901b68231b9'),
(B/'export-document-filename-core12-native-independent-template-r1/root-whole-terminal-source-review-r1.json',8863,'345ed71275804ef13ce8ba49631e98669410f6cf948295f6b1b08d3d0bc50f79'),
(N/'document-filename-core12-r1-transport.json',5872,'8a9e7568e148c5c2f15d450107cd4be5f9b45d38b440fb6ab38f4548f99e9350'),
(D/'document-filename-core12-native-independent-r1.py',45066,'f4e863c2dba9a1a6538377f010b14a95540d69ccd482828625f5fe4ec9de6522'),
(D/'document-filename-core12-native-independent-r1-ssh.py',67862,'2eb6aebdf6d90ccfbe4a1aaac94be4eb370583278393458563063fae5e6d53f8'),
(D/'full-actual-binding-and-inverse-r1.json',128161,'b6b5846ff8c7648d8681284d899e0e1ea6e1de90e89d41644c13d7e4e17dac33'),
(D/'actual-terminal-binding-r1.json',4214,'d4b39d4f2484f37eaed217c1ecd14004b43780446a90789df61a8ad2f75f2cac')]
for q,size,digest in expected:
 b=q.read_bytes();assert len(b)==size and hashlib.sha256(b).hexdigest()==digest
grant=json.loads(expected[0][0].read_bytes())
assert grant['phase']=='document-filename-core12-r1' and grant['task']=='1221241530544072'
assert grant['nativeInvocationsAllowed']==1 and len(grant['requiredAfterActualResult'])==3
binding=json.loads(expected[6][0].read_bytes());actual=json.loads(expected[2][0].read_bytes())
assert actual['remoteSupervisorResult']==binding['expected']
proof=json.loads((D/'full-public-readback-r1.json').read_bytes())
assert proof['allFullBytesAndGitBlobsEqual'] and proof['nativeInvocations']==1 and proof['observerInvocations']==0
records={row['localPath']:row for row in proof['files']}
assert {str(expected[3][0]),str(expected[4][0]),str(expected[5][0]),str(expected[6][0]),str(P(__file__))}<=set(records)
for row in proof['files']:
 b=P(row['localPath']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
 assert hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()==row['gitBlob']==row['publicGitBlob']
intent=D/'one-independent-native-postflight-intent-r1.json'
assert not os.path.lexists(intent) and not os.path.lexists(D/'readback')
for suffix in ('stdout','stderr','stdin','transport.json'):
 assert not os.path.lexists(D/('document-filename-core12-r1-independent.'+suffix))
v={'schema':'pinkha-filename-one-independent-native-postflight/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'grantSHA256':expected[0][2],'reviewSHA256':expected[1][2],'actualNativeTransportSHA256':expected[2][2],'observerInvocations':1,'nativeInvocations':0,'pid':os.getpid(),'pgid':os.getpgrp(),'public':proof['public']}
with intent.open('x') as f:json.dump(v,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(expected[4][0])])
