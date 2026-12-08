from pathlib import Path
import json,hashlib,ast,base64,os,stat,datetime,sys,re
def sha(b):return hashlib.sha256(b).hexdigest()

def read(p):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();z=p.lstat();assert(a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mode,z.st_uid,z.st_gid,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 return b

def row(p,b=None):
 p=Path(p);b=read(p) if b is None else b;return {'path':str(p),'bytes':len(b),'sha256':sha(b),'gitBlobSHA':hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()}

def write(p,b):
 p=Path(p)
 with p.open('xb') as f:f.write(b)
 assert read(p)==b
 return row(p,b)

def funcs(t):
 l=t.splitlines(keepends=True)
 return {n.name:''.join(l[n.lineno-1:n.end_lineno]) for n in ast.parse(t).body if isinstance(n,ast.FunctionDef)}

def deriv(src,dst,ops):
 old=read(src).decode();new=old;steps=[]
 for a,b,count in ops:
  assert new.count(a)==count,(str(src),a[:100],new.count(a),count)
  before=sha(new.encode());positions=[];cursor=0
  while True:
   at=new.find(a,cursor)
   if at<0:break
   positions.append(at);cursor=at+len(a)
  edits=[{'beforeOffset':at,'afterOffset':at+i*(len(b)-len(a)),'old':a,'new':b} for i,at in enumerate(positions)]
  new=new.replace(a,b)
  steps.append({'old':a,'new':b,'count':count,'edits':edits,'beforeSHA256':before,'afterSHA256':sha(new.encode())})
 back=new
 for op in reversed(steps):
  assert sha(back.encode())==op['afterSHA256']
  for e in reversed(op['edits']):
   at=e['afterOffset'];assert back[at:at+len(e['new'])]==e['new']
   back=back[:at]+e['old']+back[at+len(e['new']):]
  assert sha(back.encode())==op['beforeSHA256']
 assert back==old
 plans[Path(dst)]=new.encode();chains.append({'original':row(src),'output':row(dst,new.encode()),'operations':steps,'wholeInverseExact':True})
 return new

B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
N=B/'root-bookmark-candidate-r6-live-allocation-integration-r1'
X=B/'engine-bookmark-candidate-r6-runtime-binding-r1/execution-bound-r1'
P=X/'actual-outcome-intake-r6/complete-raw-read-r6';D=P/'decoded-private-originals-r1'
author=write(P/'qualify-original-private36-candidate15-r6.py',Path(__file__).read_bytes())
index=json.loads(read(P/'complete-private-original-bodies-r6.json'))
wirePath=P/'actual-failure-mac1-r2.json';wire=read(wirePath)
assert len(wire)==11058212 and sha(wire)=='a76f3703e4a319ddf934a6d87d609e2b6359baf610476f48b4389b2ff810ff97'
assert read(P/'actual-failure-mac1-r2.stdout')==wire
raw=json.loads(wire);assert len(raw['files'])==36 and raw['totalRawBytes']==8279064 and raw['nativeInvocations']==0 and raw['childrenSpawned']==0
files={};rows=index['rows']
for i,x in enumerate(raw['files']):
 v=base64.b64decode(x['base64'],validate=True);assert len(v)==x['bytes'] and sha(v)==x['sha256'] and x['path'] not in files
 a=rows[i];assert a['original']=={k:w for k,w in x.items() if k!='base64'}
 assert read(a['decodedPrivate']['path'])==v and row(a['decodedPrivate']['path'])['sha256']==a['decodedPrivate']['sha256']
 files[x['path']]=v
assert sum(len(b) for b in files.values())==8279064
C='/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/candidate-r6';Q=C+'/evidence/bookmark-candidate-r6-20261208/'
nr=json.loads(files[Q+'receipt.json']);sr=json.loads(files[C+'/bookmark-candidate-r6-20261208-supervisor.json'])
manifest=json.loads(files[Q+'complete-manifest.json']);seal=json.loads(files[Q+'seal-readback.json']);cases=json.loads(files[Q+'actual-cases.json'])
assert sha(files[Q+'receipt.json'])=='44e64eec265ffb9eba1405b8faedca3202859cc144eab336160b82b859d921c8'
assert sha(files[C+'/bookmark-candidate-r6-20261208-supervisor.json'])=='6444c2231f1390e0f8e6c41b1ebb2eacf1bfccd2a2f52661ad90d63cae0673d5'
assert sha(files[Q+'complete-manifest.json'])=='1a188898ea9d2c42e804b103c4379f814a2d8fb91e28f37ed421735dbaaa28c2'
assert cases==nr['actualCases']==manifest['actualCases']==sr['nativeResult']['actualCases']
assert (cases['started'],cases['terminal'],cases['passed'],cases['failed'],cases['skipped'])==(15,15,15,0,0)
assert cases['complete15'] and cases['nativeAcceptance'] and cases['rawNativeExit']==0 and not cases['wholeAppAcceptance']
stdout=files[Q+'original-native15.stdout'].decode();stderr=files[Q+'original-native15.stderr'].decode()
assert cases['assertionFailures']==[] and cases['unexpectedMethodEvents']==[]
assert ': error: -[PinkhaKitTests.PinkhaRevisionBookmarksTests ' not in stdout
events={}
for method,which in re.findall(r"Test Case '-\[PinkhaKitTests\.PinkhaRevisionBookmarksTests (test[^\]]+)\]' (started|passed|failed|skipped)",stdout):
 events.setdefault(method,{'started':0,'passed':0,'failed':0,'skipped':0})[which]+=1
assert len(events)==len(cases['methods'])==len(cases['expected'])==15
assert set(events)==set(cases['expected'])
assert all(v=={'started':1,'passed':1,'failed':0,'skipped':0} for v in events.values())
for k,e in events.items():assert e=={x:cases['methods'][k][x] for x in e}
assert all(line in stdout for v in cases['methods'].values() for line in v['events'])
assert len(cases['summaries'])==3 and all(x in stdout and 'Executed 15 tests, with 0 failures' in x for x in cases['summaries'])
assert 'Build complete!' in stderr and nr['nativeDispatched'] is True
assert nr['nativeExit']==nr['exit']==sr['exitCode']==0
assert nr['sourceBefore']==nr['sourceAfter']
assert files[Q+'source-before.json']==files[Q+'source-after.json']==files[Q+'source-after-final.json']
source=json.loads(files[Q+'source-before.json']);assert source==nr['sourceBefore'] and source['fileCount']==5 and source['sourceBytes']==82759
assert nr['sourceInputCount']==5 and nr['sourceInputBytes']==82759 and nr['fixtureMethods']==15
sourceBindings=[]
for rel,x in source['files'].items():
 if x['type']!='file':continue
 p=N/'candidate/inputs/original-blobs'/x['gitBlob'];b=read(p)
 assert len(b)==x['bytes'] and sha(b)==x['sha256']
 assert manifest['trees']['original-component'][rel]['sha256']==x['sha256'] and manifest['trees']['original-component'][rel]['size']==x['bytes']
 sourceBindings.append({'componentPath':rel,'source':row(p,b),'beforeAfterAndManifestExact':True})
assert len(sourceBindings)==5
fixture=next(x for x in sourceBindings if x['componentPath'].endswith('PinkhaRevisionBookmarksTests.swift'))
fixtureBody=read(fixture['source']['path']).decode()
assert set(re.findall(r'\bfunc (test\w+)\s*\(',fixtureBody))==set(cases['expected'])
assert fixture['source']['sha256']=='e0534d54b4df839cbbdaa00e79d7b2c1f3e1387cc58f9c5dcca07a8f960f4f2f'
assert read(X/'native-spec.json')==files[Q+'executed-spec.json']
assert read(X/'root-allocation.json')==files[Q+'root-allocation.json']
assert nr['packageSupportBefore']==nr['packageSupportAfter']=={} and nr['originalRouteBefore']==nr['originalRouteAfter']
for flag in ('sourceStable','dependenciesStable','originalRouteStable','sourceAndDependencyProofComplete','custodyComplete','allActualChildrenClosed','innerChildrenClosed','nativeAcceptance','cacheReuseSafe'):assert nr[flag] is True
assert nr['closure_pending'] is False and nr['futureCandidateAuthorized'] is nr['pendingCandidateAuthorized'] is False
assert sr['wrapperKernelMaxRSSBytes']==24739840 and 'wrapperMemoryBudgetExceeded' not in sr and 24739840<=24*1024**2
assert sr['resourceBudget']['memoryBytes']==24*1024**2 and not sr['controllerForceKilled'] and not sr['launchIdentityUnknown']
nodes=sum(len(x) for x in manifest['trees'].values());dataBytes=sum(x['size'] for t in manifest['trees'].values() for x in t.values() if x['type']=='file')
assert nodes==manifest['members']==nr['completeCustody']['members']==3387
assert dataBytes==nr['completeCustody']['fileBytes']==120781906
assert nr['completeCustody']['sha256']=='e9f7c4e1e3e4307ad12370ea8154954357383c856465a7f7703105cfc968e041' and nr['completeCustody']['bytes']==48804458
assert nr['completeCustody']['manifestSHA256']==sha(files[Q+'complete-manifest.json'])
assert seal==nr['completeCustody'] and seal['allMembersReadBack'] and seal['allOwnedCommandGroupsClosed'] and seal['liveTreesStable']
rawMatches=[]
for rel,x in manifest['trees']['raw-evidence'].items():
 if x['type']=='file' and Q+rel in files:
  b=files[Q+rel];assert len(b)==x['size'] and sha(b)==x['sha256'];rawMatches.append(rel)
assert len(rawMatches)==29
payload=json.loads(read(X/'actual-control-payload-candidate15-r6.private.json'))
controlMatches=[]
for rel,x in manifest['trees']['frozen-controls'].items():
 if x['type']=='file':
  a=payload['files']['inputs/'+rel];assert a['bytes']==x['size'] and a['sha256']==x['sha256'];controlMatches.append(rel)
assert len(controlMatches)==23
transport=json.loads(read(P/'actual-failure-audit-transport-r2.json'));assert transport['error'] is None and transport['allOwnedGroupsClosed'] and len(transport['rows'])==1
ssh=transport['rows'][0];assert ssh['reaped'] and ssh['pidState']==ssh['groupState']=='ESRCH' and ssh['exitCode']==0
intent=json.loads(read(P/'root-one-read-invocation-intent-r1.json'));observations=[]
for pid in sorted({intent['pid'],intent['pgid'],ssh['pid']}):
 states={}
 for group in (False,True):
  try:os.kill(-pid if group else pid,0);state='PRESENT'
  except ProcessLookupError:state='ESRCH'
  states['group' if group else 'pid']=state
 observations.append({'number':pid,'states':states,'historicalOwnershipNotReacquired':True})
assert all(x['states']['pid']==x['states']['group']=='ESRCH' for x in observations)
outer=B/'revision-bookmark-native-execution/bookmark-candidate-r6-20261208/receipt.json';outerObj=json.loads(read(outer))
assert sha(read(outer))=='1d5690f39e5006465076adbaf4120d1396e909fc187fd59404e3b930fa66d5a1'
assert outerObj['nativeResult']['actualCases']==cases and len(outerObj['remoteSnapshot']['processes'])==13 and outerObj['allRemoteProcessesClosed'] and outerObj['allLocalProcessesClosed']
assert outerObj['exitCode']==outerObj['rawSSHExit']==outerObj['supervisorExit']==0 and not outerObj['closure_pending']
assert len(nr['actualChildClosure'])==11 and all(x['parentReaped'] and x['closureVerified'] and x['pidAbsent'] and x['groupAbsent'] for x in nr['actualChildClosure'])
assert len(outerObj['localClosure'])==2 and all(x['parentReaped'] and x['closureVerified'] and x['pidAbsent'] and x['groupAbsent'] for x in outerObj['localClosure'])
assert all(x['pidAbsent'] and x['groupAbsent'] for x in outerObj['remoteSnapshot']['processes'])
for label,x in outerObj['remoteSnapshot']['files'].items():
 if x['path'] in files:
  b=files[x['path']];assert len(b)==x['bytes'] and sha(b)==x['sha256']
assert sr['innerReceipt']['sha256']==sha(files[Q+'receipt.json']) and sr['innerReceipt']['bytes']==len(files[Q+'receipt.json'])
assert sr['innerLease']['sha256']==sha(files[sr['innerLease']['path']]) and sr['innerLease']['state']=='finished'
for x in rows:assert read(x['decodedPrivate']['path'])==files[x['original']['path']]
assert read(wirePath)==wire
gcpFiles=[row(p) for p in sorted(outer.parent.iterdir()) if p.is_file()]
proof={'schema':'pinkha.bookmark15.complete-private-original36-and-native-qualification-r6/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'classification':'PRIVATE GCP ONLY: raw foreign lease values are retained exclusively in original wire/receipts/decoded files. Publish only separately labeled safe summaries.','nativeJob':'job_ae6744ec8810','rawReadJob':'job_366709eafc0b','fullWire':row(wirePath,wire),'fullWirePreservedByteExact':True,'original36Bodies':rows,'decodedBodyCount':36,'decodedBytes':8279064,'all36CompleteByteAndSHAComparisons':True,'all7OriginalGCPFiles':gcpFiles,'nativeReceiptOriginal':next(x for x in rows if x['original']['path']==Q+'receipt.json'),'supervisorReceiptOriginal':next(x for x in rows if x['original']['path']==C+'/bookmark-candidate-r6-20261208-supervisor.json'),'nativeMethodEvents':events,'actualNativeCounts':{'started':15,'terminal':15,'passed':15,'failed':0,'skipped':0},'allFailureLines':[],'nativeStdoutComplete':stdout,'nativeStderrComplete':stderr,'nativeExit':0,'supervisorExit':0,'outerExit':0,'actualBuildCompleted':True,'originalFiveSourceBindings':sourceBindings,'allSourceBeforeAfterFinalBytesExact':True,'all23FrozenControlInputsManifestBound':controlMatches,'originalRouteAndNoExternalDependenciesStable':True,'completeManifest':next(x for x in rows if x['original']['path']==Q+'complete-manifest.json'),'manifestNodes':nodes,'manifestRegularFileBytes':dataBytes,'manifestRawEvidenceFullBodiesCompared':rawMatches,'producerArchiveCustodyTuple':nr['completeCustody'],'producerSealReadback':seal,'independentArchiveByteReadPerformed':False,'archiveLiveTreeIndependentReadPerformed':False,'original11NativeOwnedChildClosures':nr['actualChildClosure'],'original13MacClosure':outerObj['remoteSnapshot']['processes'],'originalTwoNativeSSHClosure':outerObj['localClosure'],'rawReaderTransport':row(P/'actual-failure-audit-transport-r2.json'),'rawReaderSSHClosure':ssh,'rawReaderPID':raw['readerPID'],'rawReaderPGID':raw['readerPGID'],'rawReaderNoChildren':True,'rawReaderSelfAbsenceIndependentlyObserved':False,'freshGCPRawReaderAndSSHAbsences':observations,'supervisorMemory':{'actualPeakBytes':24739840,'actualPeakMiB':23.59375,'limitBytes':25165824,'limitMiB':24,'remainingBytes':425984,'wrapperMemoryBudgetExceededFieldPresent':False,'memoryAcceptance':True,'guardUnchanged':True},'actualNativeResourceObservations':nr['finalResourceObservations'],'actualTransientAllocationObservations':nr.get('transientAllocationObservations'),'nativeComponentAcceptance':True,'wholeAppAcceptance':False,'baseline13Pass2FailPreserved':True,'candidateInvocations':1,'resourceReleaseAuthorized':False,'heldEngineMiB':[2624,2304],'MacReadInvocationsInThisAnalysis':0,'newNativeInvocations':0}
pr=write(P/'complete-private-original36-and-candidate15-r6-qualification.json',(json.dumps(proof,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode())
safe={'schema':'pinkha.bookmark15-r6-safe-actual-result-and-custody-summary/1','atUTC':proof['atUTC'],'publicSafeOwnSummary':True,'nativeJob':proof['nativeJob'],'rawReadJob':proof['rawReadJob'],'actualNativeCounts':proof['actualNativeCounts'],'all15GenuineMethodNames':cases['expected'],'nativeExit':0,'supervisorExit':0,'outerExit':0,'allOriginalNativeAndGCPClosuresVerified':True,'nativeOwnedChildClosures':11,'originalMacIdentityClosures':13,'originalNativeSSHClosures':2,'freshRawReaderGCPIdentityAbsences':observations,'rawReaderSelfAbsenceIndependentlyObserved':False,'supervisorMemory':proof['supervisorMemory'],'originalComponentFiles':5,'originalComponentBytes':82759,'originalFixtureSHA256':fixture['source']['sha256'],'productCommit':'fb46c3e00019fd2f12e93a264f46d4a9c0b4bcb4','allSourceAndDependencyBindingsExact':True,'frozenManifestInputs':23,'returnedFullManifestEvidenceBodies':29,'fullOriginalBodies':36,'fullOriginalBytes':8279064,'privateCompleteQualification':pr,'privateFullWire':row(wirePath,wire),'privateNativeReceipt':proof['nativeReceiptOriginal']['decodedPrivate'],'privateSupervisorReceipt':proof['supervisorReceiptOriginal']['decodedPrivate'],'producerArchiveCustodyTuple':nr['completeCustody'],'independentArchiveByteReadPerformed':False,'archiveLiveTreeIndependentReadPerformed':False,'nativeComponentAcceptance':True,'wholeAppAcceptance':False,'baseline13Pass2FailPreserved':True,'earlierFailuresAndPhysicalArtifactsPreserved':True,'resourceReleaseAuthorized':False,'currentRoleSHA256':'d9c2704145975d6bea6641bdba50266f03a94f7fa9b7609801056e93a4b24d54','heldEngineMiB':[2624,2304],'rawCanonicalLeasePayloadsPublished':False,'additionalNativeOrMacInvocations':0}
srw=write(P/'SAFE_COMPLETE_ORIGINAL_CANDIDATE15_R6_OUTCOME.json',(json.dumps(safe,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode())
entry={'schema':'pinkha.engine.r6-original-complete-intake-entry/1','privateQualification':pr,'safeSummary':srw,'qualifier':author,'fullBodyIndex':row(P/'complete-private-original-bodies-r6.json'),'fullWire':row(wirePath,wire),'originalNativeOuter':row(outer),'all7OriginalGCPFiles':gcpFiles,'decodedPrivateDirectory':str(D),'sourceRoot':str(N),'executionBoundControls':str(X),'rawReaderTransport':row(P/'actual-failure-audit-transport-r2.json'),'currentRoleRetained':safe['currentRoleSHA256'],'noFurtherMacActionRequested':True}
er=write(P/'COMPLETE_ORIGINAL_R6_INTAKE_ENTRY.json',(json.dumps(entry,sort_keys=True,indent=2)+'\n').encode())
print(json.dumps({'entry':er,'qualification':pr,'safeSummary':srw,'author':author,'decodedBodies':36,'decodedBytes':8279064,'sourceBindings':5,'sourceBytes':82759,'frozenInputs':23,'rawManifestBodies':len(rawMatches),'counts':[15,15,15,0,0],'supervisorPeak':24739840,'originalChildClosures':11,'MacIdentities':13,'nativeSSHClosures':2,'rawSSH':ssh['pid'],'freshRawGCPAbsences':observations,'independentArchiveBytesOrLiveTreeRead':False}))
