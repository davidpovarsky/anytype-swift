import os,sys,json,hashlib,base64,re,datetime,resource,stat
from pathlib import Path
P=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/baseline-r4-actual-result-observation-r1")
def md(p,b):return {"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"gitBlobSHA":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def wr(p,b):
 with p.open("xb") as f:f.write(b)
 assert p.read_bytes()==b
 return md(p,b)
term=(json.dumps(json.loads(sys.argv[1]),sort_keys=True,indent=2)+"\n").encode();tm=wr(P/"actual-terminal-raw-read-r4.json",term)
p=P/"actual-failure-mac1-r2.json";s=p.stat();raw=p.read_bytes();assert len(raw)==19421264 and hashlib.sha256(raw).hexdigest()=="ad9c659274ce6c7a84ca5ce830ac4257ecee80a279c5fe79af3159e84b879deb"
j=json.loads(raw);assert j["childrenSpawned"]==0 and j["nativeInvocations"]==0 and not j["signalsSent"]
assert j["totalRawBytes"]<=16*1024**2
transport=P/"actual-failure-audit-transport-r2.json";tb=transport.read_bytes();assert hashlib.sha256(tb).hexdigest()=="0a6a94768d00366b6f13cc6e3c93f4ba3328314a874a0190c8667614b20f4335"
tr=json.loads(tb);assert tr["error"] is None and tr["allOwnedGroupsClosed"]
dst=P/"raw-originals";assert not os.path.lexists(dst);dst.mkdir()
manifest=[];selected=[];decoded={}
for i,row in enumerate(j["files"]):
 b=base64.b64decode(row["base64"],validate=True);assert len(b)==row["bytes"] and hashlib.sha256(b).hexdigest()==row["sha256"] and len(b)<=12*1024**2
 name=Path(row["path"]).name
 q=dst/("%03d-"%i+name);m=wr(q,b);manifest.append({"original":{k:v for k,v in row.items() if k!="base64"},"local":m})
 decoded[row["path"]]=b
 if name.endswith((".stdout",".stderr",".log")):
  t=b.decode("utf-8",errors="replace");lines=t.splitlines()
  patterns={"testCaseStarted":r"Test Case .* started","testCasePassed":r"Test Case .* passed","testCaseFailed":r"Test Case .* failed","testSuiteStarted":r"Test Suite .* started","swiftTestingStarted":r"Test .* started\.","swiftTestingPassed":r"Test .* passed after","compileSwift":r"^(SwiftCompile|SwiftEmitModule|CompileSwift|SwiftDriver)\b","compileC":r"^CompileC\b","errors":r"(^|\s)error:","fatalErrors":r"fatal error:","testingFailed":r"\*\* TEST (FAILED|INTERRUPTED) \*\*","testingSucceeded":r"\*\* TEST SUCCEEDED \*\*"}
  counts={k:sum(bool(re.search(pat,line)) for line in lines) for k,pat in patterns.items()}
  selected.append({"originalPath":row["path"],"local":m,"lines":len(lines),"events":counts,"head":lines[:4],"tail":lines[-20:]})
assert sum(x["original"]["bytes"] for x in manifest)==j["totalRawBytes"] and len({r["original"]["path"] for r in manifest})==len(manifest)
end=p.stat();assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(end.st_dev,end.st_ino,end.st_size,end.st_mtime_ns,end.st_ctime_ns)
native_path="/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp/evidence/baseline-r4-pcm-tmp-20261208-f4487ab8/receipt.json"
nb=decoded[native_path];assert len(nb)==4049040 and hashlib.sha256(nb).hexdigest()=="13a964a1b437e9aaa61d382f07dee77b850eff6bd0b6bf84ea228b48de9e9294"
nr=json.loads(nb)
manifestproof={"schema":"pinkha.complete-original-raw-body-readback/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"envelope":md(p,raw),"transport":md(transport,tb),"actualJob":"job_f27562a76af5","rows":manifest,"completeBodies":len(manifest),"totalRawBytes":sum(x["original"]["bytes"] for x in manifest),"readerPID":j["readerPID"],"readerPGID":j["readerPGID"],"readerPeakRSSBytes":j["peakSelfRSSBytes"],"readerChildren":0,"readerSignalsSent":False,"originalTransportAllOwnedGroupsClosed":True,"readerSelfAbsenceSeparatelyObserved":False,"nativeReceiptMatchesActualOriginalBinding":True,"originalNativeAcceptance":False,"ownerReleaseInferred":False}
mp=wr(P/"complete-original-raw-readback-r4.json",(json.dumps(manifestproof,sort_keys=True,indent=2)+"\n").encode())
sel=wr(P/"complete-original-log-event-inventory-r4.json",(json.dumps(selected,sort_keys=True,indent=2)+"\n").encode())
assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<=256*1024**2
receiptSmall={k:v for k,v in nr.items() if k in ("schema","at","status","result","error","tests_run","actualCases","sourceStable","resolveExit","nativeExit","nativeAcceptance","dependenciesStable","custody","testResult","testResults")}
cmds=[]
for c in nr.get("commands",[]):
 cmds.append({k:v for k,v in c.items() if k in ("label","pid","pgid","started","finished","exit","stdoutBytes","stderrBytes","stdoutSHA256","stderrSHA256","closureVerified","error","deadline")})
print(json.dumps({"terminal":tm,"proof":mp,"eventInventory":sel,"capture":{"files":len(manifest),"rawBytes":j["totalRawBytes"],"readerPID":j["readerPID"],"readerPGID":j["readerPGID"],"peakRSS":j["peakSelfRSSBytes"]},"nativeReceiptKeys":list(nr),"nativeReceiptSelected":receiptSmall,"commands":cmds,"transport":tr,"logFiles":[{"path":x["originalPath"],"bytes":x["local"]["bytes"],"lines":x["lines"],"events":x["events"],"tail":x["tail"] if ("native" in x["originalPath"] or x["events"]["errors"] or x["events"]["testCaseStarted"]) else []} for x in selected]},sort_keys=True))
