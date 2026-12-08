from pathlib import Path
import json,hashlib,base64,re,stat,datetime,collections
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
X=B/"engine-bookmark-candidate-r6-runtime-binding-r1/execution-bound-r1"
P=X/"actual-outcome-intake-r6/complete-raw-read-r6"
N=B/"root-bookmark-candidate-r6-live-allocation-integration-r1"
D=N/"root-original-actual-outcome-qualification-r1"
seen={}
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,expected=None,size=None):
 p=Path(p);a=p.lstat();assert p.resolve()==p and stat.S_ISREG(a.st_mode) and not p.is_symlink()
 b=p.read_bytes();z=p.lstat()
 assert (a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mode,z.st_uid,z.st_gid,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 if expected is not None:assert sha(b)==expected,(str(p),sha(b),expected)
 if size is not None:assert len(b)==size
 if str(p) in seen:assert seen[str(p)]==b
 seen[str(p)]=b
 return b
def row(p):
 b=seen[str(p)] if str(p) in seen else read(p)
 return {"path":str(p),"bytes":len(b),"sha256":sha(b)}
def obj(p,expected=None,size=None):return json.loads(read(p,expected,size))
entry=obj(P/"COMPLETE_ORIGINAL_R6_INTAKE_ENTRY.json","0950aec0fef6b49457ee4bed0d9f4181659c2232c115775381daf698a7406fe5",6016)
for k in ("fullBodyIndex","fullWire","privateQualification","qualifier","rawReaderTransport","safeSummary","originalNativeOuter"):
 x=entry[k];read(x["path"],x["sha256"],x["bytes"])
wire=seen[entry["fullWire"]["path"]];assert read(P/"actual-failure-mac1-r2.stdout")==wire
raw=json.loads(wire);index=json.loads(seen[entry["fullBodyIndex"]["path"]])
assert len(raw["files"])==len(index["rows"])==36 and raw["totalRawBytes"]==8279064
assert raw["nativeInvocations"]==raw["childrenSpawned"]==0
files={}
for w,i in zip(raw["files"],index["rows"]):
 assert w["path"] not in files and i["original"]=={k:v for k,v in w.items() if k!="base64"}
 b=base64.b64decode(w["base64"],validate=True)
 assert len(b)==w["bytes"] and sha(b)==w["sha256"]
 assert read(i["decodedPrivate"]["path"],i["decodedPrivate"]["sha256"],i["decodedPrivate"]["bytes"])==b
 files[w["path"]]=b
assert sum(map(len,files.values()))==8279064
C="/Users/m1/builds/pinkha-next-revision-bookmark-controls-255b921a/candidate-r6"
Q=C+"/evidence/bookmark-candidate-r6-20261208/"
def decoded(name):return json.loads(files[Q+name])
native=decoded("receipt.json");sup=json.loads(files[C+"/bookmark-candidate-r6-20261208-supervisor.json"])
manifest=decoded("complete-manifest.json");cases=decoded("actual-cases.json");seal=decoded("seal-readback.json")
outer=json.loads(seen[entry["originalNativeOuter"]["path"]])
assert cases==native["actualCases"]==sup["nativeResult"]["actualCases"]==manifest["actualCases"]==outer["nativeResult"]["actualCases"]
assert tuple(cases[k] for k in ("started","terminal","passed","failed","skipped"))==(15,15,15,0,0)
assert cases["complete15"] and cases["nativeAcceptance"] and cases["rawNativeExit"]==0 and not cases["wholeAppAcceptance"]
assert cases["assertionFailures"]==cases["unexpectedMethodEvents"]==[]
stdout=files[Q+"original-native15.stdout"].decode();stderr=files[Q+"original-native15.stderr"].decode()
events=collections.defaultdict(collections.Counter)
for name,event in re.findall(r"Test Case '-\[PinkhaKitTests\.PinkhaRevisionBookmarksTests (test[^\]]+)\]' (started|passed|failed|skipped)",stdout):
 events[name][event]+=1
assert len(events)==len(set(cases["expected"]))==15 and set(events)==set(cases["methods"])==set(cases["expected"])
for name,e in events.items():
 assert dict(e)=={"started":1,"passed":1}
 assert {k:cases["methods"][name][k] for k in ("started","passed","failed","skipped")}=={"started":1,"passed":1,"failed":0,"skipped":0}
 assert all(line in stdout for line in cases["methods"][name]["events"])
assert len(cases["summaries"])==3 and all(s in stdout and "Executed 15 tests, with 0 failures" in s for s in cases["summaries"])
assert ": error: -[PinkhaKitTests.PinkhaRevisionBookmarksTests " not in stdout and "Build complete!" in stderr
assert native["nativeDispatched"] is True
assert native["nativeExit"]==native["exit"]==sup["exitCode"]==outer["exitCode"]==outer["rawSSHExit"]==outer["supervisorExit"]==0
assert not native["closure_pending"] and not outer["closure_pending"]
assert files[Q+"source-before.json"]==files[Q+"source-after.json"]==files[Q+"source-after-final.json"]
source=decoded("source-before.json");assert source==native["sourceBefore"]==native["sourceAfter"]
assert source["fileCount"]==native["sourceInputCount"]==5 and source["sourceBytes"]==native["sourceInputBytes"]==82759 and native["fixtureMethods"]==15
sourceRows=[]
for rel,x in source["files"].items():
 if x["type"]!="file":continue
 p=N/"candidate/inputs/original-blobs"/x["gitBlob"];b=read(p,x["sha256"],x["bytes"])
 assert hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()==x["gitBlob"]
 assert manifest["trees"]["original-component"][rel]["sha256"]==sha(b) and manifest["trees"]["original-component"][rel]["size"]==len(b)
 sourceRows.append({"componentPath":rel,**row(p)})
 if rel.endswith("PinkhaRevisionBookmarksTests.swift"):
  assert sha(b)=="e0534d54b4df839cbbdaa00e79d7b2c1f3e1387cc58f9c5dcca07a8f960f4f2f"
  assert set(re.findall(r"\bfunc (test\w+)\s*\(",b.decode()))==set(events)
assert len(sourceRows)==5 and sum(x["bytes"] for x in sourceRows)==82759
assert read(X/"native-spec.json")==files[Q+"executed-spec.json"] and read(X/"root-allocation.json")==files[Q+"root-allocation.json"]
assert native["packageSupportBefore"]==native["packageSupportAfter"]=={} and native["originalRouteBefore"]==native["originalRouteAfter"]
for k in ("sourceStable","dependenciesStable","originalRouteStable","sourceAndDependencyProofComplete","custodyComplete","allActualChildrenClosed","innerChildrenClosed","nativeAcceptance","cacheReuseSafe"):assert native[k] is True
assert native["futureCandidateAuthorized"] is native["pendingCandidateAuthorized"] is False
assert sup["wrapperKernelMaxRSSBytes"]==24739840 and sup["resourceBudget"]["memoryBytes"]==25165824
assert sup["wrapperKernelMaxRSSBytes"]<=sup["resourceBudget"]["memoryBytes"] and "wrapperMemoryBudgetExceeded" not in sup
assert not sup["controllerForceKilled"] and not sup["launchIdentityUnknown"]
budget=native["budgetObservations"];final=native["finalResourceObservations"]
for k,v in {"allocatedGrowthBytes":179572736,"selfMaxRSSBytes":43057152,"childMaxRSSBytes":424198144,"conservativeHighWaterSumBytes":467255296}.items():assert budget[k]==final[k]==v
assert budget["announcedNativeDiskBytes"]==2684354560 and budget["announcedNativeMemoryBytes"]==2147483648
assert budget["announcedSourceDiskBytes"]==67108864 and budget["announcedSourceMemoryBytes"]==268435456
assert budget["allocatedGrowthBytes"]==budget["currentAllocatedBytes"]-budget["initialAllocatedBytes"]
assert budget["conservativeHighWaterSumBytes"]==budget["selfMaxRSSBytes"]+budget["childMaxRSSBytes"]
assert final["allocatedGrowthBytes"]<budget["announcedNativeDiskBytes"] and final["conservativeHighWaterSumBytes"]<budget["announcedNativeMemoryBytes"]
transient=native["transientAllocationObservations"]
assert transient=={"activeOwnedNative":False,"completeMissingPathHistoryClaimed":False,"lastNonemptySamplePaths":[],"lastSampleMissingCount":0,"strictOutsidePrivateMutableOutput":True,"totalMissingObservations":0}
members=sum(len(t) for t in manifest["trees"].values());fileBytes=sum(x["size"] for t in manifest["trees"].values() for x in t.values() if x["type"]=="file")
assert members==manifest["members"]==seal["members"]==3387 and fileBytes==seal["fileBytes"]==120781906
assert seal==native["completeCustody"] and all(seal[k] is True for k in ("allMembersReadBack","allOwnedCommandGroupsClosed","liveTreesStable"))
assert seal["bytes"]==48804458 and seal["sha256"]=="e9f7c4e1e3e4307ad12370ea8154954357383c856465a7f7703105cfc968e041"
assert seal["manifestSHA256"]==sha(files[Q+"complete-manifest.json"])=="1a188898ea9d2c42e804b103c4379f814a2d8fb91e28f37ed421735dbaaa28c2"
rawMatches=0
for rel,x in manifest["trees"]["raw-evidence"].items():
 if x["type"]=="file" and Q+rel in files:
  b=files[Q+rel];assert len(b)==x["size"] and sha(b)==x["sha256"];rawMatches+=1
assert rawMatches==29
payload=obj(X/"actual-control-payload-candidate15-r6.private.json");controls=0
for rel,x in manifest["trees"]["frozen-controls"].items():
 if x["type"]=="file":
  y=payload["files"]["inputs/"+rel];b=base64.b64decode(y["base64"],validate=True)
  assert len(b)==y["bytes"]==x["size"] and sha(b)==y["sha256"]==x["sha256"];controls+=1
assert controls==23
assert len(native["actualChildClosure"])==11
assert all(all(x[k] for k in ("parentReaped","closureVerified","pidAbsent","groupAbsent")) for x in native["actualChildClosure"])
assert len(outer["localClosure"])==2 and all(all(x[k] for k in ("parentReaped","closureVerified","pidAbsent","groupAbsent")) for x in outer["localClosure"])
assert len(outer["remoteSnapshot"]["processes"])==13 and all(x["pidAbsent"] and x["groupAbsent"] for x in outer["remoteSnapshot"]["processes"])
assert outer["allRemoteProcessesClosed"] and outer["allLocalProcessesClosed"]
for x in outer["remoteSnapshot"]["files"].values():
 if x["path"] in files:
  b=files[x["path"]];assert len(b)==x["bytes"] and sha(b)==x["sha256"]
assert sup["innerReceipt"]["sha256"]==sha(files[Q+"receipt.json"]) and sup["innerReceipt"]["bytes"]==len(files[Q+"receipt.json"])
assert sup["innerLease"]["sha256"]==sha(files[sup["innerLease"]["path"]]) and sup["innerLease"]["state"]=="finished"
assert len(entry["all7OriginalGCPFiles"])==7
for x in entry["all7OriginalGCPFiles"]:read(x["path"],x["sha256"],x["bytes"])
transport=json.loads(seen[entry["rawReaderTransport"]["path"]])
assert transport["error"] is None and transport["allOwnedGroupsClosed"] and len(transport["rows"])==1
t=transport["rows"][0];assert t["reaped"] and t["pidState"]==t["groupState"]=="ESRCH" and t["exitCode"]==0
closure=obj(P/"original-gcp-native-controller-and-transports-closure-r6.json","1c631d2cefcc6fe61ffebd56d9f5767b5a64bf64794a62c6fdd73c374d8876c9",505)
assert closure["allObservedAbsent"] and {x["pid"] for x in closure["rows"]}=={3264420,3264423,3264653}
assert all(x["groupState"]==x["pidState"]=="ESRCH" and x["noSignalsSent"] for x in closure["rows"])
safe=json.loads(seen[entry["safeSummary"]["path"]])
assert all(x["states"]["pid"]==x["states"]["group"]=="ESRCH" for x in safe["freshRawReaderGCPIdentityAbsences"])
assert {x["number"] for x in safe["freshRawReaderGCPIdentityAbsences"]}=={3273755,3273756,3273757}
for p,b in list(seen.items()):assert read(p)==b
proof={"schema":"pinkha.root.independent-original-bookmark15-r6-terminal-qualification/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"owner":"agent-47d24eb4e77347f6a89ad79ed46edd17","conversation":"conv-255b921ab603498188a57fe1ea49dfdb","run":"chat-244d5457ef784b1384cfaa7e4fc4d880","classification":"Own safe derivative only; no raw foreign canonical lease payloads","originalEntry":row(P/"COMPLETE_ORIGINAL_R6_INTAKE_ENTRY.json"),"independentChecker":row(Path(__file__)),"fullyReadPhysicalBodies":len(seen),"completeReadInputs":[row(p) for p in sorted(seen)],"originalFullWireBytes":len(wire),"originalDecodedBodies":36,"originalDecodedBytes":8279064,"allOriginalBodiesStable":True,"all23OriginalFrozenControlPayloadBodiesDecodedAndBound":True,"actualJob":"job_ae6744ec8810","actualIntakeJob":"job_366709eafc0b","actualCounts":{"started":15,"terminal":15,"passed":15,"failed":0,"skipped":0},"originalFixtureMethods":list(cases["expected"]),"originalFiveSourceBindings":sourceRows,"nativeExit":0,"supervisorExit":0,"outerExit":0,"nativeComponentAcceptance":True,"wholeAppAcceptance":False,"originalNative11ChildClosures":True,"originalMac13Closures":True,"originalNativeTwoSSHClosures":True,"originalGCPControllerAndTransportsProof":row(P/"original-gcp-native-controller-and-transports-closure-r6.json"),"originalTerminalReaderGCPClosures":True,"rawReaderMacSelfAbsenceIndependentlyObserved":False,"supervisorMemory":{"kernelMaxRSSBytes":24739840,"unchangedLimitBytes":25165824,"remainingBytes":425984},"nativeKernelResourceObservations":final,"kernelResourceCaveat":"Self and reaped-child high-water observations, not a sampled simultaneous physical peak.","actualTransientAllocationObservations":transient,"producerArchiveTuple":seal,"producerManifestMembers":3387,"producerManifestRegularFileBytes":120781906,"manifestRawEvidenceBodiesIndependentlyCompared":29,"independentArchiveByteReadPerformed":False,"independentLiveTreeReadPerformed":False,"all7OriginalGCPOuterFilesRead":True,"nativeInvocationsByThisChecker":0,"MacInvocationsByThisChecker":0,"signalsByThisChecker":0,"earlier13PASS2FAILAndR5FailuresUnmodified":True,"physicalArtifactsRetained":True,"foreignOwnerRelease":False,"futureNativeAuthority":False}
out=D/"root-original-bookmark15-r6-actual-terminal-qualification-r1.json"
with out.open("xb") as f:f.write((json.dumps(proof,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode())
read(out)
print(json.dumps({"qualification":row(out),"actualCounts":proof["actualCounts"],"nativeComponentAcceptance":True,"wholeAppAcceptance":False,"fullReadBodies":proof["fullyReadPhysicalBodies"],"supervisorPeakBytes":24739840,"archiveIndependentRead":False}))
