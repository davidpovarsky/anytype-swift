import os,sys,json,hashlib,ast,datetime,stat
from pathlib import Path
I=json.loads(sys.argv[1])
A=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim")
OLD=A/"baseline-r4-actual-failure-observation-r1";P=A/"candidate-r4-actual-failure-observation-r1"
assert I["fresh"]["gitHead"]=="ee60e8ec82dfe4d86dbbd5fc202c528661a38d58" and not I["fresh"]["gcp"]["matchingProcesses"]
assert not os.path.lexists(P)
HB=Path("/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-3c33b21eeb3f4aae90058dc1f3074308.json")
h=json.loads(HB.read_text());assert h["agent_id"]=="agent-e5f3e53795564c35a8d9e0db3f7368b4" and h["run"]=="chat-3c33b21eeb3f4aae90058dc1f3074308"
I["fresh"]["gcp"]["ownCurrentHeartbeat"]=h
spec=[("actual-failure-mac1-r2.py","bbb3763336bbd23e6a8aeaba905643a95cbe0f6d44169313c2dfeb3f19f00b58",8),("launch-actual-failure-read-r1.py","a0997df63f37039fa1354135212ec7707904550b0714af19634315fa343e7ccf",1)]
def sha(b):return hashlib.sha256(b).hexdigest()
def meta(p,b):return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlobSHA":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def funcs(b):
 t=b.decode();l=t.splitlines(keepends=True)
 return {n.name:sha("".join(l[n.lineno-1:n.end_lineno]).encode()) for n in ast.parse(t).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
prepared=[];chains=[]
for name,expected,count in spec:
 src=OLD/name;s=src.lstat();assert stat.S_ISREG(s.st_mode) and not src.is_symlink()
 b=src.read_bytes();assert sha(b)==expected
 old=b"baseline-r4";new=b"candidate-r4"
 assert b.count(old)==count and not b.count(new)
 child=b.replace(old,new);assert child.replace(new,old)==b
 a=funcs(b);c=funcs(child);assert a==c
 chains.append({"old":meta(src,b),"new":meta(P/name,child),"originalBody":b.decode(),"newBody":child.decode(),"operation":{"old":old.decode(),"new":new.decode(),"exactOccurrences":count},"forwardEqual":b.replace(old,new)==child,"reverseEqual":child.replace(new,old)==b,"allFunctionBodiesUnchanged":a})
 prepared.append((P/name,child))
actual=A.parent/"anytypecore-cohort40-native-execution/core40-candidate-r4-20261208/receipt.json";ab=actual.read_bytes();assert len(ab)==57345 and sha(ab)=="3dd14f723e3f8004618baa6e36cacb1afcca90b1ace3722b691a58b5cf0b539c"
ac=json.loads(ab);assert ac["nativeResult"]==I["nativeResult"] and ac["remoteSnapshot"]["files"]==I["remoteFiles"]
P.mkdir(exist_ok=False)
written=[]
def write(p,b):
 with p.open("xb") as f:f.write(b)
 assert p.read_bytes()==b
 written.append(meta(p,b))
for p,b in prepared:write(p,b)
proof={"schema":"pinkha.core40-original-candidate-raw-reader-literal-inverse/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"ownerAgent":"agent-e5f3e53795564c35a8d9e0db3f7368b4","run":"chat-3c33b21eeb3f4aae90058dc1f3074308","scope":"source only; exact original baseline-r4 to candidate-r4 path literals","chains":chains,"originalFilesStable":True,"freshOwnership":I["fresh"],"nativeInvocationCount":0,"macInvocationCount":0,"actualReadGrant":None}
for name,expected,count in spec:assert sha((OLD/name).read_bytes())==expected
write(P/"whole-original-reader-inverse-r1.json",(json.dumps(proof,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode())
proposal={"schema":"pinkha.core40-candidate-r4-original-full-raw-reader-source-proposal/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"ownerAgent":proof["ownerAgent"],"run":proof["run"],"conversation":"conv-255b921ab603498188a57fe1ea49dfdb","purpose":"Read complete original candidate receipt and direct stdout/stderr/logs after actual resolver sampling failure, before any source cause is declared; no cache traversal or replay.","originalActualJob":"job_8a652e53d41c","actualOutcome":I["nativeResult"],"sources":written[:2],"wholeInverse":written[2],"exactScope":{"readerLiteralOccurrences":8,"launcherLiteralOccurrences":1,"allReaderFunctions":list(chains[0]["allFunctionBodiesUnchanged"]),"allLauncherFunctions":list(chains[1]["allFunctionBodiesUnchanged"]),"unchangedOriginalBounds":{"perFileBytes":12*1024**2,"aggregateRawBytes":16*1024**2,"phaseNodes":256,"readerSeconds":30,"transportWaitSeconds":50,"transportAlarmSeconds":60,"readerRSSBytes":192*1024**2},"sshPolicy":"original BatchMode/StrictHostKeyChecking/ConnectTimeout/ServerAlive unchanged","originalOutputNamesRetained":True},"knownActualClosureBindings":I["remoteFiles"],"gcpActualReceipt":meta(actual,ab),"knownActualMacClosure":I["remoteProcesses"],"knownActualGCPClosure":I["localClosure"],"actualReadGrant":None,"actualAuthority":"UNBOUND; exact one-read grant required before invocation","newNativeAllocationMiB":0,"retainedEngineHoldMiB":{"disk":2624,"memory":2304},"oldFailuresAndFilesProtected":True,"candidateAuthorized":False,"retryAuthorized":False,"ownerReleaseInferred":False,"cacheTraversalAuthorized":False,"archiveExtractionAuthorized":False}
write(P/"SOURCE_PROPOSAL.json",(json.dumps(proposal,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode())
write(P/"create-original-candidate-r4-raw-reader-source-r1.py",Path(__file__).read_bytes())
print(json.dumps({"written":written,"bodies":[dict(x,body=Path(x["path"]).read_text()) for x in written],"nativeInvocationCount":0,"macInvocationCount":0},sort_keys=True))
