import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/engine-bookmark-candidate-r6-runtime-binding-r1/execution-bound-r1/actual-outcome-intake-r6/complete-raw-read-r6")
SELF=P/"authorized-one-raw-read-invocation-r1.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (("actual-failure-mac1-r2.py","778bcb476d83049e476f895caa038362012e8b25e7390119c1700254419bf6c7"),("launch-actual-failure-read-r1.py","fbebf491130df90bdc2de232a7b78753a0459d921a5a14a497b2639862461f9d"),("whole-original-reader-inverse-r1.json","dd46cef1d57ff9860b03b066ce19e963a412c48405101aabbd6b8d18c945862e"),("root-one-original-bookmark15-r6-native-grant-r1.json","3cb9bbbf8d41a29b3f14af9ba27ed6289d4660648251d7c489c4ac0b0073035a")):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ("actual-failure-mac1-r2.stdout","actual-failure-mac1-r2.stderr","actual-failure-mac1-r2.json","actual-failure-audit-transport-r2.json","root-one-read-invocation-intent-r1.json"):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_FAILURE_READ_ONLY","originalNativeJob":"job_ae6744ec8810","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root 3cb9bbbf8d41a29b3f14af9ba27ed6289d4660648251d7c489c4ac0b0073035a one original bounded raw read; no native replay"}
record.update(agent_id="agent-e5f3e53795564c35a8d9e0db3f7368b4",run="chat-3c33b21eeb3f4aae90058dc1f3074308",grantSHA256="3cb9bbbf8d41a29b3f14af9ba27ed6289d4660648251d7c489c4ac0b0073035a",automaticRetry=False,resourceRelease=False)
with (P/"root-one-read-invocation-intent-r1.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-actual-failure-read-r1.py")])
