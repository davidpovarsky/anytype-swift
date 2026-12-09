import ast,collections,datetime,hashlib,json,pathlib,re,sys
sys.dont_write_bytecode=True
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
E=B/"research-shared-documents-core18-source-peer-r1"
P=B/"pdf-shared-documents-core18-native-preparation-r1"
R=E/"public-full-bodies-r1/docs/validation/20261208-next-shared-documents-core18"
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def meta(p,b=None):
 p=pathlib.Path(p);b=p.read_bytes() if b is None else b
 return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b)}
def pinned(row):
 p=pathlib.Path(row["path"]);b=p.read_bytes()
 assert len(b)==row["bytes"] and sha(b)==row["sha256"],str(p)
 if row.get("gitBlob"):assert blob(b)==row["gitBlob"],("blob",str(p))
 return b
def funcs(text):
 lines=text.splitlines(keepends=True);out={}
 for n in ast.walk(ast.parse(text)):
  if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
   assert n.name not in out,("duplicate function name",n.name)
   first=min([n.lineno]+[x.lineno for x in n.decorator_list])
   out[n.name]="".join(lines[first-1:n.end_lineno])
 return out
def assignment(text,name):
 nodes=[n for n in ast.walk(ast.parse(text)) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
 assert len(nodes)==1,(name,len(nodes))
 return nodes[0].value
def literal(text,name):return ast.literal_eval(assignment(text,name))
def cfg(text):
 n=assignment(text,"CFG")
 assert isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=="loads" and isinstance(n.func.value,ast.Name) and n.func.value.id=="json" and len(n.args)==1
 return json.loads(ast.literal_eval(n.args[0]))
def scalar_diff(a,b,path="$"):
 if type(a)!=type(b):return [{"path":path,"before":a,"after":b}]
 if isinstance(a,dict):
  rows=[]
  for key in sorted(set(a)|set(b)):
   if key not in a:rows.append({"path":path+"."+key,"kind":"added","after":b[key]})
   elif key not in b:rows.append({"path":path+"."+key,"kind":"removed","before":a[key]})
   else:rows+=scalar_diff(a[key],b[key],path+"."+key)
  return rows
 if isinstance(a,list):
  if len(a)!=len(b):return [{"path":path,"before":a,"after":b}]
  return [r for i,(x,y) in enumerate(zip(a,b)) for r in scalar_diff(x,y,path+"["+str(i)+"]")]
 return [] if a==b else [{"path":path,"before":a,"after":b}]
entry=json.loads((R/"SOURCE_ENTRY_R1.json").read_bytes())
stageInverse=json.loads((R/"whole-original-shared18-source-stage-inverse-r1.json").read_bytes())
nativeInverse=json.loads((R/"whole-original-shared18-native-inverse-r1.json").read_bytes())
sourceConservation=json.loads((R/"complete-original-shared18-source-conservation-r1.json").read_bytes())
chains=stageInverse["chains"]+nativeInverse["chains"]
assert len(chains)==7
protected={}
for row in stageInverse["protectedOriginals"]+nativeInverse["protectedOriginals"]+sourceConservation["protectedOriginals"]:
 if row["path"] in protected:assert row==protected[row["path"]]
 protected[row["path"]]=row
protectedActual=[meta(x["path"],pinned(x)) for x in protected.values()]
assert len(protectedActual)==131 and sum(x["bytes"] for x in protectedActual)==5471369
chainResults=[];functionResults=[];candidateTexts={}
for chain in chains:
 original=pinned(chain["original"]);candidate=pinned(chain["candidate"])
 # Source strings are ASCII; byte and author character offsets coincide.
 assert original.isascii() and candidate.isascii()
 value=original;steps=[]
 for i,op in enumerate(chain["operations"]):
  offset=op["offset"];old=op["old"].encode();new=op["new"].encode()
  assert value[offset:offset+len(old)]==old,(chain["candidate"]["path"],i,"forward exact old")
  beforeSHA=sha(value);value=value[:offset]+new+value[offset+len(old):]
  steps.append({"step":i,"offset":offset,"oldBytes":len(old),"oldSHA256":sha(old),"newBytes":len(new),"newSHA256":sha(new),"beforeSHA256":beforeSHA,"afterSHA256":sha(value)})
 assert value==candidate,("full forward",chain["candidate"]["path"])
 for i in range(len(chain["operations"])-1,-1,-1):
  op=chain["operations"][i];offset=op["offset"];old=op["old"].encode();new=op["new"].encode()
  assert sha(value)==steps[i]["afterSHA256"] and value[offset:offset+len(new)]==new,("inverse exact new",i)
  value=value[:offset]+old+value[offset+len(new):]
  assert sha(value)==steps[i]["beforeSHA256"],("inverse intermediate",i)
 assert value==original,("whole original inverse",chain["candidate"]["path"])
 chainResults.append({"original":chain["original"],"candidate":chain["candidate"],"operationCount":len(steps),"steps":steps,"wholeForwardEqual":True,"wholeReverseEqual":True})
 if chain["candidate"]["path"].endswith(".py") and "-body.py" not in chain["candidate"]["path"]:
  ot=original.decode();ct=candidate.decode();oa=funcs(ot);ca=funcs(ct);assert set(oa)==set(ca)
  changed=[]
  for name in oa:
   if oa[name]!=ca[name]:
    assert oa[name].replace("Original full PinkhaKit Core10","Original full PinkhaKit Core18")==ca[name],(name,"unexpected helper mutation")
    changed.append(name)
  if "run-shared-documents-core18" in chain["candidate"]["path"]:
   assert len(oa)==35 and set(changed)=={"exception_hook","launch_owned","cold_allocated_snapshot"}
  else:assert not changed
  functionResults.append({"path":chain["candidate"]["path"],"count":len(oa),"topLevelCount":sum(isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef)) for x in ast.parse(ct).body),"unchangedNames":sorted(set(oa)-set(changed)),"onlyCore18LabelNames":sorted(changed),"functions":[{"name":n,"originalSHA256":sha(oa[n].encode()),"candidateSHA256":sha(ca[n].encode()),"byteExact":oa[n]==ca[n]} for n in sorted(oa)]})
 candidateTexts[chain["candidate"]["path"]]=candidate.decode()
stage=pinned(entry["originalStage"]["sourceStage"]).decode()
body=pinned(entry["originalStage"]["body"]).decode()
assert body in stage and stage.count(body)==1
stageConfig=cfg(stage);originalStage=pathlib.Path(stageInverse["chains"][0]["original"]["path"]).read_text()
oldConfig=cfg(originalStage)
cfgChanges=scalar_diff(oldConfig,stageConfig)
assert stageConfig["source"]==entry["productCommit"]=="9585573de71ff804c0f8ac39e442761c23e2340a"
assert "UNBOUND" in stageConfig["allocationSHA"] and stageConfig["sourceBudget"]==64*1024**2 and stageConfig["memoryBudget"]==256*1024**2
m=json.loads(pinned(entry["originalCandidatePackageMap"]))
rows=m["trackedInputs"];assert len(rows)==len({x["path"] for x in rows})==302
assert sum(x["bytes"] for x in rows)==m["totalLiteralBytes"]==3670768
assert stageConfig["trackedInputs"]==rows
assert len([x for x in rows if x["path"].startswith("Modules/PinkhaKit/")])==299
contexts=json.loads(pinned(entry["sixSupplementaryContexts"]))
assert stageConfig["contracts"]==entry["originalStage"]["contracts"]
assert len(stageConfig["contracts"])==6 and len(stageConfig["apps"])==3
for name,row in stageConfig["contracts"].items():
 p=P/"git-inputs-r1"/entry["productCommit"]/name;b=p.read_bytes()
 assert len(b)==row["bytes"] and sha(b)==row["sha256"] and blob(b)==row["gitBlob"]
for name,row in stageConfig["expected"].items():
 p=P/"git-inputs-r1"/entry["productCommit"]/name;b=p.read_bytes()
 assert len(b)==row["bytes"] and sha(b)==row["sha256"] and blob(b)==row["gitBlob"]
packet=json.loads((E/"complete-fixed-product-and-tree-response-r1.private.json").read_bytes())
git={x["name"]:json.loads(x["response"]["content"]) for x in packet["git"]}
assert git["productCommit"]["sha"]==entry["productCommit"] and git["productCommit"]["tree"]["sha"]==git["productRootTree"]["sha"]
assert next(x for x in git["productRootTree"]["tree"] if x["path"]=="Modules")["sha"]==git["modulesTree"]["sha"]
assert next(x for x in git["modulesTree"]["tree"] if x["path"]=="PinkhaKit")["sha"]==git["packageTree"]["sha"]==m["packageTree"]
assert git["packageTree"]["truncated"] is False
actualRows=sorted([{"path":"Modules/PinkhaKit/"+x["path"],"mode":x["mode"],"oid":x["sha"],"bytes":x["size"]} for x in git["packageTree"]["tree"] if x["type"]=="blob" and not {".build",".swiftpm"}&set(pathlib.PurePosixPath(x["path"]).parts)],key=lambda x:x["path"])
assert actualRows==sorted([x for x in rows if x["path"].startswith("Modules/PinkhaKit/")],key=lambda x:x["path"])
actualProduct=[]
for row in packet["files"]:
 b=row["response"]["content"].encode()
 assert len(b)==row["bytes"] and sha(b)==row["sha256"] and blob(b)==row["gitBlob"]==row["response"]["sha"]
 assert b==pathlib.Path(row["path"]).read_bytes()
 maprow=next(x for x in rows if x["path"]==row["repoPath"])
 assert maprow["bytes"]==len(b) and maprow["oid"]==blob(b)
 actualProduct.append({k:v for k,v in row.items() if k!="response"})
runner=pinned(entry["originalNative"]["runner"]).decode()
oldRunner=pathlib.Path(nativeInverse["chains"][0]["original"]["path"]).read_text()
spec=json.loads(pinned(entry["originalNative"]["spec"]))
oldSpec=json.loads(pathlib.Path(nativeInverse["chains"][1]["original"]["path"]).read_bytes())
assert literal(runner,"COLD_REQUIRED_INPUTS")==literal(oldRunner,"COLD_REQUIRED_INPUTS")
assert len(literal(runner,"COLD_REQUIRED_INPUTS"))==17
for name in ["COLD_PHASE_SECONDS","COLD_RESOLVE_SECONDS","COLD_TEST_SECONDS","COLD_DISK","COLD_BUILD_DISK_STOP","COLD_MEMORY","COLD_RUSAGE_FIELDS","ColdRusageV0"]:
 if name=="ColdRusageV0":
  oldnode=next(x for x in ast.walk(ast.parse(oldRunner)) if isinstance(x,ast.ClassDef) and x.name==name)
  newnode=next(x for x in ast.walk(ast.parse(runner)) if isinstance(x,ast.ClassDef) and x.name==name)
 else:oldnode=assignment(oldRunner,name);newnode=assignment(runner,name)
 assert ast.dump(oldnode,include_attributes=False)==ast.dump(newnode,include_attributes=False),name
numericFields=["deadlineSeconds","resolveDeadlineSeconds","testDeadlineSeconds","incrementalDiskBytes","activeBuildDiskStopBytes","nativeMemoryBytes","jobs","sourceCount","dependencyFiles"]
for name in numericFields:assert spec[name]==oldSpec[name],name
assert spec["source"]==entry["productCommit"] and spec["executionAllowed"] is False
assert spec["sourceAllocation"]["nativeGrant"]==spec["sourceAllocation"]["sourceStageAuthority"]=="UNBOUND"
assert literal(runner,"COLD_GRANT_SHA256")==spec["coldGrant"]["literal"] and "UNBOUND" in spec["coldGrant"]["literal"]
stageBindings=literal(runner,"SOURCE_STAGE_BINDINGS");assert "UNBOUND" in json.dumps(stageBindings)
assert literal(runner,"source")==spec["source"]
assert literal(runner,"expectedKit")==spec["dependency"]=="fc4b0aca347e6ad9f9172231b3f06d0fba184fea"
assert spec["dependencyFiles"]==417 and spec["sourceCount"]==302
methodMap=json.loads(pinned(entry["originalMethodMap"]))
names=[]
for row in methodMap["fixtures"]:
 p=P/"git-inputs-r1"/entry["productCommit"]/row["repoPath"];raw=p.read_bytes()
 assert len(raw)==row["bytes"] and sha(raw)==row["sha256"] and blob(raw)==row["gitBlob"]
 content=raw.decode()
 assert len(re.findall(r"\b(?:final\s+)?class\s+"+re.escape(row["className"])+r"\b",content))==1
 actual=sorted(row["className"]+"."+x for x in re.findall(r"\bfunc\s+(test\w+)\s*\(",content))
 assert actual==row["methods"] and len(actual)==len(set(actual))
 names+=actual
assert sorted(names)==spec["expectedMethods"]==methodMap["methods"] and len(names)==len(set(names))==18
assert sorted(len(x["methods"]) for x in methodMap["fixtures"])==[8,10]
selectedClasses=set(x["className"] for x in methodMap["fixtures"])
assert set(spec["sourceClasses"])==selectedClasses
assert spec["sourceClass"]==r"\bPinkhaResearchSharedDocuments(?:Retry)?Tests\b"
assert all(re.search(spec["sourceClass"],x) for x in names)
testFiles=literal(runner,"testFiles")
assert sorted(x[0] for x in testFiles)==sorted(selectedClasses)
for cls,relative,count in testFiles:
 row=next(x for x in methodMap["fixtures"] if x["className"]==cls)
 assert "Modules/PinkhaKit/"+relative==row["repoPath"] and count==len(row["methods"])
assert 'assert len(expectedNames)==len(set(expectedNames))==18' in runner
assert '"Executed 18 tests, with 0 failures"' in runner
assert spec["command"][-2:]==["--filter",spec["sourceClass"]]
assert spec["command"][3:5]==["--build-system","native"]
assert spec["command"][spec["command"].index("--jobs")+1]=="1"
assert "PINKHA_CALLOUT_ARTIFACTS" not in runner
assert "nativeEnvironment=coldEnvironment" in runner
parser=pinned(sourceConservation["exactStrictParser"])
assert parser in runner.encode() and parser in oldRunner.encode()
assert runner.count(parser.decode())==oldRunner.count(parser.decode())==1
# Read all original dependency map bytes, and compare every current/parent binding.
dependencyMap=spec["originalDependencyGitMap"]
dep=pinned(dependencyMap)
assert {k:v for k,v in dependencyMap.items() if k!="stagedPath"}=={k:v for k,v in oldSpec["originalDependencyGitMap"].items() if k!="stagedPath"}
# Every accepted historical input named by the original spec is conserved outside the explicit data delta.
specChanged=[k for k in sorted(set(spec)|set(oldSpec)) if spec.get(k)!=oldSpec.get(k)]
allowedSpec=["actualFailedBaselineIntakePendingRootQualification","attemptNumberScope","candidateBaselineQualification","coldGrant","command","currentContinuingBaselineHoldAuthority","currentPDFForecastAuthority","currentQualifiedRootObserved","currentRoleForecastAuthority","currentRoleScope","executionAllowed","expectedMethods","frozenSource","grammar","historicalOriginalCallout10SourceSpec","historicalOriginalNative8Contract","historicalReplacedCurrentCallout10Bindings","lifecycleInverse","newControllerChanges","newPrivatePaths","orderedExecutionAuthority","originalCalloutArtifactEnvironment","originalDependencyGitMap","originalFullPackageMap","originalFullPackageProof","originalMethodMap","originalStrictParserSourceChange","originalSupplementalContracts","peerForecasts","pendingConditions","phase","qualificationBoundary","qualifiedSourceStage","resolveCommand","reviewStateAtFreeze","routeSelection","runner","schema","scopedSource","source","sourceAllocation","sourceClass","sourceClasses","sourceReviews","workspace"]
assert specChanged==sorted(allowedSpec),(specChanged,allowedSpec)
assert "historicalReplacedCurrentCallout10Bindings" in spec
retainedPrior=spec["historicalReplacedCurrentCallout10Bindings"]
# The historical descriptor must not replace any current physical source/closure/Native grant.
assert spec["qualifiedSourceStage"]["status"]=="UNBOUND"
assert spec["frozenSource"]["sha256"]=="UNBOUND"
assert spec["candidateBaselineQualification"]["required"] is False
assert spec["candidateBaselineQualification"]["historicalNative8DoesNotQualifyCurrentCandidate"] is True
allPublic=[]
for n in range(5):
 records=json.loads((E/("full-fixed-public-response-group-"+str(n)+".private.json")).read_bytes())
 for row in records:
  b=row["response"]["content"].encode();assert b==pathlib.Path(row["path"]).read_bytes()
  assert len(b)==row["bytes"] and sha(b)==row["sha256"] and blob(b)==row["gitBlob"]==row["response"]["sha"]
  allPublic.append({k:row[k] for k in ["repoPath","path","bytes","sha256","gitBlob","fixedCommit"]})
assert len(allPublic)==20 and sum(x["bytes"] for x in allPublic)==1123245
# Read protected original files again after this complete source audit.
for row in protected.values():pinned(row)
report={"schema":"pinkha-research-independent-shared18-source-mechanical/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "reviewer":{"agent":"agent-30674a23edc04dc3b3771c6d255c64dd","run":"chat-b7578f4c020e43849da5337f9fd906ab"},
 "execution":{"sourceOnly":True,"Mac":False,"Native":False,"stage":False,"originalControlsRerun":False,"producerFilesEdited":False},
 "fixedPublicCommit":"c5fd608f2f68365a65a55b4ac77c809ffb48a26f","fullPublicBodies":allPublic,"fullPublicCount":len(allPublic),"fullPublicBytes":sum(x["bytes"] for x in allPublic),
 "protectedOriginalsBeforeAndAfter":protectedActual,"protectedCount":len(protectedActual),"protectedBytes":sum(x["bytes"] for x in protectedActual),
 "wholeChains":chainResults,"wholeOperations":sum(x["operationCount"] for x in chainResults),"helperComparisons":functionResults,
 "stageBodyExactEmbedded":True,"stageConfigChanges":cfgChanges,"specChangedTopLevelFields":specChanged,"fullSpecScalarChanges":scalar_diff(oldSpec,spec),
 "candidateGitChain":{"commit":git["productCommit"]["sha"],"rootTree":git["productRootTree"]["sha"],"modulesTree":git["modulesTree"]["sha"],"packageTree":git["packageTree"]["sha"],"notTruncated":True},
 "packageInputs":actualRows,"packageCount":299,"allSourceCount":302,"sourceBytes":3670768,"fullSelectedProductBodies":actualProduct,
 "methodMap":methodMap,"all18ActualDeclaredMethods":sorted(names),"exactOriginalParser":meta(sourceConservation["exactStrictParser"]["path"],parser),
 "original17RetainedInputsExact":True,"nativeNumericLimitsASTAndSpecExact":numericFields,"dependencyMap":meta(dependencyMap["path"],dep),
 "currentBindingBoundary":"R1 f97c is frozen source-only. Entry explicitly pins later cdef; no stage or Native grant is bound. Fresh exact current-role/grant/actual-source binding is mandatory before execution.",
 "privateInputs":"Complete Asana, HB, Git responses and raw authority remain private. This report includes source, exact own hash metadata and literal source diffs only."}
data=(json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()
p=E/"complete-original-shared18-independent-mechanical-review-r1.json"
with p.open("xb") as f:f.write(data)
print(json.dumps({"proof":meta(p,data),"chains":len(chainResults),"operations":report["wholeOperations"],"protectedCount":len(protectedActual),"protectedBytes":report["protectedBytes"],"publicCount":len(allPublic),"publicBytes":report["fullPublicBytes"],"methods":len(names),"sourceCount":302,"packageCount":299,"sourceBytes":3670768,"functionGroups":[{k:x[k] for k in ["path","count","topLevelCount","onlyCore18LabelNames"]} for x in functionResults],"specChangedTopLevelFields":specChanged,"cfgTopChanged":sorted(k for k in set(stageConfig)|set(oldConfig) if stageConfig.get(k)!=oldConfig.get(k))}))
