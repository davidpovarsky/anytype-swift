import pathlib,json,hashlib,ast,base64,copy,datetime,resource,tokenize,io,gzip,re
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728))
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
D=B/"native-capacity-evidence-r3/current-core-original-native-successor-r1"
Q=D/"current-core400-repair-successor-r1"
O=Q/"materializer-proposal-r1";I=Q/"materializer-independent-proposal-r1"
assert not O.exists() and not I.exists(),"create only a new isolated proposal"
R=B/"root-current-core400-native-bound-r1/materializer"
S=B/"root-current-core400-r18-source-bound-r1"
SOURCE="74f21f940631f7377a28ac5e33aa5210801c256f"
STAGE="UNBOUND_ORIGINAL_CURRENT_CORE400_R18_CONTROL_MATERIALIZATION_GRANT_R1"
NATIVE="UNBOUND_ORIGINAL_CURRENT_CORE400_R18_NATIVE_GRANT_R1"
def sha(b):return hashlib.sha256(b).hexdigest()
def describe(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def exact(p,n,h):
 b=p.read_bytes();assert len(b)==n and sha(b)==h,{"path":str(p),"bytes":len(b),"sha256":sha(b)};return b
def assignment(text,name):
 return next(n for n in ast.parse(text).body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id==name for x in n.targets))
def literal(text,name):
 return ast.literal_eval(assignment(text,name).value)
def json_assignment(text,name):
 n=assignment(text,name);return json.loads(ast.literal_eval(n.value.args[0]))
def canonical_json_assignment(name,value):
 return name+"=json.loads("+repr(json.dumps(value,sort_keys=True))+")"
def functions(text):
 return {n.name:ast.get_source_segment(text,n) for n in ast.walk(ast.parse(text)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def number_replace(text,old,new,count):
 tokens=list(tokenize.generate_tokens(io.StringIO(text).readline))
 hits=[x for x in tokens if x.type==tokenize.NUMBER and x.string==old]
 assert len(hits)==count,{"number":old,"expected":count,"actual":len(hits)}
 lines=text.splitlines(keepends=True);starts=[];at=0
 for line in lines:starts.append(at);at+=len(line)
 for token in reversed(hits):
  a=starts[token.start[0]-1]+token.start[1];b=starts[token.end[0]-1]+token.end[1]
  assert text[a:b]==old;text=text[:a]+new+text[b:]
 return text
class Derivative:
 def __init__(self,p,n,h):
  self.path=p;self.original=exact(p,n,h).decode();self.text=self.original;self.ops=[]
 def replace(self,old,new,count,label):
  assert old!=new and self.text.count(old)==count,{"label":label,"actual":self.text.count(old),"expected":count}
  before=self.text;self.text=self.text.replace(old,new)
  positions=[x.start() for x in re.finditer(re.escape(old),before)]
  assert len(positions)==count
  self.ops.append({"kind":"literal-spans","label":label,"old":old,"new":new,"count":count,"beforeSpans":[[p,p+len(old)] for p in positions],"afterSpans":[[p+i*(len(new)-len(old)),p+i*(len(new)-len(old))+len(new)] for i,p in enumerate(positions)],"beforeSHA256":sha(before.encode()),"afterSHA256":sha(self.text.encode())})
 def number(self,old,new,count,label):
  before=self.text;self.text=number_replace(self.text,str(old),str(new),count)
  self.ops.append({"kind":"number-token","label":label,"old":str(old),"new":str(new),"count":count,"beforeSHA256":sha(before.encode()),"afterSHA256":sha(self.text.encode())})
 def json_object(self,name,new,label):
  old=json_assignment(self.text,name);oldSource=ast.get_source_segment(self.text,assignment(self.text,name))
  assert oldSource==canonical_json_assignment(name,old),"preserve original exact serialization"
  changes=[{"key":k,"old":old[k],"new":new[k]} for k in old if old[k]!=new[k]]
  assert set(old)==set(new) and changes
  before=self.text;self.text=self.text.replace(oldSource,canonical_json_assignment(name,new),1)
  self.ops.append({"kind":"json-object","label":label,"name":name,"changes":changes,"beforeSHA256":sha(before.encode()),"afterSHA256":sha(self.text.encode())})
 def json_rows(self,name,new,label):
  old=json_assignment(self.text,name);oldSource=ast.get_source_segment(self.text,assignment(self.text,name))
  assert oldSource==canonical_json_assignment(name,old)
  assert len(old)==len(new)
  changes=[{"index":i,"old":a,"new":b} for i,(a,b) in enumerate(zip(old,new)) if a!=b];assert len(changes)==3
  before=self.text;self.text=self.text.replace(oldSource,canonical_json_assignment(name,new),1)
  self.ops.append({"kind":"json-rows","label":label,"name":name,"changes":changes,"beforeSHA256":sha(before.encode()),"afterSHA256":sha(self.text.encode())})
 def validate(self,count,ignored=()):
  assert functions(self.original)==functions(self.text) and len(functions(self.text))==count
  class Normalize(ast.NodeTransformer):
   def visit_Assign(self,node):
    if any(isinstance(x,ast.Name) and x.id in ignored for x in node.targets):
     node=copy.deepcopy(node);node.value=ast.Constant(value="DECLARED_DATA_ONLY");return node
    return self.generic_visit(node)
   def visit_Constant(self,node):return ast.copy_location(ast.Constant(value="LITERAL_ONLY"),node)
  shape=lambda t:ast.dump(Normalize().visit(ast.parse(t)),include_attributes=False)
  assert shape(self.original)==shape(self.text),str(self.path)
  def apply(text,op,reverse=False):
   old,new=("new","old") if reverse else ("old","new")
   if op["kind"]=="literal-spans":
    spans=op["afterSpans"] if reverse else op["beforeSpans"]
    assert len(spans)==op["count"] and all(text[a:b]==op[old] for a,b in spans),op["label"]
    for a,b in reversed(spans):text=text[:a]+op[new]+text[b:]
    return text
   if op["kind"]=="number-token":return number_replace(text,op[old],op[new],op["count"])
   value=json_assignment(text,op["name"]);oldSource=ast.get_source_segment(text,assignment(text,op["name"]))
   assert oldSource==canonical_json_assignment(op["name"],value)
   for change in op["changes"]:
    key=change["key"] if op["kind"]=="json-object" else change["index"]
    assert value[key]==change[old];value[key]=change[new]
   return text.replace(oldSource,canonical_json_assignment(op["name"],value),1)
  forward=self.original
  for op in self.ops:
   assert sha(forward.encode())==op["beforeSHA256"];forward=apply(forward,op);assert sha(forward.encode())==op["afterSHA256"]
  assert forward==self.text
  reverse=self.text
  for op in reversed(self.ops):
   assert sha(reverse.encode())==op["afterSHA256"];reverse=apply(reverse,op,True);assert sha(reverse.encode())==op["beforeSHA256"]
  assert reverse==self.original
  return {"original":describe(self.path),"resultBytes":len(self.text.encode()),"resultSHA256":sha(self.text.encode()),"operations":self.ops,"completeForwardExact":True,"completeInverseExact":True,"functions":{k:sha(v.encode()) for k,v in functions(self.original).items()},"allOriginalFunctionBodiesByteExact":True,"nonliteralASTUnchangedExceptDeclaredPayloadAssignments":True,"ignoredPayloadAssignments":list(ignored)}
# Complete original accepted source/closure/immutable current input custody.
receiptPath=S/"source-terminal-r1/source-full-package-freeze-core400-r18-r1.json"
freezePath=S/"native-source-freeze-r1.json"
closurePath=S/"source-terminal-r1/source-independent-closure-core400-r18-r1.json"
sourceReceipt=json.loads(exact(receiptPath,3105510,"dacb330c9577c52c8a7de98079dd6454af49615daf17308955a72e8c65331a40"))
freeze=json.loads(exact(freezePath,272817,"8b3822dcd232ffcd5c345bdc1691ca8044ec60d30f9110d02cd77785eb6e0106"))
sourceClosure=json.loads(exact(closurePath,23120,"937a5462252c35b5498b12df1e8bce9971321a1fbf4c5c68145af5a1f9f9b151"))
sourceGrantPath=S/"ROOT_ONE_USE_SOURCE406_GRANT_R18_R1.json"
sourceGrant=json.loads(exact(sourceGrantPath,2984,"194aa935065199237d206515f7a24825462171c413f467c1c91879af08d9a35c"))
assert sourceReceipt["source"]==freeze["source"]==sourceClosure["source"]==sourceGrant["source"]==SOURCE
assert sourceReceipt["status"]=="SOURCE_PREPARED" and sourceReceipt["sourcePrepared"] and sourceReceipt["allOwnedChildrenClosed"] and len(sourceReceipt["steps"])==43
assert all(x["closure"]["verified"] and x["closure"]["reaped"] and x["closure"]["pidState"]==x["closure"]["groupState"]=="ESRCH" for x in sourceReceipt["steps"])
assert len(sourceClosure["currentNumericObservations"])==44 and sourceClosure["allCurrentNumericObservationsAbsent"] and len(sourceClosure["locks"])==2 and all(x["free"] for x in sourceClosure["locks"])
assert all(x["pidState"]==x["groupState"]=="ESRCH" and not x["groupMembers"] for x in sourceClosure["currentNumericObservations"])
assert freeze["sourceCount"]==len(freeze["sourceManifest"])==len(freeze["sourceGitBindings"])==406 and freeze["sourceBytes"]==5664790 and freeze["originalContractsCount"]==26
currentStagePath=Q/"source-stage/source-full-package-freeze-core400-r18-r1.py"
currentStage=exact(currentStagePath,115753,"af5df38cb21f5d41b15a18f54b738fa17ed319c7f8ff2d00acf14d73f541741e").decode()
cfgCurrent=json_assignment(currentStage,"CFG")
for row in cfgCurrent["trackedInputs"]:
 x=freeze["sourceGitBindings"][row["path"]]
 assert x["gitBlob"]==row["oid"] and x["literalBytes"]==row["bytes"] and x["gitMode"]==row["mode"]
assert freeze["grammarPaths"]==cfgCurrent["apps"]
nativePath=Q/"native/run-current-core400-r18-mac1-cold-r1.py"
nativeBytes=exact(nativePath,159860,"291b5f94429b6dbd301a911d864fd2b763ec1d295c4108f72557beb65a1c74ad")
specPath=Q/"native-package-proposal-r1/native-spec-current-core400-r18-cold-r1.json"
specBytes=exact(specPath,232237,"ab34fd595ad468e4c2235a6a48e4760e4aee7d3850a2d066d5c6dee24acc1e56")
assert json.loads(specBytes)["source"]==SOURCE
m=Derivative(R/"materialize-current-core400-r13-native-controls-r1.py",1587602,"5c24bf4732efb3d48120e4aefd4802a71272decce5b86e8b6b6a6a7111003b7c")
mo=Derivative(R/"launch-materialize-current-core400-r13-controls-r1.py",5590,"6d81f031cac84c70e322cac7cdc9b664e62af0d651d6bfe499987b1dada6718b")
mi=Derivative(R/"invoke-one-original-current-core400-r13-control-materialization-r1.py",2315,"6e844814092290209dcb74d652fcafc46b6185d3146cc7af42035bdda4150d94")
ri=Derivative(D/"control-independent-bound-r1/current-core400-r13-control-independent-read-r1.py",11945,"1d1b4182a14ed352be030f81f79714aa0e0d38ae63e149ac9be93e183d0a4876")
ro=Derivative(D/"control-independent-bound-r1/launch-current-core400-r13-control-independent-read-r1.py",7031,"a50f998d91487493563ed2343a8305be68db8b37fb7515be03f2727890665430")
rv=Derivative(D/"control-independent-bound-r1/invoke-one-original-current-core400-r13-control-read-r1.py",2383,"d853b1ea0e5f383243386cd1480e57b2211017494683fe1f1ef558a7b8ac80ae")
oldUnboundPath=D/"native-control-materialization-proposal-r1/materializer/materialize-current-core400-r13-native-controls-r1.py"
oldUnbound=oldUnboundPath.read_text();oldUnboundFiles=json_assignment(oldUnbound,"CONTROL_FILES")
nativeGrantName="research-study-core112-cold-r1-control-inputs/root-one-research-study-core112-native-allocation-r1.json"
oldPlaceholderRow=next(x for x in oldUnboundFiles if x["name"]==nativeGrantName)
oldPlaceholder=base64.b64decode(oldPlaceholderRow["contentBase64"],validate=True)
assert len(oldPlaceholder)==309 and sha(oldPlaceholder)=="0afa847fec0de7c2d04174a9b017ad23d86ffcb113c3769e69a0eb367cf9ac00"
newPlaceholder=oldPlaceholder.replace(b"CURRENT_CORE400_R13",b"CURRENT_CORE400_R18").replace(b"45c5465f0ff3292ab1e3f5aaab100981d2825133",SOURCE.encode())
pv=json.loads(newPlaceholder);assert pv["grant"]==NATIVE and pv["executionAllowed"] is False and pv["NativeAllocated"] is False and pv["source"]==SOURCE
protected=[m.path,mo.path,mi.path,ri.path,ro.path,rv.path,oldUnboundPath,currentStagePath,nativePath,specPath,receiptPath,freezePath,closurePath,sourceGrantPath,Q/"native-success-acceptance-proposal-r1/read-current-core400-r18-strict-success-proposal-r1.py"]
protectedBefore=[describe(p) for p in protected]
# Whole CFG data replacement preserves every original key, guard, historical contract and dependency.
oldCFG=json_assignment(m.text,"CFG");newCFG=copy.deepcopy(cfgCurrent);newCFG["allocationSHA"]=STAGE
assert set(newCFG)==set(oldCFG) and newCFG["contracts"]==oldCFG["contracts"] and newCFG["apps"]==oldCFG["apps"]
assert newCFG["sourceBudget"]==oldCFG["sourceBudget"]==67108864 and newCFG["memoryBudget"]==oldCFG["memoryBudget"]==268435456
m.json_object("CFG",newCFG,"current406 original immutable source CFG; new stage grant UNBOUND")
oldRows=json_assignment(m.text,"CONTROL_FILES");assert len(oldRows)==21
for row in oldRows:
 b=base64.b64decode(row["contentBase64"],validate=True)
 assert len(b)==row["bytes"] and sha(b)==row["sha256"] and hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==row["gitBlob"] and row["mode"]==420
replacements={
"run-current-core400-r13-mac1-cold-r1.py":("run-current-core400-r18-mac1-cold-r1.py",nativeBytes),
"native-spec-current-core400-r13-cold-r1.json":("native-spec-current-core400-r18-cold-r1.json",specBytes),
nativeGrantName:(nativeGrantName,newPlaceholder)
}
newRows=[]
for row in oldRows:
 if row["name"] not in replacements:newRows.append(copy.deepcopy(row));continue
 name,b=replacements[row["name"]]
 newRows.append({"name":name,"bytes":len(b),"sha256":sha(b),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),"mode":420,"contentBase64":base64.b64encode(b).decode()})
m.json_rows("CONTROL_FILES",newRows,"only current runner/spec and original explicitly UNBOUND Native grant placeholder")
m.replace("1df8af750c07085dddc5bcc5155386d523ffa8d86a446cfd8591d945de49ed0d",STAGE,1,"new materialization stage grant UNBOUND")
m.replace("a9fb10bd46be0b48526596e47077f810844d1f23aa7be7262cc799949eb99821",NATIVE,1,"new separate Native grant UNBOUND")
m.replace("core400-r13","core400-r18",m.text.count("core400-r13"),"current namespace literal occurrences only")
phaseOld=next(n for n in ast.walk(ast.parse(m.text)) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="phaseBindings" for x in n.targets))
phaseOldText=ast.get_source_segment(m.text,phaseOld)
newPhase={"sourcePhase":sourceClosure["receipt"],"sourceClosure":{"path":"/Users/m1/builds/pinkha-next-255b921a/current-core400-r18-preclaim-r1/source-full-package-freeze-core400-r18-r1-independent-closure.json","bytes":23120,"sha256":"937a5462252c35b5498b12df1e8bce9971321a1fbf4c5c68145af5a1f9f9b151"},"sourceFreeze":sourceClosure["sourceFreeze"]}
m.replace(phaseOldText,"phaseBindings="+repr(newPhase),1,"actual current source/closure/freeze prerequisite bindings")
pinsOld=next(n for n in ast.walk(ast.parse(m.text)) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="pins" for x in n.targets))
m.replace(ast.get_source_segment(m.text,pinsOld),"pins="+repr({"parent":sourceClosure["parentStoragePin"],"workspace":sourceClosure["storagePin"]}),1,"actual retained parent and new current460B source pin")
m.number(405,406,6,"current406 cardinalities outside embedded payloads")
m.number(5616978,5664790,1,"current source bytes")
# Forecast rows remain exactly original and UNBOUND; full separate Native preallocation retained.
def nested_literal(text,name):
 n=next(n for n in ast.walk(ast.parse(text)) if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id==name for x in n.targets));return ast.literal_eval(n.value),ast.get_source_segment(text,n)
oldPeers,oldPeerText=nested_literal(m.original,"peers");newPeers,newPeerText=nested_literal(m.text,"peers")
assert oldPeers==newPeers and oldPeerText==newPeerText
rootPeer=next(x for x in newPeers if x["agent_id"]=="agent-47d24eb4e77347f6a89ad79ed46edd17")
assert rootPeer["disk"]==2752*1024**2 and rootPeer["memory"]==2048*1024**2
assert nested_literal(m.original,"memoryKeys")==nested_literal(m.text,"memoryKeys")
assert "estimate_ram_bytes" in nested_literal(m.text,"memoryKeys")[0]
materializerPath=O/"materialize-current-core400-r18-native-controls-r1.py"
materializerOuterPath=O/"launch-materialize-current-core400-r18-controls-r1.py"
materializerInvokerPath=O/"invoke-one-original-current-core400-r18-control-materialization-r1.py"
mo.replace(str(R),str(O),1,"isolated GCP materializer directory")
mo.replace("core400-r13","core400-r18",mo.text.count("core400-r13"),"current materializer outer namespace")
mo.replace("45c5465f0ff3292ab1e3f5aaab100981d2825133",SOURCE,1,"current source")
mo.replace("5c24bf4732efb3d48120e4aefd4802a71272decce5b86e8b6b6a6a7111003b7c",sha(m.text.encode()),1,"exact unbound proposal materializer hash")
mo.number(405,406,1,"current406 outer")
mo.number(5616978,5664790,1,"current5664790 outer")
mi.replace(str(R),str(O),1,"isolated GCP invoker directory")
mi.replace("core400-r13","core400-r18",mi.text.count("core400-r13"),"current materializer invoker namespace")
expected=literal(mi.text,"expected");keys=list(expected)
assert len(keys)==6
expectedNew=copy.deepcopy(expected)
expectedNew[materializerPath.name]=(len(m.text.encode()),sha(m.text.encode()))
expectedNew[materializerOuterPath.name]=(len(mo.text.encode()),sha(mo.text.encode()))
expectedNew["root-one-current-core400-r18-control-materialization-allocation-r1.json"]=("UNBOUND_STAGE_GRANT_BYTES",STAGE)
expectedNew["root-one-research-study-core112-native-allocation-r1.json"]=("UNBOUND_NATIVE_GRANT_BYTES",NATIVE)
expectedNew["full-safe-control-public-readback-r1.json"]=("UNBOUND_PUBLIC_READBACK_BYTES","UNBOUND_PUBLIC_READBACK_SHA256")
expectedNew["exclusive-source-stage-intent-r1.json"]=("UNBOUND_MATERIALIZER_INTENT_BYTES","UNBOUND_MATERIALIZER_INTENT_SHA256")
mi.replace(ast.get_source_segment(mi.text,assignment(mi.text,"expected")),"expected="+repr(expectedNew),1,"all six original invocation prerequisite roles retained, fresh authority unbound")
mi.replace("cafc567af657ff39e40091396513341d67e7d8cf","UNBOUND_CURRENT_CORE400_R18_MATERIALIZER_PUBLIC_COMMIT",1,"new actual publication binding remains unbound")
# Original independent materialization closure; actual future receipt identities remain unbound.
ri.replace("core400-r13","core400-r18",ri.text.count("core400-r13"),"current independent reader namespaces")
ri.replace("45c5465f0ff3292ab1e3f5aaab100981d2825133",SOURCE,1,"current source")
ri.replace("a3ce0e8787c90d04ee8196110ebb32d27ef61d8422874d97c3c115b9bc975d0f","UNBOUND_ACTUAL_R18_MATERIALIZER_RECEIPT_SHA256",1,"future actual materializer receipt")
ri.replace("EXPECTED_CONTROLLER_PID=77618",'EXPECTED_CONTROLLER_PID="UNBOUND_ACTUAL_R18_MATERIALIZER_CONTROLLER_PID"',1,"future actual controller PID/PGID")
ri.replace('assert len(r["steps"])==10','assert len(r["steps"])=="UNBOUND_ACTUAL_R18_MATERIALIZER_CHILDREN"',1,"future actual child count")
ri.replace("61e1d1e14f3f59eb121c78f7e5942f93b1f4d225c36543ce176483dd6bd0cd1c",sourceClosure["sourceFreeze"]["sha256"],1,"actual new source freeze")
ri.replace("267c0b210578a8d21d256e1f792c7db534c57d3c44d72a40b33b4b27fc196f7e",sourceClosure["storagePin"]["sha256"],1,"actual current retained source pin")
ri.replace("cc2582314985927040050393a48397712a12dea8ab239eb2aefa7b46c9861274",sourceClosure["receipt"]["sha256"],1,"actual current source receipt")
ri.replace("6673418bd78510c59925f156d361877e1d28787fa364d219a84b37f8377b94c1",newPhase["sourceClosure"]["sha256"],1,"actual current source independent closure")
ri.replace("dd5763192f3ffba33dafdcad91f622231cb17b224164a83f0c3bcaf49be6e7ea","UNBOUND_BOUND_R18_NATIVE_RUNNER_SHA256",1,"future actually bound Native runner")
ri.replace("41e98ef2a79621113ee53cd771926bc9eb10e0c152ec1de05d9de2f44bb896ae","UNBOUND_BOUND_R18_NATIVE_SPEC_SHA256",1,"future actually bound Native spec")
ri.number(405,406,5,"current406 independent cardinalities")
ri.number(5616978,5664790,2,"current5664790 independent bytes")
readerPath=I/"current-core400-r18-control-independent-read-r1.py"
readerOuterPath=I/"launch-current-core400-r18-control-independent-read-r1.py"
readerInvokerPath=I/"invoke-one-original-current-core400-r18-control-read-r1.py"
oldIndependent=str(D/"control-independent-bound-r1")
ro.replace(oldIndependent,str(I),1,"isolated independent transport directory")
ro.replace("core400-r13","core400-r18",ro.text.count("core400-r13"),"current independent outer namespaces")
ro.replace("45c5465f0ff3292ab1e3f5aaab100981d2825133",SOURCE,1,"current source")
ro.replace("a3ce0e8787c90d04ee8196110ebb32d27ef61d8422874d97c3c115b9bc975d0f","UNBOUND_ACTUAL_R18_MATERIALIZER_RECEIPT_SHA256",1,"future materializer receipt SHA")
ro.replace("EXPECTED_STAGE_RECEIPT_BYTES=2273669",'EXPECTED_STAGE_RECEIPT_BYTES="UNBOUND_ACTUAL_R18_MATERIALIZER_RECEIPT_BYTES"',1,"future materializer receipt bytes")
ro.replace("1d1b4182a14ed352be030f81f79714aa0e0d38ae63e149ac9be93e183d0a4876",sha(ri.text.encode()),1,"exact unbound independent reader proposal SHA")
ro.replace('len(proof["currentNumericObservations"])==11','len(proof["currentNumericObservations"])=="UNBOUND_ACTUAL_R18_MATERIALIZER_NUMERIC_OBSERVATIONS"',1,"future exact numeric observation count")
ro.number(405,406,1,"current406 independent outer")
ro.number(5616978,5664790,1,"current5664790 independent outer")
rv.replace(oldIndependent,str(I),1,"isolated independent invoker directory")
rv.replace("core400-r13","core400-r18",rv.text.count("core400-r13"),"current independent invoker namespace")
rv.replace("CORE400_R13","CORE400_R18",rv.text.count("CORE400_R13"),"future current independent publication placeholders")
ex=literal(rv.text,"expected");assert len(ex)==5
exNew=copy.deepcopy(ex)
exNew[readerPath.name]=(len(ri.text.encode()),sha(ri.text.encode()))
exNew[readerOuterPath.name]=(len(ro.text.encode()),sha(ro.text.encode()))
exNew["root-one-research-study-core112-native-allocation-r1.json"]=("UNBOUND_NATIVE_GRANT_BYTES",NATIVE)
rv.replace(ast.get_source_segment(rv.text,assignment(rv.text,"expected")),"expected="+repr(exNew),1,"five original independent invocation roles preserved; actual Native authority unbound")
# Validate all six whole inverses and every original function/body/nonliteral AST node.
chains=[m.validate(8,("CFG","CONTROL_FILES")),mo.validate(4),mi.validate(0,("expected",)),ri.validate(2),ro.validate(4),rv.validate(0,("expected",))]
assert [describe(p) for p in protected]==protectedBefore
# Original literals outside payloads retain original full resource, process, source,
# dependency, policy, pin and custody guards; no controller or scheduler is executed.
proof={"schema":"pinkha-current-r18-original-materializer-and-independent-whole-inverses/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source":SOURCE,
"status":"UNBOUND_SOURCE_PROPOSAL_ONLY_NOT_EXECUTED","macCalls":0,"nativeCalls":0,"controllerExecutions":0,
"chains":chains,"originalFunctions":[8,4,0,2,4,0],"allOriginalFunctionBodiesByteExact":True,"allWholeForwardReverseReconstructionsExact":True,
"originalEmbeddedFiles":21,"originalCanonicalHelperCopies":4,"resultingControlFiles":25,"resultingNodes":28,
"historicalEmbedded18RowsByteExact":all(a==b for a,b in zip(oldRows,newRows) if a["name"] not in replacements),
"replacedEmbeddedRows":[{"oldName":a["name"],"newName":b["name"],"oldBytes":a["bytes"],"newBytes":b["bytes"],"oldSHA256":a["sha256"],"newSHA256":b["sha256"]} for a,b in zip(oldRows,newRows) if a!=b],
"originalUnboundGrantPlaceholderProvenance":{"source":describe(oldUnboundPath),"embeddedBytes":309,"embeddedSHA256":"0afa847fec0de7c2d04174a9b017ad23d86ffcb113c3769e69a0eb367cf9ac00","newBytes":len(newPlaceholder),"newSHA256":sha(newPlaceholder),"isAuthority":False},
"originalAllFourCanonicalHelperGuardsUnchanged":True,
"allOriginalPeerRowsByteExactAndNotCurrentAuthority":True,"rootFreshForecastBindingRequired":True,
"rootSourceAllocationMiB":[256,256],"nativeSeparatePreallocationMiB":[2560,2048],"materializerInsideRootSourceMiB":[64,256],"rootOtherSourceRemainderPlusNativeMiB":[2752,2048],
"originalOSDiskGiB":4,"originalOSRAMGiB":1.5,"originalTimingSeconds":{"stage":150,"outerWait":180,"outerAlarm":210,"independentReader":150,"independentOuterWait":180,"independentOuterAlarm":210},
"sourceBudgetAndMemoryAliasExact":True,"currentSourceInputs":406,"currentSourceBytes":5664790,"currentOriginalContracts":26,"same400Methods37Classes79Grammar":True,
"actualCurrentSourcePrerequisites":[describe(receiptPath),describe(freezePath),describe(closurePath),describe(sourceGrantPath)],
"actualSourceStepCount":43,"actualSourceNumericObservations":44,"actualSourceLocksFree":2,
"pastSourceGrant194aaConsumedNotReused":True,"pastNativeGrantA9fbConsumedNotReused":True,"futureMaterializerGrant":STAGE,"futureNativeGrant":NATIVE,
"futureStageReceiptControllerCountsAndNativeFinalHashes":"UNBOUND",
"protectedBefore":protectedBefore,"protectedAfter":[describe(p) for p in protected]}
O.mkdir();I.mkdir()
def write(p,b):
 with p.open("xb") as f:f.write(b)
 assert p.read_bytes()==b
 return describe(p)
outputs=[]
for path,d in [(materializerPath,m),(materializerOuterPath,mo),(materializerInvokerPath,mi),(readerPath,ri),(readerOuterPath,ro),(readerInvokerPath,rv)]:outputs.append(write(path,d.text.encode()))
outputs.append(write(O/"UNBOUND_NATIVE_GRANT_PLACEHOLDER_R18_R1.json",newPlaceholder))
raw=(json.dumps(proof,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode()
proofDesc=write(O/"WHOLE_ORIGINAL_MATERIALIZER_AND_READERS_INVERSE_R18_R1.json",raw)
compressed=gzip.compress(raw,mtime=0);assert gzip.decompress(compressed)==raw
compressedDesc=write(O/"WHOLE_ORIGINAL_MATERIALIZER_AND_READERS_INVERSE_R18_R1.json.gz",compressed)
outputs.extend([proofDesc,compressedDesc])
plan={"schema":"pinkha-current-r18-original-materializer-minimal-binding-plan/1","source":SOURCE,"executionAllowed":False,"stage":outputs[0],"stageOuter":outputs[1],"stageInvoker":outputs[2],"independentReader":outputs[3],"independentOuter":outputs[4],"independentInvoker":outputs[5],
"completeInverse":proofDesc,"completeInverseGzip":compressedDesc,"rootSoleBinderAndOperator":True,
"order":["Root binds actual current Native runner source prerequisites/grant and spec; current template bodies remain immutable",
"Root creates a distinct one-use materializer grant preserving full Native2560/2048 plus existing Source256/256 and current canonical/peer admission",
"Bind both materializer grant literals and CFG allocation; replace exact three embedded current runner/spec/Native-grant rows with full actual bodies and recomputed bytes/SHA/GitBlob; preserve18 old bodies and4 canonical copies",
"Bind original materializer outer script SHA/BASE; original invoker six full exact roles, actual public readback and exclusive intent; one original Root stage invocation only",
"Only actual SOURCE_PREPARED plus complete materializer receipt/controller/child closure permits exact stage receipt/PID/child/observation and bound runner/spec binding into independent reader/outer",
"Bind original independent invoker five exact roles/publication/intent; one Root independent read; require25files/28nodes,406source/26contracts, all numeric absences and2locks",
"Only then Root invokes the separately granted original Native once; these source authors authorize no Mac or Native action"],
"grantsStillUNBOUND":[STAGE,NATIVE],"futureMaterializerOutcomeStillUNBOUND":True,
"actualSourceAlreadyVerified":{"receipt":sourceClosure["receipt"],"freeze":sourceClosure["sourceFreeze"],"closure":newPhase["sourceClosure"],"pin":sourceClosure["storagePin"],"sourceGrant":describe(sourceGrantPath)},
"materializerOriginalFunctions":8,"sourceReaderOriginalFunctions":2,"bothOriginalTransportFunctions":4,
"originalStageInvokerLinefeedLiteralPreserved":True,"published400fAndF98ControlsUnchanged":True}
outputs.append(write(O/"ORIGINAL_MATERIALIZER_BINDING_PLAN_R18_R1.json",(json.dumps(plan,sort_keys=True,indent=2)+"\n").encode()))
assert [describe(p) for p in protected]==protectedBefore
receipt={"schema":"pinkha-current-r18-original-materializer-author-actual/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source":SOURCE,"status":"SOURCE_ONLY_UNBOUND_ORIGINAL_CONTROLS_READY","outputs":outputs,"operations":[len(d.ops) for d in [m,mo,mi,ri,ro,rv]],"functions":[8,4,0,2,4,0],"allInversesExact":True,"allProtectedOriginalsUnchanged":True,"macCalls":0,"nativeCalls":0,"originalControllersExecuted":False}
rp=write(O/"ACTUAL_ORIGINAL_MATERIALIZER_AUTHOR_RECEIPT_R18_R1.json",(json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
print(json.dumps({"receipt":rp,"outputs":[{k:v for k,v in x.items() if k!="gitBlob"} for x in outputs],"operations":receipt["operations"],"functions":receipt["functions"],"status":receipt["status"]}))
