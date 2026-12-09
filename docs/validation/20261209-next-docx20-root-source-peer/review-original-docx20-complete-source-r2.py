import ast,datetime,hashlib,json,pathlib,re
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
E=B/"root-docx20-original-control-source-peer-r1"
P=B/"pdf-docx-original-property-order-native-preparation-r1"
def descriptor(path):
 p=pathlib.Path(path);raw=p.read_bytes()
 return {"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
         "gitBlob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def full(d):
 actual=descriptor(d["path"])
 for k in ("bytes","sha256","gitBlob"):
  if k in d:assert actual[k]==d[k],(d["path"],k,actual[k],d[k])
 return pathlib.Path(d["path"]).read_bytes()
def funcs(raw):
 text=raw.decode();lines=text.splitlines(keepends=True);tree=ast.parse(text)
 nodes=[n for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
 assert len({n.name for n in nodes})==len(nodes), "Duplicate function name requires qualified mapping"
 return {n.name:"".join(lines[n.lineno-1:n.end_lineno]) for n in nodes}
def literal_assignment(raw,name):
 tree=ast.parse(raw.decode())
 nodes=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
 assert len(nodes)==1,(name,len(nodes))
 value=nodes[0].value
 if isinstance(value,ast.Call) and ast.unparse(value.func)=="json.loads":
  return json.loads(ast.literal_eval(value.args[0]))
 return ast.literal_eval(value)
def put(name,value):
 raw=(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()
 p=E/name;p.open("xb").write(raw);return descriptor(p)
entry=json.loads((P/"SOURCE_ENTRY_R1.json").read_bytes())
assert descriptor(P/"SOURCE_ENTRY_R1.json")["sha256"]=="ac6332f6113e391c0fde73841fcaa5b14c788c63e9449da38dabcecc02be13f8"
conservation=json.loads(full(entry["completeConservation"]))
protected=conservation["uniqueProtectedOriginals"]
assert len(protected)==178 and len({x["path"] for x in protected})==178
before=[descriptor(x["path"]) for x in protected]
for x in protected:full(x)
assert sum(x["bytes"] for x in before)==6659522
readback=json.loads((E/"independent-full-fixed-publication-readback-r1.json").read_bytes())
assert readback["fullFiles"]==44 and readback["fullBytes"]==2569915
assert readback["allWholeBodiesAndGitBlobsEqual"]
for row in readback["files"]:full(row)
chains=[];functionChecks=[];allOps=0
for proofDesc in entry["wholeInverseProofs"]:
 proof=json.loads(full(proofDesc))
 for chain in proof["chains"]:
  oldRaw=full(chain["original"]);newRaw=full(chain["candidate"])
  old=oldRaw.decode();candidate=newRaw.decode();forward=old
  operations=chain["operations"]
  for index,op in enumerate(operations):
   assert set(op)=={"new","offset","old"} and type(op["offset"]) is int
   off=op["offset"];assert forward[off:off+len(op["old"])]==op["old"],(chain["candidate"]["path"],index,"forward")
   forward=forward[:off]+op["new"]+forward[off+len(op["old"]):]
  assert forward.encode()==newRaw
  reverse=candidate
  for index,op in reversed(list(enumerate(operations))):
   off=op["offset"];assert reverse[off:off+len(op["new"])]==op["new"],(chain["candidate"]["path"],index,"reverse")
   reverse=reverse[:off]+op["old"]+reverse[off+len(op["new"]):]
  assert reverse.encode()==oldRaw
  chains.append({"original":chain["original"],"candidate":chain["candidate"],"operations":len(operations),"wholeForwardExact":True,"wholeReverseExact":True})
  allOps+=len(operations)
  name=pathlib.Path(chain["candidate"]["path"]).name
  if name.endswith(".py") and not name.endswith("-body.py"):
   af=funcs(oldRaw);bf=funcs(newRaw)
   assert set(af)==set(bf),(name,"changed function names")
   changed=[k for k in af if af[k]!=bf[k]]
   if "mac1-cold" in name:
    assert len(af)==35
    assert set(changed)=={"exception_hook","launch_owned","cold_allocated_snapshot","cold_materialize_original_package"}
    for k in changed:
     restored=bf[k].replace("Original full PinkhaKit DOCX20","Original full PinkhaKit Core18")
     if k=="cold_materialize_original_package":
      assert restored.count('assert len(package_rows)==301 and len(before)==304')==1
      assert restored.count('{"originalInputs":301,"AppGrammarOriginalInputs":3,"contracts":6,')==1
      restored=restored.replace('assert len(package_rows)==301 and len(before)==304','assert len(package_rows)==299 and len(before)==302')
      restored=restored.replace('{"originalInputs":301,"AppGrammarOriginalInputs":3,"contracts":6,','{"originalInputs":299,"AppGrammarOriginalInputs":3,"contracts":6,')
     assert restored==af[k],(name,k,"nonliteral functional change")
   else:
    assert not changed,(name,changed)
   functionChecks.append({"path":chain["candidate"]["path"],"functions":len(af),"byteExact":len(af)-len(changed),"changed":changed,
                          "allOtherCompleteFunctionBodiesByteExact":True,"onlyReviewedLabelsAndExact301_304Cardinality":True})
assert len(chains)==18 and allOps==226,(len(chains),allOps)
assert len(functionChecks)==14
parserRaw=full(entry["acceptedStrictParser"])
assert len(parserRaw)==4174 and hashlib.sha256(parserRaw).hexdigest()=="db0dee09dfaef07308646a66205b943877ca7555e767d32aae06e422b0b26b36"
phaseChecks=[];maps=[];methodMaps=[];fixtureChecks=[]
for phase in entry["phases"]:
 name=phase["phase"];source=phase["source"];m=json.loads(full(phase["map"]));mm=json.loads(full(phase["methodMap"]))
 stageProfile=json.loads(full(phase["stageProfile"]));stageRaw=full(phase["stage"]);cfg=literal_assignment(stageRaw,"CFG")
 spec=json.loads(full(phase["nativeSpec"]));nativeRaw=full(phase["nativeController"]);launcherRaw=full(phase["nativeLauncher"])
 postProfile=json.loads(full(phase["postStageReaderProfile"]));postRaw=full(phase["postStageReader"]);postOuterRaw=full(phase["postStageLauncher"])
 maps.append(m);methodMaps.append(mm)
 assert name in ("baseline","candidate")
 assert source=={"baseline":"49030cddaa025a06b8bdab859d8b47a6a1a24708","candidate":"b27db2a5a0d45ee0822afc4ec23538b638730b0b"}[name]
 assert m["source"]==mm["source"]==cfg["source"]==spec["source"]==stageProfile["source"]==postProfile["source"]==source
 assert m["nonTruncated"] is True and m["wholePackageBlobs"]==301 and m["appGrammarFiles"]==3
 rows=m["trackedInputs"];assert len(rows)==m["totalTrackedInputs"]==304 and len({x["path"] for x in rows})==304
 assert sum(x["bytes"] for x in rows)==m["totalLiteralBytes"]==phase["sourceBytes"]
 assert cfg["trackedInputs"]==rows
 assert sum(x["path"].startswith("Modules/PinkhaKit/") for x in rows)==301
 assert len(cfg["apps"])==3 and len(cfg["contracts"])==6 and len(cfg["expected"])==7
 assert cfg["allocationSHA"]=="UNBOUND_ORIGINAL_DOCX20_"+name.upper()+"_SOURCE_STAGE_GRANT"
 assert cfg["sourceBudget"]==64*1024**2 and cfg["memoryBudget"]==256*1024**2
 assert cfg["gitOnlyMapSHA256"]==phase["map"]["sha256"]
 assert stageProfile["sourceStageWithinOwnTotalMiB"]==[64,256] and stageProfile["currentOwnTotalMiB"]==[160,256] and stageProfile["continuingOwnRemainderMiB"]==[96,0]
 assert stageProfile["actualSourceStageAuthority"]=="UNBOUND" and stageProfile["sourceOnly"] and not stageProfile["Native"]
 assert stageProfile["originalLimitsSeconds"]==[150,180,210] and stageProfile["proposedSentinelSeconds"]==240
 assert spec["agent_id"]==entry["agent"]=="agent-8af61d3d52e94198b2d2a0e250635bbb"
 assert spec["run"]==entry["run"]=="chat-f4487ab8e6b34c8dabbdda5d676e76ed"
 assert spec["sourceCount"]==304 and spec["executionAllowed"] is False
 assert (spec["incrementalDiskBytes"],spec["nativeMemoryBytes"],spec["activeBuildDiskStopBytes"])==(2560*1024**2,2048*1024**2,2048*1024**2)
 assert (spec["deadlineSeconds"],spec["resolveDeadlineSeconds"],spec["testDeadlineSeconds"])==(1200,180,600)
 grant=literal_assignment(nativeRaw,"COLD_GRANT_SHA256")
 assert grant=="UNBOUND_ORIGINAL_DOCX20_"+name.upper()+"_NATIVE_GRANT"
 assert "UNBOUND" in json.dumps(spec["frozenSource"])
 assert b"timeout=1500" in launcherRaw and b"alarm(1530)" in launcherRaw
 assert mm["count"]==len(mm["methods"])==len(set(mm["methods"]))==20
 assert mm["expectedBaselinePass"] is None and mm["baselineAndCandidateUseIdenticalFixtures"]
 assert spec["expectedMethods"]==mm["methods"]
 assert spec["sourceClasses"]==["PinkhaDOCXCalloutExportTests","PinkhaDOCXPropertyOrderingTests"]
 command=spec["command"];assert command[:3]==["/usr/bin/xcrun","swift","test"] and command[command.index("--jobs")+1]=="1"
 assert command[command.index("--filter")+1]==r"\bPinkhaDOCX(?:CalloutExport|PropertyOrdering)Tests\b"
 assert spec["candidateBaselineQualification"]["expectedBaselinePass"] is None
 assert spec["candidateBaselineQualification"]["expectedBaselineFailureCount"] is None
 assert postProfile["sourceInputs"]==304 and postProfile["contracts"]==6 and postProfile["locks"]==2 and postProfile["oldPointers"]==4
 assert postProfile["limitsSeconds"]==[150,180,210] and postProfile["wireCapBytes"]==3*1024**2
 assert all(postProfile[k]=="UNBOUND" for k in ["actualAuthority","actualChildrenCount","actualControllerPID","actualObservationCount","actualSourceFreeze","actualSourceStageReceipt","closureField"])
 assert "SOURCE_PREPARED" in postRaw.decode()
 for fixture in mm["fixtures"]:
  matches=[x for x in conservation["methods"] if x["phase"]==name and x["repoPath"]==fixture["repoPath"]]
  assert len(matches)==1
  body=full(matches[0]);assert len(body)==fixture["bytes"] and hashlib.sha256(body).hexdigest()==fixture["sha256"]
  methods=re.findall(r"(?m)^\s*func (test\w+)\s*\(",body.decode())
  qualified=sorted(fixture["className"]+"."+n for n in methods)
  assert qualified==sorted(fixture["methods"]) and len(qualified)==10
  fixtureChecks.append({"phase":name,"fixture":matches[0],"methods":qualified,"fullOriginalBodyVerified":True})
 # Original strict parser occurs as a complete fragment inside each native controller.
 assert parserRaw in nativeRaw,(name,"original db0 parser body changed")
 phaseChecks.append({"phase":name,"source":source,"trackedInputs":304,"package":301,"AppGrammar":3,"bytes":m["totalLiteralBytes"],
                     "contracts":6,"genuineMethods":20,"sourceStageAuthority":"UNBOUND","nativeGrant":grant,"sourceOnly":True,
                     "originalDeadlinesAndBudgetsRetained":True,"fixtureBaselineExpectation":"Actual NOT_RUN; no invented success/failure count",
                     "operatorIdentity":"Original PDF8af/f448; future role must match actual chosen operator before any execution"})
assert methodMaps[0]["methods"]==methodMaps[1]["methods"] and methodMaps[0]["fixtures"]==methodMaps[1]["fixtures"]
am={x["path"]:x for x in maps[0]["trackedInputs"]};bm={x["path"]:x for x in maps[1]["trackedInputs"]}
assert set(am)==set(bm)
changed=[p for p in am if am[p]!=bm[p]]
assert changed==["Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDOCXExport.swift"],changed
after=[descriptor(x["path"]) for x in protected]
assert after==before
proof=put("independent-original-docx20-mechanical-source-review-r1.json",{
 "schema":"pinkha.root-original-docx20-independent-mechanical-source-review/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"entry":descriptor(P/"SOURCE_ENTRY_R1.json"),
 "wholeProtectedOriginalCount":len(before),"wholeProtectedOriginalBytes":sum(x["bytes"] for x in before),
 "protectedBeforeAndAfter":before,"allProtectedOriginalsUnchanged":True,"chains":chains,"wholeChains":len(chains),
 "wholeOperations":allOps,"functionChecks":functionChecks,"phaseChecks":phaseChecks,"fixtureChecks":fixtureChecks,
 "sameTwentyGenuineMethodsAndFixtureBodies":True,"onlyBaselineCandidateInputDelta":changed,
 "acceptedStrictParser":entry["acceptedStrictParser"],"fullIndependentPublicationReadback":descriptor(E/"independent-full-fixed-publication-readback-r1.json"),
 "newRuntimeHelpers":0,"MacInvocations":0,"NativeInvocations":0,"SwiftInvocations":0,
 "executionAuthorized":False,"scope":"Source/whole-byte/inverse/AST-contract review only; all current runtime bindings remain UNBOUND."})
print(json.dumps({"proof":proof,"wholeChains":len(chains),"wholeOperations":allOps,"protectedCount":len(before),"protectedBytes":sum(x["bytes"] for x in before),"phases":phaseChecks,"Mac":False,"Native":False}))
