import pathlib,json,hashlib,os,time
ROOT=pathlib.Path("/workspace/scratch/ae335eba85e3/apple_release/selected13-original-custody-2")
BASE=ROOT/"selected-originals"
START=time.monotonic()
INDEX=json.loads((ROOT/"selected-originals-custody.json").read_bytes())
ROWS={r["path"]:r for r in INDEX["files"]}
read_bytes_total=0
def raw(name):
 global read_bytes_total
 assert time.monotonic()-START<60
 assert os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize>=2281701376
 row=ROWS[name];body=(BASE/name).read_bytes();read_bytes_total+=len(body)
 assert read_bytes_total<=67108864
 assert len(body)==row["bytes"] and hashlib.sha256(body).hexdigest()==row["sha256"]
 return body
def obj(name):return json.loads(raw(name))
failure=obj("failure.json")
assert failure["status"]=="FAIL" and failure["sourceCommit"]=="fdead73619633d1837f7c69bbc0f0130fd5650e0"
assert failure["testsExecuted"]==0 and len(failure["commands"])==16
commands=[]
for command in failure["commands"][:15]:
 name=command["name"];stem="commands/"+name+"/"
 result_raw=raw(stem+"result.json");result=json.loads(result_raw)
 assert result==command and result["status"]=="PASS_EXIT_0" and result["exitCode"]==0
 assert result["ownedGroupAbsent"] is True and result["termination"]==[] and result["cleanupErrors"]==[]
 log=raw(stem+"original.log");exit_raw=raw(stem+"process-exit.json");initial=raw(stem+"command.json")
 assert result["logBytes"]==len(log) and result["logSHA256"]==hashlib.sha256(log).hexdigest()
 assert result["processExitReceipt"]["sha256"]==hashlib.sha256(exit_raw).hexdigest()
 commands.append({"name":name,"argv":result["argv"],"pid":result["pid"],"pgid":result["pgid"],"status":result["status"],"ownedGroupAbsent":True,"result":ROWS[stem+"result.json"],"processExit":ROWS[stem+"process-exit.json"],"log":ROWS[stem+"original.log"],"command":ROWS[stem+"command.json"]})
stem="application-owned/original-application-install/"
result_raw=raw(stem+"result.json");result=json.loads(result_raw)
outer=failure["commands"][-1]
assert outer["name"]=="original-application-install" and outer["status"]=="FAIL_COMMAND"
assert outer["originalResult"]["bytes"]==len(result_raw) and outer["originalResult"]["sha256"]==hashlib.sha256(result_raw).hexdigest()
assert result["status"]=="FAIL_COMMAND" and result["exitCode"]==1
assert result["ownedGroupObservationStatus"]=="ABSENT_ESRCH" and result["ownedGroupPresentAfterExit"] is False
assert result["termination"]==[] and result["cleanupErrors"]==[]
log=raw(stem+"original.log");exit_raw=raw(stem+"process-exit.json")
assert len(log)==result["logBytes"] and hashlib.sha256(log).hexdigest()==result["logSHA256"]
assert hashlib.sha256(exit_raw).hexdigest()==result["processExitReceipt"]["sha256"]
closure_raw=raw(stem+"witnessed-descendant-closure.json");closure=json.loads(closure_raw)
assert result["witnessedDescendantClosure"]==closure
assert closure["closed"] is True and closure["failures"]==[]
assert len(closure["processes"])==17 and all(x["closed"] and x["signals"]==[] for x in closure["processes"])
assert len(closure["unadmittedObservations"])==1
assert all(x["positiveAbsence"] and x["signalAuthority"] is False for x in closure["unadmittedObservations"])
assert len(closure["observedGroups"])==1 and all(x["positiveAbsence"] and x["signalsSentToThisGroupByObserver"]==[] for x in closure["observedGroups"])
trace=raw(stem+"descendants.original.jsonl");events=[json.loads(x) for x in trace.splitlines()]
assert len(trace)==closure["traceBytes"] and len(events)==closure["events"]==54
assert b"ModuleNotFoundError: No module named 'extension_inventory'" in log
assert not any("application-resolve" in name or "workspace-state" in name or name.startswith("materialization/") for name in ROWS)
proof={"schema":"pinkha-selected13-original-installer-import-failure-qualification-v1","status":"PASS_ORIGINAL_CUSTODY_ACTUAL_RUN_FAIL","runID":46406240729,"source":failure["sourceCommit"],"failure":ROWS["failure.json"],"setupCommands":commands,"setupAll15ClosedPASS":True,"installer":{"outerCommand":outer,"result":ROWS[stem+"result.json"],"started":ROWS[stem+"started.json"],"argv":result["argv"],"cwd":result["cwd"],"exitCode":result["exitCode"],"status":result["status"],"elapsedSeconds":result["finishedAt"]-result["startedAt"],"log":ROWS[stem+"original.log"],"processExit":ROWS[stem+"process-exit.json"],"directGroupPositiveAbsence":True,"witnessedProcesses":17,"provisionalObservations":1,"all18PositiveAbsence":True,"witnessedDescendantClosure":ROWS[stem+"witnessed-descendant-closure.json"],"trace":ROWS[stem+"descendants.original.jsonl"],"signals":0,"cleanupErrors":[]},"firstCausalDiagnostic":"ModuleNotFoundError: No module named 'extension_inventory'","generatorReached":"Python import before get_manifests; no Swift package dump-package was reached in this original installer invocation.","installationAccepted":False,"resolutionInvocations":0,"compilerInvocations":0,"testsExecuted":0,"materializationArchiveProduced":False,"sourceFixNotExecuted":True,"distinctFromFirstFailure":"Parent DEVELOPER_DIR is now present, allowing original owner and installer launch. Earlier KeyError original remains FAIL.","elapsedQualificationSeconds":time.monotonic()-START,"localEvidenceReadsBytes":read_bytes_total,"networkRequests":0,"childrenStarted":0}
body=(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode();p=ROOT/"closure-qualification.json";fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,"wb")as f:f.write(body)
assert p.read_bytes()==body
print(json.dumps({"status":proof["status"],"bytes":len(body),"sha256":hashlib.sha256(body).hexdigest(),"setupCommands":15,"installerExit":1,"positiveInstallerProcessClosures":18,"resolutionInvocations":0,"compilerInvocations":0,"testsExecuted":0,"elapsedSeconds":proof["elapsedQualificationSeconds"]}))
