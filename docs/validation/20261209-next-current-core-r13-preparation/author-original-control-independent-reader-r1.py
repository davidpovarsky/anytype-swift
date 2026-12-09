import ast,copy,datetime,hashlib,json,pathlib,resource,stat
resource.setrlimit(resource.RLIMIT_AS,(128*1024**2,128*1024**2))
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
D=B/"native-capacity-evidence-r3/current-core-original-native-successor-r1"
R=B/"pdf-shared-documents-core18-native-preparation-r1/control-materialization-bound-r1/independent-r1"
O=D/"native-control-materialization-proposal-r1"
T=D/"control-independent-template-r1"
SOURCE="45c5465f0ff3292ab1e3f5aaab100981d2825133"
ORIGINALS={
 "shared-documents-core18-control-independent-read-r1.py":(11987,"cb397441c541d406bea18ea677e0c73bb8153a39390e9466b6a75e13c0039d2f"),
 "launch-shared-documents-core18-control-independent-read-r1.py":(7045,"9a2d67a695cc31a763b51dfcec3299cdc40311539d32e6c46c2b8bcf847530bf"),
 "invoke-one-original-shared-documents-core18-control-read-r1.py":(2288,"244023b30c347416f59eea7331ad16db66d0f3af12f08648f9c5e3dfb3837856")}
def digest(b):return hashlib.sha256(b).hexdigest()
def binding(p):
 b=p.read_bytes();st=p.lstat()
 assert stat.S_ISREG(st.st_mode) and not p.is_symlink()
 return {"path":str(p),"bytes":len(b),"sha256":digest(b),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def checked(p,size,sha):
 b=p.read_bytes();assert len(b)==size and digest(b)==sha,(str(p),len(b),digest(b));return b
def functions(s):
 tree=ast.parse(s)
 return [(n.name,ast.get_source_segment(s,n),ast.dump(n,include_attributes=False)) for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
class ConstantsOnly(ast.NodeTransformer):
 def visit_Constant(self,node):return ast.copy_location(ast.Constant(value="CONSTANT_DATA"),node)
def structure(s):return ast.dump(ConstantsOnly().visit(ast.parse(s)),include_attributes=False)
def transform(old,changes):
 s=old;ops=[]
 for before,after in changes:
  assert before!=after and before in s,("missing data literal",before)
  count=s.count(before);s=s.replace(before,after)
  ops.append({"old":before,"new":after,"count":count})
 inv=s
 for op in reversed(ops):
  assert inv.count(op["new"])==op["count"],("inverse ambiguity",op)
  inv=inv.replace(op["new"],op["old"])
 assert inv==old
 assert functions(s)==functions(old),"Original function body changed"
 assert structure(s)==structure(old),"Non-literal original AST changed"
 return s,ops
def assignment_value(s,name):
 for n in ast.parse(s).body:
  if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets):
   if isinstance(n.value,ast.Call):return json.loads(ast.literal_eval(n.value.args[0]))
   return ast.literal_eval(n.value)
 raise AssertionError(name)
protected=[R/name for name in ORIGINALS]+[
 O/"materializer/materialize-current-core400-r13-native-controls-r1.py",
 O/"native/run-current-core400-r13-mac1-cold-r1.py",
 O/"native/native-spec-current-core400-r13-cold-r1.json",
 O/"CURRENT_NATIVE_MATERIALIZATION_INPUTS_R1.json",
 D/"source-terminal-bound-r1/source-full-package-freeze-core400-r13-r1.json",
 D/"source-terminal-bound-r1/source-independent-closure-core400-r13-r1.json",
 B/"root-current-core400-source-bound-r1/native-source-freeze-r1.json",
 D/"original-control-reader-fresh-authority-r1.private.json"]
before=[binding(p) for p in protected]
original={n:checked(R/n,*a).decode() for n,a in ORIGINALS.items()}
freeze=json.loads(checked(B/"root-current-core400-source-bound-r1/native-source-freeze-r1.json",272169,"61e1d1e14f3f59eb121c78f7e5942f93b1f4d225c36543ce176483dd6bd0cd1c"))
phase=json.loads(checked(D/"source-terminal-bound-r1/source-full-package-freeze-core400-r13-r1.json",3016963,"cc2582314985927040050393a48397712a12dea8ab239eb2aefa7b46c9861274"))
closure=json.loads(checked(D/"source-terminal-bound-r1/source-independent-closure-core400-r13-r1.json",23120,"6673418bd78510c59925f156d361877e1d28787fa364d219a84b37f8377b94c1"))
assert freeze["source"]==phase["source"]==closure["source"]==SOURCE
assert freeze["sourceCount"]==len(freeze["sourceManifest"])==len(freeze["sourceGitBindings"])==405
assert freeze["sourceBytes"]==5616978 and freeze["originalContractsCount"]==len(freeze["originalContracts"])==26
assert closure["storagePin"]["bytes"]==460 and closure["storagePin"]["sha256"]=="267c0b210578a8d21d256e1f792c7db534c57d3c44d72a40b33b4b27fc196f7e"
assert closure["allCurrentNumericObservationsAbsent"] and closure["historicalAllSelectedChildrenClosed"]
readerName="current-core400-r13-control-independent-read-r1.py"
outerName="launch-current-core400-r13-control-independent-read-r1.py"
invokerName="invoke-one-original-current-core400-r13-control-read-r1.py"
stageSHA="UNBOUND_CURRENT_CORE400_R13_CONTROL_MATERIALIZATION_RECEIPT_SHA256"
stageBytes="UNBOUND_CURRENT_CORE400_R13_CONTROL_MATERIALIZATION_RECEIPT_BYTES"
pid="UNBOUND_CURRENT_CORE400_R13_CONTROL_MATERIALIZATION_CONTROLLER_PID"
children="UNBOUND_CURRENT_CORE400_R13_CONTROL_MATERIALIZATION_CHILDREN"
observations="UNBOUND_CURRENT_CORE400_R13_CONTROL_MATERIALIZATION_OBSERVATIONS"
runnerSHA="UNBOUND_CURRENT_CORE400_R13_ROOT_BOUND_NATIVE_RUNNER_SHA256"
specSHA="UNBOUND_CURRENT_CORE400_R13_ROOT_BOUND_NATIVE_SPEC_SHA256"
readerChanges=[
 ("8785e4f88318648bd8378b4d835a091786a669f3c29579b79287b64d6e2a0a55",stageSHA),
 ("EXPECTED_CONTROLLER_PID=57150","EXPECTED_CONTROLLER_PID="+json.dumps(pid)),
 ('pre=root/"shared-documents-core18-preclaim";work=root/"shared-documents-core18"','pre=root/"current-core400-r13-preclaim-r1";work=root/"current-core400-r13"'),
 ("9585573de71ff804c0f8ac39e442761c23e2340a",SOURCE),
 ('assert len(r["steps"])==10','assert len(r["steps"])=='+json.dumps(children)),
 ("154fd9a84de677309322033456bba864800d8845265dd754c132067fbf99655a","61e1d1e14f3f59eb121c78f7e5942f93b1f4d225c36543ce176483dd6bd0cd1c"),
 ('f["sourceCount"]==302','f["sourceCount"]==405'),
 ('==302 and r["sourceCount"]==302','==405 and r["sourceCount"]==405'),
 ("3670768","5616978"),
 ('f["originalContractsCount"]==6','f["originalContractsCount"]==26'),
 ('r["originalContractsCount"]==6','r["originalContractsCount"]==26'),
 ('"sourceCount":302','"sourceCount":405'),
 ('"originalContractsCount":6','"originalContractsCount":26'),
 ("pinStat.st_size==463","pinStat.st_size==460"),
 ("080567c02e7b667e38f06f1246e9ada6f3277dd7725ab5c79388f978f3271c09","267c0b210578a8d21d256e1f792c7db534c57d3c44d72a40b33b4b27fc196f7e"),
 ("1221293779665760","1221310996515406"),
 ('destination=root/"shared-documents-core18-native"','destination=root/"current-core400-r13-native"'),
 ("shared-documents-core18-cold-r1-control-inputs","research-study-core112-cold-r1-control-inputs"),
 ("root-one-shared-documents-core18-native-allocation-r1.json","root-one-research-study-core112-native-allocation-r1.json"),
 ("native-spec-shared-documents-core18-cold-r1.json","native-spec-current-core400-r13-cold-r1.json"),
 ("run-shared-documents-core18-mac1-cold-r1.py","run-current-core400-r13-mac1-cold-r1.py"),
 ("b049cc0a87117bf6297cf08b5ac0a5f503b6e13c13da58b8c6fa8e40b2f1603e",runnerSHA),
 ("82bf0c3e908d1246a5bc966b2c3a8cf56dbf7aa1f00854ad62cc793d1b5d273c",specSHA),
 ("0e4edc6f423dddd845fa5a71867ee671925542472d52ae5f1fe7ee4cd3d66da8","cc2582314985927040050393a48397712a12dea8ab239eb2aefa7b46c9861274"),
 ("cc99a84bd537b4174946e6717596ebc500bb305785b4dc1159f587beeb1b13ed","6673418bd78510c59925f156d361877e1d28787fa364d219a84b37f8377b94c1"),
 (".shared-documents-core18-source-stage.lock",".research-study-core112-source-stage.lock"),
 ("pinkha-shared-documents-core18-control-stage-independent-closure/1","pinkha-current-core400-r13-control-stage-independent-closure/1"),
 ('"sourceInputs":302','"sourceInputs":405'),
 ('"originalContracts":6','"originalContracts":26'),
 ("historicalAll10ChildrenClosed","historicalAllSelectedChildrenClosed")]
reader,readerOps=transform(original["shared-documents-core18-control-independent-read-r1.py"],readerChanges)
expectedNames=assignment_value(reader,"expectedNames")
materializer=(O/"materializer/materialize-current-core400-r13-native-controls-r1.py").read_text()
controls=assignment_value(materializer,"CONTROL_FILES")
canonical={"canonical-phase-accounting-r2.py","canonical-phase-proof-inputs/legacy-native03-current-closure.json","canonical-phase-proof-inputs/legacy-primary.json","canonical-phase-proof-inputs/root-cold-r4-receipt.json"}
assert expectedNames=={x["name"] for x in controls}|canonical and len(expectedNames)==25
outerChanges=[
 (str(R),str(T)),
 ("shared-documents-core18-control-independent","current-core400-r13-control-independent"),
 ("8785e4f88318648bd8378b4d835a091786a669f3c29579b79287b64d6e2a0a55",stageSHA),
 ("EXPECTED_STAGE_RECEIPT_BYTES=2161331","EXPECTED_STAGE_RECEIPT_BYTES="+json.dumps(stageBytes)),
 ("cb397441c541d406bea18ea677e0c73bb8153a39390e9466b6a75e13c0039d2f",digest(reader.encode())),
 ("pinkha-shared-documents-core18-control-stage-independent","pinkha-current-core400-r13-control-stage-independent"),
 ("9585573de71ff804c0f8ac39e442761c23e2340a",SOURCE),
 ('proof["sourceInputs"]==302','proof["sourceInputs"]==405'),
 ("3670768","5616978"),
 ('proof["originalContracts"]==6','proof["originalContracts"]==26'),
 ("historicalAll10ChildrenClosed","historicalAllSelectedChildrenClosed"),
 ('len(proof["currentNumericObservations"])==11','len(proof["currentNumericObservations"])=='+json.dumps(observations))]
outer,outerOps=transform(original["launch-shared-documents-core18-control-independent-read-r1.py"],outerChanges)
oldInvoker=original["invoke-one-original-shared-documents-core18-control-read-r1.py"]
oldExpected=assignment_value(oldInvoker,"expected")
newExpected={
 readerName:(len(reader.encode()),digest(reader.encode())),
 outerName:(len(outer.encode()),digest(outer.encode())),
 "root-one-research-study-core112-native-allocation-r1.json":("UNBOUND_CURRENT_CORE400_R13_ROOT_NATIVE_AUTHORIZATION_BYTES","UNBOUND_CURRENT_CORE400_R13_ROOT_NATIVE_AUTHORIZATION_SHA256"),
 "full-public-readback-r1.json":("UNBOUND_CURRENT_CORE400_R13_CONTROL_READER_PUBLIC_READBACK_BYTES","UNBOUND_CURRENT_CORE400_R13_CONTROL_READER_PUBLIC_READBACK_SHA256"),
 "exclusive-control-read-intent-r1.json":("UNBOUND_CURRENT_CORE400_R13_CONTROL_READER_INTENT_BYTES","UNBOUND_CURRENT_CORE400_R13_CONTROL_READER_INTENT_SHA256")}
renamedOldExpected={k.replace("shared-documents-core18-control-independent","current-core400-r13-control-independent").replace("root-one-shared-documents-core18-native-allocation-r1.json","root-one-research-study-core112-native-allocation-r1.json"):v for k,v in oldExpected.items()}
invokerChanges=[
 (str(R),str(T)),
 ("shared-documents-core18-control-independent","current-core400-r13-control-independent"),
 ("root-one-shared-documents-core18-native-allocation-r1.json","root-one-research-study-core112-native-allocation-r1.json"),
 ("pinkha-shared-documents-core18-one-authorized-control-read-invocation/1","pinkha-current-core400-r13-one-authorized-control-read-invocation/1"),
 ("9753954200b77bdade7ca17f30eb69994751c60d","UNBOUND_CURRENT_CORE400_R13_CONTROL_READER_PUBLIC_COMMIT"),
 ("expected="+repr(renamedOldExpected),"expected="+repr(newExpected))]
invoker,invokerOps=transform(oldInvoker,invokerChanges)
assert len(functions(reader))==2 and len(functions(outer))==4 and len(functions(invoker))==0
assert "signal.alarm(150)" in reader and "signal.alarm(210)" in outer and "p.wait(timeout=180)" in outer
assert "OUT.stat().st_size<=4*1024**2 and ERR.stat().st_size<=1024**2" in outer
assert '"diskBytes":67108864,"memoryBytes":268435456' in reader
assert "'sourceBudget':{'diskMiB':64,'ramMiB':256}" in invoker
assert 'base64.b64decode(value["sourceReceiptBase64"],validate=True)' in outer
assert "sourceReceiptBase64" in reader and "root-one-research-study-core112-native-allocation-r1.json" in invoker
assert not T.exists()
T.mkdir()
def put(name,b):
 p=T/name
 with p.open("xb") as f:f.write(b)
 return binding(p)
files=[]
for name,s in [(readerName,reader),(outerName,outer),(invokerName,invoker)]:files.append(put(name,s.encode()))
after=[binding(p) for p in protected]
assert before==after
chains=[]
for oldName,newName,new,ops in [
 ("shared-documents-core18-control-independent-read-r1.py",readerName,reader,readerOps),
 ("launch-shared-documents-core18-control-independent-read-r1.py",outerName,outer,outerOps),
 ("invoke-one-original-shared-documents-core18-control-read-r1.py",invokerName,invoker,invokerOps)]:
 chains.append({"original":binding(R/oldName),"successor":binding(T/newName),"operations":ops,"wholeForwardInverseExact":True,"constantDataOnlyAST":True,"allFunctionBodiesExact":True,"functionNames":[x[0] for x in functions(new)],"functionCount":len(functions(new))})
proof={"schema":"pinkha-current-core400-original-control-independent-reader-whole-inverse/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source":SOURCE,"chains":chains,"protectedInputsBefore":before,"protectedInputsAfter":after,"allProtectedInputsExact":True,"actualControllersExecuted":0,"MacCalls":0,"NativeRuns":0}
proofRow=put("WHOLE_ORIGINAL_CONTROL_READER_TEMPLATE_INVERSE_R1.json",(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode());files.append(proofRow)
plan={"schema":"pinkha-current-core400-original-control-independent-reader-plan/1","source":SOURCE,"state":"SOURCE_TEMPLATE_UNBOUND_NOT_EXECUTED","originalProvenance":{n:binding(R/n) for n in ORIGINALS},"sourceFiles":405,"sourceBytes":5616978,"contracts":26,"stagedControlFiles":25,"stagedNodesIncludingRoot":28,"all25ControlNamesMatchOriginalMaterializer":True,"functions":[2,4,0],"limits":{"remoteAlarmSeconds":150,"outerWaitSeconds":180,"outerAlarmSeconds":210,"RootTransportTimeoutSeconds":240,"stdoutBytes":4*1024**2,"stderrBytes":1024**2,"sourceDiskBytes":67108864,"sourceRAMBytes":268435456},"actualBindingRequired":{"materializationReceiptSHA256":stageSHA,"materializationReceiptBytes":stageBytes,"materializationControllerPIDAndPGID":pid,"materializationChildren":children,"materializationNumericObservations":observations,"finalRootBoundNativeRunnerSHA256":runnerSHA,"finalRootBoundNativeSpecSHA256":specSHA,"invokerAuthorizationPublicationIntent":newExpected,"publicCommit":"UNBOUND_CURRENT_CORE400_R13_CONTROL_READER_PUBLIC_COMMIT"},"historicalOriginalChildCount":10,"historicalChildCountIsNotCurrentMeasurement":True,"originalOriginalSourceAssertionsPreserved":True,"exactCurrentSourcePhaseSHA256":"cc2582314985927040050393a48397712a12dea8ab239eb2aefa7b46c9861274","exactCurrentSourceClosureSHA256":"6673418bd78510c59925f156d361877e1d28787fa364d219a84b37f8377b94c1","exactCurrentSourceFreezeSHA256":"61e1d1e14f3f59eb121c78f7e5942f93b1f4d225c36543ce176483dd6bd0cd1c","originalWholeReceiptCopyRequired":True,"originalOutputCapsUnchanged":True,"currentActualReceiptSizeMustFitOriginalOutputCap":True,"RootOnlyBinderAndOperator":"agent-47d24eb4e77347f6a89ad79ed46edd17","authorAgent":"agent-0db136745c644c7385a477fb533ca4a9","MacCalls":0,"Native":"NOT_RUN","noGrantCreatedOrModified":True,"outputs":files}
planRow=put("ORIGINAL_CONTROL_INDEPENDENT_READER_PLAN_R1.json",(json.dumps(plan,sort_keys=True,indent=2)+"\n").encode());files.append(planRow)
receipt={"schema":"pinkha-current-core400-original-control-reader-source-author-receipt/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"SOURCE_TEMPLATE_PREPARED_UNBOUND","author":binding(pathlib.Path(__file__)),"outputs":files,"wholeInverseChains":3,"operationCounts":[len(x) for x in [readerOps,outerOps,invokerOps]],"functionCounts":[2,4,0],"protectedInputCount":len(protected),"protectedInputsExact":True,"MacCalls":0,"NativeRuns":0,"originalControllersExecuted":0,"originalLimitsUnchanged":True}
receiptRow=put("ACTUAL_ORIGINAL_CONTROL_READER_AUTHOR_RECEIPT_R1.json",(json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode());files.append(receiptRow)
readback=[]
for row in files:
 actual=binding(pathlib.Path(row["path"]));assert actual==row;readback.append(actual)
read={"schema":"pinkha-current-core400-original-control-reader-complete-source-readback/1","files":readback,"allWholeBodiesReadAndHashChecked":True,"fileCount":len(readback),"bytes":sum(x["bytes"] for x in readback),"MacCalls":0,"NativeRuns":0,"state":"UNBOUND"}
readRow=put("COMPLETE_ORIGINAL_CONTROL_READER_SOURCE_READBACK_R1.json",(json.dumps(read,sort_keys=True,indent=2)+"\n").encode())
print(json.dumps({"status":receipt["status"],"outputs":files+[readRow],"operationCounts":receipt["operationCounts"],"functionCounts":[2,4,0],"protectedInputCount":len(protected),"MacCalls":0,"NativeRuns":0}))
