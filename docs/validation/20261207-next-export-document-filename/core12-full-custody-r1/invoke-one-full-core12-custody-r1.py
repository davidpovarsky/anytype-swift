#!/usr/bin/env python3
"""Exactly one granted Core12 full custody invocation; no native replay."""
import datetime,hashlib,json,os,pathlib
P=pathlib.Path
D=P("/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1")
expected=json.loads("[{\"key\":\"grant\",\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/root-one-full-core12-custody-grant-r1.json\",\"bytes\":4137,\"sha256\":\"5e0033289638d7e7f1424dc5bf1286aa2434ed0bb0636d72e438cacc8b98d638\"},{\"key\":\"review\",\"bytes\":5416,\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/root-full-custody-whole-source-review-r1.json\",\"sha256\":\"3d89121e04b12589ec7f273aaf75c011f51a28c4b9d8b55814cc47f0a51aecc3\"},{\"key\":\"authority\",\"bytes\":34541,\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/root-full-custody-current-authority-r1.json\",\"sha256\":\"7d637657bc3a995c5d8720f0f6439883d898d645abb4ed74c60c252bbebe64bd\"},{\"key\":\"source\",\"bytes\":58660,\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/document-filename-core12-full-seal-r1.py\",\"sha256\":\"a407374fa89f26e492f17a6b49122cab9fd7fa79189aaf03bc3d1cb8357cbe3c\"},{\"key\":\"payload\",\"bytes\":12707029,\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/document-filename-core12-full-seal-r1-payload.json\",\"sha256\":\"c969a3c026e94ce6d17ec739df32ad95f585e586f68eaf167d2a1bffee766c70\"},{\"key\":\"ssh\",\"bytes\":8704,\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/document-filename-core12-full-seal-r1-ssh.py\",\"sha256\":\"129643cb57e9ff8977b36a2f0fd859c40163c817dff491ac535bf593c6ca84a9\"},{\"key\":\"actual\",\"bytes\":18649,\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-native-bound-r1/postflight-r1/root-actual-core12-native-and-terminal-review-r1.json\",\"sha256\":\"9ceaf22e5f2f889e7dc93160977c7e55a386a181dcb13c61038f62ec94b62f36\"},{\"key\":\"peer\",\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/research-filename-core12-full-custody-source-peer-review-r1.json\",\"bytes\":44850,\"sha256\":\"49e0554adecb13f082593832a645463cd03b9e868c1d99df184f59e315395a83\"},{\"key\":\"completePublic\",\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/complete-public-source-readback-r1.json\",\"bytes\":24469,\"sha256\":\"4673266f35b53ef4431ab5aac78bf12629a3c231a57a5c2c47825a0ac319ce1a\"},{\"key\":\"acceptedPublic\",\"path\":\"/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/accepted-native-and-peer-public-readback-r1.json\",\"bytes\":2265,\"sha256\":\"0a7bd71c53e9a8186a9dd1e74dd7bc5ae7d7f0d57b33add25d19c4f5f512d0cd\"}]")
by_key={r['key']:r for r in expected}
for row in expected:
 b=P(row['path']).read_bytes()
 assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],row['key']
grant=json.loads(P(by_key['grant']['path']).read_bytes())
assert grant['schema']=='pinkha-root-one-core12-full-custody-grant/1'
assert grant['status']=='ONE_EXACT_FULL_CUSTODY_SEAL_AUTHORIZED'
assert grant['task']=='1221241530544072' and grant['invocations']==1 and grant['automaticRetries']==0
assert grant['nativeReplay'] is False and grant['cacheMutation'] is False and grant['resourceRelease'] is False
assert grant['sourceBindingEditsAllowed']==0 and grant['freshOriginalAdmissionMandatory'] is True
assert grant['bounds']['custodyDiskMiB']==768 and grant['bounds']['custodyRAMMiB']==256
assert grant['bounds']['insideExistingNativeMiB']==[1024,1536]
assert grant['bounds']['totalPDFManualHeldMiB']==[1184,1792]
assert grant['bounds']['remoteSeconds']==300 and grant['bounds']['outerSeconds']==340
for key in ('source','payload','ssh','review','authority'):
 assert grant[key]=={k:v for k,v in by_key[key].items() if k!='key'}
complete=json.loads(P(by_key['completePublic']['path']).read_bytes())
assert complete['fullBytesAndGitBlobIDsVerified'] and complete['wholeReconstructionFromPublicByteEqualParts']
assert complete['allOriginalPhysicalPayloadFilesRehashed'] and complete['fullDecodedFiles']==74
assert complete['fullDecodedBytes']==9518163 and complete['exactPayloadBytes']==12707029
assert complete['exactPayloadSHA256']==by_key['payload']['sha256']
assert len(complete['sourceRows'])==8 and len(complete['payloadRows'])==79
assert all(r['fullBytesEqual'] for r in complete['sourceRows']+complete['payloadRows'])
for key in ('source','ssh'):
 r=by_key[key];matches=[x for x in complete['sourceRows'] if x['name']==P(r['path']).name]
 assert len(matches)==1 and matches[0]['bytes']==r['bytes'] and matches[0]['sha256']==r['sha256']
proof=json.loads((D/'grant-and-invocation-full-public-readback-r1.json').read_bytes())
assert proof['allFullBytesAndGitBlobsEqual'] is True and proof['custodyInvocations']==0
records={r['localPath']:r for r in proof['files']}
assert set(records)=={by_key[k]['path'] for k in ('grant','review','authority')}|{str(P(__file__))}
for r in proof['files']:
 b=P(r['localPath']).read_bytes()
 assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
 assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==r['gitBlob']==r['publicGitBlob']
intent=D/'one-full-custody-intent-r1.json'
assert not os.path.lexists(intent)
for suffix in ('stdout','stderr','stdin','json'):
 assert not os.path.lexists(D/('full-seal-r1-transport.'+suffix))
v={'schema':'pinkha-filename-one-full-custody-intent/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'grantSHA256':by_key['grant']['sha256'],'sourceSHA256':by_key['source']['sha256'],
 'sshSHA256':by_key['ssh']['sha256'],'payloadSHA256':by_key['payload']['sha256'],
 'custodyInvocations':1,'nativeInvocations':0,'pid':os.getpid(),'pgid':os.getpgrp(),
 'public':proof['public'],'totalPDFManualHeldMiB':[1184,1792],'additionalReservationMiB':[0,0]}
with intent.open('x') as f:json.dump(v,f,indent=2,sort_keys=True);f.write('\n')
os.execv('/usr/bin/python3',['/usr/bin/python3',by_key['ssh']['path']])
