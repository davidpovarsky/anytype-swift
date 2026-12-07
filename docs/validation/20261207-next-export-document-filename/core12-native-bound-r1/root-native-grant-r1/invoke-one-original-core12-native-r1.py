#!/usr/bin/env python3
import datetime,hashlib,json,os,pathlib
P=pathlib.Path
N=P('/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-native-bound-r1')
G=N/'root-native-grant-r1'
gp=G/'root-one-original-core12-native-grant-r1.json';raw=gp.read_bytes()
assert len(raw)==10812 and hashlib.sha256(raw).hexdigest()=='10ee3038bcb7e3aad091ef6318f74353ac1030cb5bd63fcbd6b89901b68231b9'
g=json.loads(raw)
assert g['nativeInvocationsAllowed']==1 and g['failureConsumesGrant'] and not g['automaticRetryAllowed']
assert g['nativeAllocationMiB']==[1024,1536] and g['existingSourceMiB']==[160,256] and g['totalPDFHeldMiB']==[1184,1792]
assert g['engineReservationRemainsHeldMiB']==[2624,2304] and not g['otherNativeAppOrDeviceTestsAllowed']
for key in ('actualEngineProducerClosure','actualNativeBindingsReview','originalSourceAcceptance','sourceCopyAcceptance','terminalReaderSourceReview','wholeNativeSourceReview'):
 row=g[key];b=P(row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
assert len(g['exactRuntime'])==5
for row in g['exactRuntime']:
 p=P(row['path']);b=p.read_bytes();assert p.parent==N and len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
spec=json.loads((N/'document-filename-core12-r1-spec.json').read_bytes())
assert len(g['methodPairs'])==12 and spec['methodPairs']==g['methodPairs'] and spec['filter']==g['filter']
proof=json.loads((G/'full-public-readback-r1.json').read_bytes())
assert proof['allFullBytesAndGitBlobsEqual'] and proof['nativeInvocations']==0 and len(proof['files'])==3
for row in proof['files']:
 b=P(row['localPath']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
 assert hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()==row['gitBlob']==row['publicGitBlob']
assert {P(row['localPath']).name for row in proof['files']}=={gp.name,'root-actual-control-copy-acceptance-r1.json',P(__file__).name}
intent=G/'one-original-core12-native-invocation-intent-r1.json'
assert not os.path.lexists(intent)
for suffix in ('stdout','stderr','json'):
 assert not os.path.lexists(N/('document-filename-core12-r1-transport.'+suffix))
v={'schema':'pinkha-filename-one-original-core12-native-invocation/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'grantSHA256':hashlib.sha256(raw).hexdigest(),'nativeInvocationsRequested':1,'actualNativeOutcome':'PENDING','failureConsumesGrant':True,'totalPDFHeldMiB':[1184,1792],'engineHeldMiB':[2624,2304],'pid':os.getpid(),'pgid':os.getpgrp(),'public':proof['public']}
with intent.open('x') as f:json.dump(v,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',str(N/'document-filename-core12-r1-strict-ssh.py')])
