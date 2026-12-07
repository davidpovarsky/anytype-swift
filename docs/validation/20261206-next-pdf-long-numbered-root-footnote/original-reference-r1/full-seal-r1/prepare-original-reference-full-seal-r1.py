#!/usr/bin/env python3
"""Prepare immutable original-reference custody from the existing full baseline sealer."""
import ast,hashlib,json
from pathlib import Path
P=Path(__file__).resolve().parent
old=(P/'numbered-baseline-r1-full-seal-r3.py').read_text()
f={n.name:ast.get_source_segment(old,n) for n in ast.parse(old).body if isinstance(n,ast.FunctionDef)}
prefix=old[:old.index('MIB=1024**2;OWN_DISK=')]
prefix=prefix.replace('Complete original red-baseline custody','Complete actual original-reference custody')
prefix=prefix.replace("/pinkha-next-pdf-numbered-root-255b921a/baseline'","/pinkha-next-pdf-numbered-root-255b921a/original-context-reference'")
prefix=prefix.replace('codex/chatgpt-wave15-next-pdf-numbered-root-baseline-20261206','codex/chatgpt-wave15-next-pdf-numbered-root-original-context-20261206')
prefix=prefix.replace('27759903b7abe28c75f732c30aea1fcfbc585099','0434644ea14d526e5e4583237deaa2022a9332f9')
prefix=prefix.replace('e57f1c8a285f48cc01b2230bca735d9894173aea','065c3e893bdcf9765ab3890e5bb2236a33393aff')
prefix=prefix.replace('baseline-r1-full-seal-result-r3.json','original-context-reference-r1-full-seal-result.json')
constants='''
MIB=1024**2;OWN_DISK=512*MIB
WORK=BASE/'original-context-reference-r1';META=BASE/'original-context-reference-r1-custody';DELIVERY=BASE/'delivery'
PACKET=DELIVERY/'pinkha-pdf-numbered-root-original-reference-r1-20261207.tar.gz'
MANIFEST=DELIVERY/'pinkha-pdf-numbered-root-original-reference-r1-manifest.json'
LEASE=P('/Users/m1/.local/state/mac-storage/leases/pinkha-next-numbered-root-255b921a-original-reference-r1-custody.json')
KIT=P('/Users/m1/builds/pinkha-next-pdf-bounded-paragraph-255b921a/original-package-cache/checkouts/TorahInspectorKit')
KIT_HEAD='fc4b0aca347e6ad9f9172231b3f06d0fba184fea'
assert len(sys.argv)==2
payload=json.loads(sys.argv[1]);assert set(payload)=={'files','gcpPriorSSHObservation'}
sourceCode=globals()['EXECUTED_STAGE_SOURCE'];sourceCodeSHA=globals()['EXECUTED_STAGE_SHA256']
assert h(sourceCode)==sourceCodeSHA
result={'schema':'pinkha-numbered-root-original-reference-full-seal/1','started':now(),'nativeInvocations':0,'nativeExecuted':False,
 'cacheMutation':False,'gitMutation':False,'refMutation':False,'source':OLD,'publicControls':'fd75a9e5ea7d9c1d8c95ec92ba99cac3790c6d2f',
 'controllerPID':os.getpid(),'controllerPGID':os.getpgrp(),'sealSourceSHA256':sourceCodeSHA,'diskBudgetBytes':OWN_DISK,'memoryBudgetBytes':LIMIT,
 'originalReferenceCaptureOnly':True,'productAcceptance':'NOT_ASSERTED'}
leaseCreated=False;locks=[];native=None;lease=None
'''
names=['bytes_checked','j','put','putj','observation','regular_map','source_binding','dependency_binding','node_rows']
functions=[]
for name in names:
 s=f[name]
 if name=='source_binding':s=s.replace('len(before)==289','len(before)==292')
 functions.append(s)
closure='''
def native_closure():
 out=j(BASE/'coordination/original-context-reference-r1-outer.json','c0cea5a4a8af8a6597769073f0b32655d67a8cd0479139839298b3798fd9d662')
 assert out['allOriginalProcessesClosed'] is True and out['status']=='ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED' and out['exitCode']==0
 observations=[observation(out['supervisorPID'],out['supervisorPGID']),observation(out['wrapperPID'])]
 co=out['controllerObservation'];observations.append(observation(co['numericPID'],co['numericPGID']))
 for phase in native['phases']:
  assert phase['wait4ReapedExactOwnPID'] is True and phase['closure']=={'pid':'ESRCH','group':'ESRCH'}
  assert phase['cancellationSignal'] is None and not phase['sentSIGKILL'] and phase['stopReason'] is None
  observations.append(observation(phase['pid'],phase['ownProcessGroup']))
 proof=j(BASE/'coordination/original-context-reference-r1-independent-closure.json','d7780f7178e3fc674599a696389ecc5abf32cceb4c7d7feb9323f855dd445c3a')
 assert proof['status']=='ORIGINAL_REFERENCE_AND_INDEPENDENT_CLOSURE_VERIFIED' and proof['allOwnObserverGroupsClosed']
 observations.append(observation(proof['observerPID'],proof['observerPGID']))
 for row in proof['observerChildren']:
  assert row['retired'] and row['wait4ReapedExactOwnPID'] and not row['groupObservationAfterRetirement']
  observations.append(observation(row['pid'],row['pgid']))
 paths={out['nativeLease']['path']:out['nativeLease']['sha256'],
  '/Users/m1/.local/state/mac-storage/leases/pinkha-next-numbered-root-255b921a-original-context-reference-r1-launch.json':'9eb69bf48d62ac38759625eb94e4ed8dd197b77f2afc23242359ee6761f70666'}
 leases=[]
 for n,d in paths.items():
  v=j(n,d);assert v['state']=='finished' and v.get('closure_state')=='verified' and not v.get('closure_pending',False) and v['exit']==0
  leases.append({'path':n,'sha256':d,'value':v})
 return {'at':now(),'observations':observations,'finishedLeases':leases,'gcpPriorSSHObservation':payload['gcpPriorSSHObservation']}
'''
start=old.index('try:\n assert fs(P(\'/Users/m1/AGENTS.md\'))')
end=old.index(" native=j(WORK/'result-controller.json'",start)
admission=old[start:end]
admission=admission.replace("BASE/'baseline-r1-final-spec-cooperative-r2.json'","BASE/'original-context-reference-r1-spec.json'")
admission=admission.replace('1fd6b139eeb6a56f96cf355c5d9028ce9ed740367b19ec148ba934332a4d3008','7493524bf56350981133eed11726e5a0ae682bb57ec172b286340dd5ec098844')
body=''' native=j(WORK/'result-controller.json','cbfc5dc56516ddeab3a8fd8712d556d6c37b310dc129360f027bde69a8c4addc')
 assert native['source']==OLD and native['resolveExit']==native['testExit']==native['controllerOutcomeExit']==native['rawOutcomeExit']==0 and native['nativeAcceptance'] is True
 assert native['originalReferenceCaptureOnly'] is True and native['productAcceptance']=='NOT_ASSERTED'
 assert native['startedMethods']==native['passedMethods']==spec['methods']==['testCaptureImmutableOriginalNumberedRootOracle'] and native['failedMethods']==[]
 assert native['nativeCaseSummaries'] and all(v==['1','0','0'] for v in native['nativeCaseSummaries'])
 assert native['ownedClosureVerified'] and native['inputsStable'] and native['dependencyStable']
 assert native['contextFixtureSHA256']=='3c93085c44b68e8468d33b70bd18a998ad5d7f9374bcbc8ad91ade6e2031c5ab'
 result['closureBefore']=native_closure()
 sp=j(WORK/'storage-plan.json');lockpaths=[BASE/'native-workspace.lock',P(native['cache']).parent/'original-package-cache.lock',P('/Users/m1/builds/pinkha-next-pdf-default-color-255b921a/native-workspace.lock'),LEASE.parent.parent/'locks'/sp['workspace_lock_key']]
 for p in lockpaths:
  s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not p.is_symlink()
  q=p.open('rb');fcntl.flock(q,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(q)
 result['fourLocks']=[{'path':str(p),'freeBeforeSeal':True,'heldReadOnlyDuringSeal':True} for p in lockpaths]
 source=source_binding();dependency=dependency_binding();binary=j(WORK/'binary-manifest.json','af88e32f6729cff004f8e3fc0e892f78d42a9447a1e8fbc2dbde03a179ebabaf')
 assert len(binary)==38 and regular_map(P(native['binary']['original']))==regular_map(P(native['binary']['sealed']))==binary
 log=bytes_checked(WORK/'native-test.log','a2c95ba438a74145c7ceb27c9a17417594bd82123477b76d74104dacef261b6e',8474).decode()
 errors=[line for line in log.splitlines() if 'error:' in line or 'XCTAssert' in line or 'threw error' in line]
 assert errors==[] and re.findall(r'Executed (\\d+) tests?, with (\\d+) failures? \\((\\d+) unexpected\\)',log)==[('1','0','0')]*3
 artifacts=regular_map(WORK/'artifacts');assert artifacts==native['artifactFiles'] and len(artifacts)==37
 assert sum(n.endswith('.rgba.deflate') for n in artifacts)==32
 assert sum(v['bytes'] for v in artifacts.values())==131937072
 oracle=j(WORK/'artifacts/numbered-root-original-oracle.json','70a6183b05b8b9605ee6755094865cfdcf787a206c739ae9a5ef92831de13402')
 assert oracle['schema']=='pinkha-original-numbered-root-oracle/1' and len(oracle['cases'])==4
 assert oracle['productionUnboundedLayoutOption'] is False and oracle['testOnlyExplicitWholeContextOption'] is True
 assert oracle['RGBAByteTolerance']==0 and oracle['absoluteOriginTolerance']==0.000001
 assert oracle['copy804']=='OPEN' and oracle['color69']=='OPEN' and oracle['fullPDFPaintingAndApp']=='NOT_ASSERTED'
 for case in oracle['cases']:
  assert artifacts[case['file']]['bytes']==case['bytes'] and artifacts[case['file']]['sha256']==case['sha256']
  assert case['defaultTypesetterReturnedNil'] is True
 previous=spec['previous']
 assert fs(P(previous['closedPacket']))==previous['closedPacketSHA256']=='0a791d6d3cf0357ae7a30cbfd291a6682f2f43064c8989c83ac106870cee2120'
 prior=j(previous['receipt'],previous['receiptSHA256']);assert prior['nativeAcceptance'] is False and prior['nativeCaseSummaries']==[['2','8','0']]*3
 assert len(prior['artifactFiles'])==24 and prior['source']=='27759903b7abe28c75f732c30aea1fcfbc585099'
 META.mkdir();DELIVERY.mkdir(exist_ok=True)
 copied=[put(META/'seal-source.py',sourceCode)]
 for name,v in payload['files'].items():
  safe_rel(name);raw=base64.b64decode(v['base64'],validate=True);assert len(raw)==v['bytes'] and h(raw)==v['sha256'];copied.append(put(META/'gcp'/name,raw))
 fixed=[specpath,BASE/'coordination/original-numbered-root-reference-controller-r1.py',BASE/'coordination/run-original-context-reference-r1.py',BASE/'coordination/original-context-reference-r1-remote.py',BASE/'original-context-reference-r1-admission.json',BASE/'coordination/original-context-reference-r1-outer.json',BASE/'coordination/original-context-reference-r1-launch-result.json',BASE/'coordination/original-context-reference-r1-controller.stdout',BASE/'coordination/original-context-reference-r1-controller.stderr',BASE/'coordination/original-context-reference-r1-outer.stdout',BASE/'coordination/original-context-reference-r1-outer.stderr',BASE/'coordination/original-context-reference-r1-independent-closure.json',BASE/'coordination/original-reference-launch-copy-r1.json',BASE/'coordination/original-reference-launch-copy-r1-independent-closure.json',BASE/'coordination/original-context-reference-source-freeze-r3.json',helper]
 fixed+=list((helper.parent/'canonical-phase-proof-inputs').glob('*.json'))
 for v in spec['sourceFreeze']['files']:
  p=P(v['path']);bytes_checked(p,v['sha256'],v['bytes']);fixed.append(p)
 fixed=list(dict.fromkeys(fixed))
 for p in fixed:
  if p.is_relative_to(BASE):rel=p.relative_to(BASE)
  else:
   assert p.parent==LEASE.parent;rel=P('source-leases')/p.name
  safe_rel(str(rel));copied.append(put(META/'original-controls'/rel,bytes_checked(p)))
 for row in result['closureBefore']['finishedLeases']:copied.append(put(META/'leases'/P(row['path']).name,bytes_checked(row['path'],row['sha256'])))
 for name,key in [('result-controller.json','receipt'),('binary-manifest.json','manifest'),('independent-closure.json','independentClosure'),('archive-manifest.json','archiveManifest')]:
  path=P(previous[key]);digest=previous[{'receipt':'receiptSHA256','manifest':'manifestSHA256','independentClosure':'independentClosureSHA256','archiveManifest':'archiveManifestSHA256'}[key]]
  copied.append(put(META/'prior-red-baseline'/name,bytes_checked(path,digest)))
 putj(META/'source-git-bindings.json',source);putj(META/'dependency-git-bindings.json',dependency)
 reconciliation={'schema':'pinkha-numbered-root-original-reference-reconciliation/1','source':OLD,'originalReferenceCaptureAcceptance':True,'productAcceptance':'NOT_ASSERTED','executedMethods':1,'passedMethods':1,'failedMethods':0,'assertionFailures':0,'unexpectedFailures':0,'rawErrors':errors,'sourceCount':292,'dependencyCount':417,'executedBundleMembers':38,'oracle':{'file':'numbered-root-original-oracle.json','bytes':1866,'sha256':'70a6183b05b8b9605ee6755094865cfdcf787a206c739ae9a5ef92831de13402'},'originalCases':4,'originalNativeBitmapFiles':32,'artifactFiles':artifacts,'nativePhases':native['phases'],'copy804':'OPEN','color69':'OPEN','dynamicFirstNoteAndFullPDFAndApp':'NOT_ASSERTED','priorOriginalBaselineUnchanged':previous,'preservedSourceStages':spec['sourceFreeze'],'closure':result['closureBefore']}
 putj(META/'native-reconciliation.json',reconciliation);putj(META/'seal-admission.json',result['admission']);putj(META/'metadata-copy-bindings.json',copied)
 members={**node_rows(WORK,'phase'),**node_rows(META,'metadata')};total=sum(v.get('bytes',0) for v in members.values());assert total<OWN_DISK//2
 manifest={'schema':'pinkha-complete-tar-member-manifest/1','nativeSource':OLD,'rawResultSHA256':fs(WORK/'result-controller.json'),'members':members,'nodeCount':len(members),'regularFiles':sum(v['type']=='file' for v in members.values()),'regularBytes':total,'nativeOutcome':'ORIGINAL_REFERENCE_1_PASS_0_FAILURES','noNativeReplay':True,'productAcceptance':'NOT_ASSERTED'}
 putj(MANIFEST,manifest)
'''
tailStart=old.index(" with PACKET.open('xb') as sink:")
tailEnd=old.index(" result.update(status='ORIGINAL_RED_BASELINE_FULL_PACKET_SEALED'",tailStart)
archive=old[tailStart:tailEnd]
finish=''' result.update(status='ORIGINAL_REFERENCE_FULL_PACKET_SEALED',originalReferenceCaptureAcceptance=True,productAcceptance='NOT_ASSERTED',sourceInputs=292,dependencyInputs=417,executedBundleMembers=38,actualMethods=1,passedMethods=1,failedMethods=0,assertionFailures=0,originalCases=4,originalBitmapFiles=32,artifactBytes=131937072,closureAfter=native_closure(),packet={'path':str(PACKET),'bytes':PACKET.stat().st_size,'sha256':fs(PACKET)},manifest={'path':str(MANIFEST),'bytes':MANIFEST.stat().st_size,'sha256':fs(MANIFEST),'nodeCount':len(members),'regularFiles':manifest['regularFiles'],'regularBytes':total},fullMemberReadback=True)
'''
tail=old[old.index('except BaseException as error:\n result.update(status=\'CUSTODY_FAILED_RETAINED\'',tailEnd):]
new=prefix+constants+'\n'.join(functions)+'\n'+closure+admission+body+archive+finish+tail
ast.parse(new)
nf={n.name:ast.get_source_segment(new,n) for n in ast.parse(new).body if isinstance(n,ast.FunctionDef)}
unchanged=[name for name in nf if nf[name]==f.get(name)]
assert set(nf)-set(unchanged)=={'source_binding','native_closure'}
out=P/'original-reference-full-seal-r1';out.mkdir()
(out/'original-reference-full-seal-r1.py').write_text(new)
proof={'schema':'pinkha-original-reference-full-seal-source-derivation/1','previousSealerSHA256':hashlib.sha256(old.encode()).hexdigest(),'sourceBytes':len(new.encode()),'sourceSHA256':hashlib.sha256(new.encode()).hexdigest(),'unchangedFunctions':unchanged,'changedFunctions':['source_binding:289 to292 only','native_closure:exact current reference outcomes and independent observer identities'],'knownOriginalPayloadMinimumBytes':179132092,'proposedCombinedCustodyDiskBytes':512*1024**2,'memoryBytes':256*1024**2,'seconds':300,'halfBudgetAndArchivePlusPayloadGuardsUnchanged':True,'sourceNativeReplay':False,'executed':False}
(out/'source-derivation.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
print(json.dumps(proof,indent=2))
