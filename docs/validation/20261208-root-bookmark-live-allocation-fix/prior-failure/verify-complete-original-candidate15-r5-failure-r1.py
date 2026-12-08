import pathlib,json,hashlib,base64,re,datetime,ast
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
N=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing'
I=N/'candidate/actual-outcome-intake-r5';P=I/'complete-raw-read-r5'
D=B/'root-bookmark-r5-candidate-failure-independent-review-r1'
D.mkdir(exist_ok=True)
reads=[]
def read(p):
 p=pathlib.Path(p);assert str(p).startswith(str(B)+'/')
 a=p.stat();b=p.read_bytes();z=p.stat()
 assert (a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns),(str(p),'changed')
 reads.append({'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
 return b
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def meta(b,x):
 assert len(b)==x['bytes'] and sha(b)==x['sha256'],x.get('path')
 if x.get('gitBlobSHA'):assert blob(b)==x['gitBlobSHA']
def j(p):return json.loads(read(p))
proofraw=read(P/'complete-private-original35-body-and-native-diagnosis-candidate-r5.json')
assert sha(proofraw)=='aec03b59c9080d38593e69dd3454c7abb5967f43f570dbcd47c999e367bd741e'
proof=json.loads(proofraw)
wirebytes=read(P/'actual-failure-mac1-r2.json')
assert wirebytes==read(P/'actual-failure-mac1-r2.stdout')
assert sha(wirebytes)=='e65e2238895356b9eede14cb7f05b3905af9929190c2087ee19ae9ab306c1720'
wire=json.loads(wirebytes)
assert len(wire['files'])==len(proof['original35Bodies'])==35
original={x['path']:x for x in wire['files']};decoded={};byname={}
for x in proof['original35Bodies']:
 o=x['original'];r=original[o['path']]
 b=base64.b64decode(r['base64'],validate=True);meta(b,r);meta(b,x['decodedPrivate'])
 assert b==read(x['decodedPrivate']['path'])
 for k in ['bytes','sha256','uid','gid','mode','mtime_ns']:assert r[k]==o[k],(o['path'],k)
 name=pathlib.Path(o['path']).name
 assert name not in byname
 byname[name]=b;decoded[o['path']]=b
assert sum(map(len,decoded.values()))==wire['totalRawBytes']==7743281
assert wire['childrenSpawned']==wire['nativeInvocations']==0 and wire['signalsSent'] is False
native=json.loads(byname['receipt.json']);spec=json.loads(byname['executed-spec.json'])
manifest=json.loads(byname['complete-manifest.json']);supervisor=json.loads(byname['bookmark-candidate-r5-20261208-supervisor.json'])
cases=json.loads(byname['actual-cases.json']);seal=json.loads(byname['seal-readback.json'])
before=json.loads(byname['source-before.json']);final=json.loads(byname['source-after-final.json'])
assert before==final==native['sourceBefore']==native['sourceAfter']
assert native['sourceInputBytes']==spec['sourceBytes']==80840
assert native['sourceInputCount']==spec['wholeComponentFiles']==5
assert before['externalPackageDependencies']==0 and before['productAdaptations']==[]
assert native['packageSupportBefore']=={}
assert native['originalRouteBefore']==native['originalRouteAfter']
assert native['originalRouteBefore']['originalCommit']=='aa2bc66d85e79b7467a5328740879a7f48dd1138'
assert native['originalRouteBefore']['oldPhysicalWorkspaceReadOrWritten'] is False
sources=[]
for row in proof['originalFiveSourceBindings']:
 b=read(row['source']['path']);meta(b,row['source']);path=row['componentPath']
 x=before['files'][path];m=manifest['trees']['original-component'][path]
 assert len(b)==x['bytes']==m['size'] and sha(b)==x['sha256']==m['sha256'] and blob(b)==x['gitBlob']
 sources.append({'path':path,'bytes':len(b),'sha256':sha(b),'gitBlobSHA':blob(b)})
assert len(sources)==5 and sum(x['bytes'] for x in sources)==80840
fixture=read(next(x['source']['path'] for x in proof['originalFiveSourceBindings'] if x['componentPath'].endswith('PinkhaRevisionBookmarksTests.swift')))
assert sha(fixture)=='e0534d54b4df839cbbdaa00e79d7b2c1f3e1387cc58f9c5dcca07a8f960f4f2f'
expected=re.findall(r'\bfunc\s+(test[A-Za-z0-9_]+)\s*\(',fixture.decode())
assert len(expected)==len(set(expected))==15
assert byname['original-native15.stdout']==b''
events=re.findall(r"^Test Case '-\[PinkhaKitTests\.PinkhaRevisionBookmarksTests (test[A-Za-z0-9_]+)\]' (started|passed|failed|skipped)(?:[ .])",byname['original-native15.stdout'].decode(),re.M)
assert events==[]
assert set(cases['methods'])==set(expected)
for name in expected:
 for kind in ['started','passed','failed','skipped']:assert cases['methods'][name][kind]==0,(name,kind)
assert cases==native['actualCases']==manifest['actualCases']==supervisor['nativeResult']['actualCases']
assert native['tests_run']==0 and native['nativeExit']==-15
assert native['exit']==supervisor['exitCode']==1
assert native['nativeAcceptance'] is False and cases['nativeAcceptance'] is False
assert native['error']['type']=='FileNotFoundError'
trace=native['traceback']
assert 'observe_budget("owned-command-"+label)' in trace
assert 'disk=allocated_owned_bytes()' in trace
assert 'st=p.lstat(); key=(st.st_dev,st.st_ino)' in trace
assert 'component/.build/out/v5/records/OF/AEDataModel.h-2C9CA4B5YROOF-temp-53051fba' in native['error']['message']
stderr=byname['original-native15.stderr'].decode()
assert stderr==proof['nativeStderrComplete'] and '65' in stderr and '88' in stderr
assert len(byname['receipt.json'])==supervisor['innerReceipt']['bytes']==2820701
assert sha(byname['receipt.json'])==supervisor['innerReceipt']['sha256']
assert supervisor['wrapperKernelMaxRSSBytes']==24231936
assert supervisor['resourceBudget']['memoryBytes']==25165824
assert supervisor['wrapperKernelMaxRSSBytes']<=supervisor['resourceBudget']['memoryBytes']
assert 'wrapperMemoryBudgetExceeded' not in supervisor
assert supervisor['controller_sha256']==native['controllerSHA256']==spec['controllerSHA256']=='b55291a793ce3b60de1307eea8b7ed07d45b8eeca1691009624f2ce623fbf36c'
assert supervisor['supervisor_sha256']=='f4205d70a544feea10d38c3c7693ca7ad26f0933b0a12237982b2183628c9991'
assert sha(byname['executed-spec.json'])==native['specSHA256']==supervisor['source_spec_sha256']
assert spec['currentRoleAuthority']['sha256']=='7ac5cdf33873fc5f2f21ccbbbac0063e93f3cdfb5232f5f3f9d6bf7914e287dd'
meta(read(spec['currentRoleAuthority']['path']),spec['currentRoleAuthority'])
grantbytes=read(N/'root-one-original-bookmark15-candidate-r5-native-grant-r1.json')
assert sha(grantbytes)=='e56eb235d3646db4eb41fbcfa4a6105ddc028e42f681ad6847a4761290649248'
grant=json.loads(grantbytes)
assert grant['authorized'] and grant['attempts']==1 and grant['candidateAuthorized']
assert grant['currentRole']['sha256']==spec['currentRoleAuthority']['sha256']
assert spec['timeoutsSeconds']=={'cleanup':120,'native':180,'work':900}
assert len(spec['inputs'])==23
for x in spec['inputs']:
 m=manifest['trees']['frozen-controls'][x['path']]
 assert m['size']==x['bytes'] and m['sha256']==x['sha256']
compared=[]
for name,b in byname.items():
 x=manifest['trees']['raw-evidence'].get(name)
 if x and x.get('type')=='file':
  assert x['size']==len(b) and x['sha256']==sha(b)
  compared.append(name)
assert set(compared)==set(proof['manifestRawEvidenceFullBodiesCompared']) and len(compared)==28
members=sum(len(t) for t in manifest['trees'].values())
filebytes=sum(v['size'] for t in manifest['trees'].values() for v in t.values() if v['type']=='file')
assert members==manifest['members']==2217 and filebytes==39797012457
assert native['completeCustody']==seal==proof['producerArchiveCustodyTuple']==proof['producerSealReadback']
assert seal['members']==members and seal['fileBytes']==filebytes
assert seal['manifestSHA256']==sha(byname['complete-manifest.json'])
assert seal['bytes']==198924226 and seal['sha256']=='7b1734f52014e8cbe4a7592d95810f437307d230b377587f720cfd006b146dec'
assert all(seal[k] is True for k in ['allMembersReadBack','allOwnedCommandGroupsClosed','liveTreesStable'])
for key in ['allActualChildrenClosed','custodyComplete','dependenciesStable','sourceStable','sourceAndDependencyProofComplete','originalRouteStable','innerChildrenClosed']:assert native[key] is True,key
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
gcpr=read(I/'complete-original-candidate15-gcp-outcome-r5.private.json')
assert sha(gcpr)=='4eb1aa9eb1878f243a8f64e1b276b7dcb3c780d44c43d3d95b6c9550f1f4fe14'
g=json.loads(gcpr);gcp={}
for x in g['originalGCPFiles']:
 b=base64.b64decode(x['base64'],validate=True);meta(b,x);assert b==read(x['path'])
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
transportbytes=read(proof['rawReaderTransport']['path']);meta(transportbytes,proof['rawReaderTransport'])
transport=json.loads(transportbytes)
rawssh=proof['rawReaderSSHClosure']
assert rawssh['verified'] and rawssh['reaped'] and rawssh['exitCode']==0
assert rawssh['pid']==rawssh['pgid']==3183938 and rawssh['pidState']==rawssh['groupState']=='ESRCH'
assert rawssh['stdout']['bytes']==len(wirebytes) and rawssh['stdout']['sha256']==sha(wirebytes)
assert len(proof['freshGCPRawReaderAndSSHAbsences'])==3
for x in proof['freshGCPRawReaderAndSSHAbsences']:
 assert x['historicalOwnershipNotReacquired'] and x['states']=={'group':'ESRCH','pid':'ESRCH'}
assert native['finalResourceObservations']['allocatedGrowthBytes']==279937024<=spec['nativeDiskBytes']
assert native['finalResourceObservations']['conservativeHighWaterSumBytes']==366264320<=spec['nativeMemoryBytes']
prior=read(B/'root-bookmark-r5-actual-independent-review-r1/root-complete-original-baseline-r5-independent-disposition-r1.json')
assert sha(prior)=='17d447b0e80a59b82077a154c1007d20fbf158beb83968ffa169f904d9f2adfc'
controller=read(N/'candidate/run_original_revision_bookmarks.py')
assert sha(controller)==spec['controllerSHA256']
nodes={n.name:n for n in ast.parse(controller.decode()).body if isinstance(n,ast.FunctionDef)}
lines=controller.decode().splitlines(keepends=True);node=nodes['allocated_owned_bytes']
function=''.join(lines[node.lineno-1:node.end_lineno]).encode()
assert len(function)==706 and sha(function)=='210396d3d487769aca0430c265f9efe2c5d7a554aa1757522b5d7442f0ec2f45'
assert 'st=p.lstat(); key=(st.st_dev,st.st_ino)' in function.decode() and 'except' not in function.decode()
result={'schema':'pinkha.root-independent-original-candidate15-failure-custody/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewer':'agent-47d24eb4e77347f6a89ad79ed46edd17','conversation':'conv-255b921ab603498188a57fe1ea49dfdb','verdict':'ORIGINAL_CANDIDATE_FAILURE_AND_COMPLETE_RETAINED_CUSTODY_QUALIFIED_PRODUCT_NOT_ACCEPTED','nativeJob':'job_d5d8f598d0ce','rawReaderJob':'job_94df71024a71','fullOriginalDecodedCount':35,'fullOriginalDecodedBytes':7743281,'fullWireBytes':len(wirebytes),'fullWireSHA256':sha(wirebytes),'originalGCPBodies':7,'allFiveSources':sources,'all23FrozenInputsExact':True,'manifestRawBodiesCompared':28,'original15FixtureMethodsRetained':expected,'nativeMethodsStarted':0,'nativeMethodsTerminal':0,'nativePass':0,'nativeFail':0,'nativeSkip':0,'nativeExit':-15,'supervisorExit':1,'outerExit':1,'candidateAccepted':False,'wholeProductAccepted':False,'exceptionSite':'original allocated_owned_bytes p.lstat on observed live .build index-record temporary path','exceptionCausalityBoundary':'Complete traceback proves exception site; the actor retiring the transient file was not separately observed. No broad filesystem exceptions authorized.','originalAllocationFunction':{'bytes':706,'sha256':sha(function)},'wholeSupervisorMemoryBytes':24231936,'wholeSupervisorMemoryMiB':23.109375,'wholeSupervisorLimitBytes':25165824,'wholeSupervisorMemoryGatePassed':True,'nativeAllocatedGrowthBytes':279937024,'nativeConservativeHighWaterSumBytes':366264320,'nativeMemoryMeasurementScope':native['budgetObservations']['caveat'],'originalInnerClosures':11,'originalMacClosures':13,'originalNativeSSHClosures':2,'originalRawSSHClosure':1,'originalRawGCPAbsences':3,'producerCompleteCustody':seal,'independentArchiveByteReread':False,'independentCurrentMacLiveTreeReread':False,'rawReaderMacSelfAbsenceIndependentlyObserved':False,'baseline17dUnchanged':True,'sourceAndDependencyAdaptations':0,'MacOperationsByThisReview':0,'newNativeInvocations':0,'newObservationFramework':False,'grantConsumed':'e56eb235d3646db4eb41fbcfa4a6105ddc028e42f681ad6847a4761290649248','newCandidateOrCore18NativeAuthorizedByThisProof':False,'resourceReleaseByThisProof':False,'physicalArtifactsAndUnknownOwnersRetained':True,'next':'Root may retire only the now-qualified own candidate future in a separate current-role disposition; no physical cleanup. Original narrow source correction has separate Engine handoff and no Native authority.','fullStableInputReads':reads,'publicSafety':'Own outcomes and hashes only; original foreign lease/raw native receipt bytes remain PRIVATE.'}
out=D/'root-complete-original-candidate15-r5-failure-disposition-r1.json'
data=(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
with out.open('xb') as f:f.write(data)
print(json.dumps({'path':str(out),'bytes':len(data),'sha256':sha(data),'verdict':result['verdict'],'fullStableReads':len(reads),'wholeSupervisorMiB':23.109375,'nativeTests':0,'MacOperations':0}))
