from pathlib import Path
import json,hashlib,ast,datetime,stat,re
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
D=B/"root-research-study-original-core112-preparation-r1"
O=D/"originals";I=D/"git-inputs-r1";V=D/"source-template-r1"
assert not V.exists()
SOURCE="8f9a623294a98d8f1779e1c0ba721e0eebd84651"
ROOT="agent-47d24eb4e77347f6a89ad79ed46edd17";RUN="chat-244d5457ef784b1384cfaa7e4fc4d880";CONV="conv-255b921ab603498188a57fe1ea49dfdb"
OLDPHASE="shared-documents-core18";PHASE="research-study-core112"
CURRENT=B/"current-native-role-dispositions-20261208-0724-r1/root-current-source-role-after-bookmark15-r6-qualified-r1.json"
seen={};plans={};chains=[]
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,expected=None):
 p=Path(p);s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and p.resolve()==p
 b=p.read_bytes();z=p.lstat()
 assert (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mode,z.st_uid,z.st_gid,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 if expected:assert sha(b)==expected,(str(p),sha(b),expected)
 if str(p) in seen:assert seen[str(p)]==b
 seen[str(p)]=b;return b
def row(p,b=None):
 p=Path(p);b=read(p) if b is None else b
 return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlob":hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()}
def data(p):return json.loads(read(p))
def dump(o):return (json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
def funcs(s):
 ls=s.splitlines(keepends=True)
 return {n.name:"".join(ls[n.lineno-1:n.end_lineno]) for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
class Derivation:
 def __init__(self,p):self.p=Path(p);self.old=read(p).decode();self.s=self.old;self.ops=[]
 def change(self,old,new,label,count=1):
  assert old!=new and self.s.count(old)==count,(str(self.p),label,self.s.count(old),count)
  before=sha(self.s.encode());positions=[];start=0
  while True:
   a=self.s.find(old,start)
   if a<0:break
   positions.append(a);start=a+len(old)
  edits=[{"beforeOffset":a,"afterOffset":a+i*(len(new)-len(old)),"old":old,"new":new} for i,a in enumerate(positions)]
  self.s=self.s.replace(old,new)
  self.ops.append({"label":label,"count":count,"beforeSHA256":before,"afterSHA256":sha(self.s.encode()),"edits":edits})
 def all(self,old,new,label):
  count=self.s.count(old);assert count>0,(str(self.p),label)
  self.change(old,new,label,count)
 def assignment(self,name,value,label):
  tree=ast.parse(self.s);lines=self.s.splitlines(keepends=True)
  nodes=[n for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
  assert len(nodes)==1,(name,len(nodes))
  n=nodes[0];old="".join(lines[n.lineno-1:n.end_lineno])
  indent=re.match(r"\s*",old).group(0)
  self.change(old,indent+name+"="+value+"\n",label)
 def seal(self,p,python=True):
  back=self.s
  for op in reversed(self.ops):
   assert sha(back.encode())==op["afterSHA256"]
   for e in reversed(op["edits"]):
    a=e["afterOffset"];assert back[a:a+len(e["new"])]==e["new"]
    back=back[:a]+e["old"]+back[a+len(e["new"]):]
   assert sha(back.encode())==op["beforeSHA256"]
  assert back==self.old
  if python:ast.parse(self.s,feature_version=(3,9))
  of=funcs(self.old) if python else {};nf=funcs(self.s) if python else {}
  assert set(of)==set(nf)
  fproof=[{"name":k,"originalSHA256":sha(of[k].encode()),"candidateSHA256":sha(nf[k].encode()),"byteExact":of[k]==nf[k]} for k in sorted(of)]
  p=Path(p);plans[p]=self.s.encode()
  chain={"original":row(self.p),"candidate":row(p,self.s.encode()),"operations":self.ops,"wholeInverseByteExact":True,"originalFunctions":len(of),"functions":fproof}
  chains.append(chain)
  return chain
role=data(CURRENT);assert sha(seen[str(CURRENT)])=="3a7e0cc00d515a39fff3a116dd54394b3f1f6b44db607bdcf36e3d2c710f3781"
assert role["rolesMiB"]["root"]["source"]==[256,256] and role["Mac1NativeFutureMiB"]==[0,0]
mp=data(I/"current-original-full-package-git-map-r1.json")
mm=data(I/"current-original-core112-method-map-r1.json")
scope=data(I/"current-original-26-scope-and-contracts-r1.json")
assert mp["source"]==mm["source"]==scope["source"]==SOURCE
assert (mp["wholePackageBlobs"],mp["totalTrackedInputs"],mp["totalLiteralBytes"],len(scope["apps"]),len(scope["expected"]),mm["methodCount"])==(306,313,3917396,7,26,112)
for name,x in scope["expected"].items():
 b=read(I/"original-blobs"/x["gitBlob"],x["sha256"]);assert len(b)==x["bytes"]
originalStage=O/"source-stage-template-r1/source-full-package-freeze-r1.py"
read(originalStage,"67ce0eb13f78c4a928a52c43c515df98a32a8ac72b2d73fd0349d0426063d09a")
body=Derivation(O/"source-stage-template-r1/source-full-package-freeze-r1-body.py")
body.all(OLDPHASE,PHASE,"new own stage names and schema")
body.all("SharedDocuments Core18","Research Study Core112","truthful current source-phase label")
body.change("assert set(manifest)==set(expected) and len(manifest)==302","assert set(manifest)==set(expected) and len(manifest)==313","all313 actual current inputs")
bodyChain=body.seal(V/"source-stage/source-full-package-freeze-r1-body.py",python=False)
stage=Derivation(originalStage)
stage.change(body.old,body.s,"complete original source-stage body exact derivative")
oldcfgNode=next(n.value for n in ast.parse(stage.s).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="CFG" for t in n.targets))
oldcfg=json.loads(ast.literal_eval(oldcfgNode.args[0]));cfg=dict(oldcfg)
cfg.update(allocationSHA="UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT",apps=scope["apps"],branch="codex/chatgpt-wave15-next-topic-question-study-20261208",claim="1221303401646437",contracts=scope["contracts"],expected=scope["expected"],gitOnlyMapSHA256=row(I/"current-original-full-package-git-map-r1.json")["sha256"],localBranch="codex/chatgpt-wave15-research-study-core112-mac1-r1",source=SOURCE,trackedInputs=mp["trackedInputs"])
stage.assignment("CFG","json.loads("+repr(json.dumps(cfg,sort_keys=True,ensure_ascii=False))+")","all current fixed source/313-file/26-contract bindings")
stage.change("assert socket.gethostname()=='109bcd84-6a7a-475f-9c53-0cf427912d04'","assert re.fullmatch(r'[0-9a-f]{64}',CFG['allocationSHA']), 'Source-only preparation: separate exact Root source-stage grant is UNBOUND'\nassert socket.gethostname()=='109bcd84-6a7a-475f-9c53-0cf427912d04'","explicit unbound source-stage refusal before side effects")
stage.all(OLDPHASE,PHASE,"new own outer stage namespace/schema")
stage.all("SharedDocuments Core18","Research Study Core112","current seven-consumer stage label")
stage.change("'agent_id':'agent-8af61d3d52e94198b2d2a0e250635bbb'","'agent_id':"+repr(ROOT),"actual Root source-stage identity")
stagePeers=[
 {"agent_id":"agent-8af61d3d52e94198b2d2a0e250635bbb","owner":"PDF current source160/256 under3a7e; Native0","disk":160*1024**2,"memory":256*1024**2},
 {"agent_id":"agent-e5f3e53795564c35a8d9e0db3f7368b4","owner":"Engine current source64/256 under3a7e; Native0; all physical originals retained","disk":64*1024**2,"memory":256*1024**2},
 {"agent_id":"agent-30674a23edc04dc3b3771c6d255c64dd","owner":"Research current source64/256 under3a7e; Native0; original product/cache ownership retained","disk":64*1024**2,"memory":256*1024**2},
 {"agent_id":ROOT,"owner":"Own Root continuing source remainder192/0 under3a7e; this stage64/256 is inside total256/256 once","disk":192*1024**2,"memory":0}]
stage.assignment("peers",repr(stagePeers),"current exact source allocations, own64/256 stage plus192/0 remainder")
stagePath=V/"source-stage/source-full-package-freeze-r1.py";stageChain=stage.seal(stagePath)
assert body.s in stage.s and stageChain["originalFunctions"]==8 and all(x["byteExact"] for x in stageChain["functions"])
stageOuter=Derivation(O/"source-stage-template-r1/launch-source-full-package-freeze-r1.py")
stageOuter.change(str(B/"pdf-shared-documents-core18-native-preparation-r1/source-stage-template-r1"),str(V/"source-stage"),"own GCP stage namespace")
stageOuter.change("67ce0eb13f78c4a928a52c43c515df98a32a8ac72b2d73fd0349d0426063d09a",sha(plans[stagePath]),"actual complete new stage body hash")
stageOuter.all(OLDPHASE,PHASE,"own stage transport schema")
stageOuter.change("9585573de71ff804c0f8ac39e442761c23e2340a",SOURCE,"current fixed Topic/source-study product")
stageOuterPath=V/"source-stage/launch-source-full-package-freeze-r1.py";stageOuterChain=stageOuter.seal(stageOuterPath)
assert stageOuterChain["originalFunctions"]==4 and all(x["byteExact"] for x in stageOuterChain["functions"])
nativePath=O/"native-bound-r3/run-shared-documents-core18-mac1-cold-r1.py"
read(nativePath,"b049cc0a87117bf6297cf08b5ac0a5f503b6e13c13da58b8c6fa8e40b2f1603e")
native=Derivation(nativePath)
native.change('COLD_GRANT_SHA256="e6ec8a13cf6846aec4fe5a557eb2358d81841d8df8aff8b5f6eea5f3009cc669"','COLD_GRANT_SHA256="UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_NATIVE_GRANT"',"consumed old grant cannot execute")
stageBindings={"freeze":{"path":"/Users/m1/builds/pinkha-next-255b921a/research-study-core112-preclaim/native-source-freeze-r1.json","bytes":"UNBOUND","sha256":"UNBOUND"},"receipt":{"path":"/Users/m1/builds/pinkha-next-255b921a/research-study-core112-preclaim/source-full-package-freeze-r1.json","bytes":"UNBOUND","sha256":"UNBOUND"},"closure":{"path":"/Users/m1/builds/pinkha-next-255b921a/research-study-core112-preclaim/source-full-package-freeze-r1-independent-closure.json","bytes":"UNBOUND","sha256":"UNBOUND"},"children":"UNBOUND","observations":"UNBOUND","closureChildrenField":"UNBOUND"}
native.assignment("SOURCE_STAGE_BINDINGS",repr(stageBindings),"actual future original source stage/closure entirely UNBOUND")
native.all(OLDPHASE,PHASE,"new own cold phase/path/schema")
native.change('source="9585573de71ff804c0f8ac39e442761c23e2340a"','source="'+SOURCE+'"',"current full product source")
native.assignment("apps","[root/name for name in "+repr(scope["apps"])+"]","seven exact original consumer grammar inputs")
native.all("Original full PinkhaKit Core18","Original full PinkhaKit Core112","matching genuine phase label, including lifecycle observers")
native.change('sourceStage["sourceCount"]==302 and sourceStage["sourceBytes"]==3670768 and sourceStage["originalContractsCount"]==6','sourceStage["sourceCount"]==313 and sourceStage["sourceBytes"]==3917396 and sourceStage["originalContractsCount"]==26',"current complete stage cardinality")
native.change('sourceFreeze["sourceCount"]==len(sourceFreeze["sourceGitBindings"])==302 and sourceFreeze["sourceBytes"]==3670768 and sourceFreeze["originalContractsCount"]==len(sourceFreeze["originalContracts"])==6','sourceFreeze["sourceCount"]==len(sourceFreeze["sourceGitBindings"])==313 and sourceFreeze["sourceBytes"]==3917396 and sourceFreeze["originalContractsCount"]==len(sourceFreeze["originalContracts"])==26',"current complete freeze cardinality")
oldAssertions='\n'.join([l for l in native.s.splitlines() if l.startswith('assert len(before)==int("302")') or l.startswith('assert before["Modules/PinkhaKit/') and any(t in l for t in ("PinkhaResearchSharedDocuments.swift","PinkhaResearchSharedDocumentsTests.swift","PinkhaResearchSharedDocumentsRetryTests.swift"))])+"\n"
assert oldAssertions.count("\n")==4
newAssertions='assert len(before)==int("313")\n'+"\n".join('assert before['+json.dumps(k)+']["sha256"]=='+json.dumps(v["sha256"]) for k,v in sorted(scope["expected"].items()))+"\n"
native.change(oldAssertions,newAssertions,"all26 actual current complete scope guards, no weakened old target fixture")
classes=[x[0] for x in mm["fixtureFiles"]];pattern="(?:"+"|".join(classes)+")"
native.all("PinkhaResearchSharedDocuments(?:Retry)?Tests",pattern,"exact12 genuine original XCTest class filter and counters")
native.change('"dispatchNote":"Original SharedDocuments candidate Core18: all eight unchanged original methods and ten new retry methods in the whole original package. All canonical identities, complete capture payloads, coverage, failure, cancellation, stale token and fresh opening witnesses remain unchanged. The three original App consumers receive syntax parsing only; mounted App, provider RPC, devices and TestFlight are NOT_RUN."','"dispatchNote":"Original current Research Study Core112: all112 genuine methods in12 exact original fixtures in the complete original package. Canonical identities, complete hidden/captured payloads, ordering, coverage, failure, cancellation, single-use/stale tickets, editor dismissal and fresh-opening witnesses remain unchanged. Seven original App consumers receive syntax parsing only; mounted App, provider RPC, devices and TestFlight are NOT_RUN."',"truthful current acceptance scope")
oldPrior=next(l.strip() for l in native.s.splitlines() if '"priorAttempt":' in l)
newPrior='"priorAttempt":"Fresh Root Research Study Core112 route derived from the immutable original Core18 cold controller and separately accepted strict parser. All original historical warm/cold workspaces, failures, grants and evidence remain retained and are never replayed."}'
native.change(oldPrior,newPrior,"retain consumed original Core18 history without replay")
oldAnn=next(n for n in ast.parse(native.s).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="announced" for t in n.targets))
ls=native.s.splitlines(keepends=True);oldAnnText="".join(ls[oldAnn.lineno-1:oldAnn.end_lineno])
ann=[
 ("Root current source256/256 under3a7e; separate proposed native2560/2048 is UNBOUND",256,256,2,ROOT),
 ("Engine current source64/256 under3a7e; Native0; physical originals retained",64,256,4,"agent-e5f3e53795564c35a8d9e0db3f7368b4"),
 ("PDF current source160/256 under3a7e; Native0; own DOCX20 preparation remains separate",160,256,4,"agent-8af61d3d52e94198b2d2a0e250635bbb"),
 ("Research current source64/256 under3a7e; Native0; product/cache ownership retained",64,256,2,"agent-30674a23edc04dc3b3771c6d255c64dd")]
newAnn="announced=[\n"+",\n".join(" "+repr({"owner":label,"disk":disk*1024**2,"memory":mem*1024**2,"processes":proc})[:-1]+',"matches":peer_matches('+repr(aid)+")}" for label,disk,mem,proc,aid in ann)+"\n]\n"
native.change(oldAnnText,newAnn,"current four original identities and source budgets; no Native grant reuse")
authorityLine=next(l for l in native.s.splitlines() if '"authority":"UNBOUND original SharedDocuments Core18 candidate source proposal.' in l)
newAuthority='     "authority":"UNBOUND original Research Study Core112 source preparation. Current3a7e0cc00d515a39fff3a116dd54394b3f1f6b44db607bdcf36e3d2c710f3781 binds Root256/256, Engine64/256, Research64/256 and PDF160/256. Source-stage and one-use Native grants remain UNBOUND. Proposed ownNative2560/2048 is not currently allocated. All original live-plus-max-difference, unknown-owner, OS and runtime resource guards remain unchanged."}'
native.change(authorityLine,newAuthority,"no claimed current native forecast")
native.change('"agent_id":"agent-8af61d3d52e94198b2d2a0e250635bbb","conversation_id":','"agent_id":"'+ROOT+'","conversation_id":',"actual Root native lease owner")
native.change('"run":"chat-f4487ab8e6b34c8dabbdda5d676e76ed"','"run":"'+RUN+'"',"actual Root native run")
native.change('owner={"schema":"pinkha-heading-original-cold-owner/1","agent_id":"agent-8af61d3d52e94198b2d2a0e250635bbb",','owner={"schema":"pinkha-heading-original-cold-owner/1","agent_id":"'+ROOT+'",',"actual Root cold materialization owner")
native.change("assert len(package_rows)==299 and len(before)==302","assert len(package_rows)==306 and len(before)==313","all306 original package bodies and313 full inputs")
oldGrammar=next(l for l in native.s.splitlines() if l.startswith('receipt["appGrammarNote"]='))
native.change(oldGrammar,'receipt["appGrammarNote"]="Seven exact original Research App consumers receive syntax parsing only: Editors, QuestionReviewView, QuestionStudyView, SourceQuestionsView, TopicQuestionsView, WorkspaceModel and WorkspaceView. No App typecheck, mounted editor/RTL/navigation, provider authorization/RPC, device or TestFlight acceptance is inferred. All112 methods execute in the whole original package."',"seven original grammar consumers, no App claim")
native.assignment("testFiles",repr([tuple(x) for x in mm["fixtureFiles"]]),"twelve complete original fixtures and genuine per-file counts")
native.change("assert len(expectedNames)==len(set(expectedNames))==18","assert len(expectedNames)==len(set(expectedNames))==112","unchanged exact method-set gate at112")
parserPath=O/"parser-r3-observed-shared18-boundary/strict-original-interleaving-fragment-r3.py"
parser=read(parserPath,"db0dee09dfaef07308646a66205b943877ca7555e767d32aae06e422b0b26b36").decode()
begin=native.s.index("# Preserve the physical log; normalize only the exact observed SwiftPM interleaving.")
end=native.s.index('logText=strictLogView.decode("utf-8")',begin)+len('logText=strictLogView.decode("utf-8")\n')
native.change(native.s[begin:end],parser,"exact separately accepted original strict three-profile parser db0; raw/counters/failures retained")
native.change('"Executed 18 tests, with 0 failures"','"Executed 112 tests, with 0 failures"',"same exact runtime summary predicate for112")
oldBoundary=next(l for l in native.s.splitlines() if l.startswith('receipt["qualificationBoundary"]='))
native.change(oldBoundary,'receipt["qualificationBoundary"]="Exactly112 genuine original Research XCTest methods in12 complete fixed fixtures from current8f9: original102 plus10 Topic study additions, including prior82 Source study and immediate30 Topic tests. The full original package and all original failure/cancellation/editor/hidden authority predicates remain unchanged. Mounted App, actual provider authorization/RPC, devices, SwiftUI/RTL interaction and TestFlight remain NOT_RUN."',"truthful component qualification boundary")
newNativePath=V/"native/run-research-study-core112-mac1-cold-r1.py"
nativeChain=native.seal(newNativePath)
assert nativeChain["originalFunctions"]==35
changed=[x["name"] for x in nativeChain["functions"] if not x["byteExact"]]
assert set(changed)<= {"exception_hook","launch_owned","cold_materialize_original_package","cold_allocated_snapshot"},changed
assert parser in native.s
for guard in ["COLD_PHASE_SECONDS=1200","COLD_RESOLVE_SECONDS=180","COLD_TEST_SECONDS=600","COLD_DISK=2560*1024**2","COLD_BUILD_DISK_STOP=2048*1024**2","COLD_MEMORY=2048*1024**2"]:
 assert native.s.count(guard)==1
originalSpecPath=O/"native-bound-r3/native-spec-shared-documents-core18-cold-r1.json"
originalSpec=data(originalSpecPath)
assert sha(seen[str(originalSpecPath)])=="82bf0c3e908d1246a5bc966b2c3a8cf56dbf7aa1f00854ad62cc793d1b5d273c"
spec={"schema":"pinkha.root.original-research-study112-source-native-proposal/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source":SOURCE,"task":"1221303401646437","sourceOwner":ROOT,"run":RUN,"conversation_id":CONV,"executionAllowed":False,"sourceStageGrant":"UNBOUND","nativeGrant":"UNBOUND","actualSourceStage":stageBindings,"currentRole":row(CURRENT),"currentRootSourceMiB":[256,256],"sourceStageWithinRootMiB":[64,256],"rootContinuingSourceRemainderMiB":[192,0],"currentTeamSourceMiB":[544,1024],"nativeFutureCurrentlyAllocatedMiB":[0,0],"proposedNativeMiB":[2560,2048],"originalLimits":{"phaseSeconds":1200,"resolveSeconds":180,"testSeconds":600,"activeBuildDiskStopBytes":2048*1024**2,"nativeDiskBytes":2560*1024**2,"nativeMemoryBytes":2048*1024**2,"sourceStageSeconds":150,"sourceTransportWaitSeconds":180,"sourceTransportAlarmSeconds":210,"nativeTransportWaitSeconds":1500,"nativeTransportAlarmSeconds":1530},"workspace":"/Users/m1/builds/pinkha-next-255b921a/research-study-core112","newNativeRoot":"/Users/m1/builds/pinkha-next-255b921a/research-study-core112-native","newEvidence":"/Users/m1/builds/pinkha-next-255b921a/research-study-core112-native/mac1-research-study-core112-cold-r1","sourceStage":row(stagePath,plans[stagePath]),"stageLauncher":row(stageOuterPath,plans[stageOuterPath]),"runner":row(newNativePath,plans[newNativePath]),"originalController":row(nativePath),"originalStrictParser":row(parserPath),"currentFullPackageMap":row(I/"current-original-full-package-git-map-r1.json"),"currentScopeAndContracts":row(I/"current-original-26-scope-and-contracts-r1.json"),"originalMethodMap":row(I/"current-original-core112-method-map-r1.json"),"sourceCount":313,"sourceBytes":3917396,"packageFiles":306,"supplementalContracts":26,"grammar":scope["apps"],"sourceClasses":classes,"expectedMethods":mm["expectedMethods"],"nativeFilter":r"\b"+pattern+r"\b","dependency":"fc4b0aca347e6ad9f9172231b3f06d0fba184fea","dependencyFiles":417,"jobs":1,"wholeOriginalPackage":True,"fixtureAdaptations":False,"rawLogsMustRemainByteExact":True,"nativeAcceptancePredicate":"Original exit0 plus exact complete started and passed counters plus exact Executed112/0failure summary; no missed methods or skips admitted.","nativeAcceptance":"NOT_RUN","appGrammarAcceptance":"NOT_RUN","wholeAppAcceptance":False,"independentPeer":"PENDING","freshMacOwnershipAndCapacity":"NOT_PERFORMED","allPhysicalAndForeignOwnershipRetained":True,"noMacOrNativeActionByThisPreparation":True,"historicalOriginalSpecification":originalSpec,"historicalOriginalSpecificationDescriptor":row(originalSpecPath),"historicalSpecificationIsNotExecutionAuthority":True,"previousConsumedGrantCannotBeReused":"e6ec8a13cf6846aec4fe5a557eb2358d81841d8df8aff8b5f6eea5f3009cc669","orderedNext":["Independent original source review","Fresh exact ownership and role/source-stage allocation","Separate original source stage, complete terminal and closure","Bind actual source outputs and current native allocation into isolated execution controls","Separate one-use original Core112 native grant and actual result qualification"]}
specPath=V/"native/native-spec-research-study-core112-cold-r1.json";plans[specPath]=dump(spec)
assert json.loads(plans[specPath])["historicalOriginalSpecification"]==originalSpec
remote=Derivation(O/"native-transport-bound-r3/shared-documents-core18-native-remote-dispatch-r1.py")
remote.all("e6ec8a13cf6846aec4fe5a557eb2358d81841d8df8aff8b5f6eea5f3009cc669","UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_NATIVE_GRANT","never replay consumed native grant")
remote.all(OLDPHASE,PHASE,"own native remote namespace")
remote.all("b049cc0a87117bf6297cf08b5ac0a5f503b6e13c13da58b8c6fa8e40b2f1603e",sha(plans[newNativePath]),"exact new complete controller binding")
remote.all("82bf0c3e908d1246a5bc966b2c3a8cf56dbf7aa1f00854ad62cc793d1b5d273c",sha(plans[specPath]),"exact new complete native specification binding")
remote.change("9585573de71ff804c0f8ac39e442761c23e2340a",SOURCE,"current complete product source")
remotePath=V/"native-transport/research-study-core112-native-remote-dispatch-r1.py";remoteChain=remote.seal(remotePath)
outer=Derivation(O/"native-transport-bound-r3/launch-shared-documents-core18-native-r1.py")
outer.change("e6ec8a13cf6846aec4fe5a557eb2358d81841d8df8aff8b5f6eea5f3009cc669","UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_NATIVE_GRANT","source-only native transport refusal")
outer.change(str(B/"pdf-shared-documents-core18-native-preparation-r1/native-transport-bound-r3"),str(V/"native-transport"),"own GCP native transport namespace")
outer.all(OLDPHASE,PHASE,"own original native transport files/schema")
outer.change("ea5b6122131916185bdf04e8e0f6a7c8a778f992d136f1f9dca97927820be210",sha(plans[remotePath]),"actual exact new remote dispatch hash")
outer.change("9585573de71ff804c0f8ac39e442761c23e2340a",SOURCE,"current product source")
outerPath=V/"native-transport/launch-research-study-core112-native-r1.py";outerChain=outer.seal(outerPath)
assert outerChain["originalFunctions"]==4 and all(x["byteExact"] for x in outerChain["functions"])
assert not re.fullmatch(r"[0-9a-f]{64}","UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_NATIVE_GRANT")
for p,b in list(seen.items()):assert read(p)==b
V.mkdir()
for p,b in plans.items():
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open("xb") as f:f.write(b)
 assert p.read_bytes()==b
proof={"schema":"pinkha.root.original-core112-source-complete-inverse-and-conservation/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source":SOURCE,"owner":ROOT,"conversation":CONV,"run":RUN,"allOriginalInputs":[row(p) for p in sorted(seen)],"allOriginalInputsStable":True,"allDerivedFiles":[row(p,b) for p,b in plans.items()],"chains":chains,"allSixSourceChainsWholeInverseByteExact":True,"chainCount":len(chains),"originalNativeFunctions":35,"nativeFunctionsWithOnlyExplicitCurrentBindings":changed,"nativeOtherFunctionsByteExact":35-len(changed),"allEightStageFunctionsByteExact":True,"allFourStageTransportFunctionsByteExact":True,"allFourNativeTransportFunctionsByteExact":True,"original35NativeControlAlgorithmsRetained":True,"originalStrictParserDb0ByteExact":True,"originalNativeLimitsUnchanged":True,"currentFullOriginalPackageCount":306,"currentFullInputCount":313,"currentSourceBytes":3917396,"originalContractCount":26,"exactFixtureCount":12,"exactMethodCount":112,"newSourceGrantGuardAdded":True,"allExecutionBindingsUnbound":True,"historicalOriginalSpecPreservedUnchangedAsJSON":True,"historicalOriginalSpecByteSource":row(originalSpecPath),"nativeInvocations":0,"MacInvocations":0,"SwiftInvocations":0,"productEdits":0,"physicalOrForeignOwnersReleased":False,"wholeAppAccepted":False}
proofPath=V/"whole-original-core112-source-inverse-and-conservation-r1.json"
with proofPath.open("xb") as f:f.write(dump(proof))
entry={"schema":"pinkha.root.original-core112-source-entry/1","source":SOURCE,"task":"1221303401646437","owner":ROOT,"conversation":CONV,"run":RUN,"state":"SOURCE_WRITTEN_PENDING_INDEPENDENT_REVIEW; NO_MAC_OR_NATIVE_AUTHORITY","originalController":row(nativePath),"originalStage":row(originalStage),"originalStrictParser":row(parserPath),"currentRole":row(CURRENT),"sourceStage":row(stagePath),"stageBody":row(V/"source-stage/source-full-package-freeze-r1-body.py"),"stageLauncher":row(stageOuterPath),"nativeController":row(newNativePath),"nativeSpec":row(specPath),"remoteDispatch":row(remotePath),"nativeLauncher":row(outerPath),"fullInverse":row(proofPath),"packageMap":row(I/"current-original-full-package-git-map-r1.json"),"methodMap":row(I/"current-original-core112-method-map-r1.json"),"scope":row(I/"current-original-26-scope-and-contracts-r1.json"),"counts":{"package":306,"allInputs":313,"bytes":3917396,"contracts":26,"appGrammar":7,"fixtures":12,"methods":112},"helpers":{"native":35,"nativeBindingOnlyChanges":changed,"stageExact":8,"stageTransportExact":4,"nativeTransportExact":4},"execution":"NOT_RUN","independentPeer":"PENDING","grants":"ALL_NEW_EXECUTION_BINDINGS_UNBOUND; OLD_CORE18_AND_R6_GRANTS_CONSUMED","currentRootSourceMiB":[256,256],"newNativeMiB":[0,0],"publication":"PENDING"}
ep=V/"SOURCE_ENTRY_R1.json"
with ep.open("xb") as f:f.write(dump(entry))
print(json.dumps({"entry":row(ep),"conservation":row(proofPath),"sourceFiles":[row(p,b) for p,b in plans.items()],"chains":len(chains),"nativeFunctions":35,"nativeFunctionsWithOnlyBindings":changed,"scopeCounts":entry["counts"],"allRuntime":"NOT_RUN","allNewExecutionBindings":"UNBOUND"}))
