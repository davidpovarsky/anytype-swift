import pathlib,json,hashlib,base64,gzip,os,datetime,re
R=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-original-callout-native10-preparation-r1/candidate/terminal-read-r1")
JOB=json.loads('{"id":"job_49d6361ed7a2","type":"job_result","source":"exec@host_d9371d7904a92eba","severity":"info","tool":"exec","host":"host_d9371d7904a92eba","status":"succeeded","exit_code":0,"created_at":1796749590.5935595,"started_at":"2026-12-08T17:06:30.612786+00:00","finished_at":"2026-12-08T17:06:35.020676+00:00","duration_s":4.41,"error":null,"output_truncated":false,"timeout_s":180,"read":false,"notified":{"telegram":null,"resend":null},"notify_spec":{},"output":"{\\"receiptPath\\": \\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-original-callout-native10-preparation-r1/candidate/terminal-read-r1/callout10-candidate-terminal-transport-r1.json\\", \\"receiptSHA256\\": \\"dc4c97b5841535ec2c0e116b2bac638e46c16330318a4e50c0cb7fd0088f2224\\", \\"receiptBytes\\": 3710, \\"state\\": \\"closed\\", \\"exitCode\\": 0, \\"remoteSummary\\": {\\"proofPath\\": \\"/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-original-callout-native10-preparation-r1/candidate/terminal-read-r1/actual-callout10-candidate-terminal-r1.json\\", \\"proofBytes\\": 101519, \\"proofSHA256\\": \\"32548ca4890d4672517edf045396a305182d7f904a47ec630ab77707bf45867d\\", \\"completeSelectedGzipSHA256\\": \\"fe22957a6be24268c9922bc090052a4cec2094664accdaefc3f2181bac0287a6\\", \\"selectedNodeCount\\": 26, \\"selectedFileCount\\": 25, \\"selectedLogicalBytes\\": 3589528, \\"allCurrentNumericObservationsAbsent\\": true, \\"allThreeLocksFree\\": true, \\"originalNativeDispatched\\": true, \\"nativeWaitedCode\\": 0, \\"actualTestCounts\\": {\\"completionQualified\\": true, \\"observedFailed\\": 0, \\"observedPassed\\": 10, \\"observedStarted\\": 10}, \\"whichCeilingsExceeded\\": {\\"allocated\\": false, \\"logical\\": false}, \\"sourceInputsRehashed\\": 302, \\"originalContractsRehashed\\": 6, \\"originalDependencyFilesRehashed\\": 417, \\"fullPrivateCacheCustodyComplete\\": false}, \\"frozenSource\\": null, \\"transportClosure\\": {\\"pid\\": 3078057, \\"pgid\\": 3078057, \\"reaped\\": true, \\"exitCode\\": 0, \\"pidState\\": \\"ESRCH\\", \\"groupState\\": \\"ESRCH\\", \\"verified\\": true}, \\"error\\": null}"}')
def decode(raw):
 s=raw.decode();v,n=json.JSONDecoder().raw_decode(s);assert s[n:] in ("","\n","\\n");return v
def desc(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def stamp(p):
 st=p.lstat();return [st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns]
def stable(p):
 a=stamp(p);b=p.read_bytes();assert stamp(p)==a;return b
def save(name,v):
 p=R/name;b=(json.dumps(v,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()
 with p.open("xb") as f:f.write(b)
 return desc(p)
transportRaw=stable(R/"callout10-candidate-terminal-transport-r1.json")
assert hashlib.sha256(transportRaw).hexdigest()=="dc4c97b5841535ec2c0e116b2bac638e46c16330318a4e50c0cb7fd0088f2224"
transport=decode(transportRaw)
proofRaw=stable(R/"actual-callout10-candidate-terminal-r1.json")
assert hashlib.sha256(proofRaw).hexdigest()=="32548ca4890d4672517edf045396a305182d7f904a47ec630ab77707bf45867d"
proof=decode(proofRaw)
wireRaw=stable(R/"callout10-candidate-terminal-stdout-r1.bin");wire=decode(wireRaw)
assert len(wireRaw)==transport["stdout"]["bytes"] and hashlib.sha256(wireRaw).hexdigest()==transport["stdout"]["sha256"]
compressed=base64.b64decode(wire["gzipBase64"],validate=True)
assert len(compressed)==wire["gzipBytes"] and hashlib.sha256(compressed).hexdigest()==wire["gzipSHA256"]=="fe22957a6be24268c9922bc090052a4cec2094664accdaefc3f2181bac0287a6"
assert compressed==stable(R/"complete-selected-callout10-candidate-terminal-r1.json.gz")
raw=gzip.decompress(compressed)
assert len(raw)==wire["rawBytes"] and hashlib.sha256(raw).hexdigest()==wire["rawSHA256"]
document=decode(raw);rows=[]
for node in document["phaseNodes"]:
 if node["type"]=="directory":continue
 assert node["type"]=="file"
 body=base64.b64decode(node["contentBase64"],validate=True)
 assert len(body)==node["bytes"] and hashlib.sha256(body).hexdigest()==node["sha256"]
 p=R/"actual-selected-originals"/node["relative"];assert stable(p)==body
 rows.append({"relative":node["relative"],**desc(p),"fullByteEquality":True,"metadataStableOnGCPRead":True})
assert len(rows)==25 and sum(x["bytes"] for x in rows)==3589528
for k,name in (("dispatch","controller-callout10-candidate-cold-r1-dispatch.json"),("managedLease","original-managed-lease.json")):
 body=base64.b64decode(document[k+"RawBase64"],validate=True);binding=document[k+"Binding"]
 assert len(body)==binding["bytes"] and hashlib.sha256(body).hexdigest()==binding["sha256"] and stable(R/name)==body
normalized={k:v for k,v in document.items() if k not in ("dispatchRawBase64","managedLeaseRawBase64","phaseNodes")}
assert all(proof[k]==v for k,v in normalized.items())
assert proof["phaseNodes"]==[{k:v for k,v in node.items() if k!="contentBase64"} for node in document["phaseNodes"]]
assert JOB["status"]=="succeeded" and JOB["exit_code"]==0 and not JOB["output_truncated"]
assert transport["state"]=="closed" and transport["exitCode"]==0 and transport["transportClosure"]["verified"] and not transport.get("error")
assert document["nativeWaitedCode"]==0 and document["nativeAcceptance"] is True
assert document["sourceInputsRehashed"]==302 and document["originalContractsRehashed"]==6 and document["originalDependencyFilesRehashed"]==417
assert document["originalColdCopyRowsRehashed"]==299 and len(document["pointerBindings"])==16
assert len(document["currentNumericObservations"])==32 and document["allCurrentNumericObservationsAbsent"] and all(x["free"] for x in document["locks"]) and len(document["locks"])==3
intent=decode(stable(R/"terminal-read-invocation-intent-callout10-candidate-r1.json"))
assert intent["count"]==1 and intent["grantSHA256"]=="e1be58a35d383fdcdaa223580d3eac814e3d48602ab54c3f2837de135ea8d1d2"
identities=sorted(set([intent["pid"],intent["pgid"],transport["pid"],transport["pgid"],3073682,3073675,3073683]))
observations=[]
for identity in identities:
 row={"identity":identity,"notSignalAuthority":True}
 for label,fn in (("pidState",os.kill),("groupState",os.killpg)):
  try:fn(identity,0);row[label]="PRESENT"
  except ProcessLookupError:row[label]="ESRCH"
  except PermissionError:row[label]="EPERM"
 assert row["pidState"]==row["groupState"]=="ESRCH",row
 observations.append(row)
logPath=R/"actual-selected-originals"/"swift-test.log";log=stable(logPath)
assert len(log)==126755 and hashlib.sha256(log).hexdigest()=="f1f2e4613d69d76a576d2dca310dc7a1500caff7d7edd55139c8a7bcb95e049d"
def methods(data):
 text=data.decode()
 return {state:[".".join(row) for row in re.findall(r"Test Case '-\[(?:\w+\.)?(PinkhaDOCXCalloutExportTests) (test\w+)\]' "+state,text)] for state in ("started","passed","failed")}
strict=methods(log);expected=document["expectedTestMethods"]
assert strict==document["observedTestMethods"] and [len(strict[x]) for x in ("started","passed","failed")]==[10,10,0]
assert sorted(strict["started"])==sorted(strict["passed"])==expected and strict["failed"]==[]
assert all(len(value)==len(set(value)) for value in strict.values())
startPattern=rb"Test Case '-\[(?:\w+\.)?(PinkhaDOCXCalloutExportTests) (test\w+)\]' started\."
starts=list(re.finditer(startPattern,log));assert len(starts)==10
cases=[]
for i,m in enumerate(starts):
 end=starts[i+1].start() if i+1<len(starts) else log.index(b"Test Suite 'PinkhaDOCXCalloutExportTests'",m.end())
 body=log[m.start():end];name=m.group(1).decode()+"."+m.group(2).decode()
 errors=[line.decode() for line in body.splitlines() if b": error:" in line]
 cases.append({"name":name,"rawStart":m.start(),"rawEnd":end,"rawBytes":len(body),"rawSHA256":hashlib.sha256(body).hexdigest(),"completeOriginalRecordText":body.decode(),"assertionLines":errors,"rawStrictTerminal":"passed" if name in strict["passed"] else "failed" if name in strict["failed"] else "NOT_INTACT_WARNING_INTERLEAVING","fullRawTerminal":"passed" if name in strict["passed"] else "failed"})
assert sum(len(c["assertionLines"]) for c in cases)==0
suite=[line.decode() for line in log.splitlines() if line.startswith(b"\t Executed 10 tests, with 0 failures (0 unexpected)")]
assert len(suite)==3
diag={"schema":"pinkha-callout10-candidate-full-original-raw-record-qualification/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"classification":"Own original named test records and hashes; full original log remains PRIVATE_GCP_MAC","rawLog":desc(logPath),"originalReader":desc(R/"read-callout10-candidate-terminal-r1.py"),"originalRawCounts":document["actualTestCounts"],"rawMethods":strict,"allTenOriginalCaseRecords":cases,"suiteRows":suite,"nativeAcceptance":True,"nativeExitCode":0,"all20OriginalNamedEventsAndZeroFailureSuiteExact":True,"rawNormalization":"NONE","rawPreserved":True,"baselineFailedQualificationSHA256":"93bdba1b3fb865cd9834243d0e9358910a28d14250daaf16b07f91501718bfac","baselineFailuresPreserved":True,"rootIndependentAcceptance":"PENDING","newNativeOrReplay":False}
closure={"schema":"pinkha-callout10-candidate-terminal-read-gcp-closure/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"job":"job_49d6361ed7a2","nativeJob":"job_055686755f7d","intent":desc(R/"terminal-read-invocation-intent-callout10-candidate-r1.json"),"transport":desc(R/"callout10-candidate-terminal-transport-r1.json"),"observations":observations,"allAbsent":True,"remoteOriginalPhaseIdentityCount":32,"remoteOriginalAllAbsent":True,"remoteThreeLocksFree":True,"remoteReaderOwnIdentity":"UNKNOWN_NOT_EMITTED","remoteReaderSelfAbsenceClaimed":False,"physicalDeletionOrResourceRelease":False}
jobD=save("actual-original-terminal-read-job-result-r1.json",JOB)
diagD=save("original-full-raw-record-qualification-callout10-candidate-r1.json",diag)
closureD=save("gcp-original-terminal-read-closure-r1.json",closure)
intake={"schema":"pinkha-callout10-candidate-complete-selected-original-intake/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"job":jobD,"nativeJob":"job_055686755f7d","selectedPrivateFullBodies":rows,"selectedCount":len(rows),"selectedBytes":sum(x["bytes"] for x in rows),"fullSelectedEnvelope":{"rawBytes":len(raw),"rawSHA256":hashlib.sha256(raw).hexdigest(),"gzip":desc(R/"complete-selected-callout10-candidate-terminal-r1.json.gz"),"wire":desc(R/"callout10-candidate-terminal-stdout-r1.bin")},"actualProof":desc(R/"actual-callout10-candidate-terminal-r1.json"),"transport":desc(R/"callout10-candidate-terminal-transport-r1.json"),"dispatch":desc(R/"controller-callout10-candidate-cold-r1-dispatch.json"),"managedLease":desc(R/"original-managed-lease.json"),"sourceRehashed":302,"originalContractsRehashed":6,"dependencyRehashed":417,"copiedSourceRehashed":299,"pointerCount":16,"remoteOriginalIdentityCount":32,"allRemoteOriginalIdentitiesAbsent":True,"threeLocksFree":True,"managedLeaseFinished":True,"gcpClosure":closureD,"nativeExitCode":0,"nativeAcceptance":True,"actualRawCounts":document["actualTestCounts"],"fullRawRecordQualification":diagD,"fullPhaseOrArchiveCustody":False,"appMountedRTLDeviceAcceptance":False,"forecastRelease":False,"currentHoldMiB":{"disk":2720,"memory":2304},"currentRoleSHA256":"441772ef3c7a9c3b8e1d8037f4f663164ef23187d880a6465d70b71428cedb6a","classification":"Own facts/descriptors; all full foreign-containing raw original bodies PRIVATE_GCP_MAC"}
intakeD=save("complete-original-callout10-candidate-terminal-intake-r1.json",intake)
print(json.dumps({"job":jobD,"qualification":diagD,"closure":closureD,"intake":intakeD,"all25FullBodiesReverified":True,"strictRawCounts":document["actualTestCounts"],"allOriginalRawEvents":strict,"caseAssertions":[{"name":c["name"],"rawStrictTerminal":c["rawStrictTerminal"],"assertions":c["assertionLines"]} for c in cases]},ensure_ascii=False))
