from pathlib import Path
import base64,json,hashlib,datetime,os,re,collections,gzip
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
A=B/"anytypecore-four-fixture-cohort-preclaim"
N=A/"candidate-r5-independent-custody-r1"
Q=N/"actual-complete-readback-r1"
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
p=Q/"complete-original-88-body-readback-r1.json"
proof=json.loads(load_exact(p,"9e43d7ce33cd0cfdaf515531451f06c4e1248cc70d12c6236dcd93f99b942d22",102659))
wp=Q/"full64-witness-utf8-bodies-r1.json"
w=json.loads(load_exact(wp,"f5e4159903c748cfd29ffbb8728e2187bca8155487e9d2f15528be22ca0531fb",103003))
rawp=N/"execution/stdout.txt";raw=load_exact(rawp,"a18603e7f8eacd8f0d5b662758e831445235d3b2022cf5308b7c7abb845bbebb",6774954)
actual=json.loads(raw)
cp=A/"candidate-r5-actual-outcome-intake-r1/raw-originals/000-actual-cases.json"
cases=json.loads(load_exact(cp,"d6263b6627956ab8e77cdb3f606a0527c1bb4329ba05db7322c8a14035950f03",96748))
ip=A/"native-controller-r6-protoc-extraction-candidate/inputs/original-package-inputs.json"
inputs=json.loads(load_exact(ip,"2e97c6a08e0972403c8235dddea36965a05573b8d55125c1f6ad09665917a397",265863))
assert proof["fullArchiveAndLiveCustodyPass"] and actual["custodyPass"]
assert proof["all198PriorRawBodiesReverified"] and proof["all285BindingsVerified"]
assert actual["nativeAcceptance"] is True and actual["candidateExecutionAuthorized"] is False
assert proof["totalRawBodyBytes"]==2703247 and proof["witnessBytes"]==47239
assert proof["actualNativeResult"]=={"counts":{"failedTests":0,"passedTests":40,"skippedTests":0,"totalTestCount":40},"exit":0,"nativeAcceptance":True}
assert proof["wrapperBudgetFailure"]=={"erasedByCustody":False,"wrapperAllowanceBytes":25165824,"wrapperKernelMaxRSSBytes":34275328,"wrapperMemoryBudgetExceeded":True}
assert all(x["pidAbsent"] and x["groupAbsent"] and not x["signalsSent"] for x in proof["independentGCPClosure"])
assert proof["readerIndependentAbsenceObserved"] is False and proof["readerSelfClosureLimitationPreserved"] is True
# Preserve the exact GCP-only checker before semantic assertions. No native command is invoked.
checker=put(Q/"qualify-original64-witnesses-r1.py",Path(__file__).read_bytes())
full_body_rows=[]
for row in proof["full88Bodies"]:
 b=load_exact(Path(row["local"]["path"]),row["local"]["sha256"],row["local"]["bytes"])
 assert sha(b)==row["metadata"]["sha256"] and len(b)==row["metadata"]["size"]
 full_body_rows.append({"originalPath":row["originalPath"],"local":row["local"],"fullBytesMatched":True})
assert len(full_body_rows)==88
for name,row in w.items():
 b=load_exact(Path(row["local"]["path"]),row["sha256"],row["bytes"])
 assert b.decode("utf-8")==row["body"] and row["format"]=="utf-8" and Path(row["path"]).name==name
 assert any(v["originalPath"]==row["path"] and v["local"]==row["local"] for v in proof["full88Bodies"])
manifest=json.loads(w["manifest.json"]["body"])
fixture_pins={
 "SynchronizedArrayThrowingIterationTests":(13464,"9a324fdf9dc9e775e7bdb418d2370f1237494dd1166702c5b4629dbd6806887e"),
 "HandlerKeyStorageRegistrationTests":(16423,"71fc7adc33aed1080f2195f34d753f270fcbfd87339fb2aae7cac73046691483"),
 "SynchronizedDictionaryReleaseTests":(16619,"6582498b49edac0f9908b851e2628b59139e4cf201011d44826c4d8fd41864a4"),
 "SynchronizedArrayReleaseTests":(18993,"3285bb3a9f148db3cf04457a804f3a637947c02a198bdfb8cd7547bdc250be72")
}
assert len(inputs["newIdenticalFixtures"])==4 and inputs["methods"]==40
sources={};function_bodies={};source_ids=[];fixture_rows=[]
for fixture in inputs["newIdenticalFixtures"]:
 cls=fixture["testClass"];body=fixture["content"].encode()
 assert cls in fixture_pins and (len(body),sha(body))==fixture_pins[cls]
 assert sha(body)==fixture["sha256"] and blob(body)==fixture["gitBlob"]
 source=body.decode();sources[cls]=source
 names=re.findall(r"^    func (test[A-Za-z0-9_]+)\(\)",source,re.M)
 assert len(names)==10 and names==fixture["methods"]
 for name in names:
  ident=cls+"/"+name+"()";source_ids.append(ident)
  start=source.index("    func "+name+"()")
  next_func=source.find("\n    func ",start+1)
  next_private=source.find("\n    private func ",start+1)
  mark=source.find("\n    // MARK:",start+1)
  ends=[i for i in (next_func,next_private,mark) if i!=-1]
  fn=source[start:min(ends) if ends else len(source)]
  function_bodies[ident]=fn
 fixture_rows.append({"path":fixture["path"],"testClass":cls,"bytes":len(body),"sha256":sha(body),"gitBlobSHA":blob(body),"methods":names,"identicalOriginalFixture":True})
case_map={c["sourceCase"]:c for c in cases["cases"]}
assert len(case_map)==40 and sorted(case_map)==sorted(source_ids)==sorted(cases["expected"])==sorted(inputs["expectedCases"])
assert cases["counts"]==proof["actualNativeResult"]["counts"] and cases["complete40"] and not cases["unexpectedCases"]
assert cases["actualNativeCaseNodes"]==40 and cases["rawIssueDescriptions"]==[]
assert cases["rawNativeExit"]==0 and cases["nativeAcceptance"] is True
assert cases["summaryExit"]==cases["testsExit"]==cases["attachmentExportExit"]==0
assert cases["resultBundlePresent"] is True and cases["exportedWitnessContentQualified"] is False
assert cases["currentApplicationCallerClaim"] is False and cases["wholeAppAcceptance"] is False
assert set(cases["fixtureCohorts"])==set(fixture_pins)
for cls,c in cases["fixtureCohorts"].items():
 assert c["complete10"] and (c["passed"],c["failed"],c["skipped"])==(10,0,0)
 assert sorted(x["sourceCase"] for x in c["actualCases"])==sorted(i for i in source_ids if i.startswith(cls+"/"))
assert len(manifest)==32 and len(set(m["testIdentifier"] for m in manifest))==32
assert set(m["testIdentifier"] for m in manifest)<=set(source_ids)
flat=[a["exportedFileName"] for m in manifest for a in m["attachments"]]
assert len(flat)==63 and len(set(flat))==63 and set(flat)==set(w)-{"manifest.json"}
assert sum(w[n]["bytes"] for n in flat)==9916 and sum(v["bytes"] for v in w.values())==47239
manifest_map={m["testIdentifier"]:m for m in manifest}
release_expectations={}
for ident,fn in function_bodies.items():
 match=re.search(r"finish\(witness, expected: \[(.*?)\]",fn,re.S)
 if match:
  expected=json.loads("{"+match.group(1)+"}")
  assert expected and all(isinstance(k,str) and isinstance(v,str) for k,v in expected.items())
  release_expectations[ident]=expected
assert len(release_expectations)==17
nonthrow_names={
 "testEmptyIterationDoesNotCallThrowingBodyAndReleasesLock",
 "testNonthrowingIterationPreservesOrderDuplicatesAndStorage",
 "testErrorCaughtInsideCallbackDoesNotEscapeOrStopIteration"
}
parallel_names={
 "SynchronizedDictionaryReleaseTests/testConcurrentOriginalMutationsAndSnapshotsDrainEveryIntroducedOperation()":"parallel-original-operations",
 "SynchronizedArrayReleaseTests/testConcurrentOriginalAppendsRemovalsAndSnapshotsDrainEveryOperation()":"parallel-original-array-operations"
}
release_rows=[];case_rows=[];kinds=collections.Counter();throwing_observations=0;json_attachment_count=0;text_attachment_count=0
for ident in sorted(source_ids):
 c=case_map[ident];cls,name=ident.split("/");name=name[:-2]
 fn=function_bodies[ident];fb=fn.encode()
 assert c["nativeIdentifier"]==ident==c["nativeNode"]["nodeIdentifier"]
 assert c["nativeNode"]["nodeType"]=="Test Case" and c["result"]==c["nativeNode"]["result"]=="Passed"
 assert c["nativeNode"].get("children",[])==[]
 m=manifest_map.get(ident)
 attachments=[] if m is None else sorted(m["attachments"],key=lambda a:(a["timestamp"],a["exportedFileName"]))
 if m is not None:assert m["testIdentifierURL"]==c["nativeNode"]["nodeIdentifierURL"]
 items=[(a["exportedFileName"],w[a["exportedFileName"]]["body"]) for a in attachments]
 for a in attachments:
  assert a["deviceId"]=="00006020-001C403E2233C01E" and a["deviceName"]=="My Mac"
  assert a["configurationName"]=="Test Scheme Action" and a["isAssociatedWithFailure"] is False
 row={"sourceCase":ident,"sourceFunctionBytes":len(fb),"sourceFunctionSHA256":sha(fb),"actualResult":"Passed",
      "attachments":[{"file":n,"rawUTF8Body":t,"local":w[n]["local"]} for n,t in items],
      "actualFailureMessages":[],"nativeNode":c["nativeNode"]}
 if ident in release_expectations:
  assert len(items)==1
  name0,text0=items[0];value=json.loads(text0);expected=release_expectations[ident]
  assert set(value)=={"kind","expected","readerOperationsAndQueueDrained","readRecords","releaseRecords","unresolvedObjectsRetained"}
  assert value["kind"]=="actual-deinit-reentrant-original-read" and value["expected"]==expected
  assert value["readerOperationsAndQueueDrained"] is True and value["unresolvedObjectsRetained"] is False
  reads=value["readRecords"];releases=value["releaseRecords"]
  assert len(reads)==len(releases)==len(expected)
  assert sorted(x["label"] for x in reads)==sorted(x["label"] for x in releases)==sorted(expected)
  for rd in reads:assert set(rd)=={"label","value"} and rd["value"]==expected[rd["label"]]
  for release in releases:
   assert set(release)=={"label","readerStarted","readerReturnedBeforeDeinitFinished"}
   assert release["readerStarted"] is True and release["readerReturnedBeforeDeinitFinished"] is True
   release_rows.append({"sourceCase":ident,"label":release["label"],"expectedRead":expected[release["label"]],
                        "actualReaderBodyEntered":True,"actualReadReturnedDuringDeinit":True,
                        "originalReaderOperationsAndQueueDrained":True,"file":name0})
  row["semanticEvidenceQualified"]=True;row["expectedDerivedFromPinnedOriginalFunction"]=expected
  row["claimLimit"]="Actual reader-body and return witnesses plus group/barrier completion; no kernel-thread identity or closure-deallocation claim."
  kinds[value["kind"]]+=1;json_attachment_count+=1
 elif ident in parallel_names:
  assert len(items)==1;value=json.loads(items[0][1])
  assert value=={"errors":[],"kind":parallel_names[ident],"operationsDrained":True,"queueBarrierReached":True,"readers":1,"unresolvedObjectsRetained":False,"workers":4}
  assert "for worker in 0..<4" in fn and "for index in 0..<64" in fn
  row["semanticEvidenceQualified"]=True;row["actualWorkers"]=4;row["actualReaders"]=1
  row["claimLimit"]="Actual original workers/reader completed and queue barrier reached. Final complete-value membership assertions are supported by the unchanged Passed XCTest case."
  kinds[value["kind"]]+=1;json_attachment_count+=1
 elif cls=="SynchronizedArrayReleaseTests" and name=="testPredicateKeepsItsOriginalAtomicBoundaryAgainstARealReader":
  assert len(items)==1;value=json.loads(items[0][1])
  assert value=={"errors":[],"kind":"held-original-predicate-and-reader","operationsDrained":True,"predicateEntered":True,"queueBarrierReached":True,"readerEntered":True,"readerReturnedDuringHeldObservation":False,"reads":[[1,3,5]],"unresolvedObjectsRetained":False,"visits":[0,1,2,3,4,5]}
  assert ".milliseconds(100)" in fn and "XCTAssertFalse(returnedWhileHeld" in fn
  row["semanticEvidenceQualified"]=True;row["actualBoundedNonreturnMilliseconds"]=100
  row["claimLimit"]="One actual reader did not return during the original 100 ms held-predicate observation; no universal scheduling claim."
  kinds[value["kind"]]+=1;json_attachment_count+=1
 elif cls=="SynchronizedArrayThrowingIterationTests":
  before_true="before cleanup: forEach threw = true; original lock released = true"
  before_false="before cleanup: forEach threw = false; original lock released = true"
  after="after witness: failing-baseline same-thread cleanup = false"
  if name=="testRepeatedThrowsOnSameInstanceRetainIndependentErrorAndRelease":
   expected=collections.Counter({before_true:8,before_false:1,after:9});observations=9
   assert "let values = Array(0..<8)" in fn and "for stop in values" in fn
  else:
   expected=collections.Counter({before_false if name in nonthrow_names else before_true:1,after:1});observations=1
  if name=="testBoundedParallelAppendsDrainAfterThrowReleaseWitness":
   expected.update({"parallel append operation drain = true":1,"parallel append queue fence = true":1})
   assert "for worker in 0..<8" in fn and "for value in 0..<16" in fn
   row["parallelAppendOperationAndBarrierCompleted"]=True
  assert collections.Counter(t for _,t in items)==expected,(ident,items,expected)
  assert "try observeIteration(array)" in fn
  throwing_observations+=observations;text_attachment_count+=len(items);kinds["original-throwing-iteration-utf8"]+=len(items)
  row["semanticEvidenceQualified"]=True;row["actualReleaseObservations"]=observations
  row["actualFailingBaselineCleanupPerformed"]=False
  row["claimLimit"]="Every original release witness reports released=true before cleanup and recovered=false afterward. Manifest membership/counts bind all attachments; no per-iteration identity or stronger timestamp ordering is invented."
 elif cls=="HandlerKeyStorageRegistrationTests":
  if name=="testConcurrentFirstRegistrationsRetainEverySharedAndDistinctKeyHandler":
   expected=[f"Round {i}: joined 64 real registration children; shared snapshot count 64; retained 128 native tokens" for i in range(4)]
   assert len(items)==4 and sorted(t for _,t in items)==expected
   assert "for round in 0..<4" in fn and "XCTAssertEqual(registrations.count, 64)" in fn
   row["actualRounds"]=4;row["joinedStructuredChildrenPerRound"]=64;row["nativeTokensPerRound"]=128
  elif name=="testRetainedNativeTokenMakesTheRegisteredHandlerRetrievable":
   assert len(items)==1 and items[0][1]=="Retained native token; registered snapshot values: [41]"
   assert 'handler: { 41 }' in fn and "withExtendedLifetime(token)" in fn
  else:
   assert items==[] and "retainEvidence(" not in fn
   row["attachmentNotProducedByOriginalFunction"]=True
  text_attachment_count+=len(items);kinds["original-handler-registration-utf8"]+=len(items)
  row["semanticEvidenceQualified"]=True
  row["claimLimit"]="Original native Combine registration/cancellation and snapshot assertions are supported by Passed XCTest. Only the two source-defined attachment methods are asserted to export evidence."
 else:raise AssertionError(("Unexpected original fixture method",ident))
 case_rows.append(row)
assert len(case_rows)==40 and len(release_rows)==28 and throwing_observations==18
assert json_attachment_count==20 and text_attachment_count==43
assert kinds=={"actual-deinit-reentrant-original-read":17,"parallel-original-operations":1,
               "parallel-original-array-operations":1,"held-original-predicate-and-reader":1,
               "original-throwing-iteration-utf8":38,"original-handler-registration-utf8":5}
no_attachment=[r["sourceCase"] for r in case_rows if not r["attachments"]]
assert len(no_attachment)==8 and all(x.startswith("HandlerKeyStorageRegistrationTests/") for x in no_attachment)
report={
 "schema":"pinkha.core40-r5-original64-witness-semantic-qualification/1",
 "atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "agent":"agent-e5f3e53795564c35a8d9e0db3f7368b4","run":"chat-3c33b21eeb3f4aae90058dc1f3074308",
 "verdict":"QUALIFIED_ACTUAL_INDEPENDENT_CANDIDATE_40_PASS_WITH_RETAINED_OUTER_FAILURE",
 "exportedWitnessContentQualified":True,"qualifiedNativeMethodCount":40,
 "actualCounts":cases["counts"],"actualNativeExit":0,"actualNativeOuterExit":1,
 "nativeAcceptance":True,"fullIndependentArchiveCustodyPass":True,"comparativeBaselineQualified":False,
 "baselineDisposition":"ACCEPTED_FAILED_INCOMPLETE_FOR_INDEPENDENT_CANDIDATE_ONLY",
 "wholeAppAcceptance":False,"currentApplicationCallerClaim":False,
 "newCandidateExecutionAuthorized":False,"newNativeInvocations":0,"MacReadsByThisChecker":0,"resourceRelease":False,
 "baselineSource":"b766e38a3f84b359d59e992eb513fbce54ee0e54",
 "candidateProductSource":"0af837576d9632f208adab56ce87892be64113cc",
 "sharedQualifiedSource":"83eac610282470663ef9ae493070ee4576f07d49",
 "identicalOriginalFourFixtures":fixture_rows,"originalPackageInput":info(ip),
 "checker":checker,"actualCases":info(cp),"completeWitnessBodies":info(wp),"fullActualOutput":info(rawp),
 "actualCustodyProof":info(p),"actualCustodyJob":"job_04c67a5e9c46","actualNativeJob":"job_f1c47ee3e366",
 "originalReaderPID":24140,"originalReaderPGID":24140,"originalReaderReturnedNormally":True,
 "originalReaderIndependentSelfAbsenceObserved":False,"actualGCPClosure":proof["independentGCPClosure"],
 "full88OriginalBodiesReverified":full_body_rows,"full64OriginalWitnessFiles":64,"witnessTotalBytes":47239,
 "attachmentFiles":63,"attachmentBytes":9916,"methodsWithExportedAttachments":32,
 "eightSourceDefinedMethodsWithoutAttachments":no_attachment,
 "exactManifestCoversEverySourceDefinedAttachment":True,"all40MethodIdentifiersExactlyMatchOriginalFourFixtures":True,
 "eachAttachmentUniquelyAssociatedByOriginalXCResultExportManifest":True,
 "attachmentIsAssociatedWithFailureFieldIsNotATestVerdict":True,
 "witnessFormatCounts":{"jsonAttachments":20,"plainUTF8Attachments":43,"jsonManifest":1},
 "witnessKindCounts":dict(kinds),"caseQualifications":case_rows,"actualReleaseObservations":release_rows,
 "actualReentrantDeinitReaderSuccesses":28,"actualThrowingIterationReleaseObservations":18,
 "all18ThrowingIterationObservationsRequiredNoFailingBaselineCleanup":True,
 "all285BindingsAnd198RawBodiesReverifiedByOriginalRead":True,"archiveAndAll10091MembersCustodyPass":True,
 "archive":proof["archive"],"completeControlNodes":460,"completeControlRegularFiles":452,
 "wrapperBudgetFailure":proof["wrapperBudgetFailure"],"originalRawProducerWitnessFlagRemainsFalse":True,
 "metadataRestorationQualified":False,"independentExtendedAttributesClaimed":False,
 "priorActualNativeFailuresPreserved":True,
 "currentResourceCommitmentMiB":{"disk":64,"memory":256,"NativeFuture":0},
 "claimLimits":["No App/iOS/iPad, TestFlight or full-project acceptance.",
 "Original failing/incomplete baseline and comparativeBaselineQualified=false remain unchanged.",
 "The original supervisor/outer memory-budget failure remains exit1 (32.6875 MiB measured versus the unchanged 24 MiB allowance).",
 "The complete original raw receipt remains unchanged with exportedWitnessContentQualified=false; this separate derived semantic report records the later qualification.",
 "No archive extraction/copy, original mutation, metadata restoration or independent extended-attribute validation is claimed.",
 "The original reader returned normally through the closed SSH transport; it did not independently observe its own absence."]
}
out=put(Q/"complete-original64-witness-semantic-qualification-r1.json",jb(report))
compressed=gzip.compress(raw,compresslevel=9,mtime=0);assert gzip.decompress(compressed)==raw
gz=put(Q/"complete-original-custody-stdout-r1.json.gz",compressed)
lossless=put(Q/"complete-original-custody-lossless-envelope-r1.json",jb({
 "schema":"pinkha.core40-r5-original-custody-lossless-public-envelope/1",
 "original":info(rawp),"gzip":gz,"gzipBase64":base64.b64encode(compressed).decode(),
 "decodedBytes":len(raw),"decodedSHA256":sha(raw),"completeByteEqualityVerified":True,
 "fullReadResultUnmodified":True,"archiveCopiedToGCP":False
}))
print(json.dumps({"qualification":out,"verdict":report["verdict"],"qualifiedMethods":40,
 "actualCounts":cases["counts"],"actualReentrantDeinitReaderSuccesses":28,
 "actualThrowingIterationReleaseObservations":18,"full64WitnessFiles":64,"attachmentFormats":{"JSON":20,"UTF8":43},
 "compressedRaw":gz,"losslessProof":lossless,"checker":checker},ensure_ascii=False))
