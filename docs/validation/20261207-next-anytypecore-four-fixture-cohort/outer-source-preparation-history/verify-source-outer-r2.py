#!/usr/bin/env python3
"""Source-only full namespace, payload, inverse and inert-profile verification."""
import ast,base64,copy,datetime,difflib,hashlib,json,pathlib,re,stat
P=pathlib.Path
B=P("/mnt/development/projects/evidence/pinkha-next-255b921a")
A=B/"anytypecore-four-fixture-cohort-preclaim"
N=A/"native-controller-r1";OLD=A/"native-outer-r1";O=A/"native-outer-r2-control-path"
def h(b):return hashlib.sha256(b).hexdigest()
def jb(v):return json.dumps(v,indent=2,sort_keys=True).encode()+b"\n"
def read(p):
 a=p.lstat();assert stat.S_ISREG(a.st_mode) and not p.is_symlink()
 b=p.read_bytes();z=p.lstat()
 assert (a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mode,z.st_uid,z.st_gid,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 return b
def meta(p,b):return {"path":str(p),"bytes":len(b),"sha256":h(b),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def definitions(raw):
 s=raw.decode()
 return {n.name:ast.get_source_segment(s,n) for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def assignment(text,name):
 nodes=[n for n in ast.walk(ast.parse(text)) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
 assert len(nodes)==1,(name,len(nodes));return nodes[0].value
def pure(node,context):
 if isinstance(node,ast.Constant):return node.value
 if isinstance(node,ast.Name):return context[node.id]
 if isinstance(node,ast.Subscript):return pure(node.value,context)[pure(node.slice,context)]
 if isinstance(node,ast.BinOp) and isinstance(node.op,ast.Div):return pure(node.left,context)/pure(node.right,context)
 if isinstance(node,ast.BinOp) and isinstance(node.op,ast.Add):return pure(node.left,context)+pure(node.right,context)
 if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in ("Path","P","str"):
  assert len(node.args)==1 and not node.keywords
  return {"Path":P,"P":P,"str":str}[node.func.id](pure(node.args[0],context))
 raise AssertionError(ast.dump(node))
def value(text,name,context=None):return pure(assignment(text,name),context or {})
def inverse_spans(parent,child):
 s=parent.decode();t=child.decode();assert s.isascii() and t.isascii()
 ops=[]
 for tag,i,j,k,l in difflib.SequenceMatcher(None,s,t,autojunk=False).get_opcodes():
  if tag!="equal":ops.append({"beforeOffset":i,"afterOffset":k,"old":s[i:j],"new":t[k:l]})
 f=s
 for x in reversed(ops):
  i=x["beforeOffset"];assert f[i:i+len(x["old"])]==x["old"]
  f=f[:i]+x["new"]+f[i+len(x["old"]):]
 assert f==t
 r=t
 for x in reversed(ops):
  i=x["afterOffset"];assert r[i:i+len(x["new"])]==x["new"]
  r=r[:i]+x["old"]+r[i+len(x["new"]):]
 assert r==s
 return ops
derivation=json.loads(read(O/"whole-outer-inverse-r1.json"))
rows=[];delta=[];profiles={}
script_names=["gcp_launcher.template.py","remote_supervisor.py","control_bootstrap.py","read_native_closure.py","cancel_native.py"]
for cohort in ("baseline","candidate"):
 native_raw=read(N/cohort/"native-spec.json");native=json.loads(native_raw)
 code=read(N/cohort/"run_original_anytypecore_cohort.py");inner=code.decode()
 assert h(code)==native["controllerSHA256"]
 assert read(O/cohort/"native-spec.json")==native_raw
 launch_raw=read(O/cohort/"launch-spec.template.json");launch=json.loads(launch_raw)
 allocation_raw=read(O/cohort/"root-allocation.template.json");allocation=json.loads(allocation_raw)
 assert allocation["authorized"] is False and allocation["candidateAuthorized"] is False and allocation["otherCohortAuthorized"] is False
 assert launch["nativeAllocation"] is False and launch["candidateAuthorized"] is False
 assert launch["status"]=="SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION"
 assert launch["source"]==native["source"]==allocation["source"]
 assert launch["attempt"]==native["attempt"]==allocation["attempt"]
 assert launch["cohort"]==native["cohort"]==allocation["cohort"]==cohort
 assert launch["methods"]==native["methods"]==allocation["methods"]==40
 assert native["originalPackage"]["phaseFiles"]==72
 assert len(native["inputs"])==15 and len(native["expectedCases"])==40 and len(set(native["expectedCases"]))==40
 assert launch["workspace"]==native["work"] and launch["control"]==native["control"]
 assert value(inner,"COHORT")==cohort and value(inner,"ATTEMPT")==native["attempt"]
 assert str(value(inner,"WORK"))==native["work"] and str(value(inner,"CONTROL"))==native["control"]
 assert h(allocation_raw)==launch["allocationSHA256"]
 assert allocation["specSHA256"]==h(native_raw)==launch["nativeSpecSHA256"]
 assert allocation["controllerSHA256"]==h(code)==launch["controllerSHA256"]
 assert launch["allocationGCPPath"]==str(O/cohort/"root-allocation.json")
 assert not (O/cohort/"root-allocation.json").exists()
 assert all(x["sha256"].startswith("UNBOUND_") for k,x in launch["reviewInputs"].items() if k in ("controller","whole-new-outer-review"))
 scripts={name:read(O/cohort/name) for name in script_names};texts={k:v.decode() for k,v in scripts.items()}
 for name,raw in scripts.items():
  text=raw.decode();ast.parse(text)
  proof=derivation["profiles"][cohort]["sources"][name]
  assert proof["child"]["sha256"]==h(raw)
  parent_path=P(proof["parent"]["path"]);parent=read(parent_path);assert h(parent)==proof["parent"]["sha256"]
  current=parent.decode()
  for op in proof["operations"]:
   assert h(current.encode())==op["beforeSHA256"]
   assert [m.start() for m in re.finditer(re.escape(op["old"]),current)]==op["beforeOffsets"]
   current=current.replace(op["old"],op["new"]);assert h(current.encode())==op["afterSHA256"]
  assert current.encode()==raw
  for op in reversed(proof["operations"]):
   assert h(current.encode())==op["afterSHA256"]
   for i in reversed(op["afterOffsets"]):
    assert current[i:i+len(op["new"])]==op["new"]
    current=current[:i]+op["old"]+current[i+len(op["new"]):]
   assert h(current.encode())==op["beforeSHA256"]
  assert current.encode()==parent
  old=read(OLD/cohort/name)
  operations=inverse_spans(old,raw)
  olddefs=definitions(old);newdefs=definitions(raw);assert olddefs==newdefs
  if name in ("remote_supervisor.py","control_bootstrap.py","cancel_native.py"):assert old==raw
  elif name=="read_native_closure.py":
   oldpath="/Users/m1/builds/pinkha-next-anytypecore-cohort40-controls-255b921a/native-r2"
   assert old.count(oldpath.encode())==1 and old.replace(oldpath.encode(),native["control"].encode())==raw
  elif name=="gcp_launcher.template.py":
   oldreader=read(OLD/cohort/"read_native_closure.py")
   expected=old.replace(str(OLD).encode(),str(O).encode())
   expected=expected.replace(b'anytypecore-four-fixture-cohort-preclaim/native-outer-r1/',b'anytypecore-four-fixture-cohort-preclaim/native-outer-r2-control-path/')
   expected=expected.replace(h(oldreader).encode(),h(scripts["read_native_closure.py"]).encode())
   assert expected==raw
  assert '/native-r2"' not in text and '"native-r2"' not in text
  assert "baseline-r2-20261207" not in text
  assert '"/Users/m1/builds/pinkha-next-synchronized-dictionary' not in text
  assert native["attempt"] in text
  delta.append({"profile":cohort,"name":name,"parent":meta(OLD/cohort/name,old),"child":meta(O/cohort/name,raw),"wholeForwardReverseExact":True,"allFunctionsByteExact":list(newdefs),"operations":operations})
  rows.append({"profile":cohort,"name":name,"fullParentInverseVerified":True,"operations":len(proof["operations"]),"sites":sum(x["count"] for x in proof["operations"]),"current":meta(O/cohort/name,raw)})
 gcp=texts["gcp_launcher.template.py"];supervisor=texts["remote_supervisor.py"];boot=texts["control_bootstrap.py"];reader=texts["read_native_closure.py"];cancel=texts["cancel_native.py"]
 assert str(value(gcp,"TRANSPORT_ROOT",{"BASE":B}))==str(O/cohort)
 assert str(value(gcp,"SOURCE_ROOT",{"BASE":B}))==str(N)
 assert value(gcp,"WORK")==native["work"] and value(gcp,"SOURCE")==native["source"]
 root=value(gcp,"CONTROL_ROOT");assert root==str(P(native["control"]).parent)
 assert value(gcp,"control",{"CONTROL_ROOT":root})==native["control"]
 assert value(supervisor,"SOURCE")==native["source"] and str(value(supervisor,"WORK"))==native["work"]
 sroot=value(supervisor,"CONTROL_ROOT")
 assert str(value(supervisor,"CONTROL",{"CONTROL_ROOT":sroot}))==native["control"]
 assert value(boot,"SOURCE")==native["source"] and str(value(boot,"WORK"))==native["work"]
 assert str(value(boot,"target",{"ROOT":value(boot,"ROOT")}))==native["control"]
 assert 'assert control==Path('+json.dumps(native["control"])+')' in reader
 assert 'assert CFG["control"]==str(root/'+json.dumps(cohort+"-r1")+')' in cancel
 assert str(value(cancel,"root"))==root
 for name,text in [("gcp",gcp),("supervisor",supervisor),("bootstrap",boot)]:
  patterns=[n.args[0].value for n in ast.walk(ast.parse(text)) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=="fullmatch" and n.args and isinstance(n.args[0],ast.Constant) and isinstance(n.args[0].value,str) and n.args[0].value.startswith("core40-")]
  assert patterns==[native["attempt"]],(name,patterns)
  assert re.fullmatch(patterns[0],native["attempt"]) and not re.fullmatch(patterns[0],native["attempt"]+"-extra")
  other="core40-"+("candidate" if cohort=="baseline" else "baseline")+"-r1-20261207"
  assert not re.fullmatch(patterns[0],other)
 hashfields={"CONTROLLER_SHA":h(code),"NATIVE_SPEC_SHA":h(native_raw),"SUPERVISOR_SHA":h(scripts["remote_supervisor.py"]),"BOOTSTRAP_SHA":h(scripts["control_bootstrap.py"]),"CANCEL_SHA":h(scripts["cancel_native.py"]),"SNAPSHOT_SHA":h(scripts["read_native_closure.py"])}
 assert all(value(gcp,k)==v for k,v in hashfields.items())
 assert launch["launcherSHA256"]==h(scripts["gcp_launcher.template.py"])
 assert launch["supervisorSHA256"]==allocation["supervisorSHA256"]==h(scripts["remote_supervisor.py"])
 assert launch["bootstrapSHA256"]==h(scripts["control_bootstrap.py"])
 assert launch["cancelReaderSHA256"]==h(scripts["cancel_native.py"])
 assert launch["closureReaderSHA256"]==h(scripts["read_native_closure.py"])
 payload={"run_original_anytypecore_cohort.py":code,"native-spec.json":native_raw,"root-allocation.json":allocation_raw,"remote_supervisor.py":scripts["remote_supervisor.py"]}
 for x in native["inputs"]:
  b=read(N/"inputs"/x["path"]);assert len(b)==x["bytes"] and h(b)==x["sha256"]
  payload["inputs/"+x["path"]]=b
 assert len(payload)==19 and sum(map(len,payload.values()))==838354+(36 if cohort=="candidate" else 0)
 for b in payload.values():assert base64.b64decode(base64.b64encode(b),validate=True)==b
 for text in (reader,supervisor):
  assert '"sourceInputCount"]==72' in text and '"sourceInputBytes"]=='+str(native["originalPackage"]["selectedBytes"]) in text
  assert '"tests_run"]==40' in text and '["complete40"] is True' in text
  assert '{"totalTestCount":40,"passedTests":40,"failedTests":0,"skippedTests":0}' in text
 expected_runtime=19 if cohort=="baseline" else 20
 assert "assert len(expected)=="+str(expected_runtime) in boot and "assert len(payload_files)=="+str(expected_runtime) in gcp
 if cohort=="candidate":
  assert 'assert re.fullmatch("[a-f0-9]{64}",spec["baselineOutcomeDispositionSHA256"])' in gcp
  assert 'allocation["baselineOutcomeDispositionSHA256"]==spec["baselineOutcomeDispositionSHA256"]' in gcp
  assert "qualified-baseline-disposition.json" in inner
 profiles[cohort]={"source":native["source"],"workspace":native["work"],"control":native["control"],"attempt":native["attempt"],"currentPhysicalPayloadFiles":len(payload),"runtimePayloadRequired":expected_runtime,"decodedBytes":sum(map(len,payload.values())),"all15InputBytesExact":True,"current19IsNotAnActualGrant":True,"candidateMissingActualBaselineInput":cohort=="candidate","innerSourceSHA256":h(code),"nativeSpecSHA256":h(native_raw),"allCompletePathsAndAttemptPatternsEqual":True,"all24HistoricalReviewInputsRemainBound":True,"allCurrentReviewAndGrantFieldsUnbound":True,"allOriginalLifecycleAndBudgetsUnchanged":True}
proof={"schema":"pinkha-core40-r2-complete-source-audit/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"SOURCE_ONLY_FULL_NAMESPACE_AND_INVERSE_VERIFIED","profiles":profiles,"files":rows,"r1ToR2WholeInverses":delta,"retainedR1Finding":meta(A/"outer-r1-complete-control-path-finding-r1.json",read(A/"outer-r1-complete-control-path-finding-r1.json")),"sourceAndNativeActions":{"Mac":0,"runtimeMain":0,"native":0,"SwiftCompiler":0},"boundary":"Static pure-expression/source analysis plus complete original byte inverse; no runtime or native acceptance. Current false allocation templates and UNBOUND Root reviews reject dispatch. R1 remains immutable/unexecuted; only its stale complete closure path was corrected with dependent hashes/GCP locations."}
with (O/"complete-source-audit-r1.json").open("xb") as f:f.write(jb(proof))
print(json.dumps({"proof":meta(O/"complete-source-audit-r1.json",jb(proof)),"profiles":profiles,"fullFiles":len(rows),"r1ToR2AllFunctionBodiesExact":True}))
