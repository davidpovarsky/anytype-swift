import ast,datetime,hashlib,json,pathlib,runpy
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-hebrew-punctuation-baseline-full-seal-r2/postflight-r1')
grantPath=D/'root-one-independent-observer-grant-r1.json'
grantRaw=grantPath.read_bytes()
assert len(grantRaw)==5192 and hashlib.sha256(grantRaw).hexdigest()=='6b0a2925570945cc4f4caa8e06993d776dd221d4a978f397db40cb822dc10744'
g=json.loads(grantRaw)
assert g['schema']=='pinkha.root-one-punctuation-full-custody-independent-observer-grant/1'
assert g['status']=='GRANTED_ONE_ACTUAL_BOUND_INDEPENDENT_OBSERVER' and g['maximumAttempts']==1
assert g['agent']=='agent-ebb7b5e133444fe2b05edab1e3730b6d' and g['conversation']=='conv-255b921ab603498188a57fe1ea49dfdb'
assert g['run']=='chat-63658821a11f4f64b8e22df46a7427eb' and g['task']=='1221241402258076'
assert g['observer']['sha256']=='889617c53888c54bba52ddc80a12e51852701958de61250dadc0ad39d5c41851'
assert g['ssh']['sha256']=='a4f2d2bc074388ef708a4d14bf92370d235b7413f3097e175de2d02b9eaa31ff'
assert g['bounds']=={'remoteSeconds':120,'strictSSHSeconds':155,'memoryMiB':256,'maximumBundleMiB':8,'withinExistingHeldCustodyAndSource':True}
assert g['resourceAccounting']=={'manualNativeHoldMiB':[1024,1536],'finiteCustodyMiB':[768,256],'custodyInsideExistingHold':True,'separateSourceMiB':[160,256],'newNative':0,'additionalNativeAllocation':False,'manualNativeHoldReleased':False}
assert g['rootQualifiedHeadRemainsFrozen']=='cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011' and g['nativeProductAcceptance'] is False
checked=[]
for name in ['observer','ssh','rootActualSourceReview','rootFullPublicReadback','templateReview','independentTemplateSchemaReview']:
 row=g[name];p=pathlib.Path(row['path']);b=p.read_bytes()
 assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],str(p)
 checked.append({'role':name,'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
observer=pathlib.Path(g['observer']['path']).read_text()
seal=next(ast.literal_eval(n.value) for n in ast.parse(observer).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SEAL_EXPECTED' for t in n.targets))
assert seal==g['actualSealExpected']
readbackPath=D/'grant-and-invocation-public-readback-r1.json'
pub=json.loads(readbackPath.read_bytes())
assert pub['allWholeBytesAndGitBlobsEqual'] is True and pub['fileCount']==7
own=pathlib.Path(__file__).read_bytes()
row=next(x for x in pub['files'] if x['name']=='invoke-one-full-custody-observer-r1.py')
assert row['bytes']==len(own) and row['sha256']==hashlib.sha256(own).hexdigest()
row=next(x for x in pub['files'] if x['name']==grantPath.name)
assert row['bytes']==len(grantRaw) and row['sha256']==hashlib.sha256(grantRaw).hexdigest()
intent={'schema':'pinkha-punctuation-one-full-custody-observer-invocation/1','at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'grantId':g['grantId'],'grantSHA256':hashlib.sha256(grantRaw).hexdigest(),'observerSHA256':g['observer']['sha256'],'sshSHA256':g['ssh']['sha256'],'invocationSourceSHA256':hashlib.sha256(own).hexdigest(),'publicReadbackSHA256':hashlib.sha256(readbackPath.read_bytes()).hexdigest(),'publicCommit':pub['commit'],'checkedInputs':checked,'maximumAttempts':1,'nativeInvocations':0,'nativeManualHoldReleased':False}
with (D/'single-observer-invocation-intent-r1.json').open('x') as f:json.dump(intent,f,sort_keys=True,indent=2);f.write('\n')
runpy.run_path(g['ssh']['path'],run_name='__main__')
