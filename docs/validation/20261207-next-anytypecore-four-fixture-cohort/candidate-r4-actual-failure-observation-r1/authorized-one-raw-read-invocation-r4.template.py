import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/candidate-r4-actual-failure-observation-r1")
SELF=P/"authorized-one-raw-read-invocation-r1.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (("actual-failure-mac1-r2.py","08ad97a7b3e2c0919ccf454fd561d431080c00f71adab9b793e1f0afed40eaaf"),("launch-actual-failure-read-r1.py","b970bb5a0ad75dd7fa0b1caedd873f0e22613a07eac4ebf97738bb031b567981"),("whole-original-reader-inverse-r1.json","3b2b07eaa6b2f47f0eb238837859890a72a3c4d8a9ea63a8a9cb47c5efee28cb"),("root-one-original-full-candidate-raw-read-grant-r4.json","87a56e144cdfaa85a6a774c0092a1b00ff411571db67b43e390c90f97196423e")):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ("actual-failure-mac1-r2.stdout","actual-failure-mac1-r2.stderr","actual-failure-mac1-r2.json","actual-failure-audit-transport-r2.json","root-one-read-invocation-intent-r1.json"):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_FAILURE_READ_ONLY","originalNativeJob":"job_8a652e53d41c","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root 87a56e144cdfaa85a6a774c0092a1b00ff411571db67b43e390c90f97196423e one original bounded raw read; no native replay"}
record.update(agent_id="agent-e5f3e53795564c35a8d9e0db3f7368b4",run="chat-3c33b21eeb3f4aae90058dc1f3074308",grantSHA256="87a56e144cdfaa85a6a774c0092a1b00ff411571db67b43e390c90f97196423e",automaticRetry=False,resourceRelease=False)
with (P/"root-one-read-invocation-intent-r1.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-actual-failure-read-r1.py")])
