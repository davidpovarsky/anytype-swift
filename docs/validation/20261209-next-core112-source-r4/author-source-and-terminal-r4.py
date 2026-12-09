import ast, datetime, hashlib, json, pathlib, resource
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
D=B/"native-capacity-evidence-r3"
P=B/"root-research-study-original-core112-preparation-r1"
W=D/"core112-source-stage-r4-template"
T=D/"core112-source-stage-r3-template"
F=D/"core112-source-r3-forecast-refresh-r1"
OWN="agent-0db136745c644c7385a477fb533ca4a9"
ROOT="agent-47d24eb4e77347f6a89ad79ed46edd17"
NOW=datetime.datetime.now(datetime.timezone.utc).isoformat()
MiB=1024**2
GiB=1024**3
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
assert not W.exists(),"R4 is a new immutable namespace, not an old attempt replay"
stage=Change(F/"source-full-package-freeze-r3-current-forecasts-r1.py","2f69956fdf7421a771204be438f6af8abb165701c32424d009f37388e20aa708",95531)
body=Change(T/"source-stage/source-full-package-freeze-r3-body.py","b364a99b84d90c5c7e334ddc9e16ce45850de585981fb913b8c5c504b498bb52",8688)
launch=Change(F/"launch-source-full-package-freeze-r3-current-forecasts-r1.py","4f73f2c8da155912b6868664a411b27a84439c18dbd5ea0667c5000c333b9507",5755)
reader=Change(T/"source-terminal/source-independent-read-r3.py","d29047038afe7bf1a0303ec9b22c6ecf1393632c5c306d3aec78a76861b778e6",7375)
outer=Change(T/"source-terminal/launch-source-independent-read-r3.py","c5213e42bbcc7ebd2151faf69d2546a515413f0e5d2b83f4102c41635d9c5a52",8323)
oldProofPath=T/"whole-original-core112-source-stage-and-terminal-r3-inverse.json"
oldProof=json.loads(read_checked(oldProofPath,"2053835393a7ae794b0d8fe3ac5a6fe1729cf562482978aea04e49126e668fbf",24678))
assert oldProof["allFunctionsByteExact"]=={"stage":8,"launcher":4,"reader":2,"outer":4}
protected=list(oldProof["protectedOriginals"])
oldAuthorityPath=D/"CURRENT_MAC1_PHASE_AUTHORITY_R4.json"
oldAuthority=json.loads(read_checked(oldAuthorityPath,"e7325ef0e8534063f2fe4c838356c234e8adb54cef75fe31e0ba2a5752fda698",8177))
cloudPath=D/"exact-cloud-full4da-closed-phase-disposition-r1/EXACT_CLOUD_FULL4DA_PHASE_DISPOSITION_R1.json"
cloud=json.loads(read_checked(cloudPath,"496b946bd133adb43f6f8258207759121d7c4e0336dd438fd994297cbb281ab1",7090))
assert cloud["result"]=="QUALIFIED_FOR_ROOT_SCOPED_FORECAST_REPLACEMENT_ONLY"
assert cloud["originalFileCount"]==7 and cloud["originalBytes"]==1635407
assert cloud["phase"]["releaseMessageID"]=="msg-2ea14061b8ef4c7284a28ffcd08e7e27"
assert cloud["testResultPreserved"]["fullGate"]=="FAILED" and cloud["testResultPreserved"]["standaloneCore"]=="NOT_REACHED"
assert cloud["permittedForecastDisposition"]["replacementRootMetadataPlanningDiskMiB"]==64
assert cloud["permittedForecastDisposition"]["replacementRootMetadataPlanningRAMMiB"]==256
assert cloud["permittedForecastDisposition"]["RAMWasOwnerIssuedReservation"] is False
for row in cloud["originalFiles"]:read_checked(pathlib.Path(row["path"]),row["sha256"],row["bytes"])
inbox=D/"source-r4-final-preauthor-inbox-1796788923.private.json"
messages=json.loads(read_checked(inbox,"c010d81d046e34348c7d2f3774cb2128090c28062f6be98d5fde5695f43edb93",49203))["messages"]
ids={m["id"]:m for m in messages}
notebook=ids["msg-2cd08be42b2b41ac9160593f5e185215"]
assert notebook["sender"]=="agent-909a672d40124db9ad061fc035e0cea6" and notebook["principal"]=="sentinelx"
assert "Mac1" in notebook["body"] and "4GiB disk/3GiB RAM" in notebook["body"]
vreader=ids["msg-6414a4bed40b41eba85620b657a5fe26"]
assert vreader["sender"]=="agent-3a8441596cd949fbb0e97afcb4182284" and vreader["principal"]=="sentinelx"
assert "DFboot2/2" in vreader["body"]
manual=ids["msg-e06d205e042249a2a6ecd3317d2f1100"]
assert manual["sender"]==vreader["sender"] and "1GiBdisk/1GiBRAM" in manual["body"]
lorvex=ids["msg-ab22a55b5e07448fbe89a2803073dcf0"]
assert lorvex["sender"]=="agent-0a4c9cd75a24461a93dfcc444ea6f39f"
r3base=P/"source-stage-bound-r3"
r3ReceiptPath=r3base/"source-full-package-freeze-r3.full-original.private.json"
r3Receipt=json.loads(read_checked(r3ReceiptPath,"eb47c37ef27db4910591fea9bd1b4334a459d6d104e794fdcaef34b1184d5c42",2234703))
r3ClosurePath=r3base/"actual-original-r3-no-dispatch-independent-closure-r1.private.json"
r3Closure=json.loads(read_checked(r3ClosurePath,"71afd85b1ac2832f695c9158d6f4695b1e1cb879562c2780e3bd7736e3b9b631",23356))
r3CustodyPath=r3base/"actual-original-r3-no-dispatch-full-custody-r1.private.json"
r3Custody=json.loads(read_checked(r3CustodyPath,"4b9a4b2d0040fba560d13c98d96cc2646a04ce2f341874b6572dca655b214c9a",1015))
r3Grant=r3base/"root-one-original-core112-source-stage-grant-r3.json"
read_checked(r3Grant,"7cf9a92df2a24dd3ccfa536913d43caae54470eb22b3b2a116ab8fd85cd91f0d",20315)
assert r3Receipt["status"]=="NO_DISPATCH" and r3Receipt["sourcePrepared"] is r3Receipt["nativeDispatched"] is r3Receipt["cacheReadOrMutation"] is False
assert r3Receipt["controllerPID"]==r3Receipt["controllerPGID"]==58951
assert len(r3Receipt["steps"])==2 and {x["pid"] for x in r3Receipt["steps"]}=={58958,58959}
for step in r3Receipt["steps"]:
 assert step["exitCode"]==0 and step["closure"]["verified"] is True and step["closure"]["reaped"] is True
 assert step["closure"]["pidState"]==step["closure"]["groupState"]=="ESRCH"
assert r3Receipt["allOwnedChildrenClosed"] is True
assert r3Closure["originalReceipt"]=={k:v for k,v in binding(r3ReceiptPath).items() if k!="gitBlob"}
assert r3Closure["actualNoDispatch"]["status"]=="NO_DISPATCH"
assert r3Closure["grantConsumed"] is True and r3Closure["replay"] is r3Closure["ownerWideRelease"] is r3Closure["newSourceOrNativeRun"] is False
observations=r3Closure["physicalReadOnly"]["observations"]
assert len(observations)==2 and r3Closure["physicalReadOnly"]["recordedPIDAndGroupAbsenceOnly"] is True
for o in observations:
 assert set(o["pids"])==set(o["groups"])=={"58951","58958","58959"}
 assert all(v is True for v in o["pids"].values()) and all(v is True for v in o["groups"].values())
assert r3Closure["allExactRecordedPIDsAndGroupsAbsentBoth"] is True
assert r3Closure["allOwnedTransportGroupsClosed"] is True and r3Custody["allOwnedCopyGroupsClosed"] is True
assert r3Custody["sha256"]==binding(r3ReceiptPath)["sha256"] and r3Custody["bytes"]==2234703
assert r3Custody["grantConsumed"] is True and r3Custody["sourceSuccessClaimed"] is r3Custody["nativeRunClaimed"] is False
role=B/"current-native-role-dispositions-20261208-0724-r1/root-current-source-role-after-bookmark15-r6-qualified-r1.json"
read_checked(role,"3a7e0cc00d515a39fff3a116dd54394b3f1f6b44db607bdcf36e3d2c710f3781",5284)
originalNative=P/"source-correction-r1/native/run-research-study-core112-mac1-cold-r1.py"
read_checked(originalNative,"c022d08af5e20a6486c4c51131e6c5b8b2f6e07f26a409decb8f876c611de761",142748)
nativeR4=D/"native112-current-forecast-r4-template/run-research-study-core112-mac1-cold-current-forecasts-r4.py"
read_checked(nativeR4,"1361728325617b2815d317e7ccb04ebd91255b0b751255086c73d8fc14572244",146702)
peerNode=assignment(stage.text,"peers"); oldPeers=ast.literal_eval(peerNode.value)
assert len(oldPeers)==13 and oldPeers[4:]==oldAuthority["currentForeignForecasts"]
foreign=json.loads(json.dumps(oldPeers[4:]))
for row in foreign:
 if row["agent_id"]=="agent-c4a76f68b06b4b41925203b8571c99aa":
  row.update(owner="Cloud exact full Apple/Core phase c8d264/e4a3f2 closed, authentic 2ea140; complete seven-original disposition496b qualifies only ended future5.25GiB and Root-only RAM4 planning. Replacement Root metadata64/256; FAILED/Core NOT_REACHED preserved; no owner-wide or canonical release; later GCP-only lifecycle phase distinct",disk=64*MiB,memory=256*MiB)
 if row["agent_id"]=="agent-3a8441596cd949fbb0e97afcb4182284":
  row.update(owner="VReader explicitly provisional possible-Mac1 2GiB/2GiB retained for NEW DF786 boot6414 and sequential manualUI e06d 1/1 until complete original current host binding qualifies Mac2. Existing Mac1 BFT/pack closure4de449 remains distinct. Root requested conservative2/2; one archive-only request b45d05 pending; no notice-only release; all live canonical/new commitments additive",disk=2*GiB,memory=2*GiB)
foreign.append({"agent_id":"agent-909a672d40124db9ad061fc035e0cea6","owner":"Notebook NEW Mac1 iOS27.2 original signed806 app-smoke committed2cd08: maximum4GiBdisk/3GiBRAM held through actual terminal and physical closure. Distinct from old closed iOS27.0 smoke and from separate Mac2 A6. No rebuild or old-phase release discharges this new commitment; canonical/new phases additive","disk":4*GiB,"memory":3*GiB})
newPeers=oldPeers[:4]+foreign
assert len(newPeers)==14 and len({r["agent_id"] for r in newPeers})==14
assert newPeers[:4]==oldPeers[:4]
changedIds={"agent-c4a76f68b06b4b41925203b8571c99aa","agent-3a8441596cd949fbb0e97afcb4182284"}
assert [r for r in oldPeers if r["agent_id"] not in changedIds]==[r for r in newPeers if r["agent_id"] not in changedIds and r["agent_id"]!="agent-909a672d40124db9ad061fc035e0cea6"]
assert next(r for r in foreign if r["agent_id"]=="agent-0a4c9cd75a24461a93dfcc444ea6f39f")["memory"]==512*MiB
oldCFG=json.loads(ast.literal_eval(assignment(stage.original,"CFG").value.args[0]))
stage.replace("UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R3","UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R4",1)
stage.replace("pre=root/'research-study-core112-preclaim-r3'","pre=root/'research-study-core112-preclaim-r4'",1)
stage.replace("receiptPath=pre/'source-full-package-freeze-r3.json'","receiptPath=pre/'source-full-package-freeze-r4.json'",1)
stage.replace(ast.get_source_segment(stage.original,peerNode.value),repr(newPeers),1)
newCFG=json.loads(ast.literal_eval(assignment(stage.text,"CFG").value.args[0]))
assert {k:v for k,v in oldCFG.items() if k!="allocationSHA"}=={k:v for k,v in newCFG.items() if k!="allocationSHA"}
assert newCFG["allocationSHA"]=="UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R4"
assert newCFG["source"]=="8f9a623294a98d8f1779e1c0ba721e0eebd84651"
assert len(newCFG["trackedInputs"])==313 and len(newCFG["apps"])==7 and len(newCFG["contracts"])==len(newCFG["expected"])==26
assert newCFG["sourceBudget"]==64*MiB and newCFG["memoryBudget"]==256*MiB
assert body.text==body.original and stage.original.count(body.text)==stage.text.count(body.text)==1
assert functions(stage.text)==functions(stage.original) and len(functions(stage.text))==8
launch.replace(str(T/"source-stage"),str(W/"source-stage"),1)
launch.replace("source-full-package-freeze-r3","source-full-package-freeze-r4",4)
launch.replace(binding(stage.path)["sha256"],hashlib.sha256(stage.text.encode()).hexdigest(),1)
assert functions(launch.text)==functions(launch.original) and len(functions(launch.text))==4
reader.replace("research-study-core112-preclaim-r3","research-study-core112-preclaim-r4",1)
reader.replace("source-full-package-freeze-r3","source-full-package-freeze-r4",2)
assert functions(reader.text)==functions(reader.original) and len(functions(reader.text))==2
outer.replace(str(T/"source-terminal"),str(W/"source-terminal"),1)
outer.replace("source-independent-read-r3","source-independent-read-r4",4)
outer.replace(binding(reader.path)["sha256"],hashlib.sha256(reader.text.encode()).hexdigest(),1)
outer.replace("source-independent-closure-r3.json","source-independent-closure-r4.json",1)
outer.replace("source-full-package-freeze-r3.json","source-full-package-freeze-r4.json",1)
assert functions(outer.text)==functions(outer.original) and len(functions(outer.text))==4
for obj in [reader,outer]:
 before=ast.literal_eval(assignment(obj.original,"SOURCE_READ_BINDINGS").value)
 after=ast.literal_eval(assignment(obj.text,"SOURCE_READ_BINDINGS").value)
 assert before==after and len(after)==8 and set(after.values())=={"UNBOUND"}
for obj,start,end in [
 (reader,"# BEGIN original lossless receipt wire encoding","# END original lossless receipt wire encoding"),
 (outer,"# BEGIN bounded original lossless receipt wire decoding","# END bounded original lossless receipt wire decoding")]:
 assert wire(obj.original,start,end)==wire(obj.text,start,end)
assert ast.get_source_segment(stage.original,assignment(stage.original,"memoryKeys"))==ast.get_source_segment(stage.text,assignment(stage.text,"memoryKeys"))
for obj in [stage,body,launch,reader,outer]:obj.verified()
extra=[stage.path,body.path,launch.path,reader.path,outer.path,oldProofPath,oldAuthorityPath,cloudPath,inbox,r3ReceiptPath,r3ClosurePath,r3CustodyPath,r3Grant,role,originalNative,nativeR4,
 D/"core112-source-r3-forecast-refresh-r1/ROOT_SOURCE_REVIEW_R1.json",
 D/"core112-source-stage-r3-template/ROOT_SOURCE_REVIEW_R3.json"]
protected += [binding(p) for p in extra]
protected += [binding(pathlib.Path(row["path"])) for row in cloud["originalFiles"]]
unique={}
for row in protected:
 p=pathlib.Path(row["path"])
 actual=binding(p)
 assert actual==row,(str(p),"protected original changed")
 unique[str(p)]=actual
protected=list(unique.values())
(W/"source-stage").mkdir(parents=True)
(W/"source-terminal").mkdir()
chains=[stage.write(W/"source-stage/source-full-package-freeze-r4.py"),
 body.write(W/"source-stage/source-full-package-freeze-r4-body.py"),
 launch.write(W/"source-stage/launch-source-full-package-freeze-r4.py"),
 reader.write(W/"source-terminal/source-independent-read-r4.py"),
 outer.write(W/"source-terminal/launch-source-independent-read-r4.py")]
def write_json(name,value):
 p=W/name
 assert not p.exists()
 p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n")
 return binding(p)
cloudCopy=W/"EXACT_CLOUD_FULL4DA_PHASE_DISPOSITION_R1.json"
cloudCopy.write_bytes(cloudPath.read_bytes());assert cloudCopy.read_bytes()==cloudPath.read_bytes()
history=write_json("SOURCE_R3_NO_DISPATCH_HISTORY_R1.json",{
 "schema":"pinkha-original-source-r3-refusal-history-for-unbound-r4/1","atUTC":NOW,"reader":OWN,
 "actualOriginalReceipt":{k:v for k,v in binding(r3ReceiptPath).items() if k!="gitBlob"},
 "actualOriginalIndependentClosure":{k:v for k,v in binding(r3ClosurePath).items() if k!="gitBlob"},
 "actualOriginalFullCustody":{k:v for k,v in binding(r3CustodyPath).items() if k!="gitBlob"},
 "sourceStageGrant":binding(r3Grant),"status":"NO_DISPATCH","sourcePrepared":False,"nativeDispatched":False,"cacheReadOrMutation":False,
 "controllerPID":58951,"controllerPGID":58951,"originalChildPIDs":[58958,58959],"allOriginalChildClosuresReapedESRCH":True,
 "allExactRecordedPIDsAndGroupsAbsentInBothOriginalIndependentObservations":True,
 "originalIndependentObservationAtUTC":r3Closure["at"],"observationsAreRootOriginalEvidenceNotNewWorkerMacCalls":True,
 "originalFreeDiskBytes":r3Receipt["admission"]["freeDisk"],"originalRequiredDiskBytes":r3Receipt["admission"]["requiredDisk"],
 "originalAvailableMemoryBytes":r3Receipt["admission"]["availableMemory"],"originalRequiredMemoryBytes":r3Receipt["admission"]["requiredMemory"],
 "grantConsumed":True,"replayAllowed":False,"failureRelabeledAsSuccess":False,"ownerWideRelease":False,
 "useInR4":"History and original custody only; no successful-source reader or Native binding may consume this refusal.",
 "rawOwnerAndCanonicalRecordsPrivate":True,"newWorkerMacCalls":0})
authority={
 "schema":"pinkha-current-mac1-original-phase-authority/5","atUTC":NOW,"preparer":OWN,"operator":ROOT,
 "scope":"SEPARATE UNBOUND original source-stage R4 only. Published Native R4 and consumed source R3 unchanged; no allocation, grant, dispatch or Native acceptance.",
 "priorAuthority":binding(oldAuthorityPath),"freshOriginalInbox":binding(inbox),"privateOwnerRawNotPublished":True,
 "currentForeignForecasts":foreign,"originalPinkhaRows":oldPeers[:4],
 "qualifiedCloudFullDisposition":binding(cloudCopy),"priorSourceR3RefusalHistory":history,
 "pendingOriginalQualifications":{
  "lorvexRootExact950Transport":{"releaseNotice":"msg-ab22a55b5e07448fbe89a2803073dcf0","archiveRequest":"msg-ef58063583c143348352f35881e525cf","originalsRequired":["d45ba606","d11eeb86","28c1d55c"],"retainedDiskMiB":128,"retainedRAMMiB":512,"noticeOnlyReductionApplied":False},
  "vreaderCurrentDFHost":{"bootCommitment":"msg-6414a4bed40b41eba85620b657a5fe26","newManualUICommitment":"msg-e06d205e042249a2a6ecd3317d2f1100","archiveHostRequest":"msg-b45d05cbfb6e474eb00eb3e5e65a7d72","provisionalPossibleMac1DiskMiB":2048,"provisionalPossibleMac1RAMMiB":2048,"ownerDeclaredMac1Allocation":False,"twoHostsNotAssumedInterchangeable":True,"oldMac1BFTPackProofDoesNotEstablishNewRuntimeHost":True,"RootDirectedConservativeSequentialEnvelope":True}
 },
 "newNotebookMac1Commitment":{"messageID":notebook["id"],"owner":notebook["sender"],"diskMiB":4096,"RAMMiB":3072,"originalHost":"Mac1","phase":"NEW original signed806 app-smoke on iOS27.2","allEarlierNotebookAndDistinctMac2PhasesRemainSeparate":True},
 "preservedOtherPhaseProofs":oldAuthority["phaseProofs"],
 "authenticMessageIDs":{**oldAuthority["authenticMessageIDs"],"cloudFullClosed":"msg-2ea14061b8ef4c7284a28ffcd08e7e27","cloudLaterGCPOnlyCommitted":"msg-8030f3d7d95b4e06a022be6ddd3fefcb","cloudLaterGCPOnlyClosed":"msg-44fcd3a7ce1f4b1193729634f88c12a4","lorvexRootLaterTransportClosurePending":"msg-ab22a55b5e07448fbe89a2803073dcf0","vreaderNewBootHostPending":vreader["id"],"vreaderNewManualUIHostPending":manual["id"],"notebookNewMac1Smoke":notebook["id"],"separateNotebookMac2A6BFTClosureNotice":"msg-ac74364df7144d9796fc754762886646"},
 "sourceStageInsideRootTotalMiB":[64,256],"rootOngoingTotalSourceMiB":[256,256],"teamSourceMiB":[544,1024],"separateNativeMiB":[2560,2048],
 "sourceSeconds":[150,180,210,240],"originalCanonicalAccountingUntouched":True,"foreignForecastsRemainAdditiveUnderOriginalConversationMatch":True,
 "legacyCherriActionsAndOtherUnknownCanonicalRowsRemainHeld":True,"pendingForeignCustodyAndSourceOwnershipNotReleased":True,
 "freshness":"A static source proposal is not a current grant. Root must independently review complete evidence and obtain fresh actual/canonical commitments and original live resource admission before binding any new one-use grant.",
 "MacCalls":0,"NativeInvocations":0,"SourceGrantIssued":False,"sourcePrepared":False}
authorityBinding=write_json("CURRENT_MAC1_PHASE_AUTHORITY_R5.json",authority)
assert [binding(pathlib.Path(row["path"])) for row in protected]==protected
proof={
 "schema":"pinkha-original-core112-source-and-terminal-r4-whole-inverse/1","atUTC":NOW,"preparer":OWN,"operator":ROOT,
 "source":newCFG["source"],"parentSourceControlCommit":"ea24b33f2ae5860ab4be315c054589c873e7558a","parentTree":"728e8944d30018d456f3f24789670b164cceded1",
 "chains":chains,"operationCounts":[len(x["operations"]) for x in chains],
 "allFunctionsByteExact":{"stage":8,"launcher":4,"reader":2,"outer":4},
 "allFiveWholeForwardAndInverseBodiesExact":True,"cfgExactExceptNewUnboundGrant":True,"originalPinkhaFourRowsExact":True,
 "originalPeerRowsUnchangedExceptVReaderConservativeHostHoldAndCloudQualifiedEndedPhase":True,"newNotebookRowAdditional":True,
 "originalBody":{"bytes":8688,"sha256":"b364a99b84d90c5c7e334ddc9e16ce45850de585981fb913b8c5c504b498bb52","embeddedFullBodyExact":True},
 "allEightTerminalBindingsRemainUnbound":True,"originalWholeGzipWireAndBoundedDecoderExact":True,
 "frozenScope":{"inputs":313,"inputBytes":3917396,"packageInputs":306,"AppGrammarInputs":7,"contracts":26,"NativeMethods":112},
 "originalSourceLimits":{"stageMiB":[64,256],"RootTotalMiB":[256,256],"teamMiB":[544,1024],"seconds":[150,180,210,240]},
 "originalNativeLimitsUnaffected":{"diskMiB":2560,"RAMMiB":2048,"activeLogicalAndAllocatedDiskGiB":2,"wholeDiskGiB":2.5,"OSDiskGiB":4,"OSRAMGiB":1.5,"phaseSeconds":1200,"resolveSeconds":180,"testSeconds":600,"outerSeconds":1500,"alarmSeconds":1530},
 "sourceR4Grant":"UNBOUND_ORIGINAL_RESEARCH_STUDY_CORE112_SOURCE_STAGE_GRANT_R4",
 "newMacReceiptNamespace":"/Users/m1/builds/pinkha-next-255b921a/research-study-core112-preclaim-r4",
 "sameOriginalAbsentWorkspace":"/Users/m1/builds/pinkha-next-255b921a/research-study-core112",
 "sameOriginalParentPinAndFourPointersUnchanged":True,"currentAuthority":authorityBinding,"sourceR3RefusalHistory":history,
 "priorR1R2R3GrantsRemainConsumed":True,"priorR1R2R3NoDispatchNotAccepted":True,
 "protectedOriginals":protected,"allProtectedWholeOriginalsUnchanged":True,
 "guardDisposition":"Only exact listed literal path/grant/forecast/dependent-hash replacements. No source, helper, canonical classification, lease filter, process/lifecycle check, memory/disk formula, OS reserve, timeout, test selector or assertion changed.",
 "actualExecution":"GCP source author/AST/whole inversion and archived full receipt checks only. No controller imported or executed.",
 "MacCalls":0,"SwiftExecutions":0,"NativeInvocations":0,"sourcePrepared":False,"grantsIssued":0,"bindingsIssued":0,
 "maxAuthorRSSKiB":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
 "verdict":"UNBOUND_ORIGINAL_SOURCE_R4_PENDING_INDEPENDENT_REVIEW_AND_FRESH_ROOT_ADMISSION"}
assert proof["operationCounts"]==[4,0,6,3,8]
assert proof["maxAuthorRSSKiB"]<=128*1024
proofBinding=write_json("whole-original-core112-source-stage-and-terminal-r4-inverse.json",proof)
stageEntry=write_json("SOURCE_STAGE_ENTRY_R4.json",{"schema":"pinkha-original-core112-source-stage-r4-review-entry/1","atUTC":NOW,"preparer":OWN,"operator":ROOT,"source":newCFG["source"],"controller":chains[0]["candidate"],"body":chains[1]["candidate"],"launcher":chains[2]["candidate"],"wholeInverse":proofBinding,"currentAuthority":authorityBinding,"priorR3RefusalHistory":history,"currentRole":binding(role),"qualification":proof["verdict"],"MacCalls":0,"NativeAuthorized":False})
terminalEntry=write_json("SOURCE_TERMINAL_ENTRY_R4.json",{"schema":"pinkha-original-core112-source-terminal-r4-review-entry/1","atUTC":NOW,"preparer":OWN,"operator":ROOT,"reader":chains[3]["candidate"],"outer":chains[4]["candidate"],"wholeInverse":proofBinding,"bindings":"ALL_EIGHT_UNBOUND","prerequisite":"Only an actual successful SOURCE_PREPARED R4 receipt with complete frozen source and distinct one-use Root read authority. R1/R2/R3 NO_DISPATCH receipts cannot bind this successful-source reader.","originalSourceScope":[313,3917396,26],"originalFunctions":[2,4],"originalSeconds":[150,180,210,240],"originalWholeGzipWireAndBoundedDecoderExact":True,"MacCalls":0,"NativeAuthorized":False})
readme="""# Original Core112 source-stage R4 and successful-source terminal templates

This separate source proposal continues the exact reviewed R3 source control ancestry, including Root's normal bound-control merge ea24. It has a new preclaim-r4 receipt namespace and new UNBOUND grant placeholder. All R1, R2 and R3 grants remain consumed; their original NO_DISPATCH outcomes remain failures to prepare source. The complete 2,234,703-byte R3 receipt and Root's complete independent closure are preserved as history.

All eight stage functions, four source-launcher functions, two terminal-reader functions and four terminal-outer functions are byte exact. The original 8,688-byte b364 source body remains unchanged and embedded. The whole forward and inverse proof covers every changed byte. The original 313 inputs, 306 package files, seven App grammar inputs, 26 contracts and 112 Native methods are unchanged.

The current forecast includes a new Notebook Mac1 signed-app smoke commitment of 4 GiB disk / 3 GiB RAM. VReader has an explicitly provisional possible-Mac1 2 GiB / 2 GiB hold pending complete original current DF786 host evidence; no Mac2 host is inferred from older summaries. LorvexRoot's exact950 transport remains held at 128 MiB / 512 MiB while its complete original archived receipts are requested. Every other retained owner, source, device, cache, lease and canonical record remains intact.

The ended Cloud full Apple/Core phase has a seven-original, 1,635,407-byte qualification: producer c8d264 and physical e4a3f2 are cross-bound with the complete contract, actual binding, index, case summary and entire raw log. Only that ended phase's 5.25 GiB future disk and Root-only provisional 4 GiB RAM planning cushion become metadata 64 MiB / 256 MiB. The original full test remains FAILED and standalone Core remains NOT_REACHED. The earlier locale phase and newer GCP-only lifecycle work are separate.

Source stage 64/256 MiB remains inside Root 256/256 MiB and team 544/1024 MiB. Original source deadlines remain 150/180/210/240 seconds. Original canonical matching and all admission, source, parent, package pointer, process, lifecycle, memory, disk and OS checks are unchanged. Separate Native caps remain 2560/2048 MiB, and Native R4 is not rewritten or granted here.

The successful-source reader and outer launcher retain all eight UNBOUND fields and the exact original lossless receipt wire codec. They require the actual successful R4 source receipt and fresh one-use Root authority; the R3 refusal cannot substitute.

Root is the sole actual operator. This worker only authored and checked source on GCP. No original controller was imported or executed; no Mac call, Swift build, Native test, source-stage grant or dispatch occurred. Root must independently review, read current actual and canonical commitments, publish exact bound code and pass all original live guards before any new execution. Private owner raw evidence is excluded from publication.
"""
(W/"README.md").write_text(readme)
delivery=write_json("DELIVERY_ENTRY_R4.json",{"schema":"pinkha-original-core112-source-r4-template-delivery/1","atUTC":NOW,"preparer":OWN,"operator":ROOT,"sourceStage":stageEntry,"sourceTerminal":terminalEntry,"wholeInverse":proofBinding,"currentAuthority":authorityBinding,"priorR3RefusalHistory":history,"CloudFullDisposition":binding(cloudCopy),"parentControlCommit":"ea24b33f2ae5860ab4be315c054589c873e7558a","intendedBranch":"codex/chatgpt-wave15-next-core112-source-r4-20261209","qualification":proof["verdict"],"sourceOnly":True,"MacCalls":0,"NativeInvocations":0})
assert [binding(pathlib.Path(row["path"])) for row in protected]==protected
files=[binding(p) for p in sorted(W.rglob("*")) if p.is_file()]
assert sum(row["bytes"] for row in files)<128*MiB
print(json.dumps({"delivery":delivery,"stage":stageEntry,"terminal":terminalEntry,"wholeInverse":proofBinding,"authority":authorityBinding,"controller":chains[0]["candidate"],"launcher":chains[2]["candidate"],"reader":chains[3]["candidate"],"outer":chains[4]["candidate"],"fileCount":len(files),"totalBytes":sum(row["bytes"] for row in files),"functionCounts":[8,4,2,4],"operationCounts":proof["operationCounts"],"protectedOriginals":len(protected),"sourceBodyExact":True,"maxRSSKiB":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"actual":"GCP_SOURCE_AUTHOR_ONLY","MacCalls":0,"NativeInvocations":0},ensure_ascii=False))
