#!/usr/bin/env python3
"""Independent GCP source control for exact original receipt writer and R3 decoder.
Only extracted original put/save and the already checked original source-control
context execute. No whole Native controller/supervisor/module, Mac or SSH.
"""
import ast,copy,datetime,hashlib,json,os,pathlib,resource,signal,sys
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
E=B/"engine-root-supervisor-anonymous-buffer-source-peer-r1"
R=B/"root-supervisor-receipt-allocation-source-r3"
O=B/"engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r1/baseline/run_original_revision_bookmarks.py"
C=R/"receipt-producer-r1/run_original_revision_bookmarks.receipt-compact.py"
P=R/"receipt-producer-r1/complete-original-receipt-only-compaction-source-proof-r1.json"
H=E/"control-original-anonymous-buffer-guards-r1.py"
MIB=1024**2
resource.setrlimit(resource.RLIMIT_AS,(256*MIB,256*MIB));signal.alarm(25)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def info(path,raw=None):
 raw=path.read_bytes() if raw is None else raw
 return {"path":str(path),"bytes":len(raw),"sha256":sha(raw)}
def funcs(text):
 lines=text.splitlines(keepends=True)
 return {n.name:"".join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
original=O.read_bytes();candidate=C.read_bytes();proof_raw=P.read_bytes();harness=H.read_bytes()
assert sha(original)=="408fd37dbf8e386e66a2bf0e73c67c94684d7b2d75164c293eca963b70ff3781"
assert sha(candidate)=="576616651edccdabb93a1ef46a4b9aa22195e40d9932bed9f21221675127b23d"
assert sha(proof_raw)=="f08bdf1a52b24ab812dea61c879cd162ed4459d7eab43d88e3bb73aae9c5fb23"
assert sha(harness)=="ec73108acbede206266c3a8a2ab7ddef87e87579b4798aab093fabb5fbfd74e1"
sourceproof=json.loads(proof_raw)
text=original.decode();operations=[]
for old,new in sourceproof["sourceOperations"]:
 assert text.count(old)==1
 index=text.index(old);before=sha(text.encode())
 text=text[:index]+new+text[index+len(old):]
 operations.append({"old":old,"new":new,"index":index,"beforeSHA256":before,"afterSHA256":sha(text.encode())})
assert text.encode()==candidate
for op in reversed(operations):
 assert sha(text.encode())==op["afterSHA256"] and text[op["index"]:op["index"]+len(op["new"])]==op["new"]
 text=text[:op["index"]]+op["old"]+text[op["index"]+len(op["new"]):]
 assert sha(text.encode())==op["beforeSHA256"]
assert text.encode()==original
of=funcs(original.decode());cf=funcs(candidate.decode())
assert set(of)==set(cf) and len(of)==36
assert [k for k in of if of[k]!=cf[k]]==["put","save"]
def putcalls(body):
 return [ast.get_source_segment(body,n) for n in ast.walk(ast.parse(body))
  if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="put"]
oldcalls=putcalls(original.decode());newcalls=putcalls(candidate.decode())
assert len(oldcalls)==len(newcalls)==11
assert [(a,b) for a,b in zip(oldcalls,newcalls) if a!=b]==[
 ('put(phase / "receipt.json", r)','put(phase / "receipt.json", r, compact=True)')]
assert sum("compact=True" in call for call in newcalls)==1
# Load only original source-control definitions, never its __main__ run section.
prefix=harness.decode().split("if len(sys.argv)==3",1)[0]
ns={"__file__":str(H),"__name__":"source_control_definitions_only"}
exec(compile(prefix,str(H)+":definitions-only","exec"),ns)
native=ns["checked"](ns["NATIVE"]);lease=ns["checked"](ns["LEASE"])
value=json.loads(native)
assert ns["digest_object"](value)=="49beec42a8892eea7b3833b8a15de788ce32331b8b7c5681775de7ad2738b689"
F=E/"producer-combination-fixtures"
F.mkdir(mode=0o700)
writer_outputs=[]
for name,fns,use_save in [("original-default",of,True),("candidate-default",cf,False),("candidate-save-compact",cf,True)]:
 phase=F/name;phase.mkdir(mode=0o700)
 w={"P":pathlib.Path,"os":os,"json":json,"phase":phase,"r":value}
 exec(compile(fns["put"]+"\n"+fns["save"],str(O if fns is of else C)+":put-save","exec"),w)
 if use_save:w["save"]()
 else:w["put"](phase/"receipt.json",value)
 raw=(phase/"receipt.json").read_bytes()
 assert json.loads(raw)==value
 writer_outputs.append(info(phase/"receipt.json",raw))
assert (F/"original-default/receipt.json").read_bytes()==native
assert (F/"candidate-default/receipt.json").read_bytes()==native
compact=(F/"candidate-save-compact/receipt.json").read_bytes()
assert len(compact)==2461327 and sha(compact)=="f0a1f343085250065581f863b1b3f126a93eff0630ecfdb19808f981c3992ea4"
assert compact.endswith(b"\n")
combined=[]
for path in (ns["ORIGINAL"],ns["DERIVATIVE"]):
 context,_=ns["context"](path,{str(ns["PHASE"]/"receipt.json"):compact})
 got=context["reconcile"]()
 assert ns["digest_object"](got)==ns["digest_object"](value)
 result=context["r"]
 assert result["innerReceipt"]=={"path":str(ns["PHASE"]/"receipt.json"),"bytes":len(compact),"sha256":sha(compact)}
 normalized=copy.deepcopy(result)
 normalized["innerReceipt"]={"path":str(ns["PHASE"]/"receipt.json"),"bytes":len(native),"sha256":sha(native)}
 assert ns["digest_object"](normalized)=="fcdb1ed47a6c551f88dc874dcf866dd8b8069a0f5a8c0ee065d93556ef2d5dc7"
 combined.append({"source":info(path),"fullReturnedObjectSHA256":ns["digest_object"](got),
  "actualSupervisorResultSHA256":ns["digest_object"](result),"normalizedOriginalResultSHA256":ns["digest_object"](normalized),
  "exactChangedOutputFields":["innerReceipt.bytes","innerReceipt.sha256"],"fullOriginal15MethodsRetained":got["tests_run"],
  "fullOriginalClosedChildrenRetained":result["originalChildClosureCount"],"actualNativeExitRetained":got["nativeExit"],
  "originalNativeAcceptanceRetained":got["nativeAcceptance"],"receiptMetadata":result["innerReceipt"]})
assert combined[0]["actualSupervisorResultSHA256"]==combined[1]["actualSupervisorResultSHA256"]
assert O.read_bytes()==original and C.read_bytes()==candidate and H.read_bytes()==harness and P.read_bytes()==proof_raw
assert ns["checked"](ns["NATIVE"])==native and ns["checked"](ns["LEASE"])==lease
result={"schema":"pinkha.engine.independent-receipt-only-compaction-and-anonymous-buffer-source/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"original":info(O),"candidate":info(C),
 "producerProof":info(P),"originalSourceControl":info(H),"threeWholeForwardReverseOperations":operations,
 "wholeForwardReverseExact":True,"unchanged34FunctionHashes":{k:sha(v.encode()) for k,v in of.items() if k not in ("put","save")},
 "unchanged10OtherPutCalls":[a for a,b in zip(oldcalls,newcalls) if a==b],"singleCompactCall":newcalls[0] if "compact=True" in newcalls[0] else next(x for x in newcalls if "compact=True" in x),
 "writerOutputs":writer_outputs,"originalDefaultBytesIdentical":True,"newDefaultBytesIdentical":True,
 "completeValuesIdentical":True,"receiptOnlyCompactBytesSaved":len(native)-len(compact),"combinedCompleteReconcile":combined,
 "originalRootProducerUnicodeAndExclusiveTempControls":{"reusedEvidence":info(P),"independentlyRerun":False},
 "allOriginalInputsUnchanged":True,"Mac":0,"Native":0,"wholeSupervisor24MiBQualified":False,
 "boundaries":"Three writer cases and both complete original R2/R3 reconcile bodies only, real owned GCP files and original source-control digest bindings. No Native module executed. Full private original values are excluded from this safe proof."}
raw=(json.dumps(result,indent=2,sort_keys=True)+"\n").encode()
out=E/"independent-receipt-only-compaction-and-complete-decoder-r1.json"
with out.open("xb") as f:f.write(raw)
print(json.dumps({"proof":info(out,raw),"combinedReadCount":len(combined),"writerCases":len(writer_outputs),"bytesSaved":len(native)-len(compact),"Mac":0,"Native":0}))
