import ast,datetime,hashlib,json,pathlib,runpy
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-hebrew-punctuation-baseline-full-seal-r2/postflight-r2')
grantPath=D/'root-one-independent-observer-grant-r2.json'
grantRaw=grantPath.read_bytes()
assert len(grantRaw)==10242 and hashlib.sha256(grantRaw).hexdigest()=='bd904a627247f2071272feebb706aac5a88dd3eaaaaf5a01c2d4d26aa72d4f04'
g=json.loads(grantRaw)
assert g['schema']=='pinkha.root-one-punctuation-full-custody-independent-observer-grant/2'
assert g['status']=='GRANTED_ONE_CORRECTED_ACTUAL_BOUND_INDEPENDENT_OBSERVER' and g['maximumAttempts']==1
assert g['agent']=='agent-ebb7b5e133444fe2b05edab1e3730b6d' and g['conversation']=='conv-255b921ab603498188a57fe1ea49dfdb'
assert g['run']=='chat-63658821a11f4f64b8e22df46a7427eb' and g['task']=='1221241402258076'
assert g['observer']['sha256']=='d8f8cd170f1888646b9dc265d52bd9154dd9cbdcb6813bf61669e137689949a2'
assert g['ssh']['sha256']=='f9174ca1bada3bdba8e9131d41586d0118cf4fe02cc00ec5cb3ecec15cc58a5f'
assert g['bounds']=={'remoteSeconds':120,'strictSSHSeconds':155,'memoryMiB':256,'maximumBundleMiB':8}
assert g['resourceAccounting']=={'manualNativeHoldMiB':[1024,1536],'finiteCustodyMiB':[768,256],'custodyInsideExistingHold':True,'separateSourceMiB':[160,256],'newNative':0,'additionalNativeAllocation':False,'manualNativeHoldReleased':False}
assert g['rootQualifiedHeadRemainsFrozen']=='cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011' and g['nativeProductAcceptance'] is False
checked=[]
for name in ['observer','ssh','rootExactSourceAndPublicReview','fullPublicReadback','rootCheckerPreparationDiagnosticRetained','independentRootActualFailureDiagnosis','fullActualPartition','priorActualFailedObserver']:
 row=g[name];p=pathlib.Path(row['path']);b=p.read_bytes()
 assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],str(p)
 checked.append({'role':name,'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
observer=pathlib.Path(g['observer']['path']).read_text()
seal=next(ast.literal_eval(n.value) for n in ast.parse(observer).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SEAL_EXPECTED' for t in n.targets))
priorGrantPath=D.parent/'postflight-r1/root-one-independent-observer-grant-r1.json'
priorGrantRaw=priorGrantPath.read_bytes()
assert len(priorGrantRaw)==5192 and hashlib.sha256(priorGrantRaw).hexdigest()==g['priorGrantAlreadyConsumedAndNotReusable']=='6b0a2925570945cc4f4caa8e06993d776dd221d4a978f397db40cb822dc10744'
assert seal==json.loads(priorGrantRaw)['actualSealExpected']
assert g['priorActualFailedObserver']['sha256']=='214bb1618ad0e89d0b7c55591c265e0a0ad1d21aa67486fe554f6320f747ffea'
readbackPath=D/'grant-and-invocation-public-readback-r2.json'
pub=json.loads(readbackPath.read_bytes())
assert pub['allWholeBytesAndGitBlobsEqual'] is True and pub['fileCount']==9
own=pathlib.Path(__file__).read_bytes()
row=next(x for x in pub['files'] if x['name']=='invoke-one-full-custody-observer-r2.py')
assert row['bytes']==len(own) and row['sha256']==hashlib.sha256(own).hexdigest()
row=next(x for x in pub['files'] if x['name']==grantPath.name)
assert row['bytes']==len(grantRaw) and row['sha256']==hashlib.sha256(grantRaw).hexdigest()
intent={'schema':'pinkha-punctuation-one-full-custody-observer-invocation/2','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'grantId':g['grantId'],'grantSHA256':hashlib.sha256(grantRaw).hexdigest(),'observerSHA256':g['observer']['sha256'],'sshSHA256':g['ssh']['sha256'],'invocationSourceSHA256':hashlib.sha256(own).hexdigest(),'publicReadbackSHA256':hashlib.sha256(readbackPath.read_bytes()).hexdigest(),'publicCommit':pub['commit'],'checkedInputs':checked,'priorGrantConsumedNotReused':g['priorGrantAlreadyConsumedAndNotReusable'],'priorActualFailureSHA256':g['priorActualFailedObserver']['sha256'],'maximumAttempts':1,'nativeInvocations':0,'nativeManualHoldReleased':False}
with (D/'single-observer-invocation-intent-r2.json').open('x') as f:json.dump(intent,f,sort_keys=True,indent=2);f.write('\n')
runpy.run_path(g['ssh']['path'],run_name='__main__')
