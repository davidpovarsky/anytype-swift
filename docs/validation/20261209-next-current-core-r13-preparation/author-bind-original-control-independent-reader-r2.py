import ast,datetime,hashlib,json,pathlib,resource,stat
resource.setrlimit(resource.RLIMIT_AS,(128*1024**2,128*1024**2))
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
D=B/"native-capacity-evidence-r3/current-core-original-native-successor-r1"
T=D/"control-independent-template-r1";W=D/"control-independent-bound-r1"
R=B/"root-current-core400-native-bound-r1"
SOURCE="45c5465f0ff3292ab1e3f5aaab100981d2825133"
def h(b):return hashlib.sha256(b).hexdigest()
def binding(p):
 b=p.read_bytes();s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink()
 return {"path":str(p),"bytes":len(b),"sha256":h(b),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def checked(p,size,sha):
 b=p.read_bytes();assert len(b)==size and h(b)==sha,(str(p),len(b),h(b));return b
def functions(s):return [(n.name,ast.get_source_segment(s,n),ast.dump(n,include_attributes=False)) for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
class Data(ast.NodeTransformer):
 def visit_Constant(self,n):return ast.copy_location(ast.Constant(value="CONSTANT_DATA"),n)
def shape(s):return ast.dump(Data().visit(ast.parse(s)),include_attributes=False)
def change(old,changes):
 s=old;ops=[]
 for a,b in changes:
  assert a in s and a!=b
  count=s.count(a);s=s.replace(a,b);ops.append({"old":a,"new":b,"count":count})
 inv=s
 for op in reversed(ops):
  assert inv.count(op["new"])==op["count"],op
  inv=inv.replace(op["new"],op["old"])
 assert inv==old and functions(s)==functions(old) and shape(s)==shape(old)
 return s,ops
def getliteral(s,name):
 for n in ast.parse(s).body:
  if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets):return ast.literal_eval(n.value)
 raise AssertionError(name)
readerName="current-core400-r13-control-independent-read-r1.py"
outerName="launch-current-core400-r13-control-independent-read-r1.py"
invokerName="invoke-one-original-current-core400-r13-control-read-r1.py"
nativeGrantName="root-one-research-study-core112-native-allocation-r1.json"
paths=[T/readerName,T/outerName,T/invokerName,T/"WHOLE_ORIGINAL_CONTROL_READER_TEMPLATE_INVERSE_R1.json",R/"materializer/native-control-materialization-r1-transport.json",R/"materializer/native-control-materialization-r1-stdout.bin",R/"materializer/native-control-materialization-r1-stderr.bin",R/"native/run-current-core400-r13-mac1-cold-r1.py",R/"native/native-spec-current-core400-r13-cold-r1.json",R/"materializer"/nativeGrantName,R/"materializer/root-one-current-core400-r13-control-materialization-allocation-r1.json"]
before=[binding(p) for p in paths]
readerOld=checked(T/readerName,12058,"69c20d19f545606ac2637161418be140352ec28d4cf81e60ea1af017c8a39ef8").decode()
outerOld=checked(T/outerName,7160,"b0ebd62215cfa9b2a233e3f10502eaebca8f8f711d09ad001794ed6fccb215bb").decode()
invokerOld=checked(T/invokerName,2439,"f21adc32a1308e80efd961fbc88fb5ee0a77c672e83d24336b0224645c6bfab2").decode()
transport=json.loads(checked(R/"materializer/native-control-materialization-r1-transport.json",2497,"992d7e9a334ff53afe42272dde27ab9f7c8ad298b61c173515fa6a18fbd2d53d"))
for key in ["stdout","stderr"]:
 item=transport[key];checked(pathlib.Path(item["path"]),item["bytes"],item["sha256"])
summary=transport["remoteSummary"]
assert transport["exitCode"]==0 and transport["state"]=="closed" and transport["transportClosure"]["verified"] and transport["transportClosure"]["reaped"]
assert transport["transportClosure"]["pidState"]==transport["transportClosure"]["groupState"]=="ESRCH"
assert transport["source"]==SOURCE and summary["sourcePrepared"] and summary["status"]=="SOURCE_PREPARED" and summary["allOwnedChildrenClosed"]
assert not summary["nativeDispatched"] and not summary["cacheReadOrMutation"] and not summary["error"]
assert summary["receiptPath"]=="/Users/m1/builds/pinkha-next-255b921a/current-core400-r13-preclaim-r1/native-cold-control-materialization-r1.json"
assert summary["receiptBytes"]==2273669 and summary["receiptSHA256"]=="a3ce0e8787c90d04ee8196110ebb32d27ef61d8422874d97c3c115b9bc975d0f"
assert summary["controllerPID"]==summary["controllerPGID"]==77618 and summary["children"]==10
assert summary["stagedControlFiles"]==25 and summary["stagedControlBytes"]==1147657 and summary["sourceCount"]==405 and summary["sourceBytes"]==5616978
assert json.loads((R/"materializer/native-control-materialization-r1-stdout.bin").read_bytes())==summary
runner=checked(R/"native/run-current-core400-r13-mac1-cold-r1.py",159861,"dd5763192f3ffba33dafdcad91f622231cb17b224164a83f0c3bcaf49be6e7ea")
spec=checked(R/"native/native-spec-current-core400-r13-cold-r1.json",230520,"41e98ef2a79621113ee53cd771926bc9eb10e0c152ec1de05d9de2f44bb896ae")
nativeGrant=checked(R/"materializer"/nativeGrantName,5486,"a9fb10bd46be0b48526596e47077f810844d1f23aa7be7262cc799949eb99821")
stageGrant=json.loads(checked(R/"materializer/root-one-current-core400-r13-control-materialization-allocation-r1.json",6534,"1df8af750c07085dddc5bcc5155386d523ffa8d86a446cfd8591d945de49ed0d"))
assert stageGrant["nativeRunner"]["sha256"]==h(runner) and stageGrant["nativeSpec"]["sha256"]==h(spec) and stageGrant["nativeGrant"]["sha256"]==h(nativeGrant)
ng=json.loads(nativeGrant);assert ng["operator"]=="agent-47d24eb4e77347f6a89ad79ed46edd17" and ng["source"]==SOURCE and ng["oneUse"] and ng["executionAllowed"]
actual={"materializationReceiptSHA256":summary["receiptSHA256"],"materializationReceiptBytes":summary["receiptBytes"],"controllerPID":77618,"controllerPGID":77618,"children":10,"numericObservations":11,"finalBoundRunner":binding(R/"native/run-current-core400-r13-mac1-cold-r1.py"),"finalBoundSpec":binding(R/"native/native-spec-current-core400-r13-cold-r1.json"),"originalRootNativeGrantCopiedUnchanged":binding(R/"materializer"/nativeGrantName),"materializationTransport":binding(R/"materializer/native-control-materialization-r1-transport.json"),"fullMacReceiptNotYetCopied":"Original independent reader will copy and verify complete2,273,669bytes; Root actual transport binds its SHA; no claim of author Mac observation.","stageKnownSourceOnlyResult":summary}
reader,ops1=change(readerOld,[
 ("UNBOUND_CURRENT_CORE400_R13_CONTROL_MATERIALIZATION_RECEIPT_SHA256",summary["receiptSHA256"]),
 ('EXPECTED_CONTROLLER_PID="UNBOUND_CURRENT_CORE400_R13_CONTROL_MATERIALIZATION_CONTROLLER_PID"',"EXPECTED_CONTROLLER_PID=77618"),
 ('assert len(r["steps"])=="UNBOUND_CURRENT_CORE400_R13_CONTROL_MATERIALIZATION_CHILDREN"','assert len(r["steps"])==10'),
 ("UNBOUND_CURRENT_CORE400_R13_ROOT_BOUND_NATIVE_RUNNER_SHA256",h(runner)),
 ("UNBOUND_CURRENT_CORE400_R13_ROOT_BOUND_NATIVE_SPEC_SHA256",h(spec))])
outer,ops2=change(outerOld,[
 (str(T),str(W)),
 ("UNBOUND_CURRENT_CORE400_R13_CONTROL_MATERIALIZATION_RECEIPT_SHA256",summary["receiptSHA256"]),
 ('EXPECTED_STAGE_RECEIPT_BYTES="UNBOUND_CURRENT_CORE400_R13_CONTROL_MATERIALIZATION_RECEIPT_BYTES"',"EXPECTED_STAGE_RECEIPT_BYTES=2273669"),
 ("69c20d19f545606ac2637161418be140352ec28d4cf81e60ea1af017c8a39ef8",h(reader.encode())),
 ('len(proof["currentNumericObservations"])=="UNBOUND_CURRENT_CORE400_R13_CONTROL_MATERIALIZATION_OBSERVATIONS"','len(proof["currentNumericObservations"])==11')])
oldExpected=getliteral(invokerOld,"expected");newExpected=dict(oldExpected)
newExpected[readerName]=(len(reader.encode()),h(reader.encode()))
newExpected[outerName]=(len(outer.encode()),h(outer.encode()))
newExpected[nativeGrantName]=(5486,h(nativeGrant))
invoker,ops3=change(invokerOld,[(str(T),str(W)),("expected="+repr(oldExpected),"expected="+repr(newExpected))])
assert "UNBOUND" not in reader.replace('"UNBOUND"',"").replace("'UNBOUND'","") and "UNBOUND" not in outer.replace('"UNBOUND"',"").replace("'UNBOUND'","")
assert len(functions(reader))==2 and len(functions(outer))==4 and not functions(invoker)
assert "OUT.stat().st_size<=4*1024**2 and ERR.stat().st_size<=1024**2" in outer
assert "signal.alarm(150)" in reader and "signal.alarm(210)" in outer and "p.wait(timeout=180)" in outer
encodedReceiptBytes=4*((summary["receiptBytes"]+2)//3)
assert encodedReceiptBytes<4*1024**2
actual["base64ReceiptBytes"]=encodedReceiptBytes
actual["originalStdoutCapBytes"]=4*1024**2
actual["remainingBytesForActualJSONProofAndEnvelope"]=4*1024**2-encodedReceiptBytes
actual["actualReaderOutputCapStillEnforced"]=True
assert not W.exists();W.mkdir()
def put(name,b):
 p=W/name
 with p.open("xb") as f:f.write(b)
 return binding(p)
files=[put(readerName,reader.encode()),put(outerName,outer.encode()),put(invokerName,invoker.encode()),put(nativeGrantName,nativeGrant)]
after=[binding(p) for p in paths];assert before==after
proof={"schema":"pinkha-current-core400-original-control-reader-actual-data-binding-inverse/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source":SOURCE,"actualBindings":actual,"chains":[],"protectedInputsBefore":before,"protectedInputsAfter":after,"allProtectedInputsExact":True,"authorMacCalls":0,"authorNativeRuns":0,"RootOnlyOperator":ng["operator"],"readerExecuted":False,"remainingInvokerBindings":["public readback bytes/SHA","exclusive intent bytes/SHA","reviewed public commit"],"noGrantCreatedOrModified":True}
for name,old,new,ops in [(readerName,readerOld,reader,ops1),(outerName,outerOld,outer,ops2),(invokerName,invokerOld,invoker,ops3)]:
 proof["chains"].append({"template":binding(T/name),"bound":binding(W/name),"operations":ops,"wholeForwardInverseExact":True,"allFunctionsByteAndASTExact":True,"nonliteralASTExact":True,"functions":[x[0] for x in functions(new)]})
proofRow=put("WHOLE_ORIGINAL_CONTROL_READER_ACTUAL_BINDING_INVERSE_R1.json",(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode());files.append(proofRow)
receipt={"schema":"pinkha-current-core400-original-control-reader-actual-binding-author-receipt/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"ACTUAL_READER_AND_OUTER_BOUND_NOT_EXECUTED; INVOKER_PUBLICATION_INTENT_UNBOUND","author":binding(pathlib.Path(__file__)),"outputs":files,"operationCounts":[len(ops1),len(ops2),len(ops3)],"functionCounts":[2,4,0],"protectedInputs":len(paths),"actualBindings":actual,"MacCalls":0,"NativeRuns":0}
files.append(put("ACTUAL_ORIGINAL_CONTROL_READER_BINDING_AUTHOR_RECEIPT_R1.json",(json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode()))
for row in files:assert binding(pathlib.Path(row["path"]))==row
readback={"schema":"pinkha-current-core400-original-control-reader-bound-complete-source-readback/1","files":files,"allWholeBodiesReadAndHashChecked":True,"fileCount":len(files),"bytes":sum(x["bytes"] for x in files),"MacCalls":0,"NativeRuns":0,"originalControllersExecuted":0,"remainingPublicationIntentBindings":True}
readRow=put("COMPLETE_ORIGINAL_CONTROL_READER_BOUND_READBACK_R1.json",(json.dumps(readback,sort_keys=True,indent=2)+"\n").encode())
print(json.dumps({"status":receipt["status"],"outputs":files+[readRow],"operationCounts":receipt["operationCounts"],"functionCounts":[2,4,0],"base64ReceiptBytes":encodedReceiptBytes,"remainingOriginalStdoutCapBytes":4*1024**2-encodedReceiptBytes,"MacCalls":0,"NativeRuns":0}))
