#!/usr/bin/env python3
"""Independent R5 full-source/evidence comparison only. Executes no producer, supervisor or controls."""
import ast,base64,datetime,difflib,hashlib,json,pathlib,subprocess
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'root-supervisor-receipt-allocation-source-r5'
P=B/'root-supervisor-receipt-allocation-source-r4'
E=B/'pdf-root-r5-receipt-memory-source-peer-r1'
read={}
def data(p,expected=None):
 p=pathlib.Path(p);b=p.read_bytes();h=hashlib.sha256(b).hexdigest()
 if expected: assert h==expected,(str(p),h,expected)
 prior=read.get(str(p))
 if prior: assert prior['sha256']==h and prior['bytes']==len(b)
 read[str(p)]={'path':str(p),'bytes':len(b),'sha256':h,'gitBlobSHA':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
 return b
def obj(p,expected=None):return json.loads(data(p,expected))
def fnmap(b):
 s=b.decode();lines=s.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]).encode() for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def nofn(b,name):
 s=b.decode();lines=s.splitlines(keepends=True);n=next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name==name)
 return ''.join(lines[:n.lineno-1]+['<REPLACED_FUNCTION>\n']+lines[n.end_lineno:]).encode()
def inverse(old,new,ops,label):
 z=old.decode();stages=[]
 for i,o in enumerate(ops):
  assert z.count(o['old'])==o['count'],(label,i,'forward',z.count(o['old']),o['count'])
  z=z.replace(o['old'],o['new'])
  stages.append({'operation':i,'count':o['count'],'bytes':len(z.encode()),'sha256':hashlib.sha256(z.encode()).hexdigest()})
 assert z.encode()==new,(label,'full-forward')
 for i,o in reversed(list(enumerate(ops))):
  assert z.count(o['new'])==o['count'],(label,i,'reverse',z.count(o['new']),o['count'])
  z=z.replace(o['new'],o['old'])
 assert z.encode()==old,(label,'full-reverse')
 return {'label':label,'operations':len(ops),'forwardAndReverseFullBytesExact':True,'stages':stages}
oldS=data(P/'remote_supervisor.receipt-member-framing-r2.py','b65a0e693013870ddefd80c0dc57411dc5b3c3cc1f0230c29394d8599c3adb52')
oldP=data(P/'receipt-producer-r1/run_original_revision_bookmarks.receipt-member-framing.py','0800a6802eea99cbe3b8418c838153c5bd93834002158efbb4463e7393d6700c')
newS=data(D/'remote_supervisor.receipt-nested-framing-r1.py','9ba38ed68b790d56149d214a639f562db46e68371035a2f66066f432dfe74ab6')
newP=data(D/'run_original_revision_bookmarks.receipt-nested-framing-r1.py','f470e41c124a15e8a4df6d5ee010b4034ad665615b9d6e13d3196048948a107f')
inv=obj(D/'complete-whole-original-runtime-inverse-r5-r1.json','58abad7a5bcb9452ee31934b7aa73ebb9859a93ed5bad5461ebbb8fd9dfb8e36')
chains=[inverse(oldS,newS,inv['supervisorOperations'],'R4-to-R5-supervisor'),inverse(oldP,newP,inv['producerOperations'],'R4-to-R5-producer')]
groups=[]
for label,old,new,changed,count in [('supervisor',oldS,newS,'reconcile',11),('producer',oldP,newP,'put',35)]:
 a=fnmap(old);b=fnmap(new);assert set(a)==set(b)
 same=[name for name in sorted(a) if a[name]==b[name]]
 assert len(same)==count and set(a)-set(same)=={changed}
 assert nofn(old,changed)==nofn(new,changed)
 groups.append({'label':label,'totalFunctions':len(a),'unchangedCount':len(same),'onlyChanged':changed,'allBytesOutsideChangedFunctionExact':True,
  'unchangedFunctions':[{'name':name,'bytes':len(a[name]),'sha256':hashlib.sha256(a[name]).hexdigest()} for name in same],
  'changedOriginalBytes':len(a[changed]),'changedNewBytes':len(b[changed])})
s0=oldS.decode();s1=newS.decode()
marker='    assert v["schema"]'
assert fnmap(oldS)['reconcile'].split(marker.encode(),1)[1]==fnmap(newS)['reconcile'].split(marker.encode(),1)[1]
fallback='    if framed is None:'
fallbackend='    else:\n        v,receipt_input=framed'
assert s0[s0.index(fallback):s0.index(fallbackend)]==s1[s1.index(fallback):s1.index(fallbackend)]
assert s0.count('24*MIB')==s1.count('24*MIB')==3
for token in ['len(shared_strings)<8192','shared_string_bytes+size<=512*1024','before.st_size<=16*MIB']:
 assert s0.count(token)==s1.count(token)==1
assert s1.count('if len(stack)>=128:')==1
assert s1.count('except (ValueError,UnicodeError):')==1
putcalls=lambda b:[ast.dump(n,include_attributes=False) for n in ast.walk(ast.parse(b)) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='put']
assert putcalls(oldP)==putcalls(newP)
assert newP.count(b'compact=True')==oldP.count(b'compact=True')==1
patch=data(D/'complete-original-runtime-source-r5-r1.patch','658c25528e24a626c5a28414a71634cb35c0ff0ef2cbe7c6a3350f94c287f412')
expected=''.join(difflib.unified_diff(s0.splitlines(keepends=True),s1.splitlines(keepends=True),fromfile='original-r4-supervisor',tofile='original-r5-supervisor'))
expected+=''.join(difflib.unified_diff(oldP.decode().splitlines(keepends=True),newP.decode().splitlines(keepends=True),fromfile='original-r4-producer',tofile='original-r5-producer'))
assert patch==expected.encode()
ctrlinv=obj(D/'complete-original-gcp-control-derivation-r5-r1.json','529ba90eb2ab01a3b897f6c0f54ac7db69abcfb40b9d4a5be7330ffbcbc27396')
c0=data(P/'control-original-supervisor-member-framing-r4-r3.py',ctrlinv['originalControlSHA256'])
c1=data(D/'control-original-supervisor-nested-framing-r5-r1.py',ctrlinv['currentControl']['sha256'])
a0=data(P/'control-complete-framed-receipt-additional-r1.py',ctrlinv['originalAdditionalSHA256'])
a1=data(D/'control-complete-nested-framed-receipt-additional-r5-r1.py',ctrlinv['currentAdditional']['sha256'])
chains += [inverse(c0,c1,ctrlinv['controlOperations'],'original-27-control-source'),inverse(a0,a1,ctrlinv['additionalOperations'],'additional-40-to-56-control-source')]
for b in (c0,c1,a0,a1):ast.parse(b)
proof27=obj(D/'actual-original-nested-framing-controls-r5-r1.json','e0c66d57e6bb25e0b0c4aff1e9624ca8e320f5f34522fe1c5dc7a7b8063a3ffe')
proof56=obj(D/'actual-nested-framed-receipt-additional-gcp-controls-r5-r1.json','1d60e80bd108a74d204d9792d89380a7d5de533daa65710895c89f1a7513268d')
old27=obj(P/'actual-original-member-framing-controls-r4-r3.json')
old40=obj(P/'actual-framed-receipt-additional-gcp-controls-r1.json')
assert proof27['status']==proof56['status']=='PASS'
for proof in (proof27,proof56):
 assert proof['macActions']==proof['nativeActions']==0
for name,number in [('negativeControls',11),('encodingControls',11),('sharingControls',5)]:
 assert len(proof27[name])==number
 assert [v['label'] for v in proof27[name]]==[v['label'] for v in old27[name]]
 for row in proof27[name]:
  assert row['outcomes'][0]==row['outcomes'][1]
assert all(r['outcomes']==['AssertionError','AssertionError'] for r in proof27['negativeControls'])
for name,num in [('sameOriginal11ValidationControlsOnFramedInputs',11),('completeFramedValuesAndFallbackProfiles',19),('malformedProfilesRefused',15),('actualFileIdentityFailureControls',4),('producerCompatibility',7)]:
 assert len(proof56[name])==num
 oldlabels=[r['label'] for r in old40[name]]
 newlabels=[r['label'] for r in proof56[name]]
 assert newlabels[:len(oldlabels)]==oldlabels
 for row in proof56[name]:
  if 'outcomes' in row:assert row['outcomes'][0]==row['outcomes'][1]
assert all(x['outcomes']==['AssertionError','AssertionError'] for x in proof56['sameOriginal11ValidationControlsOnFramedInputs'])
assert all(x['outcomes']==['AssertionError','AssertionError'] for x in proof56['actualFileIdentityFailureControls'])
assert all(x['fullValueEquivalent'] is True for x in proof56['completeFramedValuesAndFallbackProfiles'])
assert all(x['outcomes'][0]['result']!='ACCEPTED' for x in proof56['malformedProfilesRefused'])
assert all(x['defaultBytesUnchanged'] is True for x in proof56['producerCompatibility'])
m=proof27['allocationMeasurements']
assert len(m)==2 and m[0]['tracedPeakBytes']==8141044 and m[1]['tracedPeakBytes']==5525228
assert m[0]['tracedPeakBytes']-m[1]['tracedPeakBytes']==proof27['tracedPeakBytesSaved']==2615816
assert len({x['fullReturnedObjectSHA256'] for x in m})==1 and len({x['fullSupervisorResultSHA256'] for x in m})==1
assert [x['sourceSHA256'] for x in m]==['8782c23919816b4466b9f50fac41ca9dbabf8e5368f2e8f8779aa1823778d80a','9ba38ed68b790d56149d214a639f562db46e68371035a2f66066f432dfe74ab6']
assert all(x['original24MiBMacGuardQualifiedByThisGCPControl'] is False for x in m)
assert len(proof27['ownedChildClosure'])==2
assert all(x['exit']==0 and x['parentReaped'] and x['pidAbsent'] and x['groupAbsent'] for x in proof27['ownedChildClosure'])
execs=[]
for fname,hashv,result in [('actual-original-gcp27-control-execution-r5-r1.json','ac3702c52baf3a3b0ea389b34aaed7314d8089ffc493d5bcc48db71ffd0aa202','actual-original-nested-framing-controls-r5-r1.json'),('actual-additional-gcp56-control-execution-r5-r1.json','dd1fb3aa38dc4da4409bd20bb8b0186626420448916cdc72579281214d46142d','actual-nested-framed-receipt-additional-gcp-controls-r5-r1.json')]:
 ex=obj(D/fname,hashv);t=ex['transport'];assert t['code']==0 and t['stderr']=='' and not t['timedOut']
 out=json.loads(t['stdout']);rdesc=read[str(D/result)]
 assert out['path']==str(D/result) and out['bytes']==rdesc['bytes'] and out['sha256']==rdesc['sha256']
 assert ex['source']['sha256']==hashlib.sha256(data(ex['source']['path'])).hexdigest()
 assert ex['Mac']==ex['Native']==0 and all(x['exit']==0 and x['pidAbsent'] and x['groupAbsent'] and not x['timedOut'] for x in ex['ownedChildClosure'])
 execs.append({'path':str(D/fname),'sha256':hashv,'retainedChildClosure':ex['ownedChildClosure'],'result':rdesc})
for path,digest in proof27['sourceInputs'].items():data(path,digest)
raw0=data(ctrlinv['privateOriginalInputReference']['path'],ctrlinv['privateOriginalInputReference']['sha256'])
raw1=data(ctrlinv['privateNestedCompleteInput']['path'],ctrlinv['privateNestedCompleteInput']['sha256'])
canonical=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
v0=json.loads(raw0);v1=json.loads(raw1)
canon0=canonical(v0);canon1=canonical(v1)
assert canon0==canon1
assert hashlib.sha256(canon0).hexdigest()==ctrlinv['fullValueSHA256']==m[0]['fullReturnedObjectSHA256']
assert len(raw0)==2623473 and len(raw1)==2732244
value_proof={'originalBytes':len(raw0),'framedBytes':len(raw1),'completeCanonicalValuesBytes':len(canon0),'fullValueSHA256':hashlib.sha256(canon0).hexdigest(),'completeUnprojectedValuesExact':True,'privateBodiesExcluded':True}
del v0,v1,canon0,canon1,raw0,raw1
gitrows=[];responses=[]
for rel in ['remote_supervisor.receipt-member-framing-r2.py','receipt-producer-r1/run_original_revision_bookmarks.receipt-member-framing.py','control-original-supervisor-member-framing-r4-r3.py','control-complete-framed-receipt-additional-r1.py']:
 url='repos/davidpovarsky/anytype-swift/contents/docs/validation/20261208-next-original-receipt-memory-r4/'+rel+'?ref=28d613e6debcd45a47ab7868b4749b1862747d26'
 call=subprocess.run(['gh','api',url],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=25,check=False)
 assert call.returncode==0 and not call.stderr
 response=json.loads(call.stdout);b=base64.b64decode(response['content'],validate=False)
 original=data(P/rel)
 assert b==original
 assert response['sha']==hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 responses.append({'request':url,'fullResponse':response})
 gitrows.append({'path':response['path'],'ref':'28d613e6debcd45a47ab7868b4749b1862747d26','bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'gitBlobSHA':response['sha'],'completeBytesEqual':True})
packet=(json.dumps({'schema':'pinkha.independent-r5-complete-fixed-original-public-responses/1','responses':responses},ensure_ascii=False,indent=2)+'\n').encode()
packetpath=E/'complete-fixed-r4-original-public-response-bodies-r1.json'
with packetpath.open('xb') as f:f.write(packet)
# Preserve the exact current full Asana/HB authority privately; safe proof exposes hashes only.
authority_paths=[E/'fresh-original-r5-source-ownership.private.json',E/'fresh-original-task-r5-source-ownership.private.json']
authority=[{'path':str(p),'bytes':len(data(p)),'sha256':hashlib.sha256(data(p)).hexdigest(),'classification':'PRIVATE_AUTHORITY_REFERENCE_ONLY'} for p in authority_paths]
# Rehash every original input after all source/data comparisons; do not execute any original body.
for p,d in list(read.items()):
 b=pathlib.Path(p).read_bytes()
 assert len(b)==d['bytes'] and hashlib.sha256(b).hexdigest()==d['sha256'],p
proof={'schema':'pinkha.independent-complete-r5-nested-receipt-source-review/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'agent':'agent-8af61d3d52e94198b2d2a0e250635bbb','run':'chat-f4487ab8e6b34c8dabbdda5d676e76ed','conversation':'conv-255b921ab603498188a57fe1ea49dfdb',
 'status':'MECHANICAL_SOURCE_AND_RETAINED_EVIDENCE_PASS','ownershipAuthorityPrivateReferences':authority,
 'wholeSourceChains':chains,'functionConservation':groups,
 'completeReconcileValidationTailExact':True,'originalFullDecoderFallbackExact':True,'allOriginalProducerPutCallSitesExact':True,
 'onlyReceiptUsesCompact':True,'unchangedBudgetBytes':24*1024**2,'unchangedMemoryGuardSites':3,
 'unchangedStringCacheMaxEntries':8192,'unchangedStringCacheMaxAccountedBytes':512*1024,
 'boundedNewFramedDepth':128,'unchangedReceiptFileCapBytes':16*1024**2,
 'wholePatchRecomputedExact':True,'retainedGCPControls':{'original':27,'additional':56,'total':83,'executions':execs,
 'measurements':m,'tracedBytesSaved':2615816,'controlsRerunByReviewer':0},
 'fullPrivateValueComparison':value_proof,'originalPublicFixedBodyRows':gitrows,
 'completeOriginalPublicPacket':{'path':str(packetpath),'bytes':len(packet),'sha256':hashlib.sha256(packet).hexdigest()},
 'allInputsStable':list(read.values()),'inputCount':len(read),'inputBytes':sum(d['bytes'] for d in read.values()),
 'runtimeModulesInvokedByReviewer':0,'producerFunctionsInvokedByReviewer':0,'Native':0,'Mac':0,
 'nativeAuthority':False,'currentSourceAllocationMiB':{'disk':160,'memory':256},
 'MacR5MemoryGate':'NOT_RUN','wholeSupervisor24MiBGate':'UNQUALIFIED',
 'historicalTruth':{'originalNativeMethods':15,'passed':13,'failed':2,'skipped':0,'allXCTestFailureEvents':8,'XCTAssertFailureLines':4,
 'XCTFailLines':2,'unsupportedMetadataFailures':2,'wholeMacR3Bytes':26066944,'wholeMacR3BudgetFailed':True,
 'MacR4FunctionBytes':26640384,'MacR4FunctionBudgetFailed':True,'allOriginalPhysicalCustodyAndOwnershipRetained':True},
 'sourceBindingBoundary':{'templatesRemainHistoricalUnbound':True,'sourceInputBytesLiteralStill79977':True,
 'conditionalFiveInputBytesIfFourOtherInputsUnchanged':79977+len(newP)-52988,
 'actualFutureIdentityAndAllFiveInputDigestsMustBeRecomputed':True},
 'privateBodiesPublished':False}
out=E/'whole-original-r5-source-mechanical-review-r1.json'
b=(json.dumps(proof,ensure_ascii=False,indent=2)+'\n').encode()
with out.open('xb') as f:f.write(b)
print(json.dumps({'path':str(out),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'chains':[{'label':x['label'],'operations':x['operations']} for x in chains],
 'unchangedFunctions':{x['label']:x['unchangedCount'] for x in groups},'retainedGCPControls':83,'sourceInputs':len(read),'fullInputBytes':sum(d['bytes'] for d in read.values()),
 'fullValuesSHA256':value_proof['fullValueSHA256'],'fixedOriginalPublicBodies':len(gitrows),'fixedOriginalPublicBytes':sum(x['bytes'] for x in gitrows),'Mac':0,'Native':0}))
