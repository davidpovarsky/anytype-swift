import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/baseline-r4-actual-failure-observation-r1")
SELF=P/"authorized-one-raw-read-invocation-r1.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (("actual-failure-mac1-r2.py","bbb3763336bbd23e6a8aeaba905643a95cbe0f6d44169313c2dfeb3f19f00b58"),("launch-actual-failure-read-r1.py","a0997df63f37039fa1354135212ec7707904550b0714af19634315fa343e7ccf"),("whole-original-reader-inverse-r1.json","370a0e59e14a3576a015af2a0d5afe372d59eb655b583c1058a0fae33fa88294"),("root-one-original-complete-raw-read-r4.json","8fe2c55c873b1a3e26a94d712ed50b99d7c70ff3faafd2780d23ffee6cceff5f")):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ("actual-failure-mac1-r2.stdout","actual-failure-mac1-r2.stderr","actual-failure-mac1-r2.json","actual-failure-audit-transport-r2.json","root-one-read-invocation-intent-r1.json"):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_FAILURE_READ_ONLY","originalNativeJob":"job_8d12acd3e1c8","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root 8fe2c55c873b1a3e26a94d712ed50b99d7c70ff3faafd2780d23ffee6cceff5f one original bounded raw read; no native replay"}
record.update(agent_id="agent-e5f3e53795564c35a8d9e0db3f7368b4",run="chat-3c33b21eeb3f4aae90058dc1f3074308",grantSHA256="8fe2c55c873b1a3e26a94d712ed50b99d7c70ff3faafd2780d23ffee6cceff5f",automaticRetry=False,resourceRelease=False)
with (P/"root-one-read-invocation-intent-r1.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-actual-failure-read-r1.py")])
