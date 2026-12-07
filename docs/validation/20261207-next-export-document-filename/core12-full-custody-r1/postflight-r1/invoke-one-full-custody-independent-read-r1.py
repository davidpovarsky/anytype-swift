#!/usr/bin/env python3
"""One granted read-only full Core12 custody observer; no native replay."""
import datetime,hashlib,json,os,pathlib
P=pathlib.Path
D=P('/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/postflight-r1')
expected=json.loads('[{"bytes": 4249, "key": "grant", "path": "/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/postflight-r1/root-one-full-custody-independent-read-grant-r1.json", "sha256": "6e6fc5bd78e95990e14f2808fe8c674d0f8c72d6941d8a01d92b057ec8b65165"}, {"bytes": 12437, "key": "sourceReview", "path": "/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/postflight-r1/root-whole-full-custody-observer-source-review-r1.json", "sha256": "bfe39533eb34651447024126af641d8e62d13f0dcdfa31588c69cd4e492e8db5"}, {"bytes": 35241, "key": "authority", "path": "/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/postflight-r1/root-observer-current-authority-r1.json", "sha256": "8477956ecc46898649c8e0540e9042b89873cb1578cd17fa46d5c87fd4f393f7"}, {"bytes": 60805, "key": "reader", "path": "/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/postflight-r1/document-filename-core12-full-custody-independent-r1.py", "sha256": "46e4cf458a7e304d86e24c83cc2c15e161e61f9339c25cc0a226a255dceeec91"}, {"bytes": 88912, "key": "launcher", "path": "/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/postflight-r1/document-filename-core12-full-custody-independent-r1-ssh.py", "sha256": "5fa384641791bddc7cdea0cd38a79681a5204bb2d10df867369762ba2e6fe51c"}, {"bytes": 3319, "key": "transport", "path": "/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/full-seal-r1-transport.json", "sha256": "a11899161b3cd5621579401404ae30093cbbe53cc871882ccc25d71fae726940"}, {"bytes": 2053, "key": "binding", "path": "/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/postflight-r1/actual-seal-binding-r1.json", "sha256": "325930025ca3c8e34cbff2583c43e69e4445cb6c1e3da62e4f2d948cbb937aa3"}, {"bytes": 12842, "key": "sourcePublic", "path": "/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/postflight-r1/full-template-and-actual-public-readback-r1.json", "sha256": "2359f471655205e612ab168ecd2094b5be9d7f2942efbbbf3ce81290deb2b757"}, {"bytes": 21397, "key": "peer", "path": "/mnt/development/projects/evidence/pinkha-next-255b921a/engine-pdf-filename-core12-full-custody-observer-peer-review-r1.json", "sha256": "7bc2060ef403fd51bc5c65ee7577e2e6880f3a424013598ee68521c9b3fa0f4f"}, {"bytes": 6837, "key": "envelope", "path": "/mnt/development/projects/evidence/pinkha-next-255b921a/engine-pdf-filename-core12-custody-envelope-check-r1.json", "sha256": "1e652a0ab9b92e8571a76579b1fe56bba32a388eea2e388fa647d927541853ff"}, {"bytes": 927, "key": "request", "path": "/mnt/development/projects/evidence/pinkha-next-255b921a/export-document-filename-core12-full-custody-r1/postflight-r1/one-full-custody-independent-read-request-r1.json", "sha256": "ed9e7996915d990f08642967058a29e5b1967a44676fb11ceb9fcd5e3d284f95"}]')
by={r['key']:r for r in expected}
for row in expected:
 b=P(row['path']).read_bytes()
 assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],row['key']
grant=json.loads(P(by['grant']['path']).read_bytes())
assert grant['schema']=='pinkha-root-one-original-core12-full-custody-independent-read-grant/1'
assert grant['status']=='ONE_EXACT_READ_AUTHORIZED' and grant['task']=='1221241530544072'
assert grant['maximumInvocations']==1 and grant['nativeAuthorized'] is False
assert grant['bounds']=={'compressedStreamBytes':4194304,'decodedFullJSONBytes':8388608,'outerSeconds':155,'remoteMemoryMiB':256,'remoteSeconds':120,'sentinelSecondsMaximum':210}
assert grant['resources']['PDFTotalHeldMiB']==[1184,1792] and grant['resources']['additionalAllocationMiB']==[0,0]
assert grant['resources']['currentResearchTotalMiB']==[2624,2304]
for key in ('reader','launcher','sourceReview','authority'):
 assert grant[key]=={k:v for k,v in by[key].items() if k!='key'}
transport=json.loads(P(by['transport']['path']).read_bytes())
binding=json.loads(P(by['binding']['path']).read_bytes())
assert transport['status']=='SOURCE_RESULT_RETAINED' and transport['exitCode']==0 and transport['allOwnedTransportProcessesClosed'] and transport['activePIDs']==[]
assert grant['actualSeal']==transport['remoteSourceResult']==binding['expected']
public=json.loads(P(by['sourcePublic']['path']).read_bytes())
assert public['allFullBytesAndGitBlobsEqual'] and public['embeddedRemoteExact'] and public['fullFiles']==15 and public['fullBytes']==989177
for key in ('reader','launcher'):
 row=next(r for r in public['rows'] if r['localPath']==by[key]['path'])
 assert row['bytes']==by[key]['bytes'] and row['sha256']==by[key]['sha256'] and row['gitBlob']==row['publicGitBlob']
request=json.loads(P(by['request']['path']).read_bytes())
assert request['grantSHA256']==by['grant']['sha256'] and request['maximumInvocations']==1 and request['requestIsNotStarted']
proof=json.loads((D/'one-read-grant-and-invocation-full-public-readback-r1.json').read_bytes())
assert proof['allFullBytesAndGitBlobsEqual'] is True and proof['observerInvocations']==0
files={r['localPath']:r for r in proof['files']}
assert set(files)=={by[k]['path'] for k in ('grant','sourceReview','authority','request')}|{str(P(__file__))}
for r in proof['files']:
 b=P(r['localPath']).read_bytes()
 assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
 assert hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==r['gitBlob']==r['publicGitBlob']
intent=D/'one-full-custody-independent-read-intent-r1.json'
assert request['startIntentPath']==str(intent) and not os.path.lexists(intent) and not os.path.lexists(D/'readback')
for suffix in ('stdout','stderr','stdin','transport.json'):
 assert not os.path.lexists(D/('document-filename-core12-r1-full-custody-independent.'+suffix))
value={'schema':'pinkha-core12-one-full-custody-independent-read-start/1',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'grantSHA256':by['grant']['sha256'],
 'requestSHA256':by['request']['sha256'],'readerSHA256':by['reader']['sha256'],'launcherSHA256':by['launcher']['sha256'],
 'actualSealSHA256':grant['actualSeal']['sha256'],'observerInvocations':1,'nativeInvocations':0,
 'pid':os.getpid(),'pgid':os.getpgrp(),'public':proof['public'],'manualTotalPDFMiB':[1184,1792],'manualHoldReleased':False}
with intent.open('x') as f:json.dump(value,f,sort_keys=True,indent=2);f.write(chr(10))
os.execv('/usr/bin/python3',['/usr/bin/python3',by['launcher']['path']])
