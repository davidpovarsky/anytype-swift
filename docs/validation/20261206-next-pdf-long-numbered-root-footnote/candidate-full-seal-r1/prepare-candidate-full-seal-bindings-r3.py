#!/usr/bin/env python3
"""Freeze candidate10 custody inputs on GCP only. Never invoke the Mac sealer."""
import ast,base64,collections,difflib,hashlib,json,os,pathlib,re

P=pathlib.Path
B=P('/mnt/development/projects/evidence/pinkha-next-255b921a')
D=B/'pdf-numbered-root-candidate-full-seal-r1'
N=B/'pdf-numbered-root-candidate-native-plan-r1'
O=B/'pdf-numbered-root-candidate-native-postflight-r1'
C=B/'pdf-numbered-root-candidate-launch-copy-r2'
ACCEPTED=B/'pdf-numbered-root-original-reference-full-seal-r1'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(value):return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
def put(name,raw):
    p=D/name
    with p.open('xb') as f:f.write(raw)
    assert p.read_bytes()==raw
    return {'file':name,'bytes':len(raw),'sha256':sha(raw)}
def functions(text):
    return {x.name:ast.get_source_segment(text,x) for x in ast.parse(text).body if isinstance(x,ast.FunctionDef)}
def read(path,digest=None):
    p=P(path);assert p.is_file() and not p.is_symlink()
    raw=p.read_bytes()
    if digest is not None:assert sha(raw)==digest,(str(p),sha(raw),digest)
    return raw

seal=read(D/'candidate-full-seal-r2.py','b192fa80375edd56119101588e56cecc3d1dc88a4a5517d23dd86cec5576fb3e')
parent=read(D/'accepted-original-reference-sealer-38c7.py','38c7fbc449fbc6eefd1dae6ec36b67676309918be81caf54e468a969fc90d2b6')
derivation=json.loads(read(D/'source-derivation-r2.json','3891bcbb36de5d0e722753aefec2a0ed916871290badc9f25fb0349d83683664'))
back=seal.decode()
for change in reversed(derivation['substitutions']):
    assert back.count(change['new'])==change['count']
    back=back.replace(change['new'],change['old'])
assert back.encode()==parent
oldfunc,newfunc=functions(parent.decode()),functions(seal.decode())
assert {name for name in oldfunc if oldfunc[name]!=newfunc[name]}=={'source_binding','native_closure'}
assert len([name for name in oldfunc if oldfunc[name]==newfunc[name]])==22
assert not any(isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load) and n.id in {'ROOT','NEW'} for n in ast.walk(ast.parse(seal)))

# Check the actual retained JSON schemas on GCP. This does not execute sealer,
# native, Git, a remote observer, or any fixture.
R=O/'readback'
native=json.loads(read(R/'result-controller.json','6739450a9f9961224da9fa8783de21ad80a7ee7b2f2ff14965d4fe60c95309aa'))
spec=json.loads(read(R/'spec.json','68d3dd1b005cacb78deb1330fc967071a810d859833df63ed3373cb01fe00282'))
assert spec==json.loads(read(N/'candidate-numbered-root-r1-spec.json'))
assert native['source']==spec['source']=='dd3724011258f5a8a748fee179ef511d71ecee02'
assert native['resolveExit']==native['testExit']==native['controllerOutcomeExit']==native['rawOutcomeExit']==0
assert native['nativeAcceptance'] is True and native['productAcceptance']=='NOT_ASSERTED'
assert native['cancellationSignal'] is None and native['originalReferenceCaptureOnly'] is False
assert native['expectedMethods']==spec['methods'] and len(spec['methods'])==10 and len(spec['classes'])==6
assert all(spec[k] is False for k in ['captureOriginalBodyOracle','captureOriginalFootnoteOracle','captureOriginalNumberedRootOracle','captureOriginalStyledOracle'])
assert native['ownedClosureVerified'] and native['inputsStable'] and native['dependencyStable'] and native['additionalInputsStable']
assert native['inputCount']==294 and native['dependencyCount']==417 and native['additionalInputCount']==71
assert native['writerSHA256']==spec['writerSHA256']=='b670d1d99478e73280ef4247380abc44255bed4ed35fe2af24ddb5ca7ed08ae1'
assert native['contextFixtureSHA256']==spec['contextFixtureSHA256']=='743682c59393dca9a0e0e58b1cc9a6fe62fb83b7bc9ec3c7955cb4c281a2ac2c'
assert len(native['artifactFiles'])==136 and sum(x['bytes'] for x in native['artifactFiles'].values())==250253142
assert [sum(n.endswith(ext) for n in native['artifactFiles']) for ext in ['.rgba.deflate','.json','.pdf']]==[55,49,32]
for label,count in [('inputs',294),('dependency',417),('additional-inputs',71)]:
    before=json.loads(read(R/(label+'-before.json')));after=json.loads(read(R/(label+'-after.json')))
    assert before==after and len(before)==count
references=json.loads(read(R/'additional-inputs-before.json'))
assert references==native['additionalInputs'] and sum(x['bytes'] for x in references.values())==239563156
assert {n:{'bytes':v['bytes'],'sha256':v['sha256']} for n,v in references.items()}==spec['additionalInputFiles']
assert {n:v['gitBlob'] for n,v in references.items()}==spec['additionalInputGitBlobs']
log=read(R/'native-test.log','caf903000a832095f4dae0ad02edefdf2f5052b8d5a8d92525804234ec4aa058').decode()
events=re.findall(r"Test Case '-\[(?:\w+\.)?(\w+) (test\w+)\]' (started|passed|failed)",log)
expected=[(x['class'],x['method']) for x in spec['methodPairs']]
for event,key in [('started','startedMethods'),('passed','passedMethods'),('failed','failedMethods')]:
    pairs=[(c,m) for c,m,e in events if e==event]
    assert [m for c,m in pairs]==native[key]
    assert collections.Counter(pairs)==collections.Counter(expected if event!='failed' else [])
assert [list(x) for x in re.findall(r'Executed (\d+) tests?, with (\d+) failures? \((\d+) unexpected\)',log)]==native['nativeCaseSummaries']==[['1','0','0'],['1','0','0'],['2','0','0'],['3','0','0'],['1','0','0'],['2','0','0'],['10','0','0'],['10','0','0']]
assert not [line for line in log.splitlines() if 'error:' in line or 'XCTAssert' in line or 'threw error' in line]
oracle=json.loads(read(B/'pdf-numbered-root-original-reference-final-r1/numbered-root-original-oracle.json','70a6183b05b8b9605ee6755094865cfdcf787a206c739ae9a5ef92831de13402'))
assert oracle['schema']=='pinkha-original-numbered-root-oracle/1' and len(oracle['cases'])==4
assert oracle['productionUnboundedLayoutOption'] is False and oracle['testOnlyExplicitWholeContextOption'] is True
assert oracle['originalWriterSHA256']=='fa65771d932849f2d17dec2388672b03b12f793a20a704d3c8e30b57c7140e79'
assert oracle['RGBAByteTolerance']==0 and oracle['absoluteOriginTolerance']==0.000001
assert oracle['copy804']==oracle['color69']=='OPEN' and oracle['fullPDFPaintingAndApp']=='NOT_ASSERTED'
for case in oracle['cases']:
    name=str(P(spec['originalNumberedOracle']['path']).parent/case['file'])
    assert references[name]['bytes']==case['bytes'] and references[name]['sha256']==case['sha256'] and case['defaultTypesetterReturnedNil'] is True
reference=json.loads(read(B/'pdf-numbered-root-original-reference-final-r1/result-controller.json','cbfc5dc56516ddeab3a8fd8712d556d6c37b310dc129360f027bde69a8c4addc'))
red=json.loads(read(B/'pdf-numbered-root-baseline-r1-final/actual-native-result.json','a9cd9c3007e34956d897aa9a4be4a540ab4625ca8435975e193de07e8f41c042'))
assert reference['source']==spec['previous']['source']=='0434644ea14d526e5e4583237deaa2022a9332f9'
assert reference['nativeAcceptance'] is True and reference['originalReferenceCaptureOnly'] is True and len(reference['passedMethods'])==1 and reference['failedMethods']==[]
assert reference['nativeCaseSummaries']==[['1','0','0']]*3 and len(reference['artifactFiles'])==37
assert red['source']==spec['retainedOriginalNumberedBaseline']['source']=='27759903b7abe28c75f732c30aea1fcfbc585099'
assert red['nativeAcceptance'] is False and red['passedMethods']==[] and len(red['failedMethods'])==2
assert red['nativeCaseSummaries']==[['2','8','0']]*3 and len(red['artifactFiles'])==24
for key in ['previous','retainedOriginalNumberedBaseline']:
    prior=spec[key]
    assert all(k in prior for k in ['manifest','manifestSHA256','bundle','closedPacket','closedPacketSHA256','receipt','receiptSHA256','independentClosure','independentClosureSHA256','archiveManifest','archiveManifestSHA256','sealResult','sealResultSHA256'])
outer=json.loads(read(R/'outer.json','a747f95c874e050c4aa0aa1adf66d351744e5675ca456c30c2aff9bed3683e1c'))
assert outer['allOriginalProcessesClosed'] is True and outer['status']=='ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED' and outer['exitCode']==0
for phase in native['phases']:
    assert phase['wait4ReapedExactOwnPID'] and phase['closure']=={'pid':'ESRCH','group':'ESRCH'}
    assert phase['cancellationSignal'] is None and not phase['sentSIGKILL'] and phase['stopReason'] is None
proof=json.loads(read(R/'independent-closure.json','93780918589f17dd6fa82547c0a621f67eca136a6321d66f94d8a72bfc6f7fa8'))
assert proof['status']=='ACTUAL_CANDIDATE_RESULT_AND_INDEPENDENT_CLOSURE_VERIFIED' and proof['allOwnObserverGroupsClosed']
assert len(proof['observerChildren'])==16
for row in proof['observerChildren']:assert row['retired'] and row['wait4ReapedExactOwnPID'] and not row['groupObservationAfterRetirement']
for name,digest in [('native-lease.json','ac7071247a73742421511a06251c78ba457cff641105ddf6d6fcdb3eb413cf76'),('launch-lease.json','8a8dcaa90c925b5689a9c300eb9aef98bacbf02cf44db7fa302b4625aad12cef')]:
    v=json.loads(read(R/name,digest));assert v['state']=='finished' and v['closure_state']=='verified' and not v.get('closure_pending',False) and v['exit']==0
schema_row=put('actual-retained-schema-preflight-r2.json',enc({'schema':'pinkha-candidate10-custody-retained-schema/1','status':'GCP_RETAINED_JSON_SCHEMA_EXACT','sealerSHA256':sha(seal),'nativeRawSHA256':'6739450a9f9961224da9fa8783de21ad80a7ee7b2f2ff14965d4fe60c95309aa','candidateMethods':10,'failed':0,'historicalReference':'1 PASS','historicalBaseline':'2 FAIL /8 assertions','source':294,'Kit':417,'references':71,'artifacts':136,'macInvocations':0,'sealerExecuted':False,'rootHeadersUnused':True,'futureCurrentRootPredicate':False,'historicalRootEA0Unchanged':True}))

paths=[]
def include(directory,names):
    for name in names.split():paths.append((directory+'/'+name,B/directory/name))
include(N.name,'''README.md candidate-numbered-root-r1-remote.py candidate-numbered-root-r1-spec.json
candidate-numbered-root-r1-strict-ssh.py candidate-source-freeze-r1.json controller-binding.diff
gcp-source-readback.json native-bindings.json numbered-root-candidate-controller-r1.py
prepare-numbered-candidate-native10-r1.py public-source-readback.json remote-binding.diff
root-full-source-verification-r1.json root-native-candidate10-grant-public-readback-r1.json
root-native-candidate10-grant-r1.json root-native-source-review-r1.json run-candidate-numbered-root-r1.py
source-binding-verification.json spec-binding.diff ssh-binding.diff verify-candidate-native10-bindings-r1.py wrapper-binding.diff''')
include(O.name,'''actual-transport-binding.json candidate-native-actual-evidence-index-r1.json
candidate-native-independent-observer-r1.py candidate-native-independent-readback-r1-ssh.py
candidate-native-independent-readback-r1.stderr candidate-native-independent-readback-r1.stdout
candidate-native-independent-readback-r1.transport.json public-readback-r1.json
root-helper-count-premise-r1.json root-native-actual-disposition-r1.json source-binding.json template-to-bound-observer.diff''')
for p in sorted(R.iterdir()):
    assert p.is_file() and not p.is_symlink()
    paths.append((O.name+'/readback/'+p.name,p))
assert len(list(R.iterdir()))==17
include(C.name,'''README.md candidate-launch-copy-independent-closure-r2.stderr
candidate-launch-copy-independent-closure-r2.transport.json candidate-launch-copy-r2-finished-lease.json
candidate-launch-copy-r2-independent-closure.json candidate-launch-copy-r2-raw-receipt.json
candidate-launch-copy-r2.py candidate-launch-copy-r2-ssh.py launch-copy-r1-transport.json
launch-copy-r1-transport.stderr launch-copy-r1-transport.stdout public-source-readback.json
root-source-copy-actual-disposition-r2.json root-source-copy-grant-r2.json root-source-copy-review-r2.json
source-binding-verification.json source-history-r1.json''')
for suffix in ['json','stdout','stderr']:
    name='pdf-numbered-root-candidate-numbered-root-r1-transport.'+suffix;paths.append((name,B/name))
for name in ['candidate-full-seal-source.diff','source-derivation.json','accepted-original-reference-sealer-38c7.py','prepare-candidate-full-seal-r1.py','prepare-candidate-full-seal-bindings-r1.py','prepare-candidate-full-seal-bindings-r2.py','prepare-candidate-full-seal-bindings-r3.py','prepare-candidate-full-seal-own-source-r2.py','source-derivation-r2.json','own-source-reserve-r1-to-r2.diff','binding-preparation-failure-r1.json','binding-generator-r1-to-r2.diff','actual-retained-schema-preflight-r2.json']:
    paths.append(('custody-source/'+name,D/name))
files={}
for name,path in paths:
    assert name not in files and '..' not in P(name).parts and not P(name).is_absolute()
    raw=read(path);assert len(raw)<=4*1024**2,(str(path),len(raw))
    files[name]={'bytes':len(raw),'sha256':sha(raw),'base64':base64.b64encode(raw).decode()}

# These numeric probes are diagnostic-only. Historical ownership is permanently
# retired; no signal other than zero, no stale identity cleanup, no Mac observer.
observations=[]
for name in ['pdf-numbered-root-candidate-numbered-root-r1-transport.json',O.name+'/candidate-native-independent-readback-r1.transport.json']:
    path=B/name;raw=read(path);receipt=json.loads(raw)
    assert receipt['exitCode']==0 and receipt['allOwnedTransportProcessesClosed'] is True and len(receipt['retired'])==1
    retired=receipt['retired'][0];assert retired['retired'] and retired['wait4ReapedExactOwnPID'] and retired['futureSignalAuthority'] is False
    pid=retired['pid'];current={'numericPID':pid,'numericPGID':pid,'groupMembers':[]}
    for p in P('/proc').iterdir():
        if not p.name.isdigit():continue
        try:text=(p/'stat').read_text()
        except (FileNotFoundError,ProcessLookupError):continue
        suffix=text[text.rfind(')')+2:].split();assert len(suffix)>2
        if int(suffix[2])==pid:current['groupMembers'].append(int(p.name))
    for key,fn in [('pidProbe',os.kill),('groupProbe',os.killpg)]:
        try:fn(pid,0);current[key]='PRESENT'
        except ProcessLookupError:current[key]='ESRCH'
        except PermissionError:current[key]='EPERM'
    assert current['pidProbe']==current['groupProbe']=='ESRCH' and not current['groupMembers']
    observations.append({'path':str(path),'bytes':len(raw),'sha256':sha(raw),'historicalOwnedClosure':retired,'currentReadOnlyObservation':current})
payload=enc({'files':files,'gcpPriorSSHObservation':observations})
assert len(payload)<=16*1024**2
payload_row=put('candidate-full-seal-r2-payload.json',payload)
template=read(ACCEPTED/'original-reference-full-seal-r1-ssh.py','f47b3e342c7d4717b560eacf650ec5dad2f90f106c667c7f3b7f6fc55c5f82cc').decode()
put('accepted-file-backed-ssh-f47b-r2.py',template.encode())
changes=[
 ('One finite immutable original-reference custody seal; no native, cache or Git mutation.','One finite immutable candidate10 custody seal; no native, cache or Git mutation.'),
 ('pdf-numbered-root-original-reference-full-seal-r1','pdf-numbered-root-candidate-full-seal-r1'),
 ('original-reference-full-seal-r1.py','candidate-full-seal-r2.py'),
 ('original-reference-full-seal-r1-payload.json','candidate-full-seal-r2-payload.json'),
 ('38c7fbc449fbc6eefd1dae6ec36b67676309918be81caf54e468a969fc90d2b6',sha(seal)),
 ('f341893c34695d1fd0ba71589d40adc8a9bcb848b5025891cc633d6b8f6254d3',sha(payload)),
 ('pinkha-numbered-root-original-reference-full-seal-ssh/1','pinkha-numbered-root-candidate-full-seal-ssh/1'),
 ("'referenceSource':'0434644ea14d526e5e4583237deaa2022a9332f9'","'candidateSource':'dd3724011258f5a8a748fee179ef511d71ecee02'"),
 ('REFERENCE.stat().st_size==33443','REFERENCE.stat().st_size=='+str(len(seal))),
 ('PAYLOAD.stat().st_size==1462243','PAYLOAD.stat().st_size=='+str(len(payload))),
 ('ORIGINAL_REFERENCE_FULL_PACKET_SEALED','CANDIDATE_FULL_PACKET_SEALED'),
]
ssh=template;applied=[]
for old,new in changes:
    count=ssh.count(old);assert count>0 and new not in ssh,(old,count)
    ssh=ssh.replace(old,new);applied.append({'old':old,'new':new,'count':count})
assert functions(ssh)==functions(template) and len(functions(ssh))==9
back=ssh
for change in reversed(applied):
    assert back.count(change['new'])==change['count'];back=back.replace(change['new'],change['old'])
assert back==template;ast.parse(ssh)
ssh_row=put('candidate-full-seal-r2-ssh.py',ssh.encode())
diff=''.join(difflib.unified_diff(template.splitlines(True),ssh.splitlines(True),fromfile='accepted-f47b',tofile='candidate-full-seal-ssh'))
diff_row=put('strict-ssh-binding-r2.diff',diff.encode())
proof={'schema':'pinkha-candidate10-custody-source-binding/1','executed':False,'macInvocations':0,'nativeInvocations':0,
 'candidateSource':spec['source'],'sealer':{'file':'candidate-full-seal-r2.py','bytes':len(seal),'sha256':sha(seal)},
 'payload':payload_row,'ssh':ssh_row,'sshDelta':diff_row,'actualSchemaPreflight':schema_row,
 'acceptedSSH':{'bytes':len(template.encode()),'sha256':sha(template.encode())},'unchangedSSHFunctions':list(functions(ssh)),
 'fullSSHInverseExact':True,'substitutions':applied,'copiedInputFiles':{n:{k:v for k,v in row.items() if k!='base64'} for n,row in files.items()},
 'copiedInputBytes':sum(v['bytes'] for v in files.values()),'payloadJSONSourcePreparationBoundBytes':16*1024**2,
 'ownSourceReserveExplicitInAdmission':True,'custodyDiskBytes':1536*1024**2,'memoryBytes':256*1024**2,'remoteSeconds':300,'strictSSHSeconds':340,
 'sourceForecastSeparate':{'diskBytes':160*1024**2,'memoryBytes':256*1024**2},'knownNativePayloadMinimumBytes':533374840,
 'artifactFiles':136,'artifactBytes':250253142,'originalReferenceFiles':71,'originalReferenceBytes':239563156,
 'originalNumberedBitmaps':32,'originalStyledBitmaps':23,'historicalReferenceOriginalSource':spec['previous']['source'],
 'retainedRedBaselineSource':spec['retainedOriginalNumberedBaseline']['source'],'historicalRootEA0Unchanged':True,
 'currentRootRefPredicate':'NONE; accepted sealer never reads or mutates Root repository',
 'halfBudgetGuardUnchanged':True,'historicalEngineHoldRelease':'NOT_ASSERTED','productAcceptance':'NOT_ASSERTED','copy804':'OPEN','color69':'OPEN'}
binding_row=put('custody-source-binding-r2.json',enc(proof))
print(json.dumps({'directory':str(D),'payload':payload_row,'ssh':ssh_row,'binding':binding_row,'delta':diff_row,'schema':schema_row,
 'inputFiles':len(files),'inputBytes':sum(v['bytes'] for v in files.values()),'executed':False,'nativeInvocations':0},sort_keys=True))
