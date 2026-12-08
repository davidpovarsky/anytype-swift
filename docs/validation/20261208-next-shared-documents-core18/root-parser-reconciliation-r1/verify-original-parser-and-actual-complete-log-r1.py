#!/usr/bin/env python3
"""Independent source peer and one reconciliation of the complete actual original log."""
import pathlib,json,hashlib,base64,ast,collections,re,copy,datetime,os,stat
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
E=B/'pdf-shared-documents-core18-native-preparation-r1';P=E/'parser-r3-observed-shared18-boundary';F=E/'terminal-read-r1';D=B/'root-shared18-parser-and-actual-log-reconciliation-r1'
reads=[]
def read(p,m=None):
 p=pathlib.Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode)
 b=p.read_bytes();z=p.lstat()
 sig=lambda q:(q.st_dev,q.st_ino,q.st_mode,q.st_uid,q.st_gid,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
 assert sig(a)==sig(z) and len(b)==a.st_size
 x={'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
 if m:
  for k in ['bytes','sha256','gitBlob']:
   if k in m:assert x[k]==m[k],(str(p),k)
 reads.append(x);return b
entry=json.loads(read(P/'SOURCE_ENTRY_R3.json',{'bytes':17253,'sha256':'ab3645cf6e18422edb8854c361c1ba72b396865fdb39f812bb2b9911800e63ab'}))
fragment=read(entry['candidateFragment']['path'],entry['candidateFragment'])
original=read(entry['originalFragment']['path'],entry['originalFragment'])
inv=json.loads(read(entry['wholeSourceInverse']['path'],entry['wholeSourceInverse']))
assert len(inv['chain']['operations'])==3
forward=original
for op in inv['chain']['operations']:
 a=op['old'].encode();b=op['new'].encode();pos=op['offset'];assert forward[pos:pos+len(a)]==a
 forward=forward[:pos]+b+forward[pos+len(a):]
assert forward==fragment
reverse=fragment
for op in reversed(inv['chain']['operations']):
 a=op['old'].encode();b=op['new'].encode();pos=op['offset'];assert reverse[pos:pos+len(b)]==b
 reverse=reverse[:pos]+a+reverse[pos+len(b):]
assert reverse==original
def literal(src,name):
 n=next(x for x in ast.parse(src).body if isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id==name for y in x.targets))
 return ast.literal_eval(n.value)
oldProfiles=literal(original.decode(),'knownInterleavingProfiles');newProfiles=literal(fragment.decode(),'knownInterleavingProfiles')
assert len(oldProfiles)==2 and len(newProfiles)==3 and newProfiles[:2]==oldProfiles
assert newProfiles[2][0]==b"Test Case '-[PinkhaKitTests.PinkhaResearchSharedDocumentsTests testCapturePairRequiresDistinctCanonicalSourcesAndExactSc"
assert newProfiles[2][1]==b'passed' and newProfiles[2][2]==b"Test Case '-[PinkhaKitTests.PinkhaResearchSharedDocumentsTests testCapturePairRequiresDistinctCanonicalSourcesAndExactScope]' passed (0.000 seconds).\n"
proof=json.loads(read(entry['focusedActualProof']['path'],entry['focusedActualProof']))
checker=read(entry['finalChecker']['path'],entry['finalChecker'])
assert proof['protectedBefore']==proof['protectedAfter'] and proof['all14ExpectedOutcomesObserved']
assert proof['NativeReplay'] is False and proof['nativeAcceptanceOverride'] is False
protected={}
for m in proof['protectedBefore']:protected[m['path']]=read(m['path'],m)
raw=protected[entry['rawLog']['path']];actual=json.loads(protected[entry['fullOriginalReceipt']['path']])
controller=protected[str(E/'native-bound-r3/run-shared-documents-core18-mac1-cold-r1.py')].decode()
assert controller.count(original.decode())==1
spec=json.loads(protected[str(E/'native-bound-r3/native-spec-shared-documents-core18-cold-r1.json')])
expected=spec['expectedMethods'];assert len(expected)==len(set(expected))==18 and expected==actual['expectedMethods']==proof['fullExpected18Methods']==entry['allExpected18Methods']
counters='\n'.join(x for x in controller.splitlines() if x.startswith('startedNames=') or x.startswith('passedNames='))+'\n'
assignments=[n for n in ast.parse(controller).body if isinstance(n,ast.Assign) and isinstance(n.value,ast.BoolOp) and any(isinstance(t,ast.Subscript) and isinstance(t.value,ast.Name) and t.value.id=='receipt' and isinstance(t.slice,ast.Constant) and t.slice.value=='nativeAcceptance' for t in n.targets)]
assert len(assignments)==1 and len(counters.splitlines())==2
predicate=ast.get_source_segment(controller,assignments[0])
assert counters==proof['originalCounterSource'] and predicate==proof['originalNativeAcceptancePredicate']
# Consume the already-run complete 14 focused outcome records and actual retained inputs; no replay.
assert len(proof['cases'])==14 and len({x['name'] for x in proof['cases']})==14
caseRows=[]
for c in proof['cases']:
 p=P/'focused-controls-private-r2'/c['name']/'swift-test.log'
 b=read(p,{'bytes':c['inputBytes'],'sha256':c['inputSHA256']})
 assert c['rawUnchanged'] and c['actualProspectiveOriginalPredicate']==c['expectedProspectiveOriginalPredicate']
 if c['name']=='authentic-complete-current-log':assert b==raw and c['actualProspectiveOriginalPredicate'] is True
 if c['actualProspectiveOriginalPredicate']:
  assert c['localExitCodeInput']==0 and collections.Counter(c['methodRows']['started'])==collections.Counter(expected)==collections.Counter(c['methodRows']['passed'])
 caseRows.append({'name':c['name'],'expected':c['expectedProspectiveOriginalPredicate'],'actual':c['actualProspectiveOriginalPredicate'],'inputBytes':len(b),'inputSHA256':hashlib.sha256(b).hexdigest(),'readComplete':True})
assert sum(x['actual'] for x in caseRows)==3
rootTerminal=B/'root-shared18-actual-terminal-disposition-r1/root-complete-original-shared18-failure-terminal-disposition-r1.json'
terminal=json.loads(read(rootTerminal,{'bytes':13941,'sha256':'bd233fc0336dab75d764c1cafffd4439166c95a07123ef2eb4c184e9cdb2ca88'}))
assert terminal['originalNativeAcceptance'] is False and terminal['originalOuterExit']==1
for k,v in proof['actualReceiptGatesRetained'].items():assert v is True and actual[k] is True
assert actual['nativeAcceptance'] is False and actual['exitCode']==0 and not actual['ownNativeAfter']
# One actual-log reprocessing in a Root-owned private copy. Original bytes and receipt are never changed.
local=D/'actual-original-log-copy.private';local.mkdir(exist_ok=False)
with (local/'swift-test.log').open('xb') as f:f.write(raw)
receipt=copy.deepcopy(actual)
ns={'evidence':local,'receipt':receipt,'expectedNames':expected,'hashlib':hashlib,'re':re,'json':json}
exec(compile(fragment,'reviewed-original-parser-r3-exact-source','exec'),ns)
view=ns['strictLogView'];w=receipt['originalStrictParserDerivedView']
assert len(w['normalizations'])==1 and w['rawSHA256']==hashlib.sha256(raw).hexdigest()
wit=w['normalizations'][0]
assert (wit['recordStart'],wit['recordEnd'],wit['warningStart'],wit['warningEnd'])==(127793,128174,127913,128144)
warn=literal(fragment.decode(),'knownInterleavingWarning');assert len(warn)==231
assert view==raw[:127913]+raw[128144:] and view[:127913]+warn+view[127913:]==raw
n={'receipt':receipt,'collections':collections,'re':re,'expectedNames':expected,'logText':view.decode()}
exec(compile(counters,'complete-unchanged-original-method-counter-lines','exec'),n)
exec(compile(predicate,'complete-unchanged-original-native-acceptance-predicate','exec'),n)
assert receipt['nativeAcceptance'] is True and collections.Counter(n['startedNames'])==collections.Counter(expected)==collections.Counter(n['passedNames'])
full=re.findall(rb"(?m)^Test Case '-\[PinkhaKitTests\.(PinkhaResearchSharedDocuments(?:Retry)?Tests) (test\w+)\]' (started|passed|failed)(?:\.| \([0-9.]+ seconds\)\.)$",view)
rows={'started':[],'passed':[],'failed':[]}
for cl,name,state in full:rows[state.decode()].append(cl.decode()+'.'+name.decode())
assert {k:len(v) for k,v in rows.items()}=={'started':18,'passed':18,'failed':0}
assert collections.Counter(rows['started'])==collections.Counter(expected)==collections.Counter(rows['passed'])
assert view.count(b'Executed 18 tests, with 0 failures (0 unexpected)')==2
for count,cls in [(10,b'PinkhaResearchSharedDocumentsRetryTests'),(8,b'PinkhaResearchSharedDocumentsTests')]:
 assert len(re.findall(rb"(?m)^Test Suite '"+cls+rb"' passed at [^\n]+\n",view))==1
 assert len([x for x in rows['passed'] if x.split('.')[0].encode()==cls])==count
assert re.findall(rb"(?m)^Test Suite '[^']+' failed at",view)==[]
# Match every full independent fixed Git body already fetched by Root to its protected local bytes.
pub=[]
for i in [0,1]:
 packet=json.loads(read(D/('fixed-public-full-bodies-part-'+str(i)+'.private.json')))
 for x in packet:
  b=read(x['path'],x);assert base64.b64decode(x['bodyBase64'],validate=True)==b and x['returnedGitBlob']==x['gitBlob']
  pub.append({k:x[k] for k in ['repoPath','fixedCommit','bytes','sha256','gitBlob']})
assert len(pub)==5 and sum(x['bytes'] for x in pub)==118154
for m in list(reads):read(m['path'],m)
result={'schema':'pinkha-root-original-shared18-parser-peer-and-complete-actual-log-reconciliation/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewer':'agent-47d24eb4e77347f6a89ad79ed46edd17','conversation':'conv-255b921ab603498188a57fe1ea49dfdb','status':'SOURCE_CLEAR_AND_ACTUAL_CORE18_LOG_RECONCILED_18_PASS_0_FAIL','scope':'Complete actual retained Core18 log from job7a4b, exact original parser three-profile source succession, unchanged executed-controller counter/predicate, all14 already-run focused cases and original Root terminal qualification','originalNativeJob':'job_7a4b223f4a57','originalSource':'9585573de71ff804c0f8ac39e442761c23e2340a','originalNativeExit':0,'originalOuterExit':1,'originalReceiptNativeAcceptance':False,'originalRawCounts':{'started':18,'passed':17,'failed':0},'rawLogUnchanged':True,'fullRawLog':entry['rawLog'],'fullOriginalReceipt':entry['fullOriginalReceipt'],'sourceFragment':entry['candidateFragment'],'wholeOriginalSourceForwardAndReverseOperations':3,'oldTwoProfilesConserved':True,'strictCountersAndOriginalPredicateByteExact':True,'actualDerivedLog':{'bytes':len(view),'sha256':hashlib.sha256(view).hexdigest(),'onlyRemovedBytes':231,'exactReinsertionRecoversEveryOriginalByte':True,'witness':wit},'reconciledOriginalCounterAndPredicate':{'started':18,'passed':18,'failed':0,'wholeSuite18ZeroFailureMarkers':2,'originalPredicateOnExactDerivedView':True,'exactOnceEachOriginalMethods':sorted(expected),'classCounts':{'PinkhaResearchSharedDocumentsRetryTests':10,'PinkhaResearchSharedDocumentsTests':8}},'originalThreeAppGrammarExits':[0,0,0],'sourceAndClosureDisposition':{'path':str(rootTerminal),'bytes':13941,'sha256':'bd233fc0336dab75d764c1cafffd4439166c95a07123ef2eb4c184e9cdb2ca88'},'retainedFocusedControls':{'alreadyRun':14,'readCompleteInputsAndResults':True,'rerun':False,'cases':caseRows},'prior23Controls':'retained unchanged, not rerun','independentFixedPublicBodies':pub,'fullStableReadEvents':len(reads),'uniqueFullInputs':len({x['path'] for x in reads}),'allOriginalInputsStable':True,'NativeReplay':False,'newMacReader':False,'archiveBinaryPrivateCacheFullCustody':'NOT_CLAIMED','appTypecheckProviderRPCMountedUIiPadIPhoneTestFlight':'NOT_RUN by this reconciliation','acceptanceBoundary':'The original outer1 and receipt false remain immutable historical evidence. This independent derived qualification supplies exact 18 passed Core-method records and the unchanged original predicate after removing only the one authenticated inserted warning. It is not a rewritten original receipt or acceptance of untested App/provider/device behavior.','currentRoleReference':'d9c2704145975d6bea6641bdba50266f03a94f7fa9b7609801056e93a4b24d54; no new allocation by this peer'}
p=D/'root-original-shared18-source-peer-and-actual-log-reconciliation-r1.json';data=(json.dumps(result,indent=2,sort_keys=True)+'\n').encode()
with p.open('xb') as f:f.write(data)
print(json.dumps({'result':result['status'],'proof':{'path':str(p),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()},'uniqueFullInputs':result['uniqueFullInputs'],'fullStableReadEvents':len(reads),'reconciledCounts':[18,18,0],'actualOriginalReceiptFalseRetained':True,'newNativeInvocations':0}))
