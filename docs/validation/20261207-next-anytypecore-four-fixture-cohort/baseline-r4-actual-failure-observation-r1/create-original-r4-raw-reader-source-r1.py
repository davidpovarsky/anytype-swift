import os,sys,json,hashlib,ast,datetime
from pathlib import Path
I=json.loads(sys.argv[1])
A=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim")
OLD=A/"baseline-r3-actual-failure-observation-r1";P=A/"baseline-r4-actual-failure-observation-r1"
assert I["fresh"]["gcp"]["newNamespaceAbsent"] and not I["fresh"]["gcp"]["matchingGCPProcesses"] and not os.path.lexists(P)
assert I["fresh"]["gcp"]["ownHeartbeat"]["agent_id"]=="agent-e5f3e53795564c35a8d9e0db3f7368b4"
spec=[("actual-failure-mac1-r2.py","d9e8d8c8b409b30a837e88a80e9a21c1160e2321ef59de01799d7855ab8f2f7b",8),("launch-actual-failure-read-r1.py","dd6385d470fe75f88c9ba05a0b0b2035225bbb578a41bead3fac5a2181262efa",1)]
def sha(b):return hashlib.sha256(b).hexdigest()
def meta(p,b):return {"path":str(p),"bytes":len(b),"sha256":sha(b),"gitBlobSHA":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def funcs(b):
 t=b.decode();l=t.splitlines(keepends=True)
 return {n.name:sha("".join(l[n.lineno-1:n.end_lineno]).encode()) for n in ast.parse(t).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
prepared=[];chains=[]
for name,expected,count in spec:
 src=OLD/name;b=src.read_bytes();assert sha(b)==expected
 old=b"baseline-r3";new=b"baseline-r4"
 assert b.count(old)==count and not b.count(new)
 child=b.replace(old,new);assert child.replace(new,old)==b
 a=funcs(b);c=funcs(child);assert a==c
 chains.append({"old":meta(src,b),"new":meta(P/name,child),"originalBody":b.decode(),"newBody":child.decode(),"operation":{"old":old.decode(),"new":new.decode(),"exactOccurrences":count},"forwardEqual":b.replace(old,new)==child,"reverseEqual":child.replace(new,old)==b,"allFunctionBodiesUnchanged":a})
 prepared.append((P/name,child))
P.mkdir(exist_ok=False)
written=[]
def write(p,b):
 with p.open("xb") as f:f.write(b)
 assert p.read_bytes()==b
 written.append(meta(p,b))
for p,b in prepared:write(p,b)
proof={"schema":"pinkha.core40-original-raw-reader-literal-inverse/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"ownerAgent":"agent-e5f3e53795564c35a8d9e0db3f7368b4","run":"chat-3c33b21eeb3f4aae90058dc1f3074308","scope":"source only; exact R3 to R4 path literals","chains":chains,"originalFilesStable":True,"freshOwnership":I["fresh"],"nativeInvocationCount":0,"macInvocationCount":0,"actualReadGrant":None}
for name,expected,count in spec:assert sha((OLD/name).read_bytes())==expected
pb=(json.dumps(proof,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
write(P/"whole-original-reader-inverse-r1.json",pb)
proposal={"schema":"pinkha.core40-r4-original-full-raw-reader-source-proposal/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"ownerAgent":proof["ownerAgent"],"run":proof["run"],"conversation":"conv-255b921ab603498188a57fe1ea49dfdb","purpose":"Read the complete original R4 receipt and direct stdout/stderr/log files to distinguish compilation progress from actual XCTest events; preserve unknown test counts until actual bytes are available.","originalActualJob":"job_8d12acd3e1c8","actualOutcome":{"exit":1,"durationSeconds":954.78,"resolveExit":0,"nativeExit":-15,"tests_run":None,"actualCases":None,"errorType":"TimeoutError","nativeAccepted":False},"sources":written[:2],"wholeInverse":written[2],"exactScope":{"readerLiteralOccurrences":8,"launcherLiteralOccurrences":1,"allReaderFunctions":list(chains[0]["allFunctionBodiesUnchanged"]),"allLauncherFunctions":list(chains[1]["allFunctionBodiesUnchanged"]),"unchangedOriginalBounds":{"perFileBytes":12*1024**2,"aggregateRawBytes":16*1024**2,"phaseNodes":256,"readerSeconds":30,"transportWaitSeconds":50,"transportAlarmSeconds":60,"readerRSSBytes":192*1024**2},"sshPolicy":"original BatchMode/StrictHostKeyChecking/ConnectTimeout/ServerAlive controls unchanged","originalOutputNamesRetained":True},"knownActualClosureBindings":I["remoteFiles"],"gcpActualReceipt":{"path":str(A.parent/"anytypecore-cohort40-native-execution/core40-baseline-r4-20261208/receipt.json"),"bytes":69104,"sha256":"a9c0779b2499afcab99b4da4fff697d9df1321cc7769c141bcc6d39e2810b610"},"gcpActualClosure":{"path":str(A.parent/"anytypecore-cohort40-native-execution/core40-baseline-r4-20261208/actual-remote-closure.stdout"),"bytes":14291,"sha256":"ad96b5bb33eaa29ed9235ed2f3a7d9f6fe35d4570e6803d829a50eba7ae202dd"},"actualReadGrant":None,"actualAuthority":"UNBOUND; await exact one-read grant before any invocation","newNativeAllocationMiB":0,"retainedEngineHoldMiB":{"disk":2624,"memory":2304},"oldFailuresAndFilesProtected":True,"candidateAuthorized":False,"retryAuthorized":False,"ownerReleaseInferred":False,"cacheTraversalAuthorized":False,"archiveExtractionAuthorized":False}
write(P/"SOURCE_PROPOSAL.json",(json.dumps(proposal,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode())
write(P/"create-original-r4-raw-reader-source-r1.py",Path(__file__).read_bytes())
print(json.dumps({"written":written,"bodies":[dict(x,body=Path(x["path"]).read_text()) for x in written],"nativeInvocationCount":0,"macInvocationCount":0},sort_keys=True))
