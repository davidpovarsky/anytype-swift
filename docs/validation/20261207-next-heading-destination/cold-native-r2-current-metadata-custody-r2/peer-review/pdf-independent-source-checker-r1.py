import pathlib,json,hashlib,ast,re,datetime,os,base64,shlex
B=pathlib.Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
H=B/'heading-destination-preclaim'
N=H/'cold-native-r2-current-metadata-custody-r2'
E=B/'pdf-heading-current-state-peer-review-r1'
def digest(b):return hashlib.sha256(b).hexdigest()
def ident(p):
 p=pathlib.Path(p);assert p.is_file() and not p.is_symlink();s=p.stat();b=p.read_bytes();a=p.stat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns)==(a.st_dev,a.st_ino,a.st_mode,a.st_size,a.st_mtime_ns)
 return b,{'path':str(p),'bytes':len(b),'sha256':digest(b),'gitBlob':hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()}
def checked(row):
 b,m=ident(row['path'])
 for k in ['bytes','sha256','gitBlob']:
  if k in row:assert m[k]==row[k],(row['path'],k,m[k],row[k])
 return b,m
def function_map(raw):
 source=raw.decode();lines=source.splitlines(keepends=True);out={}
 for n in ast.walk(ast.parse(source)):
  if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
   assert n.name not in out
   out[n.name]=''.join(lines[n.lineno-1:n.end_lineno]).encode()
 return out
def assignments(raw):
 out={}
 for n in ast.parse(raw.decode()).body:
  if not isinstance(n,ast.Assign) or len(n.targets)!=1 or not isinstance(n.targets[0],ast.Name):continue
  key=n.targets[0].id
  try:out[key]=ast.literal_eval(n.value)
  except (ValueError,TypeError):
   v=n.value
   if isinstance(v,ast.Call) and isinstance(v.func,ast.Attribute) and isinstance(v.func.value,ast.Name) and v.func.value.id=='json' and v.func.attr=='loads' and len(v.args)==1:
    out[key]=json.loads(ast.literal_eval(v.args[0]))
 return out
proof_raw,proof_meta=ident(N/'whole-current-state-custody-inverse-r2.json')
assert len(proof_raw)==69134 and digest(proof_raw)=='2eb45db02a028c0f563504fe8c2757b25e93d81ed8a824c4c1dd2d760b6a22d4'
proof=json.loads(proof_raw)
raws={};body_meta={};chain_results=[]
for kind,count in [('sealer',17),('launcher',10)]:
 old,om=checked(proof[kind+'Parent']);new,nm=checked(proof[kind+'Child']);raws[kind+'Old']=old;raws[kind+'New']=new;body_meta[kind+'Old']=om;body_meta[kind+'New']=nm
 operations=proof[kind+'Operations'];assert len(operations)==count;cursor=old;steps=[]
 for i,op in enumerate(operations):
  before=op['before'].encode();after=op['after'].encode()
  assert op['count']==1 and cursor.count(before)==1 and digest(cursor)==op['beforeSHA256'],(kind,i,'forward before')
  offset=cursor.index(before);updated=cursor.replace(before,after,1)
  assert digest(updated)==op['afterSHA256'] and updated.count(after)==1,(kind,i,'forward after')
  assert updated.replace(after,before,1)==cursor
  steps.append({'index':i,'label':op['label'],'offset':offset,'beforeLiteralBytes':len(before),'afterLiteralBytes':len(after),'beforeWholeSHA256':digest(cursor),'afterWholeSHA256':digest(updated),'wholeForwardAndInverseExact':True});cursor=updated
 assert cursor==new
 for op in reversed(operations):
  before=op['before'].encode();after=op['after'].encode();assert cursor.count(after)==1
  cursor=cursor.replace(after,before,1);assert digest(cursor)==op['beforeSHA256']
 assert cursor==old
 chain_results.append({'kind':kind,'parent':om,'successor':nm,'operations':steps,'wholeFinalByteInverseExact':True})
functions={}
for kind in ['sealer','launcher']:
 old=function_map(raws[kind+'Old']);new=function_map(raws[kind+'New']);assert set(old)==set(new)
 changed=[k for k in old if old[k]!=new[k]]
 if kind=='sealer':
  assert len(old)==31 and set(changed)=={'original_bindings','snapshot','native_path','main'}
  claimed={x['name']:x['sha256'] for x in proof['sealerFunctionsUnchanged']}
  assert set(claimed)==set(old)-set(changed) and len(claimed)==27
 else:
  assert len(old)==3 and changed==[]
  claimed={x['name']:x['sha256'] for x in proof['allLauncherFunctionsExact']}
 for name,sha in claimed.items():assert old[name]==new[name] and digest(new[name])==sha
 functions[kind]=[{'name':k,'parentBytes':len(old[k]),'successorBytes':len(new[k]),'parentSHA256':digest(old[k]),'successorSHA256':digest(new[k]),'rawUnchanged':old[k]==new[k]} for k in old]
oldseal=assignments(raws['sealerOld']);seal=assignments(raws['sealerNew'])
oldlaunch=assignments(raws['launcherOld']);launch=assignments(raws['launcherNew'])
for name in ['AGENT','CONVERSATION','RUN','ATTEMPT','SOURCE','RUNNER_SHA','SPEC_SHA','CONDITIONAL_GRANT_SHA','ACTUAL_DIRECT','EXTRA_FILES','HISTORY_PACKETS','ORIGINAL_LOCKS','CUSTODY_PEERS','ORIGINAL_PIDS','APP_PATHS']:
 assert oldseal[name]==seal[name],name
assert seal['AGENT']=='agent-30674a23edc04dc3b3771c6d255c64dd' and seal['RUN']=='chat-b7578f4c020e43849da5337f9fd906ab'
assert len(seal['ORIGINAL_PIDS'])==20 and len(seal['ORIGINAL_LOCKS'])==3 and len(seal['HISTORY_PACKETS'])==4 and len(seal['ACTUAL_DIRECT'])==21
assert launch['EXPECTED']==body_meta['sealerNew']['sha256']
assert launch['ROOT_GRANT_SHA256']=='UNBOUND_ROOT_HEADING_COLD_R2_CURRENT_STATE_CUSTODY_R2_GRANT'
oldinputs=oldlaunch['GCP_INPUTS'];newinputs=launch['GCP_INPUTS']
assert len(oldinputs)==52 and len(newinputs)==74 and len({r['path'] for r in newinputs})==74
assert newinputs[:52]==oldinputs
inputs=[checked(r)[1] for r in newinputs]
assert sum(r['bytes'] for r in inputs)==11232207
assert sum(r['bytes'] for r in inputs[:52])==8278075
metadata_raw,metadata_meta=ident(N/'current-metadata-observation-bindings-r1.json')
assert digest(metadata_raw)=='da9472a401c6fffd5b83bda236b348340519ef102aae5e28269b6605fde18a0e'
metadata=json.loads(metadata_raw)
assert seal['CURRENT_METADATA_OBSERVATIONS']==metadata['rows'] and seal['CURRENT_METADATA_PROVENANCE']==metadata['provenance']
prov=metadata['provenance'];current=metadata['rows'];assert len(current)==9
provenance={}
for key in ['actualMetadataRead','actualCompleteGCPValidation','rootActualMetadataReview','rootSourceAllocation']:
 raw,meta=checked(prov[key]);provenance[key]={'identity':meta,'value':json.loads(raw)}
actual=provenance['actualMetadataRead']['value'];validation=provenance['actualCompleteGCPValidation']['value'];root=provenance['rootActualMetadataReview']['value'];grant=provenance['rootSourceAllocation']['value']
assert provenance['rootSourceAllocation']['identity']['sha256']=='57d4dfdfaa05364f01da471d38c3d6bdd9168141205b558ccd1093c760088d18'
assert grant['MacInvocationAuthorized'] is False and grant['nativeAuthorized'] is False and grant['resourceRelease'] is False and grant['oldCustodyReplayAuthorized'] is False
assert grant['sourceOwnerAgent']==seal['AGENT'] and grant['sourceOwnerRun']==seal['RUN']
comparison=actual['historicalControlComparison'];rows=comparison['rows']
assert len(rows)==comparison['nodes']==112 and len({r['relative'] for r in rows})==112
changed={r['relative']:r for r in rows if r['differences']};unchanged={r['relative']:r for r in rows if not r['differences']}
assert len(changed)==9 and len(unchanged)==103 and set(changed)==set(comparison['changed'])==set(current)
valid_changed={r['relative']:r for r in validation['changed']};root_changed={r['relative']:r for r in root['changedHistoricalRows']}
assert set(changed)==set(valid_changed)==set(root_changed)
for name,row in changed.items():
 exact={k:row[k] for k in ['current','differences','expected']};assert current[name]==exact
 assert valid_changed[name]['current']==row['current'] and valid_changed[name]['expected']==row['expected']
 assert valid_changed[name]['differences']=={k:{'current':row['current'][k],'expected':row['expected'][k]} for k in row['differences']}
 assert root_changed[name]==row
 actual_diffs=[k for k,v in row['expected'].items() if row['current'].get(k)!=v];assert actual_diffs==row['differences']
 if name=='mac1-heading-destination-cold-r1':
  assert row['expected']['type']=='directory' and actual_diffs==['mtimeNs']
  assert row['expected']['mtimeNs']==1796672896829536529 and row['current']['mtimeNs']==1796682831561309840
  assert str(row['expected']['mtimeNs'])==root['historicalDirectoryMtimeNs'] and str(row['current']['mtimeNs'])==root['actualDirectoryMtimeNs']
 else:
  assert row['expected']['type']=='file' and actual_diffs==['inode']
  assert all(row['current'][k]==row['expected'][k] for k in ['bytes','sha256','mtimeNs','device','mode','uid','gid'])
 for section in ['current','expected']:
  for key in ['mtimeNs','ctimeNs']:
   if key in row[section]:assert type(row[section][key]) is int and row[section][key]>2**53
for row in unchanged.values():
 assert all(row['current'].get(k)==v for k,v in row['expected'].items())
stage_pin=seal['EXTRA_FILES']['source-stage/actual-stage.json']
matches=[r for r in inputs if r['sha256']==stage_pin['sha256'] and r['bytes']==stage_pin['bytes']]
assert matches;stage_raw,stage_meta=checked(matches[0]);stage=json.loads(stage_raw)
assert stage['existingNativeControlNodesBefore']==stage['existingNativeControlNodesAfter']=={r['relative']:r['expected'] for r in rows}
assert len(stage['stagedControls'])==21 and sum(x['bytes'] for x in stage['stagedControls'].values())==927190
assert stage['sourceCount']==301 and stage['originalContractsCount']==13
assert stage_meta['sha256']==comparison['stageBinding']['sha256'] and stage_meta['bytes']==comparison['stageBinding']['bytes']
staged_actual=comparison['stagedControlFiles'];assert len(staged_actual)==21
for row in staged_actual:
 expected=stage['stagedControls'][row['name']];binding=row['binding']
 assert row['gitBlob']==expected['gitBlob']
 for key in ['path','bytes','sha256','mode','device','inode','mtimeNs']:
  assert binding[key]==expected[key],(row['name'],key)
assert actual['sourceInputsRehashed']==301 and len(actual['sourceBindings'])==301
assert actual['originalContractsRehashed']==13 and actual['originalColdCopyRowsRehashed']==298 and actual['originalDependencyFilesRehashed']==417 and len(actual['pointerBindings'])==16
assert len(actual['currentNumericObservations'])==20 and [x['pid'] for x in actual['currentNumericObservations']]==seal['ORIGINAL_PIDS']
assert len(actual['locks'])==3 and {x['path'] for x in actual['locks']}==set(seal['ORIGINAL_LOCKS'].values())
assert all(x['free'] is True for x in actual['locks'])
assert actual['nativeWaitedCode']==-15 and actual['nativeAcceptance'] is False and actual['fullPrivateCacheCustodyComplete'] is False
assert actual['actualTestCounts']=={'completionQualified':False,'observedFailed':0,'observedPassed':0,'observedStarted':0}
assert actual['readerPID']==actual['readerPGID']==prov['metadataReadPID']==prov['metadataReadPGID']==70115
assert comparison['historicalCustodyPID'] is None and comparison['originalCustodyCurrentNumericClosureClaimed'] is False
assert prov['originalHistoricalPhysicalIdentityContinuity']=='FAILED' and prov['metadataChangeCause']=='UNATTRIBUTED'
for name in ['metadataReadFreshRemoteAbsenceObserved','originalCustodyCurrentNumericClosureClaimed','physicalIdentityContinuityAccepted','metadataWrite','nativeReplay','sparseExtentRestorationQualified']:
 assert prov[name] is False
assert validation['readerFreshRemoteAbsenceObserved'] is False and root['ownReaderFreshRemoteAbsenceObserved'] is False
copies=[]
assert len(validation['allOriginalCopies'])==21
for row in validation['allOriginalCopies']:
 raw,m=checked(row);name=pathlib.Path(row['path']).name
 assert name in seal['ACTUAL_DIRECT'] and m['bytes']==seal['ACTUAL_DIRECT'][name]['bytes'] and m['sha256']==seal['ACTUAL_DIRECT'][name]['sha256']
 copies.append(m)
assert sum(x['bytes'] for x in copies)==3873862
sealer_text=raws['sealerNew'].decode();launcher_text=raws['launcherNew'].decode()
assert 'START=time.monotonic();DEADLINE=START+480;HARD_DEADLINE=START+540' in sealer_text
assert 'signal.alarm(480)' in sealer_text and 'signal.alarm(630)' in launcher_text and 'end=time.monotonic()+600' in launcher_text
for literal in ['assert total<=1024*MIB and peak<=232*MIB','assert len(rows)<120000','assert a.st_size<=64*GIB','logical+=a.st_size;assert logical<=64*GIB','if n>MIB:raise RuntimeError','assert snapshot()==rows','noSparseLayoutRestoreOrDeletionQualification']:
 assert literal in sealer_text,literal
remote=("import base64,os\nif os.getpgrp()!=os.getpid():os.setsid()\nassert os.getpgrp()==os.getpid()\nEXECUTED_SOURCE=base64.b64decode("+repr(base64.b64encode(raws['sealerNew']).decode())+");exec(compile(EXECUTED_SOURCE,'<exact-heading-cold-r2-current-state-custody-r2>','exec'))")
argument_bytes=len(shlex.join(['/usr/bin/python3','-c',remote]).encode());assert argument_bytes==93226 and argument_bytes<=98304
public=[]
for batch in [0,1,2]:
 p=E/('full-public-readback-batch-'+str(batch)+'-r1.json')
 record=json.loads(p.read_bytes());public.extend(record['files'])
assert len(public)==9 and sum(x['bytes'] for x in public)==331619
for row in public:checked(row)
source_evidence=[]
for name in ['current-state-custody-source-proposal-r2.json','source-authoring-transport-diagnostic-r1.json','full-public-source-readback-r1.json']:
 raw,m=ident(N/name);source_evidence.append(m)
proposal=json.loads((N/'current-state-custody-source-proposal-r2.json').read_bytes())
assert proposal['MacInvocationAuthorized'] is False and proposal['executionGrant']==launch['ROOT_GRANT_SHA256']
assert proposal['oldHistoricalPhysicalIdentityContinuity']=='FAILED' and proposal['metadataChangeCause']=='UNATTRIBUTED'
assert proposal['originalCustodyPID'] is None and proposal['oldCustodyNumericClosure']=='UNKNOWN_NOT_EMITTED'
assert proposal['ResearchMacHeldMiB']==[2624,2304] and proposal['custodyMiBWithinHeld']==[1024,256] and proposal['separateGCPTemporaryMiB']==[256,512]
assert proposal['boundsSeconds']==[480,540,600,630,660]
for name in ['nativeReplay','oldCustodyReplay','metadataWrite','resourceRelease','sparseExtentRestorationQualified']:assert proposal[name] is False
assert not os.path.lexists(N/'execution') and not os.path.lexists(proposal['oneUseIntentPlanned'])
final=[checked(r)[1] for r in inputs+public+[proof_meta,metadata_meta]]
result={'schema':'pinkha.independent-heading-current-state-mechanical-source-review/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewerAgent':'agent-8af61d3d52e94198b2d2a0e250635bbb','reviewerRun':'chat-f4487ab8e6b34c8dabbdda5d676e76ed','fixedPublicCommit':'5eccec49a4b0d6041bbb7d131bfddc6e15ce8036','wholeInverseProof':proof_meta,'wholeIndependentChains':chain_results,'functionGroups':functions,'original52InputsRetainedExactly':True,'all74Inputs':inputs,'all74InputBytes':11232207,'metadataProfile':metadata_meta,'exactNineObservedRows':current,'all112HistoricalExpectedRows':stage['existingNativeControlNodesBefore'],'all103UnchangedPredicatesConfirmed':True,'actualAndRootProvenance':{k:v['identity'] for k,v in provenance.items()},'all21OriginalSelectedCopies':copies,'all21StagedControlMetadata':staged_actual,'stagedSource':stage_meta,'unchangedOriginalGuards':[301,13,298,417,16,20,3],'originalPrivateCacheXattrAndStreamingHelpersByteExact':True,'exactIntegerNanoseconds':True,'currentDirectoryMtimeNsDecimal':'1796682831561309840','historicalDirectoryMtimeNsDecimal':'1796672896829536529','completePublicSources':public,'fullPublicFiles':9,'fullPublicBytes':331619,'sourceAndDiagnosticEvidence':source_evidence,'runtimeEnvelopes':{'seconds':[480,540,600,630,660],'MacHeldMiB':[2624,2304],'withinHeldCustodyMiB':[1024,256],'separateGCPMiB':[256,512],'maximumLogicalBytes':64*1024**3,'remoteCommandBytes':argument_bytes,'remoteCommandLimitBytes':98304},'currentSourceExecutionGrantUNBOUND':True,'sourceOnlySourceClear':True,'historicalPhysicalContinuity':'FAILED','metadataCause':'UNATTRIBUTED','oldCustodyPID':None,'oldCustodyNumericClosure':'UNKNOWN_NOT_EMITTED','reader70115FreshClosure':'PENDING_SEPARATE_OBSERVATION','fullCustodyAcceptance':False,'sparseRestorationQualified':False,'actualNativeRuns':0,'MacActions':0,'SSHInvocations':0,'archiveInvocations':0,'producerSourceMutated':False,'oldOwnershipOrResourceRelease':False,'allFinalHashesStable':True,'finalRehashedRows':len(final)}
raw=(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode();p=E/'independent-mechanical-source-review-r1.json';p.open('xb').write(raw)
print(json.dumps({'path':str(p),'bytes':len(raw),'sha256':digest(raw),'wholeSealerOperations':17,'wholeLauncherOperations':10,'sealerUnchangedFunctions':27,'launcherUnchangedFunctions':3,'historicalRows':112,'exactCurrentRows':9,'unchangedRows':103,'allInputFiles':74,'publicFiles':9,'publicBytes':331619,'sourceClear':True,'Native':False}))
