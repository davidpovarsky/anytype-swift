from pathlib import Path
import base64,json,hashlib,datetime,os,re,collections,gzip
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
A=B/"atomic-storage-release-preclaim"
N=A/"baseline-r4-independent-custody-r1/complete-bootstrap-receipt-selection-r3"
Q=N/"actual-complete-readback-r3"
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def info(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlobSHA":blob(b)}
def load_exact(p,h,n=None):
 b=p.read_bytes();assert sha(b)==h,(str(p),"hash")
 if n is not None:assert len(b)==n,(str(p),"bytes")
 return b
def put(p,b):
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 return info(p)
def jb(v):return (json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
p=Q/"complete-original-40-body-readback-r3.json"
proof=json.loads(load_exact(p,"553564f5c15f6fa17ce3c1dd51d2367743ab13859a0e9f88e1a23b242d201fd1",59401))
wp=Q/"full22-witness-json-bodies-r3.json"
w=json.loads(load_exact(wp,"75f0be9c0a3fa841dbd16278e516d3ecafb77f59496ed64b7b9d58e7d9d2204e",53346))
rawp=N/"execution/stdout.txt";raw=load_exact(rawp,"e013d4f835a8f5112f5cfc8dd5cd80cf140de5d239f1a0d4440ea4ead7cd3591",7314839)
actual=json.loads(raw)
cp=A/"baseline-r4-actual-result-observation-r1/raw-originals/000-actual-cases.json"
cases=json.loads(load_exact(cp,"bec6ca437b537af1ce997e3e69bba19052efb244be2bd3492a8511cf9a02b185",29796))
ip=A/"native-acceptance-source-r4-pcm-tmp-baseline/baseline/inputs/original-package-inputs.json"
inputs=json.loads(load_exact(ip,"86f43397c34d506540dbe14cabe2e3ba8e692c91307ef4586a799e4b5bac0c30",204187))
fixture=inputs["newIdenticalFixture"]["content"].encode()
assert len(fixture)==27334 and sha(fixture)=="a95fa6ba97b995b37886c1f3f21af439f0e587ea5c220937fa5b4471a65c5946"
source=fixture.decode()
rp=B/"atomic-baseline-r4-final-reader-root-observation-r1.json"
rootraw=load_exact(rp,"315918da6b35bc994135ef382fe07eb0aceac18f6d27787519d6a645d7719cb0",4796);root=json.loads(rootraw)
assert root["original75863Closed"] and root["actualMacObservation"]["originalReader"]=={"groupMembers":[],"groupState":"ESRCH","notSignalAuthority":True,"pgid":75863,"pid":75863,"pidState":"ESRCH"}
assert root["originalReceipt"]["sha256"]=="dc8f1f4bae6dba67167e5e9715b07813799e186a29000b8ef64c9acf84f1c668"
assert root["actualMacObservation"]["currentObserverSelfAbsenceClaimed"] is False
assert proof["fullArchiveAndLiveCustodyPass"] and actual["custodyPass"]
assert proof["all198PriorRawBodiesReverified"] and proof["all237BindingsVerified"]
assert actual["nativeAcceptance"] is False and actual["candidateExecutionAuthorized"] is False
assert proof["totalRawBodyBytes"]==2295268 and proof["witnessBytes"]==23032
assert proof["actualNativeResult"]=={"counts":{"failedTests":7,"passedTests":3,"skippedTests":0,"totalTestCount":10},"exit":65,"nativeAcceptance":False}
assert proof["wrapperBudgetFailure"]=={"erasedByCustody":False,"wrapperAllowanceBytes":25165824,"wrapperKernelMaxRSSBytes":33161216,"wrapperMemoryBudgetExceeded":True}
assert all(x["pidAbsent"] and x["groupAbsent"] and not x["signalsSent"] for x in proof["independentGCPClosure"])
# Preserve the exact checker, including any future checker-only diagnostic, before qualification.
checker=put(Q/"qualify-original22-witnesses-r3.py",Path(__file__).read_bytes())
full_body_rows=[]
for row in proof["full40Bodies"]:
 b=load_exact(Path(row["local"]["path"]),row["local"]["sha256"],row["local"]["bytes"])
 assert sha(b)==row["metadata"]["sha256"] and len(b)==row["metadata"]["size"]
 full_body_rows.append({"originalPath":row["originalPath"],"local":row["local"],"fullBytesMatched":True})
assert len(full_body_rows)==40
for name,row in w.items():
 b=load_exact(Path(row["local"]["path"]),row["sha256"],row["bytes"])
 assert json.loads(b)==row["body"] and Path(row["path"]).name==name
 assert any(v["originalPath"]==row["path"] and v["local"]==row["local"] for v in proof["full40Bodies"])
manifest=w["manifest.json"]["body"]
source_names=re.findall(r"^    func (test[A-Za-z0-9_]+)\(\)",source,re.M)
assert len(source_names)==10
source_ids=sorted("AtomicStorageReleaseTests/"+n+"()" for n in source_names)
case_map={c["sourceCase"]:c for c in cases["cases"]}
assert len(case_map)==10 and sorted(case_map)==source_ids==sorted(cases["expected"])
assert cases["counts"]==proof["actualNativeResult"]["counts"] and cases["complete10"] and not cases["unexpectedCases"]
assert cases["rawNativeExit"]==65 and cases["nativeAcceptance"] is False
assert len(manifest)==10 and sorted(m["testIdentifier"] for m in manifest)==source_ids
flat=[a["exportedFileName"] for m in manifest for a in m["attachments"]]
assert len(flat)==21 and len(set(flat))==21 and set(flat)==set(w)-{"manifest.json"}
kinds=collections.Counter(w[n]["body"]["kind"] for n in flat)
assert kinds=={"actual-deinit-reentry":8,"owned-thread-drain":11,"original-access-order":1,"concurrent-original-API":1}
assert sum(w[n]["bytes"] for n in flat)==11229 and sum(v["bytes"] for v in w.values())==23032
release_specs={
 "testSequentialSettersReleaseEachReplacedReferenceAfterUnlock":({"1":[2],"2":[3]},{"1":"first","2":"second"}),
 "testNilSetterReleasesTheLastOptionalReferenceAfterUnlock":({"1":[]},{"1":"setter"}),
 "testNonoptionalReferenceSetterPermitsReentryDuringDeinit":({"1":[2]},{"1":"setter"}),
 "testReferenceInsideAValueIsReleasedAfterUnlock":({"1":[2,2]},{"1":"setter"}),
 "testEveryReferenceInAReplacedArrayCanObserveTheNewOrderedValue":({"1":[5,4],"2":[5,4],"3":[5,4]},{"1":"setter","2":"setter","3":"setter"}),
 "testGetterSnapshotKeepsTheOldReferenceAliveUntilItsOwnerReleasesIt":({"1":[2]},{"1":"externalRelease"}),
 "testAssigningTheSameInstanceDoesNotReleaseItBeforeLaterRemoval":({"1":[]},{"1":"remove"}),
 "testDeinitCanCompleteAnotherOriginalSetterBeforeTheFirstSetterReturns":({"1":[2,3]},{"1":"setter"})
}
drain_rows=[];release_rows=[];case_rows=[];failure_rows=[]
def require_drain(body,file_name):
 d=body["drain"]
 assert d["groupCompleted"] is True and d["allThreadsFinished"] is True and d["unfinishedNames"]==[]
 assert d["names"] and len(d["names"])==len(set(d["names"]))
 drain_rows.append({"file":file_name,"kind":body["kind"],"drain":d,"actualOwnedThreadsFinished":True})
 return d
for m in manifest:
 ident=m["testIdentifier"];c=case_map[ident];name=ident.split("/")[1][:-2]
 assert c["nativeIdentifier"]==ident==c["nativeNode"]["nodeIdentifier"]
 assert c["nativeNode"]["nodeType"]=="Test Case" and c["result"]==c["nativeNode"]["result"]
 assert m["testIdentifierURL"]==c["nativeNode"]["nodeIdentifierURL"]
 attachments=sorted(m["attachments"],key=lambda a:a["timestamp"])
 items=[(a["exportedFileName"],w[a["exportedFileName"]]["body"]) for a in attachments]
 failures=[x["name"] for x in c["nativeNode"].get("children",[]) if x.get("nodeType")=="Failure Message"]
 assert len(failures)==len(c["nativeNode"].get("children",[]))
 for a in attachments:
  assert a["deviceId"]=="00006020-001C403E2233C01E" and a["deviceName"]=="My Mac"
  assert a["configurationName"]=="Test Scheme Action"
 first=source.index("    func "+name+"()")
 next_func=source.find("\n    func ",first+1)
 next_private=source.find("\n    private func ",first+1)
 ends=[i for i in (next_func,next_private) if i!=-1]
 fn=source[first:min(ends) if ends else len(source)].encode()
 row={"sourceCase":ident,"sourceFunctionBytes":len(fn),"sourceFunctionSHA256":sha(fn),
      "actualResult":c["result"],"attachments":[{"file":n,"kind":v["kind"],"body":w[n]["local"]} for n,v in items],
      "actualFailureMessages":failures,"semanticEvidenceComplete":True}
 if name in release_specs:
  expected,origins=release_specs[name]
  reentry=[(n,v) for n,v in items if v["kind"]=="actual-deinit-reentry"]
  drains=[(n,v) for n,v in items if v["kind"]=="owned-thread-drain"]
  assert len(reentry)==1 and len(drains)==(2 if name in ["testSequentialSettersReleaseEachReplacedReferenceAfterUnlock","testGetterSnapshotKeepsTheOldReferenceAliveUntilItsOwnerReleasesIt","testAssigningTheSameInstanceDoesNotReleaseItBeforeLaterRemoval"] else 1)
  f,v=reentry[0];s=v["witness"]
  assert v["expected"]==expected and v["origins"]==origins and v["drained"] is True and v["membershipExact"] is True
  ids=sorted(map(int,expected))
  assert sorted(r["id"] for r in s["releases"])==ids==sorted(r["id"] for r in s["reads"])
  ev=s["events"];assert len(ev)==len(set(ev))
  reads={r["id"]:r for r in s["reads"]}
  expected_failures=[];local_releases=[]
  for r in s["releases"]:
   i=r["id"];key=str(i);origin=origins[key];rd=reads[i]
   assert r["readerEnteredInTime"] is True
   assert type(r["threadID"]) is int and r["threadID"]>0 and r["threadID"]==s["operationThreads"][origin]
   assert type(rd["threadID"]) is int and rd["threadID"]>0 and rd["threadID"]!=r["threadID"]
   assert rd["ids"]==expected[key]
   assert ev.index("operation.start."+origin)<ev.index("deinit.enter."+key)<ev.index("read.enter."+key)
   assert ev.index("read.enter."+key)<ev.index("deinit.exit."+key)<ev.index("operation.return."+origin)
   ret=ev.index("read.return."+key);end=ev.index("deinit.exit."+key)
   is_external=origin=="externalRelease"
   assert r["readerReturnedBeforeDeinitEnd"] is is_external
   assert (ret<end) if is_external else (end<ret)
   if not is_external:
    expected_failures += [
     "XCTAssertTrue failed - Actual original storage reentry did not complete while deinit "+key+" was active. A later drain does not erase this timeout.",
     'XCTAssertLessThan failed: ("'+str(ret)+'") is not less than ("'+str(end)+'")']
   rr={"sourceCase":ident,"id":i,"origin":origin,"readerEnteredInTime":True,
       "readerReturnedBeforeDeinitEnd":r["readerReturnedBeforeDeinitEnd"],"releaseThread":r["threadID"],
       "readerThread":rd["threadID"],"distinctRealThreads":True,"actualRead":rd["ids"],
       "actualReadReturnEventIndex":ret,"actualDeinitExitEventIndex":end,"timeoutRemainsFailure":not is_external}
   release_rows.append(rr);local_releases.append(rr)
  assert collections.Counter(failures)==collections.Counter(expected_failures),(ident,failures,expected_failures)
  assert c["result"]==("Passed" if name=="testGetterSnapshotKeepsTheOldReferenceAliveUntilItsOwnerReleasesIt" else "Failed")
  for dn,dv in drains:
   d=require_drain(dv,dn);ds=dv["witness"]
   assert s["events"][:len(ds["events"])]==ds["events"]
   assert s["releases"][:len(ds["releases"])]==ds["releases"] and s["reads"][:len(ds["reads"])]==ds["reads"]
   assert all(s["operationThreads"][k]==val for k,val in ds["operationThreads"].items())
  assert drains[-1][1]["witness"]==s
  if name=="testSequentialSettersReleaseEachReplacedReferenceAfterUnlock":
   assert ev.index("operation.return.first")<ev.index("operation.start.second")
   assert [r["id"] for r in drains[0][1]["witness"]["releases"]]==[1]
   assert sorted(drains[0][1]["drain"]["names"])==["ASR.operation.first","ASR.reader.1"]
   assert sorted(drains[1][1]["drain"]["names"])==["ASR.operation.second","ASR.reader.2"]
  elif name in ["testGetterSnapshotKeepsTheOldReferenceAliveUntilItsOwnerReleasesIt","testAssigningTheSameInstanceDoesNotReleaseItBeforeLaterRemoval"]:
   early="setter" if name.startswith("testGetter") else "sameInstance"
   late="externalRelease" if early=="setter" else "remove"
   assert drains[0][1]["witness"]["releases"]==[] and drains[0][1]["witness"]["reads"]==[]
   assert drains[0][1]["drain"]["names"]==["ASR.operation."+early]
   assert ev.index("operation.return."+early)<ev.index("deinit.enter.1")
   assert sorted(drains[1][1]["drain"]["names"])==["ASR.operation."+late,"ASR.reader.1"]
  else:
   assert sorted(drains[0][1]["drain"]["names"])==sorted(["ASR.operation.setter"]+["ASR.reader."+str(i) for i in ids])
  row["releaseObservations"]=local_releases
  row["laterDrainDoesNotRepairFailedReentry"]=True
 elif name=="testOriginalAccessKeepsItsMutationAndReturnValueSerializedWithTheSetter":
  assert len(items)==1;f,v=items[0];assert v["kind"]=="original-access-order"
  d=require_drain(v,f);assert sorted(d["names"])==["ASR.access","ASR.contendingSetter"]
  assert v["accessStarted"] is True and v["setterStarted"] is True and v["setterReturnedDuringHeldAccess"] is False
  assert v["log"]["errors"]==[] and v["log"]["results"]==[7]
  assert v["log"]["events"]==["access.inside","setter.aboutToCall","access.return","setter.return"]
  assert c["result"]=="Passed" and not failures
  row["boundedOriginalAccessNonreturnMilliseconds"]=100
  row["claimLimit"]="Actual bounded original access-order witness; no proof about all schedules. Final storage 99/100 assertions are supported by the unchanged XCTest result, not invented JSON fields."
 elif name=="testConcurrentOriginalSetGetAndAccessKeepWholeValuesAndReleaseEveryReference":
  assert len(items)==1;f,v=items[0];assert v["kind"]=="concurrent-original-API"
  d=require_drain(v,f);assert sorted(d["names"])==["ASR.concurrent."+str(i) for i in range(4)]
  log=v["log"];assert v["allEntered"] is True and log["errors"]==[]
  assert sorted(log["finishedWorkers"])==list(range(4))
  assert sorted(log["workerThreads"])==list(map(str,range(4))) and len(set(log["workerThreads"].values()))==4
  assert all(type(i) is int and i>0 for i in log["workerThreads"].values())
  assert log["reads"]==96 and sorted(log["released"])==list(range(1,49))
  assert c["result"]=="Passed" and not failures
  row["concurrentOriginalAPI"]={"realDistinctThreads":4,"workerIterationsEach":12,"actualReads":96,"actualUniqueReleases":48,"allOwnedThreadsFinished":True,"wholeValues":True}
 else:raise AssertionError(("Unexpected original method",name))
 failure_rows.extend({"sourceCase":ident,"message":msg} for msg in failures)
 case_rows.append(row)
assert len(release_rows)==11 and sum(r["readerReturnedBeforeDeinitEnd"] is False for r in release_rows)==10
assert len(failure_rows)==20 and len(drain_rows)==13 and len(case_rows)==10
assert sum(c["actualResult"]=="Failed" for c in case_rows)==7
assert sum(c["actualResult"]=="Passed" for c in case_rows)==3
report={
 "schema":"pinkha.atomic-r4-original22-witness-semantic-qualification/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "agent":"agent-8af61d3d52e94198b2d2a0e250635bbb","run":"chat-f4487ab8e6b34c8dabbdda5d676e76ed",
 "verdict":"QUALIFIED_ACTUAL_FAILING_BASELINE","exportedWitnessContentQualified":True,
 "qualifiedMethodCount":10,"actualCounts":cases["counts"],"actualNativeExit":65,
 "nativeAcceptance":False,"baselineProductPass":False,"candidateExecutionAuthorized":False,
 "rootBaselineDisposition":"PENDING_ROOT","resourceRelease":False,"newNativeInvocations":0,"MacReadsByThisChecker":0,
 "baselineSource":"523cfc1622fa9b7ea749fb4b95b0f8f6d614e771","candidateProductSource":"e1d56f2a1474cb486e1acd475670470fe6b7be5a",
 "identicalOriginalFixture":{"path":"Modules/AnytypeCore/Tests/AnytypeCoreTests/AtomicStorageReleaseTests.swift","bytes":len(fixture),"sha256":sha(fixture),"gitBlobSHA":blob(fixture),"wholeInput":info(ip)},
 "checker":checker,"actualCases":info(cp),"completeWitnessBodies":info(wp),"fullActualOutput":info(rawp),
 "actualCustodyProof":info(p),"originalReaderClosure":info(rp),"originalReader75863IndependentlyAbsent":True,
 "rootObserver76527SelfAbsenceNotClaimed":True,"actualGCPClosure":proof["independentGCPClosure"],
 "full40OriginalBodiesReverified":full_body_rows,"full22OriginalWitnesses":22,"witnessTotalBytes":23032,
 "exactManifestCoversEveryOriginalMethod":True,"eachAttachmentUniquelyAssociatedByOriginalXCResultExportManifest":True,
 "attachmentIsAssociatedWithFailureFieldIsNotATestVerdict":True,
 "witnessKindCounts":dict(kinds),"caseQualifications":case_rows,"releaseObservations":release_rows,
 "immutableReleaseTimeoutCount":10,"actualReentrySuccessCount":1,"actualOriginalFailureMessages":failure_rows,
 "ownedThreadDrainObservations":drain_rows,"all13DrainObservationsShowRealThreadCompletion":True,
 "all237BindingsAnd198RawBodiesReverifiedByOriginalRead":True,"archiveAndAll11888MembersCustodyPass":True,
 "archive":proof["archive"],"completeControlNodes":2284,"completeControlRegularFiles":2276,
 "wrapperBudgetFailure":proof["wrapperBudgetFailure"],
 "priorR1R2FailuresRetained":["job_8c22a7ca4bcf","job_fa408ed16e5f"],
 "priorR1R2RemoteReaderIDsRemainUnknown":True,
 "currentResourceCommitmentMiB":{"disk":160,"memory":256,"reader232MiBIncludedOnce":True},
 "claimLimits":["No App/iOS/iPad or full project acceptance.","No candidate execution or acceptance.","All seven actual baseline method failures and the 31.625MiB/24MiB wrapper failure remain failures.","Array element destruction order is not asserted.","No active process, file, cache, lease, archive or source is modified by this GCP-only qualification."]
}
out=put(Q/"complete-original22-witness-semantic-qualification-r3.json",jb(report))
rootcopy=put(Q/"root-original-reader75863-independent-observation-r1.json",rootraw)
compressed=gzip.compress(raw,compresslevel=9,mtime=0);assert gzip.decompress(compressed)==raw
gz=put(Q/"complete-original-custody-stdout-r3.json.gz",compressed)
lossless=put(Q/"complete-original-custody-lossless-envelope-r3.json",jb({"schema":"pinkha.atomic-r4-original-custody-lossless-public-envelope/1","original":info(rawp),"gzip":gz,"decodedBytes":len(raw),"decodedSHA256":sha(raw),"completeByteEqualityVerified":True,"fullReadResultUnmodified":True,"archiveCopiedToGCP":False}))
print(json.dumps({"qualification":out,"verdict":report["verdict"],"qualifiedMethods":10,"actualCounts":cases["counts"],"immutableTimeouts":10,"releaseSuccesses":1,"ownedThreadDrains":13,"rootClosureCopy":rootcopy,"compressedRaw":gz,"losslessProof":lossless,"checker":checker},ensure_ascii=False))
