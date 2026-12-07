import ast,pathlib,hashlib,json,datetime,os,sys,traceback
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/pdf-hebrew-punctuation-baseline-full-seal-r2/transfer-r1")
def bound(name,digest):
 p=P/name;b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==digest
 return b
grantRaw=bound("root-one-exact-packet-transfer-grant-r1.json","a269cfd796f399a820b1ced129b857bf8ffeae07433dade76684a640dd5a09c6")
assert len(grantRaw)==5630
g=json.loads(grantRaw)
assert g["schema"]=="pinkha.root-one-original-punctuation-packet-transfer-grant/1" and g["status"]=="GRANTED_ONE_EXACT_BOUND_TRANSFER" and g["maximumAttempts"]==1
assert g["agent"]=="agent-ebb7b5e133444fe2b05edab1e3730b6d" and g["conversation"]=="conv-255b921ab603498188a57fe1ea49dfdb"
assert g["run"]=="chat-63658821a11f4f64b8e22df46a7427eb" and g["task"]=="1221241402258076"
assert g["rootQualifiedHeadRemainsFrozen"]=="cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011" and g["nativeProductAcceptance"] is False
bound("root-actual-transfer-binding-review-r1.json","46e00a5a539ee2a775a51de650c02225c66a80500458672de776622480f31a1f")
bound("root-transfer-capacity-decision-r1.json","9a98d73691702054c88fe6214323f04f0774307e538f1ce3900d5606d492746b")
bound("root-transfer-checker-preparation-diagnostic-r1.json","17f814bfe3645bdc00a5b0631cdf04d21d480b4745b2f5285d67f0af52233664")
bound("root-whole-transfer-template-source-review-r1.json","6279409d07c1e5ae3a233352574ef0013879b9a26fca72b864ca8b6ca311ca31")
for key in ["remote","ssh","rootSourceAndActualBindingReview","rootActualObserverAndRawReview","publicFullReadback"]:
 row=g[key];b=pathlib.Path(row["path"]).read_bytes()
 assert len(b)==row["bytes"] and hashlib.sha256(b).hexdigest()==row["sha256"]
remote=bound("hebrew-punctuation-packet-transfer-r1.py","ed9cf147645f6adca528c6b40542e329615ec292b61c0ff489f4fbe8d60f08ce")
bound("hebrew-punctuation-packet-transfer-r1-ssh.py","28187288b22a61f7e2ba0157e2d34a331ee6d9c6e4825da9f0d452ecdd5f3d71")
custody=next(ast.literal_eval(n.value) for n in ast.parse(remote).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="CUSTODY_EXPECTED" for t in n.targets))
assert custody==g["actualCustodyBinding"]
assert g["bounds"]=={"remoteSeconds":120,"sshSeconds":155,"memoryMiB":256,"streamChunkBytes":65536}
assert g["resourceAccounting"]=={"manualNativeHoldMiB":[1024,1536],"finiteCustodyMiB":[768,256],"custodyInsideExistingHold":True,"separateSourceMiB":[160,256],"manualHoldReleased":False,"additionalNativeAllocation":False}
assert g["capacity"]["requiredBeforeTransferBytes"]==1652309548
assert 1652309548==1073741824+536870912+32969833+338371+8388608
assert g["packet"]["bytes"]==32969833 and g["packet"]["sha256"]=="92f8ebc78fc5ddfb53adf912dfc0153d31d80466c1599fd34430b67247713763"
assert g["manifest"]["bytes"]==338371 and g["manifest"]["sha256"]=="6967749e5e757fa19d8e9468e8d9c68721f9b2ca8cf9436f947e34246ee14947"
pubPath=P/"grant-and-invocation-public-readback-r1.json";pub=json.loads(pubPath.read_bytes())
assert pub["allWholeBytesAndGitBlobsEqual"] is True and pub["fileCount"]==7
own=pathlib.Path(__file__).read_bytes()
for name,b in [("invoke-single-transfer-r1.py",own),("root-one-exact-packet-transfer-grant-r1.json",grantRaw)]:
 row=next(x for x in pub["files"] if x["name"]==name)
 assert row["bytes"]==len(b) and row["sha256"]==hashlib.sha256(b).hexdigest()
FINAL=pathlib.Path(g["singleFinalDestination"])
assert FINAL==P.parent.parent/"pdf-hebrew-punctuation-baseline-final-r1"
intentPath=P/"single-transfer-invocation-r1.json";admissionPath=P/"single-transfer-admission-r1.json"
for q in [intentPath,admissionPath,P/"hebrew-punctuation-packet-transfer-r1.stdin",P/"hebrew-punctuation-packet-transfer-r1.stderr",P/"hebrew-punctuation-packet-transfer-r1.transport.json"]:assert not os.path.lexists(q)
intent={"schema":"pinkha-punctuation-single-transfer-invocation/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"grantId":g["grantId"],"grantSHA256":hashlib.sha256(grantRaw).hexdigest(),"invocationSourceSHA256":hashlib.sha256(own).hexdigest(),"publicReadbackSHA256":hashlib.sha256(pubPath.read_bytes()).hexdigest(),"publicCommit":pub["commit"],"remoteSHA256":g["remote"]["sha256"],"sshSHA256":g["ssh"]["sha256"],"maximumAttempts":1,"nativeInvocations":0,"manualHoldReleased":False}
with intentPath.open("x") as f:json.dump(intent,f,indent=2,sort_keys=True);f.write("\n")
admission={"schema":"pinkha-punctuation-single-transfer-fresh-capacity/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"requiredBytes":1652309548,"finalDirectory":str(FINAL),"grantSHA256":hashlib.sha256(grantRaw).hexdigest(),"nativeInvocations":0,"manualHoldReleased":False}
try:
 space=os.statvfs(FINAL.parent)
 admission["availableBytes"]=space.f_bavail*space.f_frsize
 admission["trueDestinationAbsent"]=not os.path.lexists(FINAL)
 assert admission["trueDestinationAbsent"],"Exact final destination already exists"
 assert admission["availableBytes"]>=admission["requiredBytes"],("GCP phase capacity",admission["availableBytes"],admission["requiredBytes"])
 FINAL.mkdir(mode=0o700)
 admission["status"]="FRESH_CAPACITY_PASS_SINGLE_DESTINATION_CREATED"
except BaseException as error:
 admission.update(status="TRANSFER_NO_DISPATCH",error=repr(error),traceback=traceback.format_exc())
with admissionPath.open("x") as f:json.dump(admission,f,indent=2,sort_keys=True);f.write("\n")
if admission["status"]!="FRESH_CAPACITY_PASS_SINGLE_DESTINATION_CREATED":
 print(json.dumps(admission),flush=True);sys.exit(75)
os.execv(sys.executable,[sys.executable,str(P/"hebrew-punctuation-packet-transfer-r1-ssh.py")])
