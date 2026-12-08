import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r3-anonymous-compact/baseline/actual-outcome-intake-r3/complete-raw-read-r3")
SELF=P/"authorized-one-raw-read-invocation-r1.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (("actual-failure-mac1-r2.py","df2ce81b9c148f28a6f4c4dba3b06849eb951b09d72559f08ec2b43b4acc6cb8"),("launch-actual-failure-read-r1.py","7f2434d2db54a2aea802e8ccf5b03c1dd5e2d38ef5eab6646c34fecec03bdaf1"),("whole-original-reader-inverse-r1.json","f28bf5a30fd9bde5402cfa09bd0815b7b2c4305562f9a24d5607dec88d8ba8b4"),("root-one-original-bookmark15-r3-native-grant-r1.json","9eafb41ad11b6dbe14b699d7b4fa4ff37a61ccd21230acadb47ccc11eb1a27c9")):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ("actual-failure-mac1-r2.stdout","actual-failure-mac1-r2.stderr","actual-failure-mac1-r2.json","actual-failure-audit-transport-r2.json","root-one-read-invocation-intent-r1.json"):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_FAILURE_READ_ONLY","originalNativeJob":"job_de5e19bcb604","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root 9eafb41ad11b6dbe14b699d7b4fa4ff37a61ccd21230acadb47ccc11eb1a27c9 one original bounded raw read; no native replay"}
record.update(agent_id="agent-e5f3e53795564c35a8d9e0db3f7368b4",run="chat-3c33b21eeb3f4aae90058dc1f3074308",grantSHA256="9eafb41ad11b6dbe14b699d7b4fa4ff37a61ccd21230acadb47ccc11eb1a27c9",automaticRetry=False,resourceRelease=False)
with (P/"root-one-read-invocation-intent-r1.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-actual-failure-read-r1.py")])
