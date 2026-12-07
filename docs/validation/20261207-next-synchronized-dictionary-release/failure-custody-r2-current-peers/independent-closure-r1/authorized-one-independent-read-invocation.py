from pathlib import Path
import os,sys,json,stat,hashlib,socket,datetime
D=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/failure-custody-r2-current-peers/independent-closure-r1")
assert socket.gethostname()=="development-server" and os.getuid()==os.geteuid()==0
expected={
 "launch-current-originals-r1.py":(8559,"631c02ecb57773fbcea159a40223b28b88b446eac264a7d1967f15c114100510"),
 "read-current-originals-r1.py":(17080,"36cb0ae26834f9cfb5f4b7a4f0bdccbc6874db7d80d8a0ffc25c993e28a02306"),
 "root-one-independent-custody-read-grant-r1.json":(4427,"de70ffd6c340afb92916e07ad1e51f3aad85236423780576034c238d3c5536ec"),
 "bound-public-readback-r1.json":(7153,"ef52ff98eeeb9afd06eacf38cf16bd9fb40e1ca57ce29e1ca38684266d5859f2")}
for name,(n,h) in expected.items():
 p=D/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_uid==0
 b=p.read_bytes();assert len(b)==n and hashlib.sha256(b).hexdigest()==h
g=json.loads((D/"root-one-independent-custody-read-grant-r1.json").read_bytes())
assert g["invocations"]==1 and g["status"]=="ONE_EXACT_READ_ONLY_OBSERVER_AUTHORIZED"
assert g["reader"]["sha256"]==expected["read-current-originals-r1.py"][1]
assert not os.path.lexists(D/"execution")
intent=D/"one-authorized-independent-read-intent-r1.json";assert not os.path.lexists(intent)
body={"schema":"pinkha.dictionary-one-independent-custody-read-intent/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"INTENT_BEFORE_ONE_EXEC_REMOTE_STATE_NOT_YET_OBSERVED","rootGrantSHA256":expected["root-one-independent-custody-read-grant-r1.json"][1],"launcherSHA256":expected["launch-current-originals-r1.py"][1],"readerSHA256":expected["read-current-originals-r1.py"][1],"publicRef":"28658577f79487a64fb6161ef2d2bc4a2ecbb8ad","publicReadbackSHA256":expected["bound-public-readback-r1.json"][1],"invocationLimit":1,"automaticRetry":False,"nativeInvocationCount":0,"engineHeldMiB":[2624,2304],"pdfHeldMiB":[1184,1792],"GCPArchiveStorageBytes":0,"outcomeUnobserved":True}
with intent.open("x") as f:json.dump(body,f,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
snap=D/"authorized-one-independent-read-invocation.py";assert not os.path.lexists(snap)
with snap.open("xb") as f:f.write(Path(__file__).read_bytes());f.flush();os.fsync(f.fileno())
os.execv(sys.executable,[sys.executable,str(D/"launch-current-originals-r1.py")])
