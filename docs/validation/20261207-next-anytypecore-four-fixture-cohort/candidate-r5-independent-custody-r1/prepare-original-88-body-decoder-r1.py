from pathlib import Path
import json,hashlib,ast,os,sys,datetime,subprocess
I=json.loads(sys.argv[1])
C=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/candidate-r5-independent-custody-r1")
def sha(b):return hashlib.sha256(b).hexdigest()
def info(p):
 b=p.read_bytes();return {"path":str(p),"bytes":len(b),"sha256":sha(b)}
def put(p,b):
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 return info(p)
def jb(v):return (json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
def funcs(b):
 s=b.decode();ls=s.splitlines(keepends=True)
 return {x.name:"".join(ls[x.lineno-1:x.end_lineno]).encode() for x in ast.parse(s).body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef))}
old=Path(I["oldPath"]).read_bytes()
assert len(old)==I["oldBytes"] and sha(old)==I["oldSHA"]
new=I["newBody"].encode();cur=old.decode()
for op in I["operations"]:
 start=op["start"];assert cur[start:start+len(op["before"])]==op["before"]
 cur=cur[:start]+op["after"]+cur[start+len(op["before"]):]
assert cur.encode()==new
for op in reversed(I["operations"]):
 start=op["start"];assert cur[start:start+len(op["after"])]==op["after"]
 cur=cur[:start]+op["before"]+cur[start+len(op["after"]):]
assert cur.encode()==old
fo=funcs(old);fn=funcs(new);assert fo==fn and set(fo)=={"sha","blob","info","put"}
compile(new,str(C/"decode-original88-bodies-r1.py"),"exec")
for name in ["actual-complete-readback-r1","prepare-original-88-body-decoder-r1.py","decode-original88-bodies-r1.py","complete-original-decoder-source-inverse-r1.json","read-only-schema-assumption-diagnostic-r1.json"]:
 assert not (C/name).exists(),name
hb=Path("/var/lib/project-heartbeat/sessions/7853a1da0910baa288f733d9bac9188b--chat-3c33b21eeb3f4aae90058dc1f3074308.json")
hv=json.loads(hb.read_bytes());assert hv["agent_id"]=="agent-e5f3e53795564c35a8d9e0db3f7368b4" and hv["run"]=="chat-3c33b21eeb3f4aae90058dc1f3074308"
matching=[]
for p in Path("/proc").iterdir():
 if not p.name.isdigit():continue
 try:cmd=(p/"cmdline").read_bytes()
 except (FileNotFoundError,ProcessLookupError,PermissionError):continue
 if str(C/"decode-original88-bodies-r1.py").encode() in cmd and int(p.name)!=os.getpid():matching.append(p.name)
assert matching==[],matching
protected={str(p):info(p) for p in C.rglob("*") if p.is_file()}
author=put(C/"prepare-original-88-body-decoder-r1.py",Path(__file__).read_bytes())
decoder=put(C/"decode-original88-bodies-r1.py",new)
diagnostic=put(C/"read-only-schema-assumption-diagnostic-r1.json",jb(I["checkerDiagnostic"]))
for p,r in protected.items():assert info(Path(p))==r,p
proof={"schema":"pinkha.core40-r5-original-gcp-decoder-whole-inverse/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"agent":hv["agent_id"],"run":hv["run"],"original":info(Path(I["oldPath"])),"derivative":decoder,"author":author,"operations":I["operations"],"wholeForwardAndReverse":True,"fourOriginalPureHelpers":{k:{"bytes":len(v),"sha256":sha(v)} for k,v in fo.items()},"existingFilesUnchanged":list(protected.values()),"freshAsana":I["freshAsana"],"freshGitHead":I["freshGitHead"],"freshObservation":I["freshObservation"],"matchingWriterProcesses":matching,"schemaCorrection":{"originalAtomicAllJSON":True,"originalCoreMixedUTF8AndJSON":True,"rawBytesAlwaysPreservedAndHashMatched":True,"manifestRemainsJSON":True,"semanticQualificationSeparate":True,"retainedDiagnostic":diagnostic},"currentResourceMiB":{"disk":64,"memory":256},"NativeInvocations":0,"MacInvocations":0,"resourceRelease":False}
proofinfo=put(C/"complete-original-decoder-source-inverse-r1.json",jb(proof))
hr=subprocess.run(["/usr/bin/python3","/opt/project-heartbeat/heartbeat.py","--project","Anytype / Pinkha","--run",hv["run"],"--state","working","--stage","Core40 archive custody PASS; qualifying original 64 witnesses; source64/256 Native0","--evidence","job04c67 PASS9.44s/all10091 archive nodes; full88 bodies2703247B,64 witness files47239B.40PASS native/outer1 retained. Original mixed UTF8+JSON fixture schema; GCP-only qualification, no Mac or Native retry.","--conversation-id","conv-255b921ab603498188a57fe1ea49dfdb","--agent-id",hv["agent_id"],"--agent-kind","chatgpt","--conversation-title","PINKHA-NEXT-COMPLETION-PRO"],capture_output=True,text=True,timeout=10)
print(json.dumps({"decoder":decoder,"author":author,"inverse":proofinfo,"diagnostic":diagnostic,"protected":len(protected),"fourHelpersExact":True,"heartbeatExit":hr.returncode,"heartbeat":hr.stdout[-1000:]}))
