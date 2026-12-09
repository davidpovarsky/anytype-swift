import ast, datetime, hashlib, json, pathlib, resource, shutil
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
D=B/"native-capacity-evidence-r3"
P=B/"root-research-study-original-core112-preparation-r1"
W=D/"core112-source-stage-r3-template"
T=P/"source-template-r2/source-stage"
U=P/"source-terminal-template-r2"
OWN="agent-0db136745c644c7385a477fb533ca4a9"
ROOT="agent-47d24eb4e77347f6a89ad79ed46edd17"
NOW=datetime.datetime.now(datetime.timezone.utc).isoformat()
def binding(p):
 b=p.read_bytes()
 return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def read_checked(p,sha,size=None):
 b=p.read_bytes()
 assert hashlib.sha256(b).hexdigest()==sha,(str(p),"SHA256")
 if size is not None:assert len(b)==size,(str(p),"bytes")
 return b
def functions(s):
 lines=s.splitlines(keepends=True)
 nodes=[n for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
 assert len({n.name for n in nodes})==len(nodes)
 return {n.name:"".join(lines[n.lineno-1:n.end_lineno]) for n in nodes}
def assignment(s,name):
 ns=[n for n in ast.walk(ast.parse(s)) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
 assert len(ns)==1,(name,len(ns))
 return ns[0]
def wire(s,start,end):
 assert s.count(start)==s.count(end)==1
 return s[s.index(start):s.index(end)+len(end)]
class Change:
 def __init__(self,p,sha,size):
  self.path=p;self.original=read_checked(p,sha,size).decode();self.text=self.original;self.operations=[]
 def replace(self,old,new,count):
  assert old!=new and self.text.count(old)==count,(old[:180],self.text.count(old),count)
  offsets=[];i=0
  while True:
   i=self.text.find(old,i)
   if i<0:break
   offsets.append(i);i+=len(old)
  for i in reversed(offsets):
   self.text=self.text[:i]+new+self.text[i+len(old):]
   self.operations.append({"offset":i,"old":old,"new":new})
 def verified(self):
  if not self.path.name.endswith("-body.py"):ast.parse(self.text)
  value=self.original
  for o in self.operations:
   i=o["offset"];assert value[i:i+len(o["old"])]==o["old"]
   value=value[:i]+o["new"]+value[i+len(o["old"]):]
  assert value==self.text
  for o in reversed(self.operations):
   i=o["offset"];assert value[i:i+len(o["new"])]==o["new"]
   value=value[:i]+o["old"]+value[i+len(o["new"]):]
  assert value==self.original
 def write(self,p):
  self.verified()
  assert not p.exists()
  p.write_text(self.text)
  return {"original":binding(self.path),"candidate":binding(p),"operations":self.operations,"wholeForwardEqual":True,"wholeInverseEqual":True}
assert not W.exists(),"Immutable R3 destination must not already exist"
stage=Change(T/"source-full-package-freeze-r2.py","32f847da63fd30c8026d24a3fe294b6a014b99465f2ef29d77487f9c2dd12f48",94257)
body=Change(T/"source-full-package-freeze-r2-body.py","b364a99b84d90c5c7e334ddc9e16ce45850de585981fb913b8c5c504b498bb52",8688)
launch=Change(T/"launch-source-full-package-freeze-r2.py","0532afb6d3db33d4a77b5a4858e0356165c0e2f4d682de30f2e622617330e452",5765)
reader=Change(U/"source-independent-read-r2.py","f53f9019317f4c6ed87923104e3a02dc5d6eaadd7e56b7ef82564c2be3cae268",7375)
outer=Change(U/"launch-source-independent-read-r2.py","b22dcb3c16c380147e9f96ebea28139e5913a8787ada93f7a53d9c70c7f1dfe3",8326)
role=B/"current-native-role-dispositions-20261208-0724-r1/root-current-source-role-after-bookmark15-r6-qualified-r1.json"
read_checked(role,"3a7e0cc00d515a39fff3a116dd54394b3f1f6b44db607bdcf36e3d2c710f3781",5284)
sdk=B/"root-exact-sdk28e1-completed-phase-disposition-r1/ROOT_EXACT_PHASE_DISPOSITION_R2.json"
s=json.loads(read_checked(sdk,"ca217ee7fd081a12947f245a92e5948f385c3354c6d099cbba8fe020d96e79ef",4565))
assert s["result"]=="EXACT_COMPLETED_28E1_PHASE_DISK5_AND_ROOT_ONLY_RAM_PLANNING4_RETIRED"
assert s["exactExecution"]=="local-68cdedab-6150-4aba-89f0-816744bbb80b" and s["exactControl"]=="ab286a5110145dd140c83ac7c354b63bc64f87bf"
assert s["actualTerminal"]["phase"]=="COMPLETE" and s["actualTerminal"]["owned_command_groups_drained"]
assert s["noOwnerWideRelease"] and s["allFilesLeasesAndOwnershipRetained"] and s["newConservativeSDKMetadataPlanningMiB"]==[64,256]
old_attempts=[]
for rel,sha in [
 ("source-stage-bound-r1/source-full-package-freeze-r1.NO_DISPATCH.private.json","ef145f0e11ea6fbe16271e45b1ec97d23f720c89d9a80e21ded09ff63c966116"),
 ("source-stage-bound-r2/source-full-package-freeze-r2.NO_DISPATCH.private.json","1bee8bd78b96805adb93b1a6f1d30526fb12a69aeb1137900bb65052eaffb673")]:
 p=P/rel;r=json.loads(read_checked(p,sha))
 assert r["status"]=="NO_DISPATCH" and r["sourcePrepared"] is False
 old_attempts.append(binding(p))
inbox=D/"source-r3-preauthor-inbox-1796785556.private.json"
messages=json.loads(read_checked(inbox,"e1a2268dca406bcfd3395e8615da0d711ac09a1a1eb8f0fd9be0ee625dc016a9",17541))["messages"]
ids={m["id"]:m for m in messages}
assert ids["msg-03099981f5c8496681bb9879072188a0"]["sender"]=="agent-c4a76f68b06b4b41925203b8571c99aa"
assert ids["msg-e2e5f3aa06c644249ef0ce101fe6e7ac"]["sender"]=="agent-3a8441596cd949fbb0e97afcb4182284"
assert ids["msg-be7beb2bc99249be8f450dab9dee2580"]["sender"]=="agent-3a8441596cd949fbb0e97afcb4182284"
C=pathlib.Path("/mnt/development/projects/gsd-lorvex-final-c301f032/lorvex-private-apple-suite-fixture-validation-c301f032/final4da-locale-execution-r1/actual-locale-r1")
cloud_expected={
 "index.json":(2902,"88d84a23f8d6f9dcf5da0aae9ae7fe67f246ce8fae14f24b77f065c869395da5"),
 "canonical-locale-release.json":(112,"666003367840d74e96e076c84fc36d1947da02e6d38a48e81d854c5fc467f6e0"),
 "locale-result.json":(136300,"e181cf3c8cea80d9e3c8fdf0645a258f519fb2288db07524545a207681a3a3b5"),
 "locale-physical-closure.json":(51668,"b3503fe82e7b34156d7317b8720fed49f264aa02cf202eab35915b0b17c1fc8f"),
 "locale-case-evidence.json":(52194,"7e39e9456a0c08be0678b7574ec998354030f987dcef01e000e346949032e1e0"),
 "original-build-strict-localization-locale.log":(22570,"e19655f202b0d16ec6a4067a91450d5ca806e4a26a27a51a6f4fc8de26172f82")}
cloud_raw={name:read_checked(C/name,sha,size) for name,(size,sha) in cloud_expected.items()}
index=json.loads(cloud_raw["index.json"]);actual=json.loads(cloud_raw["locale-result.json"]);physical=json.loads(cloud_raw["locale-physical-closure.json"]);cases=json.loads(cloud_raw["locale-case-evidence.json"])
assert json.loads(cloud_raw["canonical-locale-release.json"])["id"]=="msg-03099981f5c8496681bb9879072188a0"
for row in index["files"]:
 assert row["bytes"]==len(cloud_raw[row["name"]]) and row["sha256"]==hashlib.sha256(cloud_raw[row["name"]]).hexdigest()
assert actual["owner"]=="agent-c4a76f68b06b4b41925203b8571c99aa" and actual["phase"]=="locale"
assert actual["sourceSHA"]==physical["sourceSHA"]=="4da800bb78d2ee55ea056bba15f910a34b4a9dee"
assert actual["controllerSHA256"]==physical["producerControllerSHA256"]=="2ee9ba64101aef570cd573a07012118e46bc2699f997e366edf6337b6bbdebc1"
assert physical["receiptSHA256"]==cloud_expected["locale-result.json"][1]
assert actual["result"]==physical["originalResult"]=="ORIGINAL_LOCALE68_METHODS82_LEAVES_PASS"
assert actual["runtimeComplete"] and actual["originalScriptExit"]==physical["originalScriptExit"]==0
assert actual["incompleteOwnedGroup"] is None and physical["incompleteOwnedGroup"] is None
assert physical["result"]=="READ_ONLY_PHYSICAL_CLOSURE_PASS" and physical["state"]=="MCP_WARM_PHASE_PHYSICALLY_CLOSED"
assert all(physical[k] is True for k in ["allCommandGroupsNaturallyClosed","allLocksAvailable","allRecordedPIDsAndPGIDsAbsentTwice"])
assert len(actual["commands"])==physical["producerCommandCount"]==100 and len(physical["commands"])==19
for result in [actual,physical]:
 for command in result["commands"]:
  close=command["ownedGroupCleanup"]
  assert command["exit"]==0 and command["timedOut"] is False
  assert close["pgid"]==command["pid"] and close["groupClosed"] and close["groupPresentBefore"] is False
  assert close["leaderExitBefore"]==close["leaderExitAfter"]==0 and close["signals"]==[]
 assert len(result["locks"])==len(result["locksReleased"])==6
 assert set(r["path"] for r in result["locks"])==set(result["locksReleased"])
assert actual["controllerPID"]==44215 and len(physical["observations"])==2
pids={command["pid"] for command in actual["commands"]};assert len(pids)==100
for observation in physical["observations"]:
 assert observation["controllerPID"]==44215 and observation["controllerAbsent"] is True and not observation["exactControllerArgvMatches"]
 assert {r["pid"] for r in observation["owned"]}==pids and len(observation["owned"])==100
 assert all(r["processAbsent"] is True and r["groupAbsent"] is True for r in observation["owned"])
assert actual["finishedUTC"]<physical["observations"][0]["atUTC"]<physical["observations"][1]["atUTC"]<=physical["finishedUTC"]
assert cases["rawLogSHA256"]==cloud_expected["original-build-strict-localization-locale.log"][1] and cases["passed"] and cases["liveRunLifecycleComplete"]
assert cases["actualStartedMethods"]==cases["actualPassedMethods"]==68 and cases["sourceLeafInvocationCount"]==82
assert cases["actualStartedParameterTuples"]==20 and cases["actualFailedMethods"]==cases["actualIssues"]==0
cloud_proof={"schema":"pinkha-original-cloud-exact-locale-phase-closure-intake/1","atUTC":NOW,"reader":OWN,
 "completeOriginals":[binding(C/name) for name in cloud_expected],"authenticReleaseMessage":"msg-03099981f5c8496681bb9879072188a0",
 "exactOwner":actual["owner"],"exactPhase":"locale","exactSource":actual["sourceSHA"],"controllerSHA256":actual["controllerSHA256"],"controllerPID":44215,
 "actualTerminal":actual["result"],"finishedUTC":actual["finishedUTC"],"physicalClosure":physical["result"],"physicalFinishedUTC":physical["finishedUTC"],
 "completeProducerCommands":100,"completeObserverCommands":19,"all119GroupsNaturalZeroAndClosed":True,"both100RecordedPIDAndGroupObservationsAbsent":True,"sixLocksReleased":True,
 "originalScopedTests":{"started":68,"passed":68,"leafInvocations":82,"parameterTuples":20,"failed":0,"issues":0},
 "forecastDisposition":"Retire only the exactly closed locale 5 GiB future disk and Root's provisional 4 GiB RAM planning cushion. Neither is an owner-wide release; the 4 GiB RAM was never owner-issued.",
 "replacementRootMetadataPlanningMiB":[64,256],"canonicalLeasesAndCustodyUnchanged":True,
 "futureCloudUnfiltered10_25GiB":"UNADMITTED; separate future phase, not an active commitment in these originals",
 "limitations":["Archived original phase evidence; no fresh process observation by this reader.","Known exact producer command scopes only; no arbitrary descendant or owner-wide absence claim.","All newer commitments and live canonical accounting still required before Root binding."],
 "MacCommands":0,"NativeInvocations":0}
cherri=pathlib.Path("/mnt/development/projects/agent-evidence/cherri-native-recovery-870a6508/qa/HANDOFF-MAC1-BFT04B-EXPORT04B.json")
read_checked(cherri,"72606e60d03bbab1c7f7b55eeac4d5a9fd3e0606db1a0b8672951969050c3871",4686)
peer_node=assignment(stage.text,"peers")
old_peers=ast.literal_eval(peer_node.value);assert len(old_peers)==10
assert [row["agent_id"] for row in old_peers[:4]]==["agent-8af61d3d52e94198b2d2a0e250635bbb","agent-e5f3e53795564c35a8d9e0db3f7368b4","agent-30674a23edc04dc3b3771c6d255c64dd",ROOT]
MiB=1024**2;GiB=1024**3
foreign=[
 {"agent_id":"agent-f5724387f4174901abab27cb1368652b","owner":"SDK exact ended 28e1 ab286/68cded phase qualified by Root ca217: only phase disk5 and Root RAM4 retired; Root metadata64/256 planning, NOT owner budget or owner-wide release; all canonical/new phases additive","disk":64*MiB,"memory":256*MiB},
 {"agent_id":"agent-3a8441596cd949fbb0e97afcb4182284","owner":"VReader fresh BFT e2e5 exact 2GiB/3GiB forecast retained conservatively; later be7beb release received but full a4b535/f002 original closure not yet qualified in this template; old e9daf withdrawal not additive; future phases still separate","disk":2*GiB,"memory":3*GiB},
 old_peers[6],
 old_peers[7],
 old_peers[8],
 {"agent_id":"agent-0a4c9cd75a24461a93dfcc444ea6f39f","owner":"LorvexRoot exact Mac1 1.5/1 phase closed by authentic d733 and physical8a18; Root metadata64/256 planning retained; new Oracle1/1 GET987dea is separate host and no Mac phase; all canonical/new Mac commitments additive","disk":64*MiB,"memory":256*MiB},
 {"agent_id":"agent-43b33aa057a643da86449ffd29b0c402","owner":"LorvexNative exact Mac1 static1 ended by authentic1b011 and original9ef8 closure; Root metadata64/256 planning retained; future BFT8 remains unadmitted; no owner-wide/custody/lease release","disk":64*MiB,"memory":256*MiB},
 {"agent_id":"agent-c4a76f68b06b4b41925203b8571c99aa","owner":"Cloud exact locale5 phase e181/b350 and authentic030999 closed; only ended locale5 and Root provisional RAM4 retired; Root metadata64/256 planning retained, NOT owner RAM budget; later unfiltered10.25 unadmitted and every newer commitment must be counted","disk":64*MiB,"memory":256*MiB},
 {"agent_id":"agent-b467695f097a483b80fa017c6df5d4d3","owner":"Cherri exact export0.4/0.5 phase released17f77 with terminal26685 physical7400 and complete original handoff72606; Root metadata64/256 planning retained; separate legacy870a0.8/3 and other Cherri owner/canonical leases untouched; Mac2 transport separate","disk":64*MiB,"memory":256*MiB}
]
new_peers=old_peers[:4]+foreign
assert len(new_peers)==13 and len({r["agent_id"] for r in new_peers})==13
old_cfg=json.loads(ast.literal_eval(assignment(stage.text,"CFG").value.args[0]))
stage.replace("UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R2","UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R3",1)
stage.replace("pre=root/'research-study-core112-preclaim-r2'","pre=root/'research-study-core112-preclaim-r3'",1)
stage.replace("receiptPath=pre/'source-full-package-freeze-r2.json'","receiptPath=pre/'source-full-package-freeze-r3.json'",1)
stage.replace(ast.get_source_segment(stage.original,peer_node.value),repr(new_peers),1)
new_cfg=json.loads(ast.literal_eval(assignment(stage.text,"CFG").value.args[0]))
assert {k:v for k,v in old_cfg.items() if k!="allocationSHA"}=={k:v for k,v in new_cfg.items() if k!="allocationSHA"}
assert new_cfg["allocationSHA"]=="UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R3"
assert new_cfg["source"]=="8f9a623294a98d8f1779e1c0ba721e0eebd84651"
assert len(new_cfg["trackedInputs"])==313 and len(new_cfg["apps"])==7 and len(new_cfg["contracts"])==len(new_cfg["expected"])==26
assert new_cfg["sourceBudget"]==64*MiB and new_cfg["memoryBudget"]==256*MiB
assert body.text==body.original and body.text in stage.original and body.text in stage.text
assert functions(stage.text)==functions(stage.original) and list(functions(stage.text))==["save","closure","stop","command","interrupted","amount","device","growth"]
assert ast.get_source_segment(stage.original,assignment(stage.original,"memoryKeys"))==ast.get_source_segment(stage.text,assignment(stage.text,"memoryKeys"))
assert "estimate_ram_bytes" in ast.literal_eval(assignment(stage.text,"memoryKeys").value)
launch.replace(str(T),str(W/"source-stage"),1)
launch.replace("source-full-package-freeze-r2","source-full-package-freeze-r3",4)
launch.replace(binding(stage.path)["sha256"],hashlib.sha256(stage.text.encode()).hexdigest(),1)
assert functions(launch.text)==functions(launch.original) and len(functions(launch.text))==4
reader.replace("research-study-core112-preclaim-r2","research-study-core112-preclaim-r3",1)
reader.replace("source-full-package-freeze-r2","source-full-package-freeze-r3",2)
assert functions(reader.text)==functions(reader.original) and len(functions(reader.text))==2
outer.replace(str(U),str(W/"source-terminal"),1)
outer.replace("source-independent-read-r2","source-independent-read-r3",4)
outer.replace(binding(reader.path)["sha256"],hashlib.sha256(reader.text.encode()).hexdigest(),1)
outer.replace("source-independent-closure-r2.json","source-independent-closure-r3.json",1)
outer.replace("source-full-package-freeze-r2.json","source-full-package-freeze-r3.json",1)
assert functions(outer.text)==functions(outer.original) and len(functions(outer.text))==4
for obj in [reader,outer]:
 before=ast.literal_eval(assignment(obj.original,"SOURCE_READ_BINDINGS").value);after=ast.literal_eval(assignment(obj.text,"SOURCE_READ_BINDINGS").value)
 assert before==after and len(after)==8 and set(after.values())=={"UNBOUND"}
for obj,start,end in [
 (reader,"# BEGIN original lossless receipt wire encoding","# END original lossless receipt wire encoding"),
 (outer,"# BEGIN bounded original lossless receipt wire decoding","# END bounded original lossless receipt wire decoding")]:
 assert wire(obj.original,start,end)==wire(obj.text,start,end)
for obj in [stage,body,launch,reader,outer]:obj.verified()
protected=[binding(p) for p in [stage.path,body.path,launch.path,reader.path,outer.path,role,sdk,cherri,inbox,P/"source-correction-r1/SOURCE_ENTRY_R3.json",P/"source-correction-r1/native/run-research-study-core112-mac1-cold-r1.py"]]+old_attempts+[binding(C/name) for name in cloud_expected]
(W/"source-stage").mkdir(parents=True)
(W/"source-terminal").mkdir()
chains=[
 stage.write(W/"source-stage/source-full-package-freeze-r3.py"),
 body.write(W/"source-stage/source-full-package-freeze-r3-body.py"),
 launch.write(W/"source-stage/launch-source-full-package-freeze-r3.py"),
 reader.write(W/"source-terminal/source-independent-read-r3.py"),
 outer.write(W/"source-terminal/launch-source-independent-read-r3.py")]
def write_json(name,value):
 p=W/name;assert not p.exists();p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n");return binding(p)
cloud_binding=write_json("EXACT_CLOUD_LOCALE_PHASE_DISPOSITION_R1.json",cloud_proof)
forecast_proof={"schema":"pinkha-original-core112-r3-phase-forecasts/1","atUTC":NOW,"preparer":OWN,"operator":ROOT,
 "phaseOnlySDKDisposition":binding(sdk),"phaseOnlyCloudDisposition":cloud_binding,
 "privatePreauthorInbox":{"bytes":binding(inbox)["bytes"],"sha256":binding(inbox)["sha256"],"readAtEpoch":1796785556,"privateRawNotPublished":True},
 "foreignForecasts":foreign,"originalPinkhaRows":old_peers[:4],
 "VReaderLaterReleasePendingQualification":{"message":"msg-be7beb2bc99249be8f450dab9dee2580","actualSHA256":"a4b5358792e9b3e01124fdb7dd351aa142ca081d1dcb054d770e5cf1c4a937b3","physicalSHA256":"f0024788404c8467bbe247593ef44e0f3f4fbaad2a5894352f012a65f174dc01","reportedNextMetadataMiB":[128,256],"disposition":"RETAIN_2_GIB_3_GIB_UNTIL_COMPLETE_ORIGINAL_QUALIFICATION"},
 "CloudPriorProvisionalPlanning":{"diskGiB":5,"RAMGiB":4,"RAMWasRootOnly":True,"ownerRAMInquiry":"msg-d5cb948dc679404988fca3fd34ccb5d3","disposition":"Only exact closed locale phase supersedes this pre-author planning; original Cloud contract declares disk only; no invented owner RAM bound."},
 "currentRootSourceTotalMiB":[256,256],"thisStageInsideRootTotalMiB":[64,256],"teamSourceTotalMiB":[544,1024],
 "newWorkerMacAllocations":0,"canonicalAccounting":"Every original canonical lease and numeric max-alias calculation retained. Original loop deduplicates only this Pinkha conversation; foreign forecasts remain fully additive, including conservative possible double reservation with canonical records.",
 "unreleasedLegacyRows":["Cherri legacy 870a 0.8 GiB / 3 GiB remains canonical; distinct from closed b467 export.","Actions2085 2 GiB remains canonical; old age or a PID observation is not a release."],
 "freshness":"UNBOUND template only. Root must re-read fresh inbox, HB, original canonical records and actual resource admission before any one-use source grant. No static snapshot is current dispatch permission.",
 "noForeignFileLeaseOrBudgetMutation":True,"noOSSourceNativeOrTimeoutReduction":True,"MacCommands":0,"NativeInvocations":0}
forecast_binding=write_json("CURRENT_FORECAST_PROVENANCE_R3.json",forecast_proof)
assert [binding(pathlib.Path(v["path"])) for v in protected]==protected
proof={"schema":"pinkha-original-core112-source-and-terminal-r3-whole-inverse/1","atUTC":NOW,"preparer":OWN,"operator":ROOT,
 "source":"8f9a623294a98d8f1779e1c0ba721e0eebd84651","chains":chains,
 "allFunctionsByteExact":{"stage":8,"launcher":4,"reader":2,"outer":4},
 "originalBodyExact":{"bytes":8688,"sha256":"b364a99b84d90c5c7e334ddc9e16ce45850de585981fb913b8c5c504b498bb52","embeddedFullBodyExact":True},
 "cfgEqualExceptNewUnboundGrant":True,"terminalAllEightBindingsUnbound":True,"originalGzipWireAndBoundedDecoderByteExact":True,
 "frozenScope":{"inputs":313,"inputBytes":3917396,"packageInputs":306,"appGrammarInputs":7,"contracts":26,"nativeTests":112,"sourceOnly":True},
 "sourceStageMiB":[64,256],"rootTotalMiB":[256,256],"teamSourceMiB":[544,1024],"originalSeconds":{"source":150,"outerWait":180,"outerAlarm":210,"sentinel":240},
 "priorAttempts":old_attempts,"priorGrants":"R1 df240 and R2 fe5 consumed once; both original NO_DISPATCH receipts preserved; neither reauthorized or relabeled.",
 "newGrant":"UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R3",
 "newMacReceiptNamespace":"/Users/m1/builds/pinkha-next-255b921a/research-study-core112-preclaim-r3",
 "sameOriginalWorkspaceRequiresAbsence":"/Users/m1/builds/pinkha-next-255b921a/research-study-core112",
 "sameOriginalParent":{"path":"/Users/m1/builds/pinkha-next-255b921a/excerpt-find","head":"307b962d3c1e3dcd0543b8fdbd61b6147735f366","pinBytes":433,"pinSHA256":"43761d81cbb40922b4534c493581725fd0966f3ec7c15b903eb50cb1f8ced189","unchangedPackagePointers":4},
 "protectedOriginals":protected,"allProtectedOriginalsUnchanged":True,"forecastProvenance":forecast_binding,
 "guardDisposition":"Only exact listed literal replacements, namespace, hashes and phase forecasts. No helper, original admission loop, filesystem/source check, lifecycle, process ownership, lease filter, RAM/disk formula, timeout, target/test selector or source assertion changed.",
 "actualExecution":"GCP source author/AST/full inverse checks only; none of the source-stage, terminal, transport, Native or Swift controllers was executed.",
 "MacCommands":0,"NativeInvocations":0,"SwiftCommands":0,"sourcePrepared":False,"SourceGrantIssued":False,
 "maxAuthorRSSKiB":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
 "verdict":"UNBOUND_ORIGINAL_R3_SOURCE_TEMPLATES_PENDING_INDEPENDENT_REVIEW_AND_FRESH_ROOT_GRANTS"}
assert proof["maxAuthorRSSKiB"]<=128*1024
proof_binding=write_json("whole-original-core112-source-stage-and-terminal-r3-inverse.json",proof)
entry={"schema":"pinkha-original-core112-source-stage-r3-review-entry/1","atUTC":NOW,"preparer":OWN,"operator":ROOT,
 "originalR2SourceEntry":binding(P/"source-template-r2/SOURCE_STAGE_ENTRY_R2.json"),"source":proof["source"],
 "controller":chains[0]["candidate"],"body":chains[1]["candidate"],"launcher":chains[2]["candidate"],"wholeInverse":proof_binding,
 "currentRole":binding(role),"forecastProvenance":forecast_binding,"qualification":proof["verdict"],"MacCommands":0,"NativeAuthorized":False}
stage_entry=write_json("SOURCE_STAGE_ENTRY_R3.json",entry)
terminal_entry=write_json("SOURCE_TERMINAL_ENTRY_R3.json",{"schema":"pinkha-original-core112-source-terminal-r3-review-entry/1","atUTC":NOW,
 "preparer":OWN,"operator":ROOT,"reader":chains[3]["candidate"],"outer":chains[4]["candidate"],"wholeInverse":proof_binding,
 "bindings":"ALL_EIGHT_UNBOUND","prerequisite":"A genuinely SOURCE_PREPARED original R3 receipt, complete frozen source and a distinct one-use Root terminal-read authority. NO_DISPATCH must never enter this success reader.",
 "originalSourceAndContracts":[313,3917396,26],"originalFunctions":[2,4],"originalSeconds":[150,180,210,240],"wireEncodingAndDecodingByteExact":True,
 "MacCommands":0,"NativeAuthorized":False})
readme="""# Original Core112 source-stage R3 and terminal templates

This isolated source proposal preserves the complete original R2 controllers and source body. Root is the sole actual operator. The worker authored and checked these files on GCP; it performed no Mac read, SSH launch, Swift command, Native invocation, source-stage dispatch or grant issuance.

The stage retains all 8 original functions, the source launcher all 4, the terminal reader both functions, and the terminal outer launcher all 4. The full 8,688-byte source body is byte exact and remains embedded in the stage. Every code change is listed with a whole-file forward/inverse proof. All 313 original inputs, 306 package inputs, 7 App grammar inputs, 26 contracts and the 112-test Native scope remain unchanged. Actual Native acceptance is pending.

R1 and R2 remain genuine NO_DISPATCH outcomes with consumed grants. R3 has a new preclaim/receipt namespace and a new UNBOUND source grant. The reader and outer launcher retain all eight UNBOUND receipt and numeric-identity fields. Do not execute or import any controller from this proposal. Root must independently review, bind exact current inputs once, and repeat every original live source admission before any source write.

The exact ended SDK ab286/68cded phase and exact ended Cloud locale phase have complete original phase dispositions. Their ended future forecasts are replaced with explicit Root metadata planning, without altering any foreign lease, canonical record, source, cache, custody or newer commitment. The later VReader be7beb release is recorded but its 2 GiB / 3 GiB forecast remains conservatively held until Root or this worker qualifies the complete a4b535/f002 originals. All other canonical leases and future commitments remain additive under the unchanged original loop.

The original stage/outer deadlines are 150/180/210 seconds and Sentinel timeout remains 240 seconds. Source stage 64/256 MiB remains within Root 256/256 MiB and team 544/1024 MiB. The separate Native 2,560 MiB disk / 2,048 MiB RAM, active logical AND allocated 2 GiB, OS floors and original Native deadlines are unaffected. A static template or this source proof is never dispatch permission.

The original terminal gzip encoding and bounded whole decoder are byte exact. A successful terminal reader requires the actual SOURCE_PREPARED receipt and rechecks all original bytes, Git literals/modes, contracts, parent pin, four package pointers, process observations and both locks. A prior NO_DISPATCH receipt cannot substitute for a successful source stage.

Private owner inbox and raw runtime evidence stay in their existing private GCP custody. This delivery includes only code, full source-change conservation proofs, safe evidence bindings and scoped conclusions.
"""
(W/"README.md").write_text(readme)
delivery=write_json("DELIVERY_ENTRY_R3.json",{"schema":"pinkha-original-core112-r3-template-delivery/1","atUTC":NOW,"preparer":OWN,"operator":ROOT,
 "stageEntry":stage_entry,"terminalEntry":terminal_entry,"wholeInverse":proof_binding,"forecastProvenance":forecast_binding,"cloudDisposition":cloud_binding,
 "status":proof["verdict"],"sourceOnly":True,"MacCommands":0,"NativeInvocations":0,"RootMustQualifyPendingVReaderFullOriginalsBeforeForecastReduction":True})
assert [binding(pathlib.Path(v["path"])) for v in protected]==protected
files=[binding(p) for p in sorted(W.rglob("*")) if p.is_file()]
assert sum(v["bytes"] for v in files)<128*MiB
print(json.dumps({"delivery":delivery,"stage":stage_entry,"terminal":terminal_entry,"wholeInverse":proof_binding,
 "controller":chains[0]["candidate"],"reader":chains[3]["candidate"],"launcher":chains[2]["candidate"],"outer":chains[4]["candidate"],
 "fileCount":len(files),"totalBytes":sum(v["bytes"] for v in files),"functionCounts":[8,4,2,4],"sourceBodyExact":True,"maxRSSKiB":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
 "actual":"GCP_AUTHOR_AND_WHOLE_SOURCE_INVERSE_ONLY","MacCommands":0,"NativeInvocations":0},ensure_ascii=False))
