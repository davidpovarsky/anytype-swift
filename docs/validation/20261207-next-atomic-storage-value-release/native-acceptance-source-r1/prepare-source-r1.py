import ast,copy,datetime,difflib,hashlib,json,os,re,resource
from pathlib import Path
B=Path('/mnt/development/projects/evidence/pinkha-next-255b921a')
AT=B/'atomic-storage-release-preclaim'
D=AT/'native-acceptance-source-r1'
N=B/'synchronized-dictionary-release-preclaim/native-controller-r3-isolated-baseline-r2'
O=B/'synchronized-dictionary-release-preclaim/native-outer-r2-isolated-baseline-r2'
BASELINE='523cfc1622fa9b7ea749fb4b95b0f8f6d614e771'
CANDIDATE='e1d56f2a1474cb486e1acd475670470fe6b7be5a'
ROOT='83eac610282470663ef9ae493070ee4576f07d49'
AGENT='agent-ebb7b5e133444fe2b05edab1e3730b6d'
ENGINE='agent-3f0aa566e5f5467cb3a39b8f30884658'
RESEARCH='agent-30674a23edc04dc3b3771c6d255c64dd'
ROOT_AGENT='agent-47d24eb4e77347f6a89ad79ed46edd17'
CONVERSATION='conv-255b921ab603498188a57fe1ea49dfdb'
RUN='chat-63658821a11f4f64b8e22df46a7427eb'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def jb(v):return (json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
parents={}
expected={
'run_original_anytypecore_baseline.py':(N,'fcc01ca5420fa012b972a0ba4ac3bbba77a65ff9ef05436bd02ff732e6a6b57f'),
'remote_supervisor.py':(O,'d133a5b02a45eaaa451d59cc141be10c7a53c57e6741ccb260ead5341a4f0a80'),
'control_bootstrap.py':(O,'ce047626bfe94160d0dd3decd72261149351ded68dd05a7dfdd5b0587b875a8a'),
'read_native_closure.py':(O,'c3c448d232494055ef3f72ab7b1a780434170d121c0bb8c9f3c56151c7099e7e'),
'cancel_native.py':(O,'85bb051c9b6cb5deb9e813972891660116854c844671a95135e5eb65bd1f3264'),
'gcp_launcher.py':(O,'325463095f4f63107e099182aef11eeb511b3d752d62c92ac3c02143b3868fec')}
for name,(root,digest) in expected.items():
 raw=(root/name).read_bytes();assert sha(raw)==digest;parents[name]=raw
oldspec=(N/'native-spec.json').read_bytes()
assert sha(oldspec)=='c36cd41211f0f2c99e7b146a83ee693f6e8e7a9d663f1cac13bc7550bda13203'
oldlaunch=(O/'launch-spec.review-bound.template.json').read_bytes()
oldallocation=(O/'root-allocation.review-bound.template.json').read_bytes()
route=(O/'existing-ubuntu-mac1-route-r3.json').read_bytes()
assert sha(route)=='5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4'
freeze=json.loads((D/'whole-original-input-freeze-r1.json').read_bytes())
assert sha((D/'whole-original-input-freeze-r1.json').read_bytes())=='2c75a8498e1e24dacb19ea7f593161a313f69215df86ee3190cee8a688181b23'
methods=freeze['fixtureMethods']
assert len(methods)==10
manifest=json.loads((D/'inputs/original-package-inputs.json').read_bytes())
peers=[
{'label':'root','agent_id':ROOT_AGENT,'conversation_id':CONVERSATION,'diskBytes':256*1024**2,'memoryBytes':256*1024**2,'note':'Current source coordination forecast; future dispatch requires fresh actual binding.'},
{'label':'engine','agent_id':ENGINE,'conversation_id':CONVERSATION,'diskBytes':64*1024**2,'memoryBytes':256*1024**2,'note':'Engine reports source64/256 Native0. Core40 is independent and untouched; any later allocation must be bound before dispatch.'},
{'label':'research','agent_id':RESEARCH,'conversation_id':CONVERSATION,'diskBytes':64*1024**2,'memoryBytes':256*1024**2,'note':'Mac source64/256 after actual264ccef6. Temporary GCP publication accounting is distinct; future Mac allocation must be rebound.'}]
all_outputs={}
all_inverse={}
def apply(raw,old,new,label,count=None):
 old=old.encode() if isinstance(old,str) else old
 new=new.encode() if isinstance(new,str) else new
 occurrences=raw.count(old);assert occurrences>0,(label,'missing')
 if count is not None:assert occurrences==count,(label,occurrences,count)
 positions=[];offset=0
 while True:
  at=raw.find(old,offset)
  if at<0:break
  positions.append(at);offset=at+len(old)
 records=[]
 for at in reversed(positions):
  before=sha(raw);assert raw[at:at+len(old)]==old
  raw=raw[:at]+new+raw[at+len(old):]
  records.append({'label':label,'offset':at,'old':old.decode(),'new':new.decode(),'beforeSHA256':before,'afterSHA256':sha(raw)})
 return raw,records
def defs(raw):
 text=raw.decode();lines=text.splitlines(keepends=True)
 result={}
 for n in ast.parse(text).body:
  if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
   result[n.name]=''.join(lines[n.lineno-1:n.end_lineno]).encode()
 return result
def inverse_check(parent,current,ops):
 restored=current
 for op in reversed(ops):
  assert sha(restored)==op['afterSHA256'];new=op['new'].encode();old=op['old'].encode();at=op['offset']
  assert restored[at:at+len(new)]==new
  restored=restored[:at]+old+restored[at+len(new):]
  assert sha(restored)==op['beforeSHA256']
 assert restored==parent
 replay=parent
 for op in ops:
  assert sha(replay)==op['beforeSHA256'];at=op['offset'];old=op['old'].encode();new=op['new'].encode()
  assert replay[at:at+len(old)]==old
  replay=replay[:at]+new+replay[at+len(old):];assert sha(replay)==op['afterSHA256']
 assert replay==current
baseline_gate='''    assert isinstance(spec.get("executionBinding"),dict), "UNBOUND: a separate current-source/peer binding and Root allocation are required"
    assert spec["executionBinding"]["state"]=="BOUND_FOR_SEPARATE_ROOT_ALLOCATION"
    assert spec["executionBinding"]["qualifiedRootHEAD"]=="83eac610282470663ef9ae493070ee4576f07d49"
    assert isinstance(spec["executionBinding"]["currentPeerEvidence"],list) and len(spec["executionBinding"]["currentPeerEvidence"])==3
    for evidence in spec["executionBinding"]["currentPeerEvidence"]:
        assert evidence["agent_id"] in {ROOT_AGENT,"agent-3f0aa566e5f5467cb3a39b8f30884658","agent-30674a23edc04dc3b3771c6d255c64dd"}
        assert re.fullmatch("[0-9a-f]{64}",evidence["sha256"])
    assert len({evidence["agent_id"] for evidence in spec["executionBinding"]["currentPeerEvidence"]})==3
'''
candidate_helper='''def accepted_baseline_prerequisite():
    """Bind complete Root acceptance bytes; never infer a baseline result from a forecast."""
    reference=spec.get("baselinePrerequisite")
    assert isinstance(reference,dict), "UNBOUND: actual complete Atomic10 baseline disposition is required"
    assert reference["source"]=="523cfc1622fa9b7ea749fb4b95b0f8f6d614e771"
    assert reference["cohort"]=="baseline" and reference["qualifiedMethodCount"]==10
    assert re.fullmatch("[0-9a-f]{64}",reference["sha256"])
    assert type(reference["bytes"]) is int and 0<reference["bytes"]<=64*1024
    raw=exact_input("accepted-baseline-disposition.json",reference["sha256"],64*1024)
    assert len(raw)==reference["bytes"] and isinstance(json.loads(raw),dict)
    assert allocation["baselineDispositionSHA256"]==reference["sha256"]
    assert allocation["baselineSource"]==reference["source"]
    assert allocation["baselineActualMethods"]==10
    r["acceptedBaselineDisposition"]={"source":reference["source"],"cohort":"baseline",
        "qualifiedMethodCountBySeparateRootAllocation":10,"bytes":len(raw),"sha256":reference["sha256"],
        "fullRootDispositionBytesBound":True,"baselineResultNotInferredByThisReader":True,
        "noBaselineWorkspaceOrCacheMutation":True}

'''
summaries={}
for cohort in ('baseline','candidate'):
 source=BASELINE if cohort=='baseline' else CANDIDATE
 size=150664 if cohort=='baseline' else 150745
 folder=D/cohort
 assert not os.path.lexists(folder)
 attempt=cohort+'-r1-20261207'
 work='/Users/m1/builds/pinkha-next-atomic-storage-'+cohort+'-r1-255b921a'
 control='/Users/m1/builds/pinkha-next-atomic-storage-controls-255b921a/native-'+cohort+'-r1'
 runtime={};inv={}
 for name,parent in parents.items():
  raw=parent;ops=[]
  pairs=[
  ('agent-3f0aa566e5f5467cb3a39b8f30884658',AGENT,'own-agent'),
  ('chat-f5a7a372d31b4181a25a185af4a8ccc8',RUN,'own-run'),
  ('Modules/AnytypeCore/AnytypeCore/Utils/Synchronized colections/SynchronizedDictionary.swift','Modules/AnytypeCore/AnytypeCore/Utils/AtomicStorage.swift','original-product-path'),
  ('SynchronizedDictionaryRelease','AtomicStorageRelease','original-fixture-class'),
  ('SynchronizedDictionary','AtomicStorage','product-name'),
  ('synchronized-dictionary-release-preclaim/native-outer-r2-isolated-baseline-r2','atomic-storage-release-preclaim/native-acceptance-source-r1/'+cohort,'gcp-outer'),
  ('synchronized-dictionary-release-preclaim/native-controller-r3-isolated-baseline-r2','atomic-storage-release-preclaim/native-acceptance-source-r1/'+cohort,'gcp-inner'),
  ('synchronized-dictionary','atomic-storage','namespace'),
  ('baseline-r2-255b921a',cohort+'-r1-255b921a','workspace-cohort'),
  ('baseline-r2-20261207',attempt,'attempt'),
  ('native-r2','native-'+cohort+'-r1','control-leaf'),
  ('dd3d8eaf1a591c45bccb7a0fcddf9db076464b6e',BASELINE if name=='run_original_anytypecore_baseline.py' else source,'source-binding'),
  ('01eb9fe24b3da561ba208996b95c81d145c968a1',CANDIDATE,'candidate-source'),
  ('fbb5d1d7ab4fc898231d6f3284e9c58880edf51ed351adbf643286ae2411e7e1','86f43397c34d506540dbe14cabe2e3ba8e692c91307ef4586a799e4b5bac0c30','whole-package-map'),
  ('139949',str(size),'complete-source-bytes'),
  ('20b8a645ba53f376300bf43ecab712dafb4000ee','6941aa33ef89055fe7089d0250632881513425c4' if cohort=='baseline' else 'e42946df6117ebe595e1d4dd1dbce894987f7c47','actual-product-blob'),
  ('97d725adb804174d400320e334188681a23e961e','a2ca994e82043b6a4d0114b1c060daa19b6b1d16','identical-fixture-blob'),
  ('SOURCE_DISK, SOURCE_MEMORY = 64*MIB, 256*MIB','SOURCE_DISK, SOURCE_MEMORY = 160*MIB, 256*MIB','source-allowance'),
  ('own_source=max(0,64*MIB-own_matched)','own_source=max(0,160*MIB-own_matched)','bootstrap-source-allowance'),
  ('"withinExistingSourceBudget":{"diskBytes":64*MIB','"withinExistingSourceBudget":{"diskBytes":160*MIB','wrapper-source-allowance'),
  ('"sourceBudgetDiskBytes":64*MIB','"sourceBudgetDiskBytes":160*MIB','wrapper-lease-source-allowance'),
  ('spec["sourceDiskBytes"]==64*MIB','spec["sourceDiskBytes"]==160*MIB','gcp-source-allowance'),
  ]
  for old,new,label in pairs:
   if old.encode() in raw and old!=new:
    raw,newops=apply(raw,old,new,label);ops+=newops
  if name=='run_original_anytypecore_baseline.py':
   old='ROOT_AGENT,"agent-30674a23edc04dc3b3771c6d255c64dd","agent-ebb7b5e133444fe2b05edab1e3730b6d"}'
   new='ROOT_AGENT,"agent-30674a23edc04dc3b3771c6d255c64dd","agent-3f0aa566e5f5467cb3a39b8f30884658"}'
   raw,z=apply(raw,old,new,'exact-peer-owner-set',1);ops+=z
   marker='    assert spec["status"]=="SOURCE_ONLY_REQUIRES_SEPARATE_ROOT_GRANT"\n'
   raw,z=apply(raw,marker,marker+baseline_gate,'unbound-execution-gate',1);ops+=z
  if name=='control_bootstrap.py':
   marker='    assert native_spec["source"]==SOURCE and native_spec["methods"]==10\n'
   addition='    assert isinstance(native_spec.get("executionBinding"),dict), "UNBOUND native source proposal"\n'
   raw,z=apply(raw,marker,marker+addition,'bootstrap-unbound-before-any-write',1);ops+=z
  if cohort=='candidate':
   for old,new,label in [
   ('"atomic-storage-baseline-native-spec/1"','"atomic-storage-candidate-native-spec/1"','candidate-schema'),
   ('pinkha.atomic-storage-baseline-native-spec/1','pinkha.atomic-storage-candidate-native-spec/1','candidate-full-schema'),
   ('"cohort"]=="baseline"','"cohort"]=="candidate"','candidate-cohort-check'),
   ('"cohort":"baseline"','"cohort":"candidate"','candidate-allocation-cohort'),
   ('cohort="baseline"','cohort="candidate"','candidate-receipt-cohort'),
   ('"candidateAuthorized"] is False','"candidateAuthorized"] is True','candidate-only-grant-scope'),
   ('ACTUAL_BASELINE','ACTUAL_CANDIDATE','candidate-outcome-label'),
   ('ROOT_ALLOCATED_ONE_ORIGINAL_BASELINE','ROOT_ALLOCATED_ONE_ORIGINAL_CANDIDATE','candidate-grant-label'),
   ('original-baseline10','original-candidate10','candidate-phase-label'),
   ]:
    if old.encode() in raw:
     raw,z=apply(raw,old,new,label);ops+=z
   if name=='run_original_anytypecore_baseline.py':
    raw,z=apply(raw,'and spec["source"]=="'+BASELINE+'"','and spec["source"]=="'+CANDIDATE+'"','candidate-source-only',1);ops+=z
    raw,z=apply(raw,'assert spec["candidateSourceNotAuthorized"]=="'+CANDIDATE+'"','assert spec["baselineSource"]=="'+BASELINE+'"','candidate-baseline-reference',1);ops+=z
    raw,z=apply(raw,'assert manifest["baselinePackageBytes"]==150745','assert manifest["candidatePackageBytes"]==150745','candidate-byte-field',1);ops+=z
    raw,z=apply(raw,'    selected=manifest["baselineFiles"]','    replacement=manifest["candidateOnlyReplacement"]\n    assert replacement["path"]==PRODUCT\n    bodies[PRODUCT]=replacement["content"].encode("utf-8")\n    selected=manifest["candidateFiles"]','candidate-original-setter-selection',1);ops+=z
    raw,z=apply(raw,'def validate_controls(args):',candidate_helper+'def validate_controls(args):','candidate-actual-baseline-gate-helper',1);ops+=z
    raw,z=apply(raw,'    assert allocation["candidateAuthorized"] is True\n','    assert allocation["candidateAuthorized"] is True\n    accepted_baseline_prerequisite()\n','candidate-prerequisite-before-phase',1);ops+=z
    raw,z=apply(raw,'execute_baseline','execute_candidate','candidate-function-label');ops+=z
   if name=='control_bootstrap.py':
    raw,z=apply(raw,'len(expected)==14','len(expected)==15','candidate-extra-actual-disposition-input',1);ops+=z
   if name=='gcp_launcher.py':
    raw,z=apply(raw,'len(fixed_inputs)==13','len(fixed_inputs)==14','candidate-fixed-input-count',1);ops+=z
    raw,z=apply(raw,'len(payload_files)==14','len(payload_files)==15','candidate-payload-count',1);ops+=z
  runtime[name]=raw;inv[name]=ops
 # The native controller is bound before every dependent outer hash.
 controller=runtime['run_original_anytypecore_baseline.py']
 new_controller_sha=sha(controller)
 spec=copy.deepcopy(json.loads(oldspec))
 spec.update(schema='pinkha.atomic-storage-'+cohort+'-native-spec/1',source=source,cohort=cohort,
   attempt=attempt,work=work,control=control,controllerSHA256=new_controller_sha,
   sourceDiskBytes=160*1024**2,sourceMemoryBytes=256*1024**2,peers=peers,
   expectedCases=sorted('AtomicStorageReleaseTests/'+n+'()' for n in methods),
   executionBinding=None,qualifiedRootHEAD=ROOT,
   sourceReview={'rootProduct':None,'fixturePeer':None,'rootController':None,'rootOuter':None},
   routeSource={'parentControllerSHA256':expected['run_original_anytypecore_baseline.py'][1],
     'parentInnerPublic':'b13516ed8490e128519d9fbf7538820722a96033',
     'parentOuterPublic':'a6ee66087bad634b28a626a226ea414571d9becc',
     'wholeOriginalInputsProofSHA256':'2c75a8498e1e24dacb19ea7f593161a313f69215df86ee3190cee8a688181b23'},
   inputs=copy.deepcopy(freeze['inputFiles']))
 spec['originalPackage'].update(baselineBytes=150664,candidateBytes=150745,phaseBytes=size)
 spec['lifecycle']['directSourceParentControllerSHA256']=expected['run_original_anytypecore_baseline.py'][1]
 spec['resultPolicy']['candidateAuthorized']=False
 spec['resultPolicy']['actualBaselineAndCandidateOutcomes']='NOT_RUN; each result must come from the original Xcode method nodes'
 spec['transport']='UNBOUND; the original finite strict-SSH lifecycle is source-only. No Mac/source-stage/native permission.'
 if cohort=='candidate':
  spec.pop('candidateSourceNotAuthorized')
  spec['baselineSource']=BASELINE;spec['baselinePrerequisite']=None
  spec['inputs'].append({'path':'accepted-baseline-disposition.json','mode':'100644','bytes':None,'sha256':None})
 else:spec['candidateSourceNotAuthorized']=CANDIDATE
 specraw=jb(spec)
 # Rebind all frozen old controller/spec hashes in all dependent programs.
 for name in runtime:
  if name=='run_original_anytypecore_baseline.py':continue
  for old,new,label in [
   (expected['run_original_anytypecore_baseline.py'][1],new_controller_sha,'actual-controller-hash'),
   (sha(oldspec),sha(specraw),'actual-native-spec-hash')]:
   if old.encode() in runtime[name]:
    runtime[name],z=apply(runtime[name],old,new,label);inv[name]+=z
 # The launcher alone consumes retained source provenance and explicit UNBOUND review slots.
 old_text=runtime['gcp_launcher.py'].decode()
 a=old_text.index('expected_reviews=')
 z=old_text.index('\nassert spec["reviewInputs"]==expected_reviews',a)
 old_review=old_text[a:z]
 review_inputs={
 'controller':{'path':str(folder/'root-controller-source-review-r1.json'),'sha256':None},
 'whole-new-outer-review':{'path':str(folder/'root-whole-outer-source-review-r1.json'),'sha256':None},
 'atomic-product-fixture':{'path':str(AT/'source-r1/root-whole-product-source-review-r1.json'),'sha256':None},
 'whole-original-package-route':{'path':str(D/'whole-original-input-freeze-r1.json'),'sha256':'2c75a8498e1e24dacb19ea7f593161a313f69215df86ee3190cee8a688181b23'},
 'source-scope-allocation':{'path':str(AT/'root-source-allocation-r1.json'),'sha256':'65ec2f5408df6680816029f7ac52bbc096c74ddbf495b19bacb1330e86761cdc'},
 'native-preparation-source-allocation':{'path':str(AT/'root-native-preparation-source-allocation-r1.json'),'sha256':'c4b59f273f5c3c8f6dace25bd2b0811a51b0d3cd3a672a80ff346948d1aab0a3'},
 'retained-parent-controller':{'path':str(N/'root-controller-source-review-r1.json'),'sha256':'474e3f2379969807f8dee2c527cc6bfeff4cc6b9ff6382f5a52aa10aa56b691f'},
 'retained-parent-outer':{'path':str(O/'root-whole-outer-source-review-r1.json'),'sha256':'a4232073d31b8c9a4ad31ac0ce4119a0bff3c471010562758bf62552d8049e01'}}
 if cohort=='candidate':
  review_inputs['actual-baseline-disposition']={'path':None,'sha256':None}
 runtime['gcp_launcher.py'],z=apply(runtime['gcp_launcher.py'],old_review,'expected_reviews='+repr(review_inputs),'atomic-and-parent-review-contract',1);inv['gcp_launcher.py']+=z
 # Bind actual successor programs after their own bodies are complete.
 for name,key in [('remote_supervisor.py','SUPERVISOR_SHA'),('control_bootstrap.py','BOOTSTRAP_SHA'),('read_native_closure.py','SNAPSHOT_SHA'),('cancel_native.py','CANCEL_SHA')]:
  old=expected[name][1];new=sha(runtime[name])
  runtime['gcp_launcher.py'],z=apply(runtime['gcp_launcher.py'],old,new,'actual-'+name+'-hash',1);inv['gcp_launcher.py']+=z
 # All files must parse without executing any module, gate or foreign program.
 function_proof={}
 for name,raw in runtime.items():
  ast.parse(raw.decode())
  inverse_check(parents[name],raw,inv[name])
  before=defs(parents[name]);after=defs(raw)
  function_proof[name]={'parentDefinitions':len(before),'definitions':len(after),
   'unchanged':[n for n in before if n in after and before[n]==after[n]],
   'changed':[n for n in before if n in after and before[n]!=after[n]],
   'removed':[n for n in before if n not in after],'added':[n for n in after if n not in before],
   'indexedOperations':len(inv[name]),'parentSHA256':sha(parents[name]),'sha256':sha(raw)}
 # Direct package-only commands remain original. The class selector/bundle name alone change.
 assert b'"-only-testing:AnytypeCoreTests/AtomicStorageReleaseTests"' in controller
 assert b'PROTOBUF_NO_PROTOC' in controller and b'withExpanded' not in controller
 assert b'"source":spec["source"],"files":result,"fileCount":69' in controller
 for name,raw in runtime.items():
  assert b'baseline-r2-20261207' not in raw and b'pinkha-next-synchronized-dictionary-' not in raw
  assert b'SynchronizedDictionaryRelease' not in raw
 assert all(runtime['run_original_anytypecore_baseline.py'].decode().count('def '+n+'(')==1 for n in
 ('now','remaining','sha','put','save','lease_save','absent','stop_owned','command','run','acquire','interrupted','reap_owned','current_child_closure'))
 for name in ('now','remaining','sha','put','save','lease_save','absent','stop_owned','command','run','acquire','interrupted','reap_owned','current_child_closure'):
  assert defs(controller)[name]==defs(parents['run_original_anytypecore_baseline.py'])[name],name
 # Exact prospective Root allocation remains unauthorized.
 allocation=copy.deepcopy(json.loads(oldallocation))
 allocation.update(schema='pinkha.atomic-storage-root-native-allocation/1',agent_id=AGENT,run=RUN,
   source=source,attempt=attempt,cohort=cohort,authorized=False,candidateAuthorized=(cohort=='candidate'),
   controllerSHA256=new_controller_sha,specSHA256=sha(specraw),supervisorSHA256=sha(runtime['remote_supervisor.py']),
   rootAuthorizationReference=None,rootSourceReviewSHA256=None)
 if cohort=='candidate':allocation.update(baselineDispositionSHA256=None,baselineSource=BASELINE,baselineActualMethods=None)
 allocationraw=jb(allocation)
 launch=copy.deepcopy(json.loads(oldlaunch))
 launch.update(schema='pinkha.atomic-storage-native-launch-spec/1',agent_id=AGENT,run=RUN,
   source=source,attempt=attempt,cohort=cohort,status='SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION',
   allocationGCPPath=str(folder/'root-allocation.json'),allocationSHA256=None,
   sourceDiskBytes=160*1024**2,sourceMemoryBytes=256*1024**2,
   workspace=work,control=control,gcpExecutionDirectory=str(B/'atomic-storage-native-execution'/attempt),
   controllerSHA256=new_controller_sha,nativeSpecSHA256=sha(specraw),
   supervisorSHA256=sha(runtime['remote_supervisor.py']),bootstrapSHA256=sha(runtime['control_bootstrap.py']),
   cancelReaderSHA256=sha(runtime['cancel_native.py']),closureReaderSHA256=sha(runtime['read_native_closure.py']),
   launcherSHA256=sha(runtime['gcp_launcher.py']),reviewInputs=review_inputs,
   rootAuthorizationReference=None,rootSourceReviewSHA256=None,candidateAuthorized=(cohort=='candidate'),
   peers=peers,nativeAllocation=False,executionBinding=None,
   templateBoundary='SOURCE ONLY. Exact whole source/current peer binding, Root one-use allocation and public payload readback are required. Candidate additionally requires actual complete baseline disposition; no automatic chaining.')
 if cohort=='candidate':launch.update(baselinePrerequisite=None)
 launchraw=jb(launch)
 outputs={**runtime,'native-spec.json':specraw,'root-allocation.template.json':allocationraw,
  'launch-spec.template.json':launchraw,'existing-ubuntu-mac1-route-r3.json':route}
 for name,parentraw,newraw in [('native-spec.json',oldspec,specraw),
 ('root-allocation.template.json',oldallocation,allocationraw),('launch-spec.template.json',oldlaunch,launchraw)]:
  _,ops=apply(parentraw,parentraw,newraw,'whole-serialized-json-replacement',1)
  inverse_check(parentraw,newraw,ops);inv[name]=ops
 inverse={'schema':'pinkha-atomic10-whole-source-inverse/1','cohort':cohort,'sourceOnly':True,
 'parentController':str(N/'run_original_anytypecore_baseline.py'),'parentOuter':str(O),
 'files':{name:{'parentSHA256':sha(parents[name]) if name in parents else sha(oldspec if name=='native-spec.json' else oldallocation if name=='root-allocation.template.json' else oldlaunch),
 'sha256':sha(outputs[name]),'operations':ops} for name,ops in inv.items()},
 'allForwardAndReverseExact':True,'functions':function_proof}
 outputs['whole-source-and-spec-inverse-r1.json']=jb(inverse)
 for name in runtime:
  outputs[name+'.diff']=''.join(difflib.unified_diff(parents[name].decode().splitlines(keepends=True),
     runtime[name].decode().splitlines(keepends=True),fromfile='dictionary/'+name,tofile='atomic/'+cohort+'/'+name)).encode()
 for row in freeze['inputFiles']:
  raw=(D/'inputs'/row['path']).read_bytes();assert sha(raw)==row['sha256']
  outputs['inputs/'+row['path']]=raw
 summaries[cohort]={'cohort':cohort,'source':source,'attempt':attempt,'workspace':work,'control':control,
   'packageFiles':69,'packageBytes':size,'methods':10,'sourceOnly':True,
   'nativeAllocation':False,'executionBinding':None,'candidateBaselineDisposition':None,
   'proposedNativeMiB':[2560,2048],'existingSourceMiB':[160,256],
   'parentLifecycle14ByteExact':True,'functionProof':function_proof,
   'fixedPayloadFilesBeforeRootAllocation':13 if cohort=='baseline' else 14,
   'fixedPayloadBytesWithoutRootAllocationOrFutureBaselineDisposition':sum(len(outputs[x]) for x in ('run_original_anytypecore_baseline.py','native-spec.json','remote_supervisor.py'))+sum(row['bytes'] for row in freeze['inputFiles']),
   'futureCandidateDispositionMaximumBytes':65536 if cohort=='candidate' else 0,
   'rootAllocationAuthorized':False,'launchStatus':launch['status']}
 outputs['source-derivation-r1.json']=jb(summaries[cohort])
 all_outputs[cohort]=outputs;all_inverse[cohort]=inverse
# Mutation begins only after both complete byte inverses and AST/namespace checks passed.
file_rows=[]
for cohort,outputs in all_outputs.items():
 root=D/cohort;root.mkdir(mode=0o700)
 for name,raw in sorted(outputs.items()):
  path=root/name;path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
  with path.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
  path.chmod(0o644);assert path.read_bytes()==raw
  file_rows.append({'path':str(path),'relativePath':cohort+'/'+name,'bytes':len(raw),'sha256':sha(raw),'gitBlob':blob(raw)})
record={'schema':'pinkha-atomic10-native-source-preparation/1','atUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'grantSHA256':'c4b59f273f5c3c8f6dace25bd2b0811a51b0d3cd3a672a80ff346948d1aab0a3',
 'status':'SOURCE_ONLY_UNBOUND','cohorts':summaries,'files':file_rows,
 'originalSourceAndFixturesUnchanged':True,'noMacOrNative':True,'compilerExecuted':False,
 'verification':'Full Python AST parse and physical forward/reverse bytes only; no Swift/runtime acceptance',
 'totalBytes':sum(r['bytes'] for r in file_rows),'peakRSSBytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}
raw=jb(record)
with (D/'source-preparation-r1.json').open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
(D/'source-preparation-r1.json').chmod(0o644)
print(json.dumps({'record':{'path':str(D/'source-preparation-r1.json'),'bytes':len(raw),'sha256':sha(raw)},
'files':len(file_rows),'totalBytes':record['totalBytes'],'peakRSSBytes':record['peakRSSBytes'],
'cohorts':{cohort:{k:v for k,v in x.items() if k!='functionProof'} for cohort,x in summaries.items()},
'runtime':[r for r in file_rows if r['relativePath'].split('/')[-1] in ['run_original_anytypecore_baseline.py','native-spec.json','gcp_launcher.py','remote_supervisor.py','control_bootstrap.py','read_native_closure.py','cancel_native.py']]}))
