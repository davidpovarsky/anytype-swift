#!/usr/bin/env python3
"""Independent complete retained-original terminal qualification. No Mac invocation."""
import os, stat, json, hashlib, base64, gzip, pathlib, re, datetime, math
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'pdf-shared-documents-core18-native-preparation-r1'
F=E/'terminal-read-r1'
D=B/'root-shared18-actual-terminal-disposition-r1'
READS=[]
def meta(p,b):
    return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def read(p,expected=None):
    p=pathlib.Path(p);fd=os.open(str(p),os.O_RDONLY|os.O_NOFOLLOW)
    try:
        a=os.fstat(fd);assert stat.S_ISREG(a.st_mode),str(p)
        chunks=[]
        while True:
            c=os.read(fd,1024*1024)
            if not c:break
            chunks.append(c)
        b=b''.join(chunks);z=os.fstat(fd)
    finally:os.close(fd)
    sig=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    assert sig(a)==sig(z)==sig(p.lstat()) and len(b)==a.st_size,('unstable',str(p))
    m=meta(p,b)
    if expected:
        if 'bytes' in expected:assert m['bytes']==expected['bytes'],('bytes',str(p))
        if 'sha256' in expected:assert m['sha256']==expected['sha256'],('sha',str(p))
    READS.append(m);return b
def js(p,expected=None):return json.loads(read(p,expected))
intake=js(F/'complete-actual-original-terminal-read-intake-r1.json',{'bytes':15759,'sha256':'f47bb47d487edcce44a3df4166cbc4031357e5365289a084947e19012bc12f95'})
gz=read(F/'complete-selected-shared-documents-core18-terminal-r1.json.gz',intake['fullPrivateGzip'])
wire=read(F/'shared-documents-core18-terminal-stdout-r1.bin',intake['fullPrivateWire'])
wt=json.loads(wire);assert base64.b64decode(wt['gzipBase64'],validate=True)==gz
raw=gzip.decompress(gz)
assert len(raw)==5017687 and hashlib.sha256(raw).hexdigest()=='f38d983894cf390dbc8866279403e279609cb8e5be356f1060a873385a9a0278'
env=json.loads(raw);proof=js(F/'actual-shared-documents-core18-terminal-r1.json',intake['fullPrivateProof'])
for k in set(proof)&set(env)-{'phaseNodes'}:assert proof[k]==env[k],('envelope-proof',k)
nodes={x['relative']:x for x in env['phaseNodes']}
pnodes={x['relative']:x for x in proof['phaseNodes']}
assert len(nodes)==len(pnodes)==26 and set(nodes)==set(pnodes)
for k,v in nodes.items():assert {a:b for a,b in v.items() if a!='contentBase64'}==pnodes[k],('node',k)
physical={x['relative']:x for x in intake['physical25OriginalBodies']}
assert set(physical)==set(nodes)-{'.'} and len(physical)==25
bodies={}
for k,m in physical.items():
    assert pathlib.PurePosixPath(k).name==k and nodes[k]['type']=='file'
    b=read(F/'actual-selected-originals'/k,m)
    assert b==base64.b64decode(nodes[k]['contentBase64'],validate=True)
    assert len(b)==nodes[k]['bytes'] and hashlib.sha256(b).hexdigest()==nodes[k]['sha256']
    bodies[k]=b
assert sum(map(len,bodies.values()))==3669197==env['selectedLogicalBytes']
r=json.loads(bodies['receipt.json'])
assert r['source']==env['source']=='9585573de71ff804c0f8ac39e442761c23e2340a'
assert r['runnerSHA256']=='b049cc0a87117bf6297cf08b5ac0a5f503b6e13c13da58b8c6fa8e40b2f1603e'
assert r['nativeAcceptance'] is False and env['nativeAcceptance'] is False
assert r['exitCode']==env['nativeWaitedCode']==0 and r['nativeDispatched'] is True
assert r['inputsUnchanged'] and not r['changedInputs'] and r['configurationUnchanged']
before=json.loads(bodies['source-before.json']);after=json.loads(bodies['source-after.json'])
assert before==after and len(before)==302
assert set(before)==set(env['sourceBindings'])
for p,m in before.items():
    a=env['sourceBindings'][p];assert m['size']==a['size'] and m['sha256']==a['sha256']
contracts=json.loads(bodies['source-contracts-before.json'])
assert contracts==json.loads(bodies['source-contracts-after.json']) and len(contracts)==6
for p,m in contracts.items():assert m['bytes']==before[p]['size'] and m['sha256']==before[p]['sha256']
copy=json.loads(bodies['cold-original-package-before.json']);assert len(copy)==299
for p,m in copy.items():assert m['size']==before[p]['size'] and m['sha256']==before[p]['sha256']
dep=json.loads(bodies['dependency-before.json'])
assert len(dep)==417 and dep==json.loads(bodies['dependency-after.json'])==json.loads(bodies['prior-fc4-dependency-manifest.json'])
assert bodies['before-native-cold-dependency.json']==bodies['after-native-cold-dependency.json']
assert r['dependencyUnchanged'] and r['coldOriginal417ProvenanceUnchanged'] and r['coldOriginalPackageUnchanged'] and r['originalContractsUnchanged']
assert env['sourceInputsRehashed']==302 and env['originalContractsRehashed']==6 and env['originalColdCopyRowsRehashed']==299 and env['originalDependencyFilesRehashed']==417
assert len(env['pointerBindings'])==16
for k in ['oldSourcePointersUnchanged','priorExcerptPointersUnchanged','priorHeadingPointersUnchanged','priorStudyPointersUnchanged']:assert r[k]
prior=js(B/'root-shared18-actual-source-custody-review-r1/root-complete-original-shared18-source-custody-disposition-r1.json',{'bytes':11677,'sha256':'facf006bbb3457f47b318fd861c24903e8774af647092428d440dd7a8f242999'})
# Original receipt and complete log remain false. This is failure/closure qualification only.
log=bodies['swift-test.log'];assert hashlib.sha256(log).hexdigest()==r['logSHA256']
rx=re.compile(rb"^Test Case '-\[PinkhaKitTests\.(PinkhaResearchSharedDocuments(?:Retry)?Tests) ([A-Za-z0-9_]+)\]' (started|passed|failed)(?:\.| \([0-9.]+ seconds\)\.)$",re.M)
found={'started':[],'passed':[],'failed':[]}
for m in rx.finditer(log):found[m[3].decode()].append(m[1].decode()+'.'+m[2].decode())
assert {k:len(v) for k,v in found.items()}=={'started':18,'passed':17,'failed':0}
assert sorted(found['started'])==sorted(r['expectedMethods'])==sorted(env['expectedTestMethods'])
assert sorted(found['started'])==sorted(r['startedMethods']) and sorted(found['passed'])==sorted(r['passedMethods'])
assert all(len(v)==len(set(v)) for v in found.values())
assert set(found['started'])-set(found['passed'])=={'PinkhaResearchSharedDocumentsTests.testCapturePairRequiresDistinctCanonicalSourcesAndExactScope'}
assert log.count(b'Executed 18 tests, with 0 failures (0 unexpected)')==2
assert r['originalStrictParserDerivedView']['normalizations']==[]
assert r['originalStrictParserDerivedView']['rawSHA256']==r['originalStrictParserDerivedView']['viewSHA256']==hashlib.sha256(log).hexdigest()
assert env['actualTestCounts']=={'completionQualified':False,'observedFailed':0,'observedPassed':17,'observedStarted':18}
assert env['notFullArchiveCustody'] is True if 'notFullArchiveCustody' in env else proof['notFullArchiveCustody'] is True
assert not env['fullPhaseInventoryComplete'] and not env['fullPrivateCacheCustodyComplete']
# Actual original method exits and complete managed identities; no live observer or signals.
launches=r['ownedLaunches'];closure=json.loads(bodies['managed-lease-closure.json'])
assert len(launches)==len(closure['children'])==31 and closure==r['managedLeaseClosure'] and closure['verified']
lpids={x['pid'] for x in launches};assert len(lpids)==31
assert {x['pid'] for x in closure['children']}==lpids
for x in closure['children']:
    assert x['verified'] and x['futureSignalAuthority'] is False and x['reacquiresSignalAuthority'] is False
    assert not x['group']['pids'] and x['group']['returnedBytes']==0
    assert {q['kind'] for q in x['checks']}=={'pid','processGroup'}
    assert all(q['closed'] and q['result']=='ESRCH' for q in x['checks'])
    assert isinstance(x['waitedCode'],int)
assert r['nativeImmediateClosure']['pid']==r['pid']==64764
assert r['nativeImmediateClosure']['waitedCode']==0 and r['nativeImmediateClosure']['verified']
obs=env['currentNumericObservations']
assert len(obs)==32 and {x['pid'] for x in obs}==lpids|{env['dispatch']['pid']}
for x in obs:
    assert x['pidState']==x['groupState']=='ESRCH' and x['notSignalAuthority']
    gm=x['groupMembers']
    assert not gm.get('pids',[]) if isinstance(gm,dict) else not gm
assert len(env['locks'])==3 and all(x['free'] for x in env['locks'])
assert env['managedLeaseFinished'] and env['historicalAllOwnedChildrenClosed']
leaseRaw=base64.b64decode(env['managedLeaseRawBase64'],validate=True)
assert hashlib.sha256(leaseRaw).hexdigest()==env['managedLeaseBinding']['sha256']
lease=json.loads(leaseRaw);assert lease['state']=='finished' and lease['closure_state']=='verified' and lease['exit_code']==0
assert lease['agent_id']=='agent-8af61d3d52e94198b2d2a0e250635bbb' and lease['conversation_id']=='conv-255b921ab603498188a57fe1ea49dfdb'
assert lease['owned_children']==launches
dispatchRaw=base64.b64decode(env['dispatchRawBase64'],validate=True)
assert hashlib.sha256(dispatchRaw).hexdigest()==env['dispatchBinding']['sha256'] and json.loads(dispatchRaw)==env['dispatch']
assert env['dispatch']['rootReviewSHA256']=='e6ec8a13cf6846aec4fe5a557eb2358d81841d8df8aff8b5f6eea5f3009cc669'
grammar=json.loads(bodies['app-grammar.json']);assert grammar==r['appGrammar']==env['appGrammar'] and len(grammar)==3
for x in grammar:
    assert x['exitCode']==0 and x['closureVerified'] and '-parse' in x['command']
    assert x['sha256']==before[x['path']]['sha256']
    assert x['logSHA256']==hashlib.sha256(bodies[pathlib.PurePosixPath(x['path']).stem+'-grammar.log']).hexdigest()
budgets=[json.loads(x) for x in bodies['cold-budget-observations.jsonl'].splitlines()]
assert len(budgets)==294
computed={'maxAllocatedBytes':max(x['currentAllocatedObservation']['allocatedBytes'] for x in budgets),'maxLogicalBytes':max(x['currentAllocatedObservation']['logicalBytes'] for x in budgets),'maxRSSBytes':max(x['sumRSS'] for x in budgets),'samples':len(budgets)}
for k,v in computed.items():assert v==r['coldResourceHighWater'][k]==env['coldResourceHighWater'][k],(k,v,r['coldResourceHighWater'][k])
# The original metric counts a new disk scan once; budget rows reuse the same cached disk observation.
# It records time at entry while JSONL records time after the scan. Do not equate these distinct clocks.
controller=read(E/'native-bound-r3/run-shared-documents-core18-mac1-cold-r1.py',{'bytes':135136,'sha256':'b049cc0a87117bf6297cf08b5ac0a5f503b6e13c13da58b8c6fa8e40b2f1603e'})
import ast
coldBudget=next(ast.get_source_segment(controller.decode(),n) for n in ast.parse(controller.decode()).body if isinstance(n,ast.FunctionDef) and n.name=='cold_budget')
assert 'coldMetrics["transientMissingObservations"]+=len(coldLastDisk["transientMissing"])' in coldBudget
assert 'if force or coldLastDisk is None or now-coldLastDiskAt>=1.0:' in coldBudget
affected=[x for x in budgets if x['currentAllocatedObservation']['transientMissing']]
assert len(affected)==5 and all(x['currentAllocatedObservation']==affected[0]['currentAllocatedObservation'] for x in affected)
assert len(affected[0]['currentAllocatedObservation']['transientMissing'])==1
assert r['coldResourceHighWater']['transientMissingObservations']==env['coldResourceHighWater']['transientMissingObservations']==1
computed['originalCachedDiskObservation']={'uniqueMissingPaths':1,'budgetRowsCarryingOneIdenticalObservation':5,'originalNewScanMetric':1,'rowsAreNotFiveSeparateScans':True}
computed['originalTimingMetricsRetainedDistinctFromPostScanRowTime']={k:r['coldResourceHighWater'][k] for k in ['lastSampleMonotonic','maxBudgetIntervalSeconds']}
computed['independentPostScanBudgetRowMaxGapSeconds']=max(b['elapsedSeconds']-a['elapsedSeconds'] for a,b in zip(budgets,budgets[1:]))
assert all(x['allocationBytes']==2560*1024**2 and x['diskStopBytes'] in [2048*1024**2,2560*1024**2] and x['memoryBytes']==2048*1024**2 for x in budgets)
assert all(x['currentAllocatedObservation']['allocatedBytes']<=x['diskStopBytes'] and x['currentAllocatedObservation']['logicalBytes']<=x['diskStopBytes'] and x['sumRSS']<=x['memoryBytes'] for x in budgets)
assert all(a['elapsedSeconds']<=b['elapsedSeconds'] for a,b in zip(budgets,budgets[1:]))
gcpNative=js(E/'native-transport-bound-r3/gcp-native-terminal-closure-shared-documents-core18-r1.json',{'bytes':1684,'sha256':'3b263d1f8c5c83347630f571bfcba91998da700b2e581ff4ba269a40a717aed3'})
gcpReader=js(F/'gcp-original-terminal-reader-closure-r1.json',intake['originalGCPClosure'])
for c,key,code in [(gcpNative,'actualNumericObservations',1),(gcpReader,'freshNumericObservations',0)]:
    tr=js(c['transport']['path'],c['transport'])
    assert tr['state']=='closed' and tr['exitCode']==code
    assert c['originalSSHClosure']==tr['transportClosure']
    assert tr['transportClosure']['verified'] and tr['transportClosure']['reaped'] and tr['transportClosure']['pidState']==tr['transportClosure']['groupState']=='ESRCH'
    assert len(c[key])==3 and all(q['pidState']==q['groupState']=='ESRCH' and q['notSignalAuthority'] for q in c[key])
assert gcpReader['remoteReaderSelfAbsence']=='NOT_CLAIMED; no recursive observer'
# Rehash every full retained body after the comparisons, independently of producer Boolean verdicts.
for m in list(READS):
    b=read(m['path'],m)
out={'schema':'pinkha-root-complete-original-shared18-failure-terminal-disposition/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewer':'agent-47d24eb4e77347f6a89ad79ed46edd17','conversation':'conv-255b921ab603498188a57fe1ea49dfdb','source':r['source'],'nativeJob':'job_7a4b223f4a57','readerJob':'job_435aa4ee4440','originalOuterExit':1,'originalSwiftExit':0,'originalNativeAcceptance':False,'originalStrictCounts':{k:len(v) for k,v in found.items()},'originalSuite18ZeroFailuresOccurrences':2,'originalAppGrammarExits':[x['exitCode'] for x in grammar],'selectedOriginalFiles':25,'selectedOriginalBytes':3669197,'fullRawEnvelope':{'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()},'allPhysicalAndWireBytesExactlyEqual':True,'sourceBeforeAfter':302,'contractsBeforeAfter':6,'coldOriginalCopyBindings':299,'unchangedDependencyBindings':417,'unchangedHistoricalPointers':16,'originalPriorRootSourceCustody':{'bytes':11677,'sha256':'facf006bbb3457f47b318fd861c24903e8774af647092428d440dd7a8f242999'},'completeOriginalChildrenClosed':31,'controllerAndChildrenAbsent':32,'locksFree':3,'originalGCPNativeClosureCount':3,'originalGCPReaderClosureCount':3,'remoteReaderSelfAbsence':'NOT_CLAIMED; original transport exit0 only; no recursive observer','resourceHighWaterAndOriginalCacheClockSemantics':computed,'reviewerDiagnosticRetained':'First reviewer assumed each JSONL row was a new disk scan and conflated entry time with post-scan time. Full original cold_budget confirms cached observations; corrected checker preserves original native failure, every sample ceiling, and complete inputs. No product, controller, fixture or original gate edited.','fullPhaseBinaryPrivateCacheArchiveCustody':'NOT_CLAIMED; selected original terminal/receipt/log/closure only','nativeAcceptanceCorrection':False,'parserReconciliation':'Separate original PDF source correction and independent peer pending; raw receipt/log/false and outer1 preserved','futureResourceDisposition':'Own completed native future may be retired by a separate positive Root role disposition; no physical deletion, lease rewrite, foreign release, fresh Native grant or replay by this proof','wholeProductAcceptance':False,'allSourceRawTransportBodiesReadOnly':True,'fullStableReads':len(READS),'completeRetainedInputBodies':READS[:len(READS)//2]}
rawout=(json.dumps(out,indent=2,sort_keys=True)+'\n').encode()
p=D/'root-complete-original-shared18-failure-terminal-disposition-r1.json'
with p.open('xb') as f:f.write(rawout)
print(json.dumps({'result':'QUALIFIED_ORIGINAL_FAILED_ACCEPTANCE_AND_CLOSED_NATIVE_PHASE','proof':meta(p,rawout),'fullStableReads':len(READS),'nativeAcceptanceUnchanged':False,'highWater':computed,'noMacInvocation':True}))
