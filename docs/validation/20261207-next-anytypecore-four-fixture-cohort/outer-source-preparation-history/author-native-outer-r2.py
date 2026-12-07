#!/usr/bin/env python3
"""GCP-only minimal Core40 outer derivation. Does not invoke any runtime source."""
import ast,base64,copy,difflib,hashlib,json,pathlib,re,stat
P=pathlib.Path
B=P("/mnt/development/projects/evidence/pinkha-next-255b921a")
A=B/"anytypecore-four-fixture-cohort-preclaim";N=A/"native-controller-r1";O=A/"native-outer-r2-control-path"
PARENT=B/"synchronized-dictionary-release-preclaim/native-outer-r2-isolated-baseline-r2"
S=A/"source-r1"
def h(b):return hashlib.sha256(b).hexdigest()
def jb(v):return json.dumps(v,indent=2,sort_keys=True).encode()+b"\n"
def read(p,expected=None):
 a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink()
 b=p.read_bytes();z=p.lstat()
 assert (a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mode,z.st_uid,z.st_gid,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 if expected:assert h(b)==expected,(str(p),h(b))
 return b
def meta(p,b):return {"path":str(p),"bytes":len(b),"sha256":h(b),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
hashes={
"remote_supervisor.py":"d133a5b02a45eaaa451d59cc141be10c7a53c57e6741ccb260ead5341a4f0a80",
"control_bootstrap.py":"ce047626bfe94160d0dd3decd72261149351ded68dd05a7dfdd5b0587b875a8a",
"read_native_closure.py":"c3c448d232494055ef3f72ab7b1a780434170d121c0bb8c9f3c56151c7099e7e",
"cancel_native.py":"85bb051c9b6cb5deb9e813972891660116854c844671a95135e5eb65bd1f3264",
"gcp_launcher.py":"325463095f4f63107e099182aef11eeb511b3d752d62c92ac3c02143b3868fec"}
parents={name:read(PARENT/name,digest) for name,digest in hashes.items()}
parent_launch_raw=read(PARENT/"launch-spec.review-bound.template.json","c302127a6be2156ba34ae4f8f5a155ba7909179da7bede80e9d4d2bb7b8184f1")
parent_launch=json.loads(parent_launch_raw)
parent_allocation_raw=read(PARENT/"root-allocation.review-bound.template.json","fbc2f12b0939b98367e0bb934c6a5d92c28c343114e61d8a00ee0376f2b7db37")
parent_allocation=json.loads(parent_allocation_raw)
assert jb(parent_launch)==parent_launch_raw and jb(parent_allocation)==parent_allocation_raw
route=read(PARENT/"existing-ubuntu-mac1-route-r3.json","5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4")
launch_ast=ast.parse(parents["gcp_launcher.py"].decode())
review_node=next(n for n in launch_ast.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="expected_reviews" for t in n.targets))
parent_reviews=ast.literal_eval(review_node.value)
reviews=copy.deepcopy(parent_reviews)
reviews["historical-dictionary-source-scope-allocation"]=reviews.pop("source-scope-allocation")
reviews["controller"]={"path":str(N/"root-controller-source-review-r1.json"),"sha256":"UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW"}
reviews["whole-new-outer-review"]={"path":str(O/"root-whole-outer-source-review-r1.json"),"sha256":"UNBOUND_ROOT_CORE40_OUTER_REVIEW"}
reviews.update({
"core40-parent-controller-root":{"path":str(B/"synchronized-dictionary-release-preclaim/native-controller-r3-isolated-baseline-r2/root-controller-source-review-r1.json"),"sha256":"474e3f2379969807f8dee2c527cc6bfeff4cc6b9ff6382f5a52aa10aa56b691f"},
"core40-parent-outer-root":{"path":str(PARENT/"root-whole-outer-source-review-r1.json"),"sha256":"a4232073d31b8c9a4ad31ac0ce4119a0bff3c471010562758bf62552d8049e01"},
"core40-source-claim":{"path":str(S/"docs/source-claim-r1.json"),"sha256":"15faeb07989be27c93c7524ba0e3824166d8c24c54bfb3f5ee3c109dfc58a683"},
"core40-source-materialization":{"path":str(S/"docs/source-materialization-r1.json"),"sha256":"407238ebd9372797cc0dcbfe42d13e6c1250204f49441db281c13f6830b13991"},
"core40-source-readback":{"path":str(S/"public-full-source-readback-r1.json"),"sha256":"fc6171a0071cecf51c8a5ebb213838bea4ba0de35b7c9b1663aae91e6b244893"},
"core40-evidence-readback":{"path":str(S/"public-evidence-readback-r1.json"),"sha256":"93d54a59d0b567c0c83ec4a6acc95b59e1d96df94ef0dd565603ec0be3da4c25"},
"core40-controller-public-readback":{"path":str(N/"public-full-readback-r1.json"),"sha256":"f3f0807c01e04f314e65639597237adc721940855341e38251533676d05f807e"},
"core40-package-parser-peer":{"path":str(B/"research-core40-package-and-case-source-peer-review-r1.json"),"sha256":"17c3926267f8c96f7a23c8ae2daa051ad2e21b3cc49c4cca9cc86ad8293cac3a"},
"core40-modelled-boundaries":{"path":str(N/"gcp-boundary-probe-r2/source-boundary-proof-r1.json"),"sha256":"bc9994ca540330ff9caaec095031e2bcd3c57084982db70ead136f84e18cf180"},
"current-pdf-ended-disposition":{"path":str(B/"export-document-filename-core12-full-custody-r1/postflight-r1/root-ended-core12-native-forecast-disposition-r1.json"),"sha256":"bce47555684979f020fa2fd9c185310a37c03023381e8667dcaed37171f592cf"},
"current-research-ended-disposition":{"path":str(B/"heading-destination-preclaim/cold-native-preflight-refusal-r1/independent-read-r2-envelope/root-ended-cold-r1-native-forecast-disposition-r1.json"),"sha256":"264ccef6c373b9a36bba4d7ed37c5f0e14253ceacee114c3451294f468a260db"}})
review_readback=[]
for name,row in reviews.items():
 if row["sha256"].startswith("UNBOUND_"):
  review_readback.append({"name":name,**row,"status":"UNBOUND_FUTURE_ROOT_REVIEW"});continue
 b=read(P(row["path"]),row["sha256"]);review_readback.append({"name":name,**meta(P(row["path"]),b)})
class Rewrite:
 def __init__(self,raw):self.parent=raw;self.s=raw.decode();self.ops=[]
 def replace(self,old,new,count=None,label="literal"):
  n=self.s.count(old)
  if count is None:count=n
  assert n==count and count>0,(label,n,count,old[:100])
  assert self.s.isascii() and old.isascii() and new.isascii()
  before=self.s;pos=[];at=0
  while True:
   i=before.find(old,at)
   if i<0:break
   pos.append(i);at=i+len(old)
  self.s=self.s.replace(old,new)
  self.ops.append({"label":label,"old":old,"new":new,"count":count,"beforeOffsets":pos,
   "afterOffsets":[p+i*(len(new)-len(old)) for i,p in enumerate(pos)],
   "beforeSHA256":h(before.encode()),"afterSHA256":h(self.s.encode()),"offsetUnit":"ASCII bytes"})
 def finish(self):
  undo=self.s
  for op in reversed(self.ops):
   assert h(undo.encode())==op["afterSHA256"]
   for at in reversed(op["afterOffsets"]):
    assert undo[at:at+len(op["new"])]==op["new"]
    undo=undo[:at]+op["old"]+undo[at+len(op["new"]):]
   assert h(undo.encode())==op["beforeSHA256"]
  assert undo.encode()==self.parent
  ast.parse(self.s)
  return self.s.encode()
def defs(raw):
 s=raw.decode();return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def json_inverse(a,b,path=()):
 if isinstance(a,dict) and isinstance(b,dict):
  rows=[]
  for key in sorted(a.keys()|b.keys()):
   if key not in a:rows.append({"path":list(path+(key,)),"oldPresent":False,"newPresent":True,"new":b[key]})
   elif key not in b:rows.append({"path":list(path+(key,)),"oldPresent":True,"newPresent":False,"old":a[key]})
   else:rows.extend(json_inverse(a[key],b[key],path+(key,)))
  return rows
 return [] if a==b else [{"path":list(path),"oldPresent":True,"newPresent":True,"old":a,"new":b}]
def reverse_json(b,ops):
 b=copy.deepcopy(b)
 for op in reversed(ops):
  at=b
  for key in op["path"][:-1]:at=at[key]
  key=op["path"][-1];assert (key in at)==op["newPresent"]
  if op["newPresent"]:assert at[key]==op["new"]
  if op["oldPresent"]:at[key]=op["old"]
  else:del at[key]
 return b

profiles={}
for cohort in ("baseline","candidate"):
 native_raw=read(N/cohort/"native-spec.json");native=json.loads(native_raw)
 code=read(N/cohort/"run_original_anytypecore_cohort.py",native["controllerSHA256"])
 assert native["methods"]==40 and len(native["inputs"])==15
 out=O/cohort
 expected_runtime_inputs=15 if cohort=="baseline" else 16
 expected_payloads=expected_runtime_inputs+4
 scripts={};proofs={}
 for name in ("remote_supervisor.py","control_bootstrap.py","read_native_closure.py","cancel_native.py"):
  w=Rewrite(parents[name])
  for old,new in [
   ("pinkha.original-synchronized-dictionary-native-controller/1","pinkha.original-anytypecore-cohort40-native-controller/1"),
   ("pinkha.synchronized-dictionary","pinkha.anytypecore-cohort40"),
   ("pinkha-next-synchronized-dictionary","pinkha-next-anytypecore-cohort40"),
   ("/Users/m1/builds/pinkha-next-anytypecore-cohort40-baseline-r2-255b921a",native["work"]),
   ("/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/native-r2",native["control"]),
   ('"baseline-r2-20261207"','"'+native["attempt"]+'"'),
   ('"native-r2"','"'+cohort+'-r1"'),
   ('"dd3d8eaf1a591c45bccb7a0fcddf9db076464b6e"','"'+native["source"]+'"'),
   ('"fcc01ca5420fa012b972a0ba4ac3bbba77a65ff9ef05436bd02ff732e6a6b57f"','"'+native["controllerSHA256"]+'"'),
   ("run_original_anytypecore_baseline.py","run_original_anytypecore_cohort.py"),
   ("SYNCHRONIZED_ARRAY_PARENT_SIGNAL_MASK","ANYTYPECORE_COHORT40_PARENT_SIGNAL_MASK"),
   ('"original-baseline10"','"original-'+cohort+'40"'),
   ('"cohort"]=="baseline"','"cohort"]=="'+cohort+'"'),
   ('"cohort":"baseline","methods":10','"cohort":"'+cohort+'","methods":40'),
   ('"methods"]==10','"methods"]==40'),
   ('"tests_run"]==10','"tests_run"]==40'),
   ('"sourceInputCount"]==69','"sourceInputCount"]==72'),
   ('"sourceInputBytes"]==139949','"sourceInputBytes"]=='+str(native["originalPackage"]["selectedBytes"])),
   ('{"totalTestCount":10,"passedTests":10,"failedTests":0,"skippedTests":0}','{"totalTestCount":40,"passedTests":40,"failedTests":0,"skippedTests":0}'),
   ('["complete10"]','["complete40"]'),
   ('"ACTUAL_BASELINE10_PASS_ALL_CUSTODY_CLOSED"','"ACTUAL_CORE40_'+cohort.upper()+'_PASS_ALL_CUSTODY_CLOSED"'),
   ('allocation["candidateAuthorized"] is False','allocation["candidateAuthorized"] is '+str(cohort=="candidate"))]:
   if old in w.s and old!=new:w.replace(old,new,label="exact profile/schema binding")
  if name=="remote_supervisor.py":
   w.replace('One finite cooperative original SynchronizedDictionary baseline supervisor;','One finite cooperative original AnytypeCore Core40 '+cohort+' supervisor;',1,"header only")
  if name=="control_bootstrap.py":
   w.replace("assert len(expected)==14","assert len(expected)=="+str(expected_payloads),1,"exact runtime payload count")
  scripts[name]=w.finish();proofs[name]={"parent":meta(PARENT/name,parents[name]),"child":meta(out/name,scripts[name]),"operations":w.ops}
  before=defs(parents[name]);after=defs(scripts[name])
  assert set(before)==set(after)
  proofs[name]["unchangedFunctions"]=[key for key in before if before[key]==after[key]]
  proofs[name]["literalChangedFunctions"]=[key for key in before if before[key]!=after[key]]
  assert all("baseline-r2-20261207" not in scripts[name].decode() for _ in [0])
 allocation=json.loads(read(N/cohort/"root-allocation.template.json"))
 allocation["supervisorSHA256"]=h(scripts["remote_supervisor.py"])
 allocation_raw=jb(allocation)
 w=Rewrite(parents["gcp_launcher.py"])
 # Replace the exact review assignment once; historical paths stay unchanged.
 old=ast.get_source_segment(w.s,next(n for n in ast.parse(w.s).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="expected_reviews" for t in n.targets)))
 w.replace(old,"expected_reviews="+json.dumps(reviews,separators=(",",":"),sort_keys=True),1,"complete frozen review bindings")
 replacements=[
 ('One strict-SSH original SynchronizedDictionary baseline,','One strict-SSH original AnytypeCore Core40 '+cohort+','),
 ('TRANSPORT_ROOT=BASE/"synchronized-dictionary-release-preclaim/native-outer-r2-isolated-baseline-r2"','TRANSPORT_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/'+cohort+'"'),
 ('SOURCE_ROOT=BASE/"synchronized-dictionary-release-preclaim/native-controller-r3-isolated-baseline-r2"','SOURCE_ROOT=BASE/"anytypecore-four-fixture-cohort-preclaim/native-controller-r1"'),
 ('pinkha-next-synchronized-dictionary','pinkha-next-anytypecore-cohort40'),
 ('/Users/m1/builds/pinkha-next-anytypecore-cohort40-baseline-r2-255b921a',native["work"]),
 ('SOURCE="dd3d8eaf1a591c45bccb7a0fcddf9db076464b6e"','SOURCE="'+native["source"]+'"'),
 ('CONTROLLER_SHA="fcc01ca5420fa012b972a0ba4ac3bbba77a65ff9ef05436bd02ff732e6a6b57f"','CONTROLLER_SHA="'+native["controllerSHA256"]+'"'),
 ('NATIVE_SPEC_SHA="c36cd41211f0f2c99e7b146a83ee693f6e8e7a9d663f1cac13bc7550bda13203"','NATIVE_SPEC_SHA="'+h(native_raw)+'"'),
 ('SUPERVISOR_SHA="'+hashes["remote_supervisor.py"]+'"','SUPERVISOR_SHA="'+h(scripts["remote_supervisor.py"])+'"'),
 ('BOOTSTRAP_SHA="'+hashes["control_bootstrap.py"]+'"','BOOTSTRAP_SHA="'+h(scripts["control_bootstrap.py"])+'"'),
 ('CANCEL_SHA="'+hashes["cancel_native.py"]+'"','CANCEL_SHA="'+h(scripts["cancel_native.py"])+'"'),
 ('SNAPSHOT_SHA="'+hashes["read_native_closure.py"]+'"','SNAPSHOT_SHA="'+h(scripts["read_native_closure.py"])+'"'),
 ('pinkha.synchronized-dictionary','pinkha.anytypecore-cohort40'),
 ('<synchronized-dictionary-file-backed-','<anytypecore-cohort40-file-backed-'),
 ('"ROOT_ALLOCATED_ONE_ORIGINAL_BASELINE"','"ROOT_ALLOCATED_ONE_ORIGINAL_CORE40_'+cohort.upper()+'"'),
 ('"baseline-r2-20261207"','"'+native["attempt"]+'"'),
 ('CONTROL_ROOT+"/native-r2"','CONTROL_ROOT+"/'+cohort+'-r1"'),
 ('spec["candidateAuthorized"] is False','spec["candidateAuthorized"] is '+str(cohort=="candidate")),
 ('allocation["candidateAuthorized"] is False','allocation["candidateAuthorized"] is '+str(cohort=="candidate")),
 ('"cohort":"baseline","methods":10','"cohort":"'+cohort+'","methods":40'),
 ('"run_original_anytypecore_baseline.py":(SOURCE_ROOT/"run_original_anytypecore_baseline.py",CONTROLLER_SHA)','"run_original_anytypecore_cohort.py":(SOURCE_ROOT/"'+cohort+'/run_original_anytypecore_cohort.py",CONTROLLER_SHA)'),
 ('assert len(fixed_inputs)==13','assert len(fixed_inputs)=='+str(expected_runtime_inputs+3)),
 ('assert len(payload_files)==14','assert len(payload_files)=='+str(expected_payloads)),
 ('parent=BASE/"synchronized-dictionary-native-execution"','parent=BASE/"anytypecore-cohort40-native-execution"'),
 ('"phase":"original-baseline10"','"phase":"original-'+cohort+'40"'),
 ('"ACTUAL_BASELINE_RESULT_AND_BOTH_HOST_CLOSURES_RETAINED"','"ACTUAL_CORE40_'+cohort.upper()+'_RESULT_AND_BOTH_HOST_CLOSURES_RETAINED"')]
 for old,new in replacements:
  if old!=new:w.replace(old,new,label="exact launcher profile binding")
 w.replace('assert allocation["candidateAuthorized"] is '+str(cohort=="candidate"),
           'assert allocation["candidateAuthorized"] is '+str(cohort=="candidate")+'\nassert spec["cohort"]=="'+cohort+'" and spec["methods"]==40\nassert allocation["otherCohortAuthorized"] is False',1,"explicit current profile metadata")
 if cohort=="candidate":
  w.replace('assert allocation["otherCohortAuthorized"] is False',
   '''assert allocation["otherCohortAuthorized"] is False
assert re.fullmatch("[a-f0-9]{64}",spec["baselineOutcomeDispositionSHA256"])
assert allocation["baselineOutcomeDispositionSHA256"]==spec["baselineOutcomeDispositionSHA256"]''',1,"separate actual baseline proof binding")
 scripts["gcp_launcher.template.py"]=w.finish()
 before=defs(parents["gcp_launcher.py"]);after=defs(scripts["gcp_launcher.template.py"]);assert set(before)==set(after)
 proofs["gcp_launcher.template.py"]={"parent":meta(PARENT/"gcp_launcher.py",parents["gcp_launcher.py"]),
    "child":meta(out/"gcp_launcher.template.py",scripts["gcp_launcher.template.py"]),"operations":w.ops,
    "unchangedFunctions":[key for key in before if before[key]==after[key]],
    "literalChangedFunctions":[key for key in before if before[key]!=after[key]]}
 launch=copy.deepcopy(parent_launch)
 launch.update(schema="pinkha.anytypecore-cohort40-native-launch-spec/1",
    status="SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION",cohort=cohort,methods=40,
    source=native["source"],attempt=native["attempt"],control=native["control"],workspace=native["work"],
    allocationGCPPath=str(out/"root-allocation.json"),allocationSHA256=h(allocation_raw),
    controllerSHA256=native["controllerSHA256"],nativeSpecSHA256=h(native_raw),
    supervisorSHA256=h(scripts["remote_supervisor.py"]),bootstrapSHA256=h(scripts["control_bootstrap.py"]),
    cancelReaderSHA256=h(scripts["cancel_native.py"]),closureReaderSHA256=h(scripts["read_native_closure.py"]),
    launcherSHA256=h(scripts["gcp_launcher.template.py"]),
    gcpExecutionDirectory=str(B/"anytypecore-cohort40-native-execution"/native["attempt"]),
    rootSourceReviewSHA256="UNBOUND_ROOT_CORE40_CONTROLLER_REVIEW",
    rootAuthorizationReference="UNBOUND_SEPARATE_ROOT_NATIVE_GRANT",
    nativeAllocation=False,candidateAuthorized=False,reviewInputs=reviews,
    baselineOutcomeDispositionSHA256=native["baselineOutcomeDispositionSHA256"],
    peers=native["peers"],templateBoundary="Source-only Core40 "+cohort+" profile; no automatic other cohort, no consumed-state reuse, complete exact Root reviews/grant and current actual payload/public readback required.")
 launch_raw=jb(launch)
 alloc_inverse=json_inverse(parent_allocation,allocation);launch_inverse=json_inverse(parent_launch,launch)
 assert jb(reverse_json(allocation,alloc_inverse))==parent_allocation_raw
 assert jb(reverse_json(launch,launch_inverse))==parent_launch_raw
 # Reconstruct the prospective payload from the real physical GCP bytes. This
 # is not an actual grant. The future candidate needs one actual disposition.
 payload_files={
 "run_original_anytypecore_cohort.py":code,"native-spec.json":native_raw,
 "remote_supervisor.py":scripts["remote_supervisor.py"],"root-allocation.json":allocation_raw}
 physical=[]
 for row in native["inputs"]:
  b=read(N/"inputs"/row["path"],row["sha256"]);assert len(b)==row["bytes"]
  payload_files["inputs/"+row["path"]]=b
  physical.append(meta(N/"inputs"/row["path"],b)|{"remotePath":"inputs/"+row["path"]})
 assert len(payload_files)==19
 entries={name:{"bytes":len(b),"sha256":h(b),"base64":base64.b64encode(b).decode()} for name,b in payload_files.items()}
 payload={"schema":"pinkha.anytypecore-cohort40-native-control-payload/1","agent_id":launch["agent_id"],"conversation_id":launch["conversation_id"],"run":launch["run"],"source":launch["source"],"attempt":launch["attempt"],"files":entries}
 payload_raw=(json.dumps(payload,sort_keys=True)+"\n").encode()
 assert sum(map(len,payload_files.values()))<=1024**2 and len(payload_raw)<=2*1024**2
 for name,value in entries.items():assert base64.b64decode(value["base64"],validate=True)==payload_files[name]
 cfg={**launch,"agent":launch["agent_id"],"conversation":launch["conversation_id"],"run":launch["run"],
      "allocationRecord":allocation,"allocationRaw":allocation_raw.decode(),"payloadSHA256":h(payload_raw),
      "fileIdentities":{name:{"bytes":len(b),"sha256":h(b)} for name,b in payload_files.items()}}
 command_source="import json\nCFG=json.loads("+repr(json.dumps(cfg,sort_keys=True))+")\n"+scripts["control_bootstrap.py"].decode()
 # Exact local quoting as the inherited ssh_argv uses; no subprocess or SSH.
 import shlex
 remote_argument=shlex.join(["/usr/bin/python3","-c",command_source])
 assert len(remote_argument.encode())<65536
 leaf_names=[name for name in entries if name.startswith("inputs/")]
 assert len(leaf_names)==15
 namespace={"schema":"pinkha-core40-outer-full-input-audit/1","profile":cohort,
    "source":native["source"],"attempt":native["attempt"],"workspace":native["work"],"control":native["control"],
    "actualPhysicalGCPInputs":physical,"physicalNativeSpecAtTransportRootWillBeExact":meta(out/"native-spec.json",native_raw),
    "prospectivePayloadFiles":len(entries),"futureRuntimeRequiredPayloadFiles":expected_payloads,
    "prospectiveDecodedBytes":sum(map(len,payload_files.values())),"prospectivePayloadBytes":len(payload_raw),
    "prospectivePayloadSHA256":h(payload_raw),"allDecodedPayloadBytesExact":True,
    "prospectiveRemoteArgumentBytes":len(remote_argument.encode()),"unchangedInputMaxBytes":1048576,"unchangedPayloadMaxBytes":2097152,
    "candidateOutcomeInputPresent":False,"candidateOutcomeInputRequiredBeforeDispatch":cohort=="candidate",
    "nativeAllocation":False,"candidateAllocation":False,"actualPayloadMaterializedForExecution":False,
    "allOldActiveNamespaceLiteralsRemoved":True,"historicalDictionaryReviewAndDispositionPathsIntentionallyRetained":True}
 for name,b in scripts.items():
  text=b.decode()
  for old in ("baseline-r2-20261207","/Users/m1/builds/pinkha-next-synchronized-dictionary","run_original_anytypecore_baseline.py",
              '"native-r2"','original-baseline10',"SYNCHRONIZED_ARRAY_PARENT_SIGNAL_MASK"):
   assert old not in text,(cohort,name,old)
  tree=ast.parse(text)
  if name=="control_bootstrap.py":
   regexes=[n.args[0].value for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=="fullmatch" and n.args and isinstance(n.args[0],ast.Constant)]
   assert native["attempt"] in regexes and re.fullmatch(native["attempt"],native["attempt"])
    assert not re.fullmatch(native["attempt"],"baseline-r2-20261207")
   if name=="read_native_closure.py":
    assert 'assert control==Path('+json.dumps(native["control"])+')' in text
   assert '/native-r2\"' not in text,(cohort,name,'stale complete control path')
 profiles[cohort]={"scripts":scripts,"nativeSpec":native_raw,"allocation":allocation_raw,"launch":launch_raw,
    "proofs":proofs,"allocationInverse":alloc_inverse,"launchInverse":launch_inverse,"audit":namespace,
    "metadata":{"profile":cohort,"source":native["source"],"attempt":native["attempt"],"workspace":native["work"],
      "control":native["control"],"controllerSHA256":native["controllerSHA256"],"nativeSpecSHA256":h(native_raw),
      "supervisorSHA256":h(scripts["remote_supervisor.py"]),"bootstrapSHA256":h(scripts["control_bootstrap.py"]),
      "cancelReaderSHA256":h(scripts["cancel_native.py"]),"closureReaderSHA256":h(scripts["read_native_closure.py"]),
      "launcherSHA256":h(scripts["gcp_launcher.template.py"]),"allocationTemplateSHA256":h(allocation_raw),"launchTemplateSHA256":h(launch_raw),
      "payloadCurrentFileCount":len(entries),"payloadFutureRequiredFileCount":expected_payloads,
      "payloadCurrentDecodedBytes":namespace["prospectiveDecodedBytes"],"payloadCurrentBytes":len(payload_raw),"sourceOnly":True}}
proof={"schema":"pinkha-core40-whole-outer-derivation/1","status":"SOURCE_ONLY_UNBOUND","parentRootReviewSHA256":"a4232073d31b8c9a4ad31ac0ce4119a0bff3c471010562758bf62552d8049e01",
    "method":"Full forward transforms and reverse by exact byte spans with every intermediate SHA256; all actual parent files remain unchanged.",
    "profiles":{c:{"metadata":v["metadata"],"sources":v["proofs"],"allocationInverse":v["allocationInverse"],"launchInverse":v["launchInverse"]} for c,v in profiles.items()},
    "parentLaunch":meta(PARENT/"launch-spec.review-bound.template.json",parent_launch_raw),
    "parentAllocation":meta(PARENT/"root-allocation.review-bound.template.json",parent_allocation_raw),
    "sameLifecycleAndBudgets":True,"nativeInvocations":0,"MacActions":0}
plan={"schema":"pinkha-core40-finite-outer-source-proposal/1","status":"SOURCE_ONLY_NO_NATIVE_GRANT","profiles":{c:v["metadata"] for c,v in profiles.items()},
    "rootDecidesHostAndScheduling":True,"inheritedHost":"Mac1 Catalyst arm64109bcd84","sourceOnlyHostNotReprobed":True,
    "ownSourceMiB":[64,256],"currentOwnNativeMiB":[0,0],"proposedOneNativeMiB":[2560,2048],
    "frozenPeerFloorsMiB":{"Root":[256,256],"Research":[64,256],"PDF":[1184,1792]},
    "currentActualMacPeersMiB":{"Root":[256,256],"Research":[64,256],"PDF":[160,256]},
    "separateResearchGCPTemporaryMiB":[256,512],"unknownOwnersAndOSFloorsUnchanged":True,
    "separateCandidateRequirement":"No automatic candidate. Current candidate map has15 source inputs; runtime requires16 including the future actual Root baseline disposition and separate exact grant. Its source template cannot stage or dispatch.",
    "baselinePayload":"19 complete prospective entries; exact grant/allocation readback must replace the false template before any invocation.",
    "oldDictionaryR1AndEveryStandaloneControlUnchanged":True,"noOriginalCacheReuse":True,"AtomicAndTaskStreamOutsideCohort":True,
    "rootControllerAndOuterReview":"UNBOUND","runtimeLifecycle":"Inherited masked actual-handle registration, sole wait4 retirement, cooperative cancel, file-backed control inputs and actual receipt/lease closure; no receipt-ID signaling.",
    "caseContract":"Only exact40 actual method outcomes; zero exit requires40Pass/0Fail/0Skip, full source/deps/custody and both-host closure. Red, no-result and closure domains remain separate."}
assert not O.exists();O.mkdir()
for cohort,v in profiles.items():
 out=O/cohort;out.mkdir()
 for name,b in v["scripts"].items():
  with (out/name).open("xb") as f:f.write(b)
 for name,b in [("native-spec.json",v["nativeSpec"]),("root-allocation.template.json",v["allocation"]),("launch-spec.template.json",v["launch"]),("existing-ubuntu-mac1-route-r3.json",route)]:
  with (out/name).open("xb") as f:f.write(b)
 for name,value in [("namespace-input-audit-r1.json",v["audit"])]:
  with (out/name).open("xb") as f:f.write(jb(value))
 for name,b in v["scripts"].items():
  original=parents["gcp_launcher.py" if name=="gcp_launcher.template.py" else name]
  diff="".join(difflib.unified_diff(original.decode().splitlines(True),b.decode().splitlines(True),fromfile="parent/"+name,tofile=cohort+"/"+name)).encode()
  with (out/(name+".diff")).open("xb") as f:f.write(diff)
for name,value in [("whole-outer-inverse-r1.json",proof),("review-input-readback-r1.json",review_readback),("PLAN.json",plan)]:
 with (O/name).open("xb") as f:f.write(jb(value))
result={"profiles":{c:v["metadata"] for c,v in profiles.items()},
 "inverse":meta(O/"whole-outer-inverse-r1.json",jb(proof)),"plan":meta(O/"PLAN.json",jb(plan)),
 "existingReviewInputsRead":len([x for x in review_readback if not x.get("status")]),"unboundRootReviews":2,
 "sourceOnly":True}
with (O/"source-authoring-completion-r1.json").open("xb") as f:f.write(jb(result))
print(json.dumps(result))
