from pathlib import Path
import ast,base64,difflib,hashlib,json,datetime
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
R2=B/'pdf-hebrew-punctuation-root-stream-verifier-r2'
FD=B/'pdf-hebrew-punctuation-root-stream-failure-diagnosis-r1'
R3=B/'pdf-hebrew-punctuation-root-stream-verifier-r3'
oldPath=R2/'verify-original-punctuation-packet-stream-r2.py'
old=oldPath.read_text();assert hashlib.sha256(old.encode()).hexdigest()=='b630add157984303f6a35771d7cc2762bf22c6cfd85f0ff21cbb9557940da2f8'
remotePath=B/'pdf-hebrew-punctuation-baseline-full-seal-r2/transfer-r1/hebrew-punctuation-packet-transfer-r1.py'
oldRemote=remotePath.read_text();assert hashlib.sha256(oldRemote.encode()).hexdigest()=='ed9cf147645f6adca528c6b40542e329615ec292b61c0ff489f4fbe8d60f08ce'
def definitions(s):return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
def meta(p):
 b=p.read_bytes();return {'path':str(p),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
protected=[
 (oldPath,'b630add157984303f6a35771d7cc2762bf22c6cfd85f0ff21cbb9557940da2f8'),
 (remotePath,'ed9cf147645f6adca528c6b40542e329615ec292b61c0ff489f4fbe8d60f08ce'),
 (R2/'root-stream-r2.receipt.json','80a384270f0cf6be34ba28a829d0d98ef298bb6c9db4909c3155ba0123ac4ca4'),
 (R2/'root-stream-r2.stderr','45ad7bb256ec0fe9fca94a66b904dc2d7a4fd62027fdcb0e29180f2987077a75'),
 (FD/'closure-r1/failed-stream-readonly.stdout','3d869bb438233c86edf4cfc9bbc41af72a0cc61e92924c2ae01dee6b9e9d7ea2'),
 (FD/'closure-r1/failed-stream-closure-r1.transport.json','bb695095bc9e863ab0f1379ead4417f95c49b57052d438b443afbdf08e54539d'),
 (FD/'actual-stream-job-r1.json','023a11d0935483f223a6a97769d81327c0cd04d13f68b5fafbbf053bfa83fb6a'),
 (FD/'actual-owned-accounting-cost-r2.json','75f65271a1e32b244530b34f95161ba3c5e238786f8cd44f179c54c39849bef2')]
bindings=[]
for p,d in protected:
 row=meta(p);assert row['sha256']==d;bindings.append(row)
failed={'path':'/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/hebrew-punctuation-baseline-r1-packet-transfer-r1.json','bytes':3372,'sha256':'32bbdce4cf3e6785482751d81c4e3a1932726b00ff1d98b14360714e56d79242','pid':38831,'pgid':38831}
remote=oldRemote
remoteSteps=[]
def replace_remote(a,b):
 global remote
 assert remote.count(a)==1,(a,remote.count(a))
 before=hashlib.sha256(remote.encode()).hexdigest();remote=remote.replace(a,b,1)
 remoteSteps.append({'old':a,'new':b,'beforeSHA256':before,'afterSHA256':hashlib.sha256(remote.encode()).hexdigest()})
replace_remote("OUT=BASE/'coordination/hebrew-punctuation-baseline-r1-packet-transfer-r1.json'","OUT=BASE/'coordination/hebrew-punctuation-baseline-r1-packet-transfer-r2.json'")
replace_remote("assert isinstance(CUSTODY_EXPECTED,dict), 'UNBOUND actual successful independent custody observer; transfer forbidden'","PRIOR_STREAM_FAILURE="+repr(failed)+"\nassert isinstance(CUSTODY_EXPECTED,dict), 'UNBOUND actual successful independent custody observer; transfer forbidden'")
replace_remote("try:\n previous=P(CUSTODY_EXPECTED['path'])",r"""try:
 prior=j(PRIOR_STREAM_FAILURE['path'],PRIOR_STREAM_FAILURE['sha256'])
 assert record(PRIOR_STREAM_FAILURE['path'])=={key:PRIOR_STREAM_FAILURE[key] for key in ['path','bytes','sha256']}
 assert prior['status']=='PACKET_TRANSFER_FAILED' and prior['pid']==PRIOR_STREAM_FAILURE['pid'] and prior['pgid']==PRIOR_STREAM_FAILURE['pgid']
 assert prior['spawnedChildren']==0 and prior['nativeInvocations']==0
 priorObservation=observe(PRIOR_STREAM_FAILURE['pid'],PRIOR_STREAM_FAILURE['pgid']);assert closed(priorObservation)
 proof['priorFailedStreamProof']=record(PRIOR_STREAM_FAILURE['path']);proof['priorFailedStreamCurrentObservation']=priorObservation
 previous=P(CUSTODY_EXPECTED['path'])""")
ast.parse(remote);assert definitions(remote)==definitions(oldRemote)
newRemoteSHA=hashlib.sha256(remote.encode()).hexdigest()
source=old
sourceSteps=[]
def replace_source(a,b):
 global source
 assert source.count(a)==1,(a[:150],source.count(a))
 before=hashlib.sha256(source.encode()).hexdigest();source=source.replace(a,b,1)
 sourceSteps.append({'old':a,'new':b,'beforeSHA256':before,'afterSHA256':hashlib.sha256(source.encode()).hexdigest()})
replace_source(str(R2),str(R3))
replace_source("ERR=BASE/'root-stream-r2.stderr';STDIN=BASE/'root-stream-r2.stdin';RECEIPT=BASE/'root-stream-r2.receipt.json'","ERR=BASE/'root-stream-r3.stderr';STDIN=BASE/'root-stream-r3.stdin';RECEIPT=BASE/'root-stream-r3.receipt.json'")
replace_source("REMOTE_SHA='ed9cf147645f6adca528c6b40542e329615ec292b61c0ff489f4fbe8d60f08ce'","REMOTE_SHA='"+newRemoteSHA+"'")
oldB64=base64.b64encode(oldRemote.encode()).decode()
replace_source(oldB64,base64.b64encode(remote.encode()).decode())
replace_source("CANCEL=None;ACTIVE={};RETIRED={};child=None;code=125","""CANCEL=None;ACTIVE={};RETIRED={};child=None;code=125
ACCOUNTING={'lastFullCheckStarted':None,'currentGroupRSS':0,'immutableNodes':None,'immutableBytes':0,
 'samples':0,'maximumFullCheckGapSeconds':0.0}
ACCOUNTING_INTERVAL_SECONDS=0.05
ACCOUNTING_MAXIMUM_GAP_SECONDS=0.1""")
newBudget=r"""def budget(force=False):
 # Every checkpoint retains cancellation, deadline, self-peak, cached group peak,
 # mutable-output size and exact 256MiB/8MiB enforcement. Expensive full group
 # enumeration and immutable-metadata checks run at most 50ms apart in the active loop.
 assert CANCEL is None and time.monotonic()<STOP, ('bounded stream cancelled/deadline',CANCEL)
 at=time.monotonic()
 own=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
 retired=max([v['kernelMaximumRSSBytes'] for v in RETIRED.values()],default=0)
 last=ACCOUNTING['lastFullCheckStarted']
 if force or last is None or at-last>=ACCOUNTING_INTERVAL_SECONDS:
  current=0
  for pid in list(ACTIVE):
   for n in group(pid):
    try:
     lines=(P('/proc')/str(n)/'status').read_text().splitlines()
     values=[int(line.split()[1])*1024 for line in lines if line.startswith('VmRSS:')]
     current+=values[0] if values else 0
    except (FileNotFoundError,ProcessLookupError):pass
  immutable={}
  for p in BASE.iterdir():
   s=p.lstat()
   assert stat.S_ISREG(s.st_mode) and not p.is_symlink(),('unexpected metadata node',str(p))
   if p not in (ERR,STDIN,RECEIPT):
    immutable[p.name]=[s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns]
  if ACCOUNTING['immutableNodes'] is None:
   ACCOUNTING['immutableNodes']=immutable
   ACCOUNTING['immutableBytes']=sum(row[5] for row in immutable.values())
  else:assert immutable==ACCOUNTING['immutableNodes'],'immutable stream source metadata changed'
  gap=0.0 if last is None else at-last
  ACCOUNTING.update(lastFullCheckStarted=at,currentGroupRSS=current,samples=ACCOUNTING['samples']+1,
   maximumFullCheckGapSeconds=max(ACCOUNTING['maximumFullCheckGapSeconds'],gap))
  assert last is None or gap<=ACCOUNTING_MAXIMUM_GAP_SECONDS,('full accounting checkpoint gap',gap)
 mutable=0
 for p in (ERR,STDIN,RECEIPT):
  if os.path.lexists(p):
   s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink(),('unexpected mutable output node',str(p))
   mutable+=s.st_size
 size=ACCOUNTING['immutableBytes']+mutable
 assert size<=4*MIB,('bounded live metadata; reserve 4MiB for final proof',size)
 current=ACCOUNTING['currentGroupRSS']
 assert own+max(current,retired)<=256*MIB,('aggregate stream RSS',own,current,retired)
 return {'selfKernelPeakBytes':own,'liveOwnedGroupRSSBytes':current,'retiredChildKernelPeakBytes':retired,
  'metadataBytes':size,'fullAccountingSamples':ACCOUNTING['samples'],'samplingIntervalSeconds':ACCOUNTING_INTERVAL_SECONDS,
  'maximumFullAccountingGapSeconds':ACCOUNTING['maximumFullCheckGapSeconds']}
"""
replace_source(definitions(old)['budget'],newBudget.rstrip())
priorBlock="PRIOR_FAILURE_BINDINGS="+repr(bindings)+r"""
for row in PRIOR_FAILURE_BINDINGS:
 p=P(row['path']);s=p.lstat()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_size==row['bytes']
 assert sha(p)==row['sha256'],('preserved failed stream input',str(p))
priorResult=json.loads(P(PRIOR_FAILURE_BINDINGS[2]['path']).read_bytes())
assert priorResult['status']=='ROOT_STREAM_VERIFICATION_FAILED' and priorResult['exitCode']==125
assert priorResult['allOwnedTransportProcessesClosed'] is True and priorResult['activePIDs']==[]
priorClosure=json.loads(P(PRIOR_FAILURE_BINDINGS[4]['path']).read_bytes())
assert priorClosure['status']=='READ_ONLY_CONTRACT_OBSERVED' and priorClosure['active']==[] and priorClosure['retired']==[]
q=priorClosure['failedReaderCurrentObservation']
assert q=={'numericPID':38831,'numericPGID':38831,'pidProbe':'ESRCH','groupProbe':'ESRCH','groupMembers':[]}
assert priorClosure['protectedPacket']['sha256']==PACKET_SHA256 and priorClosure['protectedPacket']['bytes']==PACKET_BYTES
assert priorClosure['protectedPacket']['stableBeforeAfter'] is True
priorTransport=json.loads(P(PRIOR_FAILURE_BINDINGS[5]['path']).read_bytes())
assert priorTransport['status']=='READ_ONLY_OBSERVATION_CLOSED' and priorTransport['allOwnedTransportProcessesClosed'] is True
assert priorTransport['activePIDs']==[] and priorTransport['remoteExit']==0 and priorTransport['exitCode']==0
"""
replace_source("manifest=manifest_checked()",priorBlock+"\nmanifest=manifest_checked()")
replace_source("r['metadataAndMemoryBefore']=budget()","r['metadataAndMemoryBefore']=budget(force=True)")
replace_source("  compressed=CompressedPipe(child.stdout)","  r['metadataAndMemoryAfterSpawn']=budget(force=True)\n  compressed=CompressedPipe(child.stdout)")
replace_source("  compressed.close()\n  while child.pid in ACTIVE:","  compressed.close()\n  r['metadataAndMemoryAfterEOF']=budget(force=True)\n  while child.pid in ACTIVE:")
replace_source("  assert child.returncode==0,('remote packet reader',child.returncode)","  assert child.returncode==0,('remote packet reader',child.returncode)\n  r['metadataAndMemoryAfterRetirement']=budget(force=True)")
replace_source("  observations=proof['independentObserverCurrentClosure'];assert len(observations)==15","""  assert proof['priorFailedStreamProof']=={'path':'/Users/m1/builds/pinkha-next-pdf-numbered-root-255b921a/coordination/hebrew-punctuation-baseline-r1-packet-transfer-r1.json','bytes':3372,'sha256':'32bbdce4cf3e6785482751d81c4e3a1932726b00ff1d98b14360714e56d79242'}
  assert proof['priorFailedStreamCurrentObservation']=={'numericPID':38831,'numericPGID':38831,'pidProbe':'ESRCH','groupProbe':'ESRCH','groupMembers':[]}
  observations=proof['independentObserverCurrentClosure'];assert len(observations)==15""")
replace_source("  'clientSHA256':sha(__file__),'remoteSourceSHA256':REMOTE_SHA,'manifest':","  'priorFailedStreamInputs':PRIOR_FAILURE_BINDINGS,'clientSHA256':sha(__file__),'remoteSourceSHA256':REMOTE_SHA,'manifest':")
replace_source(" signal.setitimer(signal.ITIMER_REAL,0)\n try:\n  try:",""" signal.setitimer(signal.ITIMER_REAL,0)
 if compressed is not None:
  r['actualCompressedPrefix']={'bytes':compressed.count,'sha256':compressed.digest.hexdigest(),'eof':compressed.eof,
   'completeAcceptanceRequiresFullPhysicalStreamAndRemoteZeroExit':True}
 r['accountingSummary']={k:ACCOUNTING[k] for k in ['samples','maximumFullCheckGapSeconds','currentGroupRSS','immutableBytes']}
 try:
  try:""")
ast.parse(source)
beforeDefs=definitions(old);afterDefs=definitions(source)
assert set(beforeDefs)==set(afterDefs)
assert all(afterDefs[n]==s for n,s in beforeDefs.items() if n!='budget')
for n in ['CompressedPipe','GzipStream','manifest_checked','verify_stream']:assert afterDefs[n]==beforeDefs[n]
def indexed_inverse(a,b):
 al=a.splitlines(True);bl=b.splitlines(True);ops=[]
 for tag,i,j,k,l in difflib.SequenceMatcher(None,al,bl,autojunk=False).get_opcodes():
  if tag=='equal':continue
  ops.append({'tag':tag,'oldStart':sum(map(len,al[:i])),'oldEnd':sum(map(len,al[:j])),'newStart':sum(map(len,bl[:k])),'newEnd':sum(map(len,bl[:l])),'old':''.join(al[i:j]),'new':''.join(bl[k:l])})
 value=a
 for o in reversed(ops):assert value[o['oldStart']:o['oldEnd']]==o['old'];value=value[:o['oldStart']]+o['new']+value[o['oldEnd']:]
 assert value==b
 for o in reversed(ops):assert value[o['newStart']:o['newEnd']]==o['new'];value=value[:o['newStart']]+o['old']+value[o['newEnd']:]
 assert value==a
 return ops
for original,new,steps in [(old,source,sourceSteps),(oldRemote,remote,remoteSteps)]:
 v=new
 for step in reversed(steps):
  assert v.count(step['new'])==1
  v=v.replace(step['new'],step['old'],1)
  assert hashlib.sha256(v.encode()).hexdigest()==step['beforeSHA256']
 assert v==original
R3.mkdir(exist_ok=False)
files={
 'verify-original-punctuation-packet-stream-r3.py':source,
 'read-original-punctuation-packet-stream-r2.py':remote,
 'client-whole-inverse-r3.json':json.dumps({'parent':meta(oldPath),'newSHA256':hashlib.sha256(source.encode()).hexdigest(),'operations':indexed_inverse(old,source),'orderedExactReplacements':sourceSteps,'allDefinitionsExceptBudgetByteExact':True,'allFourStreamParserDefinitionsByteExact':True,'status':'SOURCE_ONLY_NOT_EXECUTED'},sort_keys=True,indent=2)+'\n',
 'remote-whole-inverse-r2.json':json.dumps({'parent':meta(remotePath),'newSHA256':newRemoteSHA,'operations':remoteSteps,'allDefinitionsByteExact':True,'status':'SOURCE_ONLY_NOT_EXECUTED'},sort_keys=True,indent=2)+'\n',
 'client.diff':''.join(difflib.unified_diff(old.splitlines(True),source.splitlines(True),fromfile='actual-failed-b630',tofile='source-only-r3')),
 'remote.diff':''.join(difflib.unified_diff(oldRemote.splitlines(True),remote.splitlines(True),fromfile='actual-failed-ed9',tofile='source-only-new-output-plus-old-closure'))
}
rows=[]
for n,text in files.items():
 p=R3/n
 with p.open('x') as f:f.write(text)
 rows.append(meta(p))
proof={'status':'SOURCE_ONLY_NOT_EXECUTED','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':rows,'clientChanges':len(sourceSteps),'remoteChanges':len(remoteSteps),'oldClientDefinitions':sorted(beforeDefs),'unchangedClientDefinitions':sorted(n for n in beforeDefs if n!='budget'),'unchangedRemoteDefinitions':sorted(definitions(oldRemote)),'originalParserAndManifestChecksUnchanged':True,'protectedActualFailureInputs':bindings,'maximumFullAccountingGapSeconds':0.1,'refreshThresholdSeconds':0.05,'limitsUnchanged':{'gcpSeconds':155,'remoteSeconds':120,'gcpMemoryBytes':268435456,'remoteMemoryBytes':268435456,'metadataBytes':8388608,'compressedBytes':32969833,'uncompressedMaximumBytes':536870912},'nativeInvocations':0,'manualHoldReleased':False}
with (R3/'source-bindings-r3.json').open('x') as f:json.dump(proof,f,sort_keys=True,indent=2);f.write('\n')
print(json.dumps(proof))
