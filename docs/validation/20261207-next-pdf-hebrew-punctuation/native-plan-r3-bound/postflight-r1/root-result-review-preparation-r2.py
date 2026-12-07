import pathlib,json,hashlib,ast,base64,os,datetime,collections
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a");D=B/"pdf-hebrew-punctuation-native-plan-r3-bound/postflight-r1";R=D/"readback"
def h(raw):return hashlib.sha256(raw).hexdigest()
def meta(p):
 raw=p.read_bytes();return {"path":str(p),"bytes":len(raw),"sha256":h(raw)}
def js(name):return json.loads((R/name).read_bytes())
idxp=D/"complete-actual-native-evidence-index-r1.json";idx=json.loads(idxp.read_bytes());assert h(idxp.read_bytes())=="2d213b765ccb52851a6de121a973e0572d5951976de9c6a95c307fd6fe2d1fc6"
assert len(idx["fullRawFiles"])==31
for row in idx["fullRawFiles"]:
 raw=pathlib.Path(row["path"]).read_bytes();assert len(raw)==row["bytes"] and h(raw)==row["sha256"]
 if row["path"].endswith(".json"):json.loads(raw)
assert sum(x["bytes"] for x in idx["fullRawFiles"])==3270759
r=js("result-controller.json");c=js("independent-closure.json")
expected=["testOriginalLongHebrewPunctuationBodyDocuments","testOriginalLongHebrewPunctuationCanonicalTableCells"]
assert r["source"]==c["source"]=="546644d4984b371a4fe528d1060e59468e67bf81"
assert r["expectedMethods"]==r["startedMethods"]==r["failedMethods"]==expected and r["passedMethods"]==[]
assert r["resolveExit"]==0 and r["testExit"]==r["rawOutcomeExit"]==r["controllerOutcomeExit"]==1
assert r["cancellationSignal"] is None and r["nativeAcceptance"] is False and r["productAcceptance"]=="NOT_ASSERTED"
assert r["inputsStable"] is True and r["dependencyStable"] is True and r["additionalInputsStable"] is True and r["changedInputs"]=={}
for before,after,n in [("inputs-before.json","inputs-after.json",297),("dependency-before.json","dependency-after.json",417),("additional-inputs-before.json","additional-inputs-after.json",71)]:
 a,b=js(before),js(after);assert a==b and len(a)==n
assert c["sourceCount"]==297 and c["dependencyCount"]==417 and c["referenceCount"]==71
assert len(c["sourceGitBindings"])==297 and len(c["dependencyGitBindings"])==417 and len(c["originalReferenceGitBindings"])==71
assert c["currentSourceAndRootSnapshot"]["rootHead"]=="cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011"
assert h(base64.b64decode(c["currentSourceAndRootSnapshot"]["rootStatusBase64"],validate=True))=="3852ef91bbcba5f1bd20479010c7911185a6e10cac5f31082696dc3c819e79b3"
assert c["nativeReplays"]==0 and c["sourceMutation"] is False and c["cacheMutation"] is False and c["gitMutation"] is False
assert c["methods"]["counts"]=={"failed":2,"passed":0,"started":2} and c["actualComponentNativeAcceptance"] is False
assert c["currentLiveAndSealedBinaryMembers"]==38 and len(c["retainedHistoricalBundles"])==3 and all(x["members"]==38 for x in c["retainedHistoricalBundles"])
assert c["artifactFiles"]==r["artifactFiles"]==idx["artifactMap"] and len(idx["artifactMap"])==82 and sum(x["bytes"] for x in idx["artifactMap"].values())==3141784
log=(R/"native-test.log").read_text();case_lines=[x for x in log.splitlines() if x.startswith("PDF_HEBREW_PUNCTUATION_CASE ")]
assert len(case_lines)==40 and collections.Counter(case_lines)==collections.Counter(x["raw"] for x in idx["all40NativeLogCases"])
rows=idx["all40NativeLogCases"];assert len({(x["case"],x["route"],x["mode"],x["repetitions"]) for x in rows})==40
assert {x["case"] for x in rows}=={"maqaf-05be","paseq-05c0","sof-pasuq-05c3","geresh-05f3","gershayim-05f4"}
assert {x["route"] for x in rows}=={"body","table"} and {x["mode"] for x in rows}=={"modern","legacy"}
for x in rows:
 assert x["repetitions"] in [1,200]
 if x["repetitions"]==1:assert x["exportOutcome"]=="returned"
 else:assert x["exportOutcome"]=="threw" and 'unsupportedBlock' in x["raw"] and 'UTF-16 offset 0.' in x["raw"]
assert len(idx["all20RawAssertionLines"])==20 and all(x in log for x in idx["all20RawAssertionLines"])
assert len(idx["all20ShortFidelityLines"])==20 and all(x in log for x in idx["all20ShortFidelityLines"])
assert c["nativeProcessObservations"]==idx["closedNativeIdentities"] and len(c["nativeProcessObservations"])==5
assert c["freshObserverChildren"]==idx["closedObserverChildren"] and len(c["freshObserverChildren"])==16
for row in c["nativeProcessObservations"]+c["freshObserverChildren"]:assert row["pidProbe"]==row["groupProbe"]=="ESRCH" and row["groupMembers"]==[]
assert len(c["fourLocks"])==4 and all(x["availableBeforeRead"] and x["heldDuringRead"] for x in c["fourLocks"])
assert c["allOwnObserverGroupsClosed"] is True and c["observerActivePIDs"]==[] and c["locksReleasedAfterRead"] is True
assert js("launch-lease.json")["state"]==js("native-lease.json")["state"]=="finished"
gcp=[]
for row in idx["gcpOwnedTransportClosures"]:
 a=row["actualOwnedRetirement"];assert a["wait4ReapedExactOwnPID"] and a["retired"] and a["futureSignalAuthority"] is False
 out={"pid":a["pid"],"pgid":a["pgid"]}
 for key,fn,v in [("pid",os.kill,a["pid"]),("pgid",os.killpg,a["pgid"])]:
  try:fn(v,0);out[key+"Probe"]="EXISTS"
  except ProcessLookupError:out[key+"Probe"]="ESRCH"
 assert out["pidProbe"]==out["pgidProbe"]=="ESRCH";gcp.append(out)
inv=json.loads((D/"full-template-inverse-r1.json").read_bytes());invrows=[]
for pkey,opkey,childname,expecteddefs in [("parentRemote","remoteOperations","hebrew-punctuation-native-independent-r1.py",29),("parentSSH","sshOperations","hebrew-punctuation-native-independent-r1-ssh.py",9)]:
 pm=inv[pkey];p=pathlib.Path(pm["path"]);raw=p.read_bytes();assert len(raw)==pm["bytes"] and h(raw)==pm["sha256"];txt=raw.decode()
 for op in inv[opkey]:
  assert h(txt.encode())==op["beforeSHA256"]
  assert txt.count(op["old"])==1
  txt=txt.replace(op["old"],op["new"],1);assert h(txt.encode())==op["afterSHA256"]
 child=(D/childname).read_text();assert txt==child
 def functions(s):
  lines=s.splitlines(keepends=True);return {n.name:"".join(lines[n.lineno-1:n.end_lineno]) for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))}
 fs,ft=functions(raw.decode()),functions(child);assert len(fs)==expecteddefs and fs==ft
 invrows.append({"name":childname,"parentSHA256":pm["sha256"],"child":meta(D/childname),"operations":len(inv[opkey]),"unchangedDefinitionsIncludingTaskInfo":len(fs),"wholeForwardExact":True})
proof={"schema":"pinkha.root-punctuation-actual-native-result-review/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"ACTUAL_BASELINE_RED_AND_INDEPENDENT_TERMINAL_OBSERVATION_VERIFIED_FULL_CUSTODY_PENDING","actualIndex":meta(idxp),"rawFileCount":31,"rawFileBytes":3270759,"nativeReceipt":meta(R/"result-controller.json"),"independentClosure":meta(R/"independent-closure.json"),"nativeLog":meta(R/"native-test.log"),"actualResult":idx["actualResult"],"all40ActualCasesVerifiedAgainstFullLog":True,"assertionFailureLines":20,"sourceBeforeAfter297Exact":True,"KitBeforeAfter417Exact":True,"referencesBeforeAfter71Exact":True,"rootCDDAndStatus3852Unchanged":True,"currentLiveSealed38AndHistorical3x38ObservedExact":True,"actual5Native16ObserverChildrenClosed":True,"finishedLeases2":True,"fourLocksObservedFree":True,"gcpFreshTransportClosures":gcp,"observerWholeSourceInverse":invrows,"artifactCount":82,"artifactBytes":3141784,"artifactMetadataExactAcrossRawResultAndClosure":True,"artifactFullPhysicalBytesAwaitCompleteCustody":True,"completeCustody":False,"nativeManualHold":{"diskMiB":1024,"memoryMiB":1536,"released":False},"sourceForecastSeparate":{"diskMiB":160,"memoryMiB":256},"nativeTestsRerun":0,"productAcceptance":False,"copy804":"OPEN","color69":"OPEN","fullPDFAppDevice":"OPEN","firstLargeSchemaOutputTruncated":"Initial bounded-design error printed path-map keys; entire remote check completed, response truncated. Re-read targeted bounded schema; no native/product effect."}
p=D/"root-actual-native-result-review-r1.json";b=(json.dumps(proof,ensure_ascii=False,indent=2)+"\n").encode()
with p.open("xb") as f:f.write(b)
print(json.dumps({"proof":meta(p),"actualResult":proof["actualResult"],"gcpFreshTransportClosures":gcp,"observerInverse":invrows,"manualHeld":True}))
