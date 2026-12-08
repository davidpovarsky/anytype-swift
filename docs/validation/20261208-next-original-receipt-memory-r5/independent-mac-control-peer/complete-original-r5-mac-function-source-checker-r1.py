from pathlib import Path
import ast,base64,datetime,hashlib,json,os,subprocess
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
R=B/'root-supervisor-receipt-allocation-source-r5'
D=R/'mac-function-control-r1'
E=B/'pdf-root-r5-receipt-memory-source-peer-r1/mac-function-control-source-peer-r1'
E.mkdir(exist_ok=True)
seen={}
def read(p,want=None,size=None):
 p=Path(p);b=p.read_bytes();h=hashlib.sha256(b).hexdigest()
 if want:assert h==want,(str(p),h,want)
 if size is not None:assert len(b)==size,(str(p),len(b),size)
 seen[str(p)]={'path':str(p),'bytes':len(b),'sha256':h}
 return b
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode())
def funcs(b):
 text=b.decode();lines=text.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
def segment(b,node):return ast.get_source_segment(b.decode(),node)
def write(name,v):
 raw=(json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode();p=E/name
 with p.open('xb') as f:f.write(raw)
 return {'path':str(p),'bytes':len(raw),'sha256':sha(raw)}
entry= json.loads(read(D/'complete-original-mac-function-control-source-r5.json','5b6378d8d1b347c7cd0d74dc9e7893127144db80de5ae27f5f92547c215f2cac',31830))
curW=read(entry['writer']['path'],entry['writer']['sha256'],3972)
curR=read(entry['reader']['path'],entry['reader']['sha256'],18677)
oldW=read(entry['originalWriter']['path'],entry['originalWriter']['sha256'],3959)
oldR=read(entry['originalReader']['path'],entry['originalReader']['sha256'],16854)
producer=read(R/'run_original_revision_bookmarks.receipt-nested-framing-r1.py','f470e41c124a15e8a4df6d5ee010b4034ad665615b9d6e13d3196048948a107f',53736)
supervisor=read(R/'remote_supervisor.receipt-nested-framing-r1.py','9ba38ed68b790d56149d214a639f562db46e68371035a2f66066f432dfe74ab6',27706)
chains=[]
for label,old,new,ops in [('writer',oldW,curW,entry['writerOperations']),('reader',oldR,curR,entry['readerOperations'])]:
 t=old.decode()
 rows=[]
 for i,x in enumerate(ops):
  assert t.count(x['old'])==x['count'],(label,i,'forward count',t.count(x['old']),x['count'])
  t=t.replace(x['old'],x['new'])
  rows.append({'index':i,'count':x['count'],'oldSHA256':sha(x['old'].encode()),'newSHA256':sha(x['new'].encode())})
 assert t.encode()==new,(label,'forward')
 for i,x in reversed(list(enumerate(ops))):
  assert t.count(x['new'])==x['count'],(label,i,'reverse count',t.count(x['new']),x['count'])
  t=t.replace(x['new'],x['old'])
 assert t.encode()==old,(label,'reverse')
 chains.append({'name':label,'operations':len(ops),'originalBytes':len(old),'currentBytes':len(new),'forwardAndReverseExact':True,'rows':rows})
fw,fr,fs,fp=funcs(curW),funcs(curR),funcs(supervisor),funcs(producer)
assert set(fw)=={'put'}
assert fw['put']==fp['put']
assert set(fr)=={'sha','regular','reconcile'}
for n in fr:assert fr[n]==fs[n],n
oldRF=funcs(oldR)
for n in ('sha','regular'):assert oldRF[n]==fr[n]
# All 15 original module imports and the entire original argparse sequence remain.
def imports(b):return [segment(b,n) for n in ast.parse(b).body if isinstance(n,(ast.Import,ast.ImportFrom))]
assert len(imports(curR))==15 and imports(curR)==imports(oldR)==imports(supervisor)
def argsegment(b):
 t=b.decode();a=t.index('a = argparse.ArgumentParser()');z=t.index('args = a.parse_args()',a)+len('args = a.parse_args()')
 return t[a:z]
assert argsegment(curR)==argsegment(oldR)==argsegment(supervisor)
for text in (curW.decode(),curR.decode()):assert 'signal.alarm(18)' in text
assert 'HARD=time.monotonic()+17' in curR.decode()
# Only the inherited physical receipt adapter redirects the input pathname.
def classbody(b):
 n=next(n for n in ast.parse(b).body if isinstance(n,ast.ClassDef) and n.name=='OriginalReceiptControlPhase')
 return segment(b,n)
assert classbody(curR)==classbody(oldR).replace('root-original-member-framed-receipt-function-control-r4','root-original-nested-framed-receipt-function-control-r5')
# No process spawn or signaling call is introduced in either complete control.
for b in (curW,curR):
 calls=[]
 for n in ast.walk(ast.parse(b)):
  if isinstance(n,ast.Call):
   f=n.func
   name=(f.id if isinstance(f,ast.Name) else (f.attr if isinstance(f,ast.Attribute) else None))
   if name in ('Popen','run','system','kill','killpg','execv','execve','spawn','fork','waitpid'):calls.append(name)
 assert calls==[],calls
# Recompute every historical binding from the complete original retained evidence.
O=B/'engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r3-anonymous-compact/baseline'
A=O/'actual-outcome-intake-r3/complete-raw-read-r3/decoded-private-originals-r1'
raw=read(A/'026-receipt.json','987b059c15b805304871695ec6d196c67dc8a046abf0513985f6e11bd5dec375',2623473)
framed=read(R/'private-original-r3-receipt-nested-framed-r1.json','4bc2ecc939470c7bac1ac644cbf9feb20c8c176d36eb2db70a8d249d7394d580',2732244)
lease=read(A/'034-pinkha-next-revision-bookmark-255b921a-bookmark-baseline-r3-20261208.json','5e914ba4d4563cc502111ca8940c4fd60ddd4a337aba8e11bd14479a70bebef0',8279)
actualSpec=read(A/'002-executed-spec.json','5f13bf70b820f28635350fa01ae4f33859ace3118d6204a460c4e1688eced430',7184)
allocation=read(A/'027-root-allocation.json','e8bc399bb335c4d7c6b3fd14ae92023e97fce27e33f1f27a9772d7cbf4868dcb',1024)
controller=read(O/'run_original_revision_bookmarks.py','45e0917f969ab724f6e49ada4e8750360be8557001cf64947d46dcf781f73d9d',53129)
golden=json.loads(read(B/'root-supervisor-receipt-allocation-source-r4/original-r3-raw-full-result-golden-for-mac-control-r1.json','70dc6cf8dac795bd0e27a1128996496fee0c8bf40079b2dff29388684abf4c67',819))
v=json.loads(raw);lv=json.loads(lease)
assert json.loads(framed)==v
assert digest(v)==entry['fullOriginalValuesSHA256']==golden['fullOriginalRawValuesSHA256']=='5332c629a857b4df68b8d19dba91f89d31d6f44e2c6b203182b8150b993fc68c'
assert v['controller_pid']==v['controller_pgid']==79702 and v['exit']==1 and v['tests_run']==15
assert v['source']=='83eac610282470663ef9ae493070ee4576f07d49'
assert v['controllerSHA256']==sha(controller) and v['specSHA256']==sha(actualSpec) and v['allocationSHA256']==sha(allocation)
assert lv['controllerSHA256']==sha(controller) and lv['specSHA256']==sha(actualSpec) and lv['pid']==lv['pgid']==79702
assert v['agent_id']==lv['agent_id']=='agent-e5f3e53795564c35a8d9e0db3f7368b4'
assert v['run']==lv['run']=='chat-3c33b21eeb3f4aae90058dc1f3074308'
assert v['conversation_id']==lv['conversation_id']=='conv-255b921ab603498188a57fe1ea49dfdb'
assert v['innerChildrenClosed'] and v['allActualChildrenClosed'] and not v['closure_pending']
assert lv['state']=='finished' and lv['closure_state']=='verified' and not lv['closure_pending']
launched=[{'phase':i['label'],'pid':i['pid'],'pgid':i['pgid']} for i in v['commands'] if i.get('launchStarted') is True]
assert len(launched)==11
assert lv['owned_children']==launched[-len(lv['owned_children']):]
assert all(x.get('historicallyClosed') is True for x in lv['actual_children'])
# This is a data-only derivation of the unchanged reconcile result; no control executes.
result={'innerReceipt':golden['originalReceiptMetadata'],'innerLease':golden['leaseMetadata'],
 'nativeResult':{k:v.get(k) for k in ('status','exit','sourceStable','dependenciesStable','tests_run','nativeExit','nativeAcceptance','custodyComplete','cacheReuseSafe','actualCases','originalRouteStable','error')},
 'originalChildClosureCount':len(launched)}
assert digest(result)==entry['fullOriginalResultAfterOnlyPhysicalReceiptProvenanceNormalization']==golden['fullOriginalRawSupervisorResultSHA256']=='ada6d29824bb64d5e77c822cbe37eea2d87182a21cf1deedd27db2ca8821c1d9'
assert "'ada6d29824bb64d5e77c822cbe37eea2d87182a21cf1deedd27db2ca8821c1d9'" in curR.decode()
# Confirm frozen original failure and no artificial whole-supervisor acceptance.
assert v['actualCases']['passed']==13 and v['actualCases']['failed']==2
assert '"actualWholeSupervisor24MiBQualification":False' in curR.decode()
assert '"actualNewNativeInvocations":0' in curR.decode()
assert 'AFTER_RECONCILE<=24*MIB' in curR.decode()

# Independently decode all five critical fixed R5 publication bodies, without source execution.
fixed='4915ad9a45800cdd8287f77e30184507744170af'
prefix='docs/validation/20261208-next-original-receipt-memory-r5/'
public=[];responses=[]
for relative in ['remote_supervisor.receipt-nested-framing-r1.py','run_original_revision_bookmarks.receipt-nested-framing-r1.py','mac-function-control-r1/complete-original-mac-function-control-source-r5.json','mac-function-control-r1/write-own-original-nested-framed-receipt-mac-control-r5.py','mac-function-control-r1/read-own-complete-original-nested-framed-mac-control-r5.py']:
 api='repos/davidpovarsky/anytype-swift/contents/'+prefix+relative+'?ref='+fixed
 cp=subprocess.run(['gh','api',api],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=25,check=False)
 assert cp.returncode==0 and not cp.stderr
 response=json.loads(cp.stdout);body=base64.b64decode(response['content'])
 assert body==read(R/relative)
 assert hashlib.sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest()==response['sha']
 public.append({'ref':fixed,'path':response['path'],'bytes':len(body),'sha256':sha(body),'gitBlobSHA':response['sha'],'wholeBodyExact':True})
 responses.append({'request':api,'fullResponse':response})
publicPacket=write('complete-fixed-r5-function-control-public-bodies-r1.json',{'schema':'pinkha.independent-fixed-r5-function-control-publication/1','responses':responses})
fresh=read(E/'fresh-function-control-authority.private.json')
priorPeer=read(E.parent/'independent-original-r5-nested-receipt-source-review-r1.json','d27bea630309f5d73608c1393d4a93d2240f260e2c094fa48778243f48dd14ae',11172)

for k,x in seen.items():assert sha(Path(k).read_bytes())==x['sha256'],k
proof={'schema':'pinkha-independent-original-r5-mac-function-control-source-review/1',
 'atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'reviewer':{'agent_id':'agent-8af61d3d52e94198b2d2a0e250635bbb','run':'chat-f4487ab8e6b34c8dabbdda5d676e76ed','conversation_id':'conv-255b921ab603498188a57fe1ea49dfdb'},
 'verdict':'SOURCE_CLEAR_FOR_ROOT_ORIGINAL_FINITE_FUNCTION_OBSERVATION_ONLY',
 'actionableFindings':[],'fullFixedR5PublicBodies':public,'fullFixedR5PublicPacket':publicPacket,'freshAuthorityPrivateSHA256':sha(fresh),'acceptedWholeRuntimeSourcePeerSHA256':sha(priorPeer),'sourceInputs':list(seen.values()),'wholeFileInverses':chains,
 'functions':{'writerPutExactToF470':True,'readerShaRegularReconcileExactTo9BA':True,'original15ImportsExact':True,'originalArgparseExact':True,'originalPhysicalPhaseAdapterOnlyNamespaceLiteralChanged':True},
 'historicalBindings':{'completeRawBytes':len(raw),'completeFramedBytes':len(framed),'fullValuesIdentical':True,'fullValuesSHA256':digest(v),'fullUnchangedResultAfterReceiptProvenanceNormalizationSHA256':digest(result),'actualControllerSHA256':sha(controller),'actualExecutedSpecSHA256':sha(actualSpec),'actualAllocationSHA256':sha(allocation),'actualLeaseSHA256':sha(lease),'historicalPidOnly':79702,'retainedOriginalMethods':15,'retainedOriginalPass':13,'retainedOriginalFail':2,'retainedOriginalChildCount':11,'noHistoricalPIDSignalOrWait':True},
 'limits':{'originalAlarmSeconds':18,'originalReadDeadlineSeconds':17,'rootExistingSourceDiskMiB':256,'rootExistingSourceMemoryMiB':256,'currentRoleSHA256':entry['currentRoleSHA256'],'receiptCapBytes':16*1024*1024,'unchangedWholeSupervisorGuardBytes':24*1024*1024},
 'completeControlSourceSemantics':[
  'Writer first validates exact host, UID, policy, source receipt length/hash and own path absence. It creates only a fresh own private directory, owner.json and receipt.json using exact original put; existing source bytes and full metadata are checked unchanged.',
  'Reader opens only the exact own framed receipt through the inherited physical-path adapter. Historical phase, source/lease/controller/spec/allocation and PID identities remain validated as data; no historical process is signaled or waited.',
  'The exact9ba reconcile includes complete JSON values, bounded string cache, stream hash, original path/open-FD identities, fallback semantics and every original validation predicate.',
  'Full result normalization changes only the physical receipt provenance fields for equivalence comparison. The actual receipt path/hash remain separately emitted.',
  'RSS is measured after all original imports and the complete original reconcile. Any below-24-MiB observation is function-only. It does not qualify the whole supervisor, Native, archive/live custody or current process closure.'
 ],
 'allInputsStable':True,'sourceControlRerunsByReviewer':0,'macActionsByReviewer':0,'nativeActionsByReviewer':0,'producerFilesEdited':0,'actualMacFunctionMeasurement':'NOT_RUN_BY_REVIEWER','wholeSupervisorAcceptance':False,'privateEvidencePolicy':'Raw receipts, lease bodies, authority and full task/HB responses remain private; this proof carries own statements and hash references only.'}
print(json.dumps(write('independent-original-r5-mac-function-control-source-review-r1.json',proof)))
