#!/usr/bin/env python3
"""Prepare only: exact create-only punctuation launch-copy successor; never dispatch."""
import ast,base64,datetime,difflib,hashlib,json,pathlib
P=pathlib.Path
B=P('/mnt/development/projects/evidence/pinkha-next-255b921a')
PARENT=B/'pdf-numbered-root-candidate-launch-copy-r2'
N=B/'pdf-hebrew-punctuation-native-plan-r3-bound'
D=B/'pdf-hebrew-punctuation-launch-copy-r1'
PREFIX='docs/validation/20261207-next-pdf-hebrew-punctuation/'
def h(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def pin(p,d=None):
 b=p.read_bytes()
 if d is not None:assert h(b)==d,(str(p),h(b),d)
 return {'path':str(p),'name':p.name,'bytes':len(b),'sha256':h(b),'gitBlob':blob(b)},b
def defs(s):
 lines=s.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
def write(p,b):
 assert not p.exists() and not p.is_symlink(),str(p)
 with p.open('xb') as f:f.write(b)
 assert p.read_bytes()==b
 return pin(p)[0]
parentMeta,parentBytes=pin(PARENT/'candidate-launch-copy-r2.py','fc91f14fc8b85a100bbffe3c49cea914d6f309413935c34c95ba91bbf1d586bc')
sshParentMeta,sshParentBytes=pin(PARENT/'candidate-launch-copy-r2-ssh.py','cb5bd189404589997749e4850b8b914da86d5aed01d5073d6ce3e79d32fda76f')
parentPayloadMeta,parentPayloadBytes=pin(PARENT/'candidate-launch-copy-r2-payload.json','78e1887ddead2e8b5c5fdae00e726725919a5b2e9d4fa231f2ae188fd63d27d2')
parentActualMeta,_=pin(PARENT/'root-source-copy-actual-disposition-r2.json','f333fa28a6a5f652c5585cea499a228b72a82673536240fdcda6e49f4598ddf9')
actualPins=[
 (B/'pdf-hebrew-punctuation-source-stage-r3/postflight-r1/root-actual-source-disposition-r1.json','6b1c9a06622e0ab162cb47158a8c7381a96bcf8f1d82a26360948d7944b8e28f'),
 (N/'root-actual-binding-review-r1.json','ce18669963e4afef6fd8eaf36dc1fcac54a1b2ae0e7a81490456f7dbab39bbcd'),
 (N/'root-public-full-readback-r1.json','fe338ef8828a7b56dc8e02f667255dfc5699d87bb8d17a4d444dc283c8d21889'),
 (N/'public-full-readback-r1.json','cec51c0dea222895c51e1296c9eb0f2914330896f6824d71e0cd463454ec9e9e'),
 (B/'task-stream-completion-preclaim/baseline-r3-resolve-only-observation-r2/root-actual-disposition-r1.json','21159fbce31b8b88dd68663bf5a549633618f4b685d4fb73b6b776812961e1a4'),
 (B/'excerpt-find-preclaim/root-verifier-proposal-r1/root-acceptance-disposition-r1.json','59d703243540240e912a8aa273884b8b963626df33dcc4a8676253405d860766')]
actualBindings=[pin(p,d)[0] for p,d in actualPins]
nativeExpected={
 'hebrew-punctuation-baseline-controller-r1.py':('ff2d5bcc8764921ea337d56183896113d5bc92ef3d6271a23454d949749926da',44844),
 'hebrew-punctuation-baseline-r1-spec.json':('b7226436835e84b2eb395d4ee82a75bf3271fe4d88a9afe0d8dba0b676954517',61421),
 'run-hebrew-punctuation-baseline-r1.py':('4c6f8d12099cc4b32ff0d28aaa7d2c71a6074c863750548e9ba3c80e2331e426',8458),
 'hebrew-punctuation-baseline-r1-remote.py':('b7da52fa2f11716691c4ffd21f8875e12e825bc585d3e86b2ccf573d27739664',12678)}
nativeFiles={};nativeMetas=[]
for name,(digest,size) in nativeExpected.items():
 meta,data=pin(N/name,digest);assert len(data)==size
 if name.endswith('.py'):ast.parse(data)
 nativeFiles[name]=data.decode();nativeMetas.append(meta)
nativeSSHMeta,_=pin(N/'hebrew-punctuation-baseline-r1-strict-ssh.py','0ca67309cc82e394a7ace2a0942b4b7cc4c82b5fd9667b587aedb0416150a6ae')
spec=json.loads(nativeFiles['hebrew-punctuation-baseline-r1-spec.json'])
assert spec['source']=='546644d4984b371a4fe528d1060e59468e67bf81'
assert spec['sourceFreeze']['qualifiedRoot']=='cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011'
assert spec['sourceFreeze']['packageTrackedInputCount']==297 and spec['sourceFreeze']['referenceCount']==71
assert spec['sourceFreezeFile']['sha256']=='93a50428d102962c6326d516d1d65e2b6397bd1bdd7444b9b0c7bc03afdb5234'
assert len(spec['additionalInputFiles'])==71 and sum(x['bytes'] for x in spec['additionalInputFiles'].values())==239563156
assert spec['phase']=='hebrew-punctuation-baseline-r1' and len(spec['methodPairs'])==2
assert spec['peers'][0]['diskBytes']==spec['peers'][0]['memoryBytes']==256*1024**2
assert all(x['diskBytes']==64*1024**2 and x['memoryBytes']==256*1024**2 for x in spec['peers'][1:])
copyPayload={'files':nativeFiles,'publicReadback':{'leaf':'4d9aed83a542b1348a6dcc49b4dc5738f78c3094','files':16,'sha256':'cec51c0dea222895c51e1296c9eb0f2914330896f6824d71e0cd463454ec9e9e'},'sourceCopyPeers':spec['peers']}
payloadBytes=(json.dumps(copyPayload,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
assert len(payloadBytes)<512*1024
source=parentBytes.decode();ops=[]
def change(old,new,count=1):
 global source
 assert source.count(old)==count,('source operation',len(ops),old[:100],source.count(old),count)
 positions=[];offset=0
 for _ in range(count):
  at=source.index(old,offset);positions.append(at);offset=at+len(old)
 before=h(source.encode());source=source.replace(old,new)
 ops.append({'old':old,'new':new,'count':count,'oldPositions':positions,'newPositions':[at+i*(len(new)-len(old)) for i,at in enumerate(positions)],'beforeSHA256':before,'afterSHA256':h(source.encode())})
change("REPO=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/candidate-with-original-references')","REPO=P('/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/hebrew-punctuation-baseline')")
change("BRANCH='codex/chatgpt-wave15-next-pdf-numbered-root-real-oracle-candidate-20261207'","BRANCH='codex/chatgpt-wave15-next-pdf-hebrew-punctuation-baseline-20261207'")
change("OLD='dd3724011258f5a8a748fee179ef511d71ecee02'","OLD='546644d4984b371a4fe528d1060e59468e67bf81'")
change("NEW='ea0e5a6933b84704b931cc100fdf966cc6fe8d07'","NEW='cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011'")
change('candidate-launch-copy-r2','hebrew-punctuation-launch-copy-r1',source.count('candidate-launch-copy-r2'))
line=next(x for x in source.splitlines() if x.startswith('EXPECTED='))
change(line,'EXPECTED='+repr(nativeExpected))
change("'schema':'pinkha-numbered-root-cooperative-source-stage/1'","'schema':'pinkha-hebrew-punctuation-cooperative-launch-copy/1'")
change("'publicLeaf':'d4fbf4ffd24b2cbac09d02f2fb3ff56fa25f0b69'","'publicLeaf':'4d9aed83a542b1348a6dcc49b4dc5738f78c3094'")
change('assert len(source)==294','assert len(source)==297')
needle="      'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFNumberedRootContextTests.swift':'743682c59393dca9a0e0e58b1cc9a6fe62fb83b7bc9ec3c7955cb4c281a2ac2c'}"
change(needle,needle[:-1]+",\n      'Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaPDFHebrewPunctuationTests.swift':'d7d13b7119bbca8bfb89dd140fb9b2a30f8055fdd35eaf2e4ee6f1bb50280c21'}")
needle="    assert json.loads(P(freeze['path']).read_text())==spec['sourceFreeze']"
change(needle,needle+"\n    freezeInputs={}\n    for entry in spec['sourceFreeze']['files']:\n        data=regular_bytes(entry['path'],entry['sha256'],entry['bytes'])\n        freezeInputs[entry['path']]={'bytes':len(data),'sha256':h(data)}\n    assert len(freezeInputs)==6")
needle="    assert fs(prior)=='af88e32f6729cff004f8e3fc0e892f78d42a9447a1e8fbc2dbde03a179ebabaf'"
change(needle,needle+"\n    current=BASE/'candidate-numbered-root-r1/binary-manifest.json'\n    assert fs(current)=='45b39395d0238442a9801a8de319f0a2af133e62a1ceb1046c89835589a3cbf9'")
needle="'referenceCount':len(refs),'sourceFreezeSHA256':fs(freeze['path'])}"
change(needle,"'referenceCount':len(refs),'sourceFreezeSHA256':fs(freeze['path']),'sourceFreezeInputs':freezeInputs,'currentCandidate38ManifestSHA256':fs(current)}")
change('candidate-numbered-root-r1-spec.json','hebrew-punctuation-baseline-r1-spec.json',source.count('candidate-numbered-root-r1-spec.json'))
line=next(x for x in source.splitlines() if x.startswith('    assert peers=='))
change(line,'    assert peers=='+repr(spec['peers']))
change("for n in ['candidate-numbered-root-r1','candidate-numbered-root-r1-admission.json']:","for n in ['hebrew-punctuation-baseline-r1','hebrew-punctuation-baseline-r1-admission.json']:")
change('allSource294Unchanged=True','allSource297Unchanged=True')
ast.parse(source)
back=source
for op in reversed(ops):
 for at in reversed(op['newPositions']):
  assert back[at:at+len(op['new'])]==op['new'],('inverse source offset',at)
  back=back[:at]+op['old']+back[at+len(op['new']):]
 assert h(back.encode())==op['beforeSHA256']
assert back.encode()==parentBytes
srcDefs=defs(source);parentDefs=defs(parentBytes.decode())
assert set(srcDefs)==set(parentDefs)
changed=[k for k in parentDefs if srcDefs[k]!=parentDefs[k]]
assert changed==['snapshots'],changed
ssh=sshParentBytes.decode();sshOps=[]
def schange(old,new,count=1):
 global ssh
 assert ssh.count(old)==count,('SSH operation',len(sshOps),old[:100],ssh.count(old),count)
 positions=[];offset=0
 for _ in range(count):
  at=ssh.index(old,offset);positions.append(at);offset=at+len(old)
 before=h(ssh.encode());ssh=ssh.replace(old,new)
 sshOps.append({'old':old,'new':new,'count':count,'oldPositions':positions,'newPositions':[at+i*(len(new)-len(old)) for i,at in enumerate(positions)],'beforeSHA256':before,'afterSHA256':h(ssh.encode())})
schange('frozen candidate10 launch files','frozen punctuation baseline2 launch files')
schange('pdf-numbered-root-candidate-launch-copy-r2','pdf-hebrew-punctuation-launch-copy-r1')
schange('candidate-launch-copy-r2','hebrew-punctuation-launch-copy-r1',ssh.count('candidate-launch-copy-r2'))
schange('fc91f14fc8b85a100bbffe3c49cea914d6f309413935c34c95ba91bbf1d586bc',h(source.encode()))
schange('78e1887ddead2e8b5c5fdae00e726725919a5b2e9d4fa231f2ae188fd63d27d2',h(payloadBytes))
schange("'schema':'pinkha-numbered-root-original-reference-source-ssh/1'","'schema':'pinkha-hebrew-punctuation-launch-copy-ssh/1'")
schange("'referenceSource':'dd3724011258f5a8a748fee179ef511d71ecee02'","'referenceSource':'546644d4984b371a4fe528d1060e59468e67bf81'")
schange('REFERENCE.stat().st_size==26443','REFERENCE.stat().st_size=='+str(len(source.encode())))
schange('PAYLOAD.stat().st_size==119592','PAYLOAD.stat().st_size=='+str(len(payloadBytes)))
ast.parse(ssh);back=ssh
for op in reversed(sshOps):
 for at in reversed(op['newPositions']):
  assert back[at:at+len(op['new'])]==op['new'],('inverse SSH offset',at)
  back=back[:at]+op['old']+back[at+len(op['new']):]
 assert h(back.encode())==op['beforeSHA256']
assert back.encode()==sshParentBytes
assert defs(ssh)==defs(sshParentBytes.decode())
assert len(defs(ssh))==9
sourceName='hebrew-punctuation-launch-copy-r1.py'
payloadName='hebrew-punctuation-launch-copy-r1-payload.json'
sshName='hebrew-punctuation-launch-copy-r1-ssh.py'
destinations={n:str(P(spec['base'])/n if n.endswith('-spec.json') else P(spec['base'])/'coordination'/n) for n in nativeExpected}
assert len(destinations)==4 and sum(x[1] for x in nativeExpected.values())==127401
proof={'schema':'pinkha-punctuation-create-only-launch-copy-source-proposal/1','created':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'status':'SOURCE_ONLY_NOT_ALLOCATED_NOT_EXECUTED','noMacAction':True,'nativeOutcome':'NOT_RUN','source':'546644d4984b371a4fe528d1060e59468e67bf81',
 'root':'cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011','parentController':parentMeta,'parentSSH':sshParentMeta,'parentPayload':parentPayloadMeta,'parentActualDisposition':parentActualMeta,
 'sourceOperations':ops,'sshOperations':sshOps,'wholeControllerInverseEqual':True,'wholeSSHInverseEqual':True,
 'inheritedControllerDefinitions':len(parentDefs),'unchangedControllerDefinitions':[k for k in parentDefs if k not in changed],'changedControllerDefinitions':changed,
 'sshDefinitionsByteExact':list(defs(ssh)),'controllerSHA256':h(source.encode()),'payloadSHA256':h(payloadBytes),'sshSHA256':h(ssh.encode()),
 'nativeFiles':nativeMetas,'nativeSSH':nativeSSHMeta,'nativeSourcesUnchanged':True,'actualBindings':actualBindings,'currentPeers':spec['peers'],'destinations':destinations,
 'limits':{'remoteSeconds':300,'sshSeconds':340,'diskBytes':160*1024**2,'memoryBytes':256*1024**2,'nativeBytes':0},
 'sourceGuards':{'packageInputs':297,'sourceFreezeFiles':6,'referenceInputs':71,'referenceBytes':239563156,'binaryScope':'THREE_EXACT_MANIFESTS_ONLY; current live+sealed38 and both historical sealed38 remain mandatory in native preflight','protectedRedSource':'27759903b7abe28c75f732c30aea1fcfbc585099'},
 'permittedMutation':'Five create-only files: own source-copy controller plus four exact frozen native controls, and its own finite lease/result. No existing source, Git, ref, cache, binary or evidence modification.',
 'requiredNext':'Root copy review/grant; execute once; actual independent source-copy closure; separate original baseline2 native grant.',
 'knownPreparationDiagnostic':{'scope':'Prior GCP-only source read used def snapshot instead of actual def snapshots; ValueError before any Mac, source generation, copy or native. Corrected read used exact observed declaration.','nativeOrSourceMutation':False}}
assert not D.exists(),str(D)
D.mkdir()
files=[]
files.append(write(D/sourceName,source.encode()))
files.append(write(D/payloadName,payloadBytes))
files.append(write(D/sshName,ssh.encode()))
files.append(write(D/'full-inverse-and-bindings-r1.json',(json.dumps(proof,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()))
for name,a,b in [('controller.diff',parentBytes.decode(),source),('ssh.diff',sshParentBytes.decode(),ssh)]:
 files.append(write(D/name,''.join(difflib.unified_diff(a.splitlines(keepends=True),b.splitlines(keepends=True),fromfile='accepted-parent',tofile=name)).encode()))
audit={'status':'SOURCE_ONLY_NOT_EXECUTED','allNativeFourBytesUnchanged':True,'sourceCopyController':{'path':str(D/sourceName),'sha256':h(source.encode()),'bytes':len(source.encode())},
 'sourceCopyPayload':{'path':str(D/payloadName),'sha256':h(payloadBytes),'bytes':len(payloadBytes)},
 'sourceCopySSH':{'path':str(D/sshName),'sha256':h(ssh.encode()),'bytes':len(ssh.encode())},
 'nativePublicCommit':'4d9aed83a542b1348a6dcc49b4dc5738f78c3094','controlDestinations':destinations,
 'sourceFreezeFile':spec['sourceFreezeFile'],'sourceFreezeSixInputs':spec['sourceFreeze']['files'],'retainedBinaryManifests':[{k:spec[section][k] for k in ['source','manifest','manifestSHA256','members']} for section in ['previous','retainedOriginalReference','retainedOriginalNumberedBaseline']],
 'currentSourceOutcome':'ACTUAL_PASS_R3; Root6b1c9a accepted; independent653e855c','nativeOutcome':'NOT_RUN','currentPeerScopes':spec['peers'],'executionGrant':None}
files.append(write(D/'namespace-input-audit-r1.json',(json.dumps(audit,indent=2,sort_keys=True)+'\n').encode()))
plan="""# Punctuation launch copy: source proposal

The actual source stage is closed: source 546644, Root CDD, 297 package files and all 71 original references. Root source acceptance 6b1c9a and native source review ce186699 are external fixed evidence; this proposal leaves the bound native tuple unchanged.

This source-only controller derives from the actually accepted fc91/cb5b candidate launch copy. All 17 inherited definitions other than snapshots and all nine SSH definitions remain exact. The snapshot change binds the new package count and genuine punctuation fixture, verifies six actual source-freeze inputs, and adds the current dd372 manifest while preserving both original manifests and all old source/ref/pin guards.

The only intended Mac writes are create-only: this copy controller and the four exact reviewed native control files, plus this finite source phase's own lease and receipt. Existing controls, source, refs, cache, binary products and prior evidence cannot be overwritten. Full current live/sealed 38 binary identities and historical sealed bundles remain a later native-preflight gate; this copy does not open native cache output.

The unchanged limits are 300 seconds remotely and 340 seconds for strict SSH, within the current source 160 MiB disk / 256 MiB RAM. Canonical foreign lease accounting, four GiB free-disk floor, memory margin, peer deduplication, masked spawn/registration, masked wait4 and permanent retirement all retain the accepted implementation. Current peers are Root256/256, Engine64/256 and Research64/256; no peer native allocation is claimed.

No copy or native execution is authorized by this file. Root reviews and grants one exact copy; actual result and independent closure follow. A separate one-attempt native grant is required for the two genuine original PDF methods. No product, fixture, oracle, copy/color assertion or whole-document acceptance changes.
"""
files.append(write(D/'PLAN.md',plan.encode()))
print(json.dumps({'directory':str(D),'files':files,'sourceOperations':len(ops),'sshOperations':len(sshOps),'controllerChangedDefinitions':changed,'controllerUnchangedDefinitions':len(parentDefs)-len(changed),'sshExactDefinitions':len(defs(ssh)),'nativeCopiedBytes':127401,'nativeExecuted':False},sort_keys=True))
