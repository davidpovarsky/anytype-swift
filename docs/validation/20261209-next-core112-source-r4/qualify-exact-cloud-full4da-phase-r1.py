import json,pathlib,hashlib,datetime,resource
D=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a/native-capacity-evidence-r3')
O=D/'exact-cloud-full4da-closed-phase-disposition-r1'
O.mkdir(exist_ok=True)
base=pathlib.Path('/mnt/development/projects/gsd-lorvex-final-c301f032/lorvex-private-apple-suite-fixture-validation-c301f032/final4da-original-full-incremental-forecast-r2')
terminal=base/'execution-r2/actual-full-terminal-r2'
expected=[
(base/'final4da-original-full-apple-core-contract-r2.json',22483,'9ddb5a2ca274c6605be2c9bf7464b4aecd2abe029998aafb62aee1fdae8466ac'),
(base/'execution-r2/final4da-original-full-test-bindings-r2.json',17653,'1d0fed9b026e9e791135a0aef97406a42fba696759f8ad05f65e602bfd2503e4'),
(terminal/'complete-mirror-index-r2.json',2584,'6cca13e1128ea734a63d78e259fe21c68cf5aa7978bcca12bced3066b1fbedff'),
(terminal/'producer-result.json',94834,'c8d264913d95f2894afed5d542a10e78ec99ed8bef0fe24da4c74fa97e0da1cb'),
(terminal/'physical-closure-result.json',41853,'e4a3f2dbc900304d84811b61eed8b53e8c28c37f6c0a8b69a422a79bbe5bd0b2'),
(terminal/'original-full-case-summary.json',48239,'24abbd08de6e96f70030c064e4b7a1c9c2d2966771bc0f7b4231c491b651854c'),
(terminal/'028-original-full-apple-swiftpm-and-core.log',1407761,'cc794d4588f968cf124178e79817474837eadd71536d6856db3fa61d97d9e1db')]
bodies={}; inventory=[]
for path,n,h in expected:
 b=path.read_bytes()
 assert len(b)==n and hashlib.sha256(b).hexdigest()==h,(str(path),'whole-body mismatch')
 bodies[path.name]=b
 inventory.append({'path':str(path),'bytes':n,'sha256':h})
contract=json.loads(bodies[expected[0][0].name]); binding=json.loads(bodies[expected[1][0].name])
index=json.loads(bodies['complete-mirror-index-r2.json'])
p=json.loads(bodies['producer-result.json']); c=json.loads(bodies['physical-closure-result.json'])
summary=json.loads(bodies['original-full-case-summary.json']); log=bodies['028-original-full-apple-swiftpm-and-core.log'].decode()
source='4da800bb78d2ee55ea056bba15f910a34b4a9dee'
owner='agent-c4a76f68b06b4b41925203b8571c99aa'
assert p['owner']==binding['owner']==owner
assert p['sourceSHA']==c['sourceSHA']==binding['sourceSHA']==contract['sourceSHA']==index['source']==source
assert p['bindingsSHA256']==expected[1][2]
assert p['contractSHA256']==c['contractSHA256']==expected[0][2]
assert c['receiptSHA256']==expected[3][2]
assert c['producerControllerSHA256']==p['controllerSHA256']
assert p['phase']==c['phase']==binding['phase']=='test'
assert binding['commitmentMessageID']=='msg-a8ea09d833e94b49b1e5a59c8449409e'
assert contract['resourcePlan']['fullTestGiB']==binding['ownRemainingIncrementalGiB']==5.25
assert contract['resourcePlan']['estimateIsHardCap'] is False
assert p['measuredRemainingIncrement']['remainingIncrementalGiB']==5.25
assert len(index['files'])==4 and index['rawLogPendingTransfer'] is False
for item in index['files']:
 target=next(row for row in inventory if row['path']==item['path'])
 assert target['bytes']==item['bytes'] and target['sha256']==item['sha256']
assert c['receiptPath']==next(r['originalPath'] for r in index['files'] if r['name']=='producer-result.json')
assert p['originalCommand']==contract['originalCommand']==['/bin/bash','script/verify_swift.sh','--core']
assert len(p['commands'])==c['producerCommandCount']==53
primary=[v for v in p['commands'] if v['name']=='original-full-apple-swiftpm-and-core']
assert len(primary)==1
primary=primary[0]
assert primary['argv']==p['originalCommand']
assert primary['pid']==54808 and primary['exit']==1 and primary['elapsedSeconds']==330.157
assert primary['logSHA256']==expected[6][2] and primary['logBytes']==expected[6][1]
def natural_command(row,exit_code):
 assert row['exit']==exit_code and row['timedOut'] is False
 clean=row['ownedGroupCleanup']
 assert clean['pgid']==row['pid'] and row['pid']>0
 assert clean['groupClosed'] is True and clean['groupPresentBefore'] is False and clean['signals']==[]
 assert clean['leaderExitBefore']==clean['leaderExitAfter']==exit_code
for row in p['commands']:natural_command(row,1 if row['name']==primary['name'] else 0)
assert len(c['commands'])==19
for row in c['commands']:natural_command(row,0)
assert p['incompleteOwnedGroup'] is None and c['incompleteOwnedGroup'] is None
assert p['controllerPID']==54751
pidset={r['pid'] for r in p['commands']}
assert len(pidset)==53 and len(c['observations'])==2
for observation in c['observations']:
 assert observation['controllerPID']==p['controllerPID'] and observation['controllerAbsent'] is True
 assert observation['exactControllerArgvMatches']==[]
 assert len(observation['owned'])==len(pidset)
 assert {r['pid'] for r in observation['owned']}==pidset
 assert all(r['processAbsent'] is True and r['groupAbsent'] is True for r in observation['owned'])
assert c['allRecordedPIDsAndPGIDsAbsentTwice'] is True
assert c['allCommandGroupsNaturallyClosed'] is True and c['allLocksAvailable'] is True
assert len(p['locks'])==len(c['locks'])==6 and p['locks']==c['locks']
for receipt in [p,c]:
 assert len(receipt['locksReleased'])==6
 assert {r['path'] for r in receipt['locks']}==set(receipt['locksReleased'])
for root,label in [('ownedSource','ownedSource'),('ownedSDK','ownedSDK'),('currentScratch','currentScratch')]:
 assert p[root+'Before']==p[root+'After']==p[root+'Terminal']==c[label],root
for root in ['donorSource','donorSDK']:
 assert p[root+'Before']==p[root+'After']==c[root],root
assert p['sourceAuthority']==c['sourceAuthority']
assert p['historicalBefore']==p['historicalTerminal']==c['historicalCustodies']
assert p['f255CustodyTerminal']==c['f255GreenCustody']
assert p['priorLocaleCustodyBeforeTest']==p['priorLocaleCustodyAfterTest']==p['priorLocaleCustodyTerminal']==c['priorLocaleCustody']
assert p['currentStoragePins']==p['currentScratchBefore']['storagePins']
assert all(v['changed'] is False and v['beforeSHA256']==v['nativeOutputSHA256'] for v in p['nativeLockOutputs'].values())
assert p['ownedSourceBefore']['allGitBlobIDsExact'] is True and p['ownedSourceBefore']['records']==4158
assert all(v is True for v in p['targetInputs'].values())
assert p['result']==c['originalResult']=='FAILED_OR_INCOMPLETE'
assert p['originalScriptExit']==c['originalScriptExit']==1
assert c['result']=='READ_ONLY_PHYSICAL_CLOSURE_PASS'
assert c['state']=='MCP_WARM_PHASE_PHYSICALLY_CLOSED'
assert p['coreExecutionObserved'] is c['coreExecutionObserved'] is summary['coreExecutionObserved'] is False
assert index['originalFullResult']=='FAILED' and index['standaloneCore']=='NOT_REACHED'
assert p['coreScratchBeforeEmpty'] is True
assert p['productionMutation'] is c['productionMutation'] is p['sourceAdvanceByThisPhase'] is False
assert p['nativeUIAcceptanceClaim'] is False
assert p['fullOriginalEvidence']['bytes']==expected[5][1] and p['fullOriginalEvidence']['sha256']==expected[5][2]
assert summary['rawLogSHA256']==primary['logSHA256']
assert len(summary['actualSummaries'])==311 and all(x in log for x in summary['actualSummaries'])
assert len(summary['failureAndIssueLines'])==14 and all(x in log for x in summary['failureAndIssueLines'])
assert len([x for x in summary['failureAndIssueLines'] if ' recorded an issue ' in x])==6
assert summary['originalTenMidnightCasesStartedAndPassedOnce'] is True
assert len(summary['midnightAppleCases']['cases'])==10
for row in summary['midnightAppleCases']['cases'].values():
 assert len(row['startLines'])==len(row['passLines'])==1 and row['failureOrSkipLines']==[]
 assert all(line in log for field in ['startLines','passLines'] for line in row[field])
assert len(summary['coreChangelogCases']['cases'])==19
assert all(row['startLines']==row['passLines']==row['failureOrSkipLines']==[] for row in summary['coreChangelogCases']['cases'].values())
assert summary['originalNineteenCoreChangelogCasesStartedAndPassedOnce'] is False
assert summary['optionalSkippedCasesCountedAsPassed'] is summary['originalOptionalTestsWaived'] is False
assert summary['actualOptionalSkipCounts']==p['actualOptionalSkipCounts']==c['actualOptionalSkipCounts']=={'SwiftTesting':41,'XCTest':2}
assert summary['unexpectedSkipEvents']==[]
intake=D/'cloud-root950-qualification-inbox-1796788256.private.json'
ib=intake.read_bytes()
assert len(ib)==32296 and hashlib.sha256(ib).hexdigest()=='185c2d4992d36eff93ab6ed56557290a3b63514570abdf7a0feb5ef496121a76'
def messages(v):
 if isinstance(v,dict):
  if isinstance(v.get('id'),str) and v['id'].startswith('msg-'):yield v
  for vv in v.values():yield from messages(vv)
 elif isinstance(v,list):
  for vv in v:yield from messages(vv)
msgs=list(messages(json.loads(ib)))
release=next(v for v in msgs if v['id']=='msg-2ea14061b8ef4c7284a28ffcd08e7e27')
assert release['sender']==owner and release['principal']=='sentinelx'
assert expected[3][2] in release['body'] and expected[4][2] in release['body'] and expected[6][2] in release['body']
assert 'RELEASE only' in release['body'] and '5.25 GiB' in release['body']
later=[v for v in msgs if v['sender']==owner and v['created_at']>release['created_at']]
assert {v['id'] for v in later}=={'msg-8030f3d7d95b4e06a022be6ddd3fefcb','msg-44fcd3a7ce1f4b1193729634f88c12a4'}
for path,n,h in expected:
 b=path.read_bytes();assert len(b)==n and hashlib.sha256(b).hexdigest()==h
proof={
 'schema':'pinkha-exact-cloud-full4da-closed-phase-disposition-r1',
 'result':'QUALIFIED_FOR_ROOT_SCOPED_FORECAST_REPLACEMENT_ONLY',
 'reviewer':'agent-0db136745c644c7385a477fb533ca4a9',
 'conversation':'conv-255b921ab603498188a57fe1ea49dfdb',
 'observedUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'method':'Complete immutable archived GCP bodies read, parsed and SHA256 checked twice; all command rows, both physical observation sets, all indexed bodies, entire raw log, complete custody structures and exact phase authority cross-bound. No sampling or new host observation.',
 'originalFiles':inventory,
 'originalFileCount':len(inventory),'originalBytes':sum(r['bytes'] for r in inventory),
 'phase':{'owner':owner,'sourceSHA':source,'commitmentMessageID':binding['commitmentMessageID'],'releaseMessageID':release['id'],'producerJob':'job_e46995a65277','physicalJob':'job_3fa3152cf130','phase':'test','finishedUTC':p['finishedUTC'],'physicalFinishedUTC':c['finishedUTC'],'controllerPID':p['controllerPID'],'originalCommand':p['originalCommand']},
 'completeLifecycleChecks':{'producerCommandGroups':53,'producerNaturalZeroCommands':52,'producerNaturalNonzeroCommands':1,'primaryExit':1,'primaryElapsedSeconds':330.157,'primaryTimeout':False,'cleanupSignalsAcrossProducerAndObserver':[],'observerNaturalZeroGroups':19,'bothPhysicalObservationsCoverExactAll53ProducerPIDsAndPGIDs':True,'producerControllerAbsentInBoth':True,'locksReleasedAndAvailable':6,'ownedSourceSDKDonorScratchPinsAndAllRecordedHistoricalCustodiesExact':True,'all4158OwnedSourceRecordsExact':True},
 'testResultPreserved':{'originalResult':p['result'],'fullGate':'FAILED','standaloneCore':'NOT_REACHED','unexpectedAssertions':6,'affectedTests':5,'knownIssues':1,'midnightCasesPassed':10,'standaloneCoreNineteenCasesStarted':0,'originalOptionalSkipCounts':summary['actualOptionalSkipCounts'],'optionalSkipsCountedAsPass':False,'originalOptionalTestsWaived':False,'all311SummariesAnd14FailureLinesFoundInCompleteRawLog':True},
 'authorityIntake':{'path':str(intake),'bytes':len(ib),'sha256':hashlib.sha256(ib).hexdigest(),'privateOwnerRawNotForPublication':True,'laterDistinctCloudGCPOnlyMessageIDs':[v['id'] for v in later]},
 'permittedForecastDisposition':{'endedPhaseFutureDiskMiB':5376,'endedPhaseRootOnlyProvisionalRAMMiB':4096,'RAMWasOwnerIssuedReservation':False,'replacementRootMetadataPlanningDiskMiB':64,'replacementRootMetadataPlanningRAMMiB':256,'ownerWideRelease':False,'canonicalLeaseRecordsMutated':False,'retainedSourceCacheEvidenceOwnershipUnchanged':True,'allNewerDistinctCommitmentsMustBeCountedSeparately':True,'onlyNewUnboundProposalMayConsumeThisDisposition':True},
 'preservedPriorWork':{'originalLocalePhaseIsDistinct':True,'publishedNativeR4ControllerSHA256':'1361728325617b2815d317e7ccb04ebd91255b0b751255086c73d8fc14572244','publishedNativeR4Unchanged':True,'sourceR3GrantSHA256':'7cf9a92df2a24dd3ccfa536913d43caae54470eb22b3b2a116ab8fd85cd91f0d','sourceR3GrantConsumedNO_DISPATCHAndUnchanged':True},
 'limitations':['This qualification covers only the identified completed full Apple/Core phase; it is not owner-wide retirement or a test PASS.','Complete recorded known PID/group absence is preserved exactly; no new generalized descendant discovery was performed.','Root must independently read original proof and fresh actual/canonical commitments before any new source or Native grant.','All original OS, source, Native, process, memory, disk, lifecycle and acceptance guards remain unchanged.','No fresh Mac measurement or capacity admission has been made.'],
 'executionScope':{'GCPSourceOnly':True,'newMacCalls':0,'SwiftExecutions':0,'NativeExecutions':0,'grantsCreated':0,'bindingsCreated':0,'foreignWrites':0},
 'qualifierMaxRSSKiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
b=(json.dumps(proof,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
out=O/'EXACT_CLOUD_FULL4DA_PHASE_DISPOSITION_R1.json'
with out.open('xb') as f:f.write(b)
assert out.read_bytes()==b
print(json.dumps({'path':str(out),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'result':proof['result'],'wholeOriginalFiles':len(inventory),'wholeOriginalBytes':proof['originalBytes'],'maxRSSKiB':proof['qualifierMaxRSSKiB']}))
