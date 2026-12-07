import datetime,hashlib,json,pathlib,runpy
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-hebrew-punctuation-baseline-full-seal-r2')
grantPath=D/'root-one-full-custody-grant-r2.json'
grantRaw=grantPath.read_bytes()
assert len(grantRaw)==6848 and hashlib.sha256(grantRaw).hexdigest()=='3bf62b6bbfe25e682a52c9138bc2f835e1c1db5d53fcc91d6c65297d49b1a6e2'
g=json.loads(grantRaw)
assert g['schema']=='pinkha.root-one-original-punctuation-full-custody-grant/2'
assert g['status']=='CONDITIONAL_ONE_ATTEMPT_GRANTED_NOT_YET_EXECUTED' and g['maximumAttempts']==1
assert g['executorAgent']=='agent-ebb7b5e133444fe2b05edab1e3730b6d' and g['conversation']=='conv-255b921ab603498188a57fe1ea49dfdb'
assert g['task']=='1221241402258076'
assert g['source']['sha256']=='69783d4f4838344a11a108cf819b3b44ebb168a120c5bee1794adb217d1efe06'
assert g['payload']['sha256']=='0f32e906779a585dfe1a961cd3fe60eecdb360c18bed5835564fc9a25d8f73aa'
assert g['ssh']['sha256']=='5abeb191b2a17776bd429b42d2d2f3116c2f8ebe72834ce3d8a37bbd41e75b2b'
assert g['bounds']['remoteSeconds']==300 and g['bounds']['sshSeconds']==340
assert g['bounds']['finiteCustodyDiskMiB']==768 and g['bounds']['remoteMemoryMiB']==g['bounds']['gcpTransportMemoryMiB']==256
assert g['bounds']['existingManualNativeHold']=={'diskMiB':1024,'memoryMiB':1536,'released':False}
assert g['bounds']['separatePDFSource']=={'diskMiB':160,'memoryMiB':256}
assert g['target']['rootQualifiedHead']=='cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011'
checked=[]
for name in ['source','payload','ssh','rootSourceReview','rootFullPublicReadback','independentSourceReview','priorWholeSourceReview','actualNativeReview']:
 row=g[name];p=pathlib.Path(row['path']);b=p.read_bytes()
 assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],str(p)
 checked.append({'role':name,'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
readbackPath=D/'grant-and-invocation-public-readback-r1.json'
pub=json.loads(readbackPath.read_bytes())
assert pub['allWholeBytesAndGitBlobsEqual'] is True and pub['fileCount']==5
own=pathlib.Path(__file__).read_bytes()
row=next(x for x in pub['files'] if x['name']=='invoke-one-full-custody-r2.py')
assert row['bytes']==len(own) and row['sha256']==hashlib.sha256(own).hexdigest()
row=next(x for x in pub['files'] if x['name']==grantPath.name)
assert row['bytes']==len(grantRaw) and row['sha256']==hashlib.sha256(grantRaw).hexdigest()
intent={'schema':'pinkha-punctuation-one-full-custody-invocation/2','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'grantId':g['grantId'],'grantSHA256':hashlib.sha256(grantRaw).hexdigest(),'sourceSHA256':g['source']['sha256'],'payloadSHA256':g['payload']['sha256'],'sshSHA256':g['ssh']['sha256'],'invocationSourceSHA256':hashlib.sha256(own).hexdigest(),'publicReadbackSHA256':hashlib.sha256(readbackPath.read_bytes()).hexdigest(),'publicCommit':pub['commit'],'checkedInputs':checked,'maximumAttempts':1,'custodyAttempt':1,'nativeInvocations':0,'nativeManualHoldReleased':False}
with (D/'single-custody-invocation-intent-r2.json').open('x') as f:json.dump(intent,f,sort_keys=True,indent=2);f.write('\n')
runpy.run_path(g['ssh']['path'],run_name='__main__')
