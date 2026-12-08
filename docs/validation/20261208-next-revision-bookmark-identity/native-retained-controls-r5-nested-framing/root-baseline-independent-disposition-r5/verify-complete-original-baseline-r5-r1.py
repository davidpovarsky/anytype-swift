import pathlib,json,hashlib,base64,re,datetime
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
N=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-nested-framing'
P=N/'baseline/actual-outcome-intake-r5/complete-raw-read-r5'
D=B/'root-bookmark-r5-actual-independent-review-r1'
D.mkdir(exist_ok=True)
read_rows=[]
def read(p):
 p=pathlib.Path(p);a=p.stat();b=p.read_bytes();z=p.stat()
 assert (a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns),(str(p),'changed')
 read_rows.append({'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
 return b
def digest(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def checkmeta(b,x):
 assert len(b)==x['bytes']
 assert digest(b)==x['sha256']
 if x.get('gitBlobSHA'):assert blob(b)==x['gitBlobSHA']
def getjson(p):return json.loads(read(p))
proofraw=read(P/'complete-private-original36-body-and-native-diagnosis-r1.json')
assert digest(proofraw)=='9236e5340cc033294bcc2c69318d2512bbacdcca224def89ccbfa0f08c923b3e'
proof=json.loads(proofraw)
wirebytes=read(P/'actual-failure-mac1-r2.json')
assert wirebytes==read(P/'actual-failure-mac1-r2.stdout')
assert digest(wirebytes)=='a8d3b6615083952af100a6dc0c652f9e8ef7cf2589302e4843e8a8cd6a0da770'
wire=json.loads(wirebytes)
assert len(wire['files'])==len(proof['original36Bodies'])==36
orig={x['path']:x for x in wire['files']}
decoded={};byname={};verified=[]
for x in proof['original36Bodies']:
 o=x['original'];r=orig[o['path']]
 b=base64.b64decode(r['base64'],validate=True);checkmeta(b,r);checkmeta(b,x['decodedPrivate'])
 assert b==read(x['decodedPrivate']['path'])
 for k in ['bytes','sha256','uid','gid','mode','mtime_ns']:assert r[k]==o[k],(o['path'],k)
 assert pathlib.Path(o['path']).name not in byname
 byname[pathlib.Path(o['path']).name]=b;decoded[o['path']]=b
 verified.append({'bytes':len(b),'sha256':digest(b),'originalBasename':pathlib.Path(o['path']).name})
assert sum(len(b) for b in decoded.values())==wire['totalRawBytes']==8064607
assert wire['childrenSpawned']==wire['nativeInvocations']==0 and wire['signalsSent'] is False
native=json.loads(byname['receipt.json']);spec=json.loads(byname['executed-spec.json']);manifest=json.loads(byname['complete-manifest.json'])
supervisor=json.loads(byname['bookmark-baseline-r5-20261208-supervisor.json'])
cases=json.loads(byname['actual-cases.json']);seal=json.loads(byname['seal-readback.json'])
before=json.loads(byname['source-before.json']);after=json.loads(byname['source-after.json']);final=json.loads(byname['source-after-final.json'])
assert before==after==final==native['sourceBefore']==native['sourceAfter']
assert native['sourceInputBytes']==spec['sourceBytes']==80725
assert native['sourceInputCount']==spec['wholeComponentFiles']==5
assert before['externalPackageDependencies']==0 and before['productAdaptations']==[]
assert native['packageSupportBefore']==native['packageSupportAfter']=={}
assert native['originalRouteBefore']==native['originalRouteAfter']
assert native['originalRouteBefore']['originalCommit']=='aa2bc66d85e79b7467a5328740879a7f48dd1138'
assert native['originalRouteBefore']['oldPhysicalWorkspaceReadOrWritten'] is False
source=[]
for r in proof['originalFiveSourceBindings']:
 b=read(r['source']['path']);checkmeta(b,r['source']);p=r['componentPath'];x=before['files'][p];m=manifest['trees']['original-component'][p]
 assert len(b)==x['bytes']==m['size'] and digest(b)==x['sha256']==m['sha256'] and blob(b)==x['gitBlob']
 source.append({'path':p,'bytes':len(b),'sha256':digest(b),'gitBlobSHA':blob(b)})
assert len(source)==5 and sum(x['bytes'] for x in source)==80725
fixture=read(next(x['source']['path'] for x in proof['originalFiveSourceBindings'] if x['componentPath'].endswith('PinkhaRevisionBookmarksTests.swift'))).decode()
expected=re.findall(r'\bfunc\s+(test[A-Za-z0-9_]+)\s*\(',fixture)
assert len(expected)==len(set(expected))==15
log=byname['original-native15.stdout'].decode()
events=re.findall(r"^Test Case '-\[PinkhaKitTests\.PinkhaRevisionBookmarksTests (test[A-Za-z0-9_]+)\]' (started|passed|failed|skipped)(?:[ .])",log,re.M)
assert len(events)==30
observed={name:{kind:sum(1 for a,b in events if a==name and b==kind) for kind in ['started','passed','failed','skipped']} for name in expected}
assert set(a for a,b in events)==set(expected)
for name,x in observed.items():
 assert x['started']==1 and x['passed']+x['failed']+x['skipped']==1
 for k,z in x.items():assert cases['methods'][name][k]==z,(name,k)
counts={k:sum(x[k] for x in observed.values()) for k in ['started','passed','failed','skipped']}
counts['terminal']=counts['passed']+counts['failed']+counts['skipped']
assert counts=={'started':15,'passed':13,'failed':2,'skipped':0,'terminal':15}
failnames={k for k,v in observed.items() if v['failed']}
assert failnames=={'testMergeRejectsEmptyBookmarkIDBeforeFirstMetadataWrite','testMergeRejectsEmptyBookmarkIDWithoutChangingRecoveryBytes'}
failurelines=[l for l in log.splitlines() if ': error:' in l]
assert len(failurelines)==8
assert sum('XCTAssert' in l for l in failurelines)==4
assert sum('caught error: "unsupportedMetadata"' in l for l in failurelines)==2
assert sum(': failed - ' in l for l in failurelines)==2
assert len(re.findall(r'Executed 15 tests, with 8 failures \(2 unexpected\)',log))==3
assert cases==native['actualCases']==manifest['actualCases']==supervisor['nativeResult']['actualCases']
assert native['nativeExit']==native['exit']==supervisor['exitCode']==1
assert native['nativeAcceptance'] is False and cases['nativeAcceptance'] is False
assert digest(byname['receipt.json'])==supervisor['innerReceipt']['sha256']
assert supervisor['innerReceipt']['bytes']==len(byname['receipt.json'])
assert supervisor['wrapperKernelMaxRSSBytes']==23855104
assert supervisor['resourceBudget']['memoryBytes']==25165824
assert supervisor['wrapperKernelMaxRSSBytes']<=supervisor['resourceBudget']['memoryBytes']
assert 'wrapperMemoryBudgetExceeded' not in supervisor
assert supervisor['controller_sha256']==native['controllerSHA256']==spec['controllerSHA256']=='33ad1117a772ad92bb2a53213069543626a25590f76b0a3f45c7e89763f23213'
assert supervisor['supervisor_sha256']=='bc83022e601bbff3f82ec2cdef57105c35093b47dbdd3ca1894688045519c2ca'
assert digest(byname['executed-spec.json'])==native['specSHA256']==supervisor['source_spec_sha256']=='129a8c5569cc2ffe352db1ca44ef1ba47633470062647ce8aaaf8998b374b6b5'
assert spec['currentRoleAuthority']['sha256']=='cdef7288b91719412158b7a82a121d7dad5cd7409ac7efb46d6d1097fa1b0ccc'
checkmeta(read(spec['currentRoleAuthority']['path']),spec['currentRoleAuthority'])
grantbytes=read(N/'root-one-original-bookmark15-r5-native-grant-r1.json')
assert digest(grantbytes)=='3cddee31069d669d5baf2c099aa7d747b5a3444ab7645e3aea4357ef968914b4'
grant=json.loads(grantbytes)
assert grant['attempts']==1 and grant['candidateAuthorized'] is False
assert grant['currentRole']['sha256']==spec['currentRoleAuthority']['sha256']
assert spec['timeoutsSeconds']=={'cleanup':120,'native':180,'work':900}
for x in spec['inputs']:
 m=manifest['trees']['frozen-controls'][x['path']]
 assert m['size']==x['bytes'] and m['sha256']==x['sha256']
assert len(spec['inputs'])==23
compared=[]
for name,b in byname.items():
 x=manifest['trees']['raw-evidence'].get(name)
 if x and x.get('type')=='file':
  assert x['size']==len(b) and x['sha256']==digest(b)
  compared.append(name)
assert set(compared)==set(proof['manifestRawEvidenceFullBodiesCompared']) and len(compared)==29
members=sum(len(t) for t in manifest['trees'].values())
filebytes=sum(v['size'] for t in manifest['trees'].values() for v in t.values() if v['type']=='file')
assert members==manifest['members']==3387 and filebytes==120623831
assert native['completeCustody']==seal==proof['producerArchiveCustodyTuple']==proof['producerSealReadback']
assert seal['members']==members and seal['fileBytes']==filebytes
assert seal['manifestSHA256']==digest(byname['complete-manifest.json'])
assert seal['bytes']==48790089 and seal['sha256']=='bb08512c91bd67f685ae4c9cf3bf05bf371e6595645f454a10fe421b3bffedb1'
assert all(seal[k] is True for k in ['allMembersReadBack','allOwnedCommandGroupsClosed','liveTreesStable'])
for key in ['allActualChildrenClosed','custodyComplete','dependenciesStable','sourceStable','sourceAndDependencyProofComplete','originalRouteStable','innerChildrenClosed']:
 assert native[key] is True,key
assert native['closure_pending'] is False
assert len(native['actualChildClosure'])==len(native['commands'])==11
def closed(x):
 for k in ['closureVerified','parentReaped','pidAbsent','groupAbsent','signalAuthorityRetired']:assert x[k] is True,(k,x.get('label'))
for x in native['actualChildClosure']:closed(x)
closed(supervisor['controllerClosure'])
assert supervisor['allOriginalProcessesClosed'] and not supervisor['controllerForceKilled'] and not supervisor['nonzeroGroupSignals']
for name,b in byname.items():
 if name.startswith('pinkha-next-revision-bookmark-255b921a-'):
  lease=json.loads(b);assert lease['state']=='finished' and lease['closure_pending'] is False and lease['closure_state']=='verified'
g=getjson(P/'complete-public-and-original7-gcp-intake.private.json')
gcp={}
for x in g['completeGCPActualBodies']:
 b=base64.b64decode(x['base64'],validate=True);checkmeta(b,x);assert b==read(x['path'])
 gcp[pathlib.Path(x['path']).name]=b
assert len(gcp)==7
outer=json.loads(gcp['receipt.json']);remote=json.loads(gcp['actual-remote-closure.stdout'])
assert outer['exitCode']==outer['rawSSHExit']==outer['supervisorExit']==1
assert outer['allLocalProcessesClosed'] and outer['allRemoteProcessesClosed']
assert outer['closure_pending'] is False and outer['automaticRetry'] is False
assert outer['nativeTestsByGCP']==0 and outer['remoteSignalsFromReceiptIDs'] is False
assert len(outer['commands'])==len(outer['localClosure'])==2
for x in outer['localClosure']:closed(x)
assert remote['allOriginalProcessesClosed'] and remote['signalsSent'] is False
assert len(remote['processes'])==13
for x in remote['processes']:assert x['pidAbsent'] and x['groupAbsent'] and x['signalsSent'] is False
assert len(g['freshOriginalGCPOwnerClosures'])==3
for x in g['freshOriginalGCPOwnerClosures']:assert x['ownershipReacquired'] is False
assert native['finalResourceObservations']['conservativeHighWaterSumBytes']==465354752
assert native['finalResourceObservations']['conservativeHighWaterSumBytes']<=spec['nativeMemoryBytes']
assert native['finalResourceObservations']['allocatedGrowthBytes']==178561024<=spec['nativeDiskBytes']
result={'schema':'pinkha.root-independent-complete-bookmark-r5-baseline-disposition/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewer':'agent-47d24eb4e77347f6a89ad79ed46edd17','conversation':'conv-255b921ab603498188a57fe1ea49dfdb','verdict':'COMPLETE_ORIGINAL_BASELINE_REPRODUCES_TWO_PRODUCT_DEFECTS_WHOLE_SUPERVISOR_MEMORY_PASS','nativeJob':'job_98eef754b990','rawReaderJob':'job_b89c887e71cb','fullWireBytes':len(wirebytes),'fullWireSHA256':digest(wirebytes),'decodedBodies':len(verified),'decodedBytes':sum(x['bytes'] for x in verified),'originalGCPBodies':7,'originalSourceBindings':source,'all23FrozenInputsManifestExact':True,'rawManifestBodiesCompared':29,'counts':counts,'failureMethods':sorted(failnames),'failureEvents':8,'unexpectedReopenFailures':2,'all15FixtureBodiesAndNativeEventsExact':True,'wholeSupervisorPeakBytes':23855104,'wholeSupervisorLimitBytes':25165824,'wholeSupervisorMiB':22.75,'nativeAllocatedGrowthBytes':178561024,'nativeConservativeHighWaterSumBytes':465354752,'nativeMemoryMeasurementScope':native['budgetObservations']['caveat'],'originalNativeExit':1,'originalSupervisorExit':1,'originalGCPExit':1,'nativeAcceptance':False,'wholeProductAcceptance':False,'candidateNativeAuthorized':False,'candidateInvocationsByThisReview':0,'MacOperationsByThisReview':0,'originalInnerClosures':11,'originalMacClosures':13,'originalSSHClosures':2,'producerCompleteCustody':seal,'independentArchiveByteReread':False,'independentCurrentMacLiveTreeReread':False,'rawReaderMacSelfAbsenceIndependentlyObserved':False,'custodyBoundary':'The complete original producer archive/member/live-tree reread receipt and full manifest are verified against retained full raw bodies; no new Mac archive or live-tree reread is represented. Raw reader spawned no child; its original transport closure is retained. No new observation or signal authority is acquired.','physicalArtifactsAndUnknownOwnersRetained':True,'finiteFutureReleaseByThisProof':False,'baselineSecondInvalidAdditionOrder':'NOT_REACHED after original uncaught reopen error; unchanged candidate fixture must exercise both orders','candidateContinuation':'Prepare the existing original fb46c3e00019fd2f12e93a264f46d4a9c0b4bcb4 source using the same original R5 controls and unchanged15 fixtures after current ownership check; a separate concrete candidate Native grant is still required.','fullStableInputReads':read_rows,'sourceAndDependencyAdaptations':0,'publicSafety':'Own original outcomes and hash/path references only; no raw foreign leases or raw native receipts included.'}
out=D/'root-complete-original-baseline-r5-independent-disposition-r1.json'
b=(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
with out.open('xb') as f:f.write(b)
print(json.dumps({'path':str(out),'bytes':len(b),'sha256':digest(b),'verdict':result['verdict'],'counts':counts,'wholeSupervisorMiB':22.75,'stableFullInputs':len(read_rows)},ensure_ascii=False))
