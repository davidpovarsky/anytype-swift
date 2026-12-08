import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-candidate-nested-framing/candidate/actual-outcome-intake-r5/complete-raw-read-r5")
SELF=P/"authorized-one-raw-read-invocation-r1.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (("actual-failure-mac1-r2.py","b8ed6d0a116a22519133785daf1d2de8c1f29d07d99ccbbbfc6301ea4663f18e"),("launch-actual-failure-read-r1.py","dd37a39ba23a0c39eaf063162a4bd240dfe9ea687de6df87d6c3ad52b8d75bdb"),("whole-original-reader-inverse-r1.json","8f04e0cbda9a6dc58e61613e42be2a05a3a81aa39a00b886c6f744adf1b2e44b"),("root-one-original-bookmark15-candidate-r5-native-grant-r1.json","e56eb235d3646db4eb41fbcfa4a6105ddc028e42f681ad6847a4761290649248")):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ("actual-failure-mac1-r2.stdout","actual-failure-mac1-r2.stderr","actual-failure-mac1-r2.json","actual-failure-audit-transport-r2.json","root-one-read-invocation-intent-r1.json"):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_FAILURE_READ_ONLY","originalNativeJob":"job_d5d8f598d0ce","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root e56eb235d3646db4eb41fbcfa4a6105ddc028e42f681ad6847a4761290649248 one original bounded raw read; no native replay"}
record.update(agent_id="agent-e5f3e53795564c35a8d9e0db3f7368b4",run="chat-3c33b21eeb3f4aae90058dc1f3074308",grantSHA256="e56eb235d3646db4eb41fbcfa4a6105ddc028e42f681ad6847a4761290649248",automaticRetry=False,resourceRelease=False)
with (P/"root-one-read-invocation-intent-r1.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-actual-failure-read-r1.py")])
