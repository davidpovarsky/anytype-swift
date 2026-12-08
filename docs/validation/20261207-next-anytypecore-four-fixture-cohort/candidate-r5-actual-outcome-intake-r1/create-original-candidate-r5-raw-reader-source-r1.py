import os,sys,json,hashlib,ast,datetime,stat
from pathlib import Path
I=json.loads(sys.argv[1])
A=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim")
OLD=A/"candidate-r4-actual-failure-observation-r1";P=A/"candidate-r5-actual-outcome-intake-r1"
assert I["fresh"]["gitHead"]=="df2aaea3893c6fbd41cc1fae452c01cea7e1246f" and not I["fresh"]["gcp"]["matchingProcesses"]
assert P.is_dir() and not P.is_symlink()
for n in ("actual-failure-mac1-r2.py","launch-actual-failure-read-r1.py","whole-original-reader-inverse-r1.json","SOURCE_PROPOSAL.json","create-original-candidate-r5-raw-reader-source-r1.py"):assert not os.path.lexists(P/n)
HB=Path("/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-3c33b21eeb3f4aae90058dc1f3074308.json")
h=json.loads(HB.read_text());assert h["agent_id"]=="agent-e5f3e53795564c35a8d9e0db3f7368b4" and h["run"]=="chat-3c33b21eeb3f4aae90058dc1f3074308"
I["fresh"]["gcp"]["ownCurrentHeartbeat"]=h
spec=[("actual-failure-mac1-r2.py","08ad97a7b3e2c0919ccf454fd561d431080c00f71adab9b793e1f0afed40eaaf",8),("launch-actual-failure-read-r1.py","b970bb5a0ad75dd7fa0b1caedd873f0e22613a07eac4ebf97738bb031b567981",1)]
def sha(b):return hashlib.sha256(b).hexdigest()
def meta(p,b):return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlobSHA":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def funcs(b):
 t=b.decode();l=t.splitlines(keepends=True)
 return {n.name:sha("".join(l[n.lineno-1:n.end_lineno]).encode()) for n in ast.parse(t).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
prepared=[];chains=[]
for name,expected,count in spec:
 src=OLD/name;s=src.lstat();assert stat.S_ISREG(s.st_mode) and not src.is_symlink()
 b=src.read_bytes();assert sha(b)==expected
 old,new=(b"candidate-r4",b"candidate-r5") if name=="actual-failure-mac1-r2.py" else (b"candidate-r4-actual-failure-observation-r1",b"candidate-r5-actual-outcome-intake-r1")
 assert b.count(old)==count and not b.count(new)
 child=b.replace(old,new);assert child.replace(new,old)==b
 a=funcs(b);c=funcs(child);assert a==c
 chains.append({"old":meta(src,b),"new":meta(P/name,child),"originalBody":b.decode(),"newBody":child.decode(),"operation":{"old":old.decode(),"new":new.decode(),"exactOccurrences":count},"forwardEqual":b.replace(old,new)==child,"reverseEqual":child.replace(new,old)==b,"allFunctionBodiesUnchanged":a})
 prepared.append((P/name,child))
actual=A.parent/"anytypecore-cohort40-native-execution/core40-candidate-r5-20261208/receipt.json";ab=actual.read_bytes();assert len(ab)==293219 and sha(ab)=="1a2db5d2496cd60f7c71d5a799fa0e12e3fb5b7c6aeb322d84609c067dcc6995"
ac=json.loads(ab);assert ac["nativeResult"]["nativeExit"]==0 and ac["nativeResult"]["tests_run"]==40 and ac["supervisorExit"]==ac["rawSSHExit"]==ac["exitCode"]==1
assert ac["allLocalProcessesClosed"] and ac["allRemoteProcessesClosed"]
I.update(nativeResult=ac["nativeResult"],remoteFiles=ac["remoteSnapshot"]["files"],remoteProcesses=ac["remoteSnapshot"]["processes"],localClosure=ac["localClosure"])
written=[]
def write(p,b):
 with p.open("xb") as f:f.write(b)
 assert p.read_bytes()==b
 written.append(meta(p,b))
for p,b in prepared:write(p,b)
proof={"schema":"pinkha.core40-original-candidate-raw-reader-literal-inverse/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"ownerAgent":"agent-e5f3e53795564c35a8d9e0db3f7368b4","run":"chat-3c33b21eeb3f4aae90058dc1f3074308","scope":"source only; exact original candidate-r4 to candidate-r5 path literals and owned intake directory literal","chains":chains,"originalFilesStable":True,"freshOwnership":I["fresh"],"nativeInvocationCount":0,"macInvocationCount":0,"actualReadGrant":None}
for name,expected,count in spec:assert sha((OLD/name).read_bytes())==expected
write(P/"whole-original-reader-inverse-r1.json",(json.dumps(proof,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode())
proposal={"schema":"pinkha.core40-candidate-r5-original-full-raw-reader-source-proposal/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"ownerAgent":proof["ownerAgent"],"run":proof["run"],"conversation":"conv-255b921ab603498188a57fe1ea49dfdb","purpose":"Read complete original candidate and supervisor receipts plus direct stdout/stderr/logs after actual original XCResult 40 PASS but supervisor/outer exit 1; attribute the actual wrapper outcome without inference. No cache traversal or replay.","originalActualJob":"job_f1c47ee3e366","actualOutcome":I["nativeResult"],"sources":written[:2],"wholeInverse":written[2],"exactScope":{"readerLiteralOccurrences":8,"launcherLiteralOccurrences":1,"allReaderFunctions":list(chains[0]["allFunctionBodiesUnchanged"]),"allLauncherFunctions":list(chains[1]["allFunctionBodiesUnchanged"]),"unchangedOriginalBounds":{"perFileBytes":12*1024**2,"aggregateRawBytes":16*1024**2,"phaseNodes":256,"readerSeconds":30,"transportWaitSeconds":50,"transportAlarmSeconds":60,"readerRSSBytes":192*1024**2},"sshPolicy":"original BatchMode/StrictHostKeyChecking/ConnectTimeout/ServerAlive unchanged","originalOutputNamesRetained":True},"knownActualClosureBindings":I["remoteFiles"],"gcpActualReceipt":meta(actual,ab),"knownActualMacClosure":I["remoteProcesses"],"knownActualGCPClosure":I["localClosure"],"actualReadGrant":None,"actualAuthority":"UNBOUND; exact one-read grant required before invocation","newNativeAllocationMiB":0,"retainedEngineHoldMiB":{"disk":2624,"memory":2304},"oldFailuresAndFilesProtected":True,"candidateAuthorized":False,"retryAuthorized":False,"ownerReleaseInferred":False,"cacheTraversalAuthorized":False,"archiveExtractionAuthorized":False}
write(P/"SOURCE_PROPOSAL.json",(json.dumps(proposal,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode())
write(P/"create-original-candidate-r5-raw-reader-source-r1.py",Path(__file__).read_bytes())
print(json.dumps({"written":written,"bodies":[dict(x,body=Path(x["path"]).read_text()) for x in written],"nativeInvocationCount":0,"macInvocationCount":0},sort_keys=True))
