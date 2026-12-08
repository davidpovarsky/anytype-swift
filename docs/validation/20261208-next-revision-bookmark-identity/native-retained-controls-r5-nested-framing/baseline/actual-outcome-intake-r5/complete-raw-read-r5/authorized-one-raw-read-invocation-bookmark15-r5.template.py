import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r5-nested-framing/baseline/actual-outcome-intake-r5/complete-raw-read-r5")
SELF=P/"authorized-one-raw-read-invocation-r1.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (("actual-failure-mac1-r2.py","145db685f68f19a8f15ee076f72745113988182004767c06461a10e4ad54cac0"),("launch-actual-failure-read-r1.py","c329d82d426d3dc5fbff8a4c790bb3ebebeb7d695770178f27a51207f63fca3c"),("whole-original-reader-inverse-r1.json","70d4d3639c89a183e15a027e2fd894a8a729e0914da984a3acb51ba0baa6ef9c"),("root-one-original-bookmark15-r5-native-grant-r1.json","3cddee31069d669d5baf2c099aa7d747b5a3444ab7645e3aea4357ef968914b4")):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ("actual-failure-mac1-r2.stdout","actual-failure-mac1-r2.stderr","actual-failure-mac1-r2.json","actual-failure-audit-transport-r2.json","root-one-read-invocation-intent-r1.json"):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_FAILURE_READ_ONLY","originalNativeJob":"job_98eef754b990","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root 3cddee31069d669d5baf2c099aa7d747b5a3444ab7645e3aea4357ef968914b4 one original bounded raw read; no native replay"}
record.update(agent_id="agent-e5f3e53795564c35a8d9e0db3f7368b4",run="chat-3c33b21eeb3f4aae90058dc1f3074308",grantSHA256="3cddee31069d669d5baf2c099aa7d747b5a3444ab7645e3aea4357ef968914b4",automaticRetry=False,resourceRelease=False)
with (P/"root-one-read-invocation-intent-r1.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-actual-failure-read-r1.py")])
