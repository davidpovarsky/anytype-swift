import ast,datetime,difflib,hashlib,json,os,stat,subprocess,re
from pathlib import Path
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a");A=B/"atomic-storage-release-preclaim"
P=A/"baseline-r4-actual-result-observation-r1";D=A/"candidate-r6-actual-result-observation-r1"
author_parent=A/"native-outer-r3-current-engine-identity/create-root-review-binding-r1.py"
ab=author_parent.read_bytes();assert len(ab)==43985 and hashlib.sha256(ab).hexdigest()=="7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb"
names={"sha","blob","ident","read","info","encoded","transform","functions","reviews"};defs=[x for x in ast.parse(ab).body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef))and x.name in names];assert len(defs)==9
exec(compile(ast.Module(body=defs,type_ignores=[]),str(author_parent),"exec"),globals())
rpath=P/"actual-failure-mac1-r2.py";lpath=P/"launch-actual-failure-read-r1.py";rb=read(rpath);lb=read(lpath)
assert len(rb)==2840 and sha(rb)=="85a1bce47bb7fbbc7facd045412be7ebf8b5cacdba9ad7eb95bcf05b6498c0e6"
assert len(lb)==4921 and sha(lb)=="a0445f3c2707ab18a8c5a03eb05e2a60d4b0e09028435bb02c6247541dc4b6e8"
receiptp=D/"gcp-actual/receipt.json";receiptb=read(receiptp);receipt=json.loads(receiptb)
assert len(receiptb)==106586 and sha(receiptb)=="3a16322cdd29000623cca2a7444e74d723a57a6cfd597e67d2e1f7d5589dce70"
assert receipt["allLocalProcessesClosed"] and receipt["allRemoteProcessesClosed"] and receipt["exitCode"]==0
r,ri=transform(rpath,rb,[
("/Users/m1/builds/pinkha-next-atomic-storage-baseline-r4-pcm-tmp-255b921a-f4487ab8","/Users/m1/builds/pinkha-next-atomic-storage-candidate-r6-controller-identity-255b921a-f4487ab8",1),
("/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp","/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8/native-candidate-r6-controller-identity",1),
("baseline-r4-pcm-tmp-20261208-f4487ab8","candidate-r6-controller-identity-20261208-f4487ab8",6),
("pinkha.atomic-storage-actual-baseline-raw-read/1","pinkha.atomic-storage-actual-candidate-raw-read/1",1)])
l,li=transform(lpath,lb,[
("/atomic-storage-release-preclaim/baseline-r4-actual-result-observation-r1","/atomic-storage-release-preclaim/candidate-r6-actual-result-observation-r1",1),
("pinkha-atomic-storage-actual-baseline-readonly-transport/1","pinkha-atomic-storage-actual-candidate-readonly-transport/1",1)])
assert functions(r)==functions(rb)and len(functions(r))==2
assert functions(l)==functions(lb)and len(functions(l))==4
for literal in [b"signal.alarm(30)",b"s.st_size<=12*1024**2",b"total<=16*1024**2",b'len(phase_nodes)<=256',b'192*1024**2']:assert literal in r
for literal in [b"signal.alarm(60)",b"50-(time.monotonic()-START)",b'"StrictHostKeyChecking=yes"']:assert literal in l
for p in ["actual-failure-mac1-r2.py","launch-actual-failure-read-r1.py","whole-original-raw-reader-inverse-r1.json","PLAN.json","root-one-read-invocation-intent-r1.json","actual-failure-mac1-r2.stdout","actual-failure-mac1-r2.stderr"]:assert not os.path.lexists(D/p),p
authorp=D/"create-original-raw-reader-candidate-r6.py";authorb=read(__file__);assert not os.path.lexists(authorp)
ownership=json.loads("{\"atUTC\":\"2026-12-08T08:42:07.500749+00:00\",\"agent\":\"agent-8af61d3d52e94198b2d2a0e250635bbb\",\"run\":\"chat-f4487ab8e6b34c8dabbdda5d676e76ed\",\"task\":{\"gid\":\"1221258535194862\",\"modified_at\":\"2026-12-08T08:35:15.384Z\"},\"gitParent\":\"ed118b58121db645d2c84921770a42575906ca11\",\"freshGCP\":{\"atUTC\":\"2026-12-08T08:42:07.500749+00:00\",\"newReaderFilesExist\":{\"actual-failure-mac1-r2.py\":false,\"launch-actual-failure-read-r1.py\":false,\"whole-original-raw-reader-inverse-r1.json\":false,\"actual-failure-mac1-r2.stdout\":false,\"root-one-read-invocation-intent-r1.json\":false},\"ownHB\":{\"project\":\"Anytype / Pinkha\",\"project_id\":\"7853a1da0910baa288f733d9bac9188b\",\"run\":\"chat-f4487ab8e6b34c8dabbdda5d676e76ed\",\"state\":\"working\",\"stage\":\"Atomic candidate R6 ONE actual job running; original outcomes pending\",\"evidence\":\"job_e9b8885e40b2 under a957; ed118b58 full6d7d/766a. Original 15-field match9ca2. Current2720/2304 e435; original live guards, no retry; native counts unobserved.\",\"at\":1796718956,\"conversation_id\":\"conv-255b921ab603498188a57fe1ea49dfdb\",\"agent_id\":\"agent-8af61d3d52e94198b2d2a0e250635bbb\",\"agent_kind\":\"chatgpt\",\"conversation_title\":\"PINKHA-NEXT-COMPLETION-PRO / PDF R2\",\"first_at\":1796683685},\"matchingWriterProcesses\":[]}}")
out={D/"actual-failure-mac1-r2.py":r,D/"launch-actual-failure-read-r1.py":l}
proof={"schema":"pinkha.atomic-candidate-r6-original-bounded-raw-reader-literal-inverse/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"agent":ownership["agent"],"run":ownership["run"],"readerWholeInverse":ri,"launcherWholeInverse":li,"originalReaderFunctionsUnchanged":2,"originalLauncherFunctionsUnchanged":4,"unchangedBounds":{"perFileBytes":12*1024**2,"aggregateRawBytes":16*1024**2,"MacRSSBytes":192*1024**2,"remoteAlarmSeconds":30,"retainedWaitSeconds":50,"outerAlarmSeconds":60,"proposedSentinelSeconds":90},"outputs":[info(p,b)for p,b in out.items()],"actualOriginalTerminal":info(D/"complete-original-terminal-intake-r6.json"),"actualFullGCPReceipt":info(receiptp),"actualNativeReceiptBound":receipt["remoteSnapshot"]["files"]["nativeReceipt"],"allOriginal90MacAnd2GCPClosureRetained":True,"existingWholeBaselineReaderProof":info(P/"whole-original-raw-reader-inverse-r1.json"),"original9HelperAuthor":info(author_parent),"sourceAuthor":info(authorp,authorb),"newMacReadInvocations":0,"newNativeInvocations":0,"actualReadAuthorization":"SEPARATE_ROOT_ONE_READ_GRANT_REQUIRED","sourceAndOriginalEvidenceUnchanged":True,"resourceRelease":False}
out[D/"whole-original-raw-reader-inverse-r1.json"]=encoded(proof)
out[D/"reader-literal-only-r6.diff"]="".join(difflib.unified_diff(rb.decode().splitlines(True),r.decode().splitlines(True),fromfile=str(rpath),tofile=str(D/"actual-failure-mac1-r2.py"))).encode()
out[D/"launcher-literal-only-r6.diff"]="".join(difflib.unified_diff(lb.decode().splitlines(True),l.decode().splitlines(True),fromfile=str(lpath),tofile=str(D/"launch-actual-failure-read-r1.py"))).encode()
out[D/"fresh-source-ownership-r6.json"]=encoded(ownership)
out[D/"PLAN.json"]=encoded({"schema":"pinkha.atomic-candidate-r6-original-raw-read-plan/1","actualNativeJob":"job_e9b8885e40b2","actualNative10Cases":{"pass":10,"fail":0,"skip":0},"originalWholeReaderInverse":info(D/"whole-original-raw-reader-inverse-r1.json",out[D/"whole-original-raw-reader-inverse-r1.json"]),"runtimeSources":[info(p,b)for p,b in [(D/"actual-failure-mac1-r2.py",r),(D/"launch-actual-failure-read-r1.py",l)]],"readPurpose":"Retrieve full original phase JSON/stdout/stderr/log bodies plus own supervisor, owner and lease originals using the unchanged original bounded reader. This does not qualify all22 witness contents or independent archive/live custody.","nativeReceipt":receipt["remoteSnapshot"]["files"]["nativeReceipt"],"supervisorReceipt":receipt["remoteSnapshot"]["files"]["supervisorReceipt"],"exactActualCountsAndAll0ExitsPreserved":True,"independentArchiveWitnessReadStillRequired":True,"newReadAuthorized":False,"NativeInvocations":0,"currentNativeForecastDisposition":"Root separate disposition authoritative; no release by this source plan","sourceEnvelopeMiB":[160,256]})
out[authorp]=authorb
for p in out:assert not os.path.lexists(p),str(p)
for p,b in out.items():
 with p.open("xb")as f:f.write(b);f.flush();os.fsync(f.fileno())
 assert read(p)==b
assert read(rpath)==rb and read(lpath)==lb and read(receiptp)==receiptb
actual=[D/"actual-sentinel-terminal-r6.json",D/"complete-original-terminal-intake-r6.json",D/"original-one-use-dispatch-start-r7.json",D/"original-executed-one-use-invoker-r7.py"]+sorted((D/"gcp-actual").iterdir())
rows=[info(p)for p in out]+[info(p)for p in actual]+[info(A/"native-outer-r7-controller-identity-candidate/candidate/final-one-use-dispatch-public-readback-r7.json")]
ip=D/"actual-terminal-and-raw-reader-source-publication-input-r6.json"
with ip.open("xb")as f:f.write(encoded({"schema":"pinkha.atomic-candidate-r6-terminal-and-original-raw-source-publication/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"parent":"ed118b58121db645d2c84921770a42575906ca11","rows":rows,"fileCount":len(rows),"totalBytes":sum(x["bytes"]for x in rows),"newMacReadInvocations":0,"newNativeInvocations":0}));f.flush();os.fsync(f.fileno())
print(json.dumps({"runtimeSources":[info(D/"actual-failure-mac1-r2.py"),info(D/"launch-actual-failure-read-r1.py")],"wholeInverse":info(D/"whole-original-raw-reader-inverse-r1.json"),"publication":info(ip),"rows":rows,"totalIncludingIndex":sum(x["bytes"]for x in rows)+len(read(ip)),"nativeOrMacInvocation":False}))
