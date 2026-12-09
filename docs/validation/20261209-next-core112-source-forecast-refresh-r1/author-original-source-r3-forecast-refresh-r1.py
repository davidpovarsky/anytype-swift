import ast, datetime, hashlib, json, pathlib, resource
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
D=B/"native-capacity-evidence-r3"
OLD=D/"core112-source-stage-r3-template"
W=D/"core112-source-r3-forecast-refresh-r1"
OWN="agent-0db136745c644c7385a477fb533ca4a9"
ROOT="agent-47d24eb4e77347f6a89ad79ed46edd17"
NOW=datetime.datetime.now(datetime.timezone.utc).isoformat()
def bind(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"gitBlob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def checked(p,sha,size):
 b=p.read_bytes();assert len(b)==size and hashlib.sha256(b).hexdigest()==sha,(str(p),len(b));return b
def assignment(s,name):
 a=[n for n in ast.walk(ast.parse(s)) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
 assert len(a)==1;return a[0]
def funcs(s):
 lines=s.splitlines(keepends=True);a=[n for n in ast.walk(ast.parse(s)) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
 assert len({n.name for n in a})==len(a)
 return {n.name:"".join(lines[n.lineno-1:n.end_lineno]) for n in a}
def single(old,new,needle,replacement):
 assert old.count(needle)==1 and old.replace(needle,replacement)==new
 offset=old.index(needle);assert new[offset:offset+len(replacement)]==replacement
 assert new[:offset]+needle+new[offset+len(replacement):]==old
 return {"offset":offset,"old":needle,"new":replacement,"wholeForwardEqual":True,"wholeInverseEqual":True}
assert not W.exists()
stagep=OLD/"source-stage/source-full-package-freeze-r3.py"
launchp=OLD/"source-stage/launch-source-full-package-freeze-r3.py"
stage=checked(stagep,"de5b2626e372869d623905733b786522e6ef91a4d0d902da016038a8f914475d",95468).decode()
launch=checked(launchp,"6a5c9c4c631805bf2c6acd864f2e8f5e65eb0e12c2b106081c7f7ccc42ab4c05",5755).decode()
bodyp=OLD/"source-stage/source-full-package-freeze-r3-body.py"
body=checked(bodyp,"b364a99b84d90c5c7e334ddc9e16ce45850de585981fb913b8c5c504b498bb52",8688).decode()
forep=OLD/"CURRENT_FORECAST_PROVENANCE_R3.json"
prior_fore=json.loads(checked(forep,"e2ba9473bd7e6422fc3cbcd07e44e9450e326aef4f7117560df912f9b09c6a77",6965))
vp=D/"EXACT_VREADER_63774_BFT_PACK_PHASE_DISPOSITION_R1.json"
v=json.loads(checked(vp,"4de449b811e95422dae7a55611d4ec984f149fceca4ffbeddca071a93fc549ac",10741))
assert v["replacementMac1MetadataMiB"]==[128,256] and v["completeProvidedOriginalCount"]==19 and v["completeProvidedBytes"]==99709
assert v["exactBFT"]["allFourKnownPIDsAbsentTwice"] and v["exactPack"]["allThreeKnownPIDsAbsentTwice"]
assert v["MacCommands"]==v["NativeInvocations"]==0
for original in v["completeProvidedOriginalFiles"]:
 p=pathlib.Path(original["path"]);b=p.read_bytes();assert len(b)==original["bytes"] and hashlib.sha256(b).hexdigest()==original["sha256"]
inbox=D/"native112-r4-final-preauthor-inbox-1796786661.private.json"
raw=checked(inbox,"c06573abfdc1eac675050c401dc0e212333b668f58075921a560cb99a85ef148",22183)
messages={m["id"]:m for m in json.loads(raw)["messages"]}
for mid,owner in [
 ("msg-a8ea09d833e94b49b1e5a59c8449409e","agent-c4a76f68b06b4b41925203b8571c99aa"),
 ("msg-b7ab7bb485174e678d01e03ed8b8abad","agent-c4a76f68b06b4b41925203b8571c99aa"),
 ("msg-8fa739240fcb47baa0cef586937d025f","agent-0a4c9cd75a24461a93dfcc444ea6f39f"),
 ("msg-3d86538f715c4210bbfc60897c39f190","agent-3a8441596cd949fbb0e97afcb4182284"),
 ("msg-b711ca33937a4e5ba78a71541de6ec2f","agent-3a8441596cd949fbb0e97afcb4182284")]:
 assert messages[mid]["sender"]==owner and messages[mid]["principal"]=="sentinelx"
peer_node=assignment(stage,"peers");old_peers=ast.literal_eval(peer_node.value)
assert len(old_peers)==13 and old_peers[4:]==prior_fore["foreignForecasts"]
peers=json.loads(json.dumps(old_peers))
byid={r["agent_id"]:r for r in peers}
MiB=1024**2;GiB=1024**3
byid["agent-3a8441596cd949fbb0e97afcb4182284"].update(
 owner="VReader exact Mac1 BFT a4b535/f002/0175 and later pack3cad/203e closed; complete original qualification4de449, authentic be7beb/b711/3d865. Current metadata128/256 only; new Mac2 transfer2/1.5 remains separate; all canonical/new Mac1 commitments retained",
 disk=128*MiB,memory=256*MiB)
byid["agent-0a4c9cd75a24461a93dfcc444ea6f39f"].update(
 owner="LorvexRoot NEW exact950 Mac1 SSH transport committed8fa739:128MiBdisk/512MiBRAM replaces only own standing metadata. Prior Mac1 archive1.5/1 and Oracle GET1/1 closures do not release this newer transport. All canonical/new phases additive",
 disk=128*MiB,memory=512*MiB)
byid["agent-c4a76f68b06b4b41925203b8571c99aa"].update(
 owner="Cloud NEW full unfiltered Apple/Core5.25GiB committeda8ea and actually runningb7ab job_e46995a65277; separate from closed localee181/b350. RAM4GiB is Root-only conservative planning pending exact current owner RAM, NOT owner-issued or a hard cap; all canonical/new phases additive",
 disk=5376*MiB,memory=4096*MiB)
assert peers[:4]==old_peers[:4]
changed=[old["agent_id"] for old,new in zip(old_peers,peers) if old!=new]
assert changed==["agent-3a8441596cd949fbb0e97afcb4182284","agent-0a4c9cd75a24461a93dfcc444ea6f39f","agent-c4a76f68b06b4b41925203b8571c99aa"]
old_literal=ast.get_source_segment(stage,peer_node.value);new_literal=repr(peers)
candidate=stage.replace(old_literal,new_literal)
stage_op=single(stage,candidate,old_literal,new_literal)
assert funcs(stage)==funcs(candidate) and len(funcs(candidate))==8
assert body in stage and body in candidate
assert ast.get_source_segment(stage,assignment(stage,"CFG"))==ast.get_source_segment(candidate,assignment(candidate,"CFG"))
cfg=json.loads(ast.literal_eval(assignment(candidate,"CFG").value.args[0]))
assert cfg["source"]=="8f9a623294a98d8f1779e1c0ba721e0eebd84651" and len(cfg["trackedInputs"])==313 and len(cfg["contracts"])==26 and len(cfg["apps"])==7
assert cfg["allocationSHA"]=="UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R3"
assert cfg["sourceBudget"]==64*MiB and cfg["memoryBudget"]==256*MiB
new_sha=hashlib.sha256(candidate.encode()).hexdigest()
new_launch=launch.replace(bind(stagep)["sha256"],new_sha)
launch_op=single(launch,new_launch,bind(stagep)["sha256"],new_sha)
assert funcs(launch)==funcs(new_launch) and len(funcs(new_launch))==4
assert ast.get_source_segment(launch,assignment(launch,"BASE"))==ast.get_source_segment(new_launch,assignment(new_launch,"BASE"))
terminal=[]
for name,sha,size,count in [
 ("source-independent-read-r3.py","d29047038afe7bf1a0303ec9b22c6ecf1393632c5c306d3aec78a76861b778e6",7375,2),
 ("launch-source-independent-read-r3.py","c5213e42bbcc7ebd2151faf69d2546a515413f0e5d2b83f4102c41635d9c5a52",8323,4)]:
 p=OLD/"source-terminal"/name;s=checked(p,sha,size).decode();bindings=ast.literal_eval(assignment(s,"SOURCE_READ_BINDINGS").value)
 assert len(bindings)==8 and set(bindings.values())=={"UNBOUND"} and len(funcs(s))==count
 terminal.append(bind(p))
authority={
 "schema":"pinkha-current-mac1-original-phase-authority/4","atUTC":NOW,"preparer":OWN,"operator":ROOT,"scope":"UNBOUND source R3 forecast refresh and separate UNBOUND Native112 R4; no allocation or execution authority",
 "freshOriginalInbox":bind(inbox),"currentForeignForecasts":peers[4:],
 "phaseProofs":{
  "sdk":bind(B/"root-exact-sdk28e1-completed-phase-disposition-r1/ROOT_EXACT_PHASE_DISPOSITION_R2.json"),
  "closedCloudLocale":bind(OLD/"EXACT_CLOUD_LOCALE_PHASE_DISPOSITION_R1.json"),
  "closedVReaderBFTAndPack":bind(vp),
  "sourceR3IndependentReview":bind(OLD/"ROOT_SOURCE_REVIEW_R3.json"),
  "nativeAliasIndependentReview":bind(D/"proposal/ROOT_SOURCE_REVIEW_R3.json")},
 "authenticMessageIDs":{
  "sdkExactEndedPhase":"msg-28e1f7e1bd3c49c3aa56087173c0dcc1",
  "cloudClosedLocale":"msg-03099981f5c8496681bb9879072188a0",
  "cloudPreviousUncommitted5_25Snapshot":"msg-4736c6269daf49449ee96e1ddb546e46",
  "cloudNewFull5_25Commit":"msg-a8ea09d833e94b49b1e5a59c8449409e",
  "cloudNewFull5_25ActuallyRunning":"msg-b7ab7bb485174e678d01e03ed8b8abad",
  "vreaderClosedBFT":"msg-be7beb2bc99249be8f450dab9dee2580",
  "vreaderClosedPack":"msg-b711ca33937a4e5ba78a71541de6ec2f",
  "vreaderExactMirror":"msg-3d86538f715c4210bbfc60897c39f190",
  "vreaderSeparateNewMac2Transfer":"msg-251feda47a6041f6abb2eac8167eed6c",
  "lorvexRootOldMac1ArchiveClosed":"msg-d73361c848cf4223a8945a91c2b94a48",
  "lorvexRootNewMac1Transport":"msg-8fa739240fcb47baa0cef586937d025f",
  "lorvexRootOracleGETClosed":"msg-e0703bcc76d74e4499ab13e6218325a6",
  "lorvexNativeOldMac1StaticClosed":"msg-1b011420ba754ce4b1067cae4e16672a",
  "cherriExactMac1ExportClosed":"msg-17f77df26a5f4859b739111a23d712cd",
  "oldClosedLocaleRAMInquiry":"msg-d5cb948dc679404988fca3fd34ccb5d3"},
 "cloudNewFull":{"diskBytes":5376*MiB,"RootOnlyConservativeMemoryPlanningBytes":4096*MiB,"ownerIssuedRAMBudget":False,"phase":"full unfiltered Apple/Core","actualJob":"job_e46995a65277","controllerPID":54751,"originalChildPID":54808,"startedUTC":"2026-12-09T03:21:49+00:00","independentPhysicalClosure":"NOT_YET_QUALIFIED","diskIsForecastNotHardCap":True,"closedLocaleDoesNotDischargeNewFullPhase":True},
 "vreaderLimits":"Only exact provided completed Mac1 BFT/pack future rows retire; original physical all_descendants_absent=false retained. Raw BFT terminal lease preserved with2GiB historical estimate; raw pack lease was not provided, only consistent original493f hash. Fresh canonical records always counted.",
 "nativeRootOngoingSourceMiB":[256,256],"sourceStageInsideRootTotalMiB":[64,256],"teamSourceMiB":[544,1024],"proposedNativeMiB":[2560,2048],"NativeAllocated":False,
 "canonicalPolicy":"No foreign lease filtered, rewritten, cleaned or released. Original matching loops, known unknowns, max-alias accounting and live floors remain exact. All newer commitments must be read before Root binds.",
 "MacCommands":0,"NativeInvocations":0,"sourcePrepared":False,"grantIssued":False}
authorities=D/"CURRENT_MAC1_PHASE_AUTHORITY_R4.json"
assert not authorities.exists();authorities.write_text(json.dumps(authority,ensure_ascii=False,indent=2)+"\n")
protected=[bind(p) for p in [stagep,launchp,bodyp,forep,vp,inbox]]+terminal
W.mkdir()
newstage=W/"source-full-package-freeze-r3-current-forecasts-r1.py";newstage.write_text(candidate)
newlauncher=W/"launch-source-full-package-freeze-r3-current-forecasts-r1.py";newlauncher.write_text(new_launch)
for p in [newstage,newlauncher]:ast.parse(p.read_text())
proof={
 "schema":"pinkha-original-source-r3-three-forecast-refresh/1","atUTC":NOW,"preparer":OWN,"operator":ROOT,
 "chains":[{"original":bind(stagep),"candidate":bind(newstage),"operations":[stage_op]},{"original":bind(launchp),"candidate":bind(newlauncher),"operations":[launch_op]}],
 "functionsByteExact":[8,4],"fourPinkhaSourceRowsByteEquivalent":True,"CFGSourceAndGrantByteExact":True,"completeBodyByteExact":bind(bodyp),
 "changedForecastOwners":changed,"currentPhaseAuthority":bind(authorities),"unchangedTerminalTemplates":terminal,"terminalEightBindingsRemainUnbound":True,
 "sourceScope":{"source":cfg["source"],"inputs":313,"packageInputs":306,"apps":7,"contracts":26,"nativeTests":112,"sourceBodySHA256":bind(bodyp)["sha256"]},
 "unchangedLimits":{"sourceMiB":[64,256],"RootTotalMiB":[256,256],"teamMiB":[544,1024],"seconds":[150,180,210,240],"NativeMiB":[2560,2048]},
 "launcherBindingNote":"Only dependent controller SHA changed, exactly as delegated. Original BASE and SCRIPT literals remain byte exact. This unbound review artifact is not executable from its new storage path; Root's later reviewed binding must map this exact candidate and its matching launcher to the actual bound location. No old candidate is overwritten.",
 "protectedOriginals":protected,"allProtectedOriginalsUnchanged":True,"grant":"UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R3",
 "sourcePrepared":False,"MacCommands":0,"NativeInvocations":0,"SwiftCommands":0,"actualChecks":"GCP AST parsing, complete original hash checks and exact whole forward/inverse conservation only.",
 "maxRSSKiB":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"verdict":"UNBOUND_SOURCE_FORECAST_REFRESH_PENDING_ROOT_INDEPENDENT_REVIEW_AND_FRESH_BINDING"}
assert proof["maxRSSKiB"]<=128*1024
q=W/"WHOLE_ORIGINAL_SOURCE_R3_FORECAST_REFRESH_R1.json";q.write_text(json.dumps(proof,ensure_ascii=False,indent=2)+"\n")
entry={"schema":"pinkha-original-source-r3-current-forecast-review-entry/1","atUTC":NOW,"preparer":OWN,"operator":ROOT,"controller":bind(newstage),"launcher":bind(newlauncher),"wholeInverse":bind(q),"currentAuthority":bind(authorities),"originalTerminalTemplates":terminal,"status":proof["verdict"],"MacCommands":0,"NativeInvocations":0}
ep=W/"SOURCE_FORECAST_REFRESH_ENTRY_R1.json";ep.write_text(json.dumps(entry,ensure_ascii=False,indent=2)+"\n")
assert [bind(pathlib.Path(x["path"])) for x in protected]==protected
print(json.dumps({"entry":bind(ep),"authority":bind(authorities),"controller":bind(newstage),"launcher":bind(newlauncher),"wholeInverse":bind(q),"actual":"GCP_SOURCE_ONLY","functions":[8,4],"sourceBodyExact":True,"MacCommands":0,"NativeInvocations":0,"maxRSSKiB":proof["maxRSSKiB"]}))
