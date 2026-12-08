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

B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a');N=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing'
P=N/'candidate/actual-outcome-intake-r5/complete-raw-read-r5';D=P/'decoded-private-originals-r1'
assert not os.path.lexists(D);D.mkdir(mode=0o700)
wirePath=P/'actual-failure-mac1-r2.json';wire=read(wirePath);assert len(wire)==10343274 and sha(wire)=='e65e2238895356b9eede14cb7f05b3905af9929190c2087ee19ae9ab306c1720'
assert read(P/'actual-failure-mac1-r2.stdout')==wire
raw=json.loads(wire);assert len(raw['files'])==35 and raw['totalRawBytes']==7743281 and raw['nativeInvocations']==0 and raw['childrenSpawned']==0
files={};rows=[]
for i,x in enumerate(raw['files']):
 v=base64.b64decode(x['base64'],validate=True);assert len(v)==x['bytes'] and sha(v)==x['sha256'];assert x['path'] not in files
 p=D/(str(i).zfill(3)+'-'+Path(x['path']).name);a=write(p,v);files[x['path']]=v
 rows.append({'original':{k:w for k,w in x.items() if k!='base64'},'decodedPrivate':a})
assert sum(len(b) for b in files.values())==7743281
C='/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/candidate-r5';Q=C+'/evidence/bookmark-candidate-r5-20261208/'
nr=json.loads(files[Q+'receipt.json']);sr=json.loads(files[C+'/bookmark-candidate-r5-20261208-supervisor.json'])
manifest=json.loads(files[Q+'complete-manifest.json']);seal=json.loads(files[Q+'seal-readback.json']);cases=json.loads(files[Q+'actual-cases.json'])
assert sha(files[Q+'receipt.json'])=='b438838a9d9136facabc2694e42ce7e0d14612fe08afd6929fe9143b21254286'
assert sha(files[Q+'complete-manifest.json'])=='2dc3759d14aceeb4ef9b6573f29b743c697a2bbf2257326a4e8b11b8701948da'
assert cases==nr['actualCases']==manifest['actualCases']
assert (cases['started'],cases['terminal'],cases['passed'],cases['failed'],cases['skipped'])==(0,0,0,0,0)
stdout=files[Q+'original-native15.stdout'].decode();stderr=files[Q+'original-native15.stderr'].decode()
errorRows=[]
for line in stdout.splitlines():
 m=re.search(r': error: -\[PinkhaKitTests\.PinkhaRevisionBookmarksTests (test[^\]]+)\] : (.*)$',line)
 if m:
  message=m.group(2)
  kind='explicit-XCTFail' if message.startswith('failed - ') else ('unexpected-reopen-error' if message.startswith('failed: caught error:') else 'XCTAssert-failure')
  errorRows.append({'method':m.group(1),'kind':kind,'line':line})
assert errorRows==[]
failMethods=[]
assert nr['error']['type']=='FileNotFoundError' and 'allocated_owned_bytes' in nr['traceback']
assert '/component/.build/out/v5/records/' in nr['error']['message'] and '-temp-' in nr['error']['message']
assert [x['line'] for x in errorRows if x['kind']=='XCTAssert-failure']==cases['assertionFailures']
events={}
for method,which in re.findall(r"Test Case '-\[PinkhaKitTests\.PinkhaRevisionBookmarksTests (test[^\]]+)\]' (started|passed|failed|skipped)",stdout):
 events.setdefault(method,{'started':0,'passed':0,'failed':0,'skipped':0})[which]+=1
assert events=={} and len(cases['methods'])==len(cases['expected'])==15
assert all(all(v[k]==0 for k in ('started','passed','failed','skipped')) for v in cases['methods'].values())
for k,e in events.items():assert e=={x:cases['methods'][k][x] for x in e}
assert stdout=='' and stderr.startswith('Building for debugging...') and 'Build complete!' not in stderr
assert nr['nativeExit']==-15 and nr['exit']==sr['exitCode']==1 and nr['nativeDispatched'] is True
assert nr['sourceBefore']==nr['sourceAfter']
assert files[Q+'source-before.json']==files[Q+'source-after-final.json'] and Q+'source-after.json' not in files
source=json.loads(files[Q+'source-before.json']);assert source==nr['sourceBefore'] and source['fileCount']==5 and source['sourceBytes']==80840
control=json.loads(read(N/'candidate/inputs/original-component.json'))
sourceBindings=[]
for rel,x in source['files'].items():
 if x['type']!='file':continue
 p=N/'candidate/inputs/original-blobs'/x['gitBlob'];b=read(p)
 assert len(b)==x['bytes'] and sha(b)==x['sha256']
 assert manifest['trees']['original-component'][rel]['sha256']==x['sha256'] and manifest['trees']['original-component'][rel]['size']==x['bytes']
 sourceBindings.append({'componentPath':rel,'source':row(p,b),'beforeAfterAndManifestExact':True})
assert len(sourceBindings)==5
assert read(N/'candidate/outer/execution-bound-r1/native-spec.json')==files[Q+'executed-spec.json']
assert read(N/'candidate/outer/execution-bound-r1/root-allocation.json')==files[Q+'root-allocation.json']
assert nr['packageSupportBefore']=={} and 'packageSupportAfter' not in nr and nr['originalRouteBefore']==nr['originalRouteAfter']
for flag in ('sourceStable','dependenciesStable','originalRouteStable','sourceAndDependencyProofComplete','custodyComplete','allActualChildrenClosed','innerChildrenClosed'):assert nr[flag] is True
assert nr['closure_pending'] is False and nr['futureCandidateAuthorized'] is nr['pendingCandidateAuthorized'] is False
assert sr['wrapperKernelMaxRSSBytes']==24231936 and 'wrapperMemoryBudgetExceeded' not in sr and 24231936<=24*1024**2
nodes=sum(len(x) for x in manifest['trees'].values());dataBytes=sum(x['size'] for t in manifest['trees'].values() for x in t.values() if x['type']=='file')
assert nodes==manifest['members']==nr['completeCustody']['members']==2217
assert dataBytes==nr['completeCustody']['fileBytes']==39797012457
assert nr['completeCustody']['sha256']=='7b1734f52014e8cbe4a7592d95810f437307d230b377587f720cfd006b146dec' and nr['completeCustody']['bytes']==198924226
assert nr['completeCustody']['manifestSHA256']==sha(files[Q+'complete-manifest.json'])
rawMatches=[]
for rel,x in manifest['trees']['raw-evidence'].items():
 if x['type']=='file' and Q+rel in files:
  b=files[Q+rel];assert len(b)==x['size'] and sha(b)==x['sha256'];rawMatches.append(rel)
payload=json.loads(read(N/'candidate/outer/execution-bound-r1/actual-control-payload-candidate15-r5.private.json'))
controlMatches=[]
for rel,x in manifest['trees']['frozen-controls'].items():
 if x['type']=='file':
  a=payload['files']['inputs/'+rel];assert a['bytes']==x['size'] and a['sha256']==x['sha256'];controlMatches.append(rel)
assert len(controlMatches)==23
transport=json.loads(read(P/'actual-failure-audit-transport-r2.json'));assert transport['error'] is None and transport['allOwnedGroupsClosed'] and len(transport['rows'])==1
ssh=transport['rows'][0];assert ssh['pid']==3183938 and ssh['reaped'] and ssh['pidState']==ssh['groupState']=='ESRCH' and ssh['exitCode']==0
intent=json.loads(read(P/'root-one-read-invocation-intent-r1.json'));observations=[]
for pid in sorted({intent['pid'],intent['pgid'],ssh['pid']}):
 states={}
 for group in (False,True):
  try:os.kill(-pid if group else pid,0);state='PRESENT'
  except ProcessLookupError:state='ESRCH'
  states['group' if group else 'pid']=state
 observations.append({'number':pid,'states':states,'historicalOwnershipNotReacquired':True})
assert all(x['states']['pid']==x['states']['group']=='ESRCH' for x in observations)
outer=B/'revision-bookmark-native-execution/bookmark-candidate-r5-20261208/receipt.json';outerObj=json.loads(read(outer))
assert outerObj['nativeResult']['actualCases']==cases and len(outerObj['remoteSnapshot']['processes'])==13 and outerObj['allRemoteProcessesClosed'] and outerObj['allLocalProcessesClosed']
assert len(nr['actualChildClosure'])==11 and all(x['parentReaped'] and x['closureVerified'] and x['pidAbsent'] and x['groupAbsent'] for x in nr['actualChildClosure'])
for x in rows:assert read(x['decodedPrivate']['path'])==files[x['original']['path']]
assert read(wirePath)==wire
proof={'schema':'pinkha.bookmark15.complete-private-original35-and-native-diagnosis/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'classification':'PRIVATE_GCP_ONLY. Full raw foreign lease bodies remain in original wire/native receipts and decoded private files; publish only a separately labeled sanitized own summary.','nativeJob':'job_d5d8f598d0ce','rawReadJob':'job_94df71024a71','fullWire':row(wirePath,wire),'fullWirePreservedByteExact':True,'original35Bodies':rows,'decodedBodyCount':35,'decodedBytes':7743281,'allOriginal35SHAAndByteContentChecksPassed':True,'nativeReceiptOriginal':next(x for x in rows if x['original']['path']==Q+'receipt.json'),'supervisorReceiptOriginal':next(x for x in rows if x['original']['path']==C+'/bookmark-candidate-r5-20261208-supervisor.json'),'nativeMethodEvents':events,'actualNativeCounts':{'started':0,'terminal':0,'passed':0,'failed':0,'skipped':0},'allFailureLines':errorRows,'failureBreakdown':{'explicitXCTFail':0,'XCTAssert':0,'unexpectedUnsupportedMetadataReopen':0,'total':0},'observedFailure':nr['error'],'observedTraceback':nr['traceback'],'nativeStderrComplete':stderr,'originalParserCapturedAssertionLinesAreASubset':True,'sourceAndLogInference':{'candidateTestMethodsStarted':0,'candidateInvalidAdditionOrdersReached':False,'reason':'Original compilation was interrupted after allocated_owned_bytes raised FileNotFoundError while lstat sampled the recorded index-store temporary node. Empty stdout and all15 expected method counters confirm no test execution; all candidate assertions remain unqualified. The actual producer/retirement cause is not established by this path observation alone.','originalFailedBaselineUnchanged':True},'originalTwelveAndNonemptyOpaqueIDMethodPass':False,'nativeExit':-15,'supervisorExit':1,'outerExit':1,'actualBuildCompleted':False,'originalFiveSourceBindings':sourceBindings,'allSourceBeforeAfterFinalBytesExact':True,'all23FrozenControlInputsManifestBound':controlMatches,'originalRouteAndNoExternalDependenciesStable':True,'completeManifest':next(x for x in rows if x['original']['path']==Q+'complete-manifest.json'),'manifestNodes':2217,'manifestRegularFileBytes':39797012457,'manifestRawEvidenceFullBodiesCompared':rawMatches,'producerArchiveCustodyTuple':nr['completeCustody'],'producerSealReadback':seal,'independentArchiveByteReadPerformed':False,'archiveLiveTreeIndependentReadPerformed':False,'original11NativeOwnedChildClosures':nr['actualChildClosure'],'original13MacClosure':outerObj['remoteSnapshot']['processes'],'originalTwoNativeSSHClosure':outerObj['localClosure'],'rawReaderTransport':row(P/'actual-failure-audit-transport-r2.json'),'rawReaderSSHClosure':ssh,'rawReaderPID':raw['readerPID'],'rawReaderPGID':raw['readerPGID'],'rawReaderNoChildren':True,'rawReaderSelfAbsenceIndependentlyObserved':False,'freshGCPRawReaderAndSSHAbsences':observations,'supervisorMemory':{'actualPeakBytes':24231936,'actualPeakMiB':23.109375,'limitBytes':25165824,'limitMiB':24,'wrapperMemoryBudgetExceededFieldPresent':False,'memoryAcceptance':True,'guardUnchanged':True},'nativeAcceptance':False,'baselineFailurePreserved':True,'productDefectReproduced':False,'candidateInvocations':1,'resourceReleaseAuthorized':False,'heldEngineMiB':[2624,2304],'MacReadInvocationsInThisAnalysis':0,'newNativeInvocations':0}
pr=write(P/'complete-private-original35-body-and-native-diagnosis-candidate-r5.json',(json.dumps(proof,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode())
author=write(P/'qualify-original-private35-candidate15-r5.py',Path(__file__).read_bytes())
print(json.dumps({'proof':pr,'author':author,'decodedFiles':35,'decodedBytes':7743281,'sourceBindings':5,'frozenInputs':23,'manifestRawEvidenceMatches':len(rawMatches),'manifestNodes':nodes,'manifestFileBytes':dataBytes,'actualCounts':[0,0,0,0],'failureBreakdown':[0,0,0],'supervisorPeakBytes':24231936,'supervisorMemoryBudgetExceededFieldPresent':False,'freshGCPAbsences':observations,'independentArchiveByteReadPerformed':False}))
